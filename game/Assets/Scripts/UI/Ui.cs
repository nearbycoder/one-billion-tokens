using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace OBT
{
    /// Live Arcade HUD + Toast/Banner/Callout notifications + Touch Tap Registry.
    [DefaultExecutionOrder(50)]
    public partial class Ui : MonoBehaviour
    {
        public static Ui I { get; private set; }
        public static bool HudHidden;

        public UIDocument doc;
        public VisualElement Hud => hud;
        public readonly List<(VisualElement e, string id, int slot)> Taps = new List<(VisualElement, string, int)>();

        VisualElement root, hud, flash, reticle, promptBox, chargeBox, chargeFill, flowFill, bagFill, pumpBox, pumpFill, touchPause;
        VisualElement boostsRow, toastWrap, bannerBox, calloutBox, popWrap, nextUpBox, nextUpFill;
        Label taskTitle, taskProg, creditsLbl, rateLbl, remLbl, floorLbl, timeLbl, lvlLbl, xpText;
        Label promptLbl, chargeLbl, flowLbl, bagLbl, pumpLbl, shopHint, treeHint, statsHint;
        Label bannerTitle, bannerSub, calloutLbl, bagFullHint, nextUpTitle, nextUpCost, tierLbl;
        VisualElement xpFill, taskFill;
        readonly VisualElement[] slotEls = new VisualElement[5];
        readonly VisualElement[] slotCds = new VisualElement[5];
        readonly Label[] slotKeys = new Label[5];

        float bannerT, calloutT, hudT, popAccT;
        long popAccCount;
        bool hudDirty = true;

        void Awake() { I = this; }

        void Start()
        {
            if (!doc) doc = GetComponent<UIDocument>();
            root = doc.rootVisualElement;
            root.Clear();
            root.AddToClassList("root");
            flash = root.E("fill flash");
            flash.Show(false);

            BuildHud();
            BuildMenus();
            BuildSubtitles();

            Game.Changed += () => { hudDirty = true; screenDirty = true; };
            Game.Toast += ShowToast;
            Game.Banner += ShowBanner;
            Game.PopText += ShowCallout;
            Game.ScoopedEvt += n => popAccCount += n;
            // Force a hint rebuild on device change. Not null: null already means "hidden", so it would never re-hide.
            In.Changed += () => { hudDirty = true; hintsFor = "?"; lastPrompt = null; touchPause.Show(In.Device == Device.Touch); };

            Open("menu");
        }

        void BuildHud()
        {
            hud = root.E("fill hud");

            // ---- Top-Left: Guided Goal + Credits ----
            var tl = hud.E("tl");
            var task = tl.E("card-hud task-card");
            var th = task.E("row");
            th.Ic("target", "ic sm");
            taskTitle = th.L("", "t-title pic");
            taskProg = task.L("", "t-sub");
            taskFill = task.Bar("bar sm").fill;

            var cr = tl.E("card-hud cr-card");
            var crRow = cr.E("row");
            crRow.Ic("coins", "ic gold");
            creditsLbl = crRow.L("0 CR", "cr-val h");
            rateLbl = cr.L("0/s", "cr-rate");

            // ---- Top-Center: Giant 1,000,000,000 Remaining Arcade Marquee ----
            var tc = hud.E("tc");
            var remCard = tc.E("card-hud rem-card");
            remCard.L("TOKENS REMAINING", "k-micro");
            remLbl = remCard.L("1,000,000,000", "rem-val h");
            var subRow = remCard.E("row center");
            floorLbl = subRow.L("SERVICE DECK", "floor-tag h");
            tierLbl = subRow.L("", "tier-chip h");
            tierLbl.Show(false);
            timeLbl = subRow.L("0:00", "time-tag");

            // ---- Top-Right: Proficiency Level + Active Boosts + Touch Pause ----
            var tr = hud.E("tr");
            var lvCard = tr.E("card-hud lv-card");
            var lvr = lvCard.E("row");
            lvlLbl = lvr.L("LVL 1", "lv-val h");
            xpText = lvr.L("0 PTS", "pts-badge h");
            xpFill = lvCard.Bar("bar sm cyan").fill;
            boostsRow = tr.E("boosts");
            touchPause = tr.E("touch-pause", true);
            touchPause.Ic("pause", "ic");
            touchPause.Show(In.Device == Device.Touch); // the only way into the pause menu without keys or a pad
            Taps.Add((touchPause, "pause", -1));

            // ---- Center: Dynamic Reticle + Floating +Tokens Popups + Callout + Charge Bar + Prompt ----
            reticle = hud.E("reticle");
            popWrap = hud.E("pop-wrap");
            calloutBox = hud.E("callout");
            calloutLbl = calloutBox.L("", "callout-txt h");
            calloutBox.Show(false);

            chargeBox = hud.E("charge-box");
            var chTrack = chargeBox.E("charge-track");
            chTrack.E("gold-zone"); // golden sweet spot for PERFECT GRIP!
            chargeFill = chTrack.E("f");
            chargeLbl = chargeBox.L("", "charge-lbl h");
            chargeBox.Show(false);

            promptBox = hud.E("prompt");
            promptLbl = promptBox.L("", "prompt-txt pic h");
            promptBox.Show(false);

            // ---- Bottom-Left: 5-Slot Tool Hotbar ----
            var bl = hud.E("bl row");
            for (int i = 0; i < 5; i++)
            {
                var sl = bl.E("slot", true);
                sl.Ic(Tools.Icons[i], "ic");
                slotKeys[i] = sl.L((i + 1).ToString(), "slot-num h");
                slotCds[i] = sl.E("slot-cd");
                slotEls[i] = sl;
                Taps.Add((sl, "slot" + i, i));
            }

            // ---- Bottom-Center: Bag-Full Alert + Arcade Flow Meter + Bag Bar + Auto-Pump Bar ----
            var bc = hud.E("bc");
            bagFullHint = bc.L("BAG FULL — RETURN TO BANK!", "bag-full-alert h");
            bagFullHint.Show(false);
            var flowBox = bc.E("flow-box");
            var fr = flowBox.E("row between");
            fr.L("FLOW", "k-micro");
            flowLbl = fr.L("+0% speed", "k-micro gold-txt");
            flowFill = flowBox.Bar("bar xs amber").fill;

            var bagBox = bagCard = bc.E("card-hud bag-card");
            var br = bagBox.E("row between");
            var bi = br.E("row");
            bi.Ic("bag", "ic sm");
            bi.L("BAG", "bag-k h");
            bagLbl = br.L("0 / 120", "bag-v h");
            bagFill = bagBox.Bar("bar md gold").fill;

            pumpBox = bagBox.E("pump-row");
            pumpLbl = pumpBox.L("Auto-Pump in 12.0s", "k-micro");
            pumpFill = pumpBox.Bar("bar xs cyan").fill;
            pumpBox.Show(false);

            // ---- Bottom-Right: Next Upgrade Carrot + Quick Menu Badges (Shop / Proficiencies / Stats) ----
            var brCorner = hud.E("br");
            nextUpBox = brCorner.E("card-hud next-up-card", true);
            nextUpBox.L("NEXT UPGRADE", "k-micro");
            nextUpTitle = nextUpBox.L("", "next-up-t h");
            nextUpCost = nextUpBox.L("", "next-up-c");
            nextUpFill = nextUpBox.Bar("bar xs gold").fill;
            nextUpBox.Show(false);
            Taps.Add((nextUpBox, "shop", -1));

            var bShop = brCorner.E("hud-btn", true);
            shopHint = bShop.L("", "pic h");
            Taps.Add((bShop, "shop", -1));
            var bTree = brCorner.E("hud-btn tree-btn", true);
            treeHint = bTree.L("", "pic h");
            Taps.Add((bTree, "tree", -1));
            var bStats = brCorner.E("hud-btn", true);
            statsHint = bStats.L("", "pic h");
            Taps.Add((bStats, "stats", -1));

            // ---- Toasts & Big Discovery Banners ----
            toastWrap = hud.E("toasts");
            bannerBox = hud.E("banner");
            bannerTitle = bannerBox.L("", "banner-t h");
            bannerSub = bannerBox.L("", "banner-s");
            bannerBox.Show(false);
        }

        // ---- Subtitles for the Colossus' lines: on top of everything, menus and the victory screen included ----
        VisualElement subBox;
        Label subWho, subTxt;

        void BuildSubtitles()
        {
            var wrap = root.E("subs");
            subBox = wrap.E("subs-box");
            subWho = subBox.L("", "subs-who h");
            subTxt = subBox.L("", "subs-txt");
            subBox.Show(false);
            Vo.Line += ShowLine;
        }

        void ShowLine(string speaker, string text, float secs)
        {
            if (subBox == null) return;
            bool on = speaker != null && Settings.Subtitles && !HudHidden && !In.Bot;
            subBox.Show(on);
            if (!on) return;
            subWho.Set(speaker.ToUpperInvariant());
            subTxt.Set(text);
        }

        void ShowToast(string icon, string title, string desc)
        {
            if (In.Bot || toastWrap == null) return;
            var t = toastWrap.E("toast");
            t.Ic(icon, "ic gold");
            var col = t.E("col");
            col.L(title, "toast-t h");
            col.L(desc, "toast-d");
            t.schedule.Execute(() => t.RemoveFromHierarchy()).StartingIn(4800);
        }

        void ShowBanner(string title, string sub)
        {
            if (In.Bot || bannerBox == null) return;
            bannerTitle.Set(title);
            bannerSub.Set(sub);
            bannerBox.Show(true);
            bannerT = 4.2f;
        }

        void ShowCallout(string text, float dur)
        {
            if (In.Bot || calloutBox == null) return;
            calloutLbl.Set(text);
            calloutBox.Show(true);
            calloutT = dur;
        }

        void SpawnScoopPop(long count)
        {
            if (In.Bot || popWrap == null || count <= 0) return;
            var l = popWrap.L("+" + Num.Short(count), "scoop-pop h");
            float ox = UnityEngine.Random.Range(-28f, 28f);
            float oy = UnityEngine.Random.Range(-10f, 10f);
            l.style.left = Length.Percent(50f);
            l.style.top = Length.Percent(48f);
            l.style.translate = new Translate(ox, oy);
            l.schedule.Execute(() => l.AddToClassList("rise")).StartingIn(16);
            l.schedule.Execute(() => l.RemoveFromHierarchy()).StartingIn(680);
        }

        VisualElement bagCard;
        float bagPulse;
        int lastFlowPct = -1, lastPumpTenths = -2, lastBoostSig;
        long lastBagN = -1, lastBagCap = -1;
        string lastPrompt;
        readonly List<(Label lbl, int secs)> boostLbls = new List<(Label, int)>();

        void Update() { long pt = Perf.T; SafeArea(); Tick(); Perf.Add(Perf.K.Ui, pt); }

        void Tick()
        {
            ApplyUiScale();
            Menus();

            var g = Game.I;
            bool showHud = g && g.playing && screen == null && !HudHidden;
            hud?.Show(showHud);
            if (!showHud) return;

            float dt = Time.unscaledDeltaTime;
            if (bannerT > 0f) { bannerT -= dt; if (bannerT <= 0f) bannerBox.Show(false); }
            if (calloutT > 0f) { calloutT -= dt; if (calloutT <= 0f) calloutBox.Show(false); }

            // Coalesce high-frequency scoop ticks into snappy rising +tokens pop-ups!
            if (popAccCount > 0)
            {
                popAccT += dt;
                if (popAccT >= 0.13f)
                {
                    SpawnScoopPop(popAccCount);
                    popAccCount = 0;
                    popAccT = 0f;
                }
            }

            // Dynamic reticle color/pulse feedback
            var t = Tools.I;
            if (reticle != null)
            {
                reticle.On("full", g.BagFull);
                reticle.On("use", World.I && World.I.focusObj != null);
                reticle.On("hit", !g.BagFull && t && t.hasHit);
            }
            bagFullHint?.Show(g.BagFull);

            // Live smooth bars every frame
            if (t)
            {
                chargeBox.Show(t.chargeActive);
                if (t.chargeActive)
                {
                    chargeFill.Frac(t.charge);
                    chargeLbl.Set(t.chargeLabel);
                }
                for (int i = 0; i < 5; i++)
                {
                    bool own = t.Owned(i);
                    slotEls[i].On("on", t.slot == i);
                    slotEls[i].On("lock", !own);
                    slotCds[i].Frac(own && t.cd[i] > 0f ? Mathf.Clamp01(t.cd[i] / 5f) : 0f);
                }
            }

            // Per-frame labels only rebuild their string when the shown value changes (no per-frame garbage).
            float flowCap = Mathf.Max(0.1f, g.St.F(Stat.FlowCap));
            flowFill.Frac(g.flow / flowCap);
            int flowPct = Mathf.RoundToInt(g.flow * 100f);
            if (flowPct != lastFlowPct) { lastFlowPct = flowPct; flowLbl.Set("+" + flowPct + "% speed"); }

            // Bag card bumps every time collected tokens land in it
            if (FlyTokens.Arrived > 0) bagPulse = Mathf.Min(1f, bagPulse + 0.3f + 0.08f * FlyTokens.Arrived);
            bagPulse = Mathf.MoveTowards(bagPulse, 0f, dt * 4.5f);
            if (bagCard != null)
            {
                float k = bagPulse * bagPulse;
                bagCard.style.scale = new Scale(new Vector3(1f + 0.06f * k, 1f + 0.06f * k, 1f));
                bagCard.style.translate = new Translate(0, -5f * k);
            }
            bagFill.Frac(g.BagCap > 0 ? (float)((double)g.bag.count / g.BagCap) : 0f);
            long bagN = g.bag.count, bagCap = g.BagCap;
            if (bagN != lastBagN || bagCap != lastBagCap)
            {
                lastBagN = bagN; lastBagCap = bagCap;
                bagLbl.Set(Num.Short(bagN) + " / " + Num.Short(bagCap) + (g.BagFull ? "  FULL!" : ""));
                bagLbl.On("full", g.BagFull);
            }

            bool hasPump = g.St.Has(Stat.UAutoPump);
            pumpBox.Show(hasPump);
            if (hasPump)
            {
                float iv = g.St.F(Stat.AutoPumpInterval);
                float rem = Mathf.Max(0f, iv - g.pumpTimer);
                int tenths = g.bag.count > 0 ? Mathf.CeilToInt(rem * 10f) : -1;
                if (tenths != lastPumpTenths)
                {
                    lastPumpTenths = tenths;
                    pumpLbl.Set(tenths < 0 ? "Auto-Pump Ready" : "Auto-Pump in " + (tenths / 10) + "." + (tenths % 10) + "s");
                }
                pumpFill.Frac(g.bag.count > 0 ? g.pumpTimer / iv : 0f);
            }

            // Interaction prompt
            string pr = World.I?.prompt;
            promptBox.Show(!string.IsNullOrEmpty(pr));
            if (!string.IsNullOrEmpty(pr) && pr != lastPrompt) { lastPrompt = pr; promptLbl.Set(In.Say(pr)); }

            // Throttled text refresh (~10 Hz)
            hudT -= dt;
            if (hudDirty || hudT <= 0f)
            {
                hudDirty = false;
                hudT = 0.10f;
                RefreshHudText(g);
            }
        }

        void RefreshHudText(Game g)
        {
            long left = Pile.I ? Math.Max(0L, Pile.I.Remaining) : Math.Max(0L, VaultLayout.TotalTokens - g.S.banked);
            remLbl.Set(Num.Full(left));
            bool onDeck = !Player.I || Player.I.transform.position.z < VaultLayout.LobbyFrontZ;
            int shelf = onDeck ? -1 : VaultLayout.ShelfOf(Player.I.transform.position);
            floorLbl.Set(onDeck ? "SERVICE DECK" : VaultLayout.LevelName[shelf].ToUpper());
            tierLbl.Show(!onDeck);
            if (!onDeck) tierLbl.Set("x" + VaultLayout.TierValue[shelf] + " VALUE");
            timeLbl.Set(Num.Time(g.S.played));

            creditsLbl.Set(Num.Credits(g.S.credits));
            rateLbl.Set($"+{Num.Short(g.recentRate)} CR/s · {Num.Short(g.recentTokensPerSec)} tok/s");

            lvlLbl.Set($"PROF LVL {g.S.level}");
            xpText.Set(g.S.points > 0 ? $"{g.S.points} PTS!" : "0 PTS");
            xpText.On("has-pts", g.S.points > 0);
            xpFill.Frac((float)(g.S.xp / Math.Max(1.0, GameState.XpNeed(g.S.level))));

            // Objective task
            int ti = Mathf.Clamp(g.taskIdx, 0, Content.Tasks.Count - 1);
            var td = Content.Tasks[ti];
            double prog = td.progress(g.S);
            taskTitle.Set(In.Say(td.text));
            taskProg.Set($"GOAL {ti + 1}/{Content.Tasks.Count} · {Num.Short(Math.Min(prog, td.goal))} / {Num.Short(td.goal)}");
            taskFill.Frac((float)Math.Clamp(prog / Math.Max(1.0, td.goal), 0, 1));

            // Bottom-right Next Upgrade Carrot + quick menu hints (auto-adapt to Keyboard / Xbox / Touch!)
            int affordShop = 0;
            Upgrade nextTarget = null;
            double nextCost = double.MaxValue;
            foreach (var u in Content.Upgrades)
            {
                if (!g.S.Revealed(u) || g.S.up[u.index] >= u.max) continue;
                double c = g.S.Cost(u);
                if (g.S.credits >= c) affordShop++;
                if (c < nextCost) { nextCost = c; nextTarget = u; }
            }
            nextUpBox?.Show(nextTarget != null);
            if (nextTarget != null)
            {
                bool ready = g.S.credits >= nextCost;
                nextUpBox.On("ready", ready);
                nextUpTitle.Set(nextTarget.name);
                nextUpCost.Set(ready ? $"READY! ({Num.Credits(nextCost)})" : $"{Num.Short(g.S.credits)} / {Num.Credits(nextCost)}");
                nextUpFill.Frac((float)Math.Clamp(g.S.credits / Math.Max(1.0, nextCost), 0.0, 1.0));
            }
            shopHint.Set(In.Say("[SHOP] UPGRADES") + (affordShop > 0 ? $"  ({affordShop})" : ""));
            shopHint.parent.On("glow", affordShop > 0);
            treeHint.Set(In.Say("[TREE] PROFICIENCIES") + (g.S.points > 0 ? $"  ({g.S.points})" : ""));
            treeHint.parent.On("glow", g.S.points > 0);
            statsHint.Set(In.Say("[STATS] STATS"));

            // Active boost chips: rebuilt only when the set of boosts changes; otherwise just tick the seconds.
            int sig = g.boosts.Count;
            foreach (var b in g.boosts) sig = sig * 31 + (b.name?.GetHashCode() ?? 0) + (int)(b.mult * 100);
            if (sig != lastBoostSig || boostLbls.Count != g.boosts.Count)
            {
                lastBoostSig = sig;
                boostsRow.Clear();
                boostLbls.Clear();
                foreach (var b in g.boosts)
                {
                    var chip = boostsRow.E("boost-chip");
                    chip.Ic(b.icon, "ic sm");
                    boostLbls.Add((chip.L("", "h"), -1));
                }
            }
            for (int i = 0; i < boostLbls.Count; i++)
            {
                var b = g.boosts[i];
                int secs = Mathf.CeilToInt(b.left);
                if (secs == boostLbls[i].secs) continue;
                boostLbls[i].lbl.Set($"{b.name} x{b.mult:0.0} · {secs}s");
                boostLbls[i] = (boostLbls[i].lbl, secs);
            }
        }

        void ApplyUiScale()
        {
            if (doc && doc.panelSettings)
            {
                float s = Settings.UiScale * (Lite.On ? 1.08f : 1f);
                if (!Mathf.Approximately(doc.panelSettings.scale, s)) doc.panelSettings.scale = s;
            }
        }
    }
}
