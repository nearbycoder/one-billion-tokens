using System;
using UnityEngine;

namespace OBT
{
    [Serializable]
    public class BalanceData
    {
        [Serializable] public class Entry { public string id; public double[] prices; }
        public Entry[] upgrades;
        public double[] xpCurve;
        public double[] incomePlan; // expected credits/sec at each upgradesBought milestone
    }

    /// Loads data-driven pacing prices & XP curve from Resources/balance.json (built by EconomySim).
    public static class Balance
    {
        static BalanceData data;
        static bool loaded;

        public static void Load()
        {
            if (loaded) return;
            loaded = true;
            var ta = Resources.Load<TextAsset>("balance");
            if (ta != null)
            {
                data = JsonUtility.FromJson<BalanceData>(ta.text);
                if (data?.upgrades != null)
                {
                    foreach (var e in data.upgrades)
                        if (Content.U.TryGetValue(e.id, out var u)) u.prices = e.prices;
                }
            }
        }

        public static double XpNeed(int lvl)
        {
            Load();
            if (data?.xpCurve != null && lvl >= 1)
            {
                if (lvl - 1 < data.xpCurve.Length) return data.xpCurve[lvl - 1];
                // Smooth continuation beyond precomputed table
                double last = data.xpCurve[data.xpCurve.Length - 1];
                int over = lvl - data.xpCurve.Length;
                return Math.Floor(last * Math.Pow(1.22, over));
            }
            return Math.Floor(110.0 * Math.Pow(1.20, Math.Min(lvl - 1, 120)));
        }

        public static double TargetIncome(int bought)
        {
            Load();
            if (data?.incomePlan != null && data.incomePlan.Length > 0)
                return data.incomePlan[Math.Clamp(bought, 0, data.incomePlan.Length - 1)];
            return 8.0 * Math.Pow(1.078, bought);
        }

        /// Expected clear fraction at elapsed minutes for a ~138-minute optimal bot / ~190-minute human run (2x One Million Coins!)
        public static double ExpectedTokensRate(double playedSeconds)
        {
            double m = playedSeconds / 60.0;
            // Smooth exponential ramp from ~5 tokens/sec at start up to ~2.5M tokens/sec in the final 10 minutes
            return 4.5 * Math.Pow(1.102, Math.Min(m, 145.0));
        }
    }
}
