using System.Collections;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace OBT
{
    /// Fixed-view screenshot harness (windowed player):
    ///   -obt-look <folder> <views> : starts a run and captures the presented frame (HUD included) for each view,
    ///                                views = "name:x,y,z,yaw,pitch[,tool];name2:...". Used to inspect set dressing
    ///                                and to shoot website stills.
    ///   -obt-look-nohud              : hide the HUD and the shelf-gate prompt signs (clean stills)
    ///   -obt-look-late               : unlock the upgrades a ~6 h run has and dig every shelf down to a pushed bed
    [DefaultExecutionOrder(10000)]
    public class Look : MonoBehaviour
    {
        static string dir, spec;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var a = Cli.Args;
            int i = System.Array.IndexOf(a, "-obt-look");
            if (i < 0 || i + 2 >= a.Length) return;
            dir = a[i + 1];
            spec = a[i + 2];
            Smoke.On = true;
            Application.runInBackground = true;
            Game.NoSave = true;
            var g = new GameObject("Look");
            DontDestroyOnLoad(g);
            g.AddComponent<Look>();
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(dir);
            yield return new WaitForSecondsRealtime(2f);
            In.Bot = true;
            Game.I.Begin(false);
            var args = Cli.Args;
            if (System.Array.IndexOf(args, "-obt-look-late") >= 0)
            {
                var st = Game.I.S;
                foreach (var u in Content.Upgrades)
                    for (int i = 0; i < u.max && u.TimeAt(i) < 400f; i++) st.up[u.index]++;
                st.Recalc();
                Game.Dirty();
                for (float x = -31f; x <= 31f; x += 2.5f)
                    for (float z = -19f; z <= 31.5f; z += 2.5f)
                    {
                        float keep = VaultLayout.LevelY(VaultLayout.ShelfAt(z)) + 0.9f;
                        long amt = (long)Mathf.Max(0f, (Pile.I.HeightAt(x, z) - keep) * Pile.I.TokensPerMeter * 150f);
                        if (amt > 0) Pile.I.Scoop(new Vector3(x, 0, z), 2.6f, amt);
                    }
                Pile.I.FlushImmediate();
            }
            if (System.Array.IndexOf(args, "-obt-look-nohud") >= 0) Ui.HudHidden = true;
            for (int k = 0; k < 30; k++) yield return null;
            int pi = System.Array.IndexOf(Cli.Args, "-obt-look-probe");
            if (pi >= 0 && pi + 1 < Cli.Args.Length)
            {
                // List every renderer whose bounds hold a probe point ("x,y,z;x,y,z"), to identify stray geometry
                var sb = new System.Text.StringBuilder();
                foreach (var pt in Cli.Args[pi + 1].Split(';'))
                {
                    var c = System.Array.ConvertAll(pt.Split(','), s => float.Parse(s, CultureInfo.InvariantCulture));
                    var p = new Vector3(c[0], c[1], c[2]);
                    sb.AppendLine($"== {p}");
                    foreach (var r in FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                        if (r.enabled && r.bounds.Contains(p))
                            sb.AppendLine($"  {PathOf(r.transform)} [{r.GetType().Name}] mat={(r.sharedMaterial ? r.sharedMaterial.name : "-")} " +
                                          $"shader={(r.sharedMaterial ? r.sharedMaterial.shader.name : "-")} bounds={r.bounds.min}..{r.bounds.max}");
                }
                File.WriteAllText(System.IO.Path.Combine(dir, "probe.txt"), sb.ToString());
            }
            foreach (var view in spec.Split(';'))
            {
                var nv = view.Split(':');
                if (nv.Length != 2) continue;
                var f = System.Array.ConvertAll(nv[1].Split(','), s => float.Parse(s, CultureInfo.InvariantCulture));
                Player.I.Teleport(new Vector3(f[0], f[1], f[2]));
                Player.I.yaw = f[3];
                Player.I.pitch = f[4];
                if (f.Length > 5) Tools.I.Select((int)f[5]);
                for (int k = 0; k < 40; k++) yield return null;
                if (Ui.HudHidden)
                    foreach (var t in FindObjectsByType<Transform>(FindObjectsSortMode.None))
                        if (t.name == "GateSign") t.gameObject.SetActive(false);
                yield return null;
                yield return new WaitForEndOfFrame();
                var tex = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(dir, nv[0] + ".png"), tex.EncodeToPNG());
                Destroy(tex);
            }
            Application.Quit();
        }

        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
    }
}
