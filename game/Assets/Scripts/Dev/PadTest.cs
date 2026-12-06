using System.Collections;
using System.IO;
using UnityEngine;

namespace OBT
{
    /// Automated Xbox Controller Menu Navigation Audit (-obt-pad <logfile>):
    /// Forces Device.Pad, opens every menu screen & tab, runs a 4-direction BFS via Ui.AuditNav(),
    /// and verifies 100% of interactive controls are cleanly reachable by D-pad / Left Stick!
    [DefaultExecutionOrder(10001)]
    public class PadTest : MonoBehaviour
    {
        static string logPath;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var a = Cli.Args;
            int idx = System.Array.IndexOf(a, "-obt-pad");
            if (idx < 0 || idx + 1 >= a.Length) return;
            logPath = a[idx + 1];
            Application.runInBackground = true;
            Game.NoSave = true;
            var g = new GameObject("PadTest");
            DontDestroyOnLoad(g);
            g.AddComponent<PadTest>();
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(logPath)));
            File.WriteAllText(logPath, "=== ONE BILLION TOKENS — XBOX CONTROLLER MENU AUDIT ===\n");
            if (Application.isBatchMode) Shot.UiOn(1600, 900);
            yield return new WaitForSecondsRealtime(1.2f);

            In.Pick(Device.Pad);
            int totalScreens = 0, failedScreens = 0;

            IEnumerator Check(string label, string scr)
            {
                Ui.I.Open(scr, null, false);
                yield return null;
                yield return null;
                yield return null;
                var (total, reached, missed) = Ui.I.AuditNav();
                totalScreens++;
                bool ok = total > 0 && missed.Count == 0;
                if (!ok) failedScreens++;
                string msg = $"{(ok ? "PASS" : "FAIL")} {label,-16} : {reached}/{total} reachable" +
                    (missed.Count > 0 ? $" | missed: {string.Join(", ", missed)}" : "");
                File.AppendAllText(logPath, msg + "\n");
                Debug.Log("OBT PadTest: " + msg);
            }

            // Main menu before entering game
            yield return Check("main_menu", "menu");
            yield return Check("settings_menu", "settings");
            yield return Check("controls_menu", "controls");

            // Enter live vault with plenty of credits/points & unlocks so all shop/tree items are active!
            Game.I.Begin(false);
            foreach (var u in Content.Upgrades)
                if (u.req == null) Game.I.S.up[u.index] = Mathf.Min(1, u.max);
            Game.I.S.credits = 50000;
            Game.I.S.points = 15;
            Game.I.S.Recalc();
            Game.Dirty();
            yield return null;

            yield return Check("prof_tree", "tree");
            yield return Check("upgrades_shop", "shop");
            yield return Check("vault_stats", "stats");
            yield return Check("pause_menu", "pause");
            yield return Check("pause_settings", "settings");

            string summary = $"\nSUMMARY: {totalScreens - failedScreens}/{totalScreens} screens PASSED (failures={failedScreens})\n";
            File.AppendAllText(logPath, summary);
            Debug.Log("OBT PadTest:" + summary);
            yield return new WaitForSecondsRealtime(0.3f);
            Application.Quit();
        }
    }
}
