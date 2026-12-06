using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace OBT
{
    /// Trailer footage harness (run the player with -batchmode; it renders off screen):
    ///   -obt-film <folder> <shots.json>
    /// Plays a shot list at a fixed frame rate (game time steps exactly 1/fps per frame, however slow the capture)
    /// and pipes every presented frame into ffmpeg, one lossless-ish clip per shot (<folder>/<name>.mp4). The game
    /// sounds the shot triggers are written next to it (<name>.sfx.txt: "t name volume pitch" one-shots and
    /// "t loop name volume pitch" loop levels) so art/trailer/edit.py can rebuild them from the real clips.
    ///
    /// shots.json: { "setup": "early" | "late" | "full", "fps": 60, "shots": [ {
    ///     "name": "...", "secs": 4, "warm": 1,
    ///     "mode": "free" | "fps",            free = a flying camera, fps = the player's eyes with the held tool
    ///     "keys": [t, x, y, z, yaw, pitch, fov, ...],   camera keys (7 numbers each), smoothed (Catmull-Rom)
    ///     "ground": false,                    fps: y is the eye's height above the pile / floor
    ///     "tool": 1, "hud": false,
    ///     "fire": [t0, t1, ...], "alt": [t0, t1, ...],   held trigger spans
    ///     "events": ["t:big:TITLE|subtitle", "t:spray:x,y,z,count,tier", "t:burst:x,y,z", "t:gate", "t:open:shop"] } ] }
    [DefaultExecutionOrder(-100)]
    public class Film : MonoBehaviour
    {
        [Serializable] class ShotList { public string setup = "early"; public int fps = 60; public Clip[] shots; }

        [Serializable]
        class Clip
        {
            public string name;
            public float secs = 4f, warm = 1f;
            public string mode = "free";
            public float[] keys, fire, alt;
            public bool ground, hud;
            public int tool = -1;
            public string[] events;
        }

        struct Key { public float t; public Vector3 p; public float yaw, pitch, fov; }

        static string dir, spec;
        public static bool On;
        static StringBuilder sfxLog;
        static float shotT;
        static bool rolling;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var a = Cli.Args;
            int i = Array.IndexOf(a, "-obt-film");
            if (i < 0 || i + 2 >= a.Length) return;
            dir = a[i + 1];
            spec = a[i + 2];
            On = true;
            Smoke.On = true;
            Application.runInBackground = true;
            Game.NoSave = true;
            var g = new GameObject("Film");
            DontDestroyOnLoad(g);
            g.AddComponent<Film>();
        }

        /// Sfx.Play reports here while a shot is rolling (the game itself stays silent in bot mode).
        public static void Heard(string name, float volume, float pitch)
        {
            if (rolling) sfxLog.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0:0.000} {1} {2:0.000} {3:0.000}", shotT, name, volume, pitch));
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(dir);
            var list = JsonUtility.FromJson<ShotList>(File.ReadAllText(spec));
            for (int k = 0; k < 20; k++) yield return null;
            In.Bot = true;
            Game.I.Begin(false);
            Setup(list.setup);
            for (int k = 0; k < 30; k++) yield return null;
            snap = Pile.I.SaveBytes();

            // OBT_FILM_ONLY=a,b refilms just those shots
            var only = Environment.GetEnvironmentVariable("OBT_FILM_ONLY");
            var pick = string.IsNullOrEmpty(only) ? null : new HashSet<string>(only.Split(','));
            float dt = 1f / Mathf.Max(1, list.fps);
            Time.captureDeltaTime = dt;
            foreach (var shot in list.shots)
                if (pick == null || pick.Contains(shot.name))
                    yield return Roll(shot, list.fps, dt);
            Time.captureDeltaTime = 0f;
            Application.Quit();
        }

        static void Setup(string setup)
        {
            var g = Game.I;
            var st = g.S;
            if (setup == "late" || setup == "full")
            {
                // "late": the kit a ~6 h run owns; "full": everything (all gates open, every tool and bot)
                foreach (var u in Content.Upgrades)
                    for (int i = st.up[u.index]; i < u.max && (setup == "full" || u.TimeAt(i) < 400f); i++) st.up[u.index]++;
                if (setup == "full")
                    foreach (var n in Content.Nodes) st.nd[n.index] = n.max; // every proficiency: full reach and power
                st.upgradesBought = Math.Max(st.upgradesBought, 200);
                st.Recalc();
                Game.I.taskIdx = Content.Tasks.Count; // no tutorial hints on screen
                Game.Dirty();
                // Dig every open shelf down to a pushed bed, the way a long run leaves it
                for (float x = -31f; x <= 31f; x += 2.5f)
                    for (float z = -19f; z <= 31.5f; z += 2.5f)
                    {
                        float keep = VaultLayout.LevelY(VaultLayout.ShelfAt(z)) + 0.9f;
                        long amt = (long)Mathf.Max(0f, (Pile.I.HeightAt(x, z) - keep) * Pile.I.TokensPerMeter * 150f);
                        if (amt > 0) Pile.I.Scoop(new Vector3(x, 0, z), 2.6f, amt);
                    }
                Pile.I.FlushImmediate();
            }
        }

        IEnumerator Roll(Clip shot, int fps, float dt)
        {
            var keys = Keys(shot.keys);
            if (keys.Count == 0) yield break;
            bool free = shot.mode != "fps";
            var player = Player.I;
            var cam = player.cam;
            var vm = ViewModel.I ? ViewModel.I.gameObject : null;
            Ui.HudHidden = !shot.hud;
            // Maxed tools strip the shelf bare in seconds, so every tool shot starts from the same untouched pile
            if (shot.tool >= 0 && snap != null) Pile.I.LoadBytes(snap);
            if (shot.tool >= 0) Tools.I.Select(shot.tool);
            HideSigns(!shot.hud);

            // Batch mode renders off screen: the camera draws into a 4K target every frame, which is averaged
            // down to 1080p (2x2 supersampling) with the HUD laid over it when the shot wants one.
            const int W = 1920, H = 1080;
            var big = new RenderTexture(W * 2, H * 2, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            big.Create();
            big.filterMode = FilterMode.Bilinear;
            var old = cam.targetTexture;
            cam.targetTexture = big;
            cam.aspect = W / (float)H;
            if (shot.hud) Shot.UiOn(W, H); else Shot.UiOff();
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
            var ff = StartEncoder(Path.Combine(dir, shot.name + ".mp4"), W, H, fps);
            var pipe = ff.StandardInput.BaseStream;
            var buf = new byte[W * H * 3];

            // Warm up on the first key so the pile, the pushers and the tool are settled when recording starts.
            var fired = new HashSet<int>();
            int warmFrames = Mathf.RoundToInt(shot.warm * fps);
            int frames = Mathf.RoundToInt(shot.secs * fps);
            sfxLog = new StringBuilder();
            for (int f = -warmFrames; f < frames; f++)
            {
                float t = Mathf.Max(0f, f * dt);
                shotT = t;
                rolling = f >= 0;
                Pose(Sample(keys, t), free, shot.ground, player, vm);
                In.bFire = Span(shot.fire, t) && f >= 0;
                In.bAlt = Span(shot.alt, t) && f >= 0;
                if (Game.I.BagRoom < 200) Game.I.bag = default;
                if (f >= 0) { Events(shot, t, fired); LogLoops(t); }
                // Batch mode draws nothing by itself: render the frame once everything has updated
                yield return new WaitForEndOfFrame();
                cam.Render();
                if (f < 0) continue;
                var sm = RenderTexture.GetTemporary(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                Graphics.Blit(big, sm);
                if (shot.hud) Shot.Composite(sm);
                var prev = RenderTexture.active;
                RenderTexture.active = sm;
                tex.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                tex.Apply(false);
                RenderTexture.active = prev;
                RenderTexture.ReleaseTemporary(sm);
                tex.GetRawTextureData<byte>().CopyTo(buf);
                pipe.Write(buf, 0, buf.Length);
            }
            rolling = false;
            In.bFire = In.bAlt = false;
            Ui.I?.Open(null); // a menu left open would cover the next shot
            pipe.Close();
            ff.WaitForExit();
            cam.targetTexture = old;
            big.Release();
            Destroy(tex);
            Shot.UiOff();
            File.WriteAllText(Path.Combine(dir, shot.name + ".sfx.txt"), sfxLog.ToString());
            if (vm) vm.SetActive(true);
            player.enabled = true;
            UnityEngine.Debug.Log($"OBT FILM {shot.name}: {frames} frames");
        }

        static Process StartEncoder(string path, int w, int h, int fps)
        {
            // Raw RGB frames arrive bottom row first; near-lossless H.264 keeps the edit sharp
            var psi = new ProcessStartInfo
            {
                FileName = File.Exists("/opt/homebrew/bin/ffmpeg") ? "/opt/homebrew/bin/ffmpeg" : "ffmpeg",
                Arguments = $"-v error -y -f rawvideo -pix_fmt rgb24 -s {w}x{h} -r {fps} -i - -vf vflip " +
                            $"-c:v libx264 -preset veryfast -crf 12 -pix_fmt yuv420p \"{path}\"",
                UseShellExecute = false,
                RedirectStandardInput = true,
                CreateNoWindow = true,
            };
            return Process.Start(psi);
        }

        static void Pose(Key k, bool free, bool ground, Player player, GameObject vm)
        {
            var cam = player.cam;
            if (free)
            {
                player.enabled = false;
                if (vm) vm.SetActive(false);
                player.transform.position = k.p;
                cam.transform.localPosition = Vector3.zero;
                cam.transform.rotation = Quaternion.Euler(k.pitch, k.yaw, 0f);
                cam.fieldOfView = k.fov;
            }
            else
            {
                player.enabled = true;
                if (vm) vm.SetActive(true);
                var p = k.p;
                if (ground) p.y += Player.GroundAt(p.x, p.z);
                player.Teleport(p);
                player.yaw = k.yaw;
                player.pitch = k.pitch;
            }
        }

        static void HideSigns(bool hide)
        {
            foreach (var t in FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (t.name == "GateSign") t.gameObject.SetActive(!hide && t.parent && t.parent.gameObject.activeSelf);
        }

        static byte[] snap;

        static void LogLoops(float t)
        {
            foreach (var h in AudioHandle.All)
                if (h.s && h.s.clip && !h.isAmbience && h.volume > 0.003f)
                    sfxLog.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0:0.000} loop {1} {2:0.000} {3:0.000}", t, h.s.clip.name, h.volume, h.pitch));
        }

        void Events(Clip shot, float t, HashSet<int> fired)
        {
            if (shot.events == null) return;
            for (int i = 0; i < shot.events.Length; i++)
            {
                if (fired.Contains(i)) continue;
                var parts = shot.events[i].Split(new[] { ':' }, 3);
                if (parts.Length < 2 || t < F(parts[0])) continue;
                fired.Add(i);
                string arg = parts.Length > 2 ? parts[2] : "";
                var n = arg.Split(',');
                switch (parts[1])
                {
                    case "big":
                        var bt = arg.Split('|');
                        Game.Big(bt[0], bt.Length > 1 ? bt[1] : "");
                        break;
                    case "spray": // x,y,z,count,tier : a fountain of coins (the payout)
                        var at = new Vector3(F(n[0]), F(n[1]), F(n[2]));
                        int count = (int)F(n[3]), tier = (int)F(n[4]);
                        for (int c = 0; c < count; c++)
                        {
                            var v = new Vector3(UnityEngine.Random.Range(-3f, 3f), UnityEngine.Random.Range(6f, 12f), UnityEngine.Random.Range(-5f, -1f));
                            FlyTokens.I?.SpawnFall(at + UnityEngine.Random.insideUnitSphere * 0.6f, v, tier, c % 7 == 0, 4f);
                        }
                        break;
                    case "burst":
                        Vfx.I?.Burst(new Vector3(F(n[0]), F(n[1]), F(n[2])), new Color(1f, 0.8f, 0.3f), 40);
                        break;
                    case "spin": // kick the bonus wheel into a jackpot spin
                        World.I?.KickWheel();
                        break;
                    case "open": // a menu screen ("none" closes it)
                        Ui.I?.Open(arg == "none" ? null : arg);
                        break;
                    case "gate": // buy the next Shelf Gate Key
                        foreach (var u in Content.Upgrades)
                            if (u.id == "shelf_gate" && Game.I.S.up[u.index] < u.max) { Game.I.S.up[u.index]++; Game.I.S.Recalc(); Game.Dirty(); break; }
                        break;
                }
            }
        }

        static bool Span(float[] spans, float t)
        {
            if (spans == null) return false;
            for (int i = 0; i + 1 < spans.Length; i += 2)
                if (t >= spans[i] && t < spans[i + 1]) return true;
            return false;
        }

        static List<Key> Keys(float[] k)
        {
            var list = new List<Key>();
            if (k == null) return list;
            for (int i = 0; i + 6 < k.Length; i += 7)
                list.Add(new Key { t = k[i], p = new Vector3(k[i + 1], k[i + 2], k[i + 3]), yaw = k[i + 4], pitch = k[i + 5], fov = k[i + 6] });
            return list;
        }

        /// Catmull-Rom through the keys with eased timing, so camera moves start and stop softly.
        static Key Sample(List<Key> keys, float t)
        {
            if (keys.Count == 1 || t <= keys[0].t) return keys[0];
            if (t >= keys[keys.Count - 1].t) return keys[keys.Count - 1];
            int i = 0;
            while (i < keys.Count - 2 && t > keys[i + 1].t) i++;
            var a = keys[Mathf.Max(0, i - 1)];
            var b = keys[i];
            var c = keys[i + 1];
            var d = keys[Mathf.Min(keys.Count - 1, i + 2)];
            float u = Mathf.InverseLerp(b.t, c.t, t);
            if (keys.Count == 2) u = u * u * (3f - 2f * u);
            return new Key
            {
                t = t,
                p = Cr(a.p, b.p, c.p, d.p, u),
                yaw = Cr(a.yaw, b.yaw, c.yaw, d.yaw, u),
                pitch = Cr(a.pitch, b.pitch, c.pitch, d.pitch, u),
                fov = Cr(a.fov, b.fov, c.fov, d.fov, u),
            };
        }

        static Vector3 Cr(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float u) =>
            new Vector3(Cr(a.x, b.x, c.x, d.x, u), Cr(a.y, b.y, c.y, d.y, u), Cr(a.z, b.z, c.z, d.z, u));

        static float Cr(float a, float b, float c, float d, float u) =>
            0.5f * (2f * b + (-a + c) * u + (2f * a - 5f * b + 4f * c - d) * u * u + (-a + 3f * b - 3f * c + d) * u * u * u);

        static float F(string s) => float.Parse(s.Trim(), CultureInfo.InvariantCulture);
    }
}
