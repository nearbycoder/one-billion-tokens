# Coin-Pusher Colossus — Level Spec

The player is token-sized and lives **inside a giant coin-pusher arcade machine**. The 1,000,000,000 tokens fill
the machine's six stepped pusher shelves. Moving pusher blocks shove tokens off each shelf's front ledge onto
the shelf below. Through the machine's glass walls you see a gigantic, dim arcade hall. At the bottom front of
the machine is the glowing **PAYOUT SLOT** (the finale). The player starts on the **Service Deck**, the
operator's maintenance platform at the back of the machine, where the Token Exchange and the upgrade kiosk live.

This file is the contract between code (`VaultLayout.cs`, `SceneBuilder.cs`) and art (`art/blender/cabinet*.py`).

## Coordinates
- Unity metres, +Y up. **+Z points to the front of the machine (toward the payout slot).** X runs across.
- Blender export convention (unchanged pipeline): Blender (x, y, z) lands in Unity as (−x, z, −y), a proper rotation, so text
  and handedness survive. A piece whose "front faces +Z in Unity" faces −Y in Blender.
- Unity yaw ψ (rotation about +Y) maps local +X to world (cos ψ, 0, −sin ψ) and local +Z to world (sin ψ, 0, cos ψ).
  So yaw 0 faces +Z, yaw 180 faces −Z, yaw −90 faces −X, yaw 90 faces +X.

## Volumes
| Area | X | Z | Floor Y | Notes |
|---|---|---|---|---|
| Cabinet interior (token pile domain, 256×256 cells of 0.25 m) | −32…32 | −32…32 | stepped | machine top (ceiling) underside at **Y = 14** |
| Service Deck (lobby, start) | −16…16 | −48…−32 | 0 | ceiling 8.5, front opening at Z = −32 |

### Shelves (levels 0–5)
Each shelf is a flat deck. Its **back** is a riser wall at `ShelfZ[l]`; its **front edge** drops 4.5 m to the next shelf.

| Level | Name | Z range | Floor Y | Features |
|---|---|---|---|---|
| 0 | Coin Drop Shelf (S1) | −32…−22 | −4.5 | drop chute pours tokens in from above |
| 1 | Pachinko Pin Shelf (S2) | −22…−12 | −9.0 | 9 pins |
| 2 | Spinner Shelf (S3) | −12…−2 | −13.5 | 3 floor spinner discs |
| 3 | Pin Run Shelf (S4) | −2…8 | −18.0 | 4 pins |
| 4 | Bumper Alley (S5) | 8…18 | −22.5 | 5 pop bumpers |
| 5 | Payout Trough (S6) | 18…32 | −27.0 | PAYOUT SLOT in the front wall (finale) |

`ShelfZ = { −32, −22, −12, −2, 8, 18, 32 }`, `LevelY(l) = −4.5·(l+1)`.

**Token beds.** Every shelf starts with a bed of coins, deeper toward the payout slot (back → front: S1 1.25 → 0.5 m,
S2 1.7 → 1.2, S3 2.1 → 1.6, S4 2.5 → 2.0, S5 2.9 → 2.4, S6 3.3 → 3.0, plus heaps against the glass). The strip the
pushers sweep (the first ~4–7 m in front of each riser, |X| < 24) starts only ~0.85 m deep, so the 1.5 m pusher blocks stay visible. Each shelf holds
its own alloy and value tier (S1 gold x1, S2 copper x2, S3 silver x4, S4 high-roller gold x8, S5 cobalt x16, S6 prismatic x32).
About 8 / 11 / 14 / 16 / 17 / 34 % of the billion tokens sit on S1…S6.

**Shelf gates.** Only S1 is open at the start. Each Shelf Gate Key (5 ranks in the Machine shop) switches off the
light curtain along the next ledge down, so the player can walk (and dig) one shelf further.

### Risers and pushers
- Riser `l` is the vertical wall at Z = `ShelfZ[l]`, from `LevelY(l)` up to the level above (0 for l = 0, the Service Deck lip).
  Riser modules are 8 m wide at X = −28, −20, …, 28. Modules at |X| < 24 are **pusher bays** (open slot 1.7 m tall at the bottom). |X| = 28 modules are solid.
- Pusher blocks: 8 m wide, 4 m deep, **1.5 m tall**. One per bay at X = −20, −12, −4, 4, 12, 20 (shelf 0 skips X = −12 because ramp 0 is there).
  Front face position: `ShelfZ[l] + 0.6 + 2.6·(0.5 − 0.5·cos(2π(t/9 + 0.37·l)))` — a 2.6 m stroke every 9 s.
  A pusher **stalls** while it is buried (tokens piled more than 1 m above its top just in front of its face); digging it out frees it.
  While moving forward it shoves the tokens below its top into the cells in front of its face. The pile then avalanches them over the ledge.

### Ramps (walkable)
Ramp `l` descends from the level above onto shelf `l`. The top is at Z = `ShelfZ[l]`, it runs +Z for 9 m, drops 4.5 m, and is 2.5 m wide.
Lane X: `{ −14.5, +28.5, −28.5, +28.5, −28.5, +28.5 }`. Placed with yaw −90 (local +X → world +Z).

### Machines
- **Gutter chutes** (WallChute model): 2 per shelf on the side walls at X = ±31.4, Y = `LevelY(l) + 1.55`, Z = `{ −24, −16, −8, 0, 16, 24 }[l]`, facing inward.
- **Token elevators** (CargoLift model): 1 per shelf at X = −sign(laneX)·28.5 (X = +28.5 on shelf 0), Z = `ShelfZ[l] + 5`, facing inward.
- Conveyors: 2 per shelf at X = ±12, Z = `ShelfZ[l+1] − 2.5`, yaw 90 (run along X).

### Obstacles (structural, block tokens and the player)
- Pins: radius 0.35 m, 3.4 m tall from the shelf floor (chrome post, ball head). Shelf 1: Z = −17.5 at X ∈ {−20, −10, 0, 10, 20}, Z = −14.5 at X ∈ {−15, −5, 5, 15}. Shelf 3: Z = 3 at X ∈ {−18, −6, 6, 18}. (All clear of the pusher strokes.)
- Bumpers: radius 1.2 m, 2.2 m tall. Shelf 4 at (−10, 13), (10, 13), (0, 14.5), (−18, 15.5), (18, 15.5).
- Spinners: flush discs (no collision), radius 1.6. Shelf 2 at (−12, −7), (0, −5), (12, −7).

### Walls, top and heroes
- Side walls X = ±32 and front wall Z = +32: **glass bays** 8 m wide, from Y = −27 to 14 (41 m tall), with chrome mullions and transoms at every shelf level. The two centre front bays (X = ±4) start at Y = −19.4, above the PAYOUT sign, so nothing crosses the slot.
- Back wall Z = −32: riser 0 below Y = 0. Above Y = 0, back panels where |X| > 16 (X = ±20, ±28, 14 m tall) and a header over the deck opening (|X| < 16, Y 8.5…14).
- Machine top at Y = 14: 8×8 m panels with light bars.
- **Bonus wheel** on the front wall: hub at (0, 6.5, 31.0), 11.6 m wheel, spins about Z. Its frame carries the 1,000,000,000 counter sign (16 m × 1.8 m, centred at Y = 13.1).
- **Drop chute** hangs from the top at (0, 14, −26); its spout at about (0, 6.8, −24.8) pours a light stream of tokens onto shelf 0.
- **Payout slot**: front wall, bottom centre (0, −27, 32), an 11 m × 2 m glowing slot with a PAYOUT sign above it. The S6 bed starts with a clear trough in front of it.
- **Backdrop**: an inward-facing cylinder (radius 140 m, Y −80…110) showing a giant arcade hall panorama through the glass.

## Art pieces (exported to `game/Assets/Art/Models/Env/`)
`cabinet.py` (structure kit, prefix `Cab_`): Deck0–5, RiserBay, RiserSolid, Pusher, Ramp, GlassBay, BackPanel, BackHeader, TopPanel, Pin, Bumper, Spinner, Backdrop.
`cabinet_heroes.py` (prefix `CabH_`): BonusWheelFrame, BonusWheelDisc, DropChute, PayoutSlot, and Service Deck pieces SvcWall, SvcWallA, SvcWallB, SvcWallBreaker, SvcFloor, SvcCeil, SvcHatch, SvcRail.
Exact module dimensions and pivots are listed in the agent briefs and must match this file.
