using Unity.Mathematics;
using UnityEngine;

namespace OBT
{
    /// Single source of truth for every dimension of the Coin-Pusher Colossus (see docs/LEVEL_SPEC.md).
    /// The token-sized player lives inside a giant coin-pusher machine: six stepped pusher shelves
    /// (10 m deep, 4.5 m drops) descend toward the PAYOUT SLOT at the machine's front (+Z).
    /// Token pile domain: 64 m x 64 m (256x256 cells of 0.25 m). The Service Deck (start) sits behind it (-Z).
    public static class VaultLayout
    {
        public const int N = 256;
        public const float Cell = 0.25f;
        public const float Half = N * Cell * 0.5f; // 32m
        public const long TotalTokens = 1_000_000_000L;

        public const int Levels = 6;
        public const float FloorDrop = 4.5f;
        public const float CeilingY = 14.0f;

        // Service Deck (the operator platform behind the playfield, where the player starts)
        public const float LobbyFrontZ = -Half;      // -32
        public const float LobbyBackZ = -Half - 16f; // -48
        public const float LobbyHalfX = 16f;
        public const float LobbyCeil = 8.5f;

        /// Back edge of shelf l is ShelfZ[l]; its front ledge is ShelfZ[l + 1].
        public static readonly float[] ShelfZ = { -32f, -22f, -12f, -2f, 8f, 18f, 32f };
        public static readonly string[] LevelName = {
            "Coin Drop Shelf (S1)",
            "Pachinko Pin Shelf (S2)",
            "Spinner Shelf (S3)",
            "Pin Run Shelf (S4)",
            "Bumper Alley (S5)",
            "Payout Trough (S6)"
        };
        public static readonly string[] LevelCode = { "S1", "S2", "S3", "S4", "S5", "S6" };
        public static readonly double[] TierValue = { 1, 2, 4, 8, 16, 32 };

        public static float LevelY(int level) => -(level + 1) * FloorDrop;

        public static int Idx(int x, int y) => y * N + x;
        public static float2 CellPos(int x, int y) => new float2((x + 0.5f) * Cell - Half, (y + 0.5f) * Cell - Half);

        /// Shelf index under a pit Z coordinate.
        public static int ShelfAt(float z)
        {
            for (int l = Levels - 1; l > 0; l--) if (z >= ShelfZ[l]) return l;
            return 0;
        }

        /// Usable floor rectangle of a shelf (x0, x1, z0, z1), inset by `margin`.
        public static Vector4 ShelfRect(int l, float margin = 0f) =>
            new Vector4(-Half + margin, Half - margin, ShelfZ[l] + margin, ShelfZ[l + 1] - margin);

        // Key Service Deck hero locations
        public static readonly Vector3 DepositPos = new Vector3(-5.5f, 0f, -35.8f);
        public static readonly Vector3 KioskPos = new Vector3(6.0f, 0f, -35.8f);
        public static readonly Vector3 SpawnPos = new Vector3(0f, 0f, -38.5f);

        // ---- Walkable ramps: ramp l descends from the level above onto shelf l along +Z ----
        public static readonly float[] RampX = { -14.5f, 28.5f, -28.5f, 28.5f, -28.5f, 28.5f };
        public const float RampRun = 9f, RampHalfW = 1.25f;

        /// Top of ramp `level` (walking height of the level above) and its yaw (local +X runs downhill).
        public static void StairTransform(int level, out Vector3 topPos, out float yawDeg)
        {
            float yTop = level == 0 ? 0f : LevelY(level - 1);
            topPos = new Vector3(RampX[level], yTop, ShelfZ[level]);
            yawDeg = -90f;
        }

        // ---- Pushers: 8 m blocks sliding out of the riser at the back of every shelf ----
        public const float PusherH = 1.5f, PusherDepth = 4f, PusherMin = 0.6f, PusherStroke = 2.6f, PusherPeriod = 9f;
        public static readonly float[] PusherModuleX = { -20f, -12f, -4f, 4f, 12f, 20f };
        public const int PusherModules = 6;
        public const float PusherHalfW = 4f;
        /// Shelf 0 skips the module the level-0 ramp lands in.
        public static bool HasPusher(int level, int module) =>
            !(math.abs(PusherModuleX[module] - RampX[level]) < PusherHalfW + RampHalfW + 0.2f);
        /// Live front-face Z of every pusher, indexed [level * PusherModules + module] (driven by Pile, read by visuals and walking).
        public static readonly float[] PusherFace = InitFaces();
        static float[] InitFaces()
        {
            var f = new float[Levels * PusherModules];
            for (int l = 0; l < Levels; l++)
                for (int m = 0; m < PusherModules; m++) f[l * PusherModules + m] = PusherFaceAt(l, PusherPhase0(l, m));
            return f;
        }
        /// Starting phase (0..1) of each pusher so neighbours never move in lockstep.
        public static float PusherPhase0(int level, int module) => math.frac(0.37f * level + 0.29f * module);
        public static float PusherFaceAt(int level, float phase) =>
            ShelfZ[level] + PusherMin + PusherStroke * (0.5f - 0.5f * math.cos(2f * math.PI * phase));

        /// Top of a pusher block under (x, z), or -inf.
        public static float PusherTopAt(float x, float z)
        {
            if (z < LobbyFrontZ) return float.NegativeInfinity;
            int l = ShelfAt(z);
            for (int m = 0; m < PusherModules; m++)
                if (HasPusher(l, m) && math.abs(x - PusherModuleX[m]) <= PusherHalfW && z < PusherFace[l * PusherModules + m])
                    return LevelY(l) + PusherH;
            return float.NegativeInfinity;
        }

        /// The pusher whose block covers (x, z), if any: its live face Z and top Y.
        public static bool PusherAt(float x, float z, out float face, out float top)
        {
            face = top = 0f;
            if (z < LobbyFrontZ) return false;
            int l = ShelfAt(z);
            for (int m = 0; m < PusherModules; m++)
            {
                if (!HasPusher(l, m) || math.abs(x - PusherModuleX[m]) > PusherHalfW) continue;
                face = PusherFace[l * PusherModules + m];
                top = LevelY(l) + PusherH;
                return z < face;
            }
            return false;
        }

        // ---- Obstacles: pachinko pins and pop bumpers (block tokens and walking), floor spinners (flush) ----
        public const float PinR = 0.35f, PinH = 3.4f, BumperR = 1.2f, BumperH = 2.2f, SpinnerR = 1.6f;
        /// (x, z, level)
        public static readonly Vector3[] Pins = {
            new Vector3(-20f, -17.5f, 1), new Vector3(-10f, -17.5f, 1), new Vector3(0f, -17.5f, 1), new Vector3(10f, -17.5f, 1), new Vector3(20f, -17.5f, 1),
            new Vector3(-15f, -14.5f, 1), new Vector3(-5f, -14.5f, 1), new Vector3(5f, -14.5f, 1), new Vector3(15f, -14.5f, 1),
            new Vector3(-18f, 3f, 3), new Vector3(-6f, 3f, 3), new Vector3(6f, 3f, 3), new Vector3(18f, 3f, 3),
        };
        public static readonly Vector3[] Bumpers = {
            new Vector3(-10f, 13f, 4), new Vector3(10f, 13f, 4), new Vector3(0f, 14.5f, 4), new Vector3(-18f, 15.5f, 4), new Vector3(18f, 15.5f, 4),
        };
        public static readonly Vector3[] Spinners = {
            new Vector3(-12f, -7f, 2), new Vector3(0f, -5f, 2), new Vector3(12f, -7f, 2),
        };

        // ---- Machines ----
        static readonly float[] GutterZ = { -24f, -16f, -8f, 0f, 16f, 24f };

        /// Gutter chutes on the side glass walls: side 0 = east (+X), 1 = west (-X).
        public static void WallChuteTransform(int level, int side, out Vector3 pos, out float yawDeg)
        {
            float x = side == 0 ? Half - 0.6f : -Half + 0.6f;
            pos = new Vector3(x, LevelY(level) + 1.55f, GutterZ[level]);
            yawDeg = side == 0 ? -90f : 90f;
        }

        /// Token elevator pad on each shelf, on the side opposite that shelf's ramp.
        public static Vector3 LiftPos(int level)
        {
            float x = level == 0 ? 28.5f : -math.sign(RampX[level]) * 28.5f;
            return new Vector3(x, LevelY(level), ShelfZ[level] + 5f);
        }
        public static float LiftYaw(int level) => LiftPos(level).x > 0f ? -90f : 90f;

        // ---- Heroes ----
        public static readonly Vector3 WheelHub = new Vector3(0f, 6.5f, 31.0f);
        public static readonly Vector3 DropChuteTop = new Vector3(0f, CeilingY, -26f);
        public static readonly Vector3 DropChuteMouth = new Vector3(0f, CeilingY - 7.2f, -24.8f);
        public static readonly Vector3 PayoutSlot = new Vector3(0f, -27f, Half);

        /// Static structural floor under (x, z) inside the machine: shelf decks, ramps, pins and bumpers.
        public static float FloorAt(float x, float z)
        {
            int l = ShelfAt(z);
            float h = LevelY(l);
            // Walkable ramps from the level above
            for (int r = 0; r < Levels; r++)
            {
                StairTransform(r, out Vector3 sp, out float yaw);
                float rad = yaw * Mathf.Deg2Rad;
                float dx = x - sp.x, dz = z - sp.z;
                float lx = dx * Mathf.Cos(rad) - dz * Mathf.Sin(rad);
                float lz = dx * Mathf.Sin(rad) + dz * Mathf.Cos(rad);
                if (lx >= -0.6f && lx <= RampRun + 0.6f && Mathf.Abs(lz) <= RampHalfW)
                {
                    float sh = sp.y - Mathf.Clamp01(lx / RampRun) * FloorDrop;
                    if (sh > h) h = sh;
                }
            }
            foreach (var p in Pins)
                if ((x - p.x) * (x - p.x) + (z - p.y) * (z - p.y) < PinR * PinR) h = math.max(h, LevelY((int)p.z) + PinH);
            foreach (var b in Bumpers)
                if ((x - b.x) * (x - b.x) + (z - b.y) * (z - b.y) < BumperR * BumperR) h = math.max(h, LevelY((int)b.z) + BumperH);
            return h;
        }

        /// Structural elevation anywhere (Service Deck + machine, including the moving pusher tops).
        public static float StructuralGround(float x, float z)
        {
            if (z < LobbyFrontZ) return 0f;
            return math.max(FloorAt(x, z), PusherTopAt(x, z));
        }

        /// Value tier (and alloy) of a token: every shelf holds its own alloy, x1 on S1 up to x32 in the Payout Trough.
        /// Keep in sync with PilePose.shader and PileUnder.shader.
        public static int TierAt(float z) => z < LobbyFrontZ ? 0 : ShelfAt(z);

        /// Cumulative share of the starting heap held by shelves S1..S6, used by the economy solver.
        /// Pile.Fill logs the live numbers; update these if the heap shape changes.
        public static readonly float[] TierCumShare = { 0.078f, 0.187f, 0.327f, 0.485f, 0.658f, 1f };

        /// How many shelves the Shelf Gate Keys have opened (1 = only S1). Set by World from the player's stats.
        public static int OpenShelves = 1;
        /// Nothing at or beyond this Z can be walked on or collected until its gate opens.
        public static float AccessZ => ShelfZ[Mathf.Clamp(OpenShelves, 1, Levels)];

        /// Shelf under a world position (0 on the Service Deck).
        public static int ShelfOf(Vector3 p) => p.z < LobbyFrontZ ? 0 : ShelfAt(p.z);

        /// A shelf counts as reached once you're standing down on it (below the deck above).
        public static bool ReachedShelf(Vector3 p, out int shelf)
        {
            shelf = ShelfOf(p);
            return p.z >= LobbyFrontZ && p.y < LevelY(shelf) + 4.2f;
        }
    }
}
