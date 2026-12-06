using System.Collections.Generic;
using UnityEngine;

namespace OBT
{
    /// Hovering CRT-visor Arcade Sweeper Bots ("Vault Buddies") that actively fly over the token canyon,
    /// scoop real physical tokens from Pile.I, and deliver them to the nearest active Deposit Station or Wall Chute!
    public class SweeperFlock : MonoBehaviour
    {
        public static SweeperFlock I { get; private set; }
        public GameObject botPrefab;

        class Drone
        {
            public GameObject go;
            public Vector3 target;
            public CarryLoad load;
            public bool delivering;
            public float hoverPhase, wait;
        }

        readonly List<Drone> drones = new List<Drone>();
        public int Count => drones.Count;

        void Awake() { I = this; }

        public void SyncCount()
        {
            var g = Game.I;
            if (!g || !botPrefab) return;
            int want = g.S.Lvl("bot_fleet") > 0 ? Mathf.Clamp((int)g.St[Stat.BotCount], 0, 24) : 0;
            while (drones.Count < want)
            {
                var go = Instantiate(botPrefab, transform);
                go.SetActive(true);
                float ang = drones.Count * 1.1f;
                go.transform.position = VaultLayout.DepositPos + new Vector3(Mathf.Cos(ang) * 4f, 3.2f, 6f + Mathf.Sin(ang) * 3f);
                drones.Add(new Drone { go = go, hoverPhase = Random.value * 6.28f, target = go.transform.position });
            }
            while (drones.Count > want)
            {
                int last = drones.Count - 1;
                if (drones[last].go) Destroy(drones[last].go);
                drones.RemoveAt(last);
            }
        }

        public void ClearAll()
        {
            foreach (var d in drones) if (d.go) Destroy(d.go);
            drones.Clear();
        }

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Sweepers, pt); }

        void Tick()
        {
            var g = Game.I;
            if (!g || !g.playing || !Pile.I) return;
            SyncCount();
            if (drones.Count == 0) return;

            float dt = Time.deltaTime;
            float spd = 8.5f * g.St.F(Stat.BotSpeed);
            long haulCap = System.Math.Max(10L, (long)g.St[Stat.BotPower]);

            for (int i = 0; i < drones.Count; i++)
            {
                var d = drones[i];
                d.hoverPhase += dt * 3.8f;
                if (d.wait > 0f) { d.wait -= dt; continue; }

                Vector3 pos = d.go.transform.position;
                Vector3 goal = d.target + Vector3.up * (1.25f + Mathf.Sin(d.hoverPhase) * 0.22f);
                Vector3 diff = goal - pos;
                float dist = diff.magnitude;

                if (dist > 0.65f)
                {
                    Vector3 dir = diff / dist;
                    d.go.transform.position = pos + dir * Mathf.Min(dist, spd * dt);
                    Vector3 flat = new Vector3(dir.x, 0, dir.z);
                    if (flat.sqrMagnitude > 0.001f)
                        d.go.transform.rotation = Quaternion.Slerp(d.go.transform.rotation, Quaternion.LookRotation(flat), dt * 6f);
                }
                else
                {
                    if (!d.delivering)
                    {
                        var h = Pile.I.Scoop(d.target, 1.35f, haulCap);
                        if (h.count > 0)
                        {
                            d.load.Add(h);
                            g.S.collected += h.count;
                            d.delivering = true;
                            d.target = World.I ? World.I.NearestDropoff(pos) : VaultLayout.DepositPos;
                            d.wait = 0.22f;
                            if (!In.Bot && i < 6 && Player.I && (Player.I.transform.position - pos).sqrMagnitude < 26f * 26f)
                                Vfx.I?.Lightning(pos, h.from, new Color(0.25f, 0.95f, 1f), 0.2f, 0.18f, 0.5f); // soft tractor tether
                        }
                        else if (Pile.I.FindTokens(new Vector3(Random.Range(-22f, 22f), 0, Random.Range(-22f, 22f)), out var next))
                        {
                            d.target = next;
                        }
                    }
                    else
                    {
                        if (d.load.count > 0)
                        {
                            g.Bank(d.load, d.target, true, true);
                            g.S.Inc("bot_deliveries");
                            if (!In.Bot && i < 6) FlyTokens.I?.SpawnArc(pos, d.target, 4, d.load.tier, d.load.jackpot);
                            d.load = default;
                        }
                        d.delivering = false;
                        d.wait = 0.18f;
                        if (Pile.I.FindTokens(new Vector3(Random.Range(-24f, 24f), 0, Random.Range(-24f, 24f)), out var next))
                            d.target = next;
                    }
                }
            }
        }
    }
}
