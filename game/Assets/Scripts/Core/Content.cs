using System;
using System.Collections.Generic;

namespace OBT
{
    public class Upgrade
    {
        public int index;
        public string id, name, desc, icon, req;
        public int cat; // 0=Tools, 1=Bags, 2=Vault, 3=Bots, 4=Boosts
        public int max;
        public float startMin, endMin;
        public Fx[] fx;
        public double[] prices;

        public float TimeAt(int lvl) => max <= 1 ? startMin : startMin + (endMin - startMin) * (lvl / (float)(max - 1));
        public double CostAt(int lvl)
        {
            if (prices != null && lvl < prices.Length && prices[lvl] > 0) return prices[lvl];
            double t = TimeAt(lvl);
            return Math.Max(8, Math.Floor(12.0 * Math.Pow(1.135, t * 1.15) * (1.0 + t * 0.45)));
        }
    }

    /// One node inside the 7-column Proficiency Skill Tree (105 nodes, 260+ total ranks!).
    public class ProfNode
    {
        public int index;
        public string id, name, desc, icon;
        public int branch; // 0=Hands, 1=Shovel, 2=Magnet, 3=Bags, 4=Deposits, 5=Utility, 6=Chutes
        public int col;    // 0=Left path, 1=Center path, 2=Right path (root is col=1, row=0)
        public int row;    // 0..5
        public string req; // parent node id
        public int max, price;
        public bool isMechanic, isMastery;
        public Fx[] fx;
    }

    public class RelicDef
    {
        public int index;
        public string id, name, lore;
        public int floor;
        public Fx fx;
    }

    public class Achievement
    {
        public string id, name, desc;
        public double goal;
        public Func<GameState, double> value;
    }

    public class TaskDef
    {
        public string id, text, icon;
        public Func<GameState, double> progress;
        public double goal;
    }

    /// Complete original progression catalog for One Billion Tokens:
    /// 5 Tools, 46 Shop Upgrades (~215 ranks), 7-Column Proficiency Tree (105 nodes, 260+ ranks),
    /// 10 Buried Arcade Relics, 20 Achievements, and 16 Guided Milestones.
    public static class Content
    {
        public static readonly string[] ShopCats = { "Tools", "Bags", "Machine", "Bots", "Boosts" };
        public static readonly string[] ShopCatIcons = { "wrench", "bag", "bank", "drone", "lightning" };

        public static readonly string[] BranchNames = { "HANDS", "SHOVEL", "MAGNET", "BAGS", "DEPOSITS", "UTILITY", "CHUTES" };
        public static readonly string[] BranchIcons = { "hand", "shovel", "magnet", "bag", "coins", "person-simple-run", "arrow-elbow-right-down" };
        public static readonly string[] BranchColors = { "#f5a623", "#f05a46", "#30c5ff", "#78d94c", "#42a5f5", "#26c6b8", "#b370ff" };

        public static readonly List<Upgrade> Upgrades = new List<Upgrade>();
        public static readonly Dictionary<string, Upgrade> U = new Dictionary<string, Upgrade>();
        public static readonly List<ProfNode> Nodes = new List<ProfNode>();
        public static readonly Dictionary<string, ProfNode> N = new Dictionary<string, ProfNode>();
        public static readonly List<RelicDef> Relics = new List<RelicDef>();
        public static readonly List<Achievement> Achievements = new List<Achievement>();
        public static readonly List<TaskDef> Tasks = new List<TaskDef>();

        static Content()
        {
            BuildUpgrades();
            BuildProficiencies();
            BuildRelics();
            BuildAchievements();
            BuildTasks();
        }

        static void Up(string id, int cat, string name, string desc, string icon, int max, float t0, float t1, string req, params Fx[] fx)
        {
            var u = new Upgrade
            {
                index = Upgrades.Count, id = id, cat = cat, name = name, desc = desc, icon = icon,
                max = max, startMin = t0, endMin = t1, req = req, fx = fx
            };
            Upgrades.Add(u);
            U[id] = u;
        }

        static void Node(int branch, int col, int row, string id, string name, string desc, string icon, string req, int max, int price, bool mech, bool mast, params Fx[] fx)
        {
            var n = new ProfNode
            {
                index = Nodes.Count, branch = branch, col = col, row = row, id = id, name = name, desc = desc,
                icon = icon, req = req, max = max, price = price, isMechanic = mech, isMastery = mast, fx = fx
            };
            Nodes.Add(n);
            N[id] = n;
        }

        static void BuildUpgrades()
        {
            // Cat 0: Tools (0.25 min -> 138 min pacing span!)
            Up("hand_gloves", 0, "Arcade Grip Gloves", "Scoop more tokens per grab with textured palms.", "hand", 8, 0.25f, 20f, null,
                new Fx(Stat.HandPower, Op.Add, 4), new Fx(Stat.HandPower, Op.Mul, 1.22));
            Up("hand_tempo", 0, "Button-Masher Rhythm", "Faster bare-hand grab cadence.", "hand-grabbing", 6, 0.8f, 24f, "hand_gloves",
                new Fx(Stat.HandSpeed, Op.Mul, 1.15));

            Up("u_shovel", 0, "Power Scoop Shovel", "Unlock Slot 2: Heavy beveled arcade scoop for wide token hauls.", "shovel", 1, 3.8f, 3.8f, null,
                new Fx(Stat.UShovel, Op.Set, 1));
            Up("shovel_blade", 0, "Reinforced Brass Blade", "Massive increase to Shovel scoop power and crater width.", "shovel", 10, 5.0f, 66f, "u_shovel",
                new Fx(Stat.ShovelPower, Op.Mul, 1.36), new Fx(Stat.ShovelRadius, Op.Add, 0.14));
            Up("shovel_piston", 0, "Pneumatic Piston", "Faster scoops and stronger Jackhammer shockwaves.", "hammer", 8, 9.5f, 76f, "u_shovel",
                new Fx(Stat.ShovelSpeed, Op.Mul, 1.12), new Fx(Stat.JackhammerPower, Op.Add, 0.60));

            Up("u_magnet", 0, "Horseshoe Magnet", "Unlock Slot 3: Pull swirling streams of tokens straight into your bag.", "magnet", 1, 20.0f, 20.0f, "u_shovel",
                new Fx(Stat.UMagnet, Op.Set, 1));
            Up("magnet_coil", 0, "Copper Tesla Coils", "Supercharge Magnet pull rate and magnetic reach.", "lightning", 10, 22.0f, 108f, "u_magnet",
                new Fx(Stat.MagnetPower, Op.Mul, 1.40), new Fx(Stat.MagnetRadius, Op.Add, 0.35));
            Up("magnet_arc", 0, "Arc Condenser", "Boosts Chain Lightning arc jumps and pull radius.", "sparkle", 6, 32f, 112f, "u_magnet",
                new Fx(Stat.MagnetChain, Op.Add, 1), new Fx(Stat.MagnetPower, Op.Mul, 1.22));

            Up("u_hopper", 0, "Portable Pocket Hopper", "Unlock Slot 4: Drop a mini deposit relay anywhere in the machine!", "bank", 1, 30.0f, 30.0f, "u_magnet",
                new Fx(Stat.UHopper, Op.Set, 1));
            Up("hopper_slots", 0, "Extra Relay Units", "Deploy additional Portable Hoppers on deeper floors.", "archive", 4, 42f, 116f, "u_hopper",
                new Fx(Stat.HopperLimit, Op.Add, 1), new Fx(Stat.BankSpeed, Op.Mul, 1.28));

            Up("u_vortex", 0, "Cyclone Vortex Cannon", "Unlock Slot 5: Late-game plasma vortex that drains entire token canyons!", "tornado", 1, 66.0f, 66.0f, "u_hopper",
                new Fx(Stat.UVortex, Op.Set, 1));
            Up("vortex_core", 0, "Plasma Singularity Core", "Scales Cyclone Vortex suction power & radius for endgame clearing.", "star-four", 10, 74f, 138f, "u_vortex",
                new Fx(Stat.VortexPower, Op.Mul, 1.21), new Fx(Stat.VortexRadius, Op.Add, 0.38));

            // Cat 1: Bags & Capacity (proportioned to active tool rates so banking trips stay rhythmic & fun!)
            Up("bag_pouch", 1, "Velvet Token Pouch", "Carry larger token hauls before heading to the Deposit Station.", "bag", 8, 0.45f, 18f, null,
                new Fx(Stat.BagCap, Op.Add, 45), new Fx(Stat.BagCap, Op.Mul, 1.24));
            Up("bag_duffel", 1, "Arcade Mega-Duffel", "Heavy-duty reinforced duffel for deep floor hauls.", "shopping-bag", 8, 11f, 54f, "bag_pouch",
                new Fx(Stat.BagCap, Op.Mul, 1.35));
            Up("bag_quantum", 1, "Dimensional Vault-Pack", "Compresses millions of tokens cleanly on your back.", "tote", 10, 44f, 128f, "bag_duffel",
                new Fx(Stat.BagCap, Op.Mul, 1.42));
            Up("bag_pump", 1, "Pocket Auto-Pump", "Periodically beams a trickle of your bag straight to the bank!", "arrows-in", 8, 28f, 114f, "u_hopper",
                new Fx(Stat.UAutoPump, Op.Set, 1), new Fx(Stat.AutoPumpRate, Op.Add, 0.02), new Fx(Stat.AutoPumpInterval, Op.Add, -0.6));

            // Cat 2: Vault Infrastructure & Banking
            Up("bank_speed", 2, "High-Speed Coin Counter", "Dramatically speeds up deposit banking rate.", "calculator", 10, 1.2f, 88f, null,
                new Fx(Stat.BankSpeed, Op.Mul, 1.72));
            Up("bank_mult", 2, "Arcade Token Exchange", "Raises Credit value for every token you bank.", "coins", 12, 2.0f, 122f, null,
                new Fx(Stat.PayoutMult, Op.Mul, 1.12));
            Up("shelf_gate", 2, "Shelf Gate Key", "Switches off the light-gate to the next shelf down. Every shelf holds a richer alloy: x2, x4, x8, x16, then x32 in the Payout Trough.", "lock-simple", 5, 12f, 100f, null,
                new Fx(Stat.ShelvesOpen, Op.Add, 1));
            Up("vault_chutes", 2, "Restore Gutter Chutes", "Opens the glowing gutter chutes along the glass on every shelf, with passive suction.", "arrow-elbow-right-down", 8, 14f, 116f, null,
                new Fx(Stat.UActiveChutes, Op.Set, 1), new Fx(Stat.ChuteSuction, Op.Add, 150), new Fx(Stat.ChuteSuction, Op.Mul, 1.48));
            Up("vault_lifts", 2, "Restore Token Elevators", "Restores the glass-and-brass elevators linking every shelf to the Service Deck.", "arrow-fat-line-up", 1, 24f, 24f, null,
                new Fx(Stat.ULifts, Op.Set, 1), new Fx(Stat.MoveSpeed, Op.Add, 0.10));
            Up("vault_conveyors", 2, "Motorized Conveyor Rails", "Restores the neon shelf conveyors feeding the gutter chutes continuously.", "caret-double-right", 8, 46f, 132f, "vault_chutes",
                new Fx(Stat.UConveyors, Op.Set, 1), new Fx(Stat.ConveyorRate, Op.Add, 420), new Fx(Stat.ConveyorRate, Op.Mul, 1.38));
            Up("vault_drains", 2, "Payout Drains", "Opens the payout drains under every shelf for endgame clearing.", "gear", 8, 90f, 140f, "vault_conveyors",
                new Fx(Stat.UFloorDrains, Op.Set, 1), new Fx(Stat.GantryRate, Op.Add, 1500), new Fx(Stat.GantryRate, Op.Mul, 1.35));

            // Cat 3: Arcade Sweeper Bots
            Up("bot_fleet", 3, "Arcade Sweeper Bot", "Deploys hovering CRT-faced helper bots that scoop & bank tokens for you!", "drone", 10, 26f, 118f, "u_magnet",
                new Fx(Stat.BotCount, Op.Add, 1), new Fx(Stat.BotPower, Op.Mul, 1.24));
            Up("bot_turbine", 3, "Dual Ducted Turbines", "Faster flight speed and larger magnetic scoop baskets for all bots.", "bird", 10, 32f, 128f, "bot_fleet",
                new Fx(Stat.BotPower, Op.Mul, 1.42), new Fx(Stat.BotSpeed, Op.Add, 0.14));

            // Cat 4: Mobility, Flow & Boosts
            Up("move_boots", 4, "Arcade Sneakers", "Move faster across token dunes, catwalks, and staircases.", "person-simple-run", 8, 1.6f, 60f, null,
                new Fx(Stat.MoveSpeed, Op.Add, 0.10), new Fx(Stat.JumpPower, Op.Add, 0.05));
            Up("move_jet", 4, "Hover-Jet Thrusters", "Hold Jump to smoothly glide up out of deep token canyons!", "arrow-fat-up", 1, 30f, 30f, "move_boots",
                new Fx(Stat.UJetpack, Op.Set, 1), new Fx(Stat.JumpPower, Op.Add, 0.25));
            Up("boost_luck", 4, "Jackpot Magnet Chip", "Higher Crit Jackpot chance and richer Fever Time payouts.", "clover", 10, 5.5f, 108f, null,
                new Fx(Stat.CritChance, Op.Add, 0.035), new Fx(Stat.CritMult, Op.Add, 0.25), new Fx(Stat.BoostPower, Op.Add, 0.15));
            Up("boost_xp", 4, "High-Score Multiplier", "Earn Proficiency Points faster on every haul and deposit.", "chart-line-up", 10, 4.5f, 102f, null,
                new Fx(Stat.XpMult, Op.Mul, 1.15));
        }

        static void BuildProficiencies()
        {
            // 7 Vertical Branches x 15 Nodes each = 105 distinct nodes (260+ total ranks!)
            // Layout per branch:
            //   Row 0 (col 1): Root node (1 pt)
            //   Row 1 (col 0,1,2): 3 diverging branch stems (1 pt each)
            //   Row 2 (col 0,1,2): NEW MECHANIC / core perk tier (2 pts)
            //   Row 3 (col 0,1,2): Deep scaling tier (2-3 pts)
            //   Row 4 (col 0,1,2): High-tier synergy tier (3 pts)
            //   Row 5 (col 0,2 = Capstone perks, col 1 = MASTERY DIAMOND!)

            // --- BRANCH 0: HANDS ---
            Node(0, 1, 0, "h_root", "Quick Fingers", "Start your bare-hand mastery: +35% hand grab power.", "hand", null, 3, 1, false, false, new Fx(Stat.HandPower, Op.Mul, 1.35));
            Node(0, 0, 1, "h_l1", "Wide Palm", "+25% bare-hand scoop power per rank.", "hand-grabbing", "h_root", 4, 1, false, false, new Fx(Stat.HandPower, Op.Mul, 1.25));
            Node(0, 1, 1, "h_c1", "Two-Handed Grip", "Hold Alt-Fire to charge a timed Two-Handed Grip! Release inside the gold zone for PERFECT GRIP bursts!", "hand-pointing", "h_root", 1, 1, true, false, new Fx(Stat.UTwoHandedGrip, Op.Set, 1));
            Node(0, 2, 1, "h_r1", "Rapid Flick", "+15% bare-hand grab speed per rank.", "lightning", "h_root", 4, 1, false, false, new Fx(Stat.HandSpeed, Op.Mul, 1.15));
            Node(0, 0, 2, "h_l2", "Token Magnet Palms", "+0.4m hand & tool reach per rank.", "arrows-out", "h_l1", 3, 2, false, false, new Fx(Stat.Reach, Op.Add, 0.4));
            Node(0, 1, 2, "h_c2", "Perfect Timing", "PERFECT GRIP pays +65% more tokens & charges Flow instantly.", "star-four", "h_c1", 3, 2, false, false, new Fx(Stat.HandGripBonus, Op.Add, 0.65));
            Node(0, 2, 2, "h_r2", "Arcade Rhythm", "+15% max Arcade Flow speed cap per rank.", "fire", "h_r1", 3, 2, false, false, new Fx(Stat.FlowCap, Op.Add, 0.15));
            Node(0, 0, 3, "h_l3", "Golden Touch", "+4% Jackpot Crit chance on every scoop.", "clover", "h_l2", 3, 2, false, false, new Fx(Stat.CritChance, Op.Add, 0.04));
            Node(0, 1, 3, "h_c3", "Double Scoop", "+50% hand grab power and +20% hand capacity.", "coins", "h_c2", 3, 2, false, false, new Fx(Stat.HandPower, Op.Mul, 1.5), new Fx(Stat.HandCap, Op.Mul, 1.2));
            Node(0, 2, 3, "h_r3", "Fever Fingers", "+12% Proficiency XP earned from every haul.", "sparkle", "h_r2", 3, 2, false, false, new Fx(Stat.XpMult, Op.Mul, 1.12));
            Node(0, 0, 4, "h_l4", "Alloy Polish", "+7% Credit value on all banked tokens.", "trophy", "h_l3", 3, 3, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.07));
            Node(0, 1, 4, "h_c4", "Overdrive Grip", "Perfect Grip bursts scale massively with your Grip Bonus!", "lightning", "h_c3", 2, 3, true, false, new Fx(Stat.HandGripBonus, Op.Mul, 1.6));
            Node(0, 2, 4, "h_r4", "Unstoppable Combo", "Arcade Flow decays 35% slower per rank.", "clock", "h_r3", 2, 3, false, false, new Fx(Stat.FlowDecay, Op.Mul, 0.65));
            Node(0, 0, 5, "h_cap1", "Pinball Reflexes", "+18% global tool speed & move speed.", "person-simple-run", "h_l4", 1, 4, false, false, new Fx(Stat.HandSpeed, Op.Mul, 1.18), new Fx(Stat.ShovelSpeed, Op.Mul, 1.18), new Fx(Stat.MoveSpeed, Op.Add, 0.14));
            Node(0, 1, 5, "h_mast", "Can't Stop, Won't Stop", "HANDS MASTERY: 3x Hand Power, +40% Flow Cap & +18% Token Value!", "trophy", "h_c4", 1, 5, true, true, new Fx(Stat.HandPower, Op.Mul, 3.0), new Fx(Stat.FlowCap, Op.Add, 0.4), new Fx(Stat.PayoutMult, Op.Mul, 1.18));

            // --- BRANCH 1: SHOVEL ---
            Node(1, 1, 0, "s_root", "Deep Scoop", "+35% Shovel scoop power per rank.", "shovel", null, 3, 1, false, false, new Fx(Stat.ShovelPower, Op.Mul, 1.35));
            Node(1, 0, 1, "s_l1", "Wide Lip", "+0.22m Shovel crater radius per rank.", "arrows-out-line-horizontal", "s_root", 4, 1, false, false, new Fx(Stat.ShovelRadius, Op.Add, 0.22));
            Node(1, 1, 1, "s_c1", "Power Scoop", "Hold primary fire with the Shovel to surge into booming Power Scoops!", "hammer", "s_root", 1, 2, true, false, new Fx(Stat.UPowerScoop, Op.Set, 1));
            Node(1, 2, 1, "s_r1", "Quick Thrust", "+14% Shovel swing speed per rank.", "lightning", "s_root", 4, 1, false, false, new Fx(Stat.ShovelSpeed, Op.Mul, 1.14));
            Node(1, 0, 2, "s_l2", "Impact Spread", "+30% Shovel power & wider blast craters.", "arrows-out", "s_l1", 3, 2, false, false, new Fx(Stat.ShovelPower, Op.Mul, 1.30), new Fx(Stat.ShovelRadius, Op.Add, 0.15));
            Node(1, 1, 2, "s_c2", "Jackhammer", "Press Alt-Fire with the Shovel for a seismic JACKHAMMER slam!", "fire", "s_c1", 1, 2, true, false, new Fx(Stat.UJackhammer, Op.Set, 1));
            Node(1, 2, 2, "s_r2", "Avalanche Edge", "+35% Shovel haul bonus per rank.", "caret-double-down", "s_r1", 3, 2, false, false, new Fx(Stat.ShovelPower, Op.Mul, 1.35));
            Node(1, 0, 3, "s_l3", "Aftershock", "Heavy Jackhammer strikes trigger a SECOND seismic shockwave patch! Radius +15%.", "sparkle", "s_l2", 1, 3, true, false, new Fx(Stat.UAftershock, Op.Set, 1), new Fx(Stat.ShovelRadius, Op.Mul, 1.15));
            Node(1, 1, 3, "s_c3", "Seismic Force", "+80% Jackhammer slam multiplier per rank.", "hammer", "s_c2", 3, 2, false, false, new Fx(Stat.JackhammerPower, Op.Add, 0.8));
            Node(1, 2, 3, "s_r3", "Gold Rush Edge", "+7% Token Value when banking hauls.", "coins", "s_r2", 3, 2, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.07));
            Node(1, 0, 4, "s_l4", "Trench Breaker", "+45% Shovel scoop power per rank.", "shovel", "s_l3", 3, 3, false, false, new Fx(Stat.ShovelPower, Op.Mul, 1.45));
            Node(1, 1, 4, "s_c4", "Pneumatic Surge", "Faster Jackhammer recharge and +50% slam power.", "lightning", "s_c3", 2, 3, false, false, new Fx(Stat.JackhammerPower, Op.Mul, 1.5), new Fx(Stat.ShovelSpeed, Op.Mul, 1.15));
            Node(1, 2, 4, "s_r4", "Crater Crit", "+5% Crit Jackpot chance and +0.4x Crit Multiplier.", "clover", "s_r3", 2, 3, false, false, new Fx(Stat.CritChance, Op.Add, 0.05), new Fx(Stat.CritMult, Op.Add, 0.4));
            Node(1, 0, 5, "s_cap1", "Earthshaker", "+0.8m Shovel radius & +60% Shovel power.", "arrows-out", "s_l4", 1, 4, false, false, new Fx(Stat.ShovelRadius, Op.Add, 0.8), new Fx(Stat.ShovelPower, Op.Mul, 1.6));
            Node(1, 1, 5, "s_mast", "Percussive Maintenance", "SHOVEL MASTERY: 3x Shovel & Jackhammer Power + massive Aftershock craters!", "trophy", "s_c4", 1, 5, true, true, new Fx(Stat.ShovelPower, Op.Mul, 3.0), new Fx(Stat.JackhammerPower, Op.Mul, 2.2));

            // --- BRANCH 2: MAGNET ---
            Node(2, 1, 0, "m_root", "Neodymium Core", "+35% Magnet pull power per rank.", "magnet", null, 3, 1, false, false, new Fx(Stat.MagnetPower, Op.Mul, 1.35));
            Node(2, 0, 1, "m_l1", "Flux Field", "+0.55m Magnet pull reach & cone width.", "arrows-out", "m_root", 4, 1, false, false, new Fx(Stat.MagnetRadius, Op.Add, 0.55));
            Node(2, 1, 1, "m_c1", "Tesla Arc", "Alt-Fire shoots crackling Cyan Chain Lightning across huge canyons of tokens!", "lightning", "m_root", 1, 2, true, false, new Fx(Stat.UTeslaArc, Op.Set, 1));
            Node(2, 2, 1, "m_r1", "Swirl Velocity", "+30% Magnet pull rate per rank.", "arrow-clockwise", "m_root", 4, 1, false, false, new Fx(Stat.MagnetPower, Op.Mul, 1.30));
            Node(2, 0, 2, "m_l2", "Wide Polarity", "+0.75m Magnet reach & +0.4m global tool reach.", "binoculars", "m_l1", 3, 2, false, false, new Fx(Stat.MagnetRadius, Op.Add, 0.75), new Fx(Stat.Reach, Op.Add, 0.4));
            Node(2, 1, 2, "m_c2", "Arc Splitter", "+2 extra Chain Lightning jumps per rank.", "sparkle", "m_c1", 3, 2, false, false, new Fx(Stat.MagnetChain, Op.Add, 2));
            Node(2, 2, 2, "m_r2", "Eddy Current", "+35% Magnet & Vortex pull power per rank.", "tornado", "m_r1", 3, 2, false, false, new Fx(Stat.MagnetPower, Op.Mul, 1.35), new Fx(Stat.VortexPower, Op.Mul, 1.35));
            Node(2, 0, 3, "m_l3", "Attractor Pulse", "+45% Magnet power & +12% XP per rank.", "chart-line-up", "m_l2", 3, 2, false, false, new Fx(Stat.MagnetPower, Op.Mul, 1.45), new Fx(Stat.XpMult, Op.Mul, 1.12));
            Node(2, 1, 3, "m_c3", "High Voltage", "Tesla Arc surges pull 55% more tokens per lightning jump.", "lightning", "m_c2", 3, 2, false, false, new Fx(Stat.MagnetPower, Op.Mul, 1.55));
            Node(2, 2, 3, "m_r3", "Vortex Grenade", "Alt-Fire on Cyclone Vortex launches an imploding Vortex Grenade!", "star-four", "m_r2", 1, 3, true, false, new Fx(Stat.UVortexGrenade, Op.Set, 1));
            Node(2, 0, 4, "m_l4", "Superconductor", "+55% Magnet & Vortex pull power per rank.", "magnet", "m_l3", 3, 3, false, false, new Fx(Stat.MagnetPower, Op.Mul, 1.55), new Fx(Stat.VortexPower, Op.Mul, 1.55));
            Node(2, 1, 4, "m_c4", "Storm Conduit", "+3 Chain Lightning jumps & +1.5m Magnet radius.", "fire", "m_c3", 2, 3, false, false, new Fx(Stat.MagnetChain, Op.Add, 3), new Fx(Stat.MagnetRadius, Op.Add, 1.5));
            Node(2, 2, 4, "m_r4", "Singularity Pull", "+1.2m Vortex radius & +65% Vortex power.", "tornado", "m_r3", 2, 3, false, false, new Fx(Stat.VortexRadius, Op.Add, 1.2), new Fx(Stat.VortexPower, Op.Mul, 1.65));
            Node(2, 0, 5, "m_cap1", "Magnetic Monsoon", "+2.5m Magnet & Vortex radius!", "arrows-out", "m_l4", 1, 4, false, false, new Fx(Stat.MagnetRadius, Op.Add, 2.5), new Fx(Stat.VortexRadius, Op.Add, 2.5));
            Node(2, 1, 5, "m_mast", "Magnetic Personality", "MAGNET MASTERY: 3x Magnet & Vortex Power + 5 extra Tesla Arcs!", "trophy", "m_c4", 1, 5, true, true, new Fx(Stat.MagnetPower, Op.Mul, 3.0), new Fx(Stat.VortexPower, Op.Mul, 2.5), new Fx(Stat.MagnetChain, Op.Add, 5));

            // --- BRANCH 3: BAGS ---
            Node(3, 1, 0, "b_root", "Deep Pockets", "+18% Bag capacity per rank.", "bag", null, 3, 1, false, false, new Fx(Stat.BagCap, Op.Mul, 1.18));
            Node(3, 0, 1, "b_l1", "Reinforced Seams", "+18% Bag capacity per rank.", "shopping-bag", "b_root", 4, 1, false, false, new Fx(Stat.BagCap, Op.Mul, 1.18));
            Node(3, 1, 1, "b_c1", "Overflow Auto-Pump", "Unlocks Pocket Auto-Pump: periodically beams a trickle of tokens straight from your bag to the bank!", "arrows-in", "b_root", 1, 2, true, false, new Fx(Stat.UAutoPump, Op.Set, 1), new Fx(Stat.AutoPumpRate, Op.Add, 0.05));
            Node(3, 2, 1, "b_r1", "Featherweight Pack", "+7% Move speed per rank while hauling full bags.", "person-simple-run", "b_root", 4, 1, false, false, new Fx(Stat.MoveSpeed, Op.Add, 0.07));
            Node(3, 0, 2, "b_l2", "Stack Packing", "+22% Bag capacity per rank.", "archive", "b_l1", 3, 2, false, false, new Fx(Stat.BagCap, Op.Mul, 1.22));
            Node(3, 1, 2, "b_c2", "Rapid Pump Cycle", "Auto-Pump triggers 1.0s faster per rank (down to 6s).", "clock", "b_c1", 3, 2, false, false, new Fx(Stat.AutoPumpInterval, Op.Add, -1.0));
            Node(3, 2, 2, "b_r2", "Hauler Stride", "+10% Jump height & +30% Bank speed.", "arrow-fat-up", "b_r1", 3, 2, false, false, new Fx(Stat.JumpPower, Op.Add, 0.10), new Fx(Stat.BankSpeed, Op.Mul, 1.30));
            Node(3, 0, 3, "b_l3", "Hyper-Compression", "+24% Bag capacity per rank.", "bag", "b_l2", 3, 2, false, false, new Fx(Stat.BagCap, Op.Mul, 1.24));
            Node(3, 1, 3, "b_c3", "Turbo Siphon", "Auto-Pump banks +2.5% more of your bag each cycle (up to 28%).", "lightning", "b_c2", 3, 2, false, false, new Fx(Stat.AutoPumpRate, Op.Add, 0.025));
            Node(3, 2, 3, "b_r3", "Bulk Bonus", "+7% Token Value per rank.", "coins", "b_r2", 3, 2, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.07));
            Node(3, 0, 4, "b_l4", "Vault Liner", "+26% Bag capacity per rank.", "tote", "b_l3", 3, 3, false, false, new Fx(Stat.BagCap, Op.Mul, 1.26));
            Node(3, 1, 4, "b_c4", "Steady Stream", "Auto-Pump banks +3% more per cycle & triggers 0.8s faster.", "arrows-in", "b_c3", 2, 3, false, false, new Fx(Stat.AutoPumpRate, Op.Add, 0.03), new Fx(Stat.AutoPumpInterval, Op.Add, -0.8));
            Node(3, 2, 4, "b_r4", "Heavy Tipper", "+5% Crit Jackpot chance & +9% Token Value.", "clover", "b_r3", 2, 3, false, false, new Fx(Stat.CritChance, Op.Add, 0.05), new Fx(Stat.PayoutMult, Op.Mul, 1.09));
            Node(3, 0, 5, "b_cap1", "Bottomless Duffel", "+45% Bag Capacity!", "bag", "b_l4", 1, 4, false, false, new Fx(Stat.BagCap, Op.Mul, 1.45));
            Node(3, 1, 5, "b_mast", "Emotionally Attached", "BAGS MASTERY: +65% Bag Capacity + Max-Efficiency Auto-Pump!", "trophy", "b_c4", 1, 5, true, true, new Fx(Stat.BagCap, Op.Mul, 1.65), new Fx(Stat.AutoPumpRate, Op.Add, 0.06));

            // --- BRANCH 4: DEPOSITS ---
            Node(4, 1, 0, "d_root", "Quick Count", "+40% Deposit banking speed per rank.", "calculator", null, 3, 1, false, false, new Fx(Stat.BankSpeed, Op.Mul, 1.40));
            Node(4, 0, 1, "d_l1", "Mint Polish", "+7% Token Value per rank.", "coins", "d_root", 4, 1, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.07));
            Node(4, 1, 1, "d_c1", "Turbo Tray", "+55% Deposit counter throughput per rank.", "bank", "d_root", 3, 1, false, false, new Fx(Stat.BankSpeed, Op.Mul, 1.55));
            Node(4, 2, 1, "d_r1", "Jackpot Odds", "+3.5% Deposit Jackpot Crit chance per rank.", "clover", "d_root", 4, 1, false, false, new Fx(Stat.CritChance, Op.Add, 0.035));
            Node(4, 0, 2, "d_l2", "Token Valuation", "+8% Token Value per rank.", "chart-bar", "d_l1", 3, 2, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.08));
            Node(4, 1, 2, "d_c2", "Multi-Hopper Network", "+1 max deployable Portable Hopper & +50% Bank speed.", "archive", "d_c1", 2, 2, true, false, new Fx(Stat.HopperLimit, Op.Add, 1), new Fx(Stat.BankSpeed, Op.Mul, 1.5));
            Node(4, 2, 2, "d_r2", "High-Roller Crits", "+0.45x Crit Jackpot payout multiplier.", "sparkle", "d_r1", 3, 2, false, false, new Fx(Stat.CritMult, Op.Add, 0.45));
            Node(4, 0, 3, "d_l3", "Arcade Dividend", "+9% Token Value & +12% XP on every deposit.", "chart-line-up", "d_l2", 3, 2, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.09), new Fx(Stat.XpMult, Op.Mul, 1.12));
            Node(4, 1, 3, "d_c3", "Instant Wire", "2x Deposit speed per rank.", "lightning", "d_c2", 3, 2, false, false, new Fx(Stat.BankSpeed, Op.Mul, 2.0));
            Node(4, 2, 3, "d_r3", "Fever Triggers", "+25% Fever & Jackpot Boost potency.", "fire", "d_r2", 3, 2, false, false, new Fx(Stat.BoostPower, Op.Add, 0.25));
            Node(4, 0, 4, "d_l4", "Golden Ledger", "+10% Token Value per rank.", "coins", "d_l3", 3, 3, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.10));
            Node(4, 1, 4, "d_c4", "Wormhole Relay", "+2 Portable Hoppers & 2.2x Bank speed.", "bank", "d_c3", 2, 3, false, false, new Fx(Stat.HopperLimit, Op.Add, 2), new Fx(Stat.BankSpeed, Op.Mul, 2.2));
            Node(4, 2, 4, "d_r4", "Endless Fever", "+8s Boost duration & +0.6x Crit multiplier.", "clock", "d_r3", 2, 3, false, false, new Fx(Stat.BoostTime, Op.Add, 8.0), new Fx(Stat.CritMult, Op.Add, 0.6));
            Node(4, 0, 5, "d_cap1", "Banker's Vault", "+22% Token Value on all deposits!", "coins", "d_l4", 1, 4, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.22));
            Node(4, 1, 5, "d_mast", "Cash Flow", "DEPOSITS MASTERY: 5x Deposit Speed, +22% Token Value & +12% Crit Chance!", "trophy", "d_c4", 1, 5, true, true, new Fx(Stat.BankSpeed, Op.Mul, 5.0), new Fx(Stat.PayoutMult, Op.Mul, 1.22), new Fx(Stat.CritChance, Op.Add, 0.12));

            // --- BRANCH 5: UTILITY ---
            Node(5, 1, 0, "u_root", "Arcade Hustle", "+9% Movement speed & +10% XP gain.", "person-simple-run", null, 3, 1, false, false, new Fx(Stat.MoveSpeed, Op.Add, 0.09), new Fx(Stat.XpMult, Op.Mul, 1.10));
            Node(5, 0, 1, "u_l1", "Flow State", "+18% max Arcade Flow speed bonus per rank.", "fire", "u_root", 4, 1, false, false, new Fx(Stat.FlowCap, Op.Add, 0.18));
            Node(5, 1, 1, "u_c1", "Sweeper Drone Mod", "+35% Sweeper Bot haul power & +8% Move speed!", "drone", "u_root", 2, 2, true, false, new Fx(Stat.BotPower, Op.Mul, 1.35), new Fx(Stat.MoveSpeed, Op.Add, 0.08));
            Node(5, 2, 1, "u_r1", "Spring Soles", "+14% Jump height & +0.5m tool reach.", "arrow-fat-up", "u_root", 4, 1, false, false, new Fx(Stat.JumpPower, Op.Add, 0.14), new Fx(Stat.Reach, Op.Add, 0.5));
            Node(5, 0, 2, "u_l2", "Extended Groove", "+6s Fever & Boost duration per rank.", "clock", "u_l1", 3, 2, false, false, new Fx(Stat.BoostTime, Op.Add, 6.0));
            Node(5, 1, 2, "u_c2", "Drone Overclock", "+55% Sweeper Bot haul power & +20% flight speed.", "bird", "u_c1", 3, 2, false, false, new Fx(Stat.BotPower, Op.Mul, 1.55), new Fx(Stat.BotSpeed, Op.Add, 0.2));
            Node(5, 2, 2, "u_r2", "Thruster Boosters", "+20% Jump height & +10% Move speed across deep terraces.", "arrow-fat-line-up", "u_r1", 2, 2, false, false, new Fx(Stat.JumpPower, Op.Add, 0.20), new Fx(Stat.MoveSpeed, Op.Add, 0.10));
            Node(5, 0, 3, "u_l3", "XP Surge", "+14% Proficiency XP gain per rank.", "star-four", "u_l2", 3, 2, false, false, new Fx(Stat.XpMult, Op.Mul, 1.14));
            Node(5, 1, 3, "u_c3", "Twin Interns", "+2 Arcade Sweeper Bots & +45% Bot capacity.", "drone", "u_c2", 3, 2, false, false, new Fx(Stat.BotCount, Op.Add, 2), new Fx(Stat.BotPower, Op.Mul, 1.45));
            Node(5, 2, 3, "u_r3", "Turbo Thrusters", "+12% Move speed & +22% Boost power.", "lightning", "u_r2", 3, 2, false, false, new Fx(Stat.MoveSpeed, Op.Add, 0.12), new Fx(Stat.BoostPower, Op.Add, 0.22));
            Node(5, 0, 4, "u_l4", "Combo Fever", "+30% Flow cap & slower Flow decay.", "fire", "u_l3", 2, 3, false, false, new Fx(Stat.FlowCap, Op.Add, 0.30), new Fx(Stat.FlowDecay, Op.Mul, 0.72));
            Node(5, 1, 4, "u_c4", "Bot Swarm AI", "+70% Sweeper Bot haul power per rank.", "drone", "u_c3", 3, 3, false, false, new Fx(Stat.BotPower, Op.Mul, 1.70));
            Node(5, 2, 4, "u_r4", "All-Star Runner", "+1.2m Reach & +18% XP gain.", "sparkle", "u_r3", 2, 3, false, false, new Fx(Stat.Reach, Op.Add, 1.2), new Fx(Stat.XpMult, Op.Mul, 1.18));
            Node(5, 0, 5, "u_cap1", "Arcade Legend", "+50% Boost power & +15s Boost duration!", "star-four", "u_l4", 1, 4, false, false, new Fx(Stat.BoostPower, Op.Add, 0.5), new Fx(Stat.BoostTime, Op.Add, 15.0));
            Node(5, 1, 5, "u_mast", "Unpaid Interns", "UTILITY MASTERY: +4 Sweeper Bots & 3x Bot Power!", "trophy", "u_c4", 1, 5, true, true, new Fx(Stat.BotCount, Op.Add, 4), new Fx(Stat.BotPower, Op.Mul, 3.0));

            // --- BRANCH 6: CHUTES (supercharges restored Wall Chutes, Conveyors & Floor Drains!) ---
            Node(6, 1, 0, "c_root", "Greased Chutes", "+30% restored Wall Chute suction & +18% Deposit speed per rank.", "arrow-elbow-right-down", null, 3, 1, false, false, new Fx(Stat.ChuteSuction, Op.Mul, 1.30), new Fx(Stat.BankSpeed, Op.Mul, 1.18));
            Node(6, 0, 1, "c_l1", "Wide Funnels", "+38% Wall Chute suction throughput per rank.", "arrows-in", "c_root", 4, 1, false, false, new Fx(Stat.ChuteSuction, Op.Mul, 1.38));
            Node(6, 1, 1, "c_c1", "Conveyor Sync", "+35% restored Conveyor Rail throughput & +20% Chute suction.", "caret-double-right", "c_root", 3, 2, false, false, new Fx(Stat.ConveyorRate, Op.Mul, 1.35), new Fx(Stat.ChuteSuction, Op.Mul, 1.20));
            Node(6, 2, 1, "c_r1", "Chute Credit Bonus", "+6% Token Value across the whole palace.", "coins", "c_root", 4, 1, false, false, new Fx(Stat.PayoutMult, Op.Mul, 1.06));
            Node(6, 0, 2, "c_l2", "Vacuum Turbines", "+35% Wall Chute drain speed per rank.", "tornado", "c_l1", 3, 2, false, false, new Fx(Stat.ChuteSuction, Op.Mul, 1.35));
            Node(6, 1, 2, "c_c2", "Overclocked Belts", "+38% Conveyor Rail throughput per rank.", "lightning", "c_c1", 3, 2, false, false, new Fx(Stat.ConveyorRate, Op.Mul, 1.38));
            Node(6, 2, 2, "c_r2", "Floor Drain Mastery", "+35% restored Sub-Floor Vortex Drain & Conveyor throughput.", "gear", "c_r1", 2, 2, false, false, new Fx(Stat.GantryRate, Op.Mul, 1.35), new Fx(Stat.ConveyorRate, Op.Mul, 1.20));
            Node(6, 0, 3, "c_l3", "Multi-Floor Pipe", "+38% Wall Chute suction per rank.", "arrow-elbow-right-down", "c_l2", 3, 2, false, false, new Fx(Stat.ChuteSuction, Op.Mul, 1.38));
            Node(6, 1, 3, "c_c3", "Neon Express Track", "+40% Conveyor Rail throughput per rank.", "caret-double-right", "c_c2", 3, 2, false, false, new Fx(Stat.ConveyorRate, Op.Mul, 1.40));
            Node(6, 2, 3, "c_r3", "Drain Overdrive", "+42% Payout Drain throughput per rank.", "sparkle", "c_r2", 3, 2, false, false, new Fx(Stat.GantryRate, Op.Mul, 1.42));
            Node(6, 0, 4, "c_l4", "Suction Cascade", "+38% Wall Chute passive suction per rank.", "tornado", "c_l3", 2, 3, false, false, new Fx(Stat.ChuteSuction, Op.Mul, 1.38));
            Node(6, 1, 4, "c_c4", "Hyper-Loop Belt", "+40% Conveyor throughput per rank.", "lightning", "c_c3", 2, 3, false, false, new Fx(Stat.ConveyorRate, Op.Mul, 1.40));
            Node(6, 2, 4, "c_r4", "Wormhole Conduit", "+42% Sub-Floor Drain & Gantry rate per rank.", "star-four", "c_r3", 2, 3, true, false, new Fx(Stat.GantryRate, Op.Mul, 1.42));
            Node(6, 0, 5, "c_cap1", "Mega Drain", "1.65x Chute & Conveyor rate!", "arrow-elbow-right-down", "c_l4", 1, 4, false, false, new Fx(Stat.ChuteSuction, Op.Mul, 1.65), new Fx(Stat.ConveyorRate, Op.Mul, 1.65));
            Node(6, 1, 5, "c_mast", "Down the Token Hole", "CHUTES MASTERY: 1.85x Chute, Conveyor & Floor Drain Automation!", "trophy", "c_c4", 1, 5, true, true, new Fx(Stat.ChuteSuction, Op.Mul, 1.85), new Fx(Stat.ConveyorRate, Op.Mul, 1.85), new Fx(Stat.GantryRate, Op.Mul, 1.85));
        }

        static void BuildRelics()
        {
            void R(string id, string name, string lore, int floor, Fx fx) =>
                Relics.Add(new RelicDef { index = Relics.Count, id = id, name = name, lore = lore, floor = floor, fx = fx });

            R("joystick",  "Golden Ball-Top Joystick", "The original owner's tournament stick from 1984.", 0, new Fx(Stat.HandPower, Op.Mul, 1.25));
            R("tickets",   "Endless Brass Ticket Roll", "Stamped 'REDEEM FOR 1,000,000 PRIZES' — never tore once.", 0, new Fx(Stat.PayoutMult, Op.Mul, 1.12));
            R("cartridge", "Gold Competition Cartridge", "Only three were minted. One fell down Penny Alley.", 1, new Fx(Stat.XpMult, Op.Mul, 1.15));
            R("bumper",    "Chrome Pinball Bumper", "Still hums when a heavy shovel strikes nearby.", 1, new Fx(Stat.ShovelPower, Op.Mul, 1.30));
            R("headset",   "Retro Arcade Headset", "Pumps synth-funk directly into your Flow state.", 2, new Fx(Stat.FlowCap, Op.Add, 0.25));
            R("neon",      "Vintage Neon Star Tube", "Charged with pure Quarter-Deck plasma.", 2, new Fx(Stat.MagnetPower, Op.Mul, 1.30));
            R("key",       "Vault Master Key", "Opens the express relay circuits faster than any card.", 3, new Fx(Stat.BankSpeed, Op.Mul, 1.50));
            R("chip",      "Platinum High-Roller Chip", "Heavy enough to bend a brass tray.", 3, new Fx(Stat.BagCap, Op.Mul, 1.20));
            R("trophy",    "1987 High-Score Cup", "Engraved with 'AAA' at the top of the leaderboard.", 4, new Fx(Stat.BotPower, Op.Mul, 1.45));
            R("founder",   "Founder's Crown Token", "Token #000,000,001 — the first token ever dropped into the Colossus.", 5, new Fx(Stat.VortexPower, Op.Mul, 1.50));
        }

        static void BuildAchievements()
        {
            void A(string id, string name, string desc, double goal, Func<GameState, double> val) =>
                Achievements.Add(new Achievement { id = id, name = name, desc = desc, goal = goal, value = val });

            A("first_token",   "Pocket Change",             "Pick up your very first arcade token.", 1, s => s.collected);
            A("bank_1k",       "An Honest Day's Work",      "Bank 1,000 arcade tokens.", 1_000, s => s.banked);
            A("bank_100k",     "Change Management",         "Bank 100,000 arcade tokens.", 100_000, s => s.banked);
            A("bank_10m",      "A Small Fortune",           "Bank 10,000,000 arcade tokens.", 10_000_000, s => s.banked);
            A("bank_250m",     "This Is Getting Heavy",     "Bank 250,000,000 arcade tokens.", 250_000_000, s => s.banked);
            A("bank_1b",       "One Billion Tokens",        "Collect and bank all 1,000,000,000 tokens to empty the Coin-Pusher Colossus!", VaultLayout.TotalTokens, s => s.banked);
            A("first_prof",    "Invest in Yourself",        "Learn your first Proficiency node.", 1, s => s.nodesLearned);
            A("prof_100",      "Highly Overqualified",      "Spend 100 Proficiency Points in a single run.", 100, s => s.pointsSpent);
            A("m_hands",       "Can't Stop, Won't Stop",    "Unlock the Hands Mastery keystone.", 1, s => s.NodeLvl("h_mast"));
            A("m_shovel",      "Percussive Maintenance",    "Unlock the Shovel Mastery keystone.", 1, s => s.NodeLvl("s_mast"));
            A("m_magnet",      "Magnetic Personality",      "Unlock the Magnet Mastery keystone.", 1, s => s.NodeLvl("m_mast"));
            A("m_bags",        "Emotionally Attached",      "Unlock the Bags Mastery keystone.", 1, s => s.NodeLvl("b_mast"));
            A("m_deposits",    "Cash Flow",                 "Unlock the Deposits Mastery keystone.", 1, s => s.NodeLvl("d_mast"));
            A("m_utility",     "Unpaid Interns",            "Unlock the Utility Mastery keystone.", 1, s => s.NodeLvl("u_mast"));
            A("m_chutes",      "Down the Token Hole",       "Unlock the Chutes Mastery keystone.", 1, s => s.NodeLvl("c_mast"));
            A("deep_vault",    "Gaining Perspective",       "Open every gate and reach the Payout Trough (S6).", 5, s => s.Get("deepest_floor"));
            A("leg_day",       "Leg Day, Apparently",       "Climb from Floor 6 to the Mezzanine using only the stairs!", 1, s => s.Get("leg_day"));
            A("relics_all",    "Arcade Archivist",          "Uncover all 10 buried Arcade Relics.", 10, s => s.relics.Count);
            A("flow_master",   "In The Arcade Zone",        "Reach 100% Arcade Flow streak.", 1, s => s.Get("max_flow"));
            A("speedrun",      "Time Is Tokens",            "Empty all 1,000,000,000 tokens in under 180 minutes.", 1, s => s.Get("speedrun"));
        }

        static void BuildTasks()
        {
            void T(string id, string text, string icon, double goal, Func<GameState, double> prog) =>
                Tasks.Add(new TaskDef { id = id, text = text, icon = icon, goal = goal, progress = prog });

            T("t0",  "Step onto the Token Pile and scoop with [FIRE]", "hand", 12, s => s.collected);
            T("t1",  "Bring tokens to the Deposit Station and press [USE]", "bank", 20, s => s.banked);
            T("t2",  "Open Upgrades [SHOP] and buy Grip Gloves or a Pouch", "shopping-bag", 1, s => s.upgradesBought);
            T("t3",  "Open Proficiencies [TREE] and learn your first skill", "sparkle", 1, s => s.nodesLearned);
            T("t4",  "Unlock the Power Scoop Shovel in Upgrades [SHOP]", "shovel", 1, s => s.Lvl("u_shovel"));
            T("t5",  "Buy a Shelf Gate Key and step down to the Pachinko Pin Shelf (S2)", "map-trifold", 1, s => s.Get("deepest_floor"));
            T("t6",  "Restore the Gutter Chutes in Upgrades [SHOP]", "arrow-elbow-right-down", 1, s => s.Lvl("vault_chutes"));
            T("t7",  "Unlock the Horseshoe Magnet (Slot 3)", "magnet", 1, s => s.Lvl("u_magnet"));
            T("t8",  "Restore Token Elevators & Deploy a Sweeper Bot", "drone", 1, s => s.Lvl("bot_fleet"));
            T("t9",  "Unlock the Portable Pocket Hopper (Slot 4) and place it!", "bank", 1, s => s.Get("hoppers_placed"));
            T("t10", "Open the next gate: down to the Spinner Shelf (S3)", "map-trifold", 2, s => s.Get("deepest_floor"));
            T("t11", "Restore Conveyor Rails & reach the Pin Run (S4)", "caret-double-right", 3, s => s.Get("deepest_floor"));
            T("t12", "Unlock the Cyclone Vortex Cannon (Slot 5)!", "tornado", 1, s => s.Lvl("u_vortex"));
            T("t13", "Reach Bumper Alley (S5) & open the Payout Drains", "gear", 4, s => s.Get("deepest_floor"));
            T("t14", "Uncover the Payout Trough (S6) & the PAYOUT SLOT!", "trophy", 5, s => s.Get("deepest_floor"));
            T("t15", "Clear every last token of the 1,000,000,000 Colossus!", "coins", VaultLayout.TotalTokens, s => s.banked);
        }

        public static string StatName(Stat s) => s switch
        {
            Stat.HandPower => "Hand Scoop",
            Stat.HandSpeed => "Grab Speed",
            Stat.HandGripBonus => "Perfect Grip Bonus",
            Stat.ShovelPower => "Shovel Scoop",
            Stat.ShovelRadius => "Crater Width",
            Stat.ShovelSpeed => "Swing Speed",
            Stat.JackhammerPower => "Jackhammer Force",
            Stat.MagnetPower => "Magnet Pull",
            Stat.MagnetRadius => "Magnet Reach",
            Stat.MagnetChain => "Tesla Arc Jumps",
            Stat.VortexPower => "Vortex Suction",
            Stat.VortexRadius => "Vortex Width",
            Stat.BagCap => "Bag Capacity",
            Stat.HandCap => "Hand Carry",
            Stat.AutoPumpRate => "Auto-Pump Share",
            Stat.AutoPumpInterval => "Auto-Pump Cycle",
            Stat.BankSpeed => "Deposit Speed",
            Stat.PayoutMult => "Token Value",
            Stat.CritChance => "Jackpot Crit",
            Stat.CritMult => "Crit Payout",
            Stat.XpMult => "Proficiency XP",
            Stat.HopperLimit => "Pocket Hoppers",
            Stat.MoveSpeed => "Move Speed",
            Stat.JumpPower => "Jump Height",
            Stat.Reach => "Tool Reach",
            Stat.FlowCap => "Max Flow Boost",
            Stat.FlowDecay => "Flow Decay",
            Stat.BoostPower => "Fever Power",
            Stat.BoostTime => "Fever Duration",
            Stat.BotCount => "Sweeper Bots",
            Stat.BotPower => "Bot Haul",
            Stat.BotSpeed => "Bot Speed",
            Stat.ChuteSuction => "Chute Suction",
            Stat.ConveyorRate => "Conveyor Rate",
            Stat.GantryRate => "Floor Drain Rate",
            Stat.UShovel => "Power Scoop Shovel",
            Stat.UMagnet => "Horseshoe Magnet",
            Stat.UHopper => "Pocket Hopper",
            Stat.UVortex => "Cyclone Vortex",
            Stat.UTwoHandedGrip => "Two-Handed Grip",
            Stat.UPowerScoop => "Power Scoop",
            Stat.UJackhammer => "Jackhammer Slam",
            Stat.UAftershock => "Aftershock",
            Stat.UTeslaArc => "Tesla Chain Arc",
            Stat.UJetpack => "Hover-Jet Thrusters",
            Stat.UAutoPump => "Pocket Auto-Pump",
            Stat.UVortexGrenade => "Vortex Grenade",
            Stat.UActiveChutes => "Gutter Chutes",
            Stat.UConveyors => "Conveyor Rails",
            Stat.ULifts => "Token Elevators",
            Stat.UFloorDrains => "Payout Drains",
            Stat.ShelvesOpen => "Open Shelves",
            _ => s.ToString()
        };

        public static string FormatStatValue(Stat s, double v) => s switch
        {
            Stat.HandPower or Stat.ShovelPower or Stat.BagCap or Stat.HandCap or Stat.BotPower => Num.Short(v) + " tok",
            Stat.MagnetPower or Stat.VortexPower or Stat.BankSpeed or Stat.ChuteSuction or Stat.ConveyorRate or Stat.GantryRate => Num.Short(v) + "/s",
            Stat.HandSpeed or Stat.ShovelSpeed => $"{v:0.00}/s",
            Stat.ShovelRadius or Stat.MagnetRadius or Stat.VortexRadius or Stat.Reach => $"{v:0.00}m",
            Stat.AutoPumpInterval or Stat.BoostTime => $"{v:0.0}s",
            Stat.AutoPumpRate or Stat.CritChance or Stat.FlowCap => Num.Pct(v),
            Stat.PayoutMult or Stat.CritMult or Stat.XpMult or Stat.JackhammerPower or Stat.HandGripBonus or Stat.BoostPower or Stat.MoveSpeed or Stat.JumpPower or Stat.BotSpeed => $"x{v:0.00}",
            Stat.FlowDecay => $"{Math.Round(v * 100)}%",
            Stat.MagnetChain or Stat.HopperLimit or Stat.BotCount or Stat.ShelvesOpen => Math.Round(v).ToString("N0"),
            _ => Num.Short(v)
        };

        public static string FxSummary(Fx[] fxs)
        {
            if (fxs == null || fxs.Length == 0) return "";
            var parts = new List<string>();
            foreach (var f in fxs)
            {
                string nm = StatName(f.stat);
                if (f.op == Op.Set) { parts.Add($"Unlocks {nm}"); continue; }
                if (f.op == Op.Mul)
                {
                    if (f.amount >= 2.0) parts.Add($"{nm} x{f.amount:0.##}");
                    else if (f.amount > 1.0) parts.Add($"{nm} +{Math.Round((f.amount - 1.0) * 100)}%");
                    else parts.Add($"{nm} -{Math.Round((1.0 - f.amount) * 100)}%");
                }
                else
                {
                    string sign = f.amount >= 0 ? "+" : "";
                    if (f.stat == Stat.AutoPumpRate || f.stat == Stat.CritChance || f.stat == Stat.FlowCap || f.stat == Stat.MoveSpeed || f.stat == Stat.JumpPower || f.stat == Stat.BotSpeed || f.stat == Stat.BoostPower)
                        parts.Add($"{nm} {sign}{Math.Round(f.amount * 100)}%");
                    else if (f.stat == Stat.AutoPumpInterval || f.stat == Stat.BoostTime)
                        parts.Add($"{nm} {sign}{f.amount:0.#}s");
                    else if (f.stat == Stat.ShovelRadius || f.stat == Stat.MagnetRadius || f.stat == Stat.VortexRadius || f.stat == Stat.Reach)
                        parts.Add($"{nm} {sign}{f.amount:0.##}m");
                    else if (f.stat == Stat.CritMult || f.stat == Stat.JackhammerPower || f.stat == Stat.HandGripBonus)
                        parts.Add($"{nm} {sign}{f.amount:0.##}x");
                    else
                        parts.Add($"{nm} {sign}{Num.Short(f.amount)}");
                }
            }
            return string.Join(" · ", parts);
        }

        public static string LiveDiff(GameState s, Fx[] fxs, Upgrade up = null, ProfNode node = null)
        {
            if (s == null || fxs == null || fxs.Length == 0) return "";
            var next = s.Preview(up, node);
            var lines = new List<string>();
            var seen = new HashSet<Stat>();
            foreach (var f in fxs)
            {
                if (!seen.Add(f.stat)) continue;
                string nm = StatName(f.stat);
                if (f.op == Op.Set)
                {
                    lines.Add(s.stats.Has(f.stat) ? $"{nm}: UNLOCKED" : $"UNLOCKS: {nm}");
                    continue;
                }
                double cur = s.stats[f.stat];
                double aft = next[f.stat];
                if (Math.Abs(aft - cur) < 1e-6)
                    lines.Add($"{nm}: {FormatStatValue(f.stat, cur)} (at cap)");
                else
                    lines.Add($"{nm}: {FormatStatValue(f.stat, cur)} >> {FormatStatValue(f.stat, aft)}");
            }
            return string.Join("\n", lines);
        }
    }
}
