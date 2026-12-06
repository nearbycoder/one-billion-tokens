using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Unity.Profiling;
using UnityEngine;

namespace OBT
{
    /// Automated self-test harness for built players:
    ///   -obt-bot <logfile>   : Runs the fun-gauging Playtest Bot across all 1,000,000,000 tokens at high speed!
    ///   -obt-smoke <folder>  : Renders 9 key gameplay + UI screenshots & measures exact GPU frame times!
    ///   -obt-phone           : Simulates iPhone/iPad Lite graphics profile during smoke test.
    ///   -obt-perf <folder>   : Real-time frame-rate harness: plays menu, early, mid and late-game scenarios and logs
    ///                          frame-time percentiles, CPU/GPU split, GC, draw stats and per-system main-thread cost.
    [DefaultExecutionOrder(10000)]
    public class Smoke : MonoBehaviour
    {
        public static bool On;
        static string outDir, botLog, feelDir, perfDir;
        string pendingShot;
        static int shotW = 1600, shotH = 900;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var a = Cli.Args;
            int bi = System.Array.IndexOf(a, "-obt-bot");
            int si = System.Array.IndexOf(a, "-obt-smoke");
            int fi = System.Array.IndexOf(a, "-obt-feel");
            int pi = System.Array.IndexOf(a, "-obt-perf");
            if (bi >= 0 && bi + 1 < a.Length) botLog = a[bi + 1];
            else if (pi >= 0 && pi + 1 < a.Length) perfDir = a[pi + 1];
            else if (si >= 0 && si + 1 < a.Length) outDir = a[si + 1];
            else if (fi >= 0 && fi + 1 < a.Length) feelDir = a[fi + 1];
            else return;
            // -obt-shot <w>x<h>: smoke screenshot size (default 1600x900)
            int wi = System.Array.IndexOf(a, "-obt-shot");
            if (wi >= 0 && wi + 1 < a.Length)
            {
                var wh = a[wi + 1].Split('x');
                if (wh.Length == 2 && int.TryParse(wh[0], out var sw) && int.TryParse(wh[1], out var sh)) { shotW = sw; shotH = sh; }
            }

            On = true;
            Application.runInBackground = true;
            Game.NoSave = true;
            var g = new GameObject("Smoke");
            DontDestroyOnLoad(g);
            g.AddComponent<Smoke>();
        }

        string pendingFeel;
        void LateUpdate()
        {
            if (pendingFeel != null) { Shot.Take(pendingFeel, 800, 450, 1); pendingFeel = null; }
            if (pendingShot == null) return;
            Shot.Take(pendingShot, shotW, shotH, 4);
            float ms = Shot.FrameMs(shotW, shotH, 25);
            var pr = FindFirstObjectByType<PileRenderer>();
            File.AppendAllText(Path.Combine(outDir, "smoke.txt"),
                $"{Path.GetFileNameWithoutExtension(pendingShot),-14}: {ms,6:0.00} ms ({1000f / Mathf.Max(0.1f, ms),5:0.0} fps) at {shotW}x{shotH} | {pr?.Report()}\n");
            pendingShot = null;
        }

        IEnumerator Start()
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            yield return new WaitForSecondsRealtime(1.5f);

            // ---- MODE 1: FUN-GAUGING FULL PLAYTEST BOT ----
            if (botLog != null)
            {
                In.Bot = true;
                AudioListener.volume = 0f;
                Game.I.Begin(false);
                if (Camera.main) Camera.main.enabled = false;
                // Fixed 1/20s simulated step per update runs ~3 hours of gameplay in ~15-25 real seconds!
                Time.captureDeltaTime = 1f / 15f;
                var b = Bot.Run(botLog);
                while (!Game.I.cleared && Game.I.S.played < 5.5 * 3600)
                    yield return null;
                if (!Game.I.cleared) b.WriteFunReport(Game.I);
                yield return new WaitForSecondsRealtime(0.5f);
                Application.Quit();
                yield break;
            }

            if (feelDir != null) { yield return Feel(); yield break; }
            if (perfDir != null) { yield return PerfRun(); Application.Quit(); yield break; }

            // ---- MODE 2: VISUAL & PERFORMANCE SMOKE SUITE ----
            Directory.CreateDirectory(outDir);
            File.WriteAllText(Path.Combine(outDir, "smoke.txt"), $"=== ONE BILLION TOKENS SMOKE ({(Lite.On ? "PHONE" : "DESKTOP")}) ===\n");
            if (Application.isBatchMode) Shot.UiOn(shotW, shotH);
            yield return new WaitForSecondsRealtime(0.4f);

            // 1. Main Menu over the live Coin-Pusher Colossus
            yield return Snap("01_menu");

            // Enter game!
            In.Bot = true;
            Game.I.Begin(false);
            yield return new WaitForSecondsRealtime(0.3f);

            // 2. Service Deck lip: down onto the Coin Drop Shelf pushers, across the token sea to the bonus wheel
            Player.I.Teleport(new Vector3(0.0f, 0f, -33.0f));
            Player.I.yaw = 0f; Player.I.pitch = 14f;
            yield return Snap("02_overlook_hands");

            // 3. Grand Token Redeemer Close-up (looking straight at arched neon marquee, brass gears & Promenade Trophy Cases!)
            Game.I.S.banked = 123456;
            Game.I.S.credits = 240;
            Game.I.bag.count = 85;
            Game.Dirty();
            Player.I.Teleport(new Vector3(-3.8f, 0f, -32.4f));
            Player.I.yaw = -152f; Player.I.pitch = 6f;
            yield return Snap("03_deposit_station");

            // Unlock all 5 tools & mid-late upgrades to showcase every tool!
            foreach (var u in Content.Upgrades)
                for (int i = 0; i < u.max && u.TimeAt(i) < 75f; i++) Game.I.S.up[u.index]++;
            Game.I.S.points = 28;
            Game.I.S.Recalc();
            Game.Dirty();

            // 4. Power Shovel carving into the token sea on the Pachinko Pin Shelf
            Tools.I.Select(1);
            Player.I.Teleport(new Vector3(2f, Player.GroundAt(2f, -19f), -19f));
            Player.I.yaw = 18f; Player.I.pitch = 24f;
            Pile.I.Scoop(new Vector3(3.5f, 0f, -16.0f), 2.8f, 1_400_000);
            Vector3 crCenter = new Vector3(3.5f, Pile.I.HeightAt(3.5f, -16.0f), -16.0f);
            FlyTokens.I?.SpawnAvalanche(crCenter, 2.2f, 36, 0, false, 2.6f);
            FlyTokens.I?.SpawnToPlayer(crCenter, 20, 0, true, 0.85f, 3.0f);
            Game.I.AddFlow(0.65f);
            yield return new WaitForSecondsRealtime(0.22f);
            yield return Snap("04_shovel_pile");

            // 5. Horseshoe Magnet + Glowing Cyan Tesla Chain Lightning!
            Tools.I.Select(2);
            Player.I.Teleport(new Vector3(-4f, Player.GroundAt(-4f, -12f), -12f));
            Player.I.yaw = 24f; Player.I.pitch = 16f;
            yield return new WaitForSecondsRealtime(0.15f);
            Vector3 mPos = ViewModel.I.MuzzlePos;
            Vfx.I?.Lightning(mPos, new Vector3(1f, Pile.I.HeightAt(1f, -4f), -4f), new Color(0.25f, 0.96f, 1f), 2.5f);
            Vfx.I?.Lightning(new Vector3(1f, Pile.I.HeightAt(1f, -4f), -4f), new Vector3(5f, Pile.I.HeightAt(5f, -1f), -1f), new Color(0.25f, 0.96f, 1f), 2.5f);
            Vfx.I?.Burst(new Vector3(1f, Pile.I.HeightAt(1f, -4f) + 0.4f, -4f), new Color(0.3f, 0.95f, 1f), 28);
            FlyTokens.I?.SpawnHelix(new Vector3(1f, Pile.I.HeightAt(1f, -4f), -4f), 24, 0, false, 0.75f);
            yield return new WaitForSecondsRealtime(0.18f);
            yield return Snap("05_magnet_tesla");

            // 6. Portable Pocket Hopper Green Hologram Preview!
            Tools.I.Select(3);
            Player.I.Teleport(new Vector3(-11f, Player.GroundAt(-11f, -26f), -26f));
            Player.I.yaw = 32f; Player.I.pitch = 22f;
            yield return new WaitForSecondsRealtime(0.2f);
            yield return Snap("06_hopper_holo");

            // 7. Late game: most of the sea dug out, every shelf, ledge, pin and bumper exposed down to the payout slot
            for (float x = -31f; x <= 31f; x += 2.5f)
                for (float z = -19f; z <= 31.5f; z += 2.5f)
                {
                    int sh = VaultLayout.ShelfAt(z);
                    float keep = VaultLayout.LevelY(sh) + 0.9f; // leave a pushed bed on every deck
                    float h = Pile.I.HeightAt(x, z);
                    long amt = (long)Mathf.Max(0f, (h - keep) * Pile.I.TokensPerMeter * 150f);
                    if (amt > 0) Pile.I.Scoop(new Vector3(x, 0, z), 2.6f, amt);
                }
            Pile.I.FlushImmediate();
            Tools.I.Select(4); // Cyclone Vortex Cannon!
            Player.I.Teleport(new Vector3(-6f, Player.GroundAt(-6f, -24f), -24f));
            Player.I.yaw = 12f; Player.I.pitch = 22f;
            yield return new WaitForSecondsRealtime(0.3f);
            yield return Snap("07_deep_perspective");

            // 8. 7-Column Proficiency Skill Tree (with connectors, live stat diffs & Xbox glyphs!)
            In.Pick(Device.Pad);
            Ui.I.Open("tree");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("08_proficiency_tree");

            // 9. Upgrades Shop (with human-readable stat labels, live Now -> Next diffs & Xbox glyphs!)
            Ui.I.Open("shop");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("09_upgrades_shop");

            // 10. Comprehensive Settings Menu (Audio & Graphics Management)
            Ui.I.Open("settings");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("10_settings");
            Ui.I.SettingsTab = 1; Ui.I.Open("settings", null, false);
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("10b_settings_video");
            Ui.I.SettingsTab = 2; Ui.I.Open("settings", null, false);
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("10c_settings_controls");
            Ui.I.SettingsTab = 0;

            // 11-13. Stats ledger, pause menu, controls guide
            Ui.I.Open("stats");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("11_stats");
            Ui.I.StatsTab = "ach"; Ui.I.Open("stats", null, false);
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("11b_stats_achievements");
            Ui.I.StatsTab = "overview";
            Ui.I.Open("pause");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("12_pause");
            Ui.I.Open("controls");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("13_controls");
            Ui.I.Open("about");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("13b_credits");

            // 14. Live HUD with a boost, a toast and a discovery banner (keyboard prompts)
            Ui.I.Open(null);
            In.Pick(Device.Keys);
            In.Bot = false;
            Tools.I.Select(1);
            Player.I.Teleport(new Vector3(6f, Player.GroundAt(6f, -24f), -24f));
            Player.I.yaw = 8f; Player.I.pitch = 20f;
            Game.I.bag.count = (long)(Game.I.BagCap * 0.62);
            Game.I.AddFlow(0.55f);
            Game.I.AddBoost("speed", "Jackpot Rush", "lightning", 2f);
            Game.Notify("trophy", "Achievement Unlocked", "Bank your first million tokens.");
            Game.Big("SHELF S2 REACHED!", "Every token on this shelf is worth x2");
            Game.Dirty();
            yield return new WaitForSecondsRealtime(0.45f);
            yield return Snap("14_hud_events");
            In.Bot = true;

            // 15. Victory screen
            Ui.I.Open("victory");
            yield return new WaitForSecondsRealtime(0.25f);
            yield return Snap("15_victory");

            // 16. Title screen again, now with a save summary card (saved into the smoke folder, never the real save)
            Game.TestDir = Path.Combine(outDir, "save");
            Game.NoSave = false;
            Game.I.Save();
            Game.NoSave = true;
            Game.I.playing = false;
            Ui.I.Open("menu");
            yield return new WaitForSecondsRealtime(0.3f);
            yield return Snap("16_menu_with_save");

            Application.Quit();
        }

        // ---- MODE 3: COLLECTION-FEEL FRAME SEQUENCES (fixed 60 Hz game time, 10 captured frames per second) ----
        IEnumerator Frames(string tag, float seconds, System.Action<float> each = null, int every = 6)
        {
            int n = Mathf.RoundToInt(seconds * 60f);
            for (int f = 0; f < n; f++)
            {
                each?.Invoke(f / 60f);
                if (f % every == 0)
                {
                    pendingFeel = Path.Combine(feelDir, $"{tag}_{f / every:00}.png");
                    File.AppendAllText(Path.Combine(feelDir, "feel.txt"), $"{tag}_{f / every:00} fly {FlyTokens.I.LastDrawn} first {FlyTokens.I.LastFirst} cam {Player.I.cam.transform.position} fwd {Player.I.cam.transform.forward} dt {Time.deltaTime:0.0000}\n");
                }
                yield return null;
            }
        }

        IEnumerator Feel()
        {
            Directory.CreateDirectory(feelDir);
            In.Bot = true;
            Game.I.Begin(false);
            foreach (var u in Content.Upgrades)
                for (int i = 0; i < u.max && u.TimeAt(i) < 75f; i++) Game.I.S.up[u.index]++;
            Game.I.S.Recalc();
            yield return new WaitForSecondsRealtime(0.5f);
            Time.captureDeltaTime = 1f / 60f;

            // A. Shovel scoop: tokens burst, tumble, then home into the bag; knocked tokens slide and settle
            Tools.I.Select(1);
            Player.I.Teleport(new Vector3(2f, Player.GroundAt(2f, -18f), -18f));
            Player.I.yaw = 10f; Player.I.pitch = 30f;
            yield return Frames("warm", 0.3f, null, 1000);
            Vector3 aim = Player.I.cam.transform.position + Player.I.cam.transform.forward * 2.6f;
            aim.y = Pile.I.HeightAt(aim.x, aim.z);
            long power = (long)System.Math.Max(40.0, Game.I.St[Stat.ShovelPower]);
            File.AppendAllText(Path.Combine(feelDir, "feel.txt"), $"shovel power {power}\n");
            void Scoop(float r, int fly, int knock)
            {
                var h = Pile.I.Scoop(aim, r, power);
                Pile.I.Dent(aim, r * 1.1f, 0.2f);
                Tools.I.swingPulse = 0.9f;
                FlyTokens.I.SpawnToPlayer(h.from, fly, 0, false, r * 0.55f, 2.8f);
                FlyTokens.I.SpawnAvalanche(aim, r * 0.95f, knock, 0, false, 1.9f);
            }
            Scoop(0.9f, 15, 14);
            yield return Frames("a_scoop", 2.4f);

            // B. Rapid shovel rhythm (3 scoops) seen from slightly further back
            Player.I.pitch = 24f;
            yield return Frames("b_rhythm", 2.0f, t => { if (Mathf.Abs(t - 0.0f) < 0.001f || Mathf.Abs(t - 0.5f) < 0.001f || Mathf.Abs(t - 1.0f) < 0.001f) Scoop(0.9f, 15, 14); });

            // C. Magnet stream: tokens leap and spiral into the poles
            Tools.I.Select(2);
            Player.I.pitch = 26f;
            yield return Frames("c_magnet", 1.6f, t =>
            {
                if (Mathf.Repeat(t, 0.085f) < 1f / 60f)
                {
                    var h = Pile.I.Scoop(aim, 0.6f, 4000);
                    FlyTokens.I.SpawnHelix(h.from, 9, 0, false, 0.55f);
                }
            });

            // D. Settling: wide view of knocked tokens coming to rest and sinking back into the heap
            Player.I.yaw = 0f; Player.I.pitch = 34f;
            Player.I.Teleport(new Vector3(2f, Player.GroundAt(2f, -19.5f), -19.5f));
            for (int k = 0; k < 4; k++) FlyTokens.I.SpawnAvalanche(aim + new Vector3(k - 1.5f, 0, 0.5f), 1.2f, 30, 0, k == 2, 2.6f);
            yield return Frames("d_settle", 4.0f, null, 12);

            // F. Pushers: stand on the Coin Drop Shelf facing the riser while the pushers shove the bed forward
            Player.I.Teleport(new Vector3(9.5f, -3.4f, -23.2f));
            Player.I.yaw = 196f; Player.I.pitch = 10f;
            yield return Frames("f_pushers", 6.0f, null, 18);

            // E. Deposit: tokens pour from the bag into the TOKEN EXCHANGE tray and slide in
            Player.I.Teleport(new Vector3(-3.8f, 0f, -32.6f));
            Player.I.yaw = -152f; Player.I.pitch = 14f;
            var ds = World.I ? World.I.mainDeposit : null;
            yield return Frames("e_deposit", 1.8f, t =>
            {
                if (ds && Mathf.Repeat(t, 0.12f) < 1f / 60f)
                    FlyTokens.I.SpawnArc(Player.I.cam.transform.position + Player.I.cam.transform.forward * 0.6f - Player.I.cam.transform.up * 0.45f, ds.TrayWorldPos, 4, 0, false);
            });
            Time.captureDeltaTime = 0f;
            Application.Quit();
        }

        IEnumerator Snap(string name)
        {
            if (Camera.main) Camera.main.aspect = shotW / (float)shotH;
            yield return null;
            yield return null;
            pendingShot = Path.Combine(outDir, name + ".png");
            while (pendingShot != null) yield return null;
        }

        // ---- MODE 4: REAL-TIME FRAME-RATE HARNESS ----
        IEnumerator PerfRun()
        {
            Directory.CreateDirectory(perfDir);
            string path = Path.Combine(perfDir, "perf.txt");
            File.WriteAllText(path, $"=== ONE BILLION TOKENS PERF ({(Lite.On ? "PHONE" : "DESKTOP")}) {Screen.width}x{Screen.height} · {SystemInfo.graphicsDeviceName} · {SystemInfo.graphicsDeviceType} · quality {QualitySettings.names[QualitySettings.GetQualityLevel()]} ===\n");
            Perf.On = true;
            In.Bot = true; // keeps AutoQuality from rescaling mid-measurement, so runs compare 1:1
            void Grant(float minutes)
            {
                var s = Game.I.S;
                foreach (var u in Content.Upgrades)
                    for (int i = s.up[u.index]; i < u.max && u.TimeAt(i) < minutes; i++) s.up[u.index]++;
                s.points += 30;
                s.Recalc();
                Game.Dirty();
            }

            yield return Measure(path, "menu", 6f);

            In.Bot = true;
            Game.I.Begin(false);
            yield return new WaitForSecondsRealtime(0.5f);
            Player.I.Teleport(new Vector3(0f, 0f, -33f));
            Player.I.yaw = 0f; Player.I.pitch = 14f;
            // Let the GPU clock up and every shader variant compile before anything is timed
            float warm = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - warm < 8f) yield return null;
            yield return Measure(path, "deck_view", 6f);

            // Renderer census: what fills the draw-call budget
            {
                var byMesh = new Dictionary<string, int>();
                int total = 0, shadowCasters = 0;
                long staticTris = 0;
                foreach (var mr in FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
                {
                    if (!mr.enabled || !mr.gameObject.activeInHierarchy) continue;
                    total++;
                    if (mr.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off) shadowCasters++;
                    var mf = mr.GetComponent<MeshFilter>();
                    string k = mf && mf.sharedMesh ? mf.sharedMesh.name : "?";
                    byMesh[k] = byMesh.TryGetValue(k, out int c) ? c + 1 : 1;
                    if (mf && mf.sharedMesh)
                        for (int sm = 0; sm < mf.sharedMesh.subMeshCount; sm++) staticTris += mf.sharedMesh.GetIndexCount(sm) / 3;
                }
                int lights = 0, shadowLights = 0;
                foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.enabled && l.gameObject.activeInHierarchy) { lights++; if (l.shadows != LightShadows.None) shadowLights++; }
                File.AppendAllText(path, $"census: {total} mesh renderers ({shadowCasters} cast shadows, {staticTris / 1000}k tris), {lights} lights ({shadowLights} shadowed), {FindObjectsByType<SkinnedMeshRenderer>(FindObjectsSortMode.None).Length} skinned\n  top meshes: " +
                    string.Join(", ", byMesh.OrderByDescending(x => x.Value).Take(18).Select(x => $"{x.Key} x{x.Value}")) + "\n");
            }

            // GPU feature sweep on the heaviest view (whole machine in frame)
            float detail0 = Settings.PileDetail, scale0 = Settings.RenderScale;
            bool bloom0 = Settings.Bloom;
            int shadows0 = Settings.Shadows;
            Settings.PileDetail = 0.5f;
            yield return Measure(path, "sweep_detail50", 4f);
            Settings.PileDetail = detail0;
            Settings.Shadows = 0; Settings.ApplyGraphics();
            yield return Measure(path, "sweep_noShadow", 4f);
            Settings.Shadows = shadows0; Settings.Bloom = false; Settings.ApplyGraphics();
            yield return Measure(path, "sweep_noBloom", 4f);
            Settings.Bloom = bloom0; Settings.RenderScale = 0.6f; Settings.ApplyGraphics();
            yield return Measure(path, "sweep_scale60", 4f);
            Settings.RenderScale = scale0; Settings.ApplyGraphics();
            // GPU feature costs at the current settings (each restored right after)
            bool ssao0 = Settings.Ssao;
            Settings.Ssao = false;
            yield return Measure(path, "sweep_noSsao", 4f);
            Settings.Ssao = ssao0;
            var rp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
            int ms0 = rp ? rp.msaaSampleCount : 1;
            if (rp) rp.msaaSampleCount = 1;
            yield return Measure(path, "sweep_msaa1", 4f);
            if (rp) rp.msaaSampleCount = ms0;
            var ld = RenderSettings.sun ? UnityEngine.Rendering.Universal.LightExtensions.GetUniversalAdditionalLightData(RenderSettings.sun) : null;
            if (ld)
            {
                var q0 = ld.softShadowQuality;
                ld.softShadowQuality = UnityEngine.Rendering.Universal.SoftShadowQuality.Low;
                yield return Measure(path, "sweep_softLow", 4f);
                ld.softShadowQuality = q0;
            }
            Pile.I.enabled = false;
            yield return Measure(path, "sweep_pileFrozen", 4f);
            Pile.I.enabled = true;
            yield return Measure(path, "deck_view_again", 6f);

            var bot = Bot.Run(Path.Combine(perfDir, "perf_bot.log"));
            yield return Measure(path, "early_play", 10f);

            Grant(60f);
            yield return Measure(path, "mid_play", 12f);

            Grant(400f);
            yield return Measure(path, "late_play", 12f);

            Destroy(bot.gameObject);
            In.bFire = In.bAlt = In.bJump = In.bSprint = In.bInteract = In.bCrouch = false;
            In.bMove = Vector2.zero;
            Player.I.Teleport(new Vector3(0f, 0f, -33f));
            Player.I.yaw = 0f; Player.I.pitch = 18f;
            yield return Measure(path, "late_overview", 6f);

            In.Pick(Device.Pad);
            Ui.I.Open("tree");
            yield return Measure(path, "ui_tree", 4f);
            Ui.I.Open("shop");
            yield return Measure(path, "ui_shop", 4f);
            Ui.PerfLiveBackdrop = true;
            yield return Measure(path, "ui_shop_live", 3f);
            Ui.PerfLiveBackdrop = false;
            In.Pick(Device.Keys);
            yield return Measure(path, "ui_shop_noRing", 3f);
            In.Pick(Device.Pad);
            Ui.I.Open("stats");
            yield return Measure(path, "ui_stats", 3f);
            Ui.I.Open("settings");
            yield return Measure(path, "ui_settings", 3f);
            Ui.I.Open(null);
            Perf.On = false;
        }

        static IEnumerator Measure(string path, string name, float secs)
        {
            bool vsync = System.Array.IndexOf(Cli.Args, "-obt-vsync") >= 0;
            QualitySettings.vSyncCount = vsync ? AutoQuality.PaceDiv : 0; // keep whatever adaptive pacing chose
            Application.targetFrameRate = -1;
            yield return new WaitForSecondsRealtime(0.75f);
            var dt = new List<float>(4096);
            var cpuMain = new List<double>(4096);
            var cpuRender = new List<double>(4096);
            var gpu = new List<double>(4096);
            var ft = new FrameTiming[1];
            using var gcRec = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocated In Frame");
            using var batchRec = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count");
            using var passRec = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            using var triRec = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            double gcSum = 0, batchSum = 0, passSum = 0, triSum = 0, tilesSum = 0;
            int gcs0 = System.GC.CollectionCount(0);
            Perf.Reset();
            float t0 = Time.realtimeSinceStartup;
            int frames = 0;
            var csv = new System.Text.StringBuilder("frame,dt,cpuMain,cpuRender,gpu,pile,fly,pileRender,ui,world,tools,pileVersion\n");
            var last = new double[(int)Perf.K.Count];
            double hz0 = Screen.currentResolution.refreshRateRatio.value;
            int pacedMissed = 0, halfFrames = 0;
            while (Time.realtimeSinceStartup - t0 < secs)
            {
                yield return null;
                frames++;
                // late against the rate adaptive pacing chose for this frame (every refresh, or every other one)
                if (hz0 > 1 && Time.unscaledDeltaTime * 1000.0 > 1000.0 / hz0 * AutoQuality.PaceDiv * 1.5) pacedMissed++;
                if (AutoQuality.PaceDiv > 1) halfFrames++;
                dt.Add(Time.unscaledDeltaTime * 1000f);
                FrameTimingManager.CaptureFrameTimings();
                double cm = -1, cr = -1, gp = -1;
                if (FrameTimingManager.GetLatestTimings(1, ft) > 0)
                {
                    cpuMain.Add(cm = ft[0].cpuMainThreadFrameTime);
                    cpuRender.Add(cr = ft[0].cpuRenderThreadFrameTime);
                    gpu.Add(gp = ft[0].gpuFrameTime);
                }
                double D(Perf.K k) { double v = Perf.Total(k), d = v - last[(int)k]; last[(int)k] = v; return d; }
                csv.Append($"{frames},{Time.unscaledDeltaTime * 1000f:0.000},{cm:0.000},{cr:0.000},{gp:0.000},{D(Perf.K.Pile):0.000},{D(Perf.K.Fly):0.000},{D(Perf.K.PileRender):0.000},{D(Perf.K.Ui):0.000},{D(Perf.K.World):0.000},{D(Perf.K.Tools):0.000},{(Pile.I ? Pile.I.Version : 0)}\n");
                if (gcRec.Valid) gcSum += gcRec.LastValue;
                if (batchRec.Valid) batchSum += batchRec.LastValue;
                if (passRec.Valid) passSum += passRec.LastValue;
                if (triRec.Valid) triSum += triRec.LastValue;
                if (Pile.I) tilesSum += Pile.I.ActiveTiles;
            }
            int gcs = System.GC.CollectionCount(0) - gcs0;
            dt.Sort();
            float P(float q) => dt[Mathf.Clamp(Mathf.RoundToInt(q * (dt.Count - 1)), 0, dt.Count - 1)];
            float avg = dt.Average();
            string Avg(List<double> l) => l.Count == 0 ? "n/a" : l.Average().ToString("0.00");
            string Pct(List<double> l, float q) { if (l.Count == 0) return "n/a"; var c = l.OrderBy(v => v).ToList(); return c[Mathf.RoundToInt(q * (c.Count - 1))].ToString("0.00"); }
            int over16 = dt.Count(v => v > 16.7f), over33 = dt.Count(v => v > 33.4f);
            double hz = Screen.currentResolution.refreshRateRatio.value;
            float slot = hz > 1 ? (float)(1000.0 / hz) : 16.67f;
            int missed = dt.Count(v => v > slot * 1.5f);
            var sb = new System.Text.StringBuilder();
            sb.AppendLine($"{name,-14} {frames,5} frames | frame avg {avg:0.00} p50 {P(0.5f):0.00} p95 {P(0.95f):0.00} p99 {P(0.99f):0.00} max {dt[dt.Count - 1]:0.00} ms ({1000f / avg:0} fps) | >16.7ms {over16} >33ms {over33}" + (vsync ? $" | vsync {hz:0}Hz missed {missed} ({100f * missed / frames:0.0}%) | paced late {100f * pacedMissed / frames:0.0}%, half-rate {100f * halfFrames / frames:0}% of frames" : ""));
            sb.AppendLine($"{"",-14} cpu main {Avg(cpuMain)} (p95 {Pct(cpuMain, 0.95f)}) render {Avg(cpuRender)} gpu {Avg(gpu)} (p95 {Pct(gpu, 0.95f)}) ms | gc {(gcRec.Valid ? (gcSum / frames / 1024.0).ToString("0.0") + " KB/f" : "n/a")} {gcs} GCs | batches {(batchRec.Valid ? (batchSum / frames).ToString("0") : "n/a")} setpass {(passRec.Valid ? (passSum / frames).ToString("0") : "n/a")} tris {(triRec.Valid ? (triSum / frames / 1e6).ToString("0.00") + "M" : "n/a")} | pile tiles sliding {tilesSum / frames:0}/1024");
            var sys = new List<(string k, double ms)>();
            for (int k = 0; k < (int)Perf.K.Count; k++) sys.Add((((Perf.K)k).ToString(), Perf.Ms((Perf.K)k, frames)));
            sb.AppendLine($"{"",-14} systems ms/f: " + string.Join("  ", sys.OrderByDescending(x => x.ms).Select(x => $"{x.k} {x.ms:0.000}")));
            File.AppendAllText(path, sb.ToString());
            File.WriteAllText(Path.Combine(Path.GetDirectoryName(path), name + ".csv"), csv.ToString());
        }
    }
}
