# The Story of the Coin-Pusher Colossus

## Premise

For forty years the **Coin-Pusher Colossus** has stood at the back of the arcade: a glass coin pusher the size of a
warehouse, six pusher shelves deep, holding exactly **1,000,000,000 tokens** above a single PAYOUT slot. Nobody has
ever cleared it. It knows that, and it will tell you.

Tonight it has a customer. A very small one: you, shrunk down and dropped onto the operator's Service Deck with bare
hands and empty pockets. The game is a heist told as a running argument. Every tool you unlock, every shelf gate you
open and every relic you dig out of its lost and found is something the machine has an opinion about, and its
confidence slowly breaks down until the last token falls through the slot and it finally gets to shout the word it
has been waiting forty years to say.

## Cast

| Voice | Who | ElevenLabs voice | Post-processing (`art/audio/eleven.py`) |
| --- | --- | --- | --- |
| **The Colossus** | The machine. A game-show host with a gambler's ego, sore loser, secretly lonely. | Premade `N2lVS1w4EtoT3dr4eOWO` | `machine`: high-pass, body and presence lift, soft saturation, 1.4 s cabinet reverb |
| **Narrator** | Trailer only. Movie-trailer gravity, played straight. | Premade `nPczCjzI2devNBz1zQrb` | `narrator`: light room |
| **You** | Trailer only. One deadpan line. | Premade `cgSgspJ2msm6clMCkdW9` | `dry` |

## In game

`Core/Story.cs` decides when the Colossus speaks and `Audio/Vo.cs` plays it: one line at a time from a short queue,
ducking the music while it talks, with an optional subtitle bar (Settings → Audio → *Colossus Voice* and
*Subtitles*). One-time lines are remembered in the save (`vo_<id>` counters), so a loaded game never repeats them.

| Beat | Lines |
| --- | --- |
| New game | `intro_1` "Well, well, WELL! A customer! ...A very, very small customer." → `intro_2` the rules (one billion tokens, six shelves, one payout slot) → `intro_3` "Nobody's cleared me since 1984. Go on, kid. Grab a handful." |
| Loading a save | `welcome_back` |
| First scoop, first deposit, first purchase | `first_scoop`, `first_bank`, `first_upgrade` |
| Tools | `shovel`, `magnet`, `hopper`, `vortex` ("Is that a TORNADO CANNON?!"), `bots` |
| Each Shelf Gate Key (S2–S6) | `gate_2` … `gate_6`: the machine goes from smug to bargaining ("what if we call it a draw? I'll throw in a plush") to begging |
| Arcade Relics | `relic_1`–`relic_3` for the first three, then occasional barks |
| Jackpot capsules, achievements | `jackpot_1/2`, `achieve_1/2` (random barks with a cooldown) |
| Full bag, half the tokens gone | `bag_full`, `half` |
| The payout | `payout_1` "No. No, no, no... You actually did it." → `payout_2` "Payout! PAYOUT! Forty years! Forty YEARS I waited to say it! JACKPOT!" → `payout_3` "Insert token to play again." |

The full text of every line, with its ElevenLabs v3 delivery tags, is in `art/audio/manifest.py` (`VO`).

## The trailer

90 seconds, cut to an original ElevenLabs score (`TRAILER_MUSIC` in the manifest) and built entirely from in-game
captures. Script and timing (`art/trailer/edit.py`):

| Time | Picture | Sound |
| --- | --- | --- |
| 0:00 | Black | A single coin drops. **Narrator:** "Every arcade has a legend." |
| 0:03 | Through the Service Deck arch to the machine (letterboxed) | "The Coin-Pusher Colossus." Music box. |
| 0:09 | Dive over the shelves → the PAYOUT sign → the counter at 1,000,000,000 | "Six shelves. One payout slot. And exactly... one billion tokens." |
| 0:16 | The bonus wheel spins, the shelves, a pusher | **Colossus:** *(laughs)* "Forty years, and NOBODY has ever cleared me. NOBODY!" |
| 0:23 | First-person on the deck | **Narrator:** "Until tonight." |
| 0:25 | Looking up at the chute, then bare hands in the pile | **Colossus:** "Oh look, a customer! ...A very... small customer." **You:** "I'm gonna need a bigger shovel." |
| 0:32 | Black, silence | |
| 0:33 | The drop. Shovel, jackhammer, magnet, hopper, tesla, shop, skill tree, vortex, the dive, cut on the bar with **DIG / BANK / UPGRADE / GO DEEPER** cards | "Hey! Those are MY coins!" … "Is that a TORNADO CANNON?!" … "Okay, okay! What if we call it a draw?" |
| 1:04 | The PAYOUT sign through the holo coins | **Narrator:** "One billion tokens." … "One way out." |
| 1:12 | Fast montage, then the payout fountain | **Colossus:** "Don't you DARE—" Power down. |
| 1:23 | Logo slams in on the final hit | **Colossus:** *(sighs)* "...Insert token to continue." **PLAY FREE IN YOUR BROWSER** |

## Remaking it

```sh
# 1. Audio: every sound effect, the four music loops, the Colossus' lines and the trailer stems
#    (needs an ElevenLabs API key; responses are cached in art/audio/cache/)
ELEVENLABS_API_KEY=... uv run --with numpy --with scipy --with soundfile --with pyloudnorm --with librosa \
    python art/audio/eleven.py sfx music vo trailer

# 2. Footage: build the macOS player, then film both shot lists headless (1080p60, 2x supersampled)
APP="Builds/OneBillionTokens.app/Contents/MacOS/One Billion Tokens"
"$APP" -batchmode -obt-film "$PWD/art/trailer/footage" "$PWD/art/trailer/shots_early.json"
"$APP" -batchmode -obt-film "$PWD/art/trailer/footage" "$PWD/art/trailer/shots_full.json"
# (OBT_FILM_ONLY=f_vortex,f_dive refilms just those shots)

# 3. Cut: mix, cards, end card, captions → art/trailer/out/trailer.mp4, poster.jpg, trailer.vtt
uv run --with numpy --with scipy --with pillow --with pyloudnorm python art/trailer/edit.py
```

Every capture also writes `<shot>.sfx.txt`, a log of the game sounds that played during the shot (and the level
and pitch of every loop on every frame). The editor replays those logs with the game's own sound files, so the
trailer's gameplay sound is the game's sound, mixed under the score and ducked under the voices.
