using System;
using System.Collections.Generic;
using UnityEngine;

namespace OBT
{
    /// Runs the living Coin-Pusher Colossus:
    ///   - Main Deposit Station, Upgrade Kiosk, deployable Pocket Hoppers
    ///   - Gutter chutes along the glass (interactive banking + passive suction once restored)
    ///   - Token elevators (fast travel back to the Service Deck)
    ///   - Conveyor rails and payout drains (late-game automation)
    ///   - Buried jackpot capsules and 10 buried arcade relics
    ///   - Machine motion: pusher blocks, bonus wheel, floor spinners and the drop-chute token stream
    ///   - Shelf discovery announcements as you dig deeper
    public class World : MonoBehaviour
    {
        public static World I { get; private set; }

        /// Just inside the funnel mouth of a WallChute model (origin at the wall base, front facing +Z)
        public static Vector3 ChuteMouth(Transform ch) => ch.position + ch.rotation * new Vector3(0f, 0.30f, 0.30f);

        public DepositStation mainDeposit;
        public Transform kioskTransform;
        /// Pusher block per [level * PusherModules + module] (null where a shelf has no pusher)
        public Transform[] pushers;
        public Transform wheelDisc;
        public List<Transform> spinners = new List<Transform>();
        public TextMesh marqueeText;
        public GameObject hopperPrefab;
        public List<Transform> wallChutes = new List<Transform>();
        public List<Transform> lifts = new List<Transform>();
        public List<GameObject> conveyors = new List<GameObject>();
        public List<GameObject> relicObjs = new List<GameObject>();
        public List<GameObject> jackpotPods = new List<GameObject>();

        public readonly List<DepositStation> hoppers = new List<DepositStation>();
        readonly List<LineRenderer> relicBeacons = new List<LineRenderer>();
        readonly List<LineRenderer> podBeacons = new List<LineRenderer>();

        public int deepestFloor;
        public string prompt;
        public GameObject focusObj;
        Action focusAction;

        float autoTickT, marqueeT, chuteHold;
        int chuteIdx;
        float wheelSpin = 0.35f, chuteT;
        // Light curtains along each closed ledge: gates[l] blocks the way down onto shelf l
        readonly GameObject[] gates = new GameObject[VaultLayout.Levels];
        int shownOpen = -1;
        bool shownSigns;
        // Gate sign text and its colours, faded out with distance so a far sign isn't unreadable clutter
        readonly List<(TextMesh tm, Color c)>[] signText = new List<(TextMesh, Color)>[VaultLayout.Levels];
        readonly float[] signAlpha = new float[VaultLayout.Levels];
        readonly List<(LineRenderer lr, float w0, Color c)>[] gateBeams = new List<(LineRenderer, float, Color)>[VaultLayout.Levels];
        readonly Vector3[] beamPts = new Vector3[3];
        Vector3 beamEye = new Vector3(1e6f, 0f, 0f);
        float beamPx;

        void Awake() { I = this; }

        void Start() => WorldText.ApplyAll();

        public void ResetSession(bool loaded)
        {
            foreach (var h in hoppers) if (h) Destroy(h.gameObject);
            hoppers.Clear();
            SweeperFlock.I?.ClearAll();
            deepestFloor = (int)(Game.I?.S.Get("deepest_floor") ?? 0);
            RefreshRelics();
            RefreshInfrastructure();
            EnsureBeacons();
        }

        LineRenderer MakeBeacon(string name, Color col, float width)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var lr = go.AddComponent<LineRenderer>();
            lr.material = Vfx.I && Vfx.I.beamMat ? Vfx.I.beamMat : new Material(Shader.Find("OBT/Beam"));
            lr.positionCount = 2;
            lr.startWidth = width;
            lr.endWidth = width * 0.25f;
            lr.startColor = col * 1.9f;
            lr.endColor = new Color(col.r, col.g, col.b, 0.05f);
            lr.useWorldSpace = true;
            go.SetActive(false);
            return lr;
        }

        void EnsureBeacons()
        {
            if (relicBeacons.Count == 0)
                for (int i = 0; i < relicObjs.Count; i++)
                    relicBeacons.Add(MakeBeacon($"RelicBeacon_{i}", new Color(1.0f, 0.84f, 0.28f), 0.22f));
            if (podBeacons.Count == 0)
                for (int i = 0; i < jackpotPods.Count; i++)
                    podBeacons.Add(MakeBeacon($"PodBeacon_{i}", new Color(1.0f, 0.34f, 0.88f), 0.28f));
        }

        public void KickWheel() => wheelSpin = 4.5f;

        public void NotifyFloorReached(int floor)
        {
            if (floor <= deepestFloor || floor >= VaultLayout.Levels) return;
            deepestFloor = floor;
            Game.I.S.Max("deepest_floor", floor);
            Sfx.Play("floor", 0.85f);
            Game.Big($"SHELF {VaultLayout.LevelCode[floor]} REACHED!", VaultLayout.LevelName[floor] + $" — every token on this shelf is worth x{VaultLayout.TierValue[floor]}!");
            Game.Dirty();
        }

        public void DeployHopper(Vector3 pos, float yaw)
        {
            if (!hopperPrefab) return;
            int limit = Math.Max(1, (int)Game.I.St[Stat.HopperLimit]);
            while (hoppers.Count >= limit)
            {
                if (hoppers[0]) Destroy(hoppers[0].gameObject);
                hoppers.RemoveAt(0);
            }
            var go = Instantiate(hopperPrefab, pos, Quaternion.Euler(0, yaw, 0));
            go.SetActive(true);
            var ds = go.GetComponent<DepositStation>() ?? go.AddComponent<DepositStation>();
            ds.isPortable = true;
            hoppers.Add(ds);
            Game.I.S.Inc("hoppers_placed");
            Game.Dirty();
        }

        public Vector3 NearestDropoff(Vector3 from)
        {
            Vector3 best = mainDeposit ? mainDeposit.TrayWorldPos : VaultLayout.DepositPos;
            float bestD = Vector3.SqrMagnitude(best - from);
            foreach (var h in hoppers)
            {
                if (!h) continue;
                float d = Vector3.SqrMagnitude(h.TrayWorldPos - from);
                if (d < bestD) { bestD = d; best = h.TrayWorldPos; }
            }
            if (Game.I && Game.I.St.Has(Stat.UActiveChutes))
            {
                foreach (var c in wallChutes)
                {
                    if (!c) continue;
                    float d = Vector3.SqrMagnitude(c.position - from);
                    if (d < bestD) { bestD = d; best = c.position; }
                }
            }
            return best;
        }

        void RefreshRelics()
        {
            var g = Game.I;
            for (int i = 0; i < relicObjs.Count && i < Content.Relics.Count; i++)
            {
                if (!relicObjs[i]) continue;
                bool owned = g && g.S.relics.Contains(Content.Relics[i].id);
                relicObjs[i].SetActive(!owned);
            }
        }

        static readonly Color[] ShelfAccent = {
            new Color(0.08f, 0.72f, 0.70f), new Color(0.50f, 0.30f, 1.00f), new Color(1.00f, 0.42f, 0.07f),
            new Color(0.50f, 0.82f, 0.16f), new Color(0.93f, 0.18f, 0.62f), new Color(0.90f, 0.10f, 0.18f)
        };

        void UpdateGates(Game g)
        {
            int open = g ? Mathf.Clamp((int)Math.Round(g.St[Stat.ShelvesOpen]), 1, VaultLayout.Levels) : 1;
            VaultLayout.OpenShelves = open;
            bool signs = g && g.playing; // the title screen shows the machine without gameplay labels
            if (open == shownOpen && signs == shownSigns) return;
            shownSigns = signs;
            bool announce = shownOpen > 0 && open > shownOpen && g && g.playing;
            shownOpen = open;
            for (int l = 1; l < VaultLayout.Levels; l++)
            {
                if (!gates[l]) gates[l] = BuildGate(l);
                gates[l].SetActive(l >= open);
                // Only the next gate down carries its sign and its light curtain. The deeper curtains sit 18+ m away,
                // where their thin beams break into crawling dotted lines, and the gate geometry already reads as closed.
                foreach (Transform c in gates[l].transform)
                    if (c.name == "Beam") c.gameObject.SetActive(l == open);
                    else if (c.name == "GateSign") c.gameObject.SetActive(l == open && signs);
            }
            if (announce)
            {
                int s = open - 1;
                Sfx.Play("floor", 0.9f);
                Story.Gate(s);
                Game.Big($"GATE OPEN · {VaultLayout.LevelCode[s]}", $"{VaultLayout.LevelName[s]} is open. Tokens down there are worth x{VaultLayout.TierValue[s]}!");
            }
        }

        /// Keeps the next gate's light-curtain beams at least ~1.5 px wide on screen, dimming them by the same factor:
        /// a 6 cm beam seen from the far end of a shelf is a fraction of a pixel and breaks into crawling dots otherwise.
        void FitBeams(Camera cam)
        {
            if (!cam || shownOpen <= 0 || shownOpen >= VaultLayout.Levels) return;
            var list = gateBeams[shownOpen];
            if (list == null || list.Count == 0 || !list[0].lr || !list[0].lr.gameObject.activeInHierarchy) return;
            var rp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
            float rows = Mathf.Max(1f, cam.pixelHeight * (rp ? rp.renderScale : 1f));
            float px = 2f * Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad) / rows; // metres per pixel at 1 m
            var eye = cam.transform.position;
            if ((eye - beamEye).sqrMagnitude < 0.09f && Mathf.Abs(px - beamPx) < px * 0.03f) return;
            beamEye = eye;
            beamPx = px;
            foreach (var (lr, w0, c) in list)
            {
                if (!lr) continue;
                lr.GetPositions(beamPts);
                var wk = new Keyframe[3];
                var ak = new GradientAlphaKey[3];
                for (int i = 0; i < 3; i++)
                {
                    float need = 1.5f * Vector3.Distance(eye, beamPts[i]) * px;
                    float sc = Mathf.Max(1f, need / w0);
                    wk[i] = new Keyframe(i * 0.5f, sc);
                    ak[i] = new GradientAlphaKey(c.a / sc, i * 0.5f);
                }
                lr.widthCurve = new AnimationCurve(wk);
                var gr = new Gradient();
                gr.SetKeys(new[] { new GradientColorKey(c, 0f), new GradientColorKey(c, 1f) }, ak);
                lr.colorGradient = gr;
            }
        }

        void FadeSigns(Camera cam)
        {
            if (!cam) return;
            var eye = cam.transform.position;
            for (int l = 1; l < VaultLayout.Levels; l++)
            {
                var list = signText[l];
                if (list == null || list.Count == 0 || !list[0].tm || !list[0].tm.gameObject.activeInHierarchy) continue;
                float d = Vector3.Distance(eye, list[0].tm.transform.position);
                float a = Mathf.Clamp01((30f - d) / 10f); // full within 20 m, gone by 30 m
                if (Mathf.Abs(a - signAlpha[l]) < 0.02f && !(a == 0f && signAlpha[l] != 0f) && !(a == 1f && signAlpha[l] != 1f)) continue;
                signAlpha[l] = a;
                foreach (var (tm, c) in list)
                    if (tm) { var k = c; k.a *= a; tm.color = k; }
            }
        }

        GameObject BuildGate(int l)
        {
            var root = new GameObject($"ShelfGate_{VaultLayout.LevelCode[l]}");
            root.transform.SetParent(transform, false);
            float z = VaultLayout.ShelfZ[l] - 0.12f, y = VaultLayout.LevelY(l - 1);
            var col = ShelfAccent[l];
            for (int k = 0; k < 3; k++)
            {
                var go = new GameObject("Beam");
                go.transform.SetParent(root.transform, false);
                var lr = go.AddComponent<LineRenderer>();
                lr.material = Vfx.I && Vfx.I.beamMat ? Vfx.I.beamMat : new Material(Shader.Find("OBT/Beam"));
                lr.useWorldSpace = true;
                lr.positionCount = 3; // ends + middle, so the width and fade can follow distance along the beam
                float by = y + 0.45f + k * 0.5f;
                lr.SetPosition(0, new Vector3(-VaultLayout.Half + 0.3f, by, z));
                lr.SetPosition(1, new Vector3(0f, by, z));
                lr.SetPosition(2, new Vector3(VaultLayout.Half - 0.3f, by, z));
                float w0 = k == 1 ? 0.09f : 0.06f;
                lr.widthMultiplier = w0;
                lr.startColor = lr.endColor = col * 2.2f;
                lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                lr.receiveShadows = false;
                (gateBeams[l] ??= new List<(LineRenderer, float, Color)>()).Add((lr, w0, col * 2.2f));
            }
            // Two-line sign raised clear of the token sea, each line over a dark drop shadow for contrast.
            var sign = new GameObject("GateSign");
            sign.transform.SetParent(root.transform, false);
            sign.transform.position = new Vector3(0f, y + 3.5f, z);
            void Line(string text, float size, float dy, Color c)
            {
                for (int pass = 0; pass < 2; pass++)
                {
                    var go = new GameObject(pass == 0 ? "Shadow" : "Text");
                    go.transform.SetParent(sign.transform, false);
                    go.transform.localPosition = pass == 0 ? new Vector3(size * 0.32f, dy - size * 0.32f, 0.03f) : new Vector3(0f, dy, 0f);
                    var tm = go.AddComponent<TextMesh>();
                    WorldText.Apply(tm);
                    tm.text = text;
                    tm.fontSize = 72;
                    tm.characterSize = size;
                    tm.anchor = TextAnchor.MiddleCenter;
                    tm.alignment = TextAlignment.Center;
                    tm.fontStyle = FontStyle.Bold;
                    tm.color = pass == 0 ? new Color(0f, 0f, 0f, 0.9f) : c;
                    (signText[l] ??= new List<(TextMesh, Color)>()).Add((tm, tm.color));
                    go.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                }
            }
            Line($"{VaultLayout.LevelCode[l]} GATE · x{VaultLayout.TierValue[l]} VALUE", 0.1f, 0f, Color.Lerp(col, Color.white, 0.5f));
            Line("Buy a Shelf Gate Key in Upgrades", 0.055f, -0.72f, new Color(1f, 0.94f, 0.78f));
            return root;
        }

        /// Pusher blocks follow the pile's simulated faces; the wheel, spinners and drop chute keep the machine alive.
        void AnimateMachine(float dt)
        {
            if (pushers != null)
                for (int k = 0; k < pushers.Length && k < VaultLayout.PusherFace.Length; k++)
                {
                    var t = pushers[k];
                    if (!t) continue;
                    var lp = t.position;
                    lp.z = VaultLayout.PusherFace[k];
                    t.position = lp;
                }
            // The bonus wheel coasts, and kicks into a fast spin whenever a jackpot token reaches the bag
            if (FlyTokens.ArrivedJackpot > 0) wheelSpin = 4.5f;
            wheelSpin = Mathf.MoveTowards(wheelSpin, 0.35f, dt * 0.6f);
            // About the world axis the wheel faces: the FBX import turns the disc's own Z axis upright, and spinning
            // about it turned the wheel like a revolving door, showing its navy back half the time.
            if (wheelDisc) wheelDisc.Rotate(Vector3.forward, wheelSpin * Mathf.Rad2Deg * dt, Space.World);
            for (int i = 0; i < spinners.Count; i++)
                if (spinners[i]) spinners[i].Rotate(0f, (i % 2 == 0 ? 40f : -55f) * dt, 0f, Space.Self);
            // A steady trickle of tokens pours from the drop chute onto the Coin Drop Shelf
            if (FlyTokens.I && dt > 0f)
            {
                chuteT += dt * (Lite.On ? 5f : 9f);
                while (chuteT >= 1f)
                {
                    chuteT -= 1f;
                    var m = VaultLayout.DropChuteMouth + new Vector3(UnityEngine.Random.Range(-0.45f, 0.45f), 0f, UnityEngine.Random.Range(-0.2f, 0.2f));
                    FlyTokens.I.SpawnFall(m, new Vector3(UnityEngine.Random.Range(-0.4f, 0.4f), -0.5f, UnityEngine.Random.Range(0.6f, 1.6f)), 0, false, 3.2f);
                }
            }
        }

        void RefreshInfrastructure()
        {
            var st = Game.I?.St;
            if (st == null) return;
            bool convOn = st.Has(Stat.UConveyors);
            foreach (var c in conveyors) if (c) c.SetActive(convOn);
        }

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.World, pt); }

        void Tick()
        {
            var g = Game.I;
            var p = Player.I;

            AnimateMachine(Time.deltaTime);
            UpdateGates(g);
            FadeSigns(p ? p.cam : null);
            FitBeams(p ? p.cam : null);
            if (marqueeText && g)
            {
                marqueeT -= Time.unscaledDeltaTime;
                if (marqueeT <= 0f)
                {
                    marqueeT = 0.25f;
                    long left = Pile.I ? Math.Max(0L, Pile.I.Remaining) : Math.Max(0L, VaultLayout.TotalTokens - g.S.banked);
                    marqueeText.text = Num.Full(left);
                }
            }

            if (!g || !g.playing || !p || !p.cam) { prompt = null; focusObj = null; return; }

            RefreshInfrastructure();
            UpdateFocus(p);

            if (!In.Blocked && focusAction != null && (In.InteractDown || (In.Interact && focusObj && wallChutes.Exists(c => c && c.gameObject == focusObj))))
                focusAction.Invoke();

            // Passive Infrastructure Automation (Wall Chutes, Motorized Conveyors, Sub-Floor Vortex Drains!)
            autoTickT += Time.deltaTime;
            if (autoTickT >= 0.5f && Pile.I && Pile.I.Remaining > 0)
            {
                float step = autoTickT;
                autoTickT = 0f;
                double passivePerSec = 0;
                if (g.St.Has(Stat.UActiveChutes)) passivePerSec += g.St[Stat.ChuteSuction];
                if (g.St.Has(Stat.UConveyors)) passivePerSec += g.St[Stat.ConveyorRate];
                if (g.St.Has(Stat.UFloorDrains)) passivePerSec += g.St[Stat.GantryRate];
                if (passivePerSec > 0)
                {
                    long want = Math.Max(1L, (long)Math.Round(passivePerSec * step * (1.0 + g.flow * 0.25)));
                    Vector3 drainCenter = Vector3.zero;
                    Transform activeChute = null;
                    if (wallChutes.Count > 0)
                    {
                        // Stay on one chute for a few seconds so the suction reads as a steady stream, not random pops
                        if ((chuteHold -= step) <= 0f || chuteIdx >= wallChutes.Count)
                        {
                            chuteHold = 6f;
                            chuteIdx = UnityEngine.Random.Range(0, wallChutes.Count);
                        }
                        var ch = wallChutes[chuteIdx];
                        if (ch && Pile.I.FindTokens(ch.position, out var found)) { drainCenter = found; activeChute = ch; }
                        else chuteHold = 0f;
                    }
                    if (drainCenter == Vector3.zero) Pile.I.FindTokens(new Vector3(0, -10, 0), out drainCenter);
                    var h = Pile.I.Scoop(drainCenter, 3.8f, want);
                    if (h.count > 0)
                    {
                        g.S.collected += h.count;
                        var load = new CarryLoad { count = h.count, value = h.value, tier = h.tier, jackpot = h.jackpot };
                        g.Bank(load, drainCenter, true, true);
                        // A short stream of tokens arcs into the restored Wall Chute (no flashing bolt: this ticks twice a second)
                        if (activeChute && (!In.Bot || Smoke.On) && Vector3.Distance(activeChute.position, h.from) < 16f)
                            FlyTokens.I?.SpawnArc(h.from, ChuteMouth(activeChute), 4, h.tier, h.jackpot);
                    }
                }
            }

            // Gravity-settle deployed Portable Pocket Hoppers as tokens are excavated beneath them!
            for (int i = 0; i < hoppers.Count; i++)
            {
                var h = hoppers[i];
                if (!h) continue;
                var hp = h.transform.position;
                float gnd = Player.GroundAt(hp.x, hp.z);
                if (hp.y > gnd + 0.04f)
                {
                    hp.y = Mathf.MoveTowards(hp.y, gnd, Time.deltaTime * 14f);
                    h.transform.position = hp;
                }
            }

            // Gentle spin + gravity-settle + glowing vertical light beacons for uncovered Relics & Jackpot Capsules!
            EnsureBeacons();
            for (int i = 0; i < relicObjs.Count; i++)
            {
                var ro = relicObjs[i];
                var bc = i < relicBeacons.Count ? relicBeacons[i] : null;
                if (!ro || !ro.activeSelf) { if (bc) bc.gameObject.SetActive(false); continue; }
                ro.transform.Rotate(0, Time.deltaTime * 42f, 0, Space.World);
                var rp = ro.transform.position;
                float gnd = Player.GroundAt(rp.x, rp.z) + 0.14f;
                if (rp.y > gnd + 0.04f) { rp.y = Mathf.MoveTowards(rp.y, gnd, Time.deltaTime * 14f); ro.transform.position = rp; }
                // Hysteresis: the pile surface jitters as tokens settle, which used to blink the beacon on and off
                bool exposed = !Pile.I || Pile.I.HeightAt(rp.x, rp.z) <= rp.y + (bc && bc.gameObject.activeSelf ? 1.0f : 0.72f);
                if (bc)
                {
                    bc.gameObject.SetActive(exposed && (!In.Bot || Smoke.On));
                    if (bc.gameObject.activeSelf)
                    {
                        bc.SetPosition(0, rp + Vector3.up * 0.25f);
                        bc.SetPosition(1, rp + Vector3.up * 11.5f);
                    }
                }
            }
            for (int i = 0; i < jackpotPods.Count; i++)
            {
                var pod = jackpotPods[i];
                var bc = i < podBeacons.Count ? podBeacons[i] : null;
                if (!pod || !pod.activeSelf) { if (bc) bc.gameObject.SetActive(false); continue; }
                pod.transform.Rotate(0, Time.deltaTime * 28f, 0, Space.World);
                var pp = pod.transform.position;
                float gnd = Player.GroundAt(pp.x, pp.z);
                if (pp.y > gnd + 0.05f) { pp.y = Mathf.MoveTowards(pp.y, gnd, Time.deltaTime * 14f); pod.transform.position = pp; }
                bool exposed = !Pile.I || Pile.I.HeightAt(pp.x, pp.z) <= pp.y + (bc && bc.gameObject.activeSelf ? 1.05f : 0.75f);
                if (bc)
                {
                    bc.gameObject.SetActive(exposed && (!In.Bot || Smoke.On));
                    if (bc.gameObject.activeSelf)
                    {
                        bc.SetPosition(0, pp + Vector3.up * 0.4f);
                        bc.SetPosition(1, pp + Vector3.up * 13.5f);
                    }
                }
            }
        }

        void UpdateFocus(Player p)
        {
            prompt = null;
            focusObj = null;
            focusAction = null;

            var g = Game.I;
            Vector3 eye = p.cam.transform.position;
            Vector3 fwd = p.cam.transform.forward;
            float bestScore = 999f;

            void Check(GameObject obj, Vector3 pos, float maxDist, string text, Action act)
            {
                if (!obj || !obj.activeInHierarchy) return;
                Vector3 d = pos - eye;
                float dist = d.magnitude;
                if (dist > maxDist) return;
                float dot = Vector3.Dot(fwd, d / Mathf.Max(0.01f, dist));
                if (dot < 0.55f && dist > 2.2f) return;
                float score = dist * (1.4f - dot);
                if (score < bestScore)
                {
                    bestScore = score;
                    focusObj = obj;
                    prompt = text;
                    focusAction = act;
                }
            }

            // 1. Main Deposit Station
            if (mainDeposit)
            {
                string txt = g.bag.count > 0
                    ? $"Hold [USE] or [FIRE] to Bank {Num.Short(g.bag.count)} Tokens"
                    : "Grand Token Redeemer · Bring tokens here to bank";
                Check(mainDeposit.gameObject, mainDeposit.TrayWorldPos, 4.4f, txt, null);
            }

            // 2. Portable Hoppers
            foreach (var h in hoppers)
            {
                if (!h) continue;
                string txt = g.bag.count > 0
                    ? $"Hold [USE] or [FIRE] to Bank at Pocket Hopper ({Num.Short(g.bag.count)})"
                    : "Portable Pocket Hopper · Ready";
                Check(h.gameObject, h.TrayWorldPos, 3.8f, txt, null);
            }

            // 3. Arcade Upgrade Kiosk
            if (kioskTransform)
                Check(kioskTransform.gameObject, kioskTransform.position + Vector3.up * 1.35f, 3.8f,
                    "[USE] Open Arcade Upgrades Terminal", () => Ui.I?.Open("shop"));

            // 4. Wall Token Chutes (bank right into any uncovered wall chute!)
            foreach (var ch in wallChutes)
            {
                if (!ch) continue;
                // Only accessible once pile has been dug low enough to expose the chute mouth!
                if (Pile.I && Pile.I.HeightAt(ch.position.x * 0.92f, ch.position.z * 0.92f) > ch.position.y + 1.1f) continue;
                if (g.bag.count > 0)
                {
                    var captured = ch;
                    Check(ch.gameObject, ch.position, 4.4f, $"[USE] Dump {Num.Short(g.bag.count)} Tokens into Wall Chute", () =>
                    {
                        var all = g.bag.Take(g.bag.count);
                        double paid = g.Bank(all, captured.position, true, false);
                        Sfx.Play("bank_done", 0.8f);
                        FlyTokens.I?.SpawnArc(Player.I.cam.transform.position + Player.I.cam.transform.forward * 0.6f - Player.I.cam.transform.up * 0.45f, ChuteMouth(captured), 16, all.tier, all.jackpot);
                        Game.Callout($"CHUTE DUMP! +{Num.Credits(paid)}", 1.25f);
                    });
                }
            }

            // 5. Express Cargo Lifts
            if (g.St.Has(Stat.ULifts))
            {
                for (int i = 0; i < lifts.Count; i++)
                {
                    var lf = lifts[i];
                    if (!lf) continue;
                    if (Pile.I && Pile.I.HeightAt(lf.position.x, lf.position.z) > lf.position.y + 1.4f) continue;
                    Check(lf.gameObject, lf.position + Vector3.up * 1.1f, 3.8f,
                        "[USE] Ride the Token Elevator to the Service Deck", () =>
                        {
                            Sfx.Play("hopper_place", 0.75f, 0.04f, 1.3f);
                            Player.I.Teleport(VaultLayout.DepositPos + new Vector3(3.2f, 0.1f, 1.2f));
                            Game.Callout("TOKEN ELEVATOR · SERVICE DECK", 1.1f);
                        });
                }
            }

            // 6. Uncovered Buried Arcade Relics
            for (int i = 0; i < relicObjs.Count && i < Content.Relics.Count; i++)
            {
                var ro = relicObjs[i];
                if (!ro || !ro.activeSelf) continue;
                if (Pile.I && Pile.I.HeightAt(ro.transform.position.x, ro.transform.position.z) > ro.transform.position.y + 0.65f) continue;
                int idx = i;
                var def = Content.Relics[idx];
                Check(ro, ro.transform.position + Vector3.up * 0.35f, 3.8f, $"[USE] Collect Relic: {def.name}", () =>
                {
                    if (!g.S.relics.Contains(def.id))
                    {
                        g.S.relics.Add(def.id);
                        g.S.Recalc();
                        ro.SetActive(false);
                        Sfx.Play("relic", 0.9f);
                        Story.Relic();
                        Vfx.I?.Burst(ro.transform.position, new Color(1f, 0.84f, 0.28f), 24);
                        Game.Notify("trophy", "Relic Uncovered: " + def.name, def.lore);
                        Game.Dirty();
                    }
                });
            }

            // 7. Uncovered Jackpot Prize Capsules (Fever Time / Token Surge!)
            for (int i = 0; i < jackpotPods.Count; i++)
            {
                var pod = jackpotPods[i];
                if (!pod || !pod.activeSelf) continue;
                if (Pile.I && Pile.I.HeightAt(pod.transform.position.x, pod.transform.position.z) > pod.transform.position.y + 0.7f) continue;
                var capturedPod = pod;
                Check(pod, pod.transform.position + Vector3.up * 0.4f, 3.8f, "[USE] Open Arcade Jackpot Capsule!", () =>
                {
                    capturedPod.SetActive(false);
                    g.S.Inc("capsules");
                    int roll = UnityEngine.Random.Range(0, 3);
                    if (roll == 0) g.AddBoost("fever", "ARCADE FEVER!", "fire", 2.25f, 1.15f);
                    else if (roll == 1) g.AddBoost("payout", "DOUBLE CREDITS!", "coins", 2.6f, 1.0f);
                    else g.AddBoost("speed", "TURBO EXCAVATION!", "lightning", 2.1f, 1.15f);
                    g.S.points += 2;
                    Sfx.Play("mastery", 0.85f);
                    Story.Capsule();
                    Vfx.I?.Burst(capturedPod.transform.position, new Color(1f, 0.35f, 0.9f), 32);
                    Game.Callout("JACKPOT CAPSULE! +2 PROFICIENCY PTS!", 1.6f);
                    Game.Dirty();
                });
            }
        }
    }
}
