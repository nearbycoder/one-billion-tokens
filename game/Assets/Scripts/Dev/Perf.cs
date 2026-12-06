using System.Diagnostics;

namespace OBT
{
    /// Per-system main-thread timers for the -obt-perf frame-rate harness. When Perf.On is false (normal play)
    /// every probe is a single branch, so it can stay in shipping code.
    public static class Perf
    {
        public enum K { Game, Player, Tools, Pile, PileRender, Fly, World, Sweepers, Vfx, ViewModel, Ui, Deposit, PileStep, PileRelax, PileTex, PileUpload, Count }
        public static bool On;
        static readonly long[] acc = new long[(int)K.Count];

        public static long T => On ? Stopwatch.GetTimestamp() : 0L;
        public static void Add(K k, long t0)
        {
            if (On) acc[(int)k] += Stopwatch.GetTimestamp() - t0;
        }
        public static void Reset() => System.Array.Clear(acc, 0, acc.Length);
        /// Raw accumulated milliseconds of system k since the last Reset (for per-frame deltas).
        public static double Total(K k) => acc[(int)k] * 1000.0 / Stopwatch.Frequency;
        /// Average milliseconds per frame spent in system k since the last Reset.
        public static double Ms(K k, int frames) => frames <= 0 ? 0 : acc[(int)k] * 1000.0 / Stopwatch.Frequency / frames;
    }
}
