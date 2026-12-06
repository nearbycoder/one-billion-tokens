using UnityEngine;

namespace OBT
{
    /// Fluid, responsive arcade first-person player controller with dynamic token-pile walking,
    /// ramp traversal across all 6 pusher shelves, Hover-Jet thrusters, head-bob, FOV punch, and screen shake.
    [DefaultExecutionOrder(-20)]
    public class Player : MonoBehaviour
    {
        public static Player I { get; private set; }
        public Camera cam;
        public float yaw, pitch;

        const float EyeStand = 1.62f, EyeCrouch = 1.05f, PlayerRadius = 0.42f;
        Vector3 vel;
        bool grounded;
        float coyoteT, bobT, shakeAmt, dentDist, eyeH = EyeStand;
        bool legDayArmed, legDayUsedShortcut;

        void Awake()
        {
            I = this;
            if (!cam) cam = GetComponentInChildren<Camera>();
        }

        public void Teleport(Vector3 pos)
        {
            transform.position = pos;
            vel = Vector3.zero;
            grounded = true;
            legDayUsedShortcut = true;
        }

        public void Shake(float amount)
        {
            shakeAmt = Mathf.Min(1.2f, shakeAmt + amount * Settings.Shake);
        }

        public static float GroundAt(float x, float z)
        {
            float s = VaultLayout.StructuralGround(x, z);
            if (Pile.I && Pile.InBounds(x, z))
            {
                float ph = Pile.I.HeightAt(x, z);
                if (ph > s) return ph;
            }
            return s;
        }

        void Update() { long pt = Perf.T; Tick(); Perf.Add(Perf.K.Player, pt); }

        void Tick()
        {
            In.Track();
            var g = Game.I;
            if (!g || !g.playing)
            {
                // Slow attract-mode drift over the pusher shelves toward the bonus wheel and payout slot
                if (cam)
                {
                    float t = Time.unscaledTime * 0.14f;
                    // (±4 m keeps it inside the Service Deck arch: its pillars stand at x ±7.2, just ahead of the camera,
                    // and the old ±7.5 swing parked the title camera inside one for several seconds of every cycle)
                    transform.position = new Vector3(Mathf.Sin(t) * 4.0f, 3.6f + Mathf.Sin(t * 1.5f) * 0.4f, -33.4f);
                    cam.transform.localPosition = Vector3.zero;
                    cam.transform.rotation = Quaternion.LookRotation((new Vector3(0, -3.5f, 18f) - transform.position).normalized);
                    cam.fieldOfView = 72f;
                }
                return;
            }

            float dt = Time.deltaTime;

            // 1. Look
            var look = In.Look;
            yaw = (yaw + look.x) % 360f;
            pitch = Mathf.Clamp(pitch - look.y, -84f, 84f);

            // 2. Horizontal movement (snappy arcade ground response + air control!)
            var mv = In.Move;
            float baseSpeed = (In.Sprint ? 8.8f : 5.9f) * g.St.F(Stat.MoveSpeed) * (1f + g.flow * 0.24f);
            if (In.Crouch) baseSpeed *= 0.58f;
            var fwd = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
            var right = Quaternion.Euler(0, yaw, 0) * Vector3.right;
            Vector3 wish = (fwd * mv.y + right * mv.x) * baseSpeed;
            float accel = grounded ? 18f : 6.5f;
            vel.x = Mathf.Lerp(vel.x, wish.x, 1f - Mathf.Exp(-accel * dt));
            vel.z = Mathf.Lerp(vel.z, wish.z, 1f - Mathf.Exp(-accel * dt));

            // 3. Jump + Coyote Time + Hover-Jet Thrusters
            if (grounded) coyoteT = 0.12f;
            else coyoteT -= dt;

            if (In.JumpDown && coyoteT > 0f)
            {
                vel.y = 7.4f * g.St.F(Stat.JumpPower);
                grounded = false;
                coyoteT = 0f;
            }
            else if (In.Jump && !grounded && g.St.Has(Stat.UJetpack) && vel.y < 8.5f)
            {
                vel.y += 28.5f * dt;
                legDayUsedShortcut = true;
            }

            vel.y -= 21.5f * dt;
            if (vel.y < -28f) vel.y = -28f;

            // 4. Integrate & Clamp inside Vault + Lobby bounds
            Vector3 p = transform.position;
            Vector3 next = p + vel * dt;
            ClampBounds(ref next);

            // A pusher sliding into you shoves you ahead of its face, like any other token
            if (VaultLayout.PusherAt(next.x, next.z, out float pFace, out float pTop) && next.y < pTop - 0.3f)
                next.z = pFace + 0.04f;

            float gnd = GroundAt(next.x, next.z);
            float curGnd = GroundAt(p.x, p.z);
            // Smooth step-up over token slopes & staircase treads up to 0.78m
            if (next.y <= gnd + 0.05f && gnd - p.y <= 0.85f)
            {
                next.y = gnd;
                vel.y = 0f;
                grounded = true;
            }
            else if (next.y < gnd)
            {
                // Hit a steep terraced riser wall -> slide horizontally against it
                if (gnd - curGnd > 0.85f)
                {
                    float gx = GroundAt(next.x, p.z);
                    float gz = GroundAt(p.x, next.z);
                    if (gx - p.y <= 0.85f) { next.z = p.z; vel.z = 0; gnd = gx; }
                    else if (gz - p.y <= 0.85f) { next.x = p.x; vel.x = 0; gnd = gz; }
                    else { next.x = p.x; next.z = p.z; vel.x = vel.z = 0; gnd = curGnd; }
                }
                if (next.y <= gnd) { next.y = gnd; vel.y = 0f; grounded = true; }
            }
            else
            {
                grounded = false;
            }

            float walked = Vector2.Distance(new Vector2(p.x, p.z), new Vector2(next.x, next.z));
            if (walked > 0.001f) g.S.Inc("walked", walked);
            transform.position = next;

            // Leave subtle smooth footprints every ~0.28m (prevents hammering Pile texture every micro-frame!)
            if (grounded && walked > 0.005f && Pile.I && Pile.InBounds(next.x, next.z))
            {
                dentDist += walked;
                if (dentDist >= 0.28f)
                {
                    dentDist = 0f;
                    Pile.I.Dent(next, 0.55f, 0.08f);
                    // Boot-kick loose physical coins scattering gently off your shoes as you wade through the pile!
                    if (Pile.I.HeightAt(next.x, next.z) > VaultLayout.StructuralGround(next.x, next.z) + 0.05f)
                        FlyTokens.I?.SpawnAvalanche(next, 0.42f, 3, VaultLayout.TierAt(next.z), false, 1.15f);
                }
            }

            // Track shelf discovery & the "Leg Day, Apparently" ramp climb achievement
            if (VaultLayout.ReachedShelf(next, out int fl))
            {
                World.I?.NotifyFloorReached(fl);
                if (fl >= 5) { legDayArmed = true; legDayUsedShortcut = false; }
            }
            else if (legDayArmed && !legDayUsedShortcut && next.y >= -0.4f)
            {
                legDayArmed = false;
                g.S.Max("leg_day", 1);
            }

            // 5. Camera eye height, arcade head-bob, screen shake & dynamic Flow FOV
            if (cam)
            {
                eyeH = Mathf.Lerp(eyeH, In.Crouch ? EyeCrouch : EyeStand, 1f - Mathf.Exp(-14f * dt));
                float horizSpeed = new Vector2(vel.x, vel.z).magnitude;
                Vector3 bob = Vector3.zero;
                if (Settings.HeadBob && grounded && horizSpeed > 0.4f)
                {
                    bobT += dt * horizSpeed * 1.45f;
                    bob = new Vector3(Mathf.Cos(bobT) * 0.028f, Mathf.Abs(Mathf.Sin(bobT)) * 0.048f, 0f);
                }
                shakeAmt = Mathf.MoveTowards(shakeAmt, 0f, dt * 2.8f);
                Vector3 shk = shakeAmt > 0f
                    ? new Vector3(Random.Range(-1f, 1f), Random.Range(-1f, 1f), 0f) * (shakeAmt * 0.08f)
                    : Vector3.zero;

                cam.transform.localPosition = new Vector3(0f, eyeH, 0f) + bob + shk;
                cam.transform.localRotation = Quaternion.Euler(pitch, yaw, 0f);
                float targetFov = Settings.Fov + (In.Sprint && horizSpeed > 4f ? 4.5f : 0f) + g.flow * 5.5f;
                cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, targetFov, 1f - Mathf.Exp(-8f * dt));
            }
        }

        static void ClampBounds(ref Vector3 p)
        {
            float maxPit = VaultLayout.Half - PlayerRadius - 0.35f;
            if (p.z < VaultLayout.LobbyFrontZ)
            {
                p.x = Mathf.Clamp(p.x, -VaultLayout.LobbyHalfX + PlayerRadius + 0.4f, VaultLayout.LobbyHalfX - PlayerRadius - 0.4f);
                p.z = Mathf.Clamp(p.z, VaultLayout.LobbyBackZ + PlayerRadius + 0.5f, VaultLayout.Half);
            }
            else
            {
                p.x = Mathf.Clamp(p.x, -maxPit, maxPit);
                // Closed shelf gates are solid light curtains along the ledge
                p.z = Mathf.Clamp(p.z, VaultLayout.LobbyBackZ, Mathf.Min(maxPit, VaultLayout.AccessZ - PlayerRadius - 0.2f));
            }
        }
    }
}
