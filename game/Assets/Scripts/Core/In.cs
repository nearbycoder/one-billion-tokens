using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace OBT
{
    public enum Device { Keys, Pad, Touch }

    /// Unified input layer for Keyboard+Mouse, Xbox Controller (with hot-plug detection & inline glyph switching),
    /// iOS/Mobile Touch, and automated Playtest Bot overrides.
    public static class In
    {
        public static bool Menu, Scene;
        public static bool Blocked => Menu || Scene;

        // Bot override fields (Bot plays through exact same input layer!)
        public static bool Bot, bFire, bAlt, bJump, bSprint, bInteract, bCrouch;
        public static Vector2 bMove, bLook;
        public static int bSlot = -1;
        static bool prevBotJump, prevBotInteract;

        public static Device Device = Application.isMobilePlatform ? Device.Touch : Device.Keys;
        public static event System.Action Changed, Unplugged;

        static Keyboard K => Keyboard.current;
        static Mouse M => Mouse.current;
        static Gamepad G => Gamepad.current;

        static bool Held(Key k) => K != null && K[k].isPressed;
        static bool Hit(Key k) => !Bot && K != null && K[k].wasPressedThisFrame;
        static bool Pad(System.Func<Gamepad, ButtonControl> b) => G != null && b(G).isPressed;
        static bool PadHit(System.Func<Gamepad, ButtonControl> b) => !Bot && G != null && b(G).wasPressedThisFrame;
        static bool Touching => Device == Device.Touch;

        static bool ready, hush;
        static float mouseT = -9f, menuKeyT = -10f;
        static float rumbleLeft, rumbleLo, rumbleHi;
        static float navRepeatT;
        static Vector2Int navLast;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reset()
        {
            InputSystem.onDeviceChange -= OnDeviceChange;
            Changed = Unplugged = null;
            ready = hush = Menu = Scene = Bot = false;
        }

        static void OnDeviceChange(InputDevice d, InputDeviceChange c)
        {
            if (!(d is Gamepad)) return;
            if (c == InputDeviceChange.Added || c == InputDeviceChange.Reconnected || c == InputDeviceChange.Enabled)
                Pick(Device.Pad);
            else if ((c == InputDeviceChange.Removed || c == InputDeviceChange.Disconnected) && Device == Device.Pad)
            {
                foreach (var g in Gamepad.all)
                    if (g != d && g.added) return;
                Pick(Application.isMobilePlatform ? Device.Touch : Device.Keys);
                Unplugged?.Invoke();
            }
        }

        public static void Pick(Device d)
        {
            if (Device == d) return;
            Device = d;
            Changed?.Invoke();
        }

        static bool AnyPadButton => G != null && (
            G.buttonSouth.isPressed || G.buttonWest.isPressed || G.buttonEast.isPressed || G.buttonNorth.isPressed ||
            G.startButton.isPressed || G.selectButton.isPressed || G.rightTrigger.isPressed || G.leftTrigger.isPressed ||
            G.leftShoulder.isPressed || G.rightShoulder.isPressed);

        public static void Track()
        {
            if (!ready)
            {
                ready = true;
                InputSystem.onDeviceChange += OnDeviceChange;
                if (G != null && !Bot) Pick(Device.Pad);
            }
            TickRumble();
            if (Bot) return;

            bool touch = Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed;
            bool click = M != null && (M.leftButton.isPressed || M.rightButton.isPressed) && !touch;
            if (M != null && (M.delta.ReadValue().sqrMagnitude > 9f || click)) mouseT = Time.unscaledTime;
            if (hush && !click && !touch && !AnyPadButton && !Held(Key.Space) && !Held(Key.E) && !Held(Key.Enter)) hush = false;
            if (Menu && (MenuArrows != Vector2Int.zero || Hit(Key.Enter))) menuKeyT = Time.unscaledTime;

            if (touch)
                Pick(Device.Touch);
            else if (G != null && (G.leftStick.ReadValue().sqrMagnitude > 0.1f || G.rightStick.ReadValue().sqrMagnitude > 0.1f ||
                                   G.dpad.ReadValue().sqrMagnitude > 0.1f || AnyPadButton))
                Pick(Device.Pad);
            // A phone's Back button arrives as Escape: it pauses, but it doesn't mean a keyboard is in use
            else if ((K != null && K.anyKey.wasPressedThisFrame && !(Application.isMobilePlatform && K.escapeKey.wasPressedThisFrame)) ||
                     (click && Device != Device.Touch))
                Pick(Device.Keys);
        }

        public static void Hush() => hush = !Bot;
        public static bool Arrow => Device == Device.Keys || (Device == Device.Pad && Time.unscaledTime - mouseT < 1.5f);
        public static bool ByKeys => Device == Device.Keys && menuKeyT > mouseT;
        public static bool PadOrKeys => Device == Device.Pad || ByKeys;

        // ---- Inline Button Sprite Formatting ----
        static string Pic(string n) => $"<sprite name=\"{n}\">";

        static readonly Dictionary<string, string> keysMap = new Dictionary<string, string>
        {
            ["[USE]"]   = Pic("key_e"),      ["[FIRE]"]  = Pic("mouse_l"),     ["[ALT]"]    = Pic("mouse_r"),
            ["[MOVE]"]  = Pic("key_wasd"),   ["[LOOK]"]  = Pic("mouse_move"),  ["[JUMP]"]   = Pic("key_space"),
            ["[RUN]"]   = Pic("key_shift"),  ["[DUCK]"]  = Pic("key_ctrl"),    ["[SWAP]"]   = Pic("mouse_wheel"),
            ["[SHOP]"]  = Pic("key_tab"),    ["[TREE]"]  = Pic("key_q"),       ["[STATS]"]  = Pic("key_i"),
            ["[PAUSE]"] = Pic("key_esc"),    ["[OK]"]    = Pic("mouse_l"),     ["[BACK]"]   = Pic("key_esc"),
        };

        static readonly Dictionary<string, string> padMap = new Dictionary<string, string>
        {
            ["[USE]"]    = Pic("pad_x"),     ["[FIRE]"]   = Pic("pad_rt"),     ["[ALT]"]    = Pic("pad_lt"),
            ["[MOVE]"]   = Pic("pad_ls"),    ["[LOOK]"]   = Pic("pad_rs"),     ["[JUMP]"]   = Pic("pad_a"),
            ["[RUN]"]    = Pic("pad_l3"),    ["[DUCK]"]   = Pic("pad_b"),      ["[SWAP]"]   = Pic("pad_lb") + Pic("pad_rb"),
            ["[SHOP]"]   = Pic("pad_y"),     ["[TREE]"]   = Pic("pad_up"),     ["[STATS]"]  = Pic("pad_right"),
            ["[PAUSE]"]  = Pic("pad_menu"),  ["[OK]"]     = Pic("pad_a"),      ["[BACK]"]   = Pic("pad_b"),
            ["[MANY]"]   = Pic("pad_x"),     ["[ALL]"]    = Pic("pad_y"),      ["[PAGE]"]   = Pic("pad_lb") + Pic("pad_rb"),
            ["[CAT]"]    = Pic("pad_lt") + Pic("pad_rt"), ["[SCROLL]"] = Pic("pad_rs"), ["[ADJUST]"] = Pic("pad_dpad"),
        };

        static readonly Dictionary<string, string> touchMap = new Dictionary<string, string>
        {
            ["[USE]"]   = Pic("tap_use"),   ["[FIRE]"]  = Pic("tap_fire"),   ["[ALT]"]    = Pic("tap_alt"),
            ["[MOVE]"]  = "Left Thumb",     ["[LOOK]"]  = "Right Thumb",     ["[JUMP]"]   = Pic("tap_jump"),
            ["[RUN]"]   = "Push Stick",     ["[DUCK]"]  = Pic("tap_crouch"), ["[SWAP]"]   = "Tool Bar",
            ["[SHOP]"]  = Pic("tap_shop"),  ["[TREE]"]  = Pic("tap_tree"),   ["[STATS]"]  = "Stats",
            ["[PAUSE]"] = Pic("tap_pause"), ["[OK]"]    = Pic("tap_next"),   ["[BACK]"]   = "Back",
        };

        public static string Say(string s)
        {
            if (string.IsNullOrEmpty(s) || s.IndexOf('[') < 0) return s;
            var map = Device == Device.Pad ? padMap : Touching ? touchMap : keysMap;
            foreach (var kv in map) s = s.Replace(kv.Key, kv.Value);
            return s;
        }

        public static string PadSay(string s)
        {
            if (string.IsNullOrEmpty(s)) return s;
            foreach (var kv in padMap) s = s.Replace(kv.Key, kv.Value);
            return s;
        }

        // ---- Gameplay Controls ----
        public static Vector2 Move
        {
            get
            {
                if (Blocked) return default;
                if (Bot) return bMove;
                var v = new Vector2(
                    (Held(Key.D) || Held(Key.RightArrow) ? 1 : 0) - (Held(Key.A) || Held(Key.LeftArrow) ? 1 : 0),
                    (Held(Key.W) || Held(Key.UpArrow) ? 1 : 0) - (Held(Key.S) || Held(Key.DownArrow) ? 1 : 0));
                if (G != null) v += G.leftStick.ReadValue();
                if (Touching) v += TouchPad.Move;
                return Vector2.ClampMagnitude(v, 1f);
            }
        }

        public static Vector2 Look
        {
            get
            {
                if (Blocked) return default;
                if (Bot) { var l = bLook; bLook = default; return l; }
                Vector2 v = (M != null && !Touching && Cursor.lockState == CursorLockMode.Locked)
                    ? M.delta.ReadValue() * (0.09f * Settings.LookSens)
                    : default;
                if (G != null)
                {
                    var r = G.rightStick.ReadValue();
                    if (r.sqrMagnitude > 0.015f)
                        v += r * (r.magnitude * 185f * Time.deltaTime * Settings.LookSens);
                }
                if (Touching) v += TouchPad.Look * Settings.LookSens;
                if (Settings.InvertY) v.y = -v.y;
                return v;
            }
        }

        static bool Mouse1 => M != null && !Touching && M.leftButton.isPressed;
        static bool Mouse2 => M != null && !Touching && M.rightButton.isPressed;

        public static bool Fire => !Blocked && (Bot ? bFire : !hush && (Mouse1 || Pad(g => g.rightTrigger) || TouchPad.Held("fire")));
        public static bool FireDown => !Blocked && (Bot ? bFire : !hush && ((M != null && !Touching && M.leftButton.wasPressedThisFrame) || PadHit(g => g.rightTrigger) || TouchPad.Down("fire")));
        public static bool FireUp => !Blocked && (Bot ? !bFire : ((M != null && !Touching && M.leftButton.wasReleasedThisFrame) || (G != null && G.rightTrigger.wasReleasedThisFrame) || TouchPad.Up("fire")));

        public static bool Alt => !Blocked && (Bot ? bAlt : !hush && (Mouse2 || Pad(g => g.leftTrigger) || TouchPad.Held("alt")));
        public static bool AltDown => !Blocked && (Bot ? bAlt : !hush && ((M != null && !Touching && M.rightButton.wasPressedThisFrame) || PadHit(g => g.leftTrigger) || TouchPad.Down("alt")));
        public static bool AltUp => !Blocked && (Bot ? !bAlt : ((M != null && !Touching && M.rightButton.wasReleasedThisFrame) || (G != null && G.leftTrigger.wasReleasedThisFrame) || TouchPad.Up("alt")));

        public static bool Jump => !Blocked && (Bot ? bJump : !hush && (Held(Key.Space) || Pad(g => g.buttonSouth) || TouchPad.Held("jump")));
        public static bool JumpDown
        {
            get
            {
                if (Blocked) return false;
                if (Bot) { bool d = bJump && !prevBotJump; prevBotJump = bJump; return d; }
                return !hush && (Hit(Key.Space) || PadHit(g => g.buttonSouth) || TouchPad.Down("jump"));
            }
        }

        public static bool Sprint => !Blocked && (Bot ? bSprint :
            Held(Key.LeftShift) || Pad(g => g.leftStickButton) ||
            (Device == Device.Pad && G != null && G.leftStick.ReadValue().magnitude > 0.94f) ||
            (Touching && TouchPad.Run));

        public static bool Crouch => !Blocked && (Bot ? bCrouch : Held(Key.LeftCtrl) || Held(Key.C) || Pad(g => g.buttonEast) || TouchPad.Held("crouch"));

        public static bool Interact => !Blocked && (Bot ? bInteract : !hush && (Held(Key.E) || Pad(g => g.buttonWest) || TouchPad.Held("use")));
        public static bool InteractDown
        {
            get
            {
                if (Blocked) return false;
                if (Bot) { bool d = bInteract && !prevBotInteract; prevBotInteract = bInteract; return d; }
                return !hush && (Hit(Key.E) || PadHit(g => g.buttonWest) || TouchPad.Down("use"));
            }
        }

        public static int SlotDelta
        {
            get
            {
                if (Blocked || Bot) return 0;
                int d = 0;
                if (M != null)
                {
                    float sc = M.scroll.ReadValue().y;
                    if (sc > 0.5f) d = -1;
                    else if (sc < -0.5f) d = 1;
                }
                if (PadHit(g => g.rightShoulder)) d = 1;
                if (PadHit(g => g.leftShoulder)) d = -1;
                return d;
            }
        }

        public static int DirectSlot
        {
            get
            {
                if (Blocked) return -1;
                if (Bot) { int s = bSlot; bSlot = -1; return s; }
                if (TouchPad.Slot >= 0) return TouchPad.Slot;
                if (Hit(Key.Digit1)) return 0;
                if (Hit(Key.Digit2)) return 1;
                if (Hit(Key.Digit3)) return 2;
                if (Hit(Key.Digit4)) return 3;
                if (Hit(Key.Digit5)) return 4;
                return -1;
            }
        }

        // ---- Menu Shortcuts & Controller Navigation ----
        public static bool Shop => !Bot && (Hit(Key.Tab) || PadHit(g => g.buttonNorth) || TouchPad.Down("shop"));
        public static bool Tree => !Bot && (Hit(Key.Q) || PadHit(g => g.dpad.up) || TouchPad.Down("tree"));
        public static bool Stats => !Bot && (Hit(Key.I) || PadHit(g => g.dpad.right) || TouchPad.Down("stats"));
        public static bool Esc => !Bot && (Hit(Key.Escape) || PadHit(g => g.startButton) || TouchPad.Down("pause"));

        public static bool Submit => !Bot && (Hit(Key.Enter) || Hit(Key.Space) || PadHit(g => g.buttonSouth));
        public static bool Back => !Bot && (Hit(Key.Escape) || Hit(Key.Backspace) || PadHit(g => g.buttonEast));
        public static bool Many => !Bot && (Hit(Key.X) || PadHit(g => g.buttonWest));
        public static bool All => !Bot && (Hit(Key.Y) || PadHit(g => g.buttonNorth));
        public static int Page => Bot ? 0 : (PadHit(g => g.rightShoulder) ? 1 : PadHit(g => g.leftShoulder) ? -1 : 0);
        public static int Category => Bot ? 0 : (PadHit(g => g.rightTrigger) ? 1 : PadHit(g => g.leftTrigger) ? -1 : 0);
        public static float ScrollStick => Bot || G == null ? 0f : G.rightStick.ReadValue().y;

        static Vector2Int MenuArrows => new Vector2Int(
            (Hit(Key.RightArrow) || Hit(Key.D) ? 1 : 0) - (Hit(Key.LeftArrow) || Hit(Key.A) ? 1 : 0),
            (Hit(Key.UpArrow) || Hit(Key.W) ? 1 : 0) - (Hit(Key.DownArrow) || Hit(Key.S) ? 1 : 0));

        public static Vector2Int Nav
        {
            get
            {
                if (Bot) return Vector2Int.zero;
                var k = MenuArrows;
                if (k != Vector2Int.zero) return k;
                if (G == null) return Vector2Int.zero;
                Vector2 raw = G.dpad.ReadValue() + G.leftStick.ReadValue();
                Vector2Int cur = Vector2Int.zero;
                if (Mathf.Abs(raw.x) > 0.45f || Mathf.Abs(raw.y) > 0.45f)
                {
                    if (Mathf.Abs(raw.x) > Mathf.Abs(raw.y)) cur = new Vector2Int(raw.x > 0 ? 1 : -1, 0);
                    else cur = new Vector2Int(0, raw.y > 0 ? 1 : -1);
                }
                if (cur == Vector2Int.zero) { navLast = Vector2Int.zero; navRepeatT = 0f; return Vector2Int.zero; }
                if (cur != navLast) { navLast = cur; navRepeatT = 0.28f; return cur; }
                navRepeatT -= Time.unscaledDeltaTime;
                if (navRepeatT <= 0f) { navRepeatT = 0.11f; return cur; }
                return Vector2Int.zero;
            }
        }

        // ---- Xbox Controller Rumble ----
        public static void Rumble(float lo, float hi, float dur)
        {
            if (Bot || Device != Device.Pad || !Settings.Rumble || G == null) return;
            rumbleLo = Mathf.Max(rumbleLo, lo);
            rumbleHi = Mathf.Max(rumbleHi, hi);
            rumbleLeft = Mathf.Max(rumbleLeft, dur);
            G.SetMotorSpeeds(rumbleLo, rumbleHi);
        }

        public static void StopRumble()
        {
            rumbleLeft = rumbleLo = rumbleHi = 0f;
            if (G != null) G.SetMotorSpeeds(0f, 0f);
        }

        static void TickRumble()
        {
            if (rumbleLeft <= 0f) return;
            rumbleLeft -= Time.unscaledDeltaTime;
            if (rumbleLeft <= 0f) StopRumble();
        }
    }
}
