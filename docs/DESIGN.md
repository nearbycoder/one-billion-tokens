# How 1 Billion Tokens Fits Together

**1 Billion Tokens** is a free, open-source first-person coin-pusher incremental game built in **Unity 6000.3.29f1 (URP 17.3 Forward+)** and **Blender 5.3.0**.

Shrink down inside the **Coin-Pusher Colossus**, a giant glass arcade coin-pusher holding **exactly `1,000,000,000` arcade tokens** on six stepped pusher shelves. Start on the operator's Service Deck with empty pockets and bare hands. Dig the token beds while chrome pusher blocks shove coins over each ledge. Buy Shelf Gate Keys to reach richer alloys further down, restore gutter chutes, token elevators, conveyors and hovering Sweeper Bots, and clear the machine all the way to the glowing PAYOUT slot.

## Architecture Map
- `game/Assets/Scripts/Pile/`
  - `VaultLayout.cs`: Single source of truth for the Coin-Pusher Colossus (see `docs/LEVEL_SPEC.md`): the `64m x 64m` token domain (`256x256` cells), six pusher shelves stepping down `4.5m` each toward the payout slot, ramps, pushers (live face positions in `PusherFace`), pins, bumpers, gutter chutes, elevators, Service Deck, shelf tiers (`TierAt`, one alloy and value per shelf) and the Shelf Gate access limit (`OpenShelves`, `AccessZ`).
  - `Pile.cs`: Exact-count `1,000,000,000` token heightfield and live `RGBAFloat` heightmap upload. `RelaxJob` is a sandpile avalanche solver: any cell steeper than the coins' angle of repose (`Pile.Repose`, about 26°) sheds tokens to its lower 8-neighbours. After every dig it keeps sweeping (5 passes per 24 Hz tick) until the region settles, so holes pour in from the sides and leave wide, shallow funnels instead of shafts. A new game (and an older save) settles the whole heap once on load. Drops taller than `LedgeDrop` are ledges: coins stack flat on a deck and only tip over once they pile past `LedgeHold`, and every move across a ledge sends a few real `FlyTokens` tumbling down. `StepPushers` slides every pusher block along its 9 s stroke: an advancing face shoves the tokens below its top into the row in front (the avalanche carries them toward the ledge), a retreating face drops whatever rode on top back onto the deck, and a pusher buried more than `JamDepth` stalls until it is dug free. Scoops, raycasts and token searches ignore everything behind a closed shelf gate.
  - `PileRenderer.cs`: Pure pixel-shader GPU pose computation (`PilePose.shader`) + procedural instancing (`OBT/Token`) with zero compute shaders (macOS Metal, Windows DX11/12, Linux Vulkan, iOS Metal, WebGL2). The visible surface is a baked layout of 44 cm tokens physically dropped and settled offline by `art/pile/deposit.py` (`Resources/Pile/PileCoins.bytes`: 32×32 patches of 2 m, 64 tokens each). The pose pass lays that layout over the live dig heightfield every time it changes. `PileUnder.shader` draws the filtered layer of deeper tokens seen through gaps and on steep walls.
- `game/Assets/Scripts/Core/`
  - `Content.cs`: 5 Tools, 28 multi-rank Shop Upgrades (~196 ranks), 7-branch Proficiency Skill Tree (**105 nodes, 260+ ranks**), 10 buried Arcade Relics, 20 Achievements, and 16 Guided Milestones.
  - `Game.cs`, `GameState.cs`, `Stats.cs`, `Balance.cs`: Progression math, Arcade Flow meter, Pocket Auto-Pump timer, boosts, gentle pacing governor, and binary+JSON auto-saves.
  - `In.cs`, `Lite.cs`, `AutoQuality.cs`, `Settings.cs`: Seamless live-switching Keyboard+Mouse, Xbox Controller (with inline button glyphs & rumble), iOS Touch, dynamic 60 FPS mobile resolution scaling, and full Audio & Graphics management.
- `game/Assets/Scripts/Player/` & `World/`
  - `Player.cs`, `Tools.cs`, `ViewModel.cs`, `TouchPad.cs`: First-person movement, Hover-Jet thrusters, all 5 hero tools (`Hands`, `Power Shovel`, `Horseshoe Magnet`, `Portable Pocket Hopper`, `Cyclone Vortex`), viewmodels, and touch controls.
  - `World.cs`, `DepositStation.cs`, `SweeperFlock.cs`, `FlyTokens.cs`, `Vfx.cs`: Live 10-digit LED Deposit Counter, gutter chutes, token elevators, conveyors, Sweeper Bots, Jackpot Capsules, buried relics, flying tokens and Tesla lightning. `World` also drives the machine: pusher blocks follow `VaultLayout.PusherFace`, the bonus wheel coasts and spins up on jackpots, floor spinners turn, the drop chute pours a stream of tokens onto the Coin Drop Shelf, and light-curtain gates close every shelf the player hasn't bought a Shelf Gate Key for.
  - `FlyTokens.cs`: Burst rigid-body coin simulation (disc inertia, rim contacts against the pile heightfield, token-vs-token cylinder contacts, sleeping and sinking back into the heap). Collected tokens pop out of the dig, then fly a Hermite curve into the bag (low centre of the view) while flipping, glowing and leaving glitter. Arrivals drive the combo clink pitch and the HUD bag-card bump. Magnet and vortex tokens spiral into the muzzle, deposits arc into the machine tray, and loose tokens knocked around a dig tumble and settle. The material is its own asset (`TokenFly.mat`) with GPU instancing enabled, because builds strip instancing variants that no material uses.
- `game/Assets/Scripts/Dev/`
  - `Bot.cs`: Automated Fun-Gauging Playtest Bot that plays all 1,000,000,000 tokens through the real `In.*` layer and scores pacing, cadence, flow, progression, and navigation fluidity.
  - `Smoke.cs`, `Shot.cs`: Batch-mode visual verification & GPU frame-time capture suite.
  - `Film.cs`: The trailer camera (`-batchmode -obt-film <dir> <shots.json>`). Sets the machine up (`early`, `late` or `full`: every upgrade and proficiency, shelves dug to a pushed bed), then plays each shot: a free camera or the first-person player on Catmull-Rom keys, scripted fire/alt spans, and events (bonus-wheel spin, menu open, payout fountain, gate unlock). Each frame renders into a 4K target, is averaged to 1080p (with the HUD composited when the shot wants it) and piped to ffmpeg; every sound the game plays is logged beside it for the editor. Tool shots restore the untouched pile first, because maxed tools strip a shelf in seconds.
- `game/Assets/Scripts/Audio/`
  - `Sfx.cs`: Pooled one-shots with variants (`clink_1..5`), loop handles for the magnet and vortex, the ambience bed and the four crossfading music tracks (title, early shelves, deep shelves, payout), ducked while the Colossus talks.
  - `Vo.cs`: The Colossus' voice: a short queue of lines on one source, a gap between lines, subtitle events, music ducking, and on-demand clip loading for WebGL.
- `game/Assets/Scripts/Core/Story.cs`: When the Colossus speaks: the opening, firsts (scoop, deposit, purchase), each tool, each shelf gate, relics, jackpots, achievements, a full bag, half the tokens gone, and the payout. One-time lines persist in the save. See `docs/STORY.md`.
- `art/`
  - `art/blender/*.py`: Procedural Blender 5.3 scripts generating every FBX model with vertex-baked AO (`R`), edge wear (`G`), and variation (`B`).
  - `art/textures/surfaces.py`: Embossed arcade token relief/normal maps & tileable detail normal maps.
  - `art/textures/arcade_wall.py`: The Service Deck's black-light arcade mural (`ArcadeWall.png`, one image per 8 m of wall, rows keyed to the deck kit's heights).
  - `art/ui/buttons.py`: Inline Xbox Controller, Keyboard, Mouse & Touch sprite glyph atlas.
  - `art/audio/manifest.py`, `art/audio/eleven.py`: Every sound in the game as an ElevenLabs request (sound effects, four vocal and instrumental music tracks, 29 Colossus lines, the trailer's voice-over, hits and score), and the generator that fetches them (cached by request hash), trims, loops on the beat, levels to loudness targets and writes them into `Resources/Audio`.
  - `art/trailer/`: Shot lists for `Film.cs` and `edit.py`, which cuts the 90-second trailer to the score: the mix (score ducked under the voices, the game's own sounds replayed from the capture logs), word cards, the logo end card, captions and the poster.
- `site/`: The promo website, deployed to GitHub Pages by `.github/workflows/pages.yml` on every push to `main` that touches it and on every published release. The deploy adds the latest release's `web.zip` (the WebGL build, served at `/play/`) and `trailer.mp4`, which are too big to keep in git. Screenshots in `site/img/shots/` come from the smoke run (`-obt-shot 1920x1080`) and the look harness below.

## Self-Testing & Verification
With `GAME="Builds/OneBillionTokens.app/Contents/MacOS/One Billion Tokens"`:

```sh
# Run the Fun-Gauging Playtest Bot across all 1,000,000,000 tokens
"$GAME" -batchmode -obt-bot /tmp/obt_bot.log

# Render every gameplay + UI screen (title, HUD, tree, shop, settings tabs, stats, pause, controls,
# credits, victory, title with a save) and measure GPU frame times
"$GAME" -batchmode -obt-smoke /tmp/obt_smoke_desktop

# Same visual & performance benchmark using the iPhone/iPad Lite graphics level
"$GAME" -batchmode -obt-smoke /tmp/obt_smoke_phone -obt-phone

# Collection-feel frame sequences at a fixed 60 Hz (shovel scoop, rapid rhythm, magnet stream,
# settling, deposit), saved at 10 frames per second for frame-by-frame review
"$GAME" -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -obt-feel /tmp/obt_feel

# Fixed-view stills: name:x,y,z,yaw,pitch[,tool] per view; -obt-look-nohud hides the HUD and gate prompts,
# -obt-look-late unlocks a late-game kit and digs the shelves down (website stills, set-dressing checks)
"$GAME" -screen-fullscreen 0 -screen-width 1920 -screen-height 1080 -obt-look /tmp/obt_look "deck:5,0,-37,212,1;overlook:0,0,-33,0,14" -obt-look-nohud

# Frame-rate test: scripted tour (title, deck view, quality sweeps, early/mid/late bot play, every menu).
# Writes perf.txt (frame-time percentiles, CPU main/render and GPU times, per-system ms/frame, draw stats)
# plus one per-frame CSV per scenario. Add -obt-vsync to count missed 120 Hz vsync frames, -obt-phone for Lite.
open -W -n Builds/OneBillionTokens.app --args -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -obt-perf /tmp/obt_perf
```

Keep the game window visible while `-obt-perf` runs. macOS App Nap moves a covered window's process onto
efficiency cores, which slows every system 3-8x and makes the numbers meaningless. For unattended runs, disable
App Nap for the dev build first: `defaults write com.nearbycoder.onebilliontokens NSAppSleepDisabled -bool YES`
(undo with `defaults delete com.nearbycoder.onebilliontokens NSAppSleepDisabled`).
