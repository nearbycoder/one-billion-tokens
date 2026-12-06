using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace OBT
{
    public struct CarryLoad
    {
        public long count;
        public double value;
        public int tier;
        public bool jackpot;

        public void Add(Haul h)
        {
            count += h.count;
            value += h.value;
            if (h.count > 0)
            {
                tier = Math.Max(tier, h.tier);
                if (h.jackpot) jackpot = true;
            }
        }

        public CarryLoad Take(long n)
        {
            n = Math.Min(n, count);
            var r = new CarryLoad
            {
                count = n,
                value = count > 0 ? value * ((double)n / count) : 0,
                tier = tier,
                jackpot = jackpot
            };
            count -= n;
            value -= r.value;
            if (count == 0) { value = 0; jackpot = false; tier = 0; }
            return r;
        }
    }

    public class ActiveBoost
    {
        public string id, name, icon;
        public float mult, left, dur;
    }

    /// Central game state, carried token load, Arcade Flow meter, Auto-Pump banking, boosts, governor & saves.
    [DefaultExecutionOrder(-100)]
    public class Game : MonoBehaviour
    {
        public static Game I { get; private set; }
        [NonSerialized] public GameState S;

        public CarryLoad bag;
        public readonly List<ActiveBoost> boosts = new List<ActiveBoost>();
        public float flow;       // 0 .. St.F(Stat.FlowCap)
        public float flowIdle;
        public float pumpTimer;
        public bool playing, cleared;
        public int taskIdx;

        // Live telemetry for HUD & Bot
        public double recentRate, slowRate, recentTokensPerSec;
        double rateAcc, tokAcc;
        float rateT, saveT, govT, achT;

        public static event Action<string, string, string> Toast; // icon, title, desc
        public static event Action<string, string> Banner;
        public static event Action<long, double, bool, Vector3> BankedEvt; // tokens, credits, crit, worldPos
        public static event Action<long> ScoopedEvt; // live floating +tokens pop feedback
        public static event Action<int> LevelUp;
        public static event Action<Achievement> Unlocked;
        public static event Action Changed;
        public static event Action<string, float> PopText; // center arcade callout e.g. "PERFECT GRIP +25!"
        public static event Action<bool> Started; // a run began (true = continued from a save)

        public StatSheet St => S.stats;

        public static string TestDir;
        public static string Dir => TestDir ?? Application.persistentDataPath;
        public static string SaveFile => Path.Combine(Dir, "tokensave.json");
        static string PileFile => Path.Combine(Dir, "tokenpile.bin");
        public static bool HasSave => File.Exists(SaveFile);
        public static bool NoSave;

        void Awake()
        {
            I = this;
            Balance.Load();
            S = new GameState();
            S.Recalc();
            Settings.ApplyAll();
            gameObject.AddComponent<Story>();
        }

        public static void Notify(string icon, string title, string desc) => Toast?.Invoke(icon, title, desc);
        public static void Big(string title, string desc) => Banner?.Invoke(title, desc);
        public static void Callout(string text, float dur = 1.4f) => PopText?.Invoke(text, dur);
        public static void Dirty() => Changed?.Invoke();

        // ---- Derived Multipliers ----
        public float BoostMult(string id)
        {
            float m = 1f;
            foreach (var b in boosts)
                if (b.id == id || b.id == "fever") m *= b.mult;
            return m;
        }

        public float CollectSpeedMult => (1f + flow) * BoostMult("speed");
        public float PayoutBoostMult => BoostMult("payout");
        public long BagCap => Math.Max(20L, (long)Math.Floor(St[Stat.BagCap] * BoostMult("bag")));
        public long BagRoom => Math.Max(0L, BagCap - bag.count);
        public bool BagFull => BagRoom <= 0;

        public void AddFlow(float amt)
        {
            float cap = St.F(Stat.FlowCap);
            float prev = flow;
            flow = Mathf.Min(cap, flow + amt);
            flowIdle = 0f;
            if (flow >= 1.0f) S.Max("max_flow", 1);
            if (prev < cap * 0.85f && flow >= cap * 0.85f) Sfx.Play("flow_up", 0.55f);
        }

        public void AddBoost(string id, string name, string icon, float baseMult, float durScale = 1f)
        {
            float pw = St.F(Stat.BoostPower);
            float m = 1f + (baseMult - 1f) * pw;
            float d = St.F(Stat.BoostTime) * durScale;
            var b = boosts.Find(x => x.id == id);
            if (b == null) { b = new ActiveBoost { id = id }; boosts.Add(b); }
            b.name = name;
            b.icon = icon;
            b.mult = Mathf.Max(b.mult, m);
            b.left = b.dur = Mathf.Max(b.left * 0.4f, 0f) + d;
            S.Inc("boosts");
            Sfx.Play("boost", 0.75f);
            Notify(icon, name, $"x{m:0.0} boost active for {Mathf.RoundToInt(b.left)}s!");
            Dirty();
        }

        /// Called whenever the player physically collects a Haul into their bag.
        public void Collect(Haul h, bool flowGain = true)
        {
            if (h.count <= 0) return;
            bag.Add(h);
            S.collected += h.count;
            tokAcc += h.count;
            ScoopedEvt?.Invoke(h.count);
            if (flowGain) AddFlow(Mathf.Clamp(0.035f + Mathf.Log10(h.count + 1) * 0.015f, 0.02f, 0.14f));
            // Linear, frame-rate-independent XP slice on scoop!
            int lv = S.AddXp(h.value * 0.25);
            if (lv > 0) OnLevelUp(lv);
            Dirty();
        }

        /// Banks `load` tokens (either from Player bag, Auto-Pump, Wall Chutes, Conveyors, or Sweeper Bots!).
        public double Bank(CarryLoad load, Vector3 worldPos, bool allowCrit = true, bool silent = false)
        {
            if (load.count <= 0) return 0;
            bool crit = allowCrit && UnityEngine.Random.value < St.F(Stat.CritChance);
            double mult = St[Stat.PayoutMult] * PayoutBoostMult * S.gov * (crit ? St[Stat.CritMult] : 1.0);
            double paid = Math.Max(1.0, Math.Round(load.value * mult));

            S.banked += load.count;
            S.credits += paid;
            S.earned += paid;
            S.Max("peak_credits", S.credits);
            if (crit) S.Inc("crits");

            rateAcc += paid;
            // Strictly linear XP on raw token value -> 100% invariant to FPS or deposit chunking!
            int lv = S.AddXp(load.value);
            if (lv > 0) OnLevelUp(lv);

            if (!silent) BankedEvt?.Invoke(load.count, paid, crit, worldPos);

            // Check vault completion!
            if (!cleared && (S.banked >= VaultLayout.TotalTokens || (Pile.I && Pile.I.Remaining <= 0 && bag.count <= 0)))
            {
                S.banked = VaultLayout.TotalTokens;
                cleared = true;
                if (S.played < 180 * 60) S.Max("speedrun", 1);
                if (Record.Best <= 0 || S.played < Record.Best) Record.Best = (float)S.played;
                Big("1 BILLION TOKENS CLEARED!", $"You emptied the entire Coin-Pusher Colossus in {Num.Time(S.played, true)}!");
                Sfx.Play("mastery", 1f);
                Sfx.Music = "end";
                Story.Payout();
                Save();
                if (!In.Bot) Ui.I?.Open("victory");
            }
            Dirty();
            return paid;
        }

        void OnLevelUp(int gained)
        {
            Sfx.Play("levelup", 0.72f);
            LevelUp?.Invoke(S.level);
            string tag = gained > 1 ? $"Proficiency Level {S.level} (+{gained} Lvls!)" : $"Proficiency Level {S.level}!";
            Notify("sparkle", tag, $"You now have {S.points} Proficiency {(S.points == 1 ? "Point" : "Points")} to spend.");
        }

        public void Begin(bool loadSave)
        {
            boosts.Clear();
            bag = default;
            flow = 0f;
            flowIdle = 0f;
            pumpTimer = 0f;
            cleared = false;
            taskIdx = 0;
            bool resumed = loadSave && HasSave;

            if (resumed)
            {
                Load();
            }
            else
            {
                S = new GameState();
                S.Recalc();
                if (Pile.I) Pile.I.Fill(VaultLayout.TotalTokens);
            }

            playing = true;
            Sfx.Music = "game";
            World.I?.ResetSession(loadSave);
            Player.I?.Teleport(VaultLayout.SpawnPos);
            if (Player.I) { Player.I.yaw = 0f; Player.I.pitch = 10f; }
            Ui.I?.Open(null);
            Dirty();
            Started?.Invoke(resumed);
        }

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Game, pt); }

        void Tick()
        {
            if (!playing) return;
            float dt = Time.deltaTime;
            S.played += dt;

            // Arcade Flow decay (generous 3.4s grace period so combo momentum feels super fluid!)
            flowIdle += dt;
            if (flowIdle > 3.4f && flow > 0f)
                flow = Mathf.Max(0f, flow - dt * 0.09f * St.F(Stat.FlowDecay));

            // Boosts tick
            for (int i = boosts.Count - 1; i >= 0; i--)
            {
                boosts[i].left -= dt;
                if (boosts[i].left <= 0f) { boosts.RemoveAt(i); Dirty(); }
            }

            // Pocket Auto-Pump (periodically beams tokens from bag straight to bank!)
            if (St.Has(Stat.UAutoPump) && bag.count > 0)
            {
                float interval = St.F(Stat.AutoPumpInterval);
                pumpTimer += dt;
                if (pumpTimer >= interval)
                {
                    pumpTimer = 0f;
                    long n = Math.Max(1L, (long)Math.Ceiling(bag.count * Math.Clamp(St[Stat.AutoPumpRate], 0.04, 0.28)));
                    var take = bag.Take(n);
                    if (take.count > 0)
                    {
                        Bank(take, Player.I ? Player.I.transform.position + Vector3.up : Vector3.zero, true, false);
                        Sfx.Play("pump", 0.45f);
                        Vfx.I?.Burst(Player.I ? Player.I.transform.position + Vector3.up * 1.3f : Vector3.zero, new Color(0.25f, 0.95f, 1f), 10);
                    }
                }
            }
            else
            {
                pumpTimer = 0f;
            }

            // Rates & Pacing Governor
            rateT += dt;
            if (rateT >= 2f)
            {
                double r = rateAcc / rateT;
                double tr = tokAcc / rateT;
                recentRate = recentRate <= 0 ? r : recentRate * 0.55 + r * 0.45;
                slowRate = slowRate <= 0 ? r : slowRate * 0.88 + r * 0.12;
                recentTokensPerSec = recentTokensPerSec * 0.6 + tr * 0.4;
                rateAcc = tokAcc = 0;
                rateT = 0;
            }

            govT += dt;
            if (govT >= 35f)
            {
                govT = 0f;
                Govern();
            }

            // Task & Achievement checks
            achT += dt;
            if (achT >= 0.6f)
            {
                achT = 0f;
                CheckProgress();
            }

            // Auto-save every 30s
            saveT += dt;
            if (saveT >= 30f && !NoSave)
            {
                saveT = 0f;
                Save();
            }
        }

        /// Gentle pacing governor: keeps income smoothly aligned with the ~2.5-3.5h arcade fun curve
        /// so players never hit painful walls AND can't accidentally trivialize the entire vault in 15 minutes.
        void Govern()
        {
            if (slowRate <= 0.1) return;
            double want = Balance.TargetIncome(S.upgradesBought);
            double ratio = want / slowRate;
            double targetGov = Math.Clamp(Math.Pow(ratio, 0.32), 0.55, 2.15);
            S.gov = S.gov * 0.72 + targetGov * 0.28;
        }

        void CheckProgress()
        {
            while (taskIdx < Content.Tasks.Count && Content.Tasks[taskIdx].progress(S) >= Content.Tasks[taskIdx].goal)
            {
                taskIdx++;
                Sfx.Play("buy", 0.5f);
                Dirty();
            }
            foreach (var a in Content.Achievements)
            {
                if (S.done.Contains(a.id)) continue;
                if (a.value(S) >= a.goal)
                {
                    S.done.Add(a.id);
                    S.points += 1; // Every achievement also rewards a crisp +1 Proficiency Point!
                    Sfx.Play("achieve", 0.8f);
                    Unlocked?.Invoke(a);
                    Notify("trophy", "Achievement: " + a.name, a.desc + " (+1 Proficiency Pt!)");
                    Dirty();
                }
            }
        }

        public void Save()
        {
            if (NoSave) return;
            try
            {
                Directory.CreateDirectory(Dir);
                S.Flush();
                File.WriteAllText(SaveFile, JsonUtility.ToJson(S, false));
                if (Pile.I) File.WriteAllBytes(PileFile, Pile.I.SaveBytes());
            }
            catch (Exception e) { Debug.LogWarning("Save failed: " + e.Message); }
        }

        public void Load()
        {
            try
            {
                if (File.Exists(SaveFile))
                {
                    S = JsonUtility.FromJson<GameState>(File.ReadAllText(SaveFile)) ?? new GameState();
                    S.Recalc();
                }
                if (Pile.I && File.Exists(PileFile))
                    Pile.I.LoadBytes(File.ReadAllBytes(PileFile));
            }
            catch (Exception e) { Debug.LogWarning("Load failed: " + e.Message); S = new GameState(); S.Recalc(); }
        }

        public static void WipeSave()
        {
            try
            {
                if (File.Exists(SaveFile)) File.Delete(SaveFile);
                if (File.Exists(PileFile)) File.Delete(PileFile);
            }
            catch { }
        }
    }

    public static class Record
    {
        public static float Best { get => PlayerPrefs.GetFloat("obt_best", 0f); set => PlayerPrefs.SetFloat("obt_best", value); }
    }
}
