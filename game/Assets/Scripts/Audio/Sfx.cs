using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace OBT
{
    /// Smoothly ramped looping sound handle (Magnet hum, Vortex turbine, Vault ambience).
    public class AudioHandle
    {
        public static readonly List<AudioHandle> All = new List<AudioHandle>();
        public AudioSource s;
        public float volume, pitch = 1f;
        public bool isAmbience;

        public void Set(float toVolume, float toPitch = 1f)
        {
            if (!s) return;
            float dt = Time.unscaledDeltaTime;
            volume = Mathf.Lerp(volume, toVolume, 1f - Mathf.Exp(-12f * dt));
            pitch = Mathf.Lerp(pitch, toPitch, 1f - Mathf.Exp(-8f * dt));
            s.volume = volume * (isAmbience ? Settings.EffectiveAmb : Settings.EffectiveSfx);
            s.pitch = pitch;
            if (s.volume > 0.002f && !s.isPlaying) s.Play();
            else if (s.volume <= 0.002f && s.isPlaying) s.Pause();
        }
    }

    /// Proper multi-bus Audio Manager (Master, SFX, UI, Music, Ambience, Mute) with variation pools & crossfaded arcade OST.
    public class Sfx : MonoBehaviour
    {
        static Sfx I;
        static readonly Dictionary<string, AudioClip[]> clips = new Dictionary<string, AudioClip[]>();
        static readonly Dictionary<string, float> lastPlayed = new Dictionary<string, float>();

        readonly AudioSource[] pool = new AudioSource[24];
        int next;
        AudioSource musicNow, musicPrev;
        AudioHandle ambLoop;
        string playingTrack = "";
        public static string Music = "";

        void Awake()
        {
            I = this;
            AudioHandle.All.Clear();
            Music = "menu";
            for (int i = 0; i < pool.Length; i++) pool[i] = MakeSource(false);
            musicNow = MakeSource(true);
            musicPrev = MakeSource(true);
            ambLoop = Loop("amb", true);
            gameObject.AddComponent<Vo>();
            if (Application.platform == RuntimePlatform.WebGLPlayer) Resources.LoadAll<AudioClip>("Audio");
        }

        AudioSource MakeSource(bool loop)
        {
            var s = gameObject.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.loop = loop;
            s.volume = 0f;
            return s;
        }

        static AudioClip[] Get(string name)
        {
            if (clips.TryGetValue(name, out var found)) return found;
            var list = new List<AudioClip>();
            var single = Resources.Load<AudioClip>("Audio/" + name);
            if (single) list.Add(single);
            for (int i = 1; i <= 6; i++)
            {
                var v = Resources.Load<AudioClip>($"Audio/{name}_{i}");
                if (!v) break;
                list.Add(v);
            }
            return clips[name] = list.ToArray();
        }

        public static void Play(string name, float volume = 1f, float vary = 0.05f, float pitch = 1f, bool ui = false)
        {
            if (Film.On) Film.Heard(name, volume, pitch);
            if (!I || In.Bot) return;
            var c = Get(name);
            if (c.Length == 0) return;
            float t = Time.unscaledTime;
            if (lastPlayed.TryGetValue(name, out var prev) && t - prev < 0.032f) return;
            lastPlayed[name] = t;
            var s = I.pool[I.next++ % I.pool.Length];
            s.clip = c[Random.Range(0, c.Length)];
            s.volume = volume * (ui ? Settings.EffectiveUi : Settings.EffectiveSfx);
            s.pitch = Mathf.Clamp(pitch * Random.Range(1f - vary, 1f + vary), 0.4f, 2.6f);
            s.Play();
        }

        public static void Ui(string name, float volume = 0.7f, float pitch = 1f) => Play(name, volume, 0.02f, pitch, true);

        public static AudioHandle Loop(string name, bool ambience = false)
        {
            var h = new AudioHandle { isAmbience = ambience };
            if (!I) return h;
            var c = Get(name);
            if (c.Length == 0) return h;
            AudioHandle.All.Add(h);
            h.s = I.MakeSource(true);
            h.s.clip = c[0];
            return h;
        }

        string ResolveTrack()
        {
            if (Music != "game") return Music;
            if (World.I && World.I.deepestFloor >= 3) return "deep";
            return "game";
        }

        void Update()
        {
            if (In.Bot) return;
            float dt = Time.unscaledDeltaTime;
            if (Time.timeScale == 0f)
                foreach (var h in AudioHandle.All)
                    if (!h.isAmbience) h.Set(0f, 1f);

            ambLoop?.Set(Music == "game" ? 0.85f : 0.15f, 1f);

            string want = ResolveTrack();
            if (want != playingTrack)
            {
                playingTrack = want;
                (musicNow, musicPrev) = (musicPrev, musicNow);
                musicNow.clip = string.IsNullOrEmpty(want) ? null : Resources.Load<AudioClip>("Audio/music_" + want);
                musicNow.volume = 0f;
                if (musicNow.clip) StartCoroutine(PlayWhenReady(musicNow, musicNow.clip));
                else musicNow.Stop();
            }

            // The music steps back while the Colossus talks
            float targetVol = Settings.EffectiveMusic * (1f - 0.55f * Vo.Duck);
            musicNow.volume = Mathf.MoveTowards(musicNow.volume, targetVol, dt * (musicNow.volume > targetVol ? 1.5f : 0.55f));
            musicPrev.volume = Mathf.MoveTowards(musicPrev.volume, 0f, dt * 0.75f);
            if (musicPrev.volume <= 0.001f && musicPrev.isPlaying)
            {
                musicPrev.Stop();
                musicPrev.clip = null;
            }
        }

        static IEnumerator PlayWhenReady(AudioSource s, AudioClip c)
        {
            if (c.loadState == AudioDataLoadState.Unloaded) c.LoadAudioData();
            for (float t = 0; t < 10f && s && s.clip == c; t += Time.unscaledDeltaTime)
            {
                if (c.loadState == AudioDataLoadState.Loaded) { s.Play(); yield break; }
                yield return null;
            }
        }
    }
}
