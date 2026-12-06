using System;
using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Rendering;

namespace OBT
{
    /// Result of scooping or pulling tokens out of the physical vault pile.
    public struct Haul
    {
        public long count;
        public double value;
        public Vector3 from;
        public int tier;
        public bool jackpot;
    }

    /// Exact-count 1,000,000,000 Arcade Token heightfield with Burst-accelerated avalanche relaxation.
    [DefaultExecutionOrder(-50)]
    public class Pile : MonoBehaviour
    {
        public static Pile I { get; private set; }
        const int N = VaultLayout.N;

        public NativeArray<int> count;
        public NativeArray<float> floorH, dent, surf;
        /// Static structure under each cell (decks, ramps, pins, bumpers); floorH adds the moving pusher tops.
        NativeArray<float> baseFloor;
        NativeArray<byte> gen;
        public NativeArray<float4> tex;

        public long Remaining { get; private set; }
        public float TokensPerMeter { get; private set; }
        public Texture2D HeightTex { get; private set; }
        public Vector4[] gold = new Vector4[32];
        public int goldCount;
        public bool allGold;
        public int Version { get; private set; }
        /// 8x8-cell tiles the avalanche solver is still relaxing (perf telemetry).
        public int ActiveTiles { get; private set; }

        bool dirty = true, hasDent;
        float uploadAcc;
        // Avalanche solver state, tracked per 8x8-cell tile so only the parts of the heap that are actually
        // sliding get relaxed: tiles still sliding, tiles a slide may spread into (about 7 m around where it
        // started), and a churn snapshot. The solver runs as a worker-thread job while the frame renders.
        const int TS = 8, TN = N / TS, NT = TN * TN;
        NativeArray<byte> tileOn, tileAllow;
        NativeArray<int> churnStart, relaxRes;
        bool relaxing, relaxQueued, relaxInFlight;
        /// Coins are slippery: loose heaps settle at roughly 26 degrees
        public const float Repose = 0.49f;
        /// Drops taller than this are ledges: tokens on the high side are held until they pile past LedgeHold.
        public const float LedgeDrop = 0.9f, LedgeHold = 0.3f;
        JobHandle job;

        // Pushers: phase (0..1) of each module's stroke, and whether a buried pusher is stalled
        readonly float[] pusherPhase = new float[VaultLayout.Levels * VaultLayout.PusherModules];
        public readonly bool[] PusherJammed = new bool[VaultLayout.Levels * VaultLayout.PusherModules];
        /// Tokens above a pusher's top (metres, in front of its face) that stall it.
        public const float JamDepth = 1.0f;
        NativeArray<int4> spills;
        NativeArray<int> spillN;
        const int MaxSpills = 48;

        void Awake()
        {
            I = this;
            int n = N * N;
            count = new NativeArray<int>(n, Allocator.Persistent);
            floorH = new NativeArray<float>(n, Allocator.Persistent);
            dent = new NativeArray<float>(n, Allocator.Persistent);
            surf = new NativeArray<float>(n, Allocator.Persistent);
            baseFloor = new NativeArray<float>(n, Allocator.Persistent);
            spills = new NativeArray<int4>(MaxSpills, Allocator.Persistent);
            spillN = new NativeArray<int>(1, Allocator.Persistent);
            gen = new NativeArray<byte>(n, Allocator.Persistent);
            tex = new NativeArray<float4>(n, Allocator.Persistent);
            tileOn = new NativeArray<byte>(NT, Allocator.Persistent);
            tileAllow = new NativeArray<byte>(NT, Allocator.Persistent);
            churnStart = new NativeArray<int>(n, Allocator.Persistent);
            relaxRes = new NativeArray<int>(2, Allocator.Persistent);
            HeightTex = new Texture2D(N, N, TextureFormat.RGBAFloat, false, true)
            {
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
                name = "TokenPileHeight"
            };
            for (int k = 0; k < pusherPhase.Length; k++)
            {
                pusherPhase[k] = VaultLayout.PusherPhase0(k / VaultLayout.PusherModules, k % VaultLayout.PusherModules);
                VaultLayout.PusherFace[k] = VaultLayout.PusherFaceAt(k / VaultLayout.PusherModules, pusherPhase[k]);
            }
            for (int y = 0; y < N; y++)
            {
                for (int x = 0; x < N; x++)
                {
                    var p = VaultLayout.CellPos(x, y);
                    int i = VaultLayout.Idx(x, y);
                    baseFloor[i] = VaultLayout.FloorAt(p.x, p.y);
                    floorH[i] = math.max(baseFloor[i], VaultLayout.PusherTopAt(p.x, p.y));
                }
            }
            Fill(VaultLayout.TotalTokens);
            ScatterJackpotVeins(2026);
            Touch(new int4(0, 0, N - 1, N - 1));
        }

        void OnDestroy()
        {
            job.Complete();
            if (count.IsCreated) count.Dispose();
            if (floorH.IsCreated) floorH.Dispose();
            if (dent.IsCreated) dent.Dispose();
            if (surf.IsCreated) surf.Dispose();
            if (baseFloor.IsCreated) baseFloor.Dispose();
            if (spills.IsCreated) spills.Dispose();
            if (spillN.IsCreated) spillN.Dispose();
            if (gen.IsCreated) gen.Dispose();
            if (tex.IsCreated) tex.Dispose();
            if (tileOn.IsCreated) { tileOn.Dispose(); tileAllow.Dispose(); churnStart.Dispose(); relaxRes.Dispose(); }
            if (HeightTex) Destroy(HeightTex);
        }

        // Starting bed depth on each shelf, at its back riser and at its front ledge (lower shelves hold more)
        static readonly float[] BedBack = { 1.25f, 1.7f, 2.1f, 2.5f, 2.9f, 3.3f };
        static readonly float[] BedFront = { 0.5f, 1.2f, 1.6f, 2.0f, 2.4f, 3.0f };

        /// Starting token surface: a pushed bed of coins on every shelf, deeper toward the payout slot,
        /// heaped up against the glass. The settle pass then rounds every ledge into a drooping lip.
        static float Surface(float2 p)
        {
            int l = VaultLayout.ShelfAt(p.y);
            float n1 = noise.snoise(p * 0.045f + 2.7f), n2 = noise.snoise(p * 0.11f - 6.3f), n3 = noise.snoise(p * 0.27f);
            float t = math.saturate((p.y - VaultLayout.ShelfZ[l]) / (VaultLayout.ShelfZ[l + 1] - VaultLayout.ShelfZ[l]));
            float d = math.lerp(BedBack[l], BedFront[l], t) + 0.22f * n1 + 0.1f * n2 + 0.05f * n3;
            // Pusher wake: the strip each pusher sweeps stays shallower than its 1.5 m block, so the pushers read
            // as moving machinery and shove a ridge of coins forward every stroke instead of hiding under the bed.
            float dz = p.y - VaultLayout.ShelfZ[l];
            float wake = math.smoothstep(7.5f, 3.6f, dz) * math.smoothstep(25.5f, 23.5f, math.abs(p.x));
            d = math.lerp(d, 0.85f + 0.12f * n2, wake);
            d += 0.8f * math.smoothstep(26f, 31.6f, math.abs(p.x));
            if (l == VaultLayout.Levels - 1)
            {
                d += 1.4f * math.smoothstep(27f, 31.8f, p.y);
                // A trough stays clear in front of the PAYOUT slot (2 m tall), so the finale is visible from the start
                float slot = math.smoothstep(8f, 5.5f, math.abs(p.x)) * math.smoothstep(24f, 29f, p.y);
                d = math.lerp(d, 0.35f, slot);
            }
            return VaultLayout.LevelY(l) + math.max(0.15f, d);
        }

        /// Fills the vault with EXACTLY `total` tokens distributed to match the sweeping dune surface.
        public void Fill(long total)
        {
            job.Complete();
            int n = N * N;
            double vol = 0;
            var depth = new NativeArray<float>(n, Allocator.Temp);
            for (int y = 0; y < N; y++)
            {
                for (int x = 0; x < N; x++)
                {
                    int i = VaultLayout.Idx(x, y);
                    float d = math.max(0f, Surface(VaultLayout.CellPos(x, y)) - floorH[i]);
                    depth[i] = d;
                    vol += d;
                }
            }
            TokensPerMeter = (float)(VaultLayout.TotalTokens / vol);
            long left = total;
            for (int i = 0; i < n; i++)
            {
                int c = (int)math.min(left, (long)math.round(depth[i] * (double)TokensPerMeter));
                count[i] = c;
                dent[i] = 0;
                gen[i] = 0;
                left -= c;
            }
            for (int i = 0; left > 0; i = (i + 7919) % n)
            {
                if (depth[i] <= 0f) continue; // never on pins, bumpers or bare ramps
                int add = (int)math.min(left, 128);
                count[i] += add;
                left -= add;
            }
            Remaining = total;
            if (total == VaultLayout.TotalTokens) LogTierShares();
            depth.Dispose();
            Touch(new int4(0, 0, N - 1, N - 1));
            SettleAll();
            FlushImmediate();
        }

        /// How the starting heap splits across value tiers (checks VaultLayout.TierCumShare).
        void LogTierShares()
        {
            var per = new double[VaultLayout.Levels];
            double tot = 0;
            for (int i = 0; i < N * N; i++)
            {
                float f = floorH[i], top = f + count[i] / TokensPerMeter;
                for (float y = f; y < top; y += 0.25f)
                {
                    float h = math.min(0.25f, top - y);
                    per[VaultLayout.TierAt(VaultLayout.CellPos(i % N, i / N).y)] += h;
                    tot += h;
                }
            }
            double c = 0;
            var sb = new System.Text.StringBuilder($"[Pile] tokens/m {TokensPerMeter:0} · cumulative tier shares");
            foreach (var v in per) { c += v / tot; sb.Append($" {c:0.000}"); }
            Debug.Log(sb.ToString());
        }

        public void ScatterJackpotVeins(uint seed)
        {
            var r = new Unity.Mathematics.Random(seed);
            goldCount = 32;
            for (int i = 0; i < goldCount; i++)
            {
                // 6 near the surface (two on the Coin Drop Shelf), the rest buried on every shelf
                int lvl = i < 6 ? (i < 2 ? 0 : 1 + (i % 5)) : (i - 6) % VaultLayout.Levels;
                var rect = VaultLayout.ShelfRect(lvl, 2.5f);
                rect.z += lvl == 0 ? 2f : 1.5f; // clear of the pushers
                var p = new float2(r.NextFloat(rect.x, rect.y), r.NextFloat(rect.z, rect.w));
                float top = Surface(p), floor = VaultLayout.LevelY(lvl);
                float y = i < 6 ? top - 0.25f : floor + r.NextFloat(0.2f, math.max(0.3f, top - floor - 0.3f));
                gold[i] = new Vector4(p.x, y, p.y, r.NextFloat(1.8f, 3.6f));
            }
        }

        public bool IsJackpot(Vector3 p)
        {
            if (allGold) return true;
            for (int i = 0; i < goldCount; i++)
            {
                var g = gold[i];
                var d = new Vector3(p.x - g.x, (p.y - g.y) * 1.5f, p.z - g.z);
                if (d.sqrMagnitude < g.w * g.w) return true;
            }
            return false;
        }

        public static bool InBounds(float x, float z) => math.abs(x) < VaultLayout.Half && math.abs(z) < VaultLayout.Half;
        static int2 ToCell(float x, float z) => math.clamp(
            new int2((int)math.floor((x + VaultLayout.Half) / VaultLayout.Cell),
                     (int)math.floor((z + VaultLayout.Half) / VaultLayout.Cell)), 0, N - 1);

        public int CountAt(float x, float z)
        {
            if (!InBounds(x, z)) return 0;
            job.Complete();
            var c = ToCell(x, z);
            return count[VaultLayout.Idx(c.x, c.y)];
        }

        public float HeightAt(float x, float z)
        {
            if (!InBounds(x, z)) return VaultLayout.StructuralGround(x, z);
            float fx = (x + VaultLayout.Half) / VaultLayout.Cell - 0.5f;
            float fz = (z + VaultLayout.Half) / VaultLayout.Cell - 0.5f;
            int x0 = math.clamp((int)math.floor(fx), 0, N - 1);
            int z0 = math.clamp((int)math.floor(fz), 0, N - 1);
            int x1 = math.min(x0 + 1, N - 1);
            int z1 = math.min(z0 + 1, N - 1);
            float tx = math.saturate(fx - x0);
            float tz = math.saturate(fz - z0);
            float h00 = surf[VaultLayout.Idx(x0, z0)];
            float h10 = surf[VaultLayout.Idx(x1, z0)];
            float h01 = surf[VaultLayout.Idx(x0, z1)];
            float h11 = surf[VaultLayout.Idx(x1, z1)];
            return math.lerp(math.lerp(h00, h10, tx), math.lerp(h01, h11, tx), tz);
        }

        public void Dent(Vector3 pos, float radius, float amount)
        {
            if (!InBounds(pos.x, pos.z)) return;
            job.Complete();
            var c = ToCell(pos.x, pos.z);
            int r = math.max(1, (int)math.ceil(radius / VaultLayout.Cell));
            int x0 = math.max(0, c.x - r), x1 = math.min(N - 1, c.x + r);
            int y0 = math.max(0, c.y - r), y1 = math.min(N - 1, c.y + r);
            float r2 = radius * radius;
            for (int y = y0; y <= y1; y++)
            {
                for (int x = x0; x <= x1; x++)
                {
                    var p = VaultLayout.CellPos(x, y);
                    float d2 = (p.x - pos.x) * (p.x - pos.x) + (p.y - pos.z) * (p.y - pos.z);
                    if (d2 > r2) continue;
                    int idx = VaultLayout.Idx(x, y);
                    if (count[idx] <= 0) continue;
                    float k = 1f - math.sqrt(d2) / radius;
                    dent[idx] = math.min(0.45f, dent[idx] + amount * k * k);
                }
            }
            hasDent = true;
            Touch(new int4(x0, y0, x1, y1));
        }

        /// Raycast against the dynamic token surface!
        public bool Raycast(Ray ray, float maxDist, out Vector3 hit, out float dist)
        {
            hit = default;
            dist = maxDist;
            float step = 0.14f;
            float t = 0.12f;
            Vector3 prev = ray.origin + ray.direction * t;
            while (t < maxDist)
            {
                Vector3 p = ray.origin + ray.direction * t;
                if (InBounds(p.x, p.z))
                {
                    int cnt = p.z < VaultLayout.AccessZ ? CountAt(p.x, p.z) : 0;
                    float sh = HeightAt(p.x, p.z);
                    if (cnt > 0 && p.y <= sh + 0.06f)
                    {
                        // Binary refine for crisp aiming feel
                        float lo = math.max(0f, t - step), hi = t;
                        for (int k = 0; k < 5; k++)
                        {
                            float m = (lo + hi) * 0.5f;
                            var mp = ray.origin + ray.direction * m;
                            if (InBounds(mp.x, mp.z) && mp.y <= HeightAt(mp.x, mp.z) + 0.04f) hi = m;
                            else lo = m;
                        }
                        dist = hi;
                        hit = ray.origin + ray.direction * hi;
                        hit.y = HeightAt(hit.x, hit.z);
                        return true;
                    }
                }
                prev = p;
                t += step;
                if (t > 6f) step = 0.24f;
            }
            return false;
        }

        /// Removes up to `want` tokens around `center` within `radius`, returning exact count & tiered value.
        public Haul Scoop(Vector3 center, float radius, long want, bool allowMultiCell = true)
        {
            var haul = new Haul { from = center };
            if (want <= 0 || Remaining <= 0) return haul;
            job.Complete();

            var c = ToCell(center.x, center.z);
            int r = allowMultiCell ? math.max(1, (int)math.ceil(radius / VaultLayout.Cell)) : 0;
            int x0 = math.max(0, c.x - r), x1 = math.min(N - 1, c.x + r);
            int y0 = math.max(0, c.y - r), y1 = math.min(N - 1, c.y + r);

            // Gather non-empty cells inside radius weighted toward center so craters feel deep and tactile
            float r2 = math.max(0.04f, radius * radius);
            float access = VaultLayout.AccessZ;
            double totalWeight = 0;
            int cellHits = 0;
            for (int y = y0; y <= y1; y++)
            {
                for (int x = x0; x <= x1; x++)
                {
                    int idx = VaultLayout.Idx(x, y);
                    if (count[idx] <= 0) continue;
                    var p = VaultLayout.CellPos(x, y);
                    if (p.y >= access) continue; // behind a closed shelf gate
                    float d2 = (p.x - center.x) * (p.x - center.x) + (p.y - center.z) * (p.y - center.z);
                    if (allowMultiCell && d2 > r2) continue;
                    float w = 1.15f - 0.75f * math.sqrt(d2 / r2);
                    totalWeight += w;
                    cellHits++;
                }
            }
            if (cellHits == 0) return haul;

            long left = want;
            int maxTier = 0;
            bool hitGold = false;
            Vector3 avgPos = Vector3.zero;
            double avgW = 0;

            for (int pass = 0; pass < 2 && left > 0; pass++)
            {
                for (int y = y0; y <= y1 && left > 0; y++)
                {
                    for (int x = x0; x <= x1 && left > 0; x++)
                    {
                        int idx = VaultLayout.Idx(x, y);
                        int avail = count[idx];
                        if (avail <= 0) continue;
                        var p = VaultLayout.CellPos(x, y);
                        if (p.y >= access) continue;
                        float d2 = (p.x - center.x) * (p.x - center.x) + (p.y - center.z) * (p.y - center.z);
                        if (allowMultiCell && d2 > r2) continue;
                        float w = 1.15f - 0.75f * math.sqrt(d2 / r2);
                        long share = pass == 0
                            ? math.max(1L, (long)math.ceil(want * (w / totalWeight)))
                            : left;
                        long take = math.min(left, math.min(avail, share));
                        if (take <= 0) continue;

                        float h = surf[idx];
                        int tier = VaultLayout.TierAt(p.y);
                        bool jp = IsJackpot(new Vector3(p.x, h, p.y));
                        double unitVal = VaultLayout.TierValue[tier] * (jp ? 3.0 : 1.0);

                        count[idx] = avail - (int)take;
                        gen[idx] = (byte)((gen[idx] + 1) & 255);
                        dent[idx] = math.min(0.45f, dent[idx] + 0.08f);
                        left -= take;
                        Remaining -= take;
                        haul.count += take;
                        haul.value += take * unitVal;
                        if (tier > maxTier) maxTier = tier;
                        if (jp) hitGold = true;
                        avgPos += new Vector3(p.x, h, p.y) * take;
                        avgW += take;
                    }
                }
            }
            if (haul.count > 0)
            {
                haul.tier = maxTier;
                haul.jackpot = hitGold;
                haul.from = avgW > 0 ? avgPos / (float)avgW : center;
                Touch(new int4(math.max(0, x0 - 3), math.max(0, y0 - 3), math.min(N - 1, x1 + 3), math.min(N - 1, y1 + 3)));
            }
            return haul;
        }

        /// Finds nearest non-empty token cell for Sweeper Bots & Playtest Bot.
        public bool FindTokens(Vector3 from, out Vector3 pos, float minDist = 0f)
        {
            pos = Vector3.zero;
            if (Remaining <= 0) return false;
            job.Complete();
            var c = ToCell(from.x, from.z);
            float access = VaultLayout.AccessZ;
            int bestIdx = -1;
            float bestScore = float.MaxValue;
            // Spiral/ring sample outward for ultra-fast O(1) average lookup
            for (int rad = 1; rad <= N; rad = rad < 16 ? rad + 1 : rad < 48 ? rad + 3 : rad + 8)
            {
                int steps = math.min(64, rad * 6);
                for (int s = 0; s < steps; s++)
                {
                    float a = (s / (float)steps) * math.PI * 2f;
                    int x = math.clamp(c.x + (int)math.round(math.cos(a) * rad), 0, N - 1);
                    int y = math.clamp(c.y + (int)math.round(math.sin(a) * rad), 0, N - 1);
                    int idx = VaultLayout.Idx(x, y);
                    if (count[idx] <= 0) continue;
                    var p = VaultLayout.CellPos(x, y);
                    if (p.y >= access) continue;
                    float d = math.length(new float2(p.x - from.x, p.y - from.z));
                    if (d < minDist) continue;
                    if (d < bestScore)
                    {
                        bestScore = d;
                        bestIdx = idx;
                    }
                }
                if (bestIdx >= 0) break;
            }
            if (bestIdx < 0)
            {
                // Fallback linear scan for the very last few scattered tokens in the vault!
                for (int i = 0; i < N * N; i++)
                {
                    if (count[i] > 0 && VaultLayout.CellPos(i % N, i / N).y < access)
                    {
                        bestIdx = i;
                        break;
                    }
                }
            }
            if (bestIdx < 0) return false;
            int bx = bestIdx % N, by = bestIdx / N;
            var bp = VaultLayout.CellPos(bx, by);
            pos = new Vector3(bp.x, surf[bestIdx], bp.y);
            return true;
        }

        void Touch(int4 r)
        {
            job.Complete();
            dirty = true;
            MarkTiles(tileOn, Clip(new int4(r.x - 2, r.y - 2, r.z + 2, r.w + 2)));
            MarkTiles(tileAllow, Clip(new int4(r.x - 28, r.y - 28, r.z + 28, r.w + 28)));
            relaxing = true;
        }

        static void MarkTiles(NativeArray<byte> mask, int4 r)
        {
            for (int ty = r.y / TS; ty <= r.w / TS; ty++)
                for (int tx = r.x / TS; tx <= r.z / TS; tx++) mask[ty * TN + tx] = 1;
        }

        /// Starts the queued avalanche step on a worker thread once every gameplay script has run this frame;
        /// the next pile tick completes it. Without a render (headless bot) the tick runs it inline instead.
        void OnEnable() => RenderPipelineManager.beginContextRendering += BeginRender;
        void OnDisable() => RenderPipelineManager.beginContextRendering -= BeginRender;
        void BeginRender(ScriptableRenderContext ctx, List<Camera> cams) => ScheduleRelax();

        void ScheduleRelax()
        {
            if (!relaxQueued || !count.IsCreated) return;
            relaxQueued = false;
            relaxInFlight = true;
            spillN[0] = 0;
            job = new RelaxJob
            {
                count = count, floorH = floorH, gen = gen, tpm = TokensPerMeter, iterations = 5, churn = true,
                on = tileOn, allow = tileAllow, start = churnStart, result = relaxRes, spills = spills, spillN = spillN
            }.Schedule();
        }

        /// Settle the whole heap to the angle of repose at once (new game / older saves), so later digs only slide locally.
        void SettleAll()
        {
            var res = new NativeArray<int>(5, Allocator.TempJob);
            var sw = System.Diagnostics.Stopwatch.StartNew();
            job.Complete();
            relaxQueued = relaxInFlight = false;
            spillN[0] = MaxSpills; // full: the opening settle drops nothing visible
            for (int t = 0; t < NT; t++) tileOn[t] = tileAllow[t] = 1;
            new RelaxJob
            {
                count = count, floorH = floorH, gen = gen, tpm = TokensPerMeter, iterations = 160, churn = false,
                on = tileOn, allow = tileAllow, start = churnStart, result = res, spills = spills, spillN = spillN
            }.Run();
            res.Dispose();
            for (int t = 0; t < NT; t++) tileOn[t] = tileAllow[t] = 0;
            relaxing = false;
            Debug.Log($"[Pile] settled heap to angle of repose in {sw.ElapsedMilliseconds} ms");
        }

        static int4 Clip(int4 r) => new int4(math.max(0, r.x), math.max(0, r.y), math.min(N - 1, r.z), math.min(N - 1, r.w));

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Pile, pt); }

        void Tick()
        {
            float dt = Time.deltaTime;
            uploadAcc += dt;
            if (uploadAcc < 0.042f) return; // pushers + pile GPU texture upload run at ~24 Hz
            float stepDt = uploadAcc;
            uploadAcc = 0f;

            // Finish the avalanche step started while the last frame rendered (or run it now if nothing rendered).
            // A few sweeps per tick so a dug hole visibly pours in from the sides over a fraction of a second.
            long pt = Perf.T;
            if (relaxQueued) ScheduleRelax();
            job.Complete();
            if (relaxInFlight)
            {
                relaxInFlight = false;
                if (relaxRes[0] != 0) dirty = true;
                relaxing = relaxRes[1] > 0;
                ActiveTiles = relaxRes[1];
                if (!relaxing)
                    for (int t = 0; t < NT; t++) tileAllow[t] = 0;
                SpillFx();
            }
            Perf.Add(Perf.K.PileRelax, pt);

            pt = Perf.T;
            StepPushers(math.min(stepDt, 0.1f));
            Perf.Add(Perf.K.PileStep, pt);

            // ZERO CPU/GPU pile work when untouched, settled, and all footprint dents have faded
            if (!dirty && !hasDent && !relaxing) return;
            relaxQueued = relaxing;

            pt = Perf.T;
            var anyDent = new NativeArray<int>(1, Allocator.TempJob);
            var bj = new BuildTexJob
            {
                count = count,
                floorH = floorH,
                dent = dent,
                gen = gen,
                surf = surf,
                tex = tex,
                tpm = TokensPerMeter,
                dt = stepDt,
                anyDent = anyDent
            };
            bj.Run();
            hasDent = anyDent[0] != 0;
            anyDent.Dispose();
            Perf.Add(Perf.K.PileTex, pt);
            pt = Perf.T;

            HeightTex.SetPixelData(tex, 0);
            HeightTex.Apply(false, false);
            Perf.Add(Perf.K.PileUpload, pt);
            Version++;
            dirty = false;
        }

        static readonly int2[] Dir8 = { new int2(-1, 0), new int2(1, 0), new int2(0, -1), new int2(0, 1), new int2(-1, -1), new int2(1, -1), new int2(-1, 1), new int2(1, 1) };

        /// A few real tokens tumble over each ledge the avalanche crossed this tick.
        void SpillFx()
        {
            int ns = math.min(spillN[0], MaxSpills);
            if (ns == 0 || FlyTokens.I == null) return;
            int budget = Lite.On ? 2 : 4;
            for (int t = 0; t < budget; t++)
            {
                var e = spills[UnityEngine.Random.Range(0, ns)];
                if (e.w < TokensPerMeter * 0.02f && UnityEngine.Random.value > 0.35f) continue;
                int i = VaultLayout.Idx(e.x, e.y);
                var cp = VaultLayout.CellPos(e.x, e.y);
                var d = Dir8[e.z];
                var dir = math.normalize(new float3(d.x, 0f, d.y));
                var pos = new Vector3(cp.x + dir.x * 0.12f + UnityEngine.Random.Range(-0.1f, 0.1f), surf[i] + 0.12f, cp.y + dir.z * 0.12f + UnityEngine.Random.Range(-0.1f, 0.1f));
                var vel = (Vector3)(dir * UnityEngine.Random.Range(0.7f, 1.6f)) + Vector3.up * UnityEngine.Random.Range(0.1f, 0.7f);
                FlyTokens.I.SpawnFall(pos, vel, VaultLayout.TierAt(pos.z), IsJackpot(pos));
            }
        }

        /// Moves every pusher along its stroke. Advancing faces shove the tokens below their top into the row in front
        /// (the avalanche then carries them over the ledge); retreating faces drop whatever rode on top back onto the deck.
        void StepPushers(float dt)
        {
            int M = VaultLayout.PusherModules;
            float tpm = TokensPerMeter;
            for (int l = 0; l < VaultLayout.Levels; l++)
            {
                float deck = VaultLayout.LevelY(l), top = deck + VaultLayout.PusherH;
                for (int m = 0; m < M; m++)
                {
                    if (!VaultLayout.HasPusher(l, m)) continue;
                    int k = l * M + m;
                    float face = VaultLayout.PusherFace[k];
                    float ph = math.frac(pusherPhase[k] + dt / VaultLayout.PusherPeriod);
                    float next = VaultLayout.PusherFaceAt(l, ph);
                    float mx = VaultLayout.PusherModuleX[m];
                    int x0 = math.max(0, (int)math.ceil((mx - VaultLayout.PusherHalfW + VaultLayout.Half) / VaultLayout.Cell - 0.5f));
                    int x1 = math.min(N - 1, (int)math.floor((mx + VaultLayout.PusherHalfW + VaultLayout.Half) / VaultLayout.Cell - 0.5f));
                    // Row whose centre is the first one in front of the face
                    int rowAt(float z) => math.clamp((int)math.ceil((z + VaultLayout.Half) / VaultLayout.Cell - 0.5f), 0, N - 1);
                    int r0 = rowAt(face), r1 = rowAt(next);
                    if (next > face)
                    {
                        // Stalled while buried: too many tokens heaped above the top right in front of the face
                        float above = 0f;
                        for (int x = x0; x <= x1; x++)
                        {
                            int i = VaultLayout.Idx(x, r0);
                            above += math.max(0f, floorH[i] + count[i] / tpm - top);
                        }
                        bool jam = above / (x1 - x0 + 1) > JamDepth;
                        PusherJammed[k] = jam;
                        if (jam) continue;
                        long shoved = 0;
                        for (int y = r0; y < r1 && y + 1 < N; y++)
                        {
                            for (int x = x0; x <= x1; x++)
                            {
                                int i = VaultLayout.Idx(x, y);
                                if (floorH[i] >= top) continue;
                                int c = count[i];
                                int below = math.min(c, (int)((top - floorH[i]) * tpm));
                                floorH[i] = top;
                                if (below > 0)
                                {
                                    count[i] = c - below;
                                    count[i + N] += below;
                                    gen[i] = (byte)(gen[i] + 1);
                                    gen[i + N] = (byte)(gen[i + N] + 1);
                                    shoved += below;
                                }
                                else if (c == 0) surf[i] = top;
                            }
                        }
                        if (shoved > 0)
                        {
                            Touch(new int4(x0 - 1, r0 - 1, x1 + 1, r1 + 2));
                            if (FlyTokens.I && shoved > tpm * 0.6f && UnityEngine.Random.value < 0.6f)
                            {
                                var p = new Vector3(UnityEngine.Random.Range(mx - 3.5f, mx + 3.5f), top + 0.1f, next + 0.2f);
                                FlyTokens.I.SpawnFall(p, new Vector3(UnityEngine.Random.Range(-0.3f, 0.3f), UnityEngine.Random.Range(0.6f, 1.4f), UnityEngine.Random.Range(0.8f, 1.6f)), l, false);
                            }
                        }
                    }
                    else
                    {
                        PusherJammed[k] = false;
                        bool any = false;
                        for (int y = r1; y < r0; y++)
                        {
                            for (int x = x0; x <= x1; x++)
                            {
                                int i = VaultLayout.Idx(x, y);
                                if (floorH[i] <= baseFloor[i]) continue;
                                floorH[i] = baseFloor[i];
                                if (count[i] > 0) any = true;
                                else surf[i] = baseFloor[i];
                            }
                        }
                        if (any) Touch(new int4(x0 - 1, r1 - 1, x1 + 1, r0 + 1));
                    }
                    pusherPhase[k] = ph;
                    VaultLayout.PusherFace[k] = next;
                }
            }
        }

        public void FlushImmediate()
        {
            job.Complete();
            var anyDent = new NativeArray<int>(1, Allocator.TempJob);
            new BuildTexJob
            {
                count = count,
                floorH = floorH,
                dent = dent,
                gen = gen,
                surf = surf,
                tex = tex,
                tpm = TokensPerMeter,
                dt = 0.016f,
                anyDent = anyDent
            }.Run();
            hasDent = anyDent[0] != 0;
            anyDent.Dispose();
            HeightTex.SetPixelData(tex, 0);
            HeightTex.Apply(false, false);
            Version++;
            dirty = false;
        }

        public byte[] SaveBytes()
        {
            job.Complete();
            var bytes = new byte[count.Length * 4];
            Buffer.BlockCopy(count.ToArray(), 0, bytes, 0, bytes.Length);
            return bytes;
        }

        public void LoadBytes(byte[] bytes)
        {
            if (bytes == null || bytes.Length != count.Length * 4) return;
            job.Complete();
            var arr = new int[count.Length];
            Buffer.BlockCopy(bytes, 0, arr, 0, bytes.Length);
            long rem = 0;
            for (int i = 0; i < arr.Length; i++)
            {
                count[i] = math.max(0, arr[i]);
                dent[i] = 0;
                rem += count[i];
            }
            Remaining = rem;
            Touch(new int4(0, 0, N - 1, N - 1));
            SettleAll();
            FlushImmediate();
        }

        /// Sandpile avalanche: any cell steeper than the angle of repose to one of its 8 neighbours sheds tokens
        /// downhill (split by how far past the limit each neighbour is) until the region settles.
        [BurstCompile(FloatMode = FloatMode.Fast)]
        struct RelaxJob : IJob
        {
            public NativeArray<int> count;
            [ReadOnly] public NativeArray<float> floorH;
            public NativeArray<byte> gen;
            public float tpm;
            public int iterations;
            public bool churn;
            public NativeArray<byte> on;     // tiles to relax (in: still sliding or touched; out: still sliding)
            [ReadOnly] public NativeArray<byte> allow; // tiles a slide may spread into
            public NativeArray<int> start;   // churn snapshot of every tile this step reached
            public NativeArray<int> result;  // [0] = anything moved, [1] = tiles still sliding
            public NativeArray<int4> spills; // (x, y, direction, tokens) of moves over a ledge
            public NativeArray<int> spillN;

            public void Execute()
            {
                float s1 = VaultLayout.Cell * Repose, s2 = s1 * 1.41421356f;
                float inv = 1f / tpm;
                var off = new NativeArray<int>(8, Allocator.Temp);
                off[0] = -1; off[1] = 1; off[2] = -N; off[3] = N; off[4] = -N - 1; off[5] = -N + 1; off[6] = N - 1; off[7] = N + 1;
                var ex = new NativeArray<float>(8, Allocator.Temp);
                var next = new NativeArray<byte>(NT, Allocator.Temp);
                var seen = new NativeArray<byte>(NT, Allocator.Temp);
                result[0] = 0;
                if (churn)
                    for (int t = 0; t < NT; t++)
                        if (on[t] != 0) { seen[t] = 1; Snap(t); }

                for (int it = 0; it < iterations; it++)
                {
                    bool moved = false;
                    for (int t = 0; t < NT; t++) next[t] = 0;
                    // alternate sweep directions so slides don't drift in one direction
                    bool up = (it & 1) == 0, right = (it & 2) == 0;
                    for (int tyy = 0; tyy < TN; tyy++)
                    {
                        int ty = up ? tyy : TN - 1 - tyy;
                        for (int txx = 0; txx < TN; txx++)
                        {
                            int tx = right ? txx : TN - 1 - txx;
                            int tile = ty * TN + tx;
                            if (on[tile] == 0) continue;
                            int cx0 = math.max(1, tx * TS), cx1 = math.min(N - 2, tx * TS + TS - 1);
                            int cy0 = math.max(1, ty * TS), cy1 = math.min(N - 2, ty * TS + TS - 1);
                            for (int yy = 0; yy <= cy1 - cy0; yy++)
                            {
                                int y = up ? cy0 + yy : cy1 - yy;
                                for (int xx = 0; xx <= cx1 - cx0; xx++)
                                {
                                    int x = right ? cx0 + xx : cx1 - xx;
                                    int i = y * N + x;
                                    int ci = count[i];
                                    if (ci <= 0) continue;
                                    float fi = floorH[i];
                                    float hi = fi + ci * inv;
                                    int n = 0;
                                    for (int k = 0; k < 8; k++)
                                    {
                                        int ni = i + off[k];
                                        float hn = floorH[ni] + count[ni] * inv;
                                        // Coins stack flat on a deck: over a ledge they only tip once they pile past the lip
                                        if (fi - floorH[ni] > LedgeDrop) hn = math.max(hn, fi + LedgeHold);
                                        float e = hi - hn - (k < 4 ? s1 : s2);
                                        ex[k] = e;
                                        if (e > 0f) n++;
                                    }
                                    if (n == 0) continue;
                                    // moving e/(n+1) to each low neighbour brings a lone neighbour exactly to the limit
                                    float share = tpm / (n + 1f);
                                    int left = ci;
                                    for (int k = 0; k < 8 && left > 0; k++)
                                    {
                                        if (ex[k] <= 0f) continue;
                                        int m = math.min(left, (int)(ex[k] * share));
                                        if (m <= 0) continue;
                                        int ni = i + off[k];
                                        int nt = (ni / N / TS) * TN + (ni % N) / TS;
                                        if (churn && seen[nt] == 0) { seen[nt] = 1; Snap(nt); }
                                        count[ni] += m;
                                        left -= m;
                                        if (fi - floorH[ni] > LedgeDrop && spillN[0] < spills.Length)
                                        {
                                            spills[spillN[0]] = new int4(x, y, k, m);
                                            spillN[0]++;
                                        }
                                    }
                                    if (left == ci) continue;
                                    count[i] = left;
                                    moved = true;
                                    // this cell and its 8 neighbours may now be unstable: wake every tile they touch
                                    int lx = x - tx * TS, ly = y - ty * TS;
                                    int ax0 = lx == 0 ? -1 : 0, ax1 = lx == TS - 1 ? 1 : 0;
                                    int ay0 = ly == 0 ? -1 : 0, ay1 = ly == TS - 1 ? 1 : 0;
                                    for (int dy = ay0; dy <= ay1; dy++)
                                        for (int dx = ax0; dx <= ax1; dx++)
                                        {
                                            int ux = tx + dx, uy = ty + dy;
                                            if (ux < 0 || uy < 0 || ux >= TN || uy >= TN) continue;
                                            int u = uy * TN + ux;
                                            if (u == tile || allow[u] != 0) next[u] = 1;
                                        }
                                }
                            }
                        }
                    }
                    for (int t = 0; t < NT; t++) on[t] = moved ? next[t] : (byte)0;
                    if (!moved) break;
                    result[0] = 1;
                }
                int still = 0;
                for (int t = 0; t < NT; t++) still += on[t];
                result[1] = still;

                if (churn && result[0] != 0)
                {
                    // Re-spin the visible tokens of any cell whose surface moved by about a token's thickness
                    float layer = 0.05f * tpm;
                    for (int t = 0; t < NT; t++)
                    {
                        if (seen[t] == 0) continue;
                        int bx = (t % TN) * TS, by = (t / TN) * TS;
                        for (int y = by; y < by + TS; y++)
                            for (int x = bx; x < bx + TS; x++)
                            {
                                int i = y * N + x;
                                if (math.abs(count[i] - start[i]) > layer) gen[i] = (byte)((gen[i] + 1) & 255);
                            }
                    }
                }
                off.Dispose(); ex.Dispose(); next.Dispose(); seen.Dispose();
            }

            void Snap(int t)
            {
                int bx = (t % TN) * TS, by = (t / TN) * TS;
                for (int y = by; y < by + TS; y++)
                    for (int x = bx; x < bx + TS; x++) start[y * N + x] = count[y * N + x];
            }
        }

        [BurstCompile(FloatMode = FloatMode.Fast)]
        struct BuildTexJob : IJob
        {
            [ReadOnly] public NativeArray<int> count;
            [ReadOnly] public NativeArray<float> floorH;
            public NativeArray<float> dent;
            [ReadOnly] public NativeArray<byte> gen;
            public NativeArray<float> surf;
            public NativeArray<float4> tex;
            public float tpm, dt;
            public NativeArray<int> anyDent;

            public void Execute()
            {
                float decay = math.exp(-dt * 4.5f);
                int active = 0;
                for (int i = 0; i < N * N; i++)
                {
                    float d = dent[i] * decay;
                    if (d < 0.002f) d = 0f;
                    else active = 1;
                    dent[i] = d;
                    int c = count[i];
                    float fh = floorH[i];
                    float h = c > 0 ? fh + math.max(0.03f, c / tpm - d) : fh;
                    surf[i] = h;
                    tex[i] = new float4(h, fh, c, gen[i]);
                }
                anyDent[0] = active;
            }
        }
    }
}
