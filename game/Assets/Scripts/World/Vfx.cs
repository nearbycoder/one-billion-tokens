using System.Collections.Generic;
using UnityEngine;

namespace OBT
{
    /// Stylized arcade VFX: jagged cyan Tesla Chain Lightning beams, expanding Jackhammer/Vortex shockwave rings,
    /// and glowing golden/neon spark particle bursts.
    [DefaultExecutionOrder(100)] // tethers resolve the muzzle after ViewModel has posed the tool this frame
    public class Vfx : MonoBehaviour
    {
        public static Vfx I { get; private set; }
        public Material beamMat, particleMat;

        class Bolt
        {
            public LineRenderer lr;
            public float left, dur;
        }
        class Ring
        {
            public LineRenderer lr;
            public Vector3 center;
            public float maxRad, left, dur;
            public Color col;
        }

        class TetherFx
        {
            public LineRenderer lr;
            public Vector3 to, end;
            public Color col;
            public float alpha, seed, jag;
            public bool held, fresh;
        }

        readonly List<Bolt> bolts = new List<Bolt>();
        readonly Dictionary<int, TetherFx> tethers = new Dictionary<int, TetherFx>();
        const int TetherPts = 16;
        readonly List<Ring> rings = new List<Ring>();
        ParticleSystem sparks, glitter;

        void Awake() { I = this; }

        void Start()
        {
            // Shared additive spark particle burst system
            var go = new GameObject("Sparks");
            go.transform.SetParent(transform, false);
            sparks = go.AddComponent<ParticleSystem>();
            var main = sparks.main;
            main.playOnAwake = false;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.28f, 0.58f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(2.2f, 6.8f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.06f, 0.16f);
            main.gravityModifier = 0.85f;
            main.maxParticles = 400;
            var em = sparks.emission; em.enabled = false;
            var sh = sparks.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.25f;
            var colOver = sparks.colorOverLifetime; colOver.enabled = true;
            var grad = new Gradient();
            grad.SetKeys(
                new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(0f, 1f) });
            colOver.color = grad;
            var r = sparks.GetComponent<ParticleSystemRenderer>();
            r.material = particleMat ? particleMat : new Material(Shader.Find("OBT/Particle"));

            // Tiny glitter left behind by tokens flying into the bag
            var gg = new GameObject("Glitter");
            gg.transform.SetParent(transform, false);
            glitter = gg.AddComponent<ParticleSystem>();
            var gm = glitter.main;
            gm.playOnAwake = false;
            gm.loop = false;
            gm.simulationSpace = ParticleSystemSimulationSpace.World;
            gm.gravityModifier = 0.08f;
            gm.maxParticles = Lite.On ? 160 : 420;
            var gem = glitter.emission; gem.enabled = false;
            var gsh = glitter.shape; gsh.enabled = false;
            var gcol = glitter.colorOverLifetime; gcol.enabled = true;
            gcol.color = grad;
            var gsz = glitter.sizeOverLifetime; gsz.enabled = true;
            gsz.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0f, 1f, 1f, 0.1f));
            glitter.GetComponent<ParticleSystemRenderer>().material = r.material;
        }

        public void Glint(Vector3 pos, Vector3 vel, Color col, float size)
        {
            if (!glitter) return;
            var ep = new ParticleSystem.EmitParams
            {
                position = pos,
                velocity = vel,
                startColor = col,
                startSize = size,
                startLifetime = Random.Range(0.2f, 0.36f),
                applyShapeToPosition = false
            };
            glitter.Emit(ep, 1);
        }

        public void Burst(Vector3 pos, Color col, int count = 14)
        {
            if ((In.Bot && !Smoke.On) || !sparks) return;
            sparks.transform.position = pos;
            var main = sparks.main;
            main.startColor = col;
            sparks.Emit(Mathf.Clamp(count, 4, 48));
        }

        // Bolts and rings reuse a small pool of LineRenderers instead of creating and destroying GameObjects per hit
        readonly Stack<LineRenderer> pool = new Stack<LineRenderer>();
        Material fallbackMat;

        LineRenderer Line(string name)
        {
            LineRenderer lr = null;
            while (pool.Count > 0 && !lr) lr = pool.Pop();
            if (!lr)
            {
                var go = new GameObject(name);
                go.transform.SetParent(transform, false);
                lr = go.AddComponent<LineRenderer>();
                if (!beamMat && !fallbackMat) fallbackMat = new Material(Shader.Find("OBT/Beam"));
                lr.sharedMaterial = beamMat ? beamMat : fallbackMat;
                lr.useWorldSpace = true;
                lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                lr.receiveShadows = false;
            }
            lr.gameObject.name = name;
            lr.loop = false;
            lr.widthMultiplier = 1f;
            lr.gameObject.SetActive(true);
            return lr;
        }

        void Release(LineRenderer lr)
        {
            if (!lr) return;
            lr.gameObject.SetActive(false);
            pool.Push(lr);
        }

        /// jag scales the random kinks (1 = full Tesla zigzag, ~0.2 = a near-straight tether); glow scales the HDR
        /// brightness so frequent, ambient beams don't strobe the bloom.
        public void Lightning(Vector3 a, Vector3 b, Color col, float dur = 0.28f, float jag = 1f, float glow = 1f)
        {
            if (In.Bot && !Smoke.On) return;
            var lr = Line("Bolt");
            lr.startWidth = 0.24f;
            lr.endWidth = 0.11f;
            lr.startColor = Color.Lerp(col, Color.white, 0.45f) * (2.2f * glow);
            lr.endColor = col * (1.8f * glow);
            const int segs = 11;
            lr.positionCount = segs;
            Vector3 perp = Vector3.Cross((b - a).normalized, Vector3.up);
            if (perp.sqrMagnitude < 0.01f) perp = Vector3.right;
            perp.Normalize();
            for (int i = 0; i < segs; i++)
            {
                float t = i / (float)(segs - 1);
                Vector3 pt = Vector3.Lerp(a, b, t);
                if (i > 0 && i < segs - 1)
                    pt += (perp * Random.Range(-0.55f, 0.55f) + Vector3.up * Random.Range(-0.35f, 0.65f)) * (Mathf.Sin(t * Mathf.PI) * jag);
                lr.SetPosition(i, pt);
            }
            bolts.Add(new Bolt { lr = lr, left = dur, dur = dur });
        }

        public void Shockwave(Vector3 center, float maxRad, Color col, float dur = 0.42f)
        {
            if (In.Bot && !Smoke.On) return;
            var lr = Line("Ring");
            lr.loop = true;
            lr.positionCount = 28;
            lr.startWidth = lr.endWidth = 0.16f;
            rings.Add(new Ring { lr = lr, center = center + Vector3.up * 0.14f, maxRad = maxRad, left = dur, dur = dur, col = col });
        }

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Vfx, pt); }
        void LateUpdate() { long pt = Perf.T; TickTethers(Time.deltaTime); Perf.Add(Perf.K.Vfx, pt); }

        /// A held tool's energy stream from the muzzle to <paramref name="to"/>. Call every frame while it fires.
        /// Unlike Lightning (a fresh random zigzag per call, which strobes when fired 10+ times a second) this keeps
        /// one beam whose kinks drift smoothly, follows the aim point with a little lag, and fades in and out.
        public void Tether(int id, Vector3 to, Color col, float jag = 0.35f)
        {
            if (In.Bot && !Smoke.On) return;
            if (!tethers.TryGetValue(id, out var t)) tethers[id] = t = new TetherFx { seed = Random.Range(0f, 100f) };
            if (!t.lr)
            {
                t.lr = Line("Tether");
                t.lr.positionCount = TetherPts;
                t.alpha = 0f;
                t.fresh = true;
            }
            t.to = to;
            t.col = col;
            t.jag = jag;
            t.held = true;
        }

        void TickTethers(float dt)
        {
            if (tethers.Count == 0) return;
            var cam = Player.I && Player.I.cam ? Player.I.cam.transform : null;
            Vector3 a = ViewModel.I ? ViewModel.I.MuzzlePos : cam ? cam.position + cam.forward * 0.65f : Vector3.zero;
            float time = Time.time;
            foreach (var t in tethers.Values)
            {
                if (!t.lr) continue;
                t.alpha = Mathf.MoveTowards(t.alpha, t.held ? 1f : 0f, dt * (t.held ? 9f : 6f));
                t.held = false;
                if (t.alpha <= 0f) { Release(t.lr); t.lr = null; continue; }
                // the aim point hops between coins as the pile shifts: ease toward it instead of snapping
                t.end = t.fresh ? t.to : Vector3.Lerp(t.end, t.to, 1f - Mathf.Exp(-dt * 18f));
                t.fresh = false;
                Vector3 d = t.end - a;
                Vector3 perp = Vector3.Cross(d.normalized, Vector3.up);
                if (perp.sqrMagnitude < 0.01f) perp = Vector3.right;
                perp.Normalize();
                Vector3 up = Vector3.Cross(perp, d.normalized);
                float len = Mathf.Min(d.magnitude, 6f);
                for (int i = 0; i < TetherPts; i++)
                {
                    float u = i / (float)(TetherPts - 1);
                    float env = Mathf.Sin(u * Mathf.PI) * t.jag * Mathf.Min(1f, len * 0.35f);
                    float ox = Mathf.PerlinNoise(t.seed + u * 2.6f, time * 2.4f) * 2f - 1f;
                    float oy = Mathf.PerlinNoise(t.seed + 37f + u * 2.6f, time * 2.4f) * 2f - 1f;
                    t.lr.SetPosition(i, Vector3.Lerp(a, t.end, u) + (perp * ox * 0.5f + up * oy * 0.35f) * env);
                }
                float flick = 0.85f + 0.15f * Mathf.PerlinNoise(t.seed + 71f, time * 9f);
                Color c0 = Color.Lerp(t.col, Color.white, 0.3f) * 1.25f, c1 = t.col * 1.1f;
                c0.a = c1.a = t.alpha * flick;
                t.lr.startColor = c0;
                t.lr.endColor = c1;
                t.lr.startWidth = 0.075f;
                t.lr.endWidth = 0.05f;
                t.lr.widthMultiplier = Mathf.Lerp(0.4f, 1f, t.alpha);
            }
        }

        void Tick()
        {
            float dt = Time.deltaTime;
            for (int i = bolts.Count - 1; i >= 0; i--)
            {
                bolts[i].left -= dt;
                float a = Mathf.Clamp01(bolts[i].left / bolts[i].dur);
                bolts[i].lr.widthMultiplier = a;
                if (bolts[i].left <= 0f) { Release(bolts[i].lr); bolts.RemoveAt(i); }
            }
            for (int i = rings.Count - 1; i >= 0; i--)
            {
                var rg = rings[i];
                rg.left -= dt;
                float u = 1f - Mathf.Clamp01(rg.left / rg.dur);
                float rad = Mathf.Lerp(0.25f, rg.maxRad, Mathf.Sqrt(u));
                Color c = rg.col; c.a = 1f - u;
                rg.lr.startColor = rg.lr.endColor = c;
                rg.lr.widthMultiplier = (1f - u) * 0.22f;
                int n = rg.lr.positionCount;
                for (int k = 0; k < n; k++)
                {
                    float ang = (k / (float)n) * Mathf.PI * 2f;
                    rg.lr.SetPosition(k, rg.center + new Vector3(Mathf.Cos(ang) * rad, 0f, Mathf.Sin(ang) * rad));
                }
                if (rg.left <= 0f) { Release(rg.lr); rings.RemoveAt(i); }
            }
        }
    }
}
