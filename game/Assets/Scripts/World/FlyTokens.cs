using System;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Rendering;

namespace OBT
{
    /// Loose-token physics and collection animation.
    /// Every loose token is a real rigid disc (44 cm x 5.2 cm, proper inertia tensor) simulated in a Burst job:
    ///   - rim-point contacts against the live dig heightfield (tumbling, rolling, Euler-disc wobble, settling)
    ///   - token-vs-token cylinder contacts with friction so loose tokens stack and shove instead of overlapping
    ///   - sleeping, waking when the pile is dug out from under them, then sinking back into the heap
    /// Collected tokens burst out physically, then home into the bag with a swirl, face the camera, shrink and
    /// "clink" in; magnet/vortex tokens spiral into the muzzle; deposits arc into the machine tray and slide in.
    public class FlyTokens : MonoBehaviour
    {
        public static FlyTokens I { get; private set; }
        public Mesh tokenMesh;
        public Material tokenMat;

        /// Tokens that reached the bag this frame (HUD pulse + clink combo read this).
        public static int Arrived { get; private set; }
        public static int ArrivedJackpot { get; private set; }

        public const byte Off = 0, Free = 1, Collect = 2, Helix = 3, Deposit = 4, Sink = 5;
        const byte FJackpot = 1, FSleep = 2, FFloor = 4;

        public struct Coin
        {
            public float3 p, v, w, target, v0;
            public quaternion q;
            public float age, life, delay, rest, scale, floorY, helixA, helixR, sinkT;
            public byte mode, tier, flags;
            public int seed;
        }

        int max;
        NativeArray<Coin> coins;
        NativeArray<int> head, next, events;
        Matrix4x4[] mats;
        Vector4[] styles;
        MaterialPropertyBlock mpb;
        Material instMat;
        int cursor, seedCounter = 1, combo;
        float comboT, clinkT;

        static readonly int InstStyleId = Shader.PropertyToID("_InstStyle");
        // False under -nographics (headless bot runs), where DrawMeshInstanced throws every frame.
        // Read in Awake: Unity forbids SystemInfo calls from field initializers.
        bool canInstance;
        static float R => PileRenderer.TokenRadius;

        void Awake()
        {
            I = this;
            canInstance = SystemInfo.supportsInstancing;
            mpb = new MaterialPropertyBlock();
            max = Lite.On ? 160 : 320;
            coins = new NativeArray<Coin>(max, Allocator.Persistent);
            head = new NativeArray<int>(CoinStep.HashSize, Allocator.Persistent);
            next = new NativeArray<int>(max, Allocator.Persistent);
            events = new NativeArray<int>(4, Allocator.Persistent);
            mats = new Matrix4x4[max];
            styles = new Vector4[max];
        }

        void Start()
        {
            if (tokenMat)
            {
                instMat = new Material(tokenMat) { enableInstancing = true };
                instMat.EnableKeyword("_SOLO_ON");
                instMat.SetVector("_SoloStyle", Vector4.zero);
            }
        }

        void OnDestroy()
        {
            if (instMat) Destroy(instMat);
            if (coins.IsCreated) { coins.Dispose(); head.Dispose(); next.Dispose(); events.Dispose(); }
        }

        bool Skip => In.Bot && !Smoke.On;

        public int LastDrawn;
        public Vector3 LastFirst;

        int Alloc()
        {
            // Prefer a free slot, then the oldest resting token, then simply the oldest
            int best = -1;
            float bestAge = -1f;
            for (int k = 0; k < max; k++)
            {
                int i = (cursor + k) % max;
                var c = coins[i];
                if (c.mode == Off) { best = i; break; }
                float score = (c.flags & FSleep) != 0 || c.mode == Sink ? c.age + 1000f : c.mode == Free ? c.age : -1f;
                if (score > bestAge) { bestAge = score; best = i; }
            }
            if (best < 0) best = cursor % max;
            cursor = best + 1;
            return best;
        }

        static float Surface(float x, float z)
        {
            return Player.GroundAt(x, z);
        }

        /// A scoop that touches any jackpot cell is flagged jackpot as a whole; drawing every coin of its burst as pulsing
        /// jackpot gold turned each big late-game scoop into a solid pale-gold cloud that hid the shelf's alloy colour.
        /// One in three still shows the gold.
        static bool Gold(bool jackpot, int i) => jackpot && i % 3 == 0;

        Coin Make(byte mode, float3 p, int tier, bool jackpot)
        {
            return new Coin
            {
                mode = mode,
                p = p,
                q = UnityEngine.Random.rotationUniform,
                w = UnityEngine.Random.onUnitSphere * UnityEngine.Random.Range(8f, 22f),
                tier = (byte)math.clamp(tier, 0, 5),
                flags = jackpot ? FJackpot : (byte)0,
                seed = (seedCounter++ * 73) & 4095,
                scale = UnityEngine.Random.Range(0.97f, 1.03f),
                life = 8f
            };
        }

        /// Tokens burst out of the scoop, tumble for a beat, then home into the bag.
        public void SpawnToPlayer(Vector3 from, int count, int tier, bool jackpot, float spread = 0.35f, float popUp = 2.6f)
        {
            if (Skip) return;
            int n = Mathf.Clamp(Mathf.RoundToInt(count * 0.7f), 1, Lite.On ? 10 : 18);
            var cam = Player.I && Player.I.cam ? Player.I.cam.transform : null;
            Vector3 toCam = cam ? Vector3.ProjectOnPlane(cam.position - from, Vector3.up).normalized : Vector3.zero;
            for (int i = 0; i < n; i++)
            {
                Vector2 ring = UnityEngine.Random.insideUnitCircle * spread;
                float x = from.x + ring.x, z = from.z + ring.y;
                // `from.y` is the heap surface before the scoop, so tokens visibly lift out of the dig instead of the hole
                float y = Mathf.Max(Surface(x, z), from.y) + R * 0.35f + UnityEngine.Random.Range(0f, 0.1f);
                var c = Make(Collect, new float3(x, y, z), tier, Gold(jackpot, i));
                float up = popUp * UnityEngine.Random.Range(0.95f, 1.35f);
                c.v = new float3(ring.x * 2.0f + toCam.x * 0.7f + UnityEngine.Random.Range(-0.5f, 0.5f), up,
                                 ring.y * 2.0f + toCam.z * 0.7f + UnityEngine.Random.Range(-0.5f, 0.5f));
                // A short ballistic pop, then each token peels off in turn so the haul streams in
                c.delay = UnityEngine.Random.Range(0.2f, 0.28f) + i * 0.028f;
                c.helixA = UnityEngine.Random.Range(-1f, 1f);
                c.helixR = 0f;
                c.life = c.delay + 2.0f;
                coins[Alloc()] = c;
            }
        }

        /// Loose tokens knocked out around a crater or kicked by boots: pure physics, then they settle and sink.
        public void SpawnAvalanche(Vector3 center, float radius, int count, int tier, bool jackpot, float impulse = 2.2f)
        {
            if (Skip) return;
            int n = Mathf.Clamp(Mathf.RoundToInt(count * 0.5f), 1, Lite.On ? 8 : 16);
            for (int i = 0; i < n; i++)
            {
                float ang = UnityEngine.Random.Range(0f, Mathf.PI * 2f);
                float r = UnityEngine.Random.Range(radius * 0.3f, radius * 1.05f);
                float x = center.x + Mathf.Cos(ang) * r, z = center.z + Mathf.Sin(ang) * r;
                var c = Make(Free, new float3(x, Surface(x, z) + R + 0.03f, z), tier, Gold(jackpot, i));
                c.v = new float3(Mathf.Cos(ang) * impulse * UnityEngine.Random.Range(0.4f, 1.1f),
                                 impulse * UnityEngine.Random.Range(0.55f, 1.3f),
                                 Mathf.Sin(ang) * impulse * UnityEngine.Random.Range(0.4f, 1.1f));
                c.life = UnityEngine.Random.Range(5f, 8f);
                coins[Alloc()] = c;
            }
        }

        /// A loose token tumbling off a ledge, a pusher face or the drop chute: plain physics, then it settles and sinks.
        public void SpawnFall(Vector3 pos, Vector3 vel, int tier, bool jackpot = false, float life = 0f)
        {
            if (Skip) return;
            var c = Make(Free, pos, tier, jackpot);
            c.v = vel;
            c.life = life > 0f ? life : UnityEngine.Random.Range(3.5f, 5.5f);
            coins[Alloc()] = c;
        }

        /// Magnet / vortex: tokens jump off the heap and spiral into the tool muzzle.
        public void SpawnHelix(Vector3 from, int count, int tier, bool jackpot, float funnelRadius = 0.65f)
        {
            if (Skip) return;
            int n = Mathf.Clamp(Mathf.RoundToInt(count * 0.45f), 1, 9);
            for (int i = 0; i < n; i++)
            {
                Vector2 off = UnityEngine.Random.insideUnitCircle * funnelRadius;
                float x = from.x + off.x, z = from.z + off.y;
                var c = Make(Helix, new float3(x, Surface(x, z) + R * 0.5f, z), tier, Gold(jackpot, i));
                c.v = new float3(off.x * 1.5f, UnityEngine.Random.Range(2.2f, 3.6f), off.y * 1.5f);
                c.delay = UnityEngine.Random.Range(0.05f, 0.14f);
                c.helixA = UnityEngine.Random.Range(0f, Mathf.PI * 2f);
                c.helixR = UnityEngine.Random.Range(0.18f, Mathf.Max(0.2f, funnelRadius));
                c.life = c.delay + 1.2f;
                coins[Alloc()] = c;
            }
        }

        /// Tokens pour from the bag in a ballistic arc, land in the tray / chute and slide into the machine.
        public void SpawnArc(Vector3 from, Vector3 to, int count, int tier, bool jackpot)
        {
            if (Skip) return;
            int n = Mathf.Clamp(count, 1, 10);
            for (int i = 0; i < n; i++)
            {
                var c = Make(Deposit, (float3)(from + UnityEngine.Random.insideUnitSphere * 0.12f), tier, Gold(jackpot, i));
                c.target = (float3)(to + new Vector3(UnityEngine.Random.Range(-0.3f, 0.3f), 0f, UnityEngine.Random.Range(-0.12f, 0.12f)));
                float dur = UnityEngine.Random.Range(0.32f, 0.46f) + i * 0.03f;
                float3 d = c.target + new float3(0, R * 0.35f, 0) - c.p;
                c.v = new float3(d.x / dur, (d.y + 0.5f * CoinStep.G * dur * dur) / dur, d.z / dur);
                c.floorY = to.y;
                c.delay = dur;
                c.life = dur + UnityEngine.Random.Range(0.7f, 1.0f);
                c.w = UnityEngine.Random.onUnitSphere * UnityEngine.Random.Range(10f, 18f);
                coins[Alloc()] = c;
            }
        }

        void LateUpdate() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Fly, pt); }

        void Tick()
        {
            Arrived = 0;
            ArrivedJackpot = 0;
            if (!tokenMesh || !instMat || Skip) return;
            float dt = Mathf.Min(Time.deltaTime, 0.05f);
            if (dt <= 0f) return;

            var cam = Player.I && Player.I.cam ? Player.I.cam.transform : (Camera.main ? Camera.main.transform : null);
            float3 camPos = cam ? (float3)cam.position : float3.zero;
            // The bag sits low and centred on screen, matching the BAG card in the HUD
            float3 bag = cam ? (float3)(cam.position + cam.forward * 0.95f - cam.up * 0.62f) : float3.zero;
            float3 camRight = cam ? (float3)cam.right : new float3(1, 0, 0), camUp = cam ? (float3)cam.up : new float3(0, 1, 0);
            float3 muzzle = ViewModel.I ? (float3)ViewModel.I.MuzzlePos : bag;

            var pile = Pile.I;
            bool hasPile = pile && pile.surf.IsCreated;
            events[0] = events[1] = 0;
            new CoinStep
            {
                coins = coins,
                head = head,
                next = next,
                events = events,
                surf = hasPile ? pile.surf : default,
                hasPile = hasPile,
                dt = dt,
                bag = bag,
                muzzle = muzzle,
                camPos = camPos,
                camRight = camRight,
                camUp = camUp,
                R = R,
                T = PileRenderer.TokenThick,
                lobbyZ = VaultLayout.LobbyFrontZ
            }.Run();

            Arrived = events[0];
            ArrivedJackpot = events[1];
            if (Arrived > 0) OnArrive(Arrived, ArrivedJackpot > 0);
            comboT -= dt;
            if (comboT <= 0f) combo = 0;

            // Under an overlay screen the world is a frozen snapshot: keep simulating, skip building the draw
            if (Ui.WorldFrozen) { LastDrawn = 0; return; }
            int drawN = 0;
            var vfx = Vfx.I;
            float glintRate = Lite.On ? 7f : 12f; // per flying coin per second; more just pins the glitter system at its cap
            for (int i = 0; i < max; i++)
            {
                var c = coins[i];
                if (c.mode == Off) continue;
                float sc = c.scale, glow = 0f;
                if (c.mode == Collect)
                {
                    float u = c.age > c.delay && c.helixR > 0f ? math.saturate((c.age - c.delay) / c.helixR) : 0f;
                    // swell slightly as it leaves the heap, then shrink into the bag
                    sc *= (1f + 0.12f * math.sin(math.saturate(c.age / math.max(c.delay, 0.01f)) * math.PI) * (u <= 0f ? 1f : 0f))
                          * math.lerp(1f, 0.38f, math.smoothstep(0.55f, 1f, u));
                    glow = math.lerp(0.18f, 1f, math.smoothstep(0.1f, 0.9f, u));
                    if (u > 0.04f && u < 0.92f && vfx && UnityEngine.Random.value < dt * glintRate)
                    {
                        bool jp = (c.flags & FJackpot) != 0;
                        vfx.Glint((Vector3)(c.p - c.v * 0.012f) + UnityEngine.Random.insideUnitSphere * 0.08f,
                                  (Vector3)(c.v * 0.12f) + UnityEngine.Random.insideUnitSphere * 0.25f,
                                  jp ? new Color(1f, 0.55f, 0.25f) : new Color(1f, 0.86f, 0.45f),
                                  UnityEngine.Random.Range(0.035f, 0.07f) * math.lerp(1f, 0.6f, u));
                    }
                }
                else if (c.mode == Helix && c.age > c.delay)
                {
                    sc *= math.lerp(0.35f, 1f, math.saturate((math.distance(c.p, muzzle) - 0.15f) / 0.9f));
                    glow = 0.4f;
                }
                else if (c.mode == Deposit)
                {
                    // pour out of the bag: start small near the camera and grow to full size on the way to the tray
                    sc *= math.lerp(0.35f, 1f, math.smoothstep(0f, 0.22f, c.age));
                    glow = 0.25f;
                }
                else if (c.mode == Sink)
                    sc *= math.lerp(1f, 0.85f, math.saturate(c.sinkT / 0.5f));
                mats[drawN] = Matrix4x4.TRS(c.p, c.q, Vector3.one * sc);
                styles[drawN] = new Vector4(c.tier, (c.flags & FJackpot) != 0 ? 1f : 0f, c.seed, 1f + glow);
                drawN++;
            }
            LastDrawn = drawN;
            if (drawN > 0) LastFirst = mats[0].GetColumn(3);
            if (drawN > 0 && canInstance)
            {
                mpb.SetVectorArray(InstStyleId, styles);
                Graphics.DrawMeshInstanced(tokenMesh, 0, instMat, mats, drawN, mpb,
                    Lite.On || Settings.Shadows == 0 ? ShadowCastingMode.Off : ShadowCastingMode.On, true);
            }
        }

        void OnArrive(int n, bool jackpot)
        {
            combo += n;
            comboT = 0.45f;
            if (Time.unscaledTime >= clinkT)
            {
                clinkT = Time.unscaledTime + 0.045f;
                float pitch = 0.92f + Mathf.Min(combo, 24) * 0.022f;
                Sfx.Play(jackpot ? "perfect" : "clink", jackpot ? 0.45f : 0.5f, 0.05f, pitch);
            }
        }

        [BurstCompile(FloatMode = FloatMode.Fast)]
        public struct CoinStep : IJob
        {
            public const int HashSize = 1024;
            public const float G = 13.5f;
            const float Cell = 0.5f;

            public NativeArray<Coin> coins;
            public NativeArray<int> head, next, events;
            [ReadOnly] public NativeArray<float> surf;
            public bool hasPile;
            public float dt, R, T, lobbyZ;
            public float3 bag, muzzle, camPos, camRight, camUp;

            // Body-space inverse inertia of a solid disc (unit mass), axis = local Y
            float3 InvI => new float3(12f / (3f * R * R + T * T), 2f / (R * R), 12f / (3f * R * R + T * T));

            float3 ApplyInvI(quaternion q, float3 v)
            {
                float3 l = math.mul(math.inverse(q), v) * InvI;
                return math.mul(q, l);
            }

            float Ground(float x, float z)
            {
                if (math.abs(x) < 32f && math.abs(z) < 32f)
                {
                    if (!hasPile) return 0f;
                    float fx = (x + 32f) / 0.25f - 0.5f, fz = (z + 32f) / 0.25f - 0.5f;
                    int x0 = math.clamp((int)math.floor(fx), 0, 255), z0 = math.clamp((int)math.floor(fz), 0, 255);
                    int x1 = math.min(x0 + 1, 255), z1 = math.min(z0 + 1, 255);
                    float tx = math.saturate(fx - x0), tz = math.saturate(fz - z0);
                    return math.lerp(math.lerp(surf[z0 * 256 + x0], surf[z0 * 256 + x1], tx),
                                     math.lerp(surf[z1 * 256 + x0], surf[z1 * 256 + x1], tx), tz);
                }
                if (z < lobbyZ && math.abs(x) < 16f) return 0f; // lobby floor
                return 6f; // outer walls
            }

            float GroundAt(in Coin c, float x, float z)
            {
                float g = Ground(x, z);
                if ((c.flags & FFloor) != 0 && math.lengthsq(new float2(x, z) - c.target.xz) < 0.75f * 0.75f) g = math.max(g, c.floorY);
                return g;
            }

            float3 GroundNormal(in Coin c, float x, float z)
            {
                const float e = 0.14f;
                float hl = GroundAt(c, x - e, z), hr = GroundAt(c, x + e, z), hd = GroundAt(c, x, z - e), hu = GroundAt(c, x, z + e);
                return math.normalize(new float3(hl - hr, 2f * e, hd - hu));
            }

            static int Hash(int3 k) => ((k.x * 73856093) ^ (k.y * 19349663) ^ (k.z * 83492791)) & (HashSize - 1);

            public void Execute()
            {
                int steps = math.clamp((int)math.ceil(dt * 150f), 1, 5);
                float h = dt / steps;
                for (int s = 0; s < steps; s++)
                {
                    for (int i = 0; i < coins.Length; i++)
                    {
                        var c = coins[i];
                        if (c.mode == Off) continue;
                        if (s == 0)
                        {
                            c.age += dt;
                            if (c.age >= c.life && c.mode != Sink) { c.mode = Sink; c.sinkT = 0f; c.flags |= FSleep; }
                        }
                        switch (c.mode)
                        {
                            case Free: StepBody(ref c, h); break;
                            case Collect:
                                if (c.age < c.delay) StepBody(ref c, h);
                                else if (Swoosh(ref c, h)) { events[0] = events[0] + 1; if ((c.flags & FJackpot) != 0) events[1] = events[1] + 1; c.mode = Off; }
                                break;
                            case Helix:
                                if (c.age < c.delay) StepBody(ref c, h);
                                else if (Spiral(ref c, h)) { events[0] = events[0] + 1; if ((c.flags & FJackpot) != 0) events[1] = events[1] + 1; c.mode = Off; }
                                break;
                            case Deposit:
                                if (c.age < c.delay)
                                {
                                    c.v.y -= G * h;
                                    c.p += c.v * h;
                                    Spin(ref c, h);
                                }
                                else
                                {
                                    c.mode = Free;
                                    c.flags |= FFloor;
                                    StepBody(ref c, h);
                                }
                                break;
                            case Sink:
                                if (s == 0)
                                {
                                    c.sinkT += dt;
                                    c.p.y -= dt * (T * 2.2f);
                                    if (c.sinkT > 0.5f) c.mode = Off;
                                }
                                break;
                        }
                        coins[i] = c;
                    }
                    Collide();
                }
            }

            void Spin(ref Coin c, float h)
            {
                float a = math.length(c.w);
                if (a > 1e-4f) c.q = math.normalize(math.mul(quaternion.AxisAngle(c.w / a, a * h), c.q));
            }

            void StepBody(ref Coin c, float h)
            {
                if ((c.flags & FSleep) != 0)
                {
                    // Wake if the heap was dug out from under a resting token
                    if (GroundAt(c, c.p.x, c.p.z) < c.p.y - T * 0.5f - 0.18f) { c.flags = (byte)(c.flags & ~FSleep); c.rest = 0f; }
                    else
                    {
                        c.rest += h;
                        if (c.rest > 2.4f && c.mode == Free) { c.mode = Sink; c.sinkT = 0f; }
                        return;
                    }
                }
                c.v.y -= G * h;
                c.v *= math.exp(-0.12f * h);
                c.w *= math.exp(-0.5f * h);
                c.p += c.v * h;
                Spin(ref c, h);

                // Rim contacts: 8 points around both faces of the disc
                float3 ax = math.mul(c.q, new float3(1, 0, 0)), ay = math.mul(c.q, new float3(0, 1, 0)), az = math.mul(c.q, new float3(0, 0, 1));
                float deepest = 0f;
                float3 deepN = new float3(0, 1, 0);
                int touching = 0;
                // One ground normal per disc per step: the rim spans less than two heightfield cells
                float3 n = default;
                bool haveN = false;
                for (int k = 0; k < 16; k++)
                {
                    float th = (k & 7) * (math.PI / 4f) + ((k >> 3) == 0 ? 0f : math.PI / 8f);
                    float side = (k >> 3) == 0 ? 0.5f : -0.5f;
                    float3 r = (ax * math.cos(th) + az * math.sin(th)) * R + ay * (T * side);
                    float3 x = c.p + r;
                    float g = GroundAt(c, x.x, x.z);
                    float d = g - x.y;
                    if (d <= 0f) continue;
                    if (!haveN) { n = GroundNormal(c, c.p.x, c.p.z); haveN = true; }
                    float dn = d * n.y;
                    touching++;
                    if (dn > deepest) { deepest = dn; deepN = n; }
                    float3 vrel = c.v + math.cross(c.w, r);
                    float vn = math.dot(vrel, n);
                    if (vn >= 0f) continue;
                    float3 rn = math.cross(r, n);
                    float k1 = 1f + math.dot(n, math.cross(ApplyInvI(c.q, rn), r));
                    float e = vn < -1.2f ? 0.32f : 0f;
                    float j = -(1f + e) * vn / k1;
                    float3 vt = vrel - vn * n;
                    float vtl = math.length(vt);
                    float3 imp = n * j;
                    if (vtl > 1e-4f)
                    {
                        float3 t = vt / vtl;
                        float3 rt = math.cross(r, t);
                        float kt = 1f + math.dot(t, math.cross(ApplyInvI(c.q, rt), r));
                        float jt = math.min(vtl / kt, 0.5f * j);
                        imp -= t * jt;
                    }
                    c.v += imp;
                    c.w += ApplyInvI(c.q, math.cross(r, imp));
                }
                if (deepest > 0f) c.p += deepN * deepest * 0.85f;
                if (touching > 0)
                {
                    // Rolling resistance so wobbling tokens eventually lie down flat
                    c.w *= math.exp(-2.2f * h);
                    if (math.lengthsq(c.v) < 0.012f && math.lengthsq(c.w) < 0.5f) c.rest += h;
                    else c.rest = 0f;
                    if (c.rest > 0.35f && c.mode == Free)
                    {
                        c.flags |= FSleep;
                        c.v = 0; c.w = 0;
                        c.rest = 0f;
                    }
                }
                // Keep tokens inside the vault
                if (c.p.z > -32f && math.abs(c.p.x) > 31.7f) { c.p.x = math.sign(c.p.x) * 31.7f; c.v.x *= -0.3f; }
                if (c.p.z > 31.7f) { c.p.z = 31.7f; c.v.z *= -0.3f; }
            }

            /// Collect flight: a Hermite curve from wherever the pop left the token (keeping its velocity, so there is
            /// no snap) into the bag, accelerating at the end, with a gentle sideways bow so a haul fans out and streams.
            /// The bag end is re-read every frame, so the curve follows the camera while the player keeps moving.
            public static float FlightTime(float dist) => math.clamp(0.30f + dist * 0.055f, 0.36f, 0.62f);
            bool Swoosh(ref Coin c, float h)
            {
                if (c.helixR <= 0f)
                {
                    c.target = c.p;
                    c.v0 = c.v;
                    c.helixR = FlightTime(math.distance(c.p, bag));
                }
                float D = c.helixR;
                float u = math.saturate((c.age - c.delay) / D);
                float3 p0 = c.target, p1 = bag;
                float3 chord = p1 - p0;
                float3 m0 = c.v0 * D;
                float ml = math.length(m0), cl = math.length(chord);
                if (ml > cl * 0.8f) m0 *= cl * 0.8f / ml;
                // arrive from above, dropping into the bag
                float3 m1 = chord * 1.5f - camUp * cl * 0.5f;
                float u2 = u * u, u3 = u2 * u;
                float3 pos = (2f * u3 - 3f * u2 + 1f) * p0 + (u3 - 2f * u2 + u) * m0 + (-2f * u3 + 3f * u2) * p1 + (u3 - u2) * m1;
                float bow = math.sin(u * math.PI) * (1f - u * 0.4f);
                pos += (camRight * c.helixA * 0.4f + camUp * 0.45f) * bow * math.min(1f, cl / 3f);
                float3 prev = c.p;
                c.p = pos;
                c.v = (pos - prev) / math.max(h, 1e-4f);
                // Flip end over end like a tossed coin, then turn the face to the player for the final flash into the bag
                c.w = math.lerp(c.w, camRight * (15f + 6f * c.helixA), math.saturate(h * 6f));
                Spin(ref c, h);
                float face = math.smoothstep(0.45f, 0.9f, u);
                if (face > 0f)
                {
                    float3 f = math.normalize(camPos - c.p);
                    quaternion look = quaternion.LookRotationSafe(math.cross(f, camRight) + new float3(0, 0, 1e-3f), f);
                    c.q = math.slerp(c.q, look, math.saturate(h * 18f * face));
                }
                return u >= 1f;
            }

            bool Spiral(ref Coin c, float h)
            {
                float u = math.saturate((c.age - c.delay) / 0.55f);
                float3 axis = muzzle - c.p;
                float d = math.length(axis);
                if (d < 0.3f || u >= 1f) return true;
                float3 dir = axis / d;
                float3 a = math.normalize(math.cross(dir, new float3(0, 1, 0)) + 1e-4f);
                float3 b = math.cross(dir, a);
                c.helixA += h * (10f + u * 14f);
                float rad = c.helixR * (1f - u * 0.9f);
                float3 want = dir * math.lerp(3f, 14f, u * u) + (a * math.cos(c.helixA) + b * math.sin(c.helixA)) * rad * 10f;
                c.v = math.lerp(c.v, want, 1f - math.exp(-14f * h));
                c.p += c.v * h;
                // Tokens flip their face toward the magnet as they fly in
                quaternion look = quaternion.LookRotationSafe(math.cross(-dir, new float3(1, 0, 0)) + new float3(0, 0, 1e-3f), -dir);
                c.q = math.slerp(c.q, look, math.saturate(h * 8f));
                return false;
            }

            /// Token-vs-token: rim/face sample points of each disc against the other disc's cylinder.
            void Collide()
            {
                for (int i = 0; i < HashSize; i++) head[i] = -1;
                for (int i = 0; i < coins.Length; i++)
                {
                    var c = coins[i];
                    next[i] = -1;
                    if (!Solid(c)) continue;
                    int hsh = Hash((int3)math.floor(c.p / Cell));
                    next[i] = head[hsh];
                    head[hsh] = i;
                }
                for (int i = 0; i < coins.Length; i++)
                {
                    var a = coins[i];
                    if (!Solid(a)) continue;
                    int3 k0 = (int3)math.floor(a.p / Cell);
                    for (int dz = -1; dz <= 1; dz++)
                    for (int dy = -1; dy <= 1; dy++)
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int j = head[Hash(k0 + new int3(dx, dy, dz))];
                        int guard = 0;
                        while (j >= 0 && guard++ < 24)
                        {
                            if (j > i)
                            {
                                var b = coins[j];
                                if (math.lengthsq(a.p - b.p) < 4f * R * R && ((a.flags & FSleep) == 0 || (b.flags & FSleep) == 0))
                                {
                                    Pair(ref a, ref b);
                                    coins[j] = b;
                                }
                            }
                            j = next[j];
                        }
                    }
                    coins[i] = a;
                }
            }

            static bool Solid(in Coin c) => c.mode == Free || (c.mode == Collect && c.age < c.delay) || (c.mode == Helix && c.age < c.delay);

            void Pair(ref Coin a, ref Coin b)
            {
                float best = 0f;
                float3 bn = 0, bx = 0;
                Deepest(a, b, ref best, ref bn, ref bx, 1f);
                Deepest(b, a, ref best, ref bn, ref bx, -1f);
                if (best <= 0f) return;
                // bn points from b towards a
                bool sa = (a.flags & FSleep) != 0, sb = (b.flags & FSleep) != 0;
                float ia = sa ? 0f : 1f, ib = sb ? 0f : 1f;
                if (ia + ib <= 0f) return;
                float3 ra = bx - a.p, rb = bx - b.p;
                float3 vrel = (a.v + math.cross(a.w, ra)) - (b.v + math.cross(b.w, rb));
                float vn = math.dot(vrel, bn);
                float share = 0.8f / (ia + ib);
                a.p += bn * best * ia * share;
                b.p -= bn * best * ib * share;
                if (vn >= 0f) return;
                float k = ia + ib + ia * math.dot(bn, math.cross(ApplyInvI(a.q, math.cross(ra, bn)), ra))
                                  + ib * math.dot(bn, math.cross(ApplyInvI(b.q, math.cross(rb, bn)), rb));
                float j = -(1f + 0.2f) * vn / k;
                float3 imp = bn * j;
                float3 vt = vrel - vn * bn;
                float vtl = math.length(vt);
                if (vtl > 1e-4f) imp -= vt / vtl * math.min(vtl / math.max(k, 1e-3f), 0.35f * j);
                a.v += imp * ia; a.w += ApplyInvI(a.q, math.cross(ra, imp)) * ia;
                b.v -= imp * ib; b.w -= ApplyInvI(b.q, math.cross(rb, imp)) * ib;
                // A hard hit wakes a resting token
                if (j > 0.6f) { a.flags = (byte)(a.flags & ~FSleep); b.flags = (byte)(b.flags & ~FSleep); a.rest = 0f; b.rest = 0f; }
            }

            // Sample points of `p` tested against disc `d`; sign flips the resulting normal so it always points b->a
            void Deepest(in Coin p, in Coin d, ref float best, ref float3 bn, ref float3 bx, float sign)
            {
                float3 ax = math.mul(p.q, new float3(1, 0, 0)), ay = math.mul(p.q, new float3(0, 1, 0)), az = math.mul(p.q, new float3(0, 0, 1));
                quaternion inv = math.inverse(d.q);
                for (int k = 0; k < 24; k++)
                {
                    int ring = k % 12;
                    float side = k < 12 ? 0.5f : -0.5f;
                    float rr = ring < 8 ? R : R * 0.5f;
                    float th = ring < 8 ? ring * (math.PI / 4f) : (ring - 8) * (math.PI / 2f) + math.PI / 4f;
                    float3 x = p.p + (ax * math.cos(th) + az * math.sin(th)) * rr + ay * (T * side);
                    float3 l = math.mul(inv, x - d.p);
                    float rad = math.length(l.xz);
                    float pa = T * 0.5f - math.abs(l.y), pr = R - rad;
                    if (pa <= 0f || pr <= 0f) continue;
                    float depth;
                    float3 n;
                    if (pa < pr) { depth = pa; n = math.mul(d.q, new float3(0, math.sign(l.y) + (l.y == 0f ? 1f : 0f), 0)); }
                    else { depth = pr; n = math.mul(d.q, new float3(l.x, 0, l.z) / math.max(rad, 1e-4f)); }
                    if (depth > best) { best = depth; bn = n * sign; bx = x; }
                }
            }
        }
    }
}
