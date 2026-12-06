using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace OBT
{
    /// Full Xbox Controller & Keyboard-Arrow menu navigation with smooth gliding golden focus ring
    /// and dynamic bottom controller button-hint strip.
    public partial class Ui
    {
        VisualElement at, ring, hints;
        Rect ringAt;
        // "?" = not applied yet: the bar starts visible, so the first pass must run even when the key is null, or
        // keyboard players get an empty hint bar as a dark strip across the bottom of the screen all game.
        string hintsFor = "?", lastName;

        static bool Usable(VisualElement e) =>
            e != null && e.enabledInHierarchy && e.resolvedStyle.display != DisplayStyle.None &&
            e.resolvedStyle.visibility == Visibility.Visible && e.worldBound.width > 0 && e.worldBound.height > 0;

        void Focus(VisualElement e)
        {
            at?.RemoveFromClassList("focus");
            at = e;
            if (e == null) return;
            lastName = e.name;
            e.AddToClassList("focus");
            for (var p = e.parent; p != null; p = p.parent)
                if (p is ScrollView sv) { sv.ScrollTo(e); break; }
            (e.userData as Nav)?.hover?.Invoke();
        }

        VisualElement FirstNav()
        {
            VisualElement first = null, on = null, keep = null;
            layer.Query(null, "nav").ForEach(e =>
            {
                if (!Usable(e)) return;
                if (!string.IsNullOrEmpty(lastName) && e.name == lastName) keep = e;
                if (e.ClassListContains("first")) on ??= e;
                first ??= e;
            });
            return keep ?? on ?? first;
        }

        VisualElement Toward(VisualElement from, Vector2Int d)
        {
            Vector2 c = from.worldBound.center, dir = new Vector2(d.x, -d.y);
            VisualElement best = null;
            float bestScore = 1e9f;
            layer.Query(null, "nav").ForEach(e =>
            {
                if (e == from || !Usable(e)) return;
                var r = e.worldBound;
                var q = new Vector2(Mathf.Clamp(c.x, r.xMin, r.xMax), Mathf.Clamp(c.y, r.yMin, r.yMax));
                var v = (d.x != 0 ? new Vector2(r.center.x, q.y) : new Vector2(q.x, r.center.y)) - c;
                float ahead = Vector2.Dot(v, dir);
                float side = Mathf.Abs(Vector2.Dot(v, new Vector2(dir.y, dir.x)));
                if (ahead < 5f) return;
                float score = ahead + side * 2.5f;
                if (score < bestScore) { bestScore = score; best = e; }
            });
            return best;
        }

        void Navigate()
        {
            bool active = In.PadOrKeys && screen != null;
            if (!active)
            {
                if (at != null) Focus(null);
                UpdateRing();
                return;
            }
            if (at != null && (at.panel == null || !layer.Contains(at) || !Usable(at))) at = null;
            bool entering = at == null;
            if (entering) Focus(FirstNav());

            var d = entering ? Vector2Int.zero : In.Nav;
            var nav = at?.userData as Nav;
            if (d.x != 0 && nav?.adjust != null)
            {
                nav.adjust(d.x);
            }
            else if (at != null && d != Vector2Int.zero && Toward(at, d) is VisualElement next)
            {
                Focus(next);
                Sfx.Ui("hover", 0.35f);
            }

            if (Mathf.Abs(In.ScrollStick) > 0.2f && layer.Q<ScrollView>() is ScrollView sv)
                sv.scrollOffset -= new Vector2(0, In.ScrollStick * 1400f * Time.unscaledDeltaTime);

            nav = at?.userData as Nav;
            if (In.Submit) nav?.act?.Invoke();
            else if (In.Many) nav?.many?.Invoke();
            else if (In.All && allAction != null) allAction();
            else if (In.Back) Back();
            else if (In.Page != 0) SwitchPage(In.Page);
            else if (In.Category != 0) SwitchCategory(In.Category);

            UpdateRing();
        }

        void UpdateRing()
        {
            ring ??= root.E("ring");
            bool on = In.PadOrKeys && at != null && at.panel != null && Usable(at);
            float dt = Time.unscaledDeltaTime;
            float op = Mathf.MoveTowards(ring.style.opacity.value, on ? 1f : 0f, dt * 10f);
            ring.style.opacity = op;
            if (!on) return;
            var r = root.WorldToLocal(at.worldBound);
            float k = ringAt.width < 1f || op < 0.2f ? 1f : 1f - Mathf.Exp(-dt * 26f);
            // Glide to the target, then hold still: only moving/resizing the ring dirties layout. The idle pulse is a
            // scale transform, which repaints without a relayout of the whole menu.
            const float m = 5f;
            var dest = new Rect(r.x - m, r.y - m, r.width + m * 2f, r.height + m * 2f);
            ringAt = new Rect(Vector2.Lerp(ringAt.position, dest.position, k), Vector2.Lerp(ringAt.size, dest.size, k));
            if ((ringAt.position - dest.position).sqrMagnitude < 0.04f && (ringAt.size - dest.size).sqrMagnitude < 0.04f) ringAt = dest;
            ring.style.left = Mathf.Round(ringAt.x * 2f) * 0.5f;
            ring.style.top = Mathf.Round(ringAt.y * 2f) * 0.5f;
            ring.style.width = Mathf.Round(ringAt.width * 2f) * 0.5f;
            ring.style.height = Mathf.Round(ringAt.height * 2f) * 0.5f;
            float px = Mathf.Sin(Time.unscaledTime * 5f) * 2.4f;
            ring.style.scale = new Scale(new Vector3(1f + px / Mathf.Max(20f, dest.width), 1f + px / Mathf.Max(20f, dest.height), 1f));
            if (ring.parent != null && ring.parent.IndexOf(ring) != ring.parent.childCount - 1) ring.BringToFront();
        }

        public (int total, int reached, List<string> missed) AuditNav()
        {
            var all = new List<VisualElement>();
            layer.Query(null, "nav").ForEach(e => { if (Usable(e)) all.Add(e); });
            var missed = new List<string>();
            if (all.Count == 0) return (0, 0, missed);
            var start = FirstNav() ?? all[0];
            var seen = new HashSet<VisualElement> { start };
            var q = new Queue<VisualElement>();
            q.Enqueue(start);
            Vector2Int[] dirs = { Vector2Int.up, Vector2Int.down, Vector2Int.left, Vector2Int.right };
            while (q.Count > 0)
            {
                var cur = q.Dequeue();
                foreach (var d in dirs)
                {
                    var nxt = Toward(cur, d);
                    if (nxt != null && seen.Add(nxt)) q.Enqueue(nxt);
                }
            }
            foreach (var e in all)
                if (!seen.Contains(e))
                    missed.Add(string.IsNullOrEmpty(e.name) ? e.GetType().Name : e.name);
            return (all.Count, seen.Count, missed);
        }

        void UpdateHints()
        {
            hints ??= root.E("hints");
            string key = In.Device == Device.Pad ? screen : null;
            if (key == hintsFor) return;
            hintsFor = key;
            hints.Clear();
            hints.Show(key != null);
            if (key == null) return;

            void H(string btn, string label)
            {
                hints.L(In.PadSay(btn), "pic");
                hints.L(label, "h");
            }
            H("[OK]", key == "tree" ? "Learn" : key == "shop" ? "Buy" : "Select");
            if (key == "shop" || key == "tree") H("[MANY]", key == "shop" ? "Buy Max" : "Learn Max");
            if (key == "shop") H("[ALL]", "Buy All Affordable");
            if (key == "shop" || key == "tree" || key == "stats" || key == "settings") { H("[PAGE]", "Switch Tab"); }
            if (key == "shop" || key == "stats") { H("[CAT]", "Category"); }
            if (key == "settings") H("[ADJUST]", "Adjust");
            if (key != "menu" && key != "victory") H("[BACK]", key == "pause" ? "Resume" : "Back");
            hints.BringToFront();
        }
    }
}
