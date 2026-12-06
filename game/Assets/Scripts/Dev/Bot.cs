using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace OBT
{
    /// Automated Playtest & Fun-Gauging Bot:
    /// Plays the ENTIRE 1,000,000,000-token Grand Arcade Palace through the real In.* input layer,
    /// verifies opening 5-minute feel, reward/economy sanity, late-game banking rhythm, Masteries,
    /// and outputs a quantitative Fun & Reward Sanity Scorecard!
    public class Bot : MonoBehaviour
    {
        public static string LogPath;
        int mode; // 0 = collect, 1 = bank
        Vector3 aim, lastPos;
        float aimT, missT, stuckT, modeT, shopT, logT;
        int trips, earlyTrips, midTrips, lateTrips, stucks, rescues, hoppersDeployed, specialsTriggered;
        double lastPurchaseTime, maxPurchaseGap, flowActiveSec, totalPlaySec, flowSum;
        double firstUpTime = -1, firstLvlTime = -1, shovelTime = -1;
        int lvlAt2Min = -1;
        readonly HashSet<string> seenMarks = new HashSet<string>();
        int lastFloor = 0;

        public static Bot Run(string logFile)
        {
            LogPath = logFile;
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(logFile)));
            File.WriteAllText(logFile, "=== ONE BILLION TOKENS — FUN & REWARD PLAYTEST BOT ===\n");
            In.Bot = true;
            return new GameObject("PlaytestBot").AddComponent<Bot>();
        }

        static void Log(string s) => File.AppendAllText(LogPath, $"[{Num.Time(Game.I.S.played, true)}] {s}\n");

        static readonly string[] Milestones = { "u_shovel", "vault_chutes", "u_magnet", "vault_lifts", "bot_fleet", "u_hopper", "move_jet", "vault_conveyors", "u_vortex", "vault_drains" };

        void Update()
        {
            var g = Game.I;
            var p = Player.I;
            var t = Tools.I;
            if (!g || !g.playing || !p || !t) return;

            float dt = Time.deltaTime;
            totalPlaySec += dt;
            if (g.flow > 0.15f) flowActiveSec += dt;
            flowSum += g.flow * dt;

            In.bFire = In.bAlt = In.bJump = In.bSprint = In.bInteract = In.bCrouch = false;
            In.bMove = Vector2.zero;

            // Opening 5-minute beat telemetry!
            if (firstLvlTime < 0 && g.S.level >= 2)
            {
                firstLvlTime = g.S.played;
                Log($"OPENING BEAT: First Proficiency Level-Up (Lvl 2) at {firstLvlTime:0.0}s!");
            }
            if (lvlAt2Min < 0 && g.S.played >= 120.0)
            {
                lvlAt2Min = g.S.level;
                Log($"OPENING BEAT: 2:00 check -> lvl={g.S.level} ups={g.S.upgradesBought} cr={Num.Short(g.S.credits)} banked={Num.Short(g.S.banked)} trips={trips}");
            }

            // Track milestone unlocks & floor discoveries
            foreach (var m in Milestones)
            {
                if (!seenMarks.Contains(m) && g.S.Lvl(m) > 0)
                {
                    seenMarks.Add(m);
                    if (m == "u_shovel" && shovelTime < 0) shovelTime = g.S.played;
                    double leftPct = Pile.I ? (Pile.I.Remaining / (double)VaultLayout.TotalTokens) * 100.0 : 0;
                    Log($"UNLOCK {m,-16} rem={leftPct:0.0}% cr={Num.Short(g.S.credits)} lvl={g.S.level} bag={Num.Short(g.BagCap)}");
                }
            }
            if (World.I && World.I.deepestFloor > lastFloor)
            {
                lastFloor = World.I.deepestFloor;
                Log($"SHELF REACHED {VaultLayout.LevelCode[lastFloor]} ({VaultLayout.LevelName[lastFloor]})");
            }

            // Periodic telemetry snapshot (every 1m for first 5m, then every 5m!)
            logT -= dt;
            if (logT <= 0f)
            {
                logT = g.S.played < 300.0 ? 60f : 300f;
                double pct = Pile.I ? (1.0 - Pile.I.Remaining / (double)VaultLayout.TotalTokens) * 100.0 : 100.0;
                Log($"STATUS cleared={pct:0.00}% banked={Num.Short(g.S.banked)} cr={Num.Short(g.S.credits)} rate={Num.Short(g.recentRate)}/s tok/s={Num.Short(g.recentTokensPerSec)} lvl={g.S.level} ups={g.S.upgradesBought} nodes={g.S.nodesLearned} bots={SweeperFlock.I?.Count ?? 0} trips={trips} bag={Num.Short(g.BagCap)} y={p.transform.position.y:0.0} gov={g.S.gov:0.00}");
            }

            // Smart periodic shopping & 7-branch Proficiency learning (every 10s early, 15s mid/late!)
            shopT -= dt;
            if (shopT <= 0f)
            {
                shopT = g.S.played < 300.0 ? 8f : 15f;
                int upsBefore = g.S.upgradesBought;
                int before = g.S.upgradesBought + g.S.nodesLearned;
                // Like a player would: the next Shelf Gate Key (a richer alloy) comes before anything else
                var gate = Content.U["shelf_gate"];
                if (g.S.CanBuy(gate)) g.S.Buy(gate);
                Ui.I?.BuyAllShop();
                if (firstUpTime < 0 && g.S.upgradesBought > upsBefore)
                {
                    firstUpTime = g.S.played;
                    Log($"OPENING BEAT: First Shop Upgrade bought at {firstUpTime:0.0}s!");
                }
                // Learn Proficiencies — prioritize open Masteries (saving up to 5 pts when a Mastery is open!) & center columns!
                for (int k = 0; k < 25; k++)
                {
                    bool savingForMastery = false;
                    foreach (var m in Content.Nodes)
                        if (m.isMastery && g.S.nd[m.index] == 0 && g.S.NodeOpen(m) && g.S.points < m.price)
                        { savingForMastery = true; break; }
                    if (savingForMastery) break;

                    ProfNode best = null;
                    int bestPri = int.MaxValue;
                    foreach (var n in Content.Nodes)
                    {
                        if (!g.S.CanLearn(n)) continue;
                        int pri = n.isMastery ? -200 : (n.isMechanic ? -24 : 0);
                        pri += n.col == 1 ? -14 : 8; // push center columns cleanly toward Mastery Diamonds!
                        pri += n.row * 2 + g.S.nd[n.index] * 6 + n.price;
                        if (pri < bestPri) { bestPri = pri; best = n; }
                    }
                    if (best == null) break;
                    g.S.Learn(best);
                    if (best.isMastery) Log($"MASTERY UNLOCKED: {best.name}!");
                }
                int after = g.S.upgradesBought + g.S.nodesLearned;
                if (after > before)
                {
                    double gap = g.S.played - lastPurchaseTime;
                    if (gap > maxPurchaseGap) maxPurchaseGap = gap;
                    lastPurchaseTime = g.S.played;
                    Game.Dirty();
                }
            }

            if (g.cleared)
            {
                WriteFunReport(g);
                enabled = false;
                return;
            }

            // Collect uncovered Relics & Jackpot Capsules whenever nearby!
            if (World.I && !string.IsNullOrEmpty(World.I.prompt) &&
                (World.I.prompt.Contains("Relic") || World.I.prompt.Contains("Capsule")))
            {
                In.bInteract = true;
            }

            // Deploy or relocate Portable Pocket Hopper cleanly near deep dig sites!
            if (t.Owned(3) && World.I && p.transform.position.z > VaultLayout.ShelfZ[1] && mode == 0)
            {
                bool needHopper = World.I.hoppers.Count < (int)g.St[Stat.HopperLimit];
                if (!needHopper && World.I.hoppers.Count > 0)
                {
                    var lastH = World.I.hoppers[World.I.hoppers.Count - 1];
                    if (lastH && Vector3.Distance(lastH.transform.position, p.transform.position) > 14f) needHopper = true;
                }
                if (needHopper && t.cd[3] <= 0f)
                {
                    In.bSlot = 3;
                    In.bFire = true;
                    hoppersDeployed++;
                    return;
                }
            }

            // Choose best active excavation tool (Vortex > Magnet > Shovel > Hands)
            int bestTool = t.Owned(4) ? 4 : t.Owned(2) ? 2 : t.Owned(1) ? 1 : 0;
            modeT += dt;

            if (mode == 0) // COLLECT
            {
                aimT -= dt;
                if (aimT <= 0f || (Pile.I && Pile.I.CountAt(aim.x, aim.z) == 0))
                {
                    aimT = 4.5f;
                    // Head for the richest open shelf, as a player would once a gate opens
                    int rich = VaultLayout.OpenShelves - 1;
                    var from = new Vector3(Mathf.Clamp(p.transform.position.x, -26f, 26f), 0f,
                        Mathf.Clamp(p.transform.position.z, VaultLayout.ShelfZ[rich] + 3f, VaultLayout.ShelfZ[rich + 1] - 1f));
                    var rnd = UnityEngine.Random.insideUnitCircle * (Pile.I.Remaining > 5_000_000 ? 4.5f : 0f);
                    if (!Pile.I.FindTokens(from + new Vector3(rnd.x, 0, Mathf.Abs(rnd.y)), out aim, 0.5f))
                    {
                        if (g.bag.count > 0) { mode = 1; modeT = 0f; }
                        return;
                    }
                }

                Vector3 d = aim - p.transform.position;
                d.y = 0f;
                float reachDist = bestTool == 4 ? 4.2f : bestTool == 2 ? 3.2f : 2.1f;
                if (d.magnitude > reachDist)
                {
                    WalkTo(p, aim, dt);
                }
                else
                {
                    stuckT = 0f;
                    LookAt(p, new Vector3(aim.x, Pile.I.HeightAt(aim.x, aim.z), aim.z), dt * 15f);
                    missT = t.hasHit ? 0f : missT + dt;
                    if (missT > 0.35f) In.bMove = new Vector2(0, 1);
                    if (missT > 1.4f) { aimT = 0f; missT = 0f; }
                }

                if (t.slot != bestTool) In.bSlot = bestTool;
                In.bFire = t.hasHit || d.magnitude < reachDist + 0.5f;
                if (t.SpecialOwned(t.slot) && t.cd[t.slot] <= 0f && t.hasHit && t.slot != 0 && UnityEngine.Random.value < dt * 1.4f)
                {
                    In.bAlt = true;
                    specialsTriggered++;
                }

                if (g.BagFull || (modeT > 24f && g.bag.count > g.BagCap * 0.25))
                {
                    mode = 1;
                    modeT = 0f;
                }
                if (modeT > 95f) { modeT = 0f; Rescue(p); }
            }
            else // DEPOSIT
            {
                if (g.bag.count == 0 && modeT > 0.2f)
                {
                    mode = 0; modeT = 0f; aimT = 0f;
                    trips++;
                    double m = g.S.played / 60.0;
                    if (m < 20.0) earlyTrips++;
                    else if (m < 60.0) midTrips++;
                    else lateTrips++;
                    return;
                }
                Vector3 drop = World.I && World.I.hoppers.Count > 0 ? World.I.hoppers[World.I.hoppers.Count - 1].TrayWorldPos : VaultLayout.DepositPos;
                Vector3 d = drop - p.transform.position;
                d.y = 0f;
                if (d.magnitude > 2.4f)
                {
                    WalkTo(p, drop, dt);
                }
                else
                {
                    LookAt(p, drop + Vector3.up * 0.6f, dt * 16f);
                    In.bInteract = true;
                }
                if (modeT > 36f) { modeT = 0f; Rescue(p); }
            }
        }

        void LookAt(Player p, Vector3 target, float k)
        {
            Vector3 d = target - p.cam.transform.position;
            if (d.sqrMagnitude < 0.001f) return;
            var q = Quaternion.LookRotation(d).eulerAngles;
            float pi = q.x > 180f ? q.x - 360f : q.x;
            p.yaw = Mathf.LerpAngle(p.yaw, q.y, Mathf.Clamp01(k));
            p.pitch = Mathf.Lerp(p.pitch, Mathf.Clamp(pi, -82f, 82f), Mathf.Clamp01(k));
        }

        /// Next waypoint toward `to`. Walking forward just drops off ledges; going back up a shelf means
        /// heading to that shelf's ramp bottom, then climbing to its top.
        static Vector3 Route(Vector3 from, Vector3 to)
        {
            if (from.z < VaultLayout.LobbyFrontZ) return to;
            int s = VaultLayout.ShelfAt(from.z);
            int ts = to.z < VaultLayout.LobbyFrontZ ? -1 : VaultLayout.ShelfAt(to.z);
            if (ts >= s) return to;
            VaultLayout.StairTransform(s, out Vector3 top, out _);
            bool onRamp = Mathf.Abs(from.x - top.x) <= VaultLayout.RampHalfW + 0.2f && from.z <= top.z + VaultLayout.RampRun + 0.8f;
            if (onRamp) return new Vector3(top.x, top.y, top.z - 1.2f);
            return new Vector3(top.x, top.y - VaultLayout.FloorDrop, top.z + VaultLayout.RampRun + 0.6f);
        }

        void WalkTo(Player p, Vector3 to, float dt)
        {
            to = Route(p.transform.position, to);
            LookAt(p, to + Vector3.up * 0.4f, dt * 11f);
            Vector3 flat = new Vector3(to.x - p.transform.position.x, 0, to.z - p.transform.position.z);
            float wantYaw = flat.sqrMagnitude > 0.001f ? Quaternion.LookRotation(flat).eulerAngles.y : p.yaw;
            if (Mathf.Abs(Mathf.DeltaAngle(p.yaw, wantYaw)) < 65f) In.bMove = new Vector2(0, 1);
            In.bSprint = true;
            if (Game.I.St.Has(Stat.UJetpack) && to.y > p.transform.position.y + 1.2f) In.bJump = true;

            stuckT += dt;
            if (stuckT > 0.6f)
            {
                if (Vector3.Distance(p.transform.position, lastPos) < 0.35f)
                {
                    if ((Time.frameCount % 16) < 8) In.bJump = true;
                    if (stuckT > 3.5f) { stucks++; stuckT = 0f; Rescue(p); }
                }
                else stuckT = 0f;
                if (stuckT == 0f) lastPos = p.transform.position;
            }
        }

        void Rescue(Player p)
        {
            rescues++;
            var sp = p.transform.position;
            Log($"STUCK mode={mode} at ({sp.x:0.0},{sp.y:0.0},{sp.z:0.0}) ground={Player.GroundAt(sp.x, sp.z):0.00} struct={VaultLayout.StructuralGround(sp.x, sp.z):0.00} target=({aim.x:0.0},{aim.y:0.0},{aim.z:0.0})");
            Vector3 to;
            if (mode == 0)
            {
                to = aim;
            }
            else
            {
                Vector3 drop = World.I && World.I.hoppers.Count > 0 ? World.I.hoppers[World.I.hoppers.Count - 1].transform.position : VaultLayout.DepositPos;
                to = drop + new Vector3(0f, 0f, 1.6f);
            }
            to.y = Player.GroundAt(to.x, to.z) + 0.15f;
            p.Teleport(to);
        }

        public void WriteFunReport(Game g)
        {
            double mins = g.S.played / 60.0;
            double totalBuys = g.S.upgradesBought + g.S.nodesLearned;
            double buysPerMin = totalBuys / Math.Max(1.0, mins);
            double flowPct = (flowActiveSec / Math.Max(1.0, totalPlaySec)) * 100.0;
            double avgFlow = flowSum / Math.Max(1.0, totalPlaySec);

            // Economy & Reward Sanity Checks
            int zeroPrices = 0, nonMono = 0, masteries = 0;
            double maxUpCost = 0;
            foreach (var u in Content.Upgrades)
            {
                double prev = 0;
                for (int l = 0; l < u.max; l++)
                {
                    double c = u.CostAt(l);
                    if (c <= 0) zeroPrices++;
                    if (l > 0 && c < prev) nonMono++;
                    if (c > maxUpCost) maxUpCost = c;
                    prev = c;
                }
            }
            foreach (var n in Content.Nodes)
                if (n.isMastery && g.S.nd[n.index] > 0) masteries++;

            double durScore = mins >= 95 && mins <= 170 ? 25.0 : Math.Max(5.0, 25.0 - Math.Abs(mins - 132.0) * 0.25);
            double cadenceScore = Math.Clamp(25.0 - Math.Max(0, maxPurchaseGap - 75.0) * 0.12, 8.0, 25.0);
            double flowScore = Math.Clamp(flowPct * 0.16 + Math.Min(specialsTriggered, 40) * 0.15, 0, 20.0);
            double progScore = (World.I.deepestFloor / 5.0) * 10.0 + (seenMarks.Count / (double)Milestones.Length) * 10.0;
            double navScore = Math.Clamp(10.0 - stucks * 0.25, 2.0, 10.0);
            double funScore = Math.Round(durScore + cadenceScore + flowScore + progScore + navScore, 1);

            bool okPrices = zeroPrices == 0 && nonMono == 0;
            bool okOpening = firstUpTime > 0 && firstUpTime <= 45.0 && firstLvlTime > 0 && firstLvlTime <= 70.0 && lvlAt2Min <= 7;
            bool okCredits = g.S.earned < 500_000_000_000.0; // grounded < 500B CR!
            bool okBanking = midTrips > 0 && lateTrips > 0;
            bool okMastery = masteries >= 1;

            string report =
                "\n========================================================\n" +
                "        ONE BILLION TOKENS — FUN & REWARD SCORECARD     \n" +
                "========================================================\n" +
                $"  Cleared 1,000,000,000 : {(g.cleared ? "YES" : "NO (" + Num.Short(Pile.I.Remaining) + " left)")}\n" +
                $"  Optimal Bot Clear Time: {Num.Time(g.S.played, true)} ({mins:0.0} min -> est. human ~{mins * 1.38:0} min)\n" +
                $"  Target Length (2x OMC): 95 - 170 min bot (~2.2 - 3.8 hr human)\n" +
                $"  Opening 5m Beats      : 1st Up={firstUpTime:0.0}s | 1st Lvl={firstLvlTime:0.0}s | Lvl@2m={lvlAt2Min} | Shovel={shovelTime / 60.0:0.0}m\n" +
                $"  Upgrades Bought       : {g.S.upgradesBought} (Max Price={Num.Credits(maxUpCost)})\n" +
                $"  Lifetime Credits      : {Num.Credits(g.S.earned)} (Peak={Num.Credits(g.S.Get("peak_credits"))})\n" +
                $"  Proficiencies Learned : {g.S.nodesLearned} (Level {g.S.level}, {g.S.pointsSpent} pts spent, Masteries={masteries}/7)\n" +
                $"  Dopamine Cadence      : {buysPerMin:0.00} purchases/min | Max Wait Gap: {maxPurchaseGap:0.0}s\n" +
                $"  Arcade Flow Uptime    : {flowPct:0.0}% (avg +{avgFlow * 100:0.0}% speed)\n" +
                $"  Special Moves Fired   : {specialsTriggered} | Hoppers Placed: {hoppersDeployed}\n" +
                $"  Deposit Trips         : {trips} total (early={earlyTrips}, mid={midTrips}, late={lateTrips})\n" +
                $"  Deepest Shelf Reached : {VaultLayout.LevelCode[World.I?.deepestFloor ?? 0]} ({VaultLayout.LevelName[World.I?.deepestFloor ?? 0]})\n" +
                $"  Achievements / Relics : {g.S.done.Count}/{Content.Achievements.Count} Ach | {g.S.relics.Count}/{Content.Relics.Count} Relics\n" +
                $"  Navigation            : Stucks={stucks} | Rescues={rescues}\n" +
                "--------------------------------------------------------\n" +
                $"  REWARD SANITY CHECKS  :\n" +
                $"    [{(okPrices  ? "PASS" : "FAIL")}] Pricing Integrity (zeros={zeroPrices}, nonMono={nonMono})\n" +
                $"    [{(okOpening ? "PASS" : "FAIL")}] Opening Hook & Zero Level-Spam (up={firstUpTime:0.0}s, lvl@2m={lvlAt2Min})\n" +
                $"    [{(okCredits ? "PASS" : "FAIL")}] Grounded Credit Scale (earned={Num.Credits(g.S.earned)})\n" +
                $"    [{(okBanking ? "PASS" : "FAIL")}] Active Banking All Game (early={earlyTrips}, mid={midTrips}, late={lateTrips})\n" +
                $"    [{(okMastery ? "PASS" : "FAIL")}] Mastery Keystones Reached ({masteries}/7)\n" +
                "--------------------------------------------------------\n" +
                $"  SCORES: Duration {durScore:0.0}/25 | Cadence {cadenceScore:0.0}/25 | Flow {flowScore:0.0}/20 | Prog {progScore:0.0}/20 | Nav {navScore:0.0}/10\n" +
                $"  OVERALL FUN SCORE     : {funScore:0.0} / 100\n" +
                "========================================================\n";
            File.AppendAllText(LogPath, report);
            Debug.Log(report);
        }
    }
}
