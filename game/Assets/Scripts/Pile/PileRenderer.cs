using System;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Rendering;

namespace OBT
{
    /// Renders the vault's token heap from a pre-settled deposition layout (art/pile/deposit.py):
    /// ~44k chunky 44 cm tokens that rest on each other with natural tilts and overlaps. A pixel-shader pass
    /// (PilePose) drops every token onto the live dig heightfield; procedural instancing then draws them per
    /// 2 m patch in distance-banded LODs. No compute shaders, so it runs the same on Metal, DX, Vulkan and WebGL2.
    [DefaultExecutionOrder(200)]
    public class PileRenderer : MonoBehaviour
    {
        const int N = VaultLayout.N, P = 8, Side = N / P, Patches = Side * Side, ListW = 64, ListH = 48;
        const int Slots = 64, TexW = Side * 8; // each patch owns an 8x8 texel block (64 token slots)
        const float Edge = P * VaultLayout.Cell;

        public Mesh lod0, lod1, lod2, lod3;
        public Material tokenMat, underMat;
        public float quality = 1f, shadowDist = 20f;

        struct Band
        {
            public int slots;
            public float grow;
            public Mesh mesh;
            public int start, count;
        }

        const int ShadowBand = 4;
        readonly Band[] bands = new Band[5];
        float[] reach = { 9f, 22f, 40f };
        readonly int[][] lists = new int[5][];
        readonly MaterialPropertyBlock[] props = new MaterialPropertyBlock[5];
        readonly RenderBuffer[] targets = new RenderBuffer[2];
        readonly Plane[] planes = new Plane[6];

        RenderTexture posePos, poseRot, shade;
        Texture2D list, coinPos, coinRot;
        NativeArray<float> listData;
        NativeArray<float3> extent;
        Material poser;
        Mesh quad, grid;
        Pile pile;
        int version = -1;
        float nextShade;
        bool shadeDue, allGold;
        int goldCount;

        public static float TokenRadius { get; private set; } = 0.22f;
        public static float TokenThick { get; private set; } = 0.052f;

        static readonly Bounds WorldBounds = new Bounds(new Vector3(0, -10, 0), new Vector3(72, 48, 72));
        static readonly int Height = Shader.PropertyToID("_Height"),
                            PileHeight = Shader.PropertyToID("_PileHeight"),
                            PileAO = Shader.PropertyToID("_PileAO"),
                            BandId = Shader.PropertyToID("_Band"),
                            PosePos = Shader.PropertyToID("_PosePos"),
                            PoseRot = Shader.PropertyToID("_PoseRot"),
                            PatchesId = Shader.PropertyToID("_Patches"),
                            AllGold = Shader.PropertyToID("_OBT_AllGold");

        void Start()
        {
            poser = new Material(Resources.Load<Shader>("Shaders/PilePose"));
            posePos = Target(TexW, TexW, RenderTextureFormat.ARGBFloat, FilterMode.Point);
            poseRot = Target(TexW, TexW, RenderTextureFormat.ARGBHalf, FilterMode.Point);
            shade = Target(N, N, RenderTextureFormat.ARGBHalf, FilterMode.Bilinear);
            LoadLayout();

            list = new Texture2D(ListW, ListH, TextureFormat.RFloat, false, true) { filterMode = FilterMode.Point };
            listData = new NativeArray<float>(ListW * ListH, Allocator.Persistent);
            extent = new NativeArray<float3>(Patches, Allocator.Persistent);

            // Triangle budget per token: LOD0 1280, LOD1 320, LOD2 80, LOD3 32. Distant bands thin out slightly and
            // grow each token to cover, and shadows only need the octagon silhouette.
            var mid = lod1 ? lod1 : lod0;
            var far = lod2 ? lod2 : mid;
            var dot = lod3 ? lod3 : far;
            if (Lite.On)
            {
                Set(0, Slots, 1.00f, mid);
                Set(1, Slots, 1.00f, far);
                Set(2, 48, 1.03f, dot);
                Set(3, 32, 1.08f, dot);
                Set(ShadowBand, 40, 1.00f, dot);
                reach = new[] { 6f, 16f, 30f };
                shadowDist = 9f;
            }
            else
            {
                Set(0, Slots, 1.00f, lod0);
                Set(1, Slots, 1.00f, mid);
                Set(2, Slots, 1.00f, far);
                // The far band keeps every token: thinning it made 20 of each patch's 64 coins blink in and out
                // whenever a patch crossed the band edge as you walked.
                Set(3, Slots, 1.00f, dot);
                Set(ShadowBand, Slots, 1.00f, dot);
                reach = new[] { 7.5f, 19f, 34f };
                shadowDist = 14f;
            }

            for (int i = 0; i < bands.Length; i++)
            {
                lists[i] = new int[Patches];
                props[i] = new MaterialPropertyBlock();
                props[i].SetTexture(PosePos, posePos);
                props[i].SetTexture(PoseRot, poseRot);
                props[i].SetTexture(PatchesId, list);
            }

            quad = new Mesh { vertices = new[] { new Vector3(-1, -1), new Vector3(-1, 3), new Vector3(3, -1) }, triangles = new[] { 0, 1, 2 } };
            grid = Grid();
        }

        /// Reads the per-patch token layout baked by art/pile/deposit.py into two float textures.
        void LoadLayout()
        {
            var pos = new float[TexW * TexW * 4];
            var rot = new float[TexW * TexW * 4];
            for (int i = 0; i < TexW * TexW; i++) { pos[i * 4 + 3] = -1f; rot[i * 4 + 3] = 1f; }
            var asset = Resources.Load<TextAsset>("Pile/PileCoins");
            if (asset)
            {
                var b = asset.bytes;
                int np = BitConverter.ToInt32(b, 4), slots = BitConverter.ToInt32(b, 8), count = BitConverter.ToInt32(b, 12);
                TokenRadius = BitConverter.ToSingle(b, 20);
                TokenThick = BitConverter.ToSingle(b, 24);
                const int header = 28;
                for (int i = 0; i < count; i++)
                {
                    int patch = i / slots, k = i % slots;
                    int px = patch % np, py = patch / np;
                    if (px >= Side || py >= Side || k >= Slots) continue;
                    int t = ((py * 8 + k / 8) * TexW + px * 8 + k % 8) * 4;
                    int o = header + i * 32;
                    for (int c = 0; c < 4; c++)
                    {
                        pos[t + c] = BitConverter.ToSingle(b, o + c * 4);
                        rot[t + c] = BitConverter.ToSingle(b, o + 16 + c * 4);
                    }
                }
            }
            else Debug.LogError("PileRenderer: missing Resources/Pile/PileCoins.bytes (run art/pile/deposit.py)");
            coinPos = new Texture2D(TexW, TexW, TextureFormat.RGBAFloat, false, true) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            coinRot = new Texture2D(TexW, TexW, TextureFormat.RGBAFloat, false, true) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            coinPos.SetPixelData(pos, 0);
            coinRot.SetPixelData(rot, 0);
            coinPos.Apply(false, true);
            coinRot.Apply(false, true);
        }

        void Set(int i, int slots, float grow, Mesh m) => bands[i] = new Band { slots = slots, grow = grow, mesh = m };

        static RenderTexture Target(int w, int h, RenderTextureFormat f, FilterMode filter)
        {
            var t = new RenderTexture(w, h, 0, f, RenderTextureReadWrite.Linear)
            {
                filterMode = filter,
                wrapMode = TextureWrapMode.Clamp
            };
            t.Create();
            return t;
        }

        static Mesh Grid()
        {
            const int n = N + 1;
            var v = new Vector3[n * n];
            var t = new int[N * N * 6];
            int q = 0;
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                    v[y * n + x] = new Vector3(x * VaultLayout.Cell - VaultLayout.Half, 0, y * VaultLayout.Cell - VaultLayout.Half);
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    int a = y * n + x;
                    t[q++] = a; t[q++] = a + n; t[q++] = a + 1;
                    t[q++] = a + 1; t[q++] = a + n; t[q++] = a + n + 1;
                }
            return new Mesh { indexFormat = IndexFormat.UInt32, vertices = v, triangles = t, bounds = WorldBounds };
        }

        void OnDestroy()
        {
            if (listData.IsCreated) { listData.Dispose(); extent.Dispose(); }
            foreach (var t in new[] { posePos, poseRot, shade }) if (t) t.Release();
            foreach (var t in new[] { list, coinPos, coinRot }) if (t) Destroy(t);
            if (poser) Destroy(poser);
            if (quad) Destroy(quad);
            if (grid) Destroy(grid);
        }

        public string Report()
        {
            string s = "tokens";
            long tris = 0;
            for (int i = 0; i < bands.Length; i++)
            {
                var b = bands[i];
                s += $" {b.count * b.slots / 1000f:0.0}k";
                if (b.mesh) tris += (long)b.count * b.slots * b.mesh.GetIndexCount(0) / 3;
            }
            return $"{s}, {tris / 1000}k tris";
        }

        void LateUpdate() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.PileRender, pt); }

        void Tick()
        {
            if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null || (In.Bot && !Smoke.On)) return;
            pile = Pile.I;
            var cam = Player.I ? Player.I.cam : Camera.main;
            if (!pile || !cam || !listData.IsCreated || !lod0 || !tokenMat || Ui.WorldFrozen) return;
            if (version != pile.Version || allGold != pile.allGold || goldCount != pile.goldCount || !posePos.IsCreated()) Pose();
            if (shadeDue && Time.unscaledTime >= nextShade) Shade();
            Cull(cam);
            Draw();
        }

        void Pose()
        {
            version = pile.Version;
            allGold = pile.allGold;
            goldCount = pile.goldCount;
            shadeDue = true;
            poser.SetTexture(Height, pile.HeightTex);
            poser.SetTexture("_CoinPos", coinPos);
            poser.SetTexture("_CoinRot", coinRot);
            poser.SetVectorArray("_Gold", pile.gold);
            poser.SetInt("_GoldCount", goldCount);
            poser.SetFloat("_AllGold", allGold ? 1f : 0f);
            targets[0] = posePos.colorBuffer;
            targets[1] = poseRot.colorBuffer;
            var old = RenderTexture.active;
            Graphics.SetRenderTarget(targets, posePos.depthBuffer);
            poser.SetPass(0);
            Graphics.DrawMeshNow(quad, Matrix4x4.identity);
            RenderTexture.active = old;
            Shader.SetGlobalTexture(PileHeight, pile.HeightTex);
            Shader.SetGlobalFloat(AllGold, allGold ? 1f : 0f);
            new ExtentsJob { tex = pile.tex, extent = extent }.Run();
        }

        void Shade()
        {
            shadeDue = false;
            nextShade = Time.unscaledTime + (Lite.On ? 0.25f : 0.16f);
            var sun = RenderSettings.sun;
            if (!sun)
                foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.type == LightType.Directional) RenderSettings.sun = sun = l;
            poser.SetVector("_SunDir", sun ? -sun.transform.forward : Vector3.up);
            var old = RenderTexture.active;
            Graphics.SetRenderTarget(shade);
            poser.SetPass(1);
            Graphics.DrawMeshNow(quad, Matrix4x4.identity);
            RenderTexture.active = old;
            Shader.SetGlobalTexture(PileAO, shade);
        }

        void Cull(Camera cam)
        {
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            var eye = cam.transform.position;
            float detail = Mathf.Clamp(quality * Settings.PileDetail, 0.35f, 1.8f);
            for (int b = 0; b < bands.Length; b++) bands[b].count = 0;
            bool castShadows = Settings.Shadows > 0;
            float sDist = shadowDist * (Settings.Shadows == 2 ? 1f : 0.65f);
            for (int i = 0; i < Patches; i++)
            {
                var e = extent[i];
                if (e.z <= 0f) continue;
                var c = new Vector3((i % Side + 0.5f) * Edge - VaultLayout.Half, (e.x + e.y) * 0.5f, (i / Side + 0.5f) * Edge - VaultLayout.Half);
                var h = new Vector3(Edge * 0.5f + 0.4f, (e.y - e.x) * 0.5f + 0.4f, Edge * 0.5f + 0.4f);
                var box = new Bounds(c, h * 2f);
                float d = Mathf.Sqrt(box.SqrDistance(eye));
                if (castShadows && d < sDist) Put(ShadowBand, i);
                if (!GeometryUtility.TestPlanesAABB(planes, box)) continue;
                float far = d / detail;
                Put(far < reach[0] ? 0 : far < reach[1] ? 1 : far < reach[2] ? 2 : 3, i);
            }
            int at = 0;
            for (int b = 0; b < bands.Length; b++)
            {
                bands[b].start = at;
                for (int k = 0; k < bands[b].count; k++) listData[at++] = lists[b][k];
            }
            list.SetPixelData(listData, 0);
            list.Apply(false);
        }

        void Put(int band, int patch) => lists[band][bands[band].count++] = patch;

        void Draw()
        {
            if (underMat) Graphics.DrawMesh(grid, Matrix4x4.identity, underMat, 0, null, 0, null, ShadowCastingMode.Off, true);
            for (int i = 0; i < bands.Length; i++)
            {
                ref var b = ref bands[i];
                if (b.count == 0 || !b.mesh) continue;
                props[i].SetVector(BandId, new Vector4(b.start, b.slots, b.grow, i == 0 ? 1f : 0f));
                var sh = i == ShadowBand ? ShadowCastingMode.ShadowsOnly : ShadowCastingMode.Off;
                Graphics.DrawMeshInstancedProcedural(b.mesh, 0, tokenMat, WorldBounds, b.count * b.slots, props[i], sh, true);
            }
        }

        [BurstCompile]
        struct ExtentsJob : IJob
        {
            [ReadOnly] public NativeArray<float4> tex;
            public NativeArray<float3> extent;
            public void Execute()
            {
                for (int py = 0; py < Side; py++)
                {
                    for (int px = 0; px < Side; px++)
                    {
                        float lo = 1e6f, hi = -1e6f, any = 0f;
                        for (int dy = 0; dy < P; dy++)
                        {
                            int row = (py * P + dy) * N + px * P;
                            for (int dx = 0; dx < P; dx++)
                            {
                                var v = tex[row + dx];
                                if (v.z <= 0f) continue;
                                any = 1f;
                                lo = math.min(lo, v.y);
                                hi = math.max(hi, v.x);
                            }
                        }
                        extent[py * Side + px] = new float3(lo, hi, any);
                    }
                }
            }
        }
    }
}
