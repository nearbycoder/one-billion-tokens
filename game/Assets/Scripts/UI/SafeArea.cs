using UnityEngine;
using UnityEngine.UIElements;

namespace OBT
{
    /// Phones with a camera hole or rounded corners: the 3D view fills the whole screen (which is also what lets
    /// Android hide the status bar), while the HUD, the touch controls and the menus stay inside Screen.safeArea.
    public partial class Ui
    {
        static bool Phone => Application.platform == RuntimePlatform.Android || Application.platform == RuntimePlatform.IPhonePlayer;

        Vector4 safe; // left, top, right, bottom, in panel units

        void SafeArea()
        {
            if (!Phone || root == null || hud == null || layer == null) return;
            float w = root.layout.width;
            if (!(w > 0f) || Screen.width <= 0) return;
            var sa = Screen.safeArea;
            var s = new Vector4(sa.xMin, Screen.height - sa.yMax, Screen.width - sa.xMax, sa.yMin) * (w / Screen.width);
            if ((s - safe).sqrMagnitude < 0.25f) return;
            safe = s;
            Margins(hud, safe);
            foreach (var veil in layer.Children()) InsetScreen(veil);
        }

        /// The veil's dimming still covers the whole screen. The pages and boxes are laid out inside its padding, and
        /// the main menu column, which is placed absolutely, moves in by its margins.
        void InsetScreen(VisualElement veil)
        {
            if (!Phone) return;
            veil.style.paddingLeft = safe.x;
            veil.style.paddingTop = safe.y;
            veil.style.paddingRight = safe.z;
            veil.style.paddingBottom = safe.w;
            foreach (var c in veil.Children())
                if (c.ClassListContains("menushade")) Margins(c, safe);
        }

        static void Margins(VisualElement e, Vector4 s)
        {
            e.style.marginLeft = s.x;
            e.style.marginTop = s.y;
            e.style.marginRight = s.z;
            e.style.marginBottom = s.w;
        }
    }
}
