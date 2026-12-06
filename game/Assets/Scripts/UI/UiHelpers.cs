using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace OBT
{
    public class Nav
    {
        public Action act, many, hover;
        public Action<int> adjust;
    }

    public static class UiX
    {
        static readonly Dictionary<string, Texture2D> iconCache = new Dictionary<string, Texture2D>();

        public static Texture2D Icon(string name)
        {
            if (string.IsNullOrEmpty(name)) return null;
            if (!iconCache.TryGetValue(name, out var t))
                iconCache[name] = t = Resources.Load<Texture2D>("Icons/" + name);
            return t;
        }

        public static VisualElement E(this VisualElement p, string cls = "", bool pick = false)
        {
            var e = new VisualElement { pickingMode = pick ? PickingMode.Position : PickingMode.Ignore };
            e.Cls(cls);
            p?.Add(e);
            return e;
        }

        public static Label L(this VisualElement p, string text = "", string cls = "")
        {
            var l = new Label(text) { pickingMode = PickingMode.Ignore, enableRichText = true };
            l.Cls(cls);
            p?.Add(l);
            return l;
        }

        public static VisualElement Ic(this VisualElement p, string icon, string cls = "ic")
        {
            var e = p.E(cls);
            var tex = Icon(icon);
            if (tex) e.style.backgroundImage = new StyleBackground(tex);
            return e;
        }

        public static VisualElement B(this VisualElement p, string text, Action act, string cls = "", string icon = null)
        {
            var e = p.E("btn " + cls, true);
            if (!string.IsNullOrEmpty(icon)) e.Ic(icon, "ic");
            e.L(text, "bt h");
            e.Go(act);
            return e;
        }

        public static (VisualElement bar, VisualElement fill) Bar(this VisualElement p, string cls = "bar")
        {
            var b = p.E(cls);
            var f = b.E("f");
            return (b, f);
        }

        public static T Cls<T>(this T e, string cls) where T : VisualElement
        {
            if (!string.IsNullOrEmpty(cls))
                foreach (var c in cls.Split(' '))
                    if (!string.IsNullOrEmpty(c)) e.AddToClassList(c);
            return e;
        }

        public static void Show(this VisualElement e, bool on)
        {
            if (e != null) e.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
        }

        public static void On(this VisualElement e, string cls, bool on)
        {
            if (e == null) return;
            if (on) e.AddToClassList(cls); else e.RemoveFromClassList(cls);
        }

        public static void Frac(this VisualElement f, float k)
        {
            if (f != null) f.style.width = Length.Percent(Mathf.Clamp01(k) * 100f);
        }

        public static void Set(this Label l, string s)
        {
            if (l != null && l.text != s) l.text = s;
        }

        public static VisualElement Go(this VisualElement e, Action act, Action many = null, Action hover = null, Action<int> adjust = null)
        {
            e.AddToClassList("nav");
            e.pickingMode = PickingMode.Position;
            e.userData = new Nav { act = act, many = many, hover = hover, adjust = adjust };
            e.RegisterCallback<ClickEvent>(ev =>
            {
                if (ev.button == 0) act?.Invoke();
                ev.StopPropagation();
            });
            e.RegisterCallback<PointerDownEvent>(ev =>
            {
                if (ev.button == 1 && many != null) { many.Invoke(); ev.StopPropagation(); }
            });
            if (hover != null)
                e.RegisterCallback<PointerEnterEvent>(_ => hover());
            return e;
        }
    }
}
