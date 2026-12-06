using System;
using UnityEngine;

namespace OBT
{
    /// Controls all 5 equipable Arcade Tools:
    ///   0: Bare Hands (+ Two-Handed Perfect Grip timing bar!)
    ///   1: Power Scoop Shovel (+ Hold Power Scoop + Jackhammer Slam + Aftershock!)
    ///   2: Horseshoe Magnet (+ Swirling Pull + Cyan Tesla Chain Lightning Arcs!)
    ///   3: Portable Pocket Hopper (+ Green Placement Hologram + Deployable Mini-Bank!)
    ///   4: Cyclone Vortex Cannon (+ Plasma Suction Funnel + Vortex Implosion Grenade!)
    public class Tools : MonoBehaviour
    {
        public static Tools I { get; private set; }
        public static readonly string[] Names = { "Hands", "Power Shovel", "Magnet", "Pocket Hopper", "Cyclone Vortex" };
        public static readonly string[] Icons = { "hand", "shovel", "magnet", "bank", "tornado" };

        public int slot;
        public int lastDigSlot;
        public bool hasHit;
        public Vector3 hitPos;
        public float hitDist;

        // Charge / timing bar & special cooldown state (read by HUD!)
        public float charge;         // 0..1 active charge or timing sweep
        public bool chargeActive;
        public string chargeLabel;
        public float[] cd = new float[5];
        public float swingPulse;     // drives viewmodel punch animation
        public bool magnetFiring, vortexFiring;

        // Portable Hopper placement ghost
        public GameObject holoObj;
        public Material holoMat;
        bool holoValid;
        Vector3 holoPos;

        float fireAcc;
        AudioHandle magLoop, vorLoop;

        void Awake() { I = this; }

        void Start()
        {
            magLoop = Sfx.Loop("magnet_loop");
            vorLoop = Sfx.Loop("vortex_loop");
        }

        public bool Owned(int s)
        {
            var st = Game.I?.St;
            if (st == null) return s == 0;
            return s switch
            {
                0 => true,
                1 => st.Has(Stat.UShovel),
                2 => st.Has(Stat.UMagnet),
                3 => st.Has(Stat.UHopper),
                4 => st.Has(Stat.UVortex),
                _ => false
            };
        }

        public bool SpecialOwned(int s)
        {
            var st = Game.I?.St;
            if (st == null) return false;
            return s switch
            {
                0 => st.Has(Stat.UTwoHandedGrip),
                1 => st.Has(Stat.UJackhammer),
                2 => st.Has(Stat.UTeslaArc),
                3 => st.Has(Stat.UHopper),
                4 => st.Has(Stat.UVortexGrenade),
                _ => false
            };
        }

        public void Select(int s)
        {
            if (s < 0 || s >= 5 || !Owned(s)) return;
            if (slot != s)
            {
                if (slot != 3) lastDigSlot = slot;
                slot = s;
                charge = 0f;
                chargeActive = false;
                Sfx.Play("click", 0.45f, 0.04f, 1.05f + s * 0.05f);
                Game.Dirty();
            }
        }

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Tools, pt); }

        void Tick()
        {
            var g = Game.I;
            var p = Player.I;
            if (!g || !g.playing || !p || !p.cam)
            {
                magLoop?.Set(0f);
                vorLoop?.Set(0f);
                if (holoObj) holoObj.SetActive(false);
                return;
            }

            float dt = Time.deltaTime;
            for (int i = 0; i < 5; i++) cd[i] = Mathf.Max(0f, cd[i] - dt);
            swingPulse = Mathf.MoveTowards(swingPulse, 0f, dt * 4.5f);

            // Tool switching
            int direct = In.DirectSlot;
            if (direct >= 0) Select(direct);
            int delta = In.SlotDelta;
            if (delta != 0)
            {
                int cur = slot;
                for (int k = 0; k < 5; k++)
                {
                    cur = (cur + delta + 5) % 5;
                    if (Owned(cur)) { Select(cur); break; }
                }
            }

            // Raycast against Token Pile
            var ray = new Ray(p.cam.transform.position, p.cam.transform.forward);
            float reach = g.St.F(Stat.Reach) + (slot == 2 ? g.St.F(Stat.MagnetRadius) * 0.7f : slot == 4 ? g.St.F(Stat.VortexRadius) * 0.8f : 0f);
            hasHit = Pile.I && Pile.I.Raycast(ray, reach, out hitPos, out hitDist);

            magnetFiring = false;
            vortexFiring = false;
            chargeActive = false;
            if (holoObj) holoObj.SetActive(false);

            if (!In.Blocked)
            {
                switch (slot)
                {
                    case 0: TickHands(dt); break;
                    case 1: TickShovel(dt); break;
                    case 2: TickMagnet(dt); break;
                    case 3: TickHopper(dt, ray); break;
                    case 4: TickVortex(dt, ray); break;
                }
            }

            magLoop?.Set(magnetFiring ? 0.55f : 0f, 0.92f + g.flow * 0.35f);
            vorLoop?.Set(vortexFiring ? 0.62f : 0f, 0.88f + g.flow * 0.4f);
        }

        // ---- SLOT 0: BARE HANDS + TWO-HANDED PERFECT GRIP ----
        void TickHands(float dt)
        {
            var g = Game.I;
            // Two-Handed Grip rhythmic charge bar on Alt-Fire!
            if (g.St.Has(Stat.UTwoHandedGrip) && (In.Alt || (chargeActive && In.AltUp)))
            {
                if (In.Alt && cd[0] <= 0f)
                {
                    chargeActive = true;
                    chargeLabel = "TWO-HANDED GRIP · RELEASE IN GOLD!";
                    charge = Mathf.PingPong(charge + dt * 1.35f, 1f);
                }
                else if (In.AltUp && charge > 0.05f)
                {
                    if (hasHit && g.BagRoom > 0)
                    {
                        bool perfect = charge >= 0.62f && charge <= 0.86f;
                        double mult = perfect ? g.St[Stat.HandGripBonus] * 2.2 : g.St[Stat.HandGripBonus];
                        long want = Math.Min(g.BagRoom, Math.Max(2L, (long)Math.Ceiling(g.St[Stat.HandPower] * mult)));
                        var h = Pile.I.Scoop(hitPos, 0.75f, want);
                        if (h.count > 0)
                        {
                            g.Collect(h);
                            g.AddFlow(perfect ? 0.25f : 0.10f);
                            g.S.Inc("specials");
                            swingPulse = 1f;
                            Sfx.Play(perfect ? "perfect" : "scoop", 0.85f);
                            In.Rumble(perfect ? 0.45f : 0.2f, perfect ? 0.7f : 0.3f, 0.16f);
                            Game.Callout(perfect ? $"PERFECT GRIP! +{Num.Short(h.count)}" : $"TWO-HANDED +{Num.Short(h.count)}", 1.25f);
                            Vfx.I?.Burst(h.from, perfect ? new Color(1f, 0.85f, 0.2f) : new Color(0.4f, 0.9f, 1f), perfect ? 22 : 10);
                            FlyTokens.I?.SpawnToPlayer(h.from, Math.Min(22, (int)h.count), h.tier, h.jackpot, 0.45f, 3.0f);
                            FlyTokens.I?.SpawnAvalanche(h.from, 0.75f, 12, h.tier, h.jackpot, 1.8f);
                        }
                    }
                    charge = 0f;
                    cd[0] = 0.75f;
                }
                return;
            }
            if (!In.Alt) charge = 0f;

            // Regular rapid bare-hand grabbing
            fireAcc -= dt;
            if (In.Fire && fireAcc <= 0f && hasHit && g.BagRoom > 0)
            {
                float rate = g.St.F(Stat.HandSpeed) * g.CollectSpeedMult;
                fireAcc = 1f / Mathf.Max(0.8f, rate);
                long want = Math.Min(g.BagRoom, Math.Max(1L, (long)Math.Round(g.St[Stat.HandPower])));
                var h = Pile.I.Scoop(hitPos, 0.45f, want);
                if (h.count > 0)
                {
                    g.Collect(h);
                    swingPulse = 0.72f;
                    Sfx.Play("clink", 0.65f, 0.08f, 0.95f + g.flow * 0.25f);
                    In.Rumble(0.10f, 0.16f, 0.05f);
                    FlyTokens.I?.SpawnToPlayer(h.from, Math.Min(10, (int)h.count), h.tier, h.jackpot, 0.28f, 2.3f);
                    FlyTokens.I?.SpawnAvalanche(h.from, 0.42f, 4, h.tier, h.jackpot, 1.2f);
                }
            }
        }

        // ---- SLOT 1: POWER SCOOP SHOVEL + JACKHAMMER SLAM + AFTERSHOCK ----
        void TickShovel(float dt)
        {
            var g = Game.I;

            // Jackhammer Heavy Slam (Alt-Fire)
            if (g.St.Has(Stat.UJackhammer) && In.AltDown && cd[1] <= 0f && hasHit && g.BagRoom > 0)
            {
                cd[1] = 4.2f / Mathf.Max(0.8f, g.CollectSpeedMult * 0.6f);
                float rad = g.St.F(Stat.ShovelRadius) * 1.65f;
                long want = Math.Min(g.BagRoom, (long)Math.Ceiling(g.St[Stat.ShovelPower] * g.St[Stat.JackhammerPower]));
                var h = Pile.I.Scoop(hitPos, rad, want);
                long total = h.count;
                if (h.count > 0)
                {
                    g.Collect(h);
                    Pile.I.Dent(hitPos, rad * 1.15f, 0.38f);
                    Vfx.I?.Shockwave(hitPos, rad * 1.2f, new Color(1f, 0.72f, 0.2f));
                    FlyTokens.I?.SpawnToPlayer(h.from, 26, h.tier, h.jackpot, rad * 0.6f, 3.8f);
                    FlyTokens.I?.SpawnAvalanche(hitPos, rad * 1.05f, 34, h.tier, h.jackpot, 3.4f);
                }
                // Aftershock hits a second nearby token patch!
                if (g.St.Has(Stat.UAftershock) && g.BagRoom > 0)
                {
                    Vector3 offset = hitPos + Quaternion.Euler(0, Player.I.yaw, 0) * new Vector3(UnityEngine.Random.Range(-1.4f, 1.4f), 0f, rad * 1.1f);
                    if (Pile.InBounds(offset.x, offset.z))
                    {
                        offset.y = Pile.I.HeightAt(offset.x, offset.z);
                        var h2 = Pile.I.Scoop(offset, rad * 1.15f, Math.Min(g.BagRoom, (long)(want * 0.85)));
                        if (h2.count > 0)
                        {
                            g.Collect(h2);
                            total += h2.count;
                            Vfx.I?.Shockwave(offset, rad * 1.3f, new Color(1f, 0.38f, 0.24f));
                            Sfx.Play("aftershock", 0.75f);
                        }
                    }
                }
                if (total > 0)
                {
                    g.S.Inc("specials");
                    swingPulse = 1.25f;
                    Player.I.Shake(0.65f);
                    Sfx.Play("jackhammer", 0.9f);
                    In.Rumble(0.75f, 0.65f, 0.24f);
                    Game.Callout($"JACKHAMMER! +{Num.Short(total)}", 1.4f);
                }
                return;
            }

            // Snappy immediate scoop on press, then smooth rapid Power Scoop surge when holding Fire!
            fireAcc -= dt;
            if (g.St.Has(Stat.UPowerScoop) && !In.Bot)
            {
                if (In.FireDown && fireAcc <= 0f && hasHit && g.BagRoom > 0)
                {
                    DoShovelScoop(1.1f, 1.05f, false);
                    charge = 0.01f;
                    return;
                }
                if (In.Fire)
                {
                    chargeActive = true;
                    chargeLabel = charge >= 0.92f ? "POWER SCOOP SURGE!" : "CHARGING POWER SCOOP";
                    charge = Mathf.Min(1f, charge + dt * 2.15f * g.CollectSpeedMult);
                    if (charge >= 1f && fireAcc <= 0f && hasHit && g.BagRoom > 0)
                    {
                        DoShovelScoop(2.05f, 1.48f, true);
                        charge = 0f;
                    }
                    return;
                }
                if (charge > 0.22f && hasHit && g.BagRoom > 0)
                {
                    DoShovelScoop(1f + charge * 0.95f, 1f + charge * 0.48f, charge > 0.65f);
                    charge = 0f;
                    return;
                }
                charge = 0f;
                return;
            }
            if (!In.Fire) charge = 0f;

            if (In.Fire && fireAcc <= 0f && hasHit && g.BagRoom > 0)
                DoShovelScoop(1f, 1f, false);
        }

        void DoShovelScoop(float powerMult, float radMult, bool isPower)
        {
            var g = Game.I;
            fireAcc = 1f / Mathf.Max(0.6f, g.St.F(Stat.ShovelSpeed) * g.CollectSpeedMult);
            float rad = g.St.F(Stat.ShovelRadius) * radMult;
            long want = Math.Min(g.BagRoom, Math.Max(5L, (long)Math.Ceiling(g.St[Stat.ShovelPower] * powerMult)));
            var h = Pile.I.Scoop(hitPos, rad, want);
            if (h.count > 0)
            {
                g.Collect(h);
                swingPulse = isPower ? 1.1f : 0.88f;
                Player.I.Shake(isPower ? 0.35f : 0.14f);
                Sfx.Play(isPower ? "power_scoop" : "scoop", isPower ? 0.85f : 0.72f, 0.06f, 0.95f + g.flow * 0.2f);
                In.Rumble(isPower ? 0.45f : 0.22f, isPower ? 0.4f : 0.2f, 0.11f);
                Vfx.I?.Burst(h.from, new Color(1f, 0.82f, 0.25f), isPower ? 18 : 10);
                FlyTokens.I?.SpawnToPlayer(h.from, isPower ? 24 : 15, h.tier, h.jackpot, rad * 0.55f, isPower ? 3.5f : 2.8f);
                FlyTokens.I?.SpawnAvalanche(hitPos, rad * 0.95f, isPower ? 24 : 14, h.tier, h.jackpot, isPower ? 2.8f : 1.9f);
                if (isPower) Game.Callout($"POWER SCOOP +{Num.Short(h.count)}", 1.0f);
            }
        }

        // ---- SLOT 2: HORSESHOE MAGNET + CYAN TESLA CHAIN LIGHTNING ARC ----
        void TickMagnet(float dt)
        {
            var g = Game.I;

            // Tesla Chain Lightning Arc (Alt-Fire — matches ss_6!)
            if (g.St.Has(Stat.UTeslaArc) && In.AltDown && cd[2] <= 0f && hasHit && g.BagRoom > 0)
            {
                cd[2] = 4.6f / Mathf.Max(0.8f, g.CollectSpeedMult * 0.6f);
                int jumps = Math.Max(2, (int)g.St[Stat.MagnetChain]);
                float rad = g.St.F(Stat.MagnetRadius) * 0.95f;
                long total = 0;
                Vector3 prev = ViewModel.I ? ViewModel.I.MuzzlePos : Player.I.cam.transform.position + Player.I.cam.transform.forward * 0.7f;
                Vector3 cur = hitPos;
                for (int j = 0; j < jumps && g.BagRoom > 0; j++)
                {
                    Vfx.I?.Lightning(prev, cur, new Color(0.25f, 0.95f, 1f), 0.38f);
                    long want = Math.Min(g.BagRoom, (long)Math.Ceiling(g.St[Stat.MagnetPower] * 1.15));
                    var h = Pile.I.Scoop(cur, rad * 0.65f, want);
                    if (h.count > 0)
                    {
                        g.Collect(h);
                        total += h.count;
                        FlyTokens.I?.SpawnHelix(h.from, 10, h.tier, h.jackpot, 0.55f);
                    }
                    prev = cur;
                    if (!Pile.I.FindTokens(cur + UnityEngine.Random.insideUnitSphere * 3.5f, out cur, 1.5f)) break;
                }
                if (total > 0)
                {
                    g.S.Inc("specials");
                    swingPulse = 1.0f;
                    Player.I.Shake(0.45f);
                    Sfx.Play("tesla_zap", 0.85f);
                    In.Rumble(0.55f, 0.75f, 0.22f);
                    Game.Callout($"TESLA ARC x{jumps}! +{Num.Short(total)}", 1.3f);
                }
                return;
            }

            // Continuous Swirling Magnetic Stream (Hold Fire)
            if (In.Fire && hasHit && g.BagRoom > 0)
            {
                magnetFiring = true;
                Vfx.I?.Tether(2, hitPos, new Color(0.28f, 0.92f, 1f), 0.3f);
                fireAcc -= dt;
                if (fireAcc <= 0f)
                {
                    fireAcc = 0.085f;
                    float rad = g.St.F(Stat.MagnetRadius) * 0.55f;
                    long want = Math.Min(g.BagRoom, Math.Max(4L, (long)Math.Ceiling(g.St[Stat.MagnetPower] * g.CollectSpeedMult * 0.085)));
                    var h = Pile.I.Scoop(hitPos, rad, want);
                    if (h.count > 0)
                    {
                        g.Collect(h);
                        Sfx.Play("clink", 0.42f, 0.1f, 1.15f + g.flow * 0.3f);
                        In.Rumble(0.12f, 0.22f, 0.08f);
                        FlyTokens.I?.SpawnHelix(h.from, 9, h.tier, h.jackpot, 0.55f);
                    }
                }
            }
        }

        // ---- SLOT 3: PORTABLE POCKET HOPPER (Green Hologram Placement -> Deployable Mini-Bank!) ----
        void TickHopper(float dt, Ray ray)
        {
            // Project placement point along ground / staircase / token surface
            float placeDist = 5.5f;
            holoValid = false;
            for (float t = 1.2f; t <= placeDist; t += 0.2f)
            {
                Vector3 q = ray.origin + ray.direction * t;
                float gnd = Player.GroundAt(q.x, q.z);
                if (q.y <= gnd + 0.18f)
                {
                    holoPos = new Vector3(q.x, gnd, q.z);
                    holoValid = true;
                    break;
                }
            }
            if (!holoValid)
            {
                Vector3 q = ray.origin + ray.direction * 3.0f;
                holoPos = new Vector3(q.x, Player.GroundAt(q.x, q.z), q.z);
                holoValid = Vector3.Distance(holoPos, Player.I.transform.position) < 6.5f;
            }

            if (holoObj)
            {
                holoObj.SetActive(true);
                holoObj.transform.position = holoPos;
                holoObj.transform.rotation = Quaternion.Euler(0, Player.I.yaw + 180f, 0);
                if (holoMat) holoMat.SetColor("_Color", holoValid ? new Color(0.18f, 1f, 0.42f, 0.6f) : new Color(1f, 0.25f, 0.2f, 0.55f));
            }

            if ((In.FireDown || In.AltDown) && holoValid && cd[3] <= 0f)
            {
                cd[3] = 0.6f;
                World.I?.DeployHopper(holoPos, Player.I.yaw + 180f);
                Sfx.Play("hopper_place", 0.8f);
                In.Rumble(0.35f, 0.25f, 0.14f);
                Game.Callout("POCKET HOPPER DEPLOYED!", 1.2f);
                // Smoothly return to your active digging tool right after placing a hopper!
                if (!In.Bot && Owned(lastDigSlot) && lastDigSlot != 3) Select(lastDigSlot);
            }
        }

        // ---- SLOT 4: CYCLONE VORTEX CANNON + VORTEX GRENADE ----
        void TickVortex(float dt, Ray ray)
        {
            var g = Game.I;

            // Vortex Implosion Grenade (Alt-Fire): drains massive crater directly into the bank!
            if (g.St.Has(Stat.UVortexGrenade) && In.AltDown && cd[4] <= 0f && hasHit)
            {
                cd[4] = 6.5f / Mathf.Max(0.8f, g.CollectSpeedMult * 0.55f);
                float rad = g.St.F(Stat.VortexRadius) * 1.45f;
                long want = Math.Max(500L, (long)Math.Ceiling(g.St[Stat.VortexPower] * 3.8));
                var h = Pile.I.Scoop(hitPos, rad, want);
                if (h.count > 0)
                {
                    g.S.collected += h.count;
                    var load = new CarryLoad { count = h.count, value = h.value, tier = h.tier, jackpot = h.jackpot };
                    g.Bank(load, hitPos, true, false);
                    g.S.Inc("specials");
                    swingPulse = 1.3f;
                    Player.I.Shake(0.8f);
                    Sfx.Play("vortex_boom", 0.92f);
                    In.Rumble(0.85f, 0.8f, 0.28f);
                    Vfx.I?.Shockwave(hitPos, rad * 1.35f, new Color(0.95f, 0.32f, 1f));
                    Vfx.I?.Burst(hitPos, new Color(0.28f, 0.96f, 1f), 28);
                    Game.Callout($"VORTEX IMPLOSION! {Num.Short(h.count)} BANKED!", 1.5f);
                }
                return;
            }

            // Continuous Plasma Vortex Tunnel (Hold Fire)
            if (In.Fire && hasHit && g.BagRoom > 0)
            {
                vortexFiring = true;
                Vfx.I?.Tether(4, hitPos, new Color(0.92f, 0.34f, 1f), 0.45f);
                fireAcc -= dt;
                if (fireAcc <= 0f)
                {
                    fireAcc = 0.075f;
                    float rad = g.St.F(Stat.VortexRadius) * 0.72f;
                    long want = Math.Min(g.BagRoom, Math.Max(20L, (long)Math.Ceiling(g.St[Stat.VortexPower] * g.CollectSpeedMult * 0.075)));
                    var h = Pile.I.Scoop(hitPos, rad, want);
                    if (h.count > 0)
                    {
                        g.Collect(h);
                        In.Rumble(0.24f, 0.35f, 0.08f);
                        FlyTokens.I?.SpawnHelix(h.from, 16, h.tier, h.jackpot, 0.85f);
                        FlyTokens.I?.SpawnAvalanche(h.from, rad * 0.9f, 8, h.tier, h.jackpot, 1.8f);
                    }
                }
            }
        }
    }
}
