using System;
using UnityEngine;

namespace OBT
{
    /// Grand Arcade Token Redeemer (Main Deposit Station) & Deployable Portable Pocket Hoppers:
    /// Handles smooth high-speed token banking via BOTH Interact (E/X) and Primary Fire (LMB/RT) while aimed,
    /// physical flying token arcs, rising-pitch counter chimes, accurate whole-haul callouts, and 3D LED readout!
    public class DepositStation : MonoBehaviour
    {
        public bool isPortable;
        public Transform trayPoint;
        public TextMesh counterText;

        float bankAcc, tickAudioT, pitchRamp;
        bool wasBanking;
        long sessionTokens;
        double sessionCredits;

        public Vector3 TrayWorldPos => trayPoint ? trayPoint.position : transform.position + Vector3.up * 1.05f;

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Deposit, pt); }

        void Tick()
        {
            var g = Game.I;
            if (!g) return;

            if (counterText && !isPortable)
            {
                counterText.text = g.S.banked.ToString("0000000000");
            }

            if (!g.playing || In.Blocked || !Player.I) return;

            float dist = Vector3.Distance(Player.I.transform.position, transform.position);
            bool inRange = dist <= (isPortable ? 3.5f : 4.2f);
            bool focused = World.I && World.I.focusObj == gameObject;
            bool wantsBank = inRange && g.bag.count > 0 &&
                (In.Interact || (In.Bot && In.bInteract) || (focused && In.Fire));

            if (wantsBank)
            {
                if (!wasBanking)
                {
                    wasBanking = true;
                    sessionTokens = 0;
                    sessionCredits = 0;
                }
                float dt = Time.deltaTime;
                double rate = g.St[Stat.BankSpeed] * (1.0 + g.flow * 0.5) * (isPortable ? 1.15 : 1.0);
                // Keep banking snappy (~0.5 - 2.2s per full bag) at every tier!
                rate = Math.Max(rate, g.BagCap * 0.45);
                bankAcc += (float)(rate * dt);
                long n = Math.Min(g.bag.count, (long)Math.Floor(bankAcc));
                if (n > 0)
                {
                    bankAcc -= n;
                    var chunk = g.bag.Take(n);
                    double paid = g.Bank(chunk, TrayWorldPos, true, false);
                    sessionTokens += chunk.count;
                    sessionCredits += paid;
                    pitchRamp = Mathf.Min(1.65f, pitchRamp + dt * 0.48f);
                    tickAudioT -= dt;
                    if (tickAudioT <= 0f)
                    {
                        tickAudioT = 0.062f;
                        Sfx.Play("bank_tick", 0.65f, 0.03f, 0.92f + pitchRamp * 0.35f);
                        In.Rumble(0.14f, 0.25f, 0.06f);
                        var ct = Player.I.cam.transform;
                        Vector3 from = ct.position + ct.forward * 0.6f - ct.up * 0.45f; // out of the bag, low in view
                        FlyTokens.I?.SpawnArc(from, TrayWorldPos, 6, chunk.tier, chunk.jackpot);
                    }
                    if (g.bag.count == 0)
                    {
                        FinishBurst(true);
                    }
                }
            }
            else if (wasBanking)
            {
                FinishBurst(false);
            }
        }

        void FinishBurst(bool emptied)
        {
            if (sessionTokens > 0)
            {
                if (emptied)
                {
                    Sfx.Play("bank_done", 0.82f);
                    Vfx.I?.Burst(TrayWorldPos, new Color(1f, 0.85f, 0.28f), 18);
                }
                Game.Callout($"BANKED {Num.Short(sessionTokens)} · +{Num.Credits(sessionCredits)}", 1.35f);
            }
            wasBanking = false;
            pitchRamp = 0f;
            bankAcc = 0f;
            sessionTokens = 0;
            sessionCredits = 0;
        }
    }
}
