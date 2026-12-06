using UnityEngine;

namespace OBT
{
    /// Mobile & phone/tablet optimization profile (iOS + mobile WebGL, or desktop with `-obt-phone` flag).
    public static class Lite
    {
        public static readonly bool On = Application.isMobilePlatform || System.Array.IndexOf(Cli.Args, "-obt-phone") >= 0;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            if (!On) return;
            int level = System.Array.IndexOf(QualitySettings.names, "Phone");
            if (level >= 0) QualitySettings.SetQualityLevel(level, true);
            if (Application.platform == RuntimePlatform.WebGLPlayer) return;
            Application.targetFrameRate = 60;
            float a = Screen.width, b = Screen.height;
            Screen.autorotateToPortrait = Screen.autorotateToPortraitUpsideDown = Mathf.Max(a, b) < Mathf.Min(a, b) * 1.7f;
        }
    }
}
