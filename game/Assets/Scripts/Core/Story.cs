using UnityEngine;

namespace OBT
{
    /// The Colossus' running commentary (docs/STORY.md). The machine has hoarded its billion tokens since 1984
    /// and talks to the player through its old PA horn: smug at first, rattled as the gates open, overjoyed at
    /// the payout. Story beats play once per save (remembered in GameState counters "vo_<id>"); the small
    /// reactions (relics, capsules, achievements) are random and rate-limited so they stay a treat.
    public class Story : MonoBehaviour
    {
        static Story I;
        float pollT, barkT;
        int relicLines;

        void Awake() => I = this;

        void OnEnable()
        {
            Game.Started += OnStarted;
            Game.Unlocked += OnAchievement;
        }

        void OnDisable()
        {
            Game.Started -= OnStarted;
            Game.Unlocked -= OnAchievement;
        }

        static GameState S => Game.I ? Game.I.S : null;

        /// Says a story line the first time only.
        static bool Once(string id, bool cut = false)
        {
            var s = S;
            if (s == null || In.Bot || s.Get("vo_" + id) > 0 || !Vo.Say(id, cut)) return false;
            s.Max("vo_" + id, 1);
            return true;
        }

        /// A throwaway reaction: skipped when the machine is already talking or spoke a moment ago.
        static void Bark(float chance, float cooldown, params string[] ids)
        {
            if (!I || In.Bot || Vo.Busy || Time.unscaledTime < I.barkT || Random.value > chance) return;
            I.barkT = Time.unscaledTime + cooldown;
            Vo.Say(ids[Random.Range(0, ids.Length)]);
        }

        void OnStarted(bool resumed)
        {
            if (resumed && S.Get("vo_intro_1") > 0) { Vo.Say("welcome_back"); return; }
            Once("intro_1");
            Once("intro_2");
            Once("intro_3");
        }

        void OnAchievement(Achievement a) => Bark(0.45f, 90f, "achieve_1", "achieve_2");

        /// Shelf `shelf` (1 = S2 .. 5 = S6) just opened its gate.
        public static void Gate(int shelf) => Once("gate_" + (shelf + 1), true);

        public static void Relic()
        {
            if (!I) return;
            // The first three finds each get their own line; later ones only now and then.
            if (I.relicLines < 3 && Once("relic_" + (I.relicLines + 1))) { I.relicLines++; return; }
            Bark(0.35f, 60f, "relic_1", "relic_2", "relic_3");
        }

        public static void Capsule() => Bark(0.7f, 45f, "jackpot_1", "jackpot_2");

        public static void Payout()
        {
            Once("payout_1", true);
            Once("payout_2");
            Once("payout_3");
        }

        void Update()
        {
            var g = Game.I;
            if (!g || !g.playing || In.Bot) return;
            pollT += Time.unscaledDeltaTime;
            if (pollT < 0.5f) return;
            pollT = 0f;
            var s = g.S;
            // One reaction at a time, and only once the machine has finished its welcome.
            if (Vo.Busy || s.Get("vo_intro_3") <= 0) return;
            if (s.collected >= 12 && Once("first_scoop")) return;
            if (s.banked > 0 && Once("first_bank")) return;
            if (s.upgradesBought > 0 && Once("first_upgrade")) return;
            if (s.Lvl("u_shovel") > 0 && Once("shovel")) return;
            if (s.Lvl("u_magnet") > 0 && Once("magnet")) return;
            if (s.Lvl("bot_fleet") > 0 && Once("bots")) return;
            if (s.Lvl("u_hopper") > 0 && Once("hopper")) return;
            if (s.Lvl("u_vortex") > 0 && Once("vortex")) return;
            if (g.BagFull && Once("bag_full")) return;
            if (s.banked >= VaultLayout.TotalTokens / 2) Once("half");
        }
    }
}
