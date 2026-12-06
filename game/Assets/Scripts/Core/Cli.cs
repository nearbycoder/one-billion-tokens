using System;
using UnityEngine;

namespace OBT
{
    /// Reads command-line arguments (or OBT_ARGS env var on iOS Simulator) cleanly across all platforms.
    public static class Cli
    {
        static string[] cached;
        public static string[] Args
        {
            get
            {
                if (cached != null) return cached;
                var env = Environment.GetEnvironmentVariable("OBT_ARGS");
                if (!string.IsNullOrEmpty(env))
                    cached = env.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                else
                    cached = Environment.GetCommandLineArgs();
                return cached ?? Array.Empty<string>();
            }
        }
    }
}
