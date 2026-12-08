using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace OBT.EditorTools
{
    /// Multi-platform build commands for macOS, Windows, Linux, WebGL (GitHub Pages), Android (APK) and iOS (iPhone & iPad).
    /// CLI: Unity -batchmode -quit -projectPath game -executeMethod OBT.EditorTools.Builder.Mac
    public static class Builder
    {
        const string Scene = "Assets/Scenes/Game.unity";

        public static void CliMac()
        {
            SceneBuilder.BuildGame();
            Mac();
        }

        [MenuItem("One Billion Tokens/Build/macOS")]
        public static void Mac() => Build(BuildTarget.StandaloneOSX, "OneBillionTokens.app");

        [MenuItem("One Billion Tokens/Build/Windows (x64)")]
        public static void Windows() => Build(BuildTarget.StandaloneWindows64, "Windows/OneBillionTokens.exe");

        [MenuItem("One Billion Tokens/Build/Linux (x64)")]
        public static void Linux() => Build(BuildTarget.StandaloneLinux64, "Linux/OneBillionTokens.x86_64");

        [MenuItem("One Billion Tokens/Build/WebGL (GitHub Pages)")]
        public static void Web()
        {
            PlayerSettings.WebGL.template = "PROJECT:OneBillionTokens";
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
            PlayerSettings.WebGL.decompressionFallback = true; // GitHub Pages static hosting friendly!
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.dataCaching = true;
            PlayerSettings.WebGL.initialMemorySize = 256;
            PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance;
            Build(BuildTarget.WebGL, "Web");
        }

        /// Makes Android/OneBillionTokens-Android.apk for sideloading. Signed with OBT_KEYSTORE (alias OBT_KEY_ALIAS or
        /// "onebilliontokens") when set, otherwise with the debug key. Its password is read from the file named by
        /// OBT_KEYSTORE_PASS_FILE: Unity prints every environment variable to the log when Gradle fails. Phones only
        /// install an update signed with the same key, so keep the release keystore safe. OBT_BUILD is the version
        /// code; raise it for every new APK.
        [MenuItem("One Billion Tokens/Build/Android (APK)")]
        public static void Android()
        {
            var android = NamedBuildTarget.Android;
            PlayerSettings.SetApplicationIdentifier(android, "com.nearbycoder.onebilliontokens");
            PlayerSettings.SetScriptingBackend(android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.bundleVersionCode =
                int.TryParse(Environment.GetEnvironmentVariable("OBT_BUILD"), out int code) ? code : 1;
            EditorUserBuildSettings.buildAppBundle = false;
            EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
            // Fills the whole screen, camera hole and all: Unity only hides the status bar when the game draws there.
            // The HUD and menus keep to Screen.safeArea (UI/SafeArea.cs).
            PlayerSettings.Android.renderOutsideSafeArea = true;
            // With predictive back on, Android keeps the Back button from the game. Off, it arrives as Escape and pauses.
            PlayerSettings.Android.predictiveBackSupport = false;
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;

            // Made by art/android/icons.py. The launcher crops the two-layer icon to the phone's own shape.
            Texture2D Art(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{n}.png");
            Texture2D back = Art("Android/IconBack"), fore = Art("Android/IconFore"), round = Art("Android/IconRound"),
                      legacy = Art("AppIcon");
            foreach (var kind in PlayerSettings.GetSupportedIconKinds(android))
            {
                var icons = PlayerSettings.GetPlatformIcons(android, kind);
                foreach (var icon in icons)
                    if (icon.maxLayerCount > 1) icon.SetTextures(back, fore);
                    else icon.SetTextures(kind.ToString().Contains("Round") ? round : legacy);
                PlayerSettings.SetPlatformIcons(android, kind, icons);
            }

            string keystore = Environment.GetEnvironmentVariable("OBT_KEYSTORE");
            bool signed = !string.IsNullOrEmpty(keystore);
            PlayerSettings.Android.useCustomKeystore = signed;
            if (signed)
            {
                string passFile = Environment.GetEnvironmentVariable("OBT_KEYSTORE_PASS_FILE");
                if (string.IsNullOrEmpty(passFile) || !File.Exists(passFile))
                    throw new InvalidOperationException("Set OBT_KEYSTORE_PASS_FILE to the file that holds the keystore password.");
                PlayerSettings.Android.keystoreName = keystore;
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass = File.ReadAllText(passFile).Trim();
                PlayerSettings.Android.keyaliasName = Environment.GetEnvironmentVariable("OBT_KEY_ALIAS") ?? "onebilliontokens";
            }
            else Debug.LogWarning("OBT Android: no OBT_KEYSTORE, so the APK is signed with the debug key");
            bool ok;
            try
            {
                ok = Build(BuildTarget.Android, "Android/OneBillionTokens-Android.apk", exitOnFail: false);
            }
            finally
            {
                // The keystore's path is personal: don't leave it in the project settings.
                PlayerSettings.Android.useCustomKeystore = false;
                PlayerSettings.Android.keystoreName = PlayerSettings.Android.keyaliasName = "";
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass = "";
                AssetDatabase.SaveAssets();
                // Unity writes the password into the Gradle project it generates under Library. Delete the file rather
                // than blank the password: the next build sees it missing and writes it again.
                string gradle = Path.GetFullPath(Path.Combine(Application.dataPath, "../Library/Bee/Android/Prj/IL2CPP/Gradle/launcher/build.gradle"));
                if (File.Exists(gradle)) File.Delete(gradle);
            }
            if (!ok && Application.isBatchMode) EditorApplication.Exit(3);
        }

        [MenuItem("One Billion Tokens/Build/iOS (iPhone & iPad)")]
        public static void Ios()
        {
            bool sim = Environment.GetEnvironmentVariable("OBT_SIM") == "1";
            var ios = NamedBuildTarget.iOS;
            PlayerSettings.SetApplicationIdentifier(ios, "com.nearbycoder.onebilliontokens");
            PlayerSettings.SetScriptingBackend(ios, ScriptingImplementation.IL2CPP);
            PlayerSettings.iOS.sdkVersion = sim ? iOSSdkVersion.SimulatorSDK : iOSSdkVersion.DeviceSDK;
            PlayerSettings.iOS.simulatorSdkArchitecture = AppleMobileArchitectureSimulator.ARM64;
            PlayerSettings.iOS.targetDevice = iOSTargetDevice.iPhoneAndiPad;
            PlayerSettings.iOS.appleDeveloperTeamID = Environment.GetEnvironmentVariable("OBT_TEAM") ?? "";
            PlayerSettings.iOS.appleEnableAutomaticSigning = true;
            PlayerSettings.iOS.buildNumber = Environment.GetEnvironmentVariable("OBT_BUILD") ?? "1";

            var sq = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconSquare.png");
            if (sq)
            {
                foreach (var kind in PlayerSettings.GetSupportedIconKinds(ios))
                {
                    var icons = PlayerSettings.GetPlatformIcons(ios, kind);
                    foreach (var ic in icons) ic.SetTextures(sq);
                    PlayerSettings.SetPlatformIcons(ios, kind, icons);
                }
            }

            PlayerSettings.iOS.requiresFullScreen = false;
            PlayerSettings.iOS.deferSystemGesturesMode = UnityEngine.iOS.SystemGestureDeferMode.All;
            PlayerSettings.iOS.hideHomeButton = true;
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;

            var ps = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            var therm = ps.FindProperty("adjustIOSFPSUsingThermalState");
            if (therm != null) { therm.boolValue = false; ps.ApplyModifiedPropertiesWithoutUndo(); }

            Build(BuildTarget.iOS, sim ? "iOS-Simulator" : "iOS");
        }

#if UNITY_IOS
        [UnityEditor.Callbacks.PostProcessBuild]
        public static void OnIosPostProcess(BuildTarget target, string path)
        {
            if (target != BuildTarget.iOS) return;
            string plistPath = Path.Combine(path, "Info.plist");
            var plist = new UnityEditor.iOS.Xcode.PlistDocument();
            plist.ReadFromFile(plistPath);
            var r = plist.root;
            r.SetBoolean("ITSAppUsesNonExemptEncryption", false);
            r.SetBoolean("GCSupportsControllerUserInteraction", true);
            r.CreateArray("GCSupportedGameControllers").AddDict().SetString("ProfileName", "ExtendedGamepad");
            r.SetString("LSApplicationCategoryType", "public.app-category.games");
            var phone = r.CreateArray("UISupportedInterfaceOrientations");
            var pad = r.CreateArray("UISupportedInterfaceOrientations~ipad");
            foreach (string o in new[] { "LandscapeLeft", "LandscapeRight", "Portrait", "PortraitUpsideDown" })
            {
                if (o[0] == 'L') phone.AddString("UIInterfaceOrientation" + o);
                pad.AddString("UIInterfaceOrientation" + o);
            }
            plist.WriteToFile(plistPath);
        }
#endif

        static bool Build(BuildTarget target, string relOut, bool exitOnFail = true)
        {
            ProjectSetup.Identity();
            AlwaysInclude(
                "OBT/Prop", "OBT/Token", "OBT/PileUnder", "OBT/Glass", "OBT/Beam", "OBT/Holo", "OBT/Particle", "OBT/WorldText",
                "Hidden/OBT/Over", "Hidden/OBT/PilePose",
                "Hidden/Universal Render Pipeline/BokehDepthOfField",
                "Hidden/Universal Render Pipeline/GaussianDepthOfField"
            );

            var group = BuildPipeline.GetBuildTargetGroup(target);
            if (group == BuildTargetGroup.Standalone)
                PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);

            typeof(PlayerSettings)
                .GetMethod("SetBatchingForPlatform", BindingFlags.Static | BindingFlags.NonPublic)
                ?.Invoke(null, new object[] { target, 0, 0 });
            AssetDatabase.SaveAssets();

            string outPath = Path.Combine(
                Environment.GetEnvironmentVariable("OBT_OUT") ?? Path.GetFullPath(Path.Combine(Application.dataPath, "../../Builds")),
                relOut);
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));

            var rep = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { Scene },
                locationPathName = outPath,
                target = target,
                targetGroup = group
            });
            Debug.Log($"OBT BUILD {target}: {rep.summary.result} ({rep.summary.totalSize / 1000000}MB, errors={rep.summary.totalErrors}, time={rep.summary.totalTime})");
            bool ok = rep.summary.result == BuildResult.Succeeded;
            if (!ok && exitOnFail && Application.isBatchMode) EditorApplication.Exit(3);
            return ok;
        }

        static void AlwaysInclude(params string[] names)
        {
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
            var list = so.FindProperty("m_AlwaysIncludedShaders");
            foreach (var sh in names.Select(Shader.Find).Where(s => s))
            {
                if (Enumerable.Range(0, list.arraySize).Any(i => list.GetArrayElementAtIndex(i).objectReferenceValue == sh))
                    continue;
                list.InsertArrayElementAtIndex(list.arraySize);
                list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = sh;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
