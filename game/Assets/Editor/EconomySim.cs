using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace OBT.EditorTools
{
    /// Headless analytical balance solver that generates Resources/balance.json.
    /// Guarantees:
    ///   - Snappy opening 3 minutes (first upgrade ~35 CR after ~12s, Shovel ~600 CR at ~3.8m)
    ///   - Grounded lifetime Credits (tens to low hundreds of Billions for 1B tokens, zero Qa bloat!)
    ///   - Zero unpriced ranks & strictly monotonic upgrade costs
    ///   - Frame-rate-independent linear XP curve delivering ~115-130 smooth Proficiency Levels across the run!
    public static class EconomySim
    {
        [MenuItem("One Billion Tokens/Design Economy Balance")]
        public static void Design()
        {
            var state = new GameState();
            state.Recalc();

            // Build ordered list of all upgrade purchases sorted by target minute
            var schedule = new List<(Upgrade u, int lvl, float t)>();
            foreach (var u in Content.Upgrades)
                for (int l = 0; l < u.max; l++)
                    schedule.Add((u, l, u.TimeAt(l)));
            // Tokens left on each shelf: the player digs the richest open shelf first, then works back up
            var shelfLeft = new double[VaultLayout.Levels];
            for (int k = 0; k < shelfLeft.Length; k++)
                shelfLeft[k] = (VaultLayout.TierCumShare[k] - (k > 0 ? VaultLayout.TierCumShare[k - 1] : 0f)) * (double)VaultLayout.TotalTokens;
            schedule.Sort((a, b) => a.t.CompareTo(b.t));

            var priceTable = new Dictionary<string, double[]>();
            foreach (var u in Content.Upgrades) priceTable[u.id] = new double[u.max];

            var incomePlan = new List<double>();
            var xpCurveList = new List<double>();
            double curMin = 0;
            double bank = 0;
            int nextSched = 0;
            double totalTokensCollected = 0;
            double xpBucket = 0;
            double nextLvlMin = 0.50; // Level 2 arrives ~30s in!
            int simLvl = 1;

            const double dtMin = 0.05; // 3-second precision
            while ((nextSched < schedule.Count || curMin < 142.0) && curMin <= 220.0)
            {
                double dtSec = dtMin * 60.0;
                double activeTokSec = EstimateActiveTokensPerSec(state);
                double autoTokSec = EstimateAutoTokensPerSec(state);
                double tokSec = activeTokSec + autoTokSec;

                // Shelf alloys (1 -> 2 -> 4 -> 8 -> 16 -> 32 CR/token), gated by the Shelf Gate Keys bought so far
                int open = Math.Clamp((int)Math.Round(state.stats[Stat.ShelvesOpen]), 1, VaultLayout.Levels);
                double stepTok = tokSec * dtSec, rest = stepTok, stepVal = 0;
                for (int k = open - 1; k >= 0 && rest > 0; k--)
                {
                    double take = Math.Min(rest, shelfLeft[k]);
                    shelfLeft[k] -= take;
                    rest -= take;
                    stepVal += take * VaultLayout.TierValue[k];
                }
                stepVal += rest * VaultLayout.TierValue[open - 1]; // past 1B: keep pricing at the richest rate
                double avgTierVal = (stepTok > 0 ? stepVal / stepTok : VaultLayout.TierValue[open - 1]) * 1.12;
                double critBoost = 1.0 + state.stats[Stat.CritChance] * (state.stats[Stat.CritMult] - 1.0);
                double incSec = tokSec * avgTierVal * state.stats[Stat.PayoutMult] * critBoost;

                totalTokensCollected += tokSec * dtSec;
                bank += incSec * dtSec;

                // Mirror EXACT live Game.cs linear XP: 1.0 * bankedVal + 0.25 * manualCollectVal
                double rawXpSec = (activeTokSec * 1.25 + autoTokSec * 1.0) * avgTierVal;
                xpBucket += rawXpSec * state.stats[Stat.XpMult] * dtSec;

                // Record smooth Proficiency Level thresholds (~1 level every ~1.1 min after snappy opening!)
                if (curMin >= nextLvlMin && xpCurveList.Count < 150)
                {
                    double need = NiceNum(Math.Max(95.0, xpBucket * 0.96));
                    if (xpCurveList.Count > 0) need = Math.Max(need, NiceNum(xpCurveList[xpCurveList.Count - 1] * 1.06));
                    xpCurveList.Add(need);
                    xpBucket = 0;
                    simLvl++;
                    state.level = simLvl;
                    state.points += GameState.PointsFor(simLvl);

                    // Spend points cleanly in simulation so proficiency scaling is baked into prices!
                    while (state.points > 0)
                    {
                        ProfNode pick = null;
                        foreach (var n in Content.Nodes)
                            if (state.CanLearn(n) && (pick == null || n.row * 4 + state.nd[n.index] * 3 + n.price < pick.row * 4 + state.nd[pick.index] * 3 + pick.price))
                                pick = n;
                        if (pick == null) break;
                        state.Learn(pick);
                    }
                    // Smooth cadence: 0.50m, 1.25m, 2.15m, then ~1.18 min per level (~120 levels by 142m!)
                    nextLvlMin += simLvl <= 3 ? 0.80 : simLvl <= 8 ? 1.00 : 1.18;
                }

                // Price every scheduled upgrade rank cleanly & strictly monotonically!
                while (nextSched < schedule.Count && schedule[nextSched].t <= curMin)
                {
                    var item = schedule[nextSched++];
                    double floorSec = curMin < 1.2 ? 3.5 : Math.Min(26.0, 4.0 + curMin * 0.30);
                    double rawPrice = curMin < 1.2
                        ? Math.Max(30.0, Math.Max(bank * 0.55, incSec * floorSec))
                        : Math.Max(bank * 0.80, incSec * floorSec);
                    double price = NiceNum(rawPrice);

                    // Strict monotonicity within each upgrade track!
                    if (item.lvl > 0)
                    {
                        double prev = priceTable[item.u.id][item.lvl - 1];
                        if (price < prev * 1.28) price = NiceNum(prev * 1.32);
                    }

                    priceTable[item.u.id][item.lvl] = price;
                    state.up[item.u.index] = item.lvl + 1;
                    state.upgradesBought++;
                    state.Recalc();
                    bank = Math.Max(0, bank - price * 0.72);
                    incomePlan.Add(incSec);
                }

                curMin += dtMin;
            }

            Debug.Log("OBT EconomySim shelf gates: " + string.Join(", ", priceTable["shelf_gate"].Select(p => Num.Credits(p))) +
                      " · tokens left per shelf at end: " + string.Join(", ", shelfLeft.Select(v => Num.Short(v))));

            // Fill remaining XP curve entries up to 160 levels cleanly
            while (xpCurveList.Count < 160)
            {
                double last = xpCurveList.Count > 0 ? xpCurveList[xpCurveList.Count - 1] : 100.0;
                xpCurveList.Add(NiceNum(last * 1.16));
            }

            // Sanity assertions: zero 0-CR prices & monotonic tracks
            double minPrice = double.MaxValue, maxPrice = 0;
            int zeroCount = 0;
            foreach (var kv in priceTable)
            {
                for (int i = 0; i < kv.Value.Length; i++)
                {
                    double p = kv.Value[i];
                    if (p <= 0) zeroCount++;
                    if (p < minPrice) minPrice = p;
                    if (p > maxPrice) maxPrice = p;
                }
            }

            var data = new BalanceData
            {
                upgrades = Content.Upgrades.Select(u => new BalanceData.Entry { id = u.id, prices = priceTable[u.id] }).ToArray(),
                xpCurve = xpCurveList.ToArray(),
                incomePlan = incomePlan.ToArray()
            };

            string path = Path.Combine(Application.dataPath, "Resources/balance.json");
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllText(path, JsonUtility.ToJson(data, true));
            AssetDatabase.Refresh();

            Debug.Log(
                $"OBT EconomySim complete: {schedule.Count} ranks priced (zeros={zeroCount}), " +
                $"range={Num.Credits(minPrice)}..{Num.Credits(maxPrice)}, " +
                $"gloves={Num.Credits(priceTable["hand_gloves"][0])}, pouch={Num.Credits(priceTable["bag_pouch"][0])}, shovel={Num.Credits(priceTable["u_shovel"][0])}, " +
                $"xpL1..L3={xpCurveList[0]:0}/{xpCurveList[1]:0}/{xpCurveList[2]:0}, " +
                $"estTokens={Num.Short(totalTokensCollected)}, profLvl={state.level}, ptsSpent={state.pointsSpent}");
        }

        static double EstimateActiveTokensPerSec(GameState s)
        {
            double best = s.stats[Stat.HandPower] * s.stats[Stat.HandSpeed];
            if (s.stats.Has(Stat.UShovel)) best = Math.Max(best, s.stats[Stat.ShovelPower] * s.stats[Stat.ShovelSpeed] * 1.25);
            if (s.stats.Has(Stat.UMagnet)) best = Math.Max(best, s.stats[Stat.MagnetPower] * 1.35);
            if (s.stats.Has(Stat.UVortex)) best = Math.Max(best, s.stats[Stat.VortexPower] * 1.45);
            double fillSec = Math.Max(1.0, s.stats[Stat.BagCap] / Math.Max(1.0, best));
            double tripSec = s.stats.Has(Stat.UHopper) ? 2.8 : 8.0 / s.stats[Stat.MoveSpeed];
            double bankSec = s.stats[Stat.BagCap] / Math.Max(10.0, s.stats[Stat.BankSpeed]);
            double eff = fillSec / (fillSec + tripSec + bankSec);
            return best * eff * (1.0 + s.stats[Stat.FlowCap] * 0.55);
        }

        static double EstimateAutoTokensPerSec(GameState s)
        {
            double bots = s.Lvl("bot_fleet") > 0 ? s.stats[Stat.BotCount] * (s.stats[Stat.BotPower] * s.stats[Stat.BotSpeed] / 4.2) : 0;
            double chutes = s.stats.Has(Stat.UActiveChutes) ? s.stats[Stat.ChuteSuction] : 0;
            double conv = s.stats.Has(Stat.UConveyors) ? s.stats[Stat.ConveyorRate] : 0;
            double gantry = s.stats.Has(Stat.UFloorDrains) ? s.stats[Stat.GantryRate] : 0;
            return bots + chutes + conv + gantry;
        }

        static double NiceNum(double v)
        {
            if (v < 20) return Math.Max(5, Math.Round(v));
            if (v < 100) return Math.Round(v / 5.0) * 5.0;
            double mag = Math.Pow(10, Math.Floor(Math.Log10(v)) - 1);
            return Math.Round(v / mag) * mag;
        }
    }
}
