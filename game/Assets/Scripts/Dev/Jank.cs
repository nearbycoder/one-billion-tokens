using System.Collections;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace OBT
{
    /// Visual-stability capture harness (windowed player only):
    ///   -obt-jank <folder>  : captures the real presented frames (true resolution, render scale, AA, post, HUD) as
    ///                         consecutive fixed-60 Hz sequences from still and moving cameras, plus a 2x-supersampled
    ///                         reference for each still view. Feed the folder to the flicker / aliasing analysis script.
    ///   -obt-rscale <x>     : force the 3D render scale (0.55 ~ a Retina laptop running fullscreen).
    [DefaultExecutionOrder(10000)]
    public class Jank : MonoBehaviour
    {
        static string dir;
        static float rscale = -1f;
        static string[] args;
        static bool quick;

        // A/B switches for render experiments: -obt-msaa <n>, -obt-up <filter index>, -obt-fsr <sharpness>,
        // -obt-bloomhq <0|1>, -obt-jank-quick (deck + walk + pan only)
        static bool Arg(string name, out float v)
        {
            v = 0f;
            int k = System.Array.IndexOf(args, name);
            return k >= 0 && k + 1 < args.Length && float.TryParse(args[k + 1], NumberStyles.Float, CultureInfo.InvariantCulture, out v);
        }
        static UniversalRenderPipelineAsset Rp => GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var a = args = Cli.Args;
            quick = System.Array.IndexOf(a, "-obt-jank-quick") >= 0;
            int i = System.Array.IndexOf(a, "-obt-jank");
            if (i < 0 || i + 1 >= a.Length) return;
            dir = a[i + 1];
            int r = System.Array.IndexOf(a, "-obt-rscale");
            if (r >= 0 && r + 1 < a.Length) float.TryParse(a[r + 1], NumberStyles.Float, CultureInfo.InvariantCulture, out rscale);
            Smoke.On = true;
            Application.runInBackground = true;
            Game.NoSave = true;
            var g = new GameObject("Jank");
            DontDestroyOnLoad(g);
            g.AddComponent<Jank>();
        }

        string Log => Path.Combine(dir, "jank.txt");

        IEnumerator Start()
        {
            Directory.CreateDirectory(dir);
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            yield return new WaitForSecondsRealtime(2f);
            Time.captureDeltaTime = 1f / 60f;
            for (int k = 0; k < 30; k++) yield return null;

            // Title screen: the live machine behind the menu column
            if (!quick) yield return Seq("title", 20, null, false);

            In.Bot = true;
            Game.I.Begin(false);
            foreach (var u in Content.Upgrades)
                for (int i = 0; i < u.max && u.TimeAt(i) < 75f; i++) Game.I.S.up[u.index]++;
            Game.I.S.points = 10;
            Game.I.S.Recalc();
            Game.Dirty();
            Tools.I.Select(1);
            if (Rp)
            {
                if (Arg("-obt-msaa", out var ms)) Rp.msaaSampleCount = (int)ms;
                if (Arg("-obt-up", out var up)) Rp.upscalingFilter = (UpscalingFilterSelection)(int)up;
                if (Arg("-obt-fsr", out var fs)) { Rp.fsrOverrideSharpness = true; Rp.fsrSharpness = fs; }
                FindFirstObjectByType<AutoQuality>()?.Apply();
            }
            if (rscale > 0f && Rp) Rp.renderScale = rscale;
            bool ssao0 = Settings.Ssao;
            if (Arg("-obt-ssao", out var so)) Settings.Ssao = so > 0.5f;
            if (Arg("-obt-prefilter", out var pf)) Shader.SetGlobalFloat("_OBT_NoPrefilter", pf > 0.5f ? 0f : 1f);
            if (Arg("-obt-softq", out var sq) && RenderSettings.sun)
                RenderSettings.sun.GetUniversalAdditionalLightData().softShadowQuality = (SoftShadowQuality)(int)sq;
            if (Arg("-obt-bloomhq", out var hq))
                foreach (var vol in FindObjectsByType<Volume>(FindObjectsSortMode.None))
                    if (vol.profile && vol.profile.TryGet<Bloom>(out var bl)) bl.highQualityFiltering.value = hq > 0.5f;
            File.WriteAllText(Log, $"screen {Screen.width}x{Screen.height} renderScale {(Rp ? Rp.renderScale : 0f):0.00} " +
                                   $"msaa {(Rp ? Rp.msaaSampleCount : 0)} up {(Rp ? Rp.upscalingFilter.ToString() : "-")} " +
                                   $"fsr {(Rp ? Rp.fsrSharpness : 0f):0.00} preset {Settings.Preset} ssao {Settings.Ssao}\n");

            // Still cameras: anything that changes between frames here is motion, churn, flicker or popping
            yield return Place(new Vector3(0f, 0f, -33f), 0f, 14f);
            yield return Seq("deck", 20, null, true);
            if (!quick)
            {
                yield return Place(new Vector3(2f, Player.GroundAt(2f, -19f), -19f), 10f, 24f);
                yield return Seq("pile", 20, null, true);
                yield return Place(new Vector3(-6f, Player.GroundAt(-6f, -24f), -24f), 12f, 22f);
                yield return Seq("far", 20, null, true);
                yield return Place(new Vector3(9.5f, -3.4f, -23.2f), 196f, 10f);
                yield return Seq("pushers", 20, null, true);
            }

            // Moving cameras: walk across the pile, then a slow pan from the deck
            yield return Place(new Vector3(0f, Player.GroundAt(0f, -21f), -21f), 0f, 20f);
            yield return Seq("walk", 30, f =>
            {
                float z = -21f + f * 0.03f; // 1.8 m/s
                Player.I.Teleport(new Vector3(0f, Player.GroundAt(0f, z), z));
                Player.I.yaw = 0f; Player.I.pitch = 20f;
            }, true);
            yield return Place(new Vector3(0f, 0f, -33f), -12f, 14f);
            yield return Seq("pan", 30, f => { Player.I.yaw = -12f + f * 0.6f; Player.I.pitch = 14f; }, true); // 36 deg/s

            // Real play: the playtest bot drives, so collection, glints, arcs, popups and shockwaves are all live.
            // Captured as plain presented frames for eyeballing what's on screen during busy moments.
            if (!quick)
            {
                var bot = Bot.Run(Path.Combine(dir, "bot.log"));
                for (int k = 0; k < 420; k++) yield return null;
                yield return Seq("play", 40, f => { }, false);
                var s = Game.I.S;
                foreach (var u in Content.Upgrades)
                    for (int i = s.up[u.index]; i < u.max && u.TimeAt(i) < 400f; i++) s.up[u.index]++;
                s.Recalc();
                Game.Dirty();
                for (int k = 0; k < 600; k++) yield return null;
                yield return Seq("lateplay", 40, f => { }, false);
                Destroy(bot.gameObject);
                In.bFire = In.bAlt = In.bJump = In.bSprint = In.bInteract = In.bCrouch = false;
                In.bMove = Vector2.zero;
            }

            Time.captureDeltaTime = 0f;
            if (Settings.Ssao != ssao0) Settings.Ssao = ssao0; // leave the player's saved setting as it was
            Application.Quit();
        }

        Vector3 pin;

        IEnumerator Place(Vector3 pos, float yaw, float pitch)
        {
            pin = pos;
            Player.I.Teleport(pos);
            Player.I.yaw = yaw;
            Player.I.pitch = pitch;
            for (int k = 0; k < 45; k++) yield return null;
        }

        /// Still views (each == null) capture the presented frames with HUD, then one supersampled reference.
        /// Moving views (each != null, reference) hide the HUD and pair every presented frame with a 2x supersampled
        /// render of the same camera, so shimmer can be scored as error that changes from frame to frame.
        IEnumerator Seq(string tag, int n, System.Action<int> each, bool reference)
        {
            bool perFrame = reference && each != null;
            if (perFrame) { Ui.HudHidden = true; yield return null; yield return null; }
            for (int f = 0; f < n; f++)
            {
                if (each != null) each(f);
                else if (reference) Player.I.Teleport(pin); // still views stay still even if the pile is dug beneath
                yield return new WaitForEndOfFrame();
                var tex = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(dir, $"{tag}_{f:00}.png"), tex.EncodeToPNG());
                Destroy(tex);
                if (perFrame) Shot.Take(Path.Combine(dir, $"{tag}_ref{f:00}.png"), Screen.width, Screen.height, 1);
            }
            if (perFrame) { Ui.HudHidden = false; reference = false; }
            if (reference)
            {
                // The same view without HUD, presented normally and 2x supersampled, to score aliasing
                Ui.HudHidden = true;
                yield return null;
                yield return null;
                yield return new WaitForEndOfFrame();
                var tex = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(dir, $"{tag}_real.png"), tex.EncodeToPNG());
                Destroy(tex);
                Shot.Take(Path.Combine(dir, $"{tag}_ref.png"), Screen.width, Screen.height, 2);
                Ui.HudHidden = false;
                yield return null;
            }
            var pr = FindFirstObjectByType<PileRenderer>();
            File.AppendAllText(Log, $"{tag}: {n} frames | {pr?.Report()}\n");
        }
    }
}
