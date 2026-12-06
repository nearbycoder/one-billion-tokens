using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace OBT
{
    /// Proper persistent Audio, Graphics, Display, and Controls settings manager across Mac, Windows, Linux, iOS, and WebGL.
    public static class Settings
    {
        public static event Action Changed;

        // ---- Audio Management ----
        public static float MasterVol { get => GetF("s_master", 0.90f); set => SetF("s_master", Mathf.Clamp01(value)); }
        public static float SfxVol    { get => GetF("s_sfx",    0.85f); set => SetF("s_sfx",    Mathf.Clamp01(value)); }
        public static float MusicVol  { get => GetF("s_music",  0.65f); set => SetF("s_music",  Mathf.Clamp01(value)); }
        public static float UiVol     { get => GetF("s_ui",     0.85f); set => SetF("s_ui",     Mathf.Clamp01(value)); }
        public static float AmbVol    { get => GetF("s_amb",    0.55f); set => SetF("s_amb",    Mathf.Clamp01(value)); }
        public static float VoiceVol  { get => GetF("s_voice",  0.90f); set => SetF("s_voice",  Mathf.Clamp01(value)); }
        public static bool  Subtitles { get => GetB("s_subs",   true);  set => SetB("s_subs", value); }
        public static bool  Muted     { get => GetB("s_mute",   false); set { SetB("s_mute", value); ApplyAudio(); } }

        public static float EffectiveSfx   => Muted ? 0f : MasterVol * SfxVol;
        public static float EffectiveMusic => Muted ? 0f : MasterVol * MusicVol;
        public static float EffectiveUi    => Muted ? 0f : MasterVol * UiVol;
        public static float EffectiveAmb   => Muted ? 0f : MasterVol * AmbVol;
        public static float EffectiveVoice => Muted ? 0f : MasterVol * VoiceVol;

        // ---- Graphics Management ----
        // 0 = Auto, 1 = Low, 2 = Medium, 3 = High, 4 = Ultra
        public static int   Preset      { get => GetI("s_preset", 0); set { SetI("s_preset", Mathf.Clamp(value, 0, 4)); ApplyPreset(value); } }
        public static float PileDetail  { get => GetF("s_detail", Lite.On ? 0.85f : 1.0f); set => SetF("s_detail", Mathf.Clamp(value, 0.4f, 1.6f)); }
        public static int   Shadows     { get => GetI("s_shadow", Lite.On ? 1 : 2); set { SetI("s_shadow", Mathf.Clamp(value, 0, 2)); ApplyGraphics(); } }
        public static bool  Bloom       { get => GetB("s_bloom",  true);  set { SetB("s_bloom", value); ApplyGraphics(); } }
        public static bool  Ssao        { get => GetB("s_ssao",   false); set { SetB("s_ssao", value); ApplyGraphics(); } }
        // The web and phone renderers ship without the SSAO feature
        public static bool  SsaoSupported => !Lite.On && !Application.isMobilePlatform && Application.platform != RuntimePlatform.WebGLPlayer;
        public static float RenderScale { get => GetF("s_rscale", 1.0f);  set { SetF("s_rscale", Mathf.Clamp(value, 0.55f, 1.25f)); ApplyGraphics(); } }
        public static int   FpsCap      { get => GetI("s_fps",    Lite.On ? 60 : 120); set { SetI("s_fps", value); ApplyGraphics(); } }
        public static bool  VSync       { get => GetB("s_vsync",  true);  set { SetB("s_vsync", value); ApplyGraphics(); } }
        /// On high-refresh displays, drop to a steady half rate when frames keep missing the refresh (judder is worse
        /// than a locked lower rate), and retry the full rate now and then.
        public static bool  AdaptivePacing { get => GetB("s_pace", true); set { SetB("s_pace", value); ApplyGraphics(); } }
        public static float Fov         { get => GetF("s_fov",    76f);   set => SetF("s_fov", Mathf.Clamp(value, 60f, 105f)); }
        public static bool  HeadBob     { get => GetB("s_bob",    true);  set => SetB("s_bob", value); }
        public static float Shake       { get => GetF("s_shake",  0.80f); set => SetF("s_shake", Mathf.Clamp01(value)); }
        public static float UiScale     { get => GetF("s_ui_sc",  1.0f);  set => SetF("s_ui_sc", Mathf.Clamp(value, 0.8f, 1.3f)); }

        // ---- Controls ----
        public static float LookSens    { get => GetF("s_sens",   1.0f);  set => SetF("s_sens", Mathf.Clamp(value, 0.2f, 3.0f)); }
        public static bool  InvertY     { get => GetB("s_invy",   false); set => SetB("s_invy", value); }
        public static bool  Rumble      { get => GetB("s_rumble", true);  set => SetB("s_rumble", value); }

        public static readonly string[] PresetNames = { "Auto", "Low", "Medium", "High", "Ultra" };
        public static readonly string[] ShadowNames = { "Off", "Medium", "High" };

        static float GetF(string k, float d) => PlayerPrefs.GetFloat(k, d);
        static int   GetI(string k, int d)   => PlayerPrefs.GetInt(k, d);
        static bool  GetB(string k, bool d)  => PlayerPrefs.GetInt(k, d ? 1 : 0) == 1;
        static void  SetF(string k, float v) { PlayerPrefs.SetFloat(k, v); Changed?.Invoke(); }
        static void  SetI(string k, int v)   { PlayerPrefs.SetInt(k, v); Changed?.Invoke(); }
        static void  SetB(string k, bool v)  { PlayerPrefs.SetInt(k, v ? 1 : 0); Changed?.Invoke(); }

        public static void ApplyPreset(int p)
        {
            if (p == 0)      { PlayerPrefs.SetFloat("s_detail", Lite.On ? 0.85f : 1.00f); PlayerPrefs.SetInt("s_shadow", Lite.On ? 1 : 2); PlayerPrefs.SetInt("s_bloom", 1); PlayerPrefs.SetInt("s_ssao", 0); PlayerPrefs.SetFloat("s_rscale", 1.00f); }
            else if (p == 1) { PlayerPrefs.SetFloat("s_detail", 0.55f); PlayerPrefs.SetInt("s_shadow", 0); PlayerPrefs.SetInt("s_bloom", 0); PlayerPrefs.SetInt("s_ssao", 0); PlayerPrefs.SetFloat("s_rscale", 0.78f); }
            else if (p == 2) { PlayerPrefs.SetFloat("s_detail", 0.85f); PlayerPrefs.SetInt("s_shadow", 1); PlayerPrefs.SetInt("s_bloom", 1); PlayerPrefs.SetInt("s_ssao", 0); PlayerPrefs.SetFloat("s_rscale", 0.92f); }
            else if (p == 3) { PlayerPrefs.SetFloat("s_detail", 1.05f); PlayerPrefs.SetInt("s_shadow", 2); PlayerPrefs.SetInt("s_bloom", 1); PlayerPrefs.SetInt("s_ssao", 0); PlayerPrefs.SetFloat("s_rscale", 1.00f); }
            else if (p == 4) { PlayerPrefs.SetFloat("s_detail", 1.35f); PlayerPrefs.SetInt("s_shadow", 2); PlayerPrefs.SetInt("s_bloom", 1); PlayerPrefs.SetInt("s_ssao", 0); PlayerPrefs.SetFloat("s_rscale", 1.15f); }
            ApplyGraphics();
            Changed?.Invoke();
        }

        public static void ApplyAll()
        {
            Migrate();
            ApplyAudio();
            ApplyGraphics();
        }

        /// One-time settings fixes for older saves.
        static void Migrate()
        {
            int v = PlayerPrefs.GetInt("s_ver", 1);
            if (v < 2)
            {
                // Builds before v2 stripped the SSAO shaders, so "Ambient Occlusion" never actually rendered (it only
                // logged an error every frame). Ultra no longer turns it on: start it off so nothing visibly changes,
                // and the now-working toggle stays available in Video settings.
                PlayerPrefs.SetInt("s_ssao", 0);
                PlayerPrefs.SetInt("s_ver", 2);
                PlayerPrefs.Save();
            }
        }

        public static void ApplyAudio()
        {
            if (!In.Bot) AudioListener.volume = Muted ? 0f : 1f;
        }

        public static void ApplyGraphics()
        {
            if (!Application.isMobilePlatform && Application.platform != RuntimePlatform.WebGLPlayer)
            {
                QualitySettings.vSyncCount = VSync ? AutoQuality.PaceDiv : 0;
                Application.targetFrameRate = VSync ? -1 : FpsCap;
            }
            else if (Application.isMobilePlatform)
            {
                Application.targetFrameRate = Mathf.Clamp(FpsCap, 30, 120);
            }

            // Apply URP Bloom dynamically to scene Post-Process Volumes
            foreach (var vol in UnityEngine.Object.FindObjectsByType<Volume>(FindObjectsSortMode.None))
            {
                if (vol.profile && vol.profile.TryGet<Bloom>(out var bloom))
                {
                    bloom.active = Bloom;
                    bloom.highQualityFiltering.value = !Lite.On;
                }
            }

            // Toggle SSAO renderer feature dynamically when user changes Settings.Ssao
            bool ssao = Ssao && SsaoSupported;
            if (GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset urp)
            {
                urp.supportsCameraDepthTexture = ssao;
                var rdField = typeof(UniversalRenderPipelineAsset).GetField("m_RendererDataList", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                if (rdField?.GetValue(urp) is ScriptableRendererData[] list)
                {
                    foreach (var rd in list)
                        if (rd != null)
                            foreach (var feat in rd.rendererFeatures)
                                if (feat && feat.GetType().Name.Contains("AmbientOcclusion"))
                                    feat.SetActive(ssao);
                }
            }

            // Apply Main Light shadows
            var sun = RenderSettings.sun;
            if (sun)
            {
                sun.shadows = Shadows == 0 ? LightShadows.None : LightShadows.Soft;
                sun.shadowStrength = Shadows == 2 ? 0.82f : 0.60f;
                // High shadows get the 16-tap tent filter: the 4-tap default left 2-3 px stair-steps along every moving
                // shadow edge (drones, flying tokens) on the pile.
                var ld = sun.GetUniversalAdditionalLightData();
                if (ld) ld.softShadowQuality = Shadows == 2 && !Lite.On ? SoftShadowQuality.High : SoftShadowQuality.Low;
            }

            var aq = UnityEngine.Object.FindFirstObjectByType<AutoQuality>();
            if (aq) aq.Apply();
        }

        public static void ResetDefaults()
        {
            PlayerPrefs.DeleteAll();
            ApplyAll();
            Changed?.Invoke();
        }
    }
}
