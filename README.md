<p align="center"><img src="art/logo/logo.png" width="560" alt="1 Billion Tokens"></p>

Shrink down inside the **Coin-Pusher Colossus**, a giant glass arcade coin-pusher holding **exactly `1,000,000,000` arcade tokens** on six stepped pusher shelves. Start on the operator's Service Deck with empty pockets and bare hands. Dig the token beds while chrome pusher blocks shove coins over each ledge. Buy Shelf Gate Keys to reach richer alloys further down, restore gutter chutes, token elevators, conveyors and hovering Sweeper Bots, and clear the machine all the way to the glowing PAYOUT slot.

**Play it free in your browser:** [nearbycoder.github.io/one-billion-tokens/play](https://nearbycoder.github.io/one-billion-tokens/play/) · **Watch the trailer:** [nearbycoder.github.io/one-billion-tokens](https://nearbycoder.github.io/one-billion-tokens/#trailer) · **Download for Windows, Mac, Linux or Android:** [latest release](https://github.com/nearbycoder/one-billion-tokens/releases/latest)

The machine talks. The Colossus is a voiced character who gloats, bargains and finally begs as you dig toward its PAYOUT slot; see [docs/STORY.md](docs/STORY.md).

Free and open source for **macOS, Windows, Linux, iOS (iPhone & iPad), and WebGL (GitHub Pages)** — with full **Keyboard + Mouse**, **Xbox Controller**, and **Touch** support that switches on-screen guides live!

## Controls

Plug in an Xbox controller, type on a keyboard, or tap a touchscreen at any moment — every prompt and menu switches glyphs automatically.

| Action | Keyboard & Mouse | Xbox Controller | iOS / Touch |
| --- | --- | --- | --- |
| Walk, Jump, Sprint | W A S D, Space, Shift | Left Stick, A, Push Full / L3 | Floating Left Stick, Jump |
| Scoop / Pull / Place Hopper | Left Click | RT | Primary Action Button |
| Special (Perfect Grip / Jackhammer / Tesla / Vortex) | Right Click | LT | Lightning Button |
| Bank Tokens / Interact / Cargo Lift | E | X | Interact Button |
| Switch Tools (1–5) | 1–5 or Mouse Wheel | LB / RB | Tap Tool Hotbar |
| Proficiency Skill Tree (7 Branches, 105 Nodes) | Q | D-Pad Up | Tap Proficiencies Badge |
| Upgrades Shop | Tab | Y | Tap Upgrades Badge |
| Vault Stats, Achievements & Relics | I | D-Pad Right | Tap Stats Badge |
| Pause & Settings (Audio & Graphics) | Esc | Menu | Tap Pause |

## Build & Modify

Requires **Unity 6000.3.29f1** and **Blender 5.3.0** (for editing 3D models).

```sh
# Rebuild all Blender 3D models
for f in token cabinet cabinet_heroes machines lobby_props tools relics; do
  blender -b --factory-startup -P art/blender/${f}.py
done

# Re-settle the token pile layout (offline coin-drop simulation, ~45 s)
uv run --with numpy --with scipy --with pillow python art/pile/deposit.py --domain 64

# Rebuild procedural textures and button glyphs
uv run --with pillow --with numpy python art/textures/surfaces.py
uv run --with pillow --with numpy --with resvg-py python art/textures/arcade_wall.py
uv run --with pillow --with resvg-py python art/ui/buttons.py

# Regenerate the sound effects, music and voices with ElevenLabs (needs an API key; see docs/STORY.md,
# which also covers filming and cutting the trailer)
ELEVENLABS_API_KEY=... uv run --with numpy --with scipy --with soundfile --with pyloudnorm --with librosa \
  python art/audio/eleven.py sfx music vo

# Rebuild Unity scene + macOS build (also supports Windows, Linux, Web, Ios)
/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity \
  -batchmode -quit -projectPath game -executeMethod OBT.EditorTools.Builder.CliMac

# Sign and notarize the Mac app, then write OneBillionTokens-Mac.dmg and .zip (needs a Developer ID
# Application certificate and a notarytool keychain profile)
MAC_SIGN_IDENTITY='Developer ID Application: …' bash macos/release.sh Builds/OneBillionTokens.app dist \
  --keychain-profile PROFILE

# Android APK for sideloading, signed with your release keystore (without OBT_KEYSTORE it uses the debug
# key). Phones only install updates signed with the same key. Remake the launcher icons with
# uv run art/android/icons.py
OBT_KEYSTORE=path/to/release.keystore OBT_KEYSTORE_PASS_FILE=path/to/password.txt OBT_BUILD=1 \
  /Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity \
  -batchmode -quit -projectPath game -buildTarget Android -executeMethod OBT.EditorTools.Builder.Android
```

See [docs/DESIGN.md](docs/DESIGN.md) for architecture details and automated bot / smoke testing commands.

## License

Code is MIT licensed ([LICENSE](LICENSE)). The music, voices and sound effects were made with [ElevenLabs](https://elevenlabs.io). Fonts (`Lilita One`, `Nunito`, `Londrina Solid`, `Cabin`) are under the Open Font License and icons are Phosphor (MIT); license texts live in `docs/licenses/`.
