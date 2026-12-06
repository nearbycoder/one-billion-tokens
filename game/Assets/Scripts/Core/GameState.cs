using System;
using System.Collections.Generic;

namespace OBT
{
    /// Pure progression state with zero Unity runtime dependencies (used both live and in EconomySim).
    [Serializable]
    public class GameState
    {
        public double credits, earned, spent, xp, played, gov = 1.0;
        public long collected, banked;
        public int level = 1, points, pointsSpent, upgradesBought, nodesLearned;
        public int[] up = new int[Content.Upgrades.Count];
        public int[] nd = new int[Content.Nodes.Count];
        public List<string> relics = new List<string>();
        public List<string> done = new List<string>();
        public List<string> counterKeys = new List<string>();
        public List<double> counterVals = new List<double>();

        [NonSerialized] Dictionary<string, double> counters;
        [NonSerialized] public StatSheet stats = new StatSheet();

        Dictionary<string, double> C
        {
            get
            {
                if (counters == null)
                {
                    counters = new Dictionary<string, double>();
                    for (int i = 0; i < Math.Min(counterKeys.Count, counterVals.Count); i++)
                        counters[counterKeys[i]] = counterVals[i];
                }
                return counters;
            }
        }

        public double Get(string k) => C.TryGetValue(k, out var v) ? v : 0;
        public void Inc(string k, double v = 1) => C[k] = Get(k) + v;
        public void Max(string k, double v) { if (v > Get(k)) C[k] = v; }

        public void Flush()
        {
            counterKeys.Clear();
            counterVals.Clear();
            foreach (var p in C)
            {
                counterKeys.Add(p.Key);
                counterVals.Add(p.Value);
            }
        }

        public void EnsureArrays()
        {
            if (up == null || up.Length != Content.Upgrades.Count) Array.Resize(ref up, Content.Upgrades.Count);
            if (nd == null || nd.Length != Content.Nodes.Count) Array.Resize(ref nd, Content.Nodes.Count);
        }

        public int Lvl(string id) => Content.U.TryGetValue(id, out var u) ? up[u.index] : 0;
        public int NodeLvl(string id) => Content.N.TryGetValue(id, out var n) ? nd[n.index] : 0;

        public void Recalc()
        {
            EnsureArrays();
            stats ??= new StatSheet();
            Fill(stats);
        }

        void Fill(StatSheet t, Upgrade extraUp = null, ProfNode extraNode = null)
        {
            t.Clear();
            for (int i = 0; i < Content.Upgrades.Count; i++)
            {
                int l = up[i] + (extraUp != null && extraUp.index == i ? 1 : 0);
                if (l <= 0) continue;
                foreach (var f in Content.Upgrades[i].fx) t.Apply(f, l);
            }
            for (int i = 0; i < Content.Nodes.Count; i++)
            {
                int l = nd[i] + (extraNode != null && extraNode.index == i ? 1 : 0);
                if (l <= 0) continue;
                foreach (var f in Content.Nodes[i].fx) t.Apply(f, l);
            }
            foreach (var r in Content.Relics)
                if (relics.Contains(r.id)) t.Apply(r.fx, 1);
            t.Bake();
        }

        [NonSerialized] StatSheet previewSheet;
        public StatSheet Preview(Upgrade extraUp = null, ProfNode extraNode = null)
        {
            EnsureArrays();
            previewSheet ??= new StatSheet();
            Fill(previewSheet, extraUp, extraNode);
            return previewSheet;
        }

        public bool Revealed(Upgrade u) => u.req == null || Lvl(u.req) > 0;
        public double Cost(Upgrade u) => Math.Max(1, Math.Floor(u.CostAt(up[u.index])));
        public bool CanBuy(Upgrade u) => Revealed(u) && up[u.index] < u.max && credits >= Cost(u);

        public bool Buy(Upgrade u)
        {
            if (!CanBuy(u)) return false;
            double c = Cost(u);
            credits -= c;
            spent += c;
            up[u.index]++;
            upgradesBought++;
            Recalc();
            return true;
        }

        public bool NodeOpen(ProfNode n) => n.req == null || NodeLvl(n.req) > 0;
        public bool CanLearn(ProfNode n) => NodeOpen(n) && nd[n.index] < n.max && points >= n.price;

        public bool Learn(ProfNode n)
        {
            if (!CanLearn(n)) return false;
            points -= n.price;
            pointsSpent += n.price;
            nd[n.index]++;
            nodesLearned++;
            Recalc();
            return true;
        }

        public static double XpNeed(int lvl) => Balance.XpNeed(lvl);
        public static int PointsFor(int lvl) => lvl < 30 ? 1 : lvl < 75 ? 2 : 3;

        public int AddXp(double v)
        {
            if (v <= 0) return 0;
            xp += v * stats[Stat.XpMult];
            int gained = 0;
            while (xp >= XpNeed(level) && gained < 500)
            {
                xp -= XpNeed(level);
                level++;
                points += PointsFor(level);
                gained++;
            }
            return gained;
        }
    }
}
