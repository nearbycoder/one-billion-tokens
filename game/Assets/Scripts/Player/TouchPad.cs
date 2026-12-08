using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.UIElements;
using TouchPhase = UnityEngine.InputSystem.TouchPhase;

namespace OBT
{
    /// Responsive iOS / Mobile Touch Overlay:
    ///   - Dynamic floating left thumbstick (push past ring to auto-sprint!)
    ///   - Right-side look drag (continues tracking even while holding Fire or Special!)
    ///   - Ergonomic arcade action buttons & tool hotbar tapping.
    [DefaultExecutionOrder(-200)]
    public class TouchPad : MonoBehaviour
    {
        public static Vector2 Move, Look;
        public static bool Run;
        public static int Slot = -1;

        static readonly HashSet<string> held = new HashSet<string>();
        static readonly HashSet<string> down = new HashSet<string>();
        static readonly HashSet<string> up = new HashSet<string>();

        public static bool Held(string id) => held.Contains(id);
        public static bool Down(string id) => down.Contains(id);
        public static bool Up(string id) => up.Contains(id);

        class Finger { public string on; public Vector2 from, last; }
        readonly Dictionary<int, Finger> fingers = new Dictionary<int, Finger>();
        readonly Dictionary<string, VisualElement> btns = new Dictionary<string, VisualElement>();

        VisualElement pad, stick, knob;
        bool shown;

        void Build()
        {
            if (!Ui.I || Ui.I.Hud == null) return;
            pad = Ui.I.Hud.E("fill touchpad");
            stick = pad.E("stick");
            stick.Show(false);
            knob = stick.E("knob");

            void B(string id, string icon, string cls = "")
            {
                var b = pad.E("tbtn t-" + id + " " + cls);
                b.Ic(icon);
                btns[id] = b;
            }
            B("fire", "hand-grabbing", "big");
            B("jump", "arrow-fat-up");
            B("use", "hand-pointing");
            B("alt", "lightning");
            B("crouch", "caret-double-down", "small");
        }

        void Update()
        {
            In.Track();
            down.Clear();
            up.Clear();
            Look = Vector2.zero;
            Slot = -1;

            var g = Game.I;
            bool on = In.Device == Device.Touch && g && g.playing && Ui.I && Ui.I.screen == null && !In.Blocked && !Ui.HudHidden;
            if (on && pad == null) Build();
            if (pad != null && on != shown) { shown = on; pad.Show(on); }

            if (on && btns.Count > 0)
            {
                btns["use"].Show(World.I && World.I.prompt != null);
                bool hasSpec = Tools.I && Tools.I.SpecialOwned(Tools.I.slot);
                btns["alt"].Show(hasSpec);
                btns["alt"].On("wait", hasSpec && Tools.I.cd[Tools.I.slot] > 0f);
            }

            var ts = Touchscreen.current;
            if (!on || ts == null)
            {
                fingers.Clear();
                held.Clear();
                Move = Vector2.zero;
                Run = false;
                stick?.Show(false);
                foreach (var b in btns.Values) b.On("on", false);
                return;
            }

            foreach (TouchControl t in ts.touches)
            {
                var ph = t.phase.ReadValue();
                int id = t.touchId.ReadValue();
                Vector2 p = t.position.ReadValue();
                if (ph == TouchPhase.Began) Begin(id, p);
                else if (ph == TouchPhase.Moved || ph == TouchPhase.Stationary) Drag(id, p);
                else if (ph == TouchPhase.Ended || ph == TouchPhase.Canceled) End(id, p);
            }
        }

        Vector2 ToPanel(Vector2 p) => RuntimePanelUtils.ScreenToPanel(pad.panel, new Vector2(p.x, Screen.height - p.y));
        static Rect Grow(Rect r, float m) => new Rect(r.x - m, r.y - m, r.width + m * 2, r.height + m * 2);
        static bool Seen(VisualElement e) => e != null && e.resolvedStyle.display != DisplayStyle.None;

        void Begin(int id, Vector2 p)
        {
            if (fingers.ContainsKey(id)) return;
            var f = fingers[id] = new Finger { from = p, last = p };
            var q = ToPanel(p);
            foreach (var kv in btns)
            {
                if (Seen(kv.Value) && Grow(kv.Value.worldBound, 16f).Contains(q))
                {
                    f.on = kv.Key;
                    held.Add(kv.Key);
                    down.Add(kv.Key);
                    kv.Value.On("on", true);
                    return;
                }
            }
            foreach (var h in Ui.I.Taps)
            {
                if (Seen(h.e) && Grow(h.e.worldBound, 10f).Contains(q))
                {
                    f.on = "ui";
                    if (h.slot >= 0) Slot = h.slot;
                    else down.Add(h.id);
                    return;
                }
            }
            if (p.x < Screen.width * 0.44f)
            {
                f.on = "stick";
                stick.Show(true);
                var at = pad.WorldToLocal(q); // the pad sits inside the phone's safe area, not at the screen corner
                stick.style.left = at.x - 90f;
                stick.style.top = at.y - 90f;
                knob.style.translate = new Translate(0, 0);
            }
            else
            {
                f.on = "look";
            }
        }

        void Drag(int id, Vector2 p)
        {
            if (!fingers.TryGetValue(id, out var f)) return;
            if (f.on == "stick")
            {
                var d = ToPanel(p) - ToPanel(f.from);
                var k = Vector2.ClampMagnitude(d, 80f);
                knob.style.translate = new Translate(k.x, k.y);
                Move = new Vector2(k.x, -k.y) / 80f;
                Run = d.magnitude > 104f;
            }
            else if (f.on == "look" || f.on == "fire" || f.on == "alt")
            {
                Look += (p - f.last) * (165f / Mathf.Max(Screen.height, 1f));
            }
            f.last = p;
        }

        void End(int id, Vector2 p)
        {
            if (!fingers.TryGetValue(id, out var f)) return;
            fingers.Remove(id);
            if (f.on == "stick")
            {
                Move = Vector2.zero;
                Run = false;
                stick.Show(false);
            }
            else if (f.on != null && btns.TryGetValue(f.on, out var b))
            {
                held.Remove(f.on);
                up.Add(f.on);
                b.On("on", false);
            }
        }
    }
}
