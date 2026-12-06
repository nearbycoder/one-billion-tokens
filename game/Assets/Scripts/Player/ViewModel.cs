using UnityEngine;

namespace OBT
{
    /// Animates the active First-Person Blender Tool Viewmodel (idle sway, stride bob, scoop punch, charge shake, magnet hum).
    public class ViewModel : MonoBehaviour
    {
        public static ViewModel I { get; private set; }
        public GameObject[] models = new GameObject[5];

        static readonly Vector3[] BasePos = {
            new Vector3(0.32f, -0.26f, 0.44f), // 0: Hands
            new Vector3(0.30f, -0.28f, 0.56f), // 1: Power Shovel
            new Vector3(0.28f, -0.22f, 0.46f), // 2: Horseshoe Magnet
            new Vector3(0.30f, -0.24f, 0.48f), // 3: Portable Pocket Hopper
            new Vector3(0.30f, -0.23f, 0.556f), // 4: Cyclone Vortex Cannon (pivot scaled 0.82; keeps the intake on MuzzlePos)
        };
        static readonly Vector3[] BaseRot = {
            new Vector3(12f, -14f, 6f),
            new Vector3(16f, -12f, 4f),
            new Vector3(10f, -16f, 14f),
            new Vector3(8f, -18f, 0f),
            new Vector3(6f, -10f, 0f),
        };

        int shown = -1;
        float swapT, animT;

        public Vector3 MuzzlePos => transform.TransformPoint(new Vector3(0.28f, -0.14f, 0.72f));

        void Awake() { I = this; }

        void LateUpdate() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.ViewModel, pt); }

        void Tick()
        {
            var g = Game.I;
            var t = Tools.I;
            bool visible = g && g.playing && t && !In.Blocked;
            if (!visible)
            {
                for (int i = 0; i < models.Length; i++) if (models[i]) models[i].SetActive(false);
                shown = -1;
                return;
            }

            if (shown != t.slot)
            {
                shown = t.slot;
                swapT = 1f;
                for (int i = 0; i < models.Length; i++)
                    if (models[i]) models[i].SetActive(i == shown);
            }

            float dt = Time.deltaTime;
            swapT = Mathf.MoveTowards(swapT, 0f, dt * 5.2f);
            animT += dt;

            var m = shown >= 0 && shown < models.Length ? models[shown] : null;
            if (!m) return;

            float swing = t.swingPulse;
            float ch = t.chargeActive ? t.charge : 0f;
            float hum = (t.magnetFiring || t.vortexFiring) ? 1f : 0f;

            Vector3 p = BasePos[shown];
            Vector3 r = BaseRot[shown];

            // Gentle breathing sway + stride bob
            float spd = In.Move.magnitude;
            p.x += Mathf.Sin(animT * 2.1f) * 0.008f + Mathf.Cos(animT * 7.5f) * 0.012f * spd;
            p.y += Mathf.Cos(animT * 4.2f) * 0.006f - Mathf.Abs(Mathf.Sin(animT * 7.5f)) * 0.015f * spd;
            p.y -= swapT * 0.34f; // crisp equip rise

            // Charge pull-back & vibration
            if (ch > 0f)
            {
                p.z -= ch * 0.11f;
                p.x += Mathf.Sin(animT * 48f) * 0.006f * ch;
                r.x -= ch * 14f;
            }
            // Active scoop / slam punch
            if (swing > 0f)
            {
                float s = Mathf.Sin(swing * Mathf.PI);
                p.z += s * 0.14f;
                p.y -= s * 0.08f;
                r.x += s * 28f;
            }
            // Magnet / Vortex active energy recoil hum
            if (hum > 0f)
            {
                p.x += Mathf.Sin(animT * 52f) * 0.007f;
                p.y += Mathf.Cos(animT * 46f) * 0.007f;
                r.z += Mathf.Sin(animT * 32f) * 4.5f;
            }

            m.transform.localPosition = p;
            m.transform.localRotation = Quaternion.Euler(r);
        }
    }
}
