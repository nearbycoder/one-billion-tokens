using System.IO;
using UnityEngine;

namespace OBT
{
    /// Batch-mode screenshot & GPU frame-time capture helper (supersamples 3D URP camera + composites UI Toolkit).
    public static class Shot
    {
        static RenderTexture uiRt;
        static Material overMat;

        public static void UiOn(int w = 1600, int h = 900)
        {
            if (!Ui.I || !Ui.I.doc || !Ui.I.doc.panelSettings) return;
            var ps = Ui.I.doc.panelSettings;
            uiRt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            uiRt.Create();
            ps.targetTexture = uiRt;
            ps.clearColor = true;
            ps.colorClearValue = Color.clear;
        }

        public static void UiOff()
        {
            if (Ui.I && Ui.I.doc && Ui.I.doc.panelSettings)
            {
                Ui.I.doc.panelSettings.targetTexture = null;
                Ui.I.doc.panelSettings.clearColor = false;
            }
            if (uiRt) { uiRt.Release(); uiRt = null; }
        }

        /// Draws the UI Toolkit layer (UiOn) over `dst`.
        public static void Composite(RenderTexture dst)
        {
            if (!uiRt) return;
            if (!overMat) overMat = new Material(Shader.Find("Hidden/OBT/Over"));
            Graphics.Blit(uiRt, dst, overMat);
        }

        public static string Take(string path, int w = 1600, int h = 900, int warm = 4)
        {
            var cam = Camera.main;
            if (!cam) return "no camera";
            int sw = w * 2, sh = h * 2;
            var rt = new RenderTexture(sw, sh, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.Create();
            var old = cam.targetTexture;
            cam.targetTexture = rt;
            cam.aspect = w / (float)h;
            for (int i = 0; i < warm; i++) cam.Render();

            var sm = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.filterMode = FilterMode.Bilinear;
            Graphics.Blit(rt, sm);
            if (uiRt)
            {
                if (!overMat) overMat = new Material(Shader.Find("Hidden/OBT/Over"));
                Graphics.Blit(uiRt, sm, overMat);
            }

            var prev = RenderTexture.active;
            RenderTexture.active = sm;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            tex.Apply();
            RenderTexture.active = prev;
            RenderTexture.ReleaseTemporary(sm);
            cam.targetTexture = old;
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));
            File.WriteAllBytes(path, tex.EncodeToPNG());
            Object.DestroyImmediate(tex);
            rt.Release();
            return path;
        }

        public static float FrameMs(int w = 1600, int h = 900, int frames = 35)
        {
            var cam = Camera.main;
            if (!cam) return 0f;
            var old = cam.targetTexture;
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var dot = new Texture2D(1, 1, TextureFormat.RGB24, false);
            cam.targetTexture = rt;
            void Sync() { RenderTexture.active = rt; dot.ReadPixels(new Rect(0, 0, 1, 1), 0, 0); RenderTexture.active = null; }
            for (int i = 0; i < 6; i++) cam.Render();
            Sync();
            float t0 = Time.realtimeSinceStartup;
            for (int i = 0; i < frames; i++) cam.Render();
            Sync();
            float ms = (Time.realtimeSinceStartup - t0) * 1000f / frames;
            cam.targetTexture = old;
            rt.Release();
            Object.DestroyImmediate(dot);
            return ms;
        }
    }
}
