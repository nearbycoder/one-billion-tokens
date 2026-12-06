using System.Collections.Generic;
using UnityEngine;

namespace OBT
{
    /// TextMesh signs in the world use the built-in font material by default, which isn't depth-tested under URP, so
    /// gate signs and counters would draw through the cage, the pile and the machine. This swaps in a depth-tested
    /// material per font and keeps it pointed at the font atlas when the dynamic font texture is rebuilt.
    public static class WorldText
    {
        static readonly Dictionary<Font, Material> mats = new Dictionary<Font, Material>();
        static bool hooked;

        public static void Apply(TextMesh tm)
        {
            if (!tm) return;
            var font = tm.font ? tm.font : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (!font) return;
            tm.font = font;
            if (!mats.TryGetValue(font, out var m) || !m)
            {
                var sh = Shader.Find("OBT/WorldText");
                if (!sh) return;
                m = new Material(sh) { name = "WorldText_" + font.name, mainTexture = font.material ? font.material.mainTexture : null };
                mats[font] = m;
            }
            if (!hooked)
            {
                hooked = true;
                Font.textureRebuilt += f =>
                {
                    if (f && mats.TryGetValue(f, out var mm) && mm && f.material) mm.mainTexture = f.material.mainTexture;
                };
            }
            var r = tm.GetComponent<MeshRenderer>();
            if (r)
            {
                r.sharedMaterial = m;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
            }
        }

        public static void ApplyAll()
        {
            foreach (var tm in Object.FindObjectsByType<TextMesh>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                Apply(tm);
        }
    }
}
