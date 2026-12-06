using UnityEngine;

namespace OBT
{
    /// Sets gritty, atmospheric, late-night 1980s underground basement arcade lighting & warm dust haze.
    [ExecuteAlways]
    public class LookGlobals : MonoBehaviour
    {
        public Texture2D grunge;
        // Deep moody charcoal basement shadows + warm tungsten overhead bounce (ZERO washed-out brown or cold blue!)
        public Color sky = new Color(0.28f, 0.24f, 0.18f);
        public Color equator = new Color(0.14f, 0.13f, 0.14f);
        public Color ground = new Color(0.06f, 0.05f, 0.05f);
        public Color fogColor = new Color(0.035f, 0.032f, 0.042f, 0.72f);
        public float fogStart = 16f, fogDensity = 0.015f;

        void OnEnable() => Apply();
        void Update() => Apply();

        public void Apply()
        {
            Shader.SetGlobalColor("_OBT_Sky", sky.linear);
            Shader.SetGlobalColor("_OBT_Equator", equator.linear);
            Shader.SetGlobalColor("_OBT_Ground", ground.linear);
            Shader.SetGlobalVector("_OBT_Fog", new Vector4(fogStart, fogDensity, 0, 0));
            Shader.SetGlobalColor("_OBT_FogColor", fogColor.linear);
            if (grunge) Shader.SetGlobalTexture("_OBT_Grunge", grunge);
        }
    }
}
