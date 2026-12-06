using System;
using UnityEngine;

namespace OBT
{
    public enum Stat
    {
        // Manual & Tool Collection Power
        HandPower,      // tokens per hand grab
        HandSpeed,      // grabs/sec
        HandGripBonus,  // multiplier for Two-Handed Perfect Grip
        ShovelPower,    // tokens per shovel scoop
        ShovelRadius,   // scoop radius (m)
        ShovelSpeed,    // scoops/sec
        JackhammerPower,// heavy slam multiplier
        MagnetPower,    // tokens/sec pulled by magnet
        MagnetRadius,   // pull cone reach & radius
        MagnetChain,    // Tesla chain lightning jump count
        VortexPower,    // tokens/sec pulled by Cyclone Vortex
        VortexRadius,   // vortex suction width

        // Bags & Capacity
        BagCap,         // carried bag token limit
        HandCap,        // bare-hand carry limit before bag
        AutoPumpRate,   // fraction of bag auto-banked per pump cycle (0 = locked)
        AutoPumpInterval,// seconds between auto-pumps

        // Banking & Payouts
        BankSpeed,      // tokens banked per second at station/hopper
        PayoutMult,     // credit value multiplier per banked token
        CritChance,     // jackpot crit chance on deposit/scoop
        CritMult,       // jackpot crit multiplier
        XpMult,         // proficiency XP multiplier
        HopperLimit,    // max deployed portable hoppers

        // Movement, Flow & Utility
        MoveSpeed,      // walk/sprint multiplier
        JumpPower,      // jump height multiplier
        Reach,          // interaction & tool reach
        FlowCap,        // max Arcade Flow speed bonus (+0.4 .. +1.6)
        FlowDecay,      // slower decay multiplier
        BoostPower,     // Fever/Jackpot boost potency
        BoostTime,      // Fever/Jackpot duration (sec)

        // Automation: Bots & Chutes
        BotCount,       // active Arcade Sweeper Bots
        BotPower,       // tokens/trip per sweeper bot
        BotSpeed,       // flight speed multiplier
        ChuteSuction,   // passive tokens/sec drained by restored Wall Chutes
        ConveyorRate,   // passive bonus from Conveyor Rails
        GantryRate,     // late-game Gantry Claw & Drain Grate passive rate

        // Unlocks (>0 = unlocked)
        UShovel,
        UMagnet,
        UHopper,
        UVortex,
        UTwoHandedGrip,
        UPowerScoop,
        UJackhammer,
        UAftershock,
        UTeslaArc,
        UJetpack,
        UAutoPump,
        UVortexGrenade,
        UActiveChutes,
        UConveyors,
        ULifts,
        UFloorDrains,
        ShelvesOpen,    // pusher shelves the Shelf Gate Keys have opened (1..6)

        Count
    }

    public enum Op { Add, Mul, Set }

    public struct Fx
    {
        public Stat stat;
        public Op op;
        public double amount;
        public Fx(Stat s, Op o, double a) { stat = s; op = o; amount = a; }
    }

    /// Evaluates every additive, multiplicative, and unlock stat cleanly for both live gameplay and EconomySim.
    public class StatSheet
    {
        readonly double[] add = new double[(int)Stat.Count];
        readonly double[] mul = new double[(int)Stat.Count];
        readonly double[] val = new double[(int)Stat.Count];

        public double this[Stat s] => val[(int)s];
        public float F(Stat s) => (float)val[(int)s];
        public bool Has(Stat s) => val[(int)s] > 0.5;

        public StatSheet() { Clear(); Bake(); }

        public void Clear()
        {
            Array.Clear(add, 0, add.Length);
            for (int i = 0; i < mul.Length; i++) mul[i] = 1.0;

            // Grounded, tactile opening feel -> then massive explosive arcade scaling!
            add[(int)Stat.HandPower] = 4;
            add[(int)Stat.HandSpeed] = 2.6;
            add[(int)Stat.HandGripBonus] = 2.2;
            add[(int)Stat.ShovelPower] = 48;
            add[(int)Stat.ShovelRadius] = 1.15;
            add[(int)Stat.ShovelSpeed] = 1.5;
            add[(int)Stat.JackhammerPower] = 3.2;
            add[(int)Stat.MagnetPower] = 280;
            add[(int)Stat.MagnetRadius] = 3.4;
            add[(int)Stat.MagnetChain] = 2;
            add[(int)Stat.VortexPower] = 4200;
            add[(int)Stat.VortexRadius] = 5.2;

            add[(int)Stat.HandCap] = 24;
            add[(int)Stat.BagCap] = 90;
            add[(int)Stat.AutoPumpRate] = 0;
            add[(int)Stat.AutoPumpInterval] = 16.0;

            add[(int)Stat.BankSpeed] = 80;
            add[(int)Stat.PayoutMult] = 1.0;
            add[(int)Stat.CritChance] = 0.04;
            add[(int)Stat.CritMult] = 2.5;
            add[(int)Stat.XpMult] = 1.0;
            add[(int)Stat.HopperLimit] = 1;

            add[(int)Stat.MoveSpeed] = 1.0;
            add[(int)Stat.JumpPower] = 1.0;
            add[(int)Stat.Reach] = 3.4;
            add[(int)Stat.FlowCap] = 0.45;
            add[(int)Stat.FlowDecay] = 1.0;
            add[(int)Stat.BoostPower] = 1.0;
            add[(int)Stat.BoostTime] = 18.0;

            add[(int)Stat.BotCount] = 0;
            add[(int)Stat.BotPower] = 180;
            add[(int)Stat.BotSpeed] = 1.0;
            add[(int)Stat.ChuteSuction] = 0;
            add[(int)Stat.ConveyorRate] = 0;
            add[(int)Stat.GantryRate] = 0;
            add[(int)Stat.ShelvesOpen] = 1;
        }

        public void Apply(Fx fx, int level)
        {
            if (level <= 0) return;
            int idx = (int)fx.stat;
            if (fx.op == Op.Add) add[idx] += fx.amount * level;
            else if (fx.op == Op.Mul) mul[idx] *= Math.Pow(fx.amount, level);
            else add[idx] = fx.amount;
        }

        public void Bake()
        {
            for (int i = 0; i < val.Length; i++)
                val[i] = add[i] * mul[i];
            val[(int)Stat.AutoPumpInterval] = Math.Max(6.0, val[(int)Stat.AutoPumpInterval]);
            val[(int)Stat.AutoPumpRate] = Math.Min(0.28, val[(int)Stat.AutoPumpRate]);
            val[(int)Stat.CritChance] = Math.Min(0.75, val[(int)Stat.CritChance]);
            val[(int)Stat.MoveSpeed] = Math.Min(2.35, val[(int)Stat.MoveSpeed]);
        }
    }

    public static class Num
    {
        static readonly string[] Suf = { "", "K", "M", "B", "T", "Qa", "Qi" };

        public static string Short(double v)
        {
            if (double.IsNaN(v) || double.IsInfinity(v)) return "0";
            double a = Math.Abs(v);
            if (a < 1000) return Math.Floor(v).ToString("N0");
            int e = Math.Min(Suf.Length - 1, (int)Math.Floor(Math.Log10(a) / 3.0));
            double s = v / Math.Pow(1000.0, e);
            return s.ToString(Math.Abs(s) < 10 ? "0.00" : Math.Abs(s) < 100 ? "0.0" : "0") + Suf[e];
        }

        public static string Full(long v) => v.ToString("N0");
        public static string Credits(double v) => Short(v) + " CR";
        public static string Pct(double v) => Mathf.RoundToInt((float)(v * 100.0)) + "%";
        public static string Time(double sec, bool showHours = false)
        {
            int s = Math.Max(0, (int)Math.Floor(sec));
            int h = s / 3600, m = (s % 3600) / 60, r = s % 60;
            return (h > 0 || showHours) ? $"{h}:{m:00}:{r:00}" : $"{m}:{r:00}";
        }
    }
}
