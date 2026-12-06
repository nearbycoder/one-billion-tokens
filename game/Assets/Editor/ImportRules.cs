using UnityEditor;
using UnityEngine;

namespace OBT.EditorTools
{
    /// Automatic Unity asset import settings for crisp UI sprites, normal maps, token relief atlas, and cross-platform audio.
    public class ImportRules : AssetPostprocessor
    {
        public override uint GetVersion() => 4;

        void OnPreprocessTexture()
        {
            var t = (TextureImporter)assetImporter;
            string p = assetPath.Replace('\\', '/');
            // The arcade-hall panorama wraps a 140 m cylinder: keep its full 4096 px width
            if (p.EndsWith("GiantArcadePano.png")) t.maxTextureSize = 4096;
            // Service Deck mural: one image spans 8 m of wall, seen up close and at grazing angles along the deck
            if (p.EndsWith("ArcadeWall.png"))
            {
                t.maxTextureSize = 4096;
                t.anisoLevel = 8;
                foreach (var plat in new[] { "WebGL", "iPhone" })
                {
                    var ps = t.GetPlatformTextureSettings(plat);
                    ps.overridden = true;
                    ps.maxTextureSize = 2048;
                    t.SetPlatformTextureSettings(ps);
                }
            }

            if (p.Contains("Resources/Icons/") || p.Contains("Resources/UI/") || p.Contains("Assets/UI/Buttons.png"))
            {
                t.textureType = TextureImporterType.GUI;
                t.alphaIsTransparency = true;
                t.mipmapEnabled = true;
                t.wrapMode = TextureWrapMode.Clamp;
                t.npotScale = TextureImporterNPOTScale.None;
                t.textureCompression = p.Contains("Icons/") ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Uncompressed;
                t.maxTextureSize = 2048;
                return;
            }

            if (p.EndsWith("Bump.png") || p.EndsWith("Normal.png"))
            {
                t.textureType = TextureImporterType.NormalMap;
                t.wrapMode = p.Contains("TokenNormal") ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
                t.sRGBTexture = false;
                t.maxTextureSize = 1024;
                return;
            }

            if (p.Contains("TokenFace.png") || p.Contains("Grunge.png"))
            {
                t.textureType = TextureImporterType.Default;
                t.sRGBTexture = false;
                t.wrapMode = p.Contains("Grunge") ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
                t.maxTextureSize = 1024;
                t.textureCompression = TextureImporterCompression.CompressedHQ;
            }
        }

        void OnPreprocessAudio()
        {
            var a = (AudioImporter)assetImporter;
            // Music, the ambience bed and voice lines are long: streamed on desktop, kept compressed on the web
            bool music = assetPath.Contains("music_") || assetPath.Contains("/vo_") || assetPath.EndsWith("/amb.ogg");
            var s = a.defaultSampleSettings;
            s.loadType = music ? AudioClipLoadType.Streaming : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = music ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            s.quality = music ? 0.65f : 0.75f;
            if (context.selectedBuildTarget == BuildTarget.WebGL)
            {
                s.loadType = music ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                s.compressionFormat = AudioCompressionFormat.AAC;
                s.preloadAudioData = !music;
                s.quality = music ? 0.30f : 0.15f;
            }
            a.defaultSampleSettings = s;
        }
    }
}
