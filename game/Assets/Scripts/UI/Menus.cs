using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;
using Cursor = UnityEngine.Cursor;

namespace OBT
{
    /// Every screen and menu in One Billion Tokens:
    ///   - Title screen over the live Coin-Pusher Colossus (with a save summary card)
    ///   - Tabbed console: Proficiencies (7-column tree) / Upgrades shop / Stats, Achievements & Relics
    ///   - Settings (Audio / Video / Controls & Camera tabs), Controls guide
    ///   - Pause, Confirm, Credits and Victory boxes
    public partial class Ui
    {
        public string screen;
        /// Perf A/B: keep the live 3D world rendering behind overlay screens instead of the frozen backdrop.
        public static bool PerfLiveBackdrop;
        public int SettingsTab { get => setTab; set => setTab = value; }
        public string StatsTab { get => statsTab; set => statsTab = value; }
        static readonly string[] Pages = { "tree", "shop", "stats" };
        static readonly string[] PageNames = { "PROFICIENCIES", "UPGRADES", "STATS" };
        static readonly string[] PageIcons = { "sparkle", "shopping-bag", "chart-bar" };
        static readonly string[] StatsTabs = { "overview", "ach", "relics" };
        static readonly string[] SetTabs = { "AUDIO", "VIDEO", "CONTROLS & CAMERA" };
        static readonly string[] SetTabIcons = { "speaker-high", "monitor", "game-controller" };

        VisualElement layer, snap;
        RenderTexture snapRt, snapSoft;
        Camera frozenCam;
        bool frozen, snapping, savedPost, savedShadows;
        int savedMask;
        bool screenDirty, hadLock;
        Action refresh, allAction;
        int shopCat, setTab;
        string statsTab = "overview";
        Upgrade selUp;
        ProfNode selNode;
        float refT;
        (string title, string text, string yes, Action act, string back) ask;

        static bool Web => Application.platform == RuntimePlatform.WebGLPlayer;
        static bool Paused(string s) => s == "pause" || s == "settings" || s == "controls" || s == "sure" || s == "about";

        void BuildMenus()
        {
            layer = root.E("fill layer");
            layer.Show(false);
            // Frozen backdrop: one snapshot of the world sits under every overlay screen (sharp under the tabbed
            // pages, pre-blurred under the modal boxes) while the camera renders nothing. Rendering the full 3D scene
            // behind an 86% veil cost the pages half their frames at 120 Hz on a native-resolution display.
            snap = new VisualElement { name = "backdrop", pickingMode = PickingMode.Ignore };
            snap.AddToClassList("fill");
            snap.style.display = DisplayStyle.None;
            snap.style.backgroundSize = new BackgroundSize(Length.Percent(100), Length.Percent(100));
            root.Insert(root.IndexOf(layer), snap);
            flash.BringToFront();
        }

        static bool Freezes(string s) => s != null && s != "menu";

        void Backdrop()
        {
            bool want = Freezes(screen) && !PerfLiveBackdrop && SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null;
            if (want && !frozen && !snapping) StartCoroutine(Freeze());
            else if (!want && frozen) Thaw();
            if (frozen)
            {
                // Sharp under the tabbed pages, soft under the modal boxes (pause, settings, confirm...)
                var tex = Array.IndexOf(Pages, screen) >= 0 ? snapRt : snapSoft;
                if (snap.style.backgroundImage.value.renderTexture != tex) snap.style.backgroundImage = Background.FromRenderTexture(tex);
                if (frozenCam && frozenCam.cullingMask != 0) frozenCam.cullingMask = 0; // someone re-enabled it
            }
        }

        System.Collections.IEnumerator Freeze()
        {
            snapping = true;
            yield return new WaitForEndOfFrame(); // after this frame's pile and token draws were queued
            snapping = false;
            var cam = Player.I && Player.I.cam ? Player.I.cam : Camera.main;
            if (!Freezes(screen) || PerfLiveBackdrop || !cam) yield break;
            int w = Mathf.Max(64, Screen.width / 2), h = Mathf.Max(64, Screen.height / 2);
            if (!snapRt || snapRt.width != w || snapRt.height != h)
            {
                if (snapRt) { snapRt.Release(); Destroy(snapRt); }
                if (snapSoft) { snapSoft.Release(); Destroy(snapSoft); }
                snapRt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Backdrop" };
                snapSoft = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "BackdropSoft" };
                snapRt.filterMode = snapSoft.filterMode = FilterMode.Bilinear;
            }
            var old = cam.targetTexture;
            cam.targetTexture = snapRt;
            cam.Render();
            cam.targetTexture = old;
            // Soft copy: bilinear down to 1/8 and back up in steps (a cheap dual-filter blur, no blocky texels)
            RenderTexture Tmp(int d)
            {
                var t = RenderTexture.GetTemporary(Mathf.Max(8, w / d), Mathf.Max(8, h / d), 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                t.filterMode = FilterMode.Bilinear;
                return t;
            }
            RenderTexture q = Tmp(2), e = Tmp(4), s16 = Tmp(8), e2 = Tmp(4), q2 = Tmp(2);
            Graphics.Blit(snapRt, q);
            Graphics.Blit(q, e);
            Graphics.Blit(e, s16);
            Graphics.Blit(s16, e2);
            Graphics.Blit(e2, q2);
            Graphics.Blit(q2, snapSoft);
            foreach (var t in new[] { q, e, s16, e2, q2 }) RenderTexture.ReleaseTemporary(t);

            frozenCam = cam;
            savedMask = cam.cullingMask;
            var ac = cam.GetUniversalAdditionalCameraData();
            savedPost = ac.renderPostProcessing;
            savedShadows = ac.renderShadows;
            cam.cullingMask = 0;
            ac.renderPostProcessing = false;
            ac.renderShadows = false;
            frozen = true;
            snap.style.display = DisplayStyle.Flex;
            Backdrop();
        }

        void Thaw()
        {
            frozen = false;
            snap.style.display = DisplayStyle.None;
            if (!frozenCam) return;
            frozenCam.cullingMask = savedMask;
            var ac = frozenCam.GetUniversalAdditionalCameraData();
            ac.renderPostProcessing = savedPost;
            ac.renderShadows = savedShadows;
            frozenCam = null;
        }

        /// True while an overlay screen has the world frozen: renderers can skip their per-frame draw work.
        public static bool WorldFrozen => I && I.frozen;

        public void Open(string s, string focusName = null, bool keepScroll = true)
        {
            bool same = s == screen && s != null;
            float keep = same && keepScroll ? layer.Q<ScrollView>()?.scrollOffset.y ?? 0f : 0f;
            lastName = focusName ?? (same && keepScroll ? lastName : null);
            screen = s;
            layer.Clear();
            at = null;
            refresh = allAction = null;
            layer.Show(s != null);
            In.Menu = s != null;
            Time.timeScale = Paused(s) && Game.I && Game.I.playing ? 0f : 1f;
            UpdatePointer();

            if (s == null)
            {
                In.Hush();
                Sfx.Ui("close", 0.45f);
                return;
            }
            if (!same) Sfx.Ui("open", 0.5f);
            In.StopRumble();

            bool page = Array.IndexOf(Pages, s) >= 0;
            var veil = layer.E((s == "menu" ? "fill" : page ? "fill veil deep" : "fill veil") + (same ? "" : " pre"), true);
            if (!same) veil.schedule.Execute(() => veil.RemoveFromClassList("pre")).StartingIn(18);

            switch (s)
            {
                case "menu":     MainMenu(veil); break;
                case "tree":     ProficiencyTree(Frame(veil, 0)); break;
                case "shop":     UpgradesShop(Frame(veil, 1)); break;
                case "stats":    StatsScreen(Frame(veil, 2)); break;
                case "pause":    PauseMenu(veil); break;
                case "settings": SettingsMenu(veil); break;
                case "controls": ControlsMenu(veil); break;
                case "sure":     SureMenu(veil); break;
                case "about":    AboutMenu(veil); break;
                case "victory":  VictoryMenu(veil); break;
            }
            InsetScreen(veil);
            refresh?.Invoke();
            if (keep > 0f && layer.Q<ScrollView>() is ScrollView sv)
                sv.schedule.Execute(() => sv.scrollOffset = new Vector2(0, keep)).StartingIn(1);
        }

        void UpdatePointer()
        {
            if (In.Bot) return;
            bool free = screen != null || !Game.I || !Game.I.playing;
            Cursor.lockState = free || In.Device == Device.Touch ? CursorLockMode.None : CursorLockMode.Locked;
            Cursor.visible = free && In.Arrow;
            hadLock = false;
        }

        void WebPointer()
        {
            if (!Web || In.Bot || In.Device != Device.Keys || !Game.I || !Game.I.playing || screen != null) return;
            bool locked = Cursor.lockState == CursorLockMode.Locked;
            if (hadLock && !locked) Open("pause");
            else if (!locked && UnityEngine.InputSystem.Mouse.current?.leftButton.wasPressedThisFrame == true)
                Cursor.lockState = CursorLockMode.Locked;
            hadLock = locked;
        }

        void Menus()
        {
            var g = Game.I;
            Backdrop();
            WebPointer();
            if (!In.Bot && screen != null) Cursor.visible = In.Arrow;
            Navigate();
            UpdateHints();

            if (!g || !g.playing)
            {
                if (In.Esc) Back();
                return;
            }

            bool pad = In.Device == Device.Pad;
            bool free = screen == null || !pad;
            if (free && !Paused(screen) && In.Tree) Open(screen == "tree" ? null : "tree");
            else if (free && !Paused(screen) && In.Shop) Open(screen == "shop" ? null : "shop");
            else if (free && !Paused(screen) && In.Stats) Open(screen == "stats" ? null : "stats");
            else if (In.Esc)
            {
                if (screen == null) Open("pause");
                else Back();
            }

            refT -= Time.unscaledDeltaTime;
            if (screen != null && refresh != null && (screenDirty || refT < 0f))
            {
                screenDirty = false;
                refT = 0.25f;
                refresh();
            }
        }

        void Back()
        {
            string home = Game.I && Game.I.playing ? "pause" : "menu";
            switch (screen)
            {
                case null:
                case "menu":
                case "victory":
                    return;
                case "settings":
                    PlayerPrefs.Save();
                    Open(home);
                    break;
                case "controls":
                case "about":
                    Open(home);
                    break;
                case "sure":
                    Open(ask.back);
                    break;
                default:
                    Open(null);
                    break;
            }
        }

        void SwitchPage(int delta)
        {
            if (screen == "settings")
            {
                setTab = (setTab + delta + SetTabs.Length) % SetTabs.Length;
                Sfx.Ui("click", 0.5f);
                Open("settings", null, false);
                return;
            }
            int idx = Array.IndexOf(Pages, screen);
            if (idx >= 0) Open(Pages[(idx + delta + Pages.Length) % Pages.Length], null, false);
        }

        void SwitchCategory(int delta)
        {
            if (screen == "shop")
            {
                shopCat = (shopCat + delta + Content.ShopCats.Length) % Content.ShopCats.Length;
                selUp = null;
                Sfx.Ui("click", 0.5f);
                Open("shop", null, false);
            }
            else if (screen == "stats")
            {
                int i = (Array.IndexOf(StatsTabs, statsTab) + delta + StatsTabs.Length) % StatsTabs.Length;
                statsTab = StatsTabs[i];
                Sfx.Ui("click", 0.5f);
                Open("stats", null, false);
            }
        }

        /// Vertical ScrollView with a slim custom scroll indicator. The runtime theme ships no scroller styles,
        /// so the native bars are hidden and this thumb tracks the scroll offset instead.
        static ScrollView Scroller(VisualElement parent, string cls = "grow")
        {
            var wrap = parent.E("scroll-wrap " + cls);
            var sv = new ScrollView(ScrollViewMode.Vertical)
            {
                horizontalScrollerVisibility = ScrollerVisibility.Hidden,
                verticalScrollerVisibility = ScrollerVisibility.Hidden,
                mouseWheelScrollSize = 60f,
            }.Cls("grow");
            sv.contentContainer.AddToClassList("scroll-pad");
            wrap.Add(sv);
            var ind = wrap.E("scroll-ind");
            var thumb = ind.E("scroll-thumb");
            ind.Show(false);
            void Upd()
            {
                float view = sv.contentViewport.layout.height, full = sv.contentContainer.layout.height;
                bool need = view > 0f && full > view + 2f;
                ind.Show(need);
                if (!need) return;
                float h = Mathf.Clamp(view / full, 0.08f, 1f);
                float t = Mathf.Clamp01(sv.scrollOffset.y / (full - view));
                thumb.style.height = Length.Percent(h * 100f);
                thumb.style.top = Length.Percent((1f - h) * t * 100f);
            }
            sv.verticalScroller.valueChanged += _ => Upd();
            sv.contentContainer.RegisterCallback<GeometryChangedEvent>(_ => Upd());
            sv.contentViewport.RegisterCallback<GeometryChangedEvent>(_ => Upd());
            return sv;
        }

        // ---- Shared Tabbed Frame (Proficiencies / Upgrades / Stats) ----
        VisualElement Frame(VisualElement veil, int activeIdx)
        {
            var g = Game.I;
            var panel = veil.E("panel");
            var top = panel.E("top-bar");

            var navRow = top.E("row tabs");
            for (int i = 0; i < Pages.Length; i++)
            {
                int k = i;
                var tb = navRow.B(PageNames[i], () => Open(Pages[k], null, false), "tab" + (i == activeIdx ? " active" : ""), PageIcons[i]);
                tb.name = "page-" + Pages[i];
            }

            var right = top.E("row");
            var wallet = right.E("wallet row");
            wallet.Ic("coins", "ic gold");
            var wCr = wallet.L(Num.Credits(g.S.credits), "h gold-txt");
            var wPts = wallet.L("", "pts-pill h");
            var close = right.E("btn ghost icon-only", true);
            close.Ic("x", "ic");
            close.name = "close";
            close.Go(() => Open(null));

            refresh += () =>
            {
                wCr.Set(Num.Credits(g.S.credits));
                wPts.Set(g.S.points == 1 ? "1 POINT" : $"{g.S.points} POINTS");
                wPts.On("has-pts", g.S.points > 0);
            };
            return panel.E("panel-body");
        }

        // =========================================================================
        // 1. SEVEN-COLUMN PROFICIENCY TREE
        // =========================================================================
        void ProficiencyTree(VisualElement body)
        {
            var g = Game.I;
            body.AddToClassList("col");
            if (selNode == null) selNode = Content.Nodes[0];

            var sv = Scroller(body);
            var grid = sv.contentContainer.E("tree-grid");
            // Columns fill the viewport so the connector rows stretch instead of leaving a void under the tree.
            sv.contentViewport.RegisterCallback<GeometryChangedEvent>(e => grid.style.minHeight = e.newRect.height);

            var nodeEls = new Dictionary<string, (VisualElement el, Label rank)>();
            var connEls = new List<(string parentId, VisualElement bar)>();
            for (int b = 0; b < 7; b++)
            {
                var col = grid.E("tree-col");
                var hdr = col.E("tree-hdr");
                hdr.style.borderBottomColor = Hex(Content.BranchColors[b]);
                var hic = hdr.Ic(Content.BranchIcons[b], "ic sm");
                hic.style.unityBackgroundImageTintColor = Hex(Content.BranchColors[b]);
                var hl = hdr.L(Content.BranchNames[b], "h");
                hl.style.color = Hex(Content.BranchColors[b]);

                for (int r = 0; r < 6; r++)
                {
                    if (r > 0)
                    {
                        var connRow = col.E("tree-conn-row");
                        for (int c = 0; c < 3; c++)
                        {
                            ProfNode child = null;
                            foreach (var n in Content.Nodes)
                                if (n.branch == b && n.row == r && n.col == c) { child = n; break; }
                            var seg = connRow.E(child != null && child.req != null ? "tree-conn" : "tree-conn ghost");
                            if (child != null && child.req != null) connEls.Add((child.req, seg));
                        }
                    }

                    var row = col.E("tree-row");
                    for (int c = 0; c < 3; c++)
                    {
                        ProfNode found = null;
                        foreach (var n in Content.Nodes)
                            if (n.branch == b && n.row == r && n.col == c) { found = n; break; }

                        if (found == null)
                        {
                            row.E("node-spacer");
                            continue;
                        }
                        var node = found;
                        string shape = node.isMastery ? "diamond" : node.isMechanic ? "square" : "circle";
                        var ne = row.E($"node {shape}" + (node == selNode ? " first" : ""), true);
                        ne.name = "n-" + node.id;
                        ne.Ic(node.icon, "ic");
                        var rl = ne.L("", "node-rk h");
                        ne.Go(
                            act: () => { selNode = node; LearnNode(node, false); },
                            many: () => { selNode = node; LearnNode(node, true); },
                            hover: () => { selNode = node; screenDirty = true; }
                        );
                        nodeEls[node.id] = (ne, rl);
                    }
                }
            }

            // Inspector: name, tag, rank, description, live Now -> Next diff, cost / prerequisite, actions.
            var insp = body.E("tree-insp row between");
            var iLeft = insp.E("col grow");
            var iHead = iLeft.E("row");
            var iName = iHead.L("", "insp-t h");
            var iBadge = iHead.L("", "mech-badge h");
            var iRank = iHead.L("", "insp-rk h");
            var iDesc = iLeft.L("", "insp-d");
            var iDiff = iLeft.L("", "insp-diff h");
            var iReq = iLeft.L("", "insp-req");

            var iBtns = insp.E("row");
            var btnLearn = iBtns.B("Learn", () => LearnNode(selNode, false), "gold-btn", "sparkle");
            var btnMax = iBtns.B("Learn Max", () => LearnNode(selNode, true), "ghost");
            var btnAuto = iBtns.B("Quick Spend", QuickSpendProficiencies, "ghost", "lightning");

            refresh += () =>
            {
                foreach (var (pid, bar) in connEls)
                    bar.On("lit", g.S.NodeLvl(pid) > 0);
                foreach (var n in Content.Nodes)
                {
                    if (!nodeEls.TryGetValue(n.id, out var pair)) continue;
                    int lv = g.S.nd[n.index];
                    bool max = lv >= n.max;
                    bool open = g.S.NodeOpen(n);
                    bool can = g.S.CanLearn(n);
                    pair.el.On("max", max);
                    pair.el.On("owned", lv > 0 && !max);
                    pair.el.On("can", can);
                    pair.el.On("locked", !open);
                    pair.el.On("sel", n == selNode);
                    pair.rank.Set(n.max > 1 ? $"{lv}/{n.max}" : max ? "MAX" : $"{n.price}P");
                }
                if (selNode != null)
                {
                    int lv = g.S.nd[selNode.index];
                    bool max = lv >= selNode.max;
                    bool open = g.S.NodeOpen(selNode);
                    bool can = g.S.CanLearn(selNode);
                    iName.Set(selNode.name);
                    iBadge.Show(selNode.isMastery || selNode.isMechanic);
                    iBadge.Set(selNode.isMastery ? "MASTERY" : "NEW MECHANIC");
                    iRank.Set($"Rank {lv} / {selNode.max}");
                    iDesc.Set(selNode.desc);
                    iDiff.Set(max
                        ? Content.FxSummary(selNode.fx)
                        : Content.LiveDiff(g.S, selNode.fx, null, selNode).Replace("\n", "  ·  "));
                    if (max) iReq.Set("Fully learned.");
                    else if (!open && selNode.req != null && Content.N.TryGetValue(selNode.req, out var reqN))
                        iReq.Set($"Requires {reqN.name} · Costs {selNode.price} {(selNode.price == 1 ? "point" : "points")}");
                    else if (g.S.points < selNode.price)
                        iReq.Set($"Costs {selNode.price} {(selNode.price == 1 ? "point" : "points")} · need {selNode.price - g.S.points} more");
                    else
                        iReq.Set($"Costs {selNode.price} {(selNode.price == 1 ? "point" : "points")} · ready to learn");
                    btnLearn.SetEnabled(can);
                    btnMax.SetEnabled(can && selNode.max - lv > 1);
                    btnAuto.SetEnabled(g.S.points > 0);
                }
            };
        }

        void LearnNode(ProfNode n, bool max)
        {
            if (n == null) return;
            var g = Game.I;
            int bought = 0;
            while (g.S.Learn(n))
            {
                bought++;
                if (!max) break;
            }
            if (bought > 0)
            {
                Sfx.Ui(n.isMastery ? "mastery" : "learn", n.isMastery ? 0.9f : 0.7f);
                if (n.isMastery) Game.Big("MASTERY UNLOCKED!", n.name);
                Game.Dirty();
            }
            else
            {
                Sfx.Ui("deny", 0.5f);
            }
            screenDirty = true;
        }

        void QuickSpendProficiencies()
        {
            var g = Game.I;
            int spent = 0;
            for (int iter = 0; iter < 50; iter++)
            {
                ProfNode best = null;
                foreach (var n in Content.Nodes)
                    if (g.S.CanLearn(n) && (best == null || n.row * 4 + g.S.nd[n.index] * 3 + n.price < best.row * 4 + g.S.nd[best.index] * 3 + best.price))
                        best = n;
                if (best == null) break;
                g.S.Learn(best);
                spent++;
            }
            if (spent > 0) { Sfx.Ui("learn", 0.8f); Game.Dirty(); }
            else Sfx.Ui("deny", 0.5f);
            screenDirty = true;
        }

        // =========================================================================
        // 2. UPGRADES SHOP
        // =========================================================================
        void UpgradesShop(VisualElement body)
        {
            var g = Game.I;
            body.AddToClassList("shop-body");

            // Left: category rail with affordable-count badges.
            var cats = body.E("cat-rail");
            var badges = new Label[Content.ShopCats.Length];
            for (int c = 0; c < Content.ShopCats.Length; c++)
            {
                int idx = c;
                var cb = cats.B(Content.ShopCats[c], () =>
                {
                    shopCat = idx; selUp = null; Sfx.Ui("click", 0.5f); Open("shop", null, false);
                }, "cat-btn" + (c == shopCat ? " active" : ""), Content.ShopCatIcons[c]);
                cb.name = "cat-" + c;
                badges[c] = cb.L("", "cat-badge h");
            }
            var buyAllBtn = cats.B("Buy All", () => BuyAllShop(), "gold-btn buy-all-btn", "lightning");
            buyAllBtn.name = "buy-all";
            allAction = () => BuyAllShop();

            // Middle: upgrade cards.
            var sv = Scroller(body);
            var cards = sv.contentContainer.E("shop-grid");
            var cardEls = new List<(Upgrade u, VisualElement el, Label lv, Label cost, VisualElement coin, VisualElement bar)>();

            foreach (var u in Content.Upgrades)
            {
                if (u.cat != shopCat || !g.S.Revealed(u)) continue;
                selUp ??= u;
                var up = u;
                var ce = cards.E("shop-card" + (up == selUp ? " first" : ""), true);
                ce.name = "u-" + up.id;
                var head = ce.E("row between");
                var left = head.E("row grow");
                left.Ic(up.icon, "ic");
                left.L(up.name, "sc-name h");
                var lvLbl = head.L("", "sc-lv h");
                ce.L(up.desc, "sc-desc");
                var bar = ce.Bar("bar xs gold").fill;
                var foot = ce.E("row between cost-row");
                var costL = foot.E("row");
                var coin = costL.Ic("coins", "ic sm gold");
                var costLbl = costL.L("", "sc-cost h");
                foot.L(Content.FxSummary(up.fx), "sc-fx");
                ce.Go(
                    act: () => { selUp = up; BuyUpgrade(up, false); },
                    many: () => { selUp = up; BuyUpgrade(up, true); },
                    hover: () => { selUp = up; screenDirty = true; }
                );
                cardEls.Add((up, ce, lvLbl, costLbl, coin, bar));
            }
            if (cardEls.Count == 0)
                cards.L("Nothing here yet. Clear deeper shelves to reveal more upgrades.", "sub");

            // Right: inspector.
            var det = body.E("shop-det col");
            var dIcon = det.E("det-ic-wrap");
            var dIc = dIcon.Ic("wrench", "ic lg gold");
            var dTitle = det.L("", "det-t h");
            var dDesc = det.L("", "det-d");
            var dLv = det.L("", "det-lv h");
            var dFx = det.L("", "det-fx h");
            det.E("grow");
            var dCost = det.L("", "det-cost h");
            var dNeed = det.L("", "det-need");
            var dBuy = det.B("Buy", () => BuyUpgrade(selUp, false), "gold-btn", "shopping-bag");
            var dMax = det.B("Buy Max", () => BuyUpgrade(selUp, true), "ghost");

            refresh += () =>
            {
                for (int c = 0; c < badges.Length; c++)
                {
                    int n = 0;
                    foreach (var u in Content.Upgrades) if (u.cat == c && g.S.CanBuy(u)) n++;
                    badges[c].Set(n.ToString());
                    badges[c].Show(n > 0);
                }
                foreach (var (u, el, lv, cost, coin, bar) in cardEls)
                {
                    int cur = g.S.up[u.index];
                    bool max = cur >= u.max;
                    bool can = g.S.CanBuy(u);
                    el.On("max", max);
                    el.On("can", can);
                    el.On("sel", u == selUp);
                    lv.Set(max ? "MAX" : $"LV {cur}/{u.max}");
                    cost.Set(max ? "Maxed" : Num.Credits(g.S.Cost(u)));
                    coin.Show(!max);
                    bar.Frac(u.max > 0 ? (float)cur / u.max : 1f);
                }
                if (selUp != null)
                {
                    int cur = g.S.up[selUp.index];
                    bool max = cur >= selUp.max;
                    bool can = g.S.CanBuy(selUp);
                    var tex = UiX.Icon(selUp.icon);
                    if (tex) dIc.style.backgroundImage = new StyleBackground(tex);
                    dTitle.Set(selUp.name);
                    dDesc.Set(selUp.desc);
                    dLv.Set($"Level {cur} / {selUp.max}");
                    dFx.Set(max ? Content.FxSummary(selUp.fx) : Content.LiveDiff(g.S, selUp.fx, selUp, null));
                    dCost.On("max", max);
                    dBuy.Show(!max);
                    dMax.Show(!max);
                    if (max)
                    {
                        dCost.Set("MAX LEVEL");
                        dNeed.Set("");
                    }
                    else
                    {
                        double price = g.S.Cost(selUp);
                        dCost.Set(Num.Credits(price));
                        dNeed.Set(g.S.credits < price ? $"Need {Num.Credits(price - g.S.credits)} more" : "");
                        dBuy.SetEnabled(can);
                        dMax.SetEnabled(can);
                    }
                }
                buyAllBtn.SetEnabled(AnyBuyable());
            };
        }

        static bool AnyBuyable()
        {
            var s = Game.I.S;
            foreach (var u in Content.Upgrades) if (s.CanBuy(u)) return true;
            return false;
        }

        void BuyUpgrade(Upgrade u, bool max)
        {
            if (u == null) return;
            var g = Game.I;
            int bought = 0;
            while (g.S.Buy(u)) { bought++; if (!max) break; }
            if (bought > 0)
            {
                Sfx.Ui("buy", 0.72f);
                // Auto-equip a newly unlocked tool.
                if (u.id == "u_shovel") Tools.I?.Select(1);
                else if (u.id == "u_magnet") Tools.I?.Select(2);
                else if (u.id == "u_hopper") Tools.I?.Select(3);
                else if (u.id == "u_vortex") Tools.I?.Select(4);
                Game.Dirty();
                Open("shop", "u-" + u.id, true); // rebuild so newly revealed upgrades appear
            }
            else Sfx.Ui("deny", 0.5f);
        }

        public int BuyAllShop()
        {
            var g = Game.I;
            int total = 0;
            for (int iter = 0; iter < 100; iter++)
            {
                Upgrade cheapest = null;
                foreach (var u in Content.Upgrades)
                    if (g.S.CanBuy(u) && (cheapest == null || g.S.Cost(u) < g.S.Cost(cheapest)))
                        cheapest = u;
                if (cheapest == null) break;
                g.S.Buy(cheapest);
                total++;
            }
            if (total > 0)
            {
                Sfx.Ui("buy", 0.8f);
                Game.Dirty();
                if (screen == "shop") Open("shop", null, true);
            }
            else if (screen == "shop") Sfx.Ui("deny", 0.5f);
            return total;
        }

        // =========================================================================
        // 3. STATS, ACHIEVEMENTS & BURIED RELICS
        // =========================================================================
        void StatsScreen(VisualElement body)
        {
            var g = Game.I;
            var s = g.S;
            body.AddToClassList("col");

            var bar = body.E("row subtabs");
            void Tab(string id, string label, string icon)
            {
                var t = bar.B(label, () => { statsTab = id; Open("stats", null, false); }, "tab" + (statsTab == id ? " active first" : ""), icon);
                t.name = "st-" + id;
            }
            Tab("overview", "Overview", "chart-bar");
            Tab("ach", $"Achievements  {s.done.Count}/{Content.Achievements.Count}", "trophy");
            Tab("relics", $"Relics  {s.relics.Count}/{Content.Relics.Count}", "diamond");

            var sv = Scroller(body);
            var w = sv.contentContainer.E("sheet");

            if (statsTab == "overview")
            {
                var grid = w.E("stat-grid");
                void Row(string ic, string k, string v)
                {
                    var r = grid.E("stat-row");
                    r.Ic(ic, "ic sm gold");
                    r.L(k, "k grow");
                    r.L(v, "v h");
                }
                long left = Pile.I ? Pile.I.Remaining : Math.Max(0, VaultLayout.TotalTokens - s.banked);
                Row("coins", "Tokens Remaining", Num.Full(left));
                Row("bank", "Tokens Banked", Num.Full(s.banked));
                Row("chart-bar", "Colossus Cleared", Num.Pct(1.0 - left / (double)VaultLayout.TotalTokens));
                Row("money", "Total Credits Earned", Num.Credits(s.earned));
                Row("lightning", "Current Credit Rate", Num.Credits(g.recentRate) + "/s");
                Row("map-trifold", "Deepest Shelf Reached", VaultLayout.LevelName[Mathf.Clamp((int)s.Get("deepest_floor"), 0, 5)]);
                Row("timer", "Time Played", Num.Time(s.played, true));
                Row("sparkle", "Proficiency Level", $"{s.level} ({s.pointsSpent} pts spent)");
                Row("wrench", "Upgrades Purchased", s.upgradesBought.ToString());
                Row("drone", "Sweeper Bot Deliveries", Num.Short(s.Get("bot_deliveries")));
                Row("fire", "Special Moves Triggered", Num.Short(s.Get("specials")));
                Row("clover", "Jackpot Crits", Num.Short(s.Get("crits")));
                Row("person-simple-run", "Distance Walked", Num.Short(s.Get("walked")) + " m");
            }
            else if (statsTab == "ach")
            {
                foreach (var a in Content.Achievements)
                {
                    bool got = s.done.Contains(a.id);
                    var r = w.E("ach-row" + (got ? " got" : ""));
                    r.Ic(got ? "trophy" : "lock-simple", got ? "ic gold" : "ic");
                    var c = r.E("col grow");
                    c.L(a.name, "ach-t h");
                    c.L(a.desc, "ach-d");
                    if (!got && a.goal > 1) c.Bar("bar xs gold").fill.Frac((float)Math.Clamp(a.value(s) / a.goal, 0, 1));
                }
            }
            else
            {
                foreach (var rl in Content.Relics)
                {
                    bool got = s.relics.Contains(rl.id);
                    var r = w.E("ach-row" + (got ? " got" : ""));
                    r.Ic(got ? "diamond" : "magnifying-glass", got ? "ic gold" : "ic");
                    var c = r.E("col grow");
                    string shelf = VaultLayout.LevelCode[Mathf.Clamp(rl.floor, 0, VaultLayout.LevelCode.Length - 1)];
                    c.L(got ? rl.name : $"Buried Relic · Shelf {shelf}", "ach-t h");
                    c.L(got ? rl.lore : $"Still buried somewhere in the tokens on shelf {shelf}. Keep clearing to uncover it.", "ach-d");
                    if (got) c.L(Content.FxSummary(new[] { rl.fx }), "insp-diff h");
                }
            }
        }

        // =========================================================================
        // 4. SETTINGS (AUDIO / VIDEO / CONTROLS & CAMERA)
        // =========================================================================
        void SettingsMenu(VisualElement veil)
        {
            var box = Box(veil, "SETTINGS", "wide");
            var tabs = box.E("row set-tabs");
            for (int i = 0; i < SetTabs.Length; i++)
            {
                int k = i;
                var t = tabs.B(SetTabs[i], () => { setTab = k; Sfx.Ui("click", 0.5f); Open("settings", null, false); },
                    "tab" + (i == setTab ? " active" : ""), SetTabIcons[i]);
                t.name = "set-" + i;
            }
            var sv = Scroller(box, "sets");
            var w = sv.contentContainer;

            void Sec(string t) => w.L(t, "sec h");

            void Slide(string label, float lo, float hi, float step, Func<float> get, Action<float> set, Func<float, string> fmt)
            {
                var r = w.E("set-row", true);
                r.name = "s-" + label;
                r.L(label, "sl h");
                var minus = r.E("nub", true); minus.Ic("minus", "ic xs");
                var track = r.E("track", true);
                var rail = track.E("bar");
                var fill = rail.E("f");
                var knob = track.E("knob");
                var plus = r.E("nub", true); plus.Ic("plus", "ic xs");
                var val = r.L("", "sv h");

                void Show()
                {
                    float k = Mathf.InverseLerp(lo, hi, get());
                    fill.Frac(k);
                    knob.style.left = Length.Percent(k * 100f);
                    val.Set(fmt(get()));
                }
                void To(float x)
                {
                    x = Mathf.Clamp(Mathf.Round(x / step) * step, lo, hi);
                    if (Mathf.Approximately(x, get())) return;
                    set(x); Show(); Sfx.Ui("hover", 0.5f);
                }
                void Drag(Vector3 pos) => To(Mathf.Lerp(lo, hi, Mathf.InverseLerp(track.worldBound.xMin, track.worldBound.xMax, pos.x)));
                track.RegisterCallback<PointerDownEvent>(e => { track.CapturePointer(e.pointerId); Drag(e.position); e.StopPropagation(); });
                track.RegisterCallback<PointerMoveEvent>(e => { if (track.HasPointerCapture(e.pointerId)) Drag(e.position); });
                track.RegisterCallback<PointerUpEvent>(e => track.ReleasePointer(e.pointerId));
                minus.RegisterCallback<ClickEvent>(_ => To(get() - step));
                plus.RegisterCallback<ClickEvent>(_ => To(get() + step));
                r.Go(null, null, null, d => To(get() + d * step));
                Show();
            }

            void Toggle(string label, Func<bool> get, Action<bool> set)
            {
                var r = w.E("set-row", true);
                r.name = "s-" + label;
                r.L(label, "sl h");
                r.E("grow");
                var sw = r.E("switch"); sw.E("knob");
                void Show() => sw.On("on", get());
                void Flip() { set(!get()); Show(); Sfx.Ui("click", 0.6f); }
                r.Go(Flip, null, null, _ => Flip());
                Show();
            }

            void Cycle(string label, string[] opts, Func<int> get, Action<int> set)
            {
                var r = w.E("set-row", true);
                r.name = "s-" + label;
                r.L(label, "sl h");
                r.E("grow");
                var prev = r.E("nub", true); prev.Ic("caret-left", "ic xs");
                var val = r.L("", "sv wide h");
                var next = r.E("nub", true); next.Ic("caret-right", "ic xs");
                void Show() => val.Set(opts[Mathf.Clamp(get(), 0, opts.Length - 1)]);
                void Step(int d) { set((get() + d + opts.Length) % opts.Length); Show(); Sfx.Ui("click", 0.6f); }
                prev.RegisterCallback<ClickEvent>(_ => Step(-1));
                next.RegisterCallback<ClickEvent>(_ => Step(1));
                r.Go(() => Step(1), null, null, Step);
                Show();
            }

            string Pct(float x) => Num.Pct(x);

            if (setTab == 0)
            {
                Sec("VOLUME");
                Toggle("Mute All Audio", () => Settings.Muted, x => Settings.Muted = x);
                Slide("Master Volume", 0f, 1f, 0.05f, () => Settings.MasterVol, x => Settings.MasterVol = x, Pct);
                Slide("Sound Effects", 0f, 1f, 0.05f, () => Settings.SfxVol, x => Settings.SfxVol = x, Pct);
                Slide("Music", 0f, 1f, 0.05f, () => Settings.MusicVol, x => Settings.MusicVol = x, Pct);
                Slide("Menus & Chimes", 0f, 1f, 0.05f, () => Settings.UiVol, x => Settings.UiVol = x, Pct);
                Slide("Arcade Ambience", 0f, 1f, 0.05f, () => Settings.AmbVol, x => Settings.AmbVol = x, Pct);
                Slide("Colossus Voice", 0f, 1f, 0.05f, () => Settings.VoiceVol, x => Settings.VoiceVol = x, Pct);
                Toggle("Subtitles", () => Settings.Subtitles, x => Settings.Subtitles = x);
                w.B("Play Test Sound", () => Sfx.Play("perfect", 0.9f), "ghost small", "coins");
            }
            else if (setTab == 1)
            {
                Sec("QUALITY");
                Cycle("Quality Preset", Settings.PresetNames, () => Settings.Preset, x => { Settings.Preset = x; Open("settings", null, true); });
                Slide("Token Pile Detail", 0.4f, 1.6f, 0.1f, () => Settings.PileDetail, x => Settings.PileDetail = x, Pct);
                Cycle("Shadow Quality", Settings.ShadowNames, () => Settings.Shadows, x => Settings.Shadows = x);
                Toggle("Neon Bloom", () => Settings.Bloom, x => Settings.Bloom = x);
                if (Settings.SsaoSupported) Toggle("Ambient Occlusion", () => Settings.Ssao, x => Settings.Ssao = x);
                Slide("Render Scale", 0.55f, 1.25f, 0.05f, () => Settings.RenderScale, x => Settings.RenderScale = x, Pct);
                Sec("DISPLAY");
                if (!Application.isMobilePlatform && !Web)
                {
                    Toggle("Fullscreen", () => Screen.fullScreen, x => Screen.fullScreen = x);
                    Toggle("VSync", () => Settings.VSync, x => { Settings.VSync = x; Open("settings", null, true); });
                    if (Settings.VSync && Screen.currentResolution.refreshRateRatio.value > 75.0)
                        Toggle("Adaptive Frame Pacing", () => Settings.AdaptivePacing, x => Settings.AdaptivePacing = x);
                }
                if (Application.isMobilePlatform || Web || !Settings.VSync)
                    Cycle("Frame Rate Cap", new[] { "30 FPS", "60 FPS", "120 FPS", "240 FPS" },
                        () => Settings.FpsCap <= 30 ? 0 : Settings.FpsCap <= 60 ? 1 : Settings.FpsCap <= 120 ? 2 : 3,
                        idx => Settings.FpsCap = idx == 0 ? 30 : idx == 1 ? 60 : idx == 2 ? 120 : 240);
                Slide("UI Scale", 0.8f, 1.3f, 0.05f, () => Settings.UiScale, x => Settings.UiScale = x, Pct);
            }
            else
            {
                Sec("LOOK");
                Slide("Look Sensitivity", 0.2f, 3.0f, 0.1f, () => Settings.LookSens, x => Settings.LookSens = x, x => x.ToString("0.0"));
                Toggle("Invert Look Y", () => Settings.InvertY, x => Settings.InvertY = x);
                Toggle("Controller Rumble", () => Settings.Rumble, x => { Settings.Rumble = x; if (x) In.Rumble(0.5f, 0.5f, 0.2f); });
                Sec("CAMERA");
                Slide("Field of View", 60f, 105f, 5f, () => Settings.Fov, x => Settings.Fov = x, x => x.ToString("0") + "°");
                Toggle("Head Bob", () => Settings.HeadBob, x => Settings.HeadBob = x);
                Slide("Screen Shake", 0f, 1f, 0.1f, () => Settings.Shake, x => Settings.Shake = x, Pct);
                w.B("View Controls Guide", () => Open("controls"), "ghost small", "game-controller");
            }

            var foot = box.E("row between foot-btns");
            foot.B("Reset to Defaults", () => { Settings.ResetDefaults(); Open("settings", null, true); }, "ghost", "arrow-clockwise");
            foot.B("Done", Back, "gold-btn first", "check");
        }

        // =========================================================================
        // 5. CONTROLS GUIDE (KEYBOARD & MOUSE · CONTROLLER)
        // =========================================================================
        void ControlsMenu(VisualElement veil)
        {
            var box = Box(veil, "CONTROLS", "wide");
            box.L("Keyboard & mouse, controller and touch all work at any time. On-screen prompts switch to whatever you used last.", "sub c");
            var head = box.E("row ctrl-head");
            head.L("ACTION", "grow h");
            head.L("KEYBOARD & MOUSE", "c-val h");
            head.L("CONTROLLER", "c-val h");
            var sv = Scroller(box, "ctrl-list");
            var w = sv.contentContainer;

            void Row(string action, string kbm, string pad)
            {
                var r = w.E("ctrl-row");
                r.L(action, "k grow h");
                r.L(kbm, "c-val pic");
                r.L(In.PadSay(pad), "c-val pic");
            }
            Row("Move · Sprint", "W A S D · Shift", "[MOVE] · [RUN]");
            Row("Jump · Hover-Jet", "Space (hold)", "[JUMP]");
            Row("Scoop · Magnet · Vortex", "Left Click", "[FIRE]");
            Row("Tool Special", "Right Click", "[ALT]");
            Row("Bank Tokens · Interact · Lift", "E", "[USE]");
            Row("Switch Tool", "1–5 · Scroll", "[SWAP]");
            Row("Proficiencies", "Q", "[TREE]");
            Row("Upgrades", "Tab", "[SHOP]");
            Row("Stats & Relics", "I", "[STATS]");
            Row("Pause", "Esc", "[PAUSE]");

            box.B("Back", Back, "gold-btn first");
        }

        // =========================================================================
        // 6. TITLE, PAUSE, CONFIRM, CREDITS, VICTORY
        // =========================================================================
        static GameState SaveSummary()
        {
            try
            {
                return Game.HasSave ? JsonUtility.FromJson<GameState>(File.ReadAllText(Game.SaveFile)) : null;
            }
            catch (Exception) { return null; }
        }

        void MainMenu(VisualElement veil)
        {
            var m = veil.E("menushade");
            var logo = m.E("logo-img");
            var tex = Resources.Load<Texture2D>("UI/logo");
            if (tex) logo.style.backgroundImage = new StyleBackground(tex);
            m.L("Six shelves of coin pushers. One billion tokens. Scoop, bank and automate your way to the bottom.", "tag");

            bool has = Game.HasSave;
            var btns = m.E("menu-btns");
            if (has) btns.B("Continue", () => Game.I.Begin(true), "gold-btn first", "play");
            btns.B(has ? "New Game" : "Start Game", () =>
            {
                if (!Game.HasSave) Game.I.Begin(false);
                else Ask("Start a New Game?", "The Colossus will be refilled with 1,000,000,000 tokens and all progress will be reset.",
                    "Reset & Start", () => { Game.WipeSave(); Game.I.Begin(false); });
            }, has ? "ghost" : "gold-btn first", has ? "arrow-clockwise" : "play");
            btns.B("Settings", () => Open("settings"), "ghost", "gear-six");
            btns.B("Controls", () => Open("controls"), "ghost", "game-controller");
            btns.B("Credits", () => Open("about"), "ghost", "info");
            if (!Web && !Application.isMobilePlatform) btns.B("Quit", Application.Quit, "ghost", "sign-out");

            var foot = m.E("menu-foot");
            var s = has ? SaveSummary() : null;
            if (s != null)
            {
                var card = foot.E("save-card");
                void Stat(string v, string k) { var c = card.E("save-stat"); c.L(v, "save-v h"); c.L(k, "save-k h"); }
                double cleared = Math.Clamp(s.banked / (double)VaultLayout.TotalTokens, 0, 1);
                Stat(Num.Pct(cleared), "CLEARED");
                Stat(Num.Short(s.credits), "CREDITS");
                Stat(s.level.ToString(), "PROF LEVEL");
                Stat(Num.Time(s.played, true), "PLAYED");
                foot.Bar("bar sm gold save-bar").fill.Frac((float)cleared);
            }
            foot.L("v1.0 · Free & Open Source", "ver-badge");

            if (Record.Best > 0f)
            {
                var best = veil.E("best-badge");
                best.Ic("trophy", "ic sm gold");
                best.L("BEST CLEAR " + Num.Time(Record.Best, true), "h");
            }
        }

        void PauseMenu(VisualElement veil)
        {
            var box = Box(veil, "PAUSED");
            var g = Game.I;
            if (g && Player.I)
            {
                var p = Player.I.transform.position;
                string where = p.z < VaultLayout.LobbyFrontZ ? "Service Deck" : VaultLayout.LevelName[VaultLayout.ShelfOf(p)];
                long left = Pile.I ? Pile.I.Remaining : Math.Max(0, VaultLayout.TotalTokens - g.S.banked);
                box.L($"{where} · {Num.Short(left)} tokens left · {Num.Time(g.S.played, true)} played", "sub c");
            }
            box.B("Resume", () => Open(null), "gold-btn first", "play");
            box.B("Proficiencies", () => Open("tree"), "ghost", "sparkle");
            box.B("Upgrades", () => Open("shop"), "ghost", "shopping-bag");
            box.B("Stats", () => Open("stats"), "ghost", "chart-bar");
            box.B("Settings", () => Open("settings"), "ghost", "gear-six");
            box.B("Return to Service Deck", () =>
            {
                Open(null);
                Player.I?.Teleport(VaultLayout.SpawnPos);
            }, "ghost", "map-pin");
            box.B("Save & Quit to Title", () =>
            {
                Game.I.Save();
                Game.I.playing = false;
                Sfx.Music = "menu";
                Open("menu");
            }, "red", "sign-out");
        }

        void Ask(string title, string text, string yes, Action act)
        {
            ask = (title, text, yes, act, screen);
            Open("sure");
        }

        void SureMenu(VisualElement veil)
        {
            var box = Box(veil, ask.title);
            box.L(ask.text, "sub c");
            box.B(ask.yes, () => ask.act?.Invoke(), "red");
            box.B("Cancel", () => Open(ask.back), "ghost first");
        }

        void AboutMenu(VisualElement veil)
        {
            var box = Box(veil, "CREDITS", "wide");
            box.L("One Billion Tokens is a free, open-source first-person coin-pusher incremental made with Unity 6 and Blender.", "sub c");
            void L(string k, string v) { var r = box.E("stat-row"); r.L(k, "k grow"); r.L(v, "v h"); }
            L("Models & Machine", "Procedural Blender 5 Python scripts");
            L("Engine & Rendering", "Unity 6 URP · instanced token pile");
            L("Audio & Music", "Original synthesized arcade SFX & music");
            L("Fonts & Icons", "Lilita One, Nunito (OFL) · Phosphor (MIT)");
            L("Platforms", "macOS, Windows, Linux, iOS & Web");
            box.B("Back", Back, "gold-btn first");
        }

        void VictoryMenu(VisualElement veil)
        {
            var s = Game.I.S;
            var box = Box(veil, "ONE BILLION TOKENS BANKED!", "wide");
            box.L("Every token in the Coin-Pusher Colossus has been banked. Legendary work!", "sub c");
            void L(string k, string v) { var r = box.E("stat-row"); r.L(k, "k grow"); r.L(v, "v h"); }
            L("Clear Time", Num.Time(s.played, true));
            L("Total Credits Earned", Num.Credits(s.earned));
            L("Proficiency Level", $"{s.level} ({s.pointsSpent} pts spent)");
            L("Achievements", $"{s.done.Count} / {Content.Achievements.Count}");
            L("Relics Found", $"{s.relics.Count} / {Content.Relics.Count}");
            var foot = box.E("row between foot-btns");
            foot.B("Keep Playing", () => Open(null), "ghost");
            foot.B("New Game", () => { Game.WipeSave(); Game.I.Begin(false); }, "gold-btn first", "arrow-clockwise");
        }

        VisualElement Box(VisualElement veil, string title, string cls = "")
        {
            var b = veil.E("box " + cls, true);
            b.L(title, "box-title h");
            return b;
        }

        static Color Hex(string h) => ColorUtility.TryParseHtmlString(h, out var c) ? c : Color.white;
    }
}
