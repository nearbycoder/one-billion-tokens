using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace OBT
{
    /// Dynamically scales 3D render scale & token pile LOD detail when needed so iOS, laptops, and WebGL stay buttery 60 FPS
    /// while keeping UI Toolkit crisp at native resolution!
    public class AutoQuality : MonoBehaviour
    {
        static readonly float[] Scale = { 1f, 0.88f, 0.77f, 0.67f, 0.58f };
        // The first step only lowers render scale; pile detail moves LOD edges, which reads as a visible pop, so it
        // only gives way once the machine is really struggling.
        static readonly float[] Detail = { 1f, 1f, 0.85f, 0.72f, 0.60f };
        const float SlowFrame = 1f / 47f;

        static float PhonePixels => Application.platform == RuntimePlatform.WebGLPlayer ? 1.45e6f : 1.85e6f;
        static UniversalRenderPipelineAsset Rp => GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;

        public static int Step { get; private set; }

        /// VSync divider chosen by adaptive frame pacing: 1 = every display refresh, 2 = every other one.
        public static int PaceDiv { get; private set; } = 1;
        static int paceTest = -1;
        static bool PaceTest => (paceTest < 0 ? paceTest = System.Array.IndexOf(Cli.Args, "-obt-pace") >= 0 ? 1 : 0 : paceTest) == 1; // perf harness: let pacing run
        float paceT, retryIn, retryWait = 30f;
        int paceFrames, paceMissed, paceBad;
        static float baseScale = -1f;

        PileRenderer pile;
        float accTime, wait = 4f;
        int frames, w, h;
        float beforeFrame;
        int rest, good, patience = 20;
        bool tried;

        void Start()
        {
            pile = FindFirstObjectByType<PileRenderer>();
            if (baseScale < 0f && Rp) baseScale = Rp.renderScale;
            if (Lite.On) wait = 2f;
            Apply();
        }

        void Update()
        {
            if (Screen.width != w || Screen.height != h) Apply();
            float dt = Time.unscaledDeltaTime;
            Pace(dt);
            if (In.Bot || Settings.Preset != 0 || !Application.isFocused || dt > 0.25f)
            {
                accTime = frames = 0;
                return;
            }
            if ((wait -= dt) > 0f) return;
            accTime += dt;
            frames++;
            if (accTime < 2f) return;
            if (Judge(accTime / frames))
            {
                wait = 0.5f;
                Apply();
            }
            accTime = frames = 0;
        }

        bool Judge(float frame)
        {
            if (beforeFrame > 0f)
            {
                bool helped = frame <= beforeFrame * 0.95f;
                beforeFrame = 0f;
                if (!helped) { Step = Mathf.Max(0, Step - 1); rest = 45; return true; }
            }
            if (rest > 0) { rest--; return false; }
            if (frame < SlowFrame)
            {
                if (tried && good > 3) tried = false;
                if (++good < patience || Step == 0) return false;
                good = 0; tried = true; Step--;
                return true;
            }
            good = 0;
            if (Step >= Scale.Length - 1) return false;
            if (tried) { tried = false; patience = Mathf.Min(patience * 2, 300); }
            else beforeFrame = frame;
            Step++;
            return true;
        }

        /// Adaptive frame pacing. A 120 Hz display that gets 7% of its frames late alternates 8 ms and 17 ms frames,
        /// which reads as constant micro-stutter; a locked 60 is smoother. Only gameplay frames are judged (menus sit
        /// on a cheap frozen backdrop), and the full rate is retried with a growing back-off.
        void Pace(float dt)
        {
            double hz = Screen.currentResolution.refreshRateRatio.value;
            bool harness = In.Bot || Smoke.On;
            bool eligible = Settings.VSync && Settings.AdaptivePacing && hz > 75.0 && (!harness || PaceTest)
                            && !Application.isMobilePlatform && Application.platform != RuntimePlatform.WebGLPlayer;
            if (!eligible)
            {
                if (PaceDiv != 1) SetDiv(1);
                paceT = paceFrames = paceMissed = paceBad = 0;
                return;
            }
            // A page over the frozen backdrop costs almost nothing, so the UI there always gets the full refresh rate
            int want = Ui.WorldFrozen ? 1 : PaceDiv;
            if (QualitySettings.vSyncCount != want) QualitySettings.vSyncCount = want;
            bool judged = (Application.isFocused || PaceTest) && dt < 0.25f && Game.I && Game.I.playing && !In.Menu;
            if (!judged) return;
            float slot = (float)(PaceDiv / hz);
            paceT += dt;
            paceFrames++;
            if (dt > slot * 1.5f) paceMissed++;
            if (PaceDiv == 2 && (retryIn -= dt) <= 0f)
            {
                SetDiv(1); // try the full rate again
                return;
            }
            if (paceT < 3f) return;
            float missRate = paceMissed / (float)Mathf.Max(1, paceFrames);
            paceT = paceFrames = paceMissed = 0;
            if (PaceDiv == 1)
            {
                // Two bad windows in a row (>4% late) before locking, so one hitch can't trigger it
                paceBad = missRate > 0.04f ? paceBad + 1 : 0;
                if (paceBad >= 2)
                {
                    paceBad = 0;
                    SetDiv(2);
                    retryIn = retryWait;
                    retryWait = Mathf.Min(retryWait * 2f, 480f);
                }
            }
            else if (missRate < 0.01f) retryWait = Mathf.Max(30f, retryWait * 0.9f);
        }

        void SetDiv(int d)
        {
            PaceDiv = d;
            paceT = paceFrames = paceMissed = 0;
            if (Settings.VSync) QualitySettings.vSyncCount = d;
        }

        public void Apply()
        {
            w = Screen.width;
            h = Screen.height;
            float userScale = Settings.RenderScale;
            float stepScale = Settings.Preset == 0 ? Scale[Step] : 1f;
            float stepDetail = Settings.Preset == 0 ? Detail[Step] : 1f;
            if (Rp) Rp.renderScale = Mathf.Clamp((baseScale > 0 ? baseScale : 1f) * userScale * stepScale * Fit(w, h), 0.4f, 1.35f);
            if (pile) pile.quality = stepDetail;
            // MSAA handles edges wherever the pipeline has it; FXAA is the fallback (WebGL)
            var cam = Player.I && Player.I.cam ? Player.I.cam : Camera.main;
            if (cam && cam.TryGetComponent<UniversalAdditionalCameraData>(out var ac))
                ac.antialiasing = Rp && Rp.msaaSampleCount > 1 ? AntialiasingMode.None : AntialiasingMode.FastApproximateAntialiasing;
        }

        // Keep 3D buffer crisp (~1440p max on HiDPI Retina displays) while UI Toolkit renders razor-sharp native!
        static float MaxPixels => Lite.On ? PhonePixels : 2.35e6f;

        public static float Fit(float width, float height)
            => Mathf.Clamp(Mathf.Sqrt(MaxPixels / Mathf.Max(1f, width * height)), 0.42f, 1f);

        void OnDestroy()
        {
            if (Rp && baseScale > 0f) Rp.renderScale = baseScale;
        }
    }
}
