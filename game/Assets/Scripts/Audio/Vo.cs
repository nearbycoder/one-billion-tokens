using System;
using System.Collections.Generic;
using UnityEngine;

namespace OBT
{
    /// Voice lines: plays one line at a time from a short queue, shows its subtitle, and ducks the music under it.
    /// The lines and their subtitles come from Resources/Audio/vo_lines.txt ("id|speaker|subtitle"), written by
    /// art/audio/eleven.py next to the vo_<id> clips. Story decides what gets said and when.
    public class Vo : MonoBehaviour
    {
        static Vo I;
        public static event Action<string, string, float> Line; // speaker, subtitle, seconds (null speaker = clear)
        /// 0..1, how far the music is pulled down right now.
        public static float Duck { get; private set; }
        public static bool Busy => I && (I.src.isPlaying || I.queue.Count > 0 || I.gap > 0f || I.paused || I.pending);

        static readonly Dictionary<string, (string speaker, string sub)> lines = new Dictionary<string, (string, string)>();
        readonly Queue<string> queue = new Queue<string>();
        AudioSource src;
        float gap;
        bool paused;

        void Awake()
        {
            I = this;
            src = gameObject.AddComponent<AudioSource>();
            src.playOnAwake = false;
            src.loop = false;
            Load();
        }

        static void Load()
        {
            if (lines.Count > 0) return;
            var t = Resources.Load<TextAsset>("Audio/vo_lines");
            if (!t) return;
            foreach (var row in t.text.Split('\n'))
            {
                var c = row.Trim().Split('|');
                if (c.Length >= 3) lines[c[0]] = (c[1], c[2]);
            }
        }

        public static bool Has(string id) => lines.ContainsKey(id);

        /// Queues a line. `cut` drops whatever is playing or waiting first (for the big story moments).
        public static bool Say(string id, bool cut = false)
        {
            if (!I || In.Bot || !Has(id)) return false;
            if (cut)
            {
                I.queue.Clear();
                I.src.Stop();
                I.pending = null;
                I.gap = 0f;
            }
            if (I.queue.Count >= 4) return false;
            I.queue.Enqueue(id);
            return true;
        }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            bool frozen = Time.timeScale == 0f;
            if (frozen && src.isPlaying) { src.Pause(); paused = true; Line?.Invoke(null, null, 0f); }
            else if (!frozen && paused) { src.UnPause(); paused = false; Show(); }

            src.volume = Settings.EffectiveVoice;
            bool talking = src.isPlaying || paused;
            Duck = Mathf.MoveTowards(Duck, talking ? 1f : 0f, dt * (talking ? 4f : 1.2f));

            if (talking || frozen) return;
            if (pending)
            {
                // Web builds load long clips on demand; start the line once its audio is in
                if (pending.loadState == AudioDataLoadState.Loading || pending.loadState == AudioDataLoadState.Unloaded) return;
                Begin(pending);
                return;
            }
            if (gap > 0f) { gap -= dt; return; }
            if (current != null) { current = null; Line?.Invoke(null, null, 0f); }
            if (queue.Count == 0) return;

            string id = queue.Dequeue();
            var clip = Resources.Load<AudioClip>("Audio/vo_" + id);
            if (!clip) return;
            current = id;
            if (clip.loadState != AudioDataLoadState.Loaded)
            {
                if (clip.loadState == AudioDataLoadState.Unloaded) clip.LoadAudioData();
                pending = clip;
                return;
            }
            Begin(clip);
        }

        string current;
        AudioClip pending;

        void Begin(AudioClip clip)
        {
            pending = null;
            src.clip = clip;
            src.Play();
            gap = 0.45f;
            Show();
        }

        void Show()
        {
            if (current == null || !lines.TryGetValue(current, out var l)) return;
            float left = src.clip ? Mathf.Max(0.5f, src.clip.length - src.time) : 3f;
            Line?.Invoke(l.speaker, l.sub, left);
        }
    }
}
