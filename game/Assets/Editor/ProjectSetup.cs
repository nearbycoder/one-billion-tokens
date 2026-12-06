using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace OBT.EditorTools
{
    /// Configures Unity 6 URP 17.3 Forward+, 4-cascade soft shadows, SSAO, HDR 64-bit, New Input System,
    /// and 3 platform-optimized Quality Levels (Desktop, Web, Phone/iOS).
    public static class ProjectSetup
    {
        public const string RpPath = "Assets/Settings/OBT_URP.asset";
        public const string RendererPath = "Assets/Settings/OBT_Renderer.asset";

        public static void Identity()
        {
            PlayerSettings.companyName = "One Billion Tokens";
            PlayerSettings.productName = "One Billion Tokens";
            PlayerSettings.bundleVersion = "1.0";
            PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Standalone, "com.nearbycoder.onebilliontokens");
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.runInBackground = false;
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.SplashScreen.show = false;
            var icon = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIcon.png");
            if (icon) PlayerSettings.SetIcons(UnityEditor.Build.NamedBuildTarget.Unknown, new[] { icon }, IconKind.Any);
        }

        [MenuItem("One Billion Tokens/1. Set Up Project")]
        public static void Run()
        {
            Identity();

            var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
            if (!renderer)
            {
                renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                AssetDatabase.CreateAsset(renderer, RendererPath);
                ResourceReloader.TryReloadAllNullIn(renderer, UniversalRenderPipelineAsset.packagePath);
            }
            var so = new SerializedObject(renderer);
            SetEnum(so, "m_RenderingMode", (int)RenderingMode.ForwardPlus);
            SetEnum(so, "m_DepthPrimingMode", (int)DepthPrimingMode.Disabled);
            so.FindProperty("postProcessData").objectReferenceValue = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            so.ApplyModifiedPropertiesWithoutUndo();

            EnsureFeature<ScreenSpaceAmbientOcclusion>(renderer, f =>
            {
                var fo = new SerializedObject(f);
                var st = fo.FindProperty("m_Settings");
                SetF(st, "Intensity", 0.8f);
                SetF(st, "Radius", 0.35f);
                SetF(st, "DirectLightingStrength", 0.25f);
                SetF(st, "Falloff", 55f);
                SetI(st, "Source", 0);      // Depth-only: ZERO 220k-token DepthNormals double-render!
                SetI(st, "NormalSamples", 0);
                SetI(st, "Samples", 0);
                SetI(st, "BlurQuality", 0);
                SetB(st, "Downsample", true); // Half-res: 4x faster on Retina & iOS!
                // After-opaque: SSAO reads the depth copied after the opaque pass instead of forcing a depth prepass,
                // which re-drew the whole ~11M-triangle token pile every frame
                SetB(st, "AfterOpaque", true);
                SetI(st, "AOMethod", 1);      // Interleaved gradient: stable per pixel. Blue noise re-rolls every frame and
                                              // crawls without TAA.
                fo.ApplyModifiedPropertiesWithoutUndo();
                // Active in the asset so a player build keeps the SSAO shaders and resources; Settings.ApplyGraphics
                // switches it off at startup unless the player turns Ambient Occlusion on.
                f.SetActive(true);
            });

            var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(RpPath);
            if (!rp)
            {
                rp = UniversalRenderPipelineAsset.Create(renderer);
                AssetDatabase.CreateAsset(rp, RpPath);
            }
            rp.supportsHDR = true;
            rp.hdrColorBufferPrecision = HDRColorBufferPrecision._32Bits; // R11G11B10F: 2x faster Apple Silicon/iOS bandwidth!
            // 4x MSAA: the coin pile, cage bars and light curtains are thin, high-contrast geometry that crawls with
            // post-process AA alone. Apple GPUs resolve MSAA on tile, so the cost stays small.
            rp.msaaSampleCount = 4;
            rp.renderScale = 1f;
            // When the 3D buffer is below native (Retina fullscreen, Auto quality steps) upscale with FSR 1 instead of
            // a plain bilinear stretch, with light sharpening so it doesn't add shimmer.
            rp.upscalingFilter = UpscalingFilterSelection.FSR;
            rp.fsrOverrideSharpness = true;
            rp.fsrSharpness = 0.35f;
            rp.shadowDistance = 42f;
            rp.shadowCascadeCount = 2;
            rp.cascade2Split = 0.28f;
            rp.mainLightShadowmapResolution = 2048;
            rp.additionalLightsShadowmapResolution = 512;
            rp.maxAdditionalLightsCount = 8;
            rp.supportsCameraDepthTexture = false;
            rp.supportsCameraOpaqueTexture = false;
            rp.useSRPBatcher = true;
            rp.gpuResidentDrawerMode = GPUResidentDrawerMode.Disabled;

            var rpo = new SerializedObject(rp);
            SetP(rpo, "m_SoftShadowsSupported", true);
            SetP(rpo, "m_AdditionalLightShadowsSupported", false);
            SetP(rpo, "m_ReflectionProbeBlending", false);
            SetP(rpo, "m_ReflectionProbeBoxProjection", true);
            var q = rpo.FindProperty("m_SoftShadowQuality");
            if (q != null) q.intValue = 1;
            rpo.ApplyModifiedPropertiesWithoutUndo();

            GraphicsSettings.defaultRenderPipeline = rp;
            var web = MakeWebRp();
            var phone = MakePhoneRp(web);
            ConfigureQualityLevels(rp, web, phone);

            // Switch to New Input System (supports KBM, Xbox/PlayStation controllers, and iOS Touch!)
            var ps = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            var ih = ps.FindProperty("activeInputHandler");
            if (ih != null) { ih.intValue = 1; ps.ApplyModifiedPropertiesWithoutUndo(); }

            EditorSettings.serializationMode = SerializationMode.ForceText;
            AssetDatabase.SaveAssets();
            Debug.Log("OBT ProjectSetup complete!");
        }

        static UniversalRenderPipelineAsset MakeWebRp()
        {
            const string rPath = "Assets/Settings/Web_Renderer.asset", pPath = "Assets/Settings/Web_URP.asset";
            AssetDatabase.DeleteAsset(rPath);
            AssetDatabase.DeleteAsset(pPath);
            AssetDatabase.SaveAssets();
            AssetDatabase.CopyAsset(RendererPath, rPath);
            AssetDatabase.CopyAsset(RpPath, pPath);
            var r = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(rPath);
            foreach (var f in r.rendererFeatures) f.SetActive(false);
            EditorUtility.SetDirty(r);

            var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pPath);
            rp.hdrColorBufferPrecision = HDRColorBufferPrecision._32Bits;
            rp.msaaSampleCount = 1; // WebGL keeps FXAA (set on the camera at runtime) to protect fill rate
            rp.upscalingFilter = UpscalingFilterSelection.Auto;
            rp.shadowDistance = 38f;
            rp.shadowCascadeCount = 2;
            rp.cascade2Split = 0.28f;
            rp.mainLightShadowmapResolution = 2048;
            rp.supportsCameraOpaqueTexture = false;
            var so = new SerializedObject(rp);
            so.FindProperty("m_RendererDataList").GetArrayElementAtIndex(0).objectReferenceValue = r;
            SetP(so, "m_AdditionalLightShadowsSupported", false);
            var q = so.FindProperty("m_SoftShadowQuality");
            if (q != null) q.intValue = 1;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(rp);
            return rp;
        }

        static UniversalRenderPipelineAsset MakePhoneRp(UniversalRenderPipelineAsset web)
        {
            const string pPath = "Assets/Settings/Phone_URP.asset";
            AssetDatabase.DeleteAsset(pPath);
            AssetDatabase.CopyAsset(AssetDatabase.GetAssetPath(web), pPath);
            var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pPath);
            rp.msaaSampleCount = 4;
            rp.shadowDistance = 26f;
            rp.shadowCascadeCount = 1;
            rp.mainLightShadowmapResolution = 2048;
            rp.supportsCameraDepthTexture = false;
            var so = new SerializedObject(rp);
            SetP(so, "m_ReflectionProbeBlending", false);
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(rp);
            return rp;
        }

        static void ConfigureQualityLevels(params RenderPipelineAsset[] rps)
        {
            string[] names = { "Desktop", "Web", "Phone" };
            string[][] skip = { new[] { "WebGL", "Android", "iPhone" }, new[] { "Standalone", "Android", "iPhone" }, new[] { "Standalone" } };
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset")[0]);
            var list = so.FindProperty("m_QualitySettings");
            list.arraySize = names.Length;
            for (int i = 0; i < names.Length; i++)
            {
                var l = list.GetArrayElementAtIndex(i);
                l.FindPropertyRelative("name").stringValue = names[i];
                l.FindPropertyRelative("customRenderPipeline").objectReferenceValue = rps[i];
                l.FindPropertyRelative("vSyncCount").intValue = 1;
                l.FindPropertyRelative("realtimeReflectionProbes").boolValue = true;
                l.FindPropertyRelative("globalTextureMipmapLimit").intValue = 0;
                l.FindPropertyRelative("skinWeights").intValue = i == 2 ? 2 : 4;
                l.FindPropertyRelative("shadows").intValue = 2;
                l.FindPropertyRelative("lodBias").floatValue = i == 0 ? 2f : 1.25f;
                l.FindPropertyRelative("anisotropicTextures").intValue = i == 0 ? 2 : 1;
                var not = l.FindPropertyRelative("excludedTargetPlatforms");
                not.arraySize = skip[i].Length;
                for (int k = 0; k < skip[i].Length; k++) not.GetArrayElementAtIndex(k).stringValue = skip[i][k];
            }
            so.FindProperty("m_CurrentQuality").intValue = 0;
            var per = so.FindProperty("m_PerPlatformDefaultQuality");
            for (int i = 0; i < per.arraySize; i++)
            {
                var e = per.GetArrayElementAtIndex(i);
                string n = e.FindPropertyRelative("first").stringValue;
                e.FindPropertyRelative("second").intValue = n == "WebGL" ? 1 : (n == "Android" || n == "iPhone") ? 2 : 0;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        static void EnsureFeature<T>(UniversalRendererData data, System.Action<T> cfg) where T : ScriptableRendererFeature
        {
            T f = null;
            foreach (var x in data.rendererFeatures) if (x is T t) f = t;
            if (!f)
            {
                f = ScriptableObject.CreateInstance<T>();
                f.name = typeof(T).Name;
                AssetDatabase.AddObjectToAsset(f, data);
                AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f, out _, out long id);
                var so = new SerializedObject(data);
                var arr = so.FindProperty("m_RendererFeatures");
                arr.arraySize++;
                arr.GetArrayElementAtIndex(arr.arraySize - 1).objectReferenceValue = f;
                var map = so.FindProperty("m_RendererFeatureMap");
                map.arraySize++;
                map.GetArrayElementAtIndex(map.arraySize - 1).longValue = id;
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            cfg(f);
            EditorUtility.SetDirty(f);
            EditorUtility.SetDirty(data);
            data.SetDirty();
        }

        static void SetF(SerializedProperty p, string n, float v) { var x = p?.FindPropertyRelative(n); if (x != null) x.floatValue = v; }
        static void SetI(SerializedProperty p, string n, int v) { var x = p?.FindPropertyRelative(n); if (x != null) x.intValue = v; }
        static void SetB(SerializedProperty p, string n, bool v) { var x = p?.FindPropertyRelative(n); if (x != null) x.boolValue = v; }
        static void SetP(SerializedObject s, string n, bool v) { var x = s.FindProperty(n); if (x != null) x.boolValue = v; }
        static void SetEnum(SerializedObject s, string n, int v) { var x = s.FindProperty(n); if (x != null) x.enumValueIndex = v; }
    }
}
