"""Every sound in One Billion Tokens and its trailer, as ElevenLabs requests.

`eleven.py` turns this list into files. Each entry says what to ask the API for and how to cut the
result for the game. The story behind the voice lines is in docs/STORY.md.
"""

# ---------------------------------------------------------------------------------------------------------------
# Voices (ElevenLabs premade voices, all spoken with the eleven_v3 model)
# ---------------------------------------------------------------------------------------------------------------
VOICES = {
    # The machine itself: a 1984 carnival barker wired into the Colossus' PA horn. Smug, then rattled, then thrilled.
    'colossus': {'id': 'N2lVS1w4EtoT3dr4eOWO', 'stability': 0.5, 'fx': 'machine'},
    # Trailer narrator: deep, warm, unhurried.
    'narrator': {'id': 'nPczCjzI2devNBz1zQrb', 'stability': 0.5, 'fx': 'narrator'},
    # The player, a night-shift arcade tech shrunk to token size. Only speaks in the trailer.
    'tech':     {'id': 'cgSgspJ2msm6clMCkdW9', 'stability': 0.5, 'fx': 'dry'},
}

# ---------------------------------------------------------------------------------------------------------------
# Sound effects. Names match the Sfx.Play calls in the game; `n` > 1 makes name_1..name_n variations.
#   dur   seconds asked of the API      keep  seconds kept after the attack (fade-out included)
#   fade  fade-out seconds              loop  ask for a seamless loop and keep it whole
#   level loudness (dB, loudest 50 ms)  mono  fold to mono (small sounds)
# ---------------------------------------------------------------------------------------------------------------
_DRY = 'Close-up, dry, isolated sound effect, no music, no voices.'
SFX = {
    # Collecting: the most frequent sounds in the game, so short and sweet.
    'clink': dict(n=5, dur=0.6, keep=0.30, fade=0.18, level=-13, mono=True, infl=0.7,
                  prompt='A single small brass arcade token landing on a pile of other coins, one bright metallic clink. ' + _DRY),
    'scoop': dict(n=3, dur=0.8, keep=0.45, fade=0.25, level=-12, mono=True, infl=0.6,
                  prompt='A gloved hand grabbing a handful of metal arcade tokens from a pile, quick jingling coin rustle. ' + _DRY),
    'power_scoop': dict(dur=1.0, keep=0.75, fade=0.35, level=-10, mono=True, infl=0.6,
                        prompt='A steel shovel digging deep into a huge pile of metal coins, heavy crunchy cascade of tokens. ' + _DRY),
    'perfect': dict(dur=1.0, keep=0.9, fade=0.4, level=-10, infl=0.6,
                    prompt='Bright sparkly arcade bonus chime, a quick ascending bell ding for a perfect hit, cheerful and short. No voices.'),
    'jackhammer': dict(dur=1.2, keep=1.0, fade=0.4, level=-9.5, mono=True, infl=0.6,
                       prompt='A pneumatic jackhammer slamming down into a pile of metal coins, heavy impact, coins bursting outward. ' + _DRY),
    'aftershock': dict(dur=1.5, keep=1.3, fade=0.6, level=-8, infl=0.6,
                       prompt='Deep rumbling shockwave thump, then hundreds of metal coins rattling and settling down. ' + _DRY),
    # Banking
    'bank_tick': dict(n=4, dur=0.5, keep=0.16, fade=0.08, level=-11.5, mono=True, infl=0.7,
                      prompt='A single arcade token dropping into a coin slot, short crisp mechanical tick of a coin counter. ' + _DRY),
    'bank_done': dict(dur=1.6, keep=1.5, fade=0.6, level=-10, infl=0.5,
                      prompt='Arcade token deposit complete: a bright mechanical counter bell ding, then a shower of coins pouring into a metal tray. No voices.'),
    'pump': dict(dur=0.8, keep=0.6, fade=0.3, level=-10, mono=True, infl=0.6,
                 prompt='Quick pneumatic tube suction whoosh sucking a few coins away. ' + _DRY),
    # Tools
    'magnet_loop': dict(dur=4.0, loop=True, level=-11, infl=0.5,
                        prompt='Steady electromagnet hum with soft crackling static electricity and a faint metallic shimmer of coins sliding. Continuous, even, no music.'),
    'tesla_zap': dict(dur=1.0, keep=0.85, fade=0.35, level=-9, infl=0.6,
                      prompt='A tesla coil electric arc zap, crackling lightning bolt jumping between metal coins. ' + _DRY),
    'vortex_loop': dict(dur=4.0, loop=True, level=-11, infl=0.5,
                        prompt='A powerful spinning turbine vacuum, a steady whirlwind of rushing air with coins tumbling inside it. Continuous, even, no music.'),
    'vortex_boom': dict(dur=1.6, keep=1.4, fade=0.6, level=-9, infl=0.6,
                        prompt='A sci-fi air cannon blast: deep whoomp, a rushing whoosh, then a spray of metal coins raining down. ' + _DRY),
    'hopper_place': dict(dur=0.8, keep=0.7, fade=0.3, level=-10, mono=True, infl=0.6,
                         prompt='A heavy metal coin hopper set down on a hard floor: solid mechanical clunk with a short servo whir. ' + _DRY),
    # Progress and juice
    'flow_up': dict(dur=1.0, keep=0.9, fade=0.4, level=-11, infl=0.6,
                    prompt='Short arcade power-up sweep, a rising sparkly synth whoosh. No voices, no drums.'),
    'boost': dict(dur=1.6, keep=1.5, fade=0.6, level=-10, infl=0.6,
                  prompt='Arcade fever mode power-up: an electric surge with a fast rising synth arpeggio and a bright sparkle at the top. No voices.'),
    'levelup': dict(dur=1.8, keep=1.7, fade=0.6, level=-10, infl=0.6,
                    prompt='Retro arcade level-up jingle: a bright, happy synth arpeggio fanfare with a chime on the last note. No voices.'),
    'achieve': dict(dur=1.8, keep=1.7, fade=0.6, level=-10, infl=0.6,
                    prompt='Achievement unlocked sting: a short triumphant brass hit with sparkling bells. No voices.'),
    'learn': dict(dur=1.2, keep=1.1, fade=0.5, level=-11, infl=0.6,
                  prompt='Magical skill unlock shimmer, an ascending crystal chime with a soft whoosh. No voices.'),
    'mastery': dict(dur=3.0, keep=2.9, fade=0.9, level=-10, infl=0.5,
                    prompt='Huge arcade jackpot win: bells ringing, a triumphant synth fanfare and a big shower of coins. No voices.'),
    'relic': dict(dur=2.2, keep=2.1, fade=0.8, level=-10.5, infl=0.6,
                  prompt='Treasure discovery: a mysterious shimmering chime with a deep warm resonance and sparkles. No voices.'),
    'floor': dict(dur=3.0, keep=2.9, fade=0.9, level=-10, infl=0.5,
                  prompt='A massive mechanical gate unlocking: heavy steel bolts releasing, a big metal shutter rolling open, then a short arcade fanfare. No voices.'),
    # Menus
    'click': dict(dur=0.5, keep=0.09, fade=0.05, level=-11, mono=True, infl=0.8,
                  prompt='A single crisp arcade push-button click, plastic micro switch. ' + _DRY),
    'hover': dict(dur=0.5, keep=0.07, fade=0.04, level=-16, mono=True, infl=0.8,
                  prompt='A tiny soft plastic tick, very subtle user interface hover sound. ' + _DRY),
    'open': dict(dur=0.6, keep=0.35, fade=0.2, level=-11, infl=0.7,
                 prompt='A soft quick synth whoosh rising up, menu panel sliding open. Short user interface sound, no music.'),
    'close': dict(dur=0.6, keep=0.3, fade=0.18, level=-11, infl=0.7,
                  prompt='A soft quick synth whoosh falling down, menu panel sliding closed. Short user interface sound, no music.'),
    'deny': dict(dur=0.6, keep=0.4, fade=0.15, level=-10, mono=True, infl=0.7,
                 prompt='Short low arcade error buzzer, a double buzz meaning denied. ' + _DRY),
    'buy': dict(dur=1.0, keep=0.75, fade=0.35, level=-10, infl=0.6,
                prompt='Arcade purchase: a cash register cha-ching with a bright coin clink. ' + _DRY),
    # Ambience
    'amb': dict(dur=24.0, loop=True, level=-22, infl=0.4,
                prompt='Inside a giant arcade coin pusher machine at night: low electrical hum of neon lights, distant mechanical pusher motors sliding back and forth, faraway coins dropping and clinking, muffled arcade room tone. No music, no voices.'),
}

# ---------------------------------------------------------------------------------------------------------------
# Music (music_v2_5 composition plans). Game tracks loop: eleven.py cuts each one between two matching bars.
# ---------------------------------------------------------------------------------------------------------------
_CORE = ['1980s arcade synth-funk', 'slap bass', 'gated reverb drums', 'bright analog synth lead',
         'glossy modern production', 'retro video game soundtrack', 'great production quality']
MUSIC = {
    'menu': {
        'title': 'One Billion Tokens (Title Theme)', 'bpm': 118, 'loop': True,
        'loopcut': {'lo': (0.0, 0.12), 'hi': (0.75, 0.97), 'phrase': 8, 'lenw': 0.6},  # keep the whole song
        'chunks': [
            ('[Intro]', 12000, [], _CORE + ['118 BPM', 'E minor', 'arcade attract mode intro', 'coin blips', 'instrumental']),
            ('[Verse]', 22000, ['Drop a coin in the Colossus', 'Watch it slide, watch it glide',
                                'Six shelves down to the bottom', "There's a billion on the other side"],
             ['confident female pop vocal', 'funky groove', 'playful']),
            ('[Pre-Chorus]', 11000, ['Pushers moving, never stopping', 'Every ledge another drop'],
             ['rising energy', 'stacked harmonies']),
            ('[Chorus]', 22000, ['One billion tokens! (One billion!)', 'Shining in the neon glow',
                                 'One billion tokens!', 'Dig it, bank it, let it go'],
             ['huge catchy chorus', 'gang vocal shouts', 'anthemic', 'full band']),
            ('[Synth Solo]', 16000, [], ['instrumental synth solo', 'arcade bleeps', 'slap bass groove']),
            ('[Chorus]', 22000, ['One billion tokens! (One billion!)', 'Down to the payout slot',
                                 'One more coin, one more coin', 'Give it all you got!'],
             ['huge catchy chorus', 'gang vocal shouts', 'anthemic']),
            ('[Outro]', 12000, [], ['instrumental groove', 'same groove as the intro', 'no fade out']),
        ],
    },
    'game': {
        'title': 'Coin Drop Shelf', 'bpm': 112, 'loop': True,
        'chunks': [
            ('[Groove]', 30000, [], ['laid-back 1980s arcade synth-funk instrumental', '112 BPM', 'G major', 'slap bass',
                                     'clavinet', 'warm analog pads', 'crisp drum machine', 'glittering arpeggios',
                                     'playful video game background music', 'great production quality']),
            ('[Melody]', 30000, [], ['bright lead synth melody', 'call and response with funky guitar']),
            ('[Breakdown]', 20000, [], ['lighter breakdown', 'bass and arpeggio', 'bell plucks like falling coins']),
            ('[Groove]', 30000, [], ['full groove returns', 'catchy lead synth']),
            ('[Lift]', 30000, [], ['energetic', 'synth brass stabs', 'driving hi-hats']),
            ('[Groove]', 30000, [], ['main groove', 'steady', 'no ending', 'no fade out']),
        ],
        'negative': ['vocals', 'singing', 'fade out'],
    },
    'deep': {
        'title': 'Bumper Alley', 'bpm': 124, 'loop': True,
        'chunks': [
            ('[Drive]', 30000, [], ['driving dark synthwave instrumental', '124 BPM', 'D minor', 'pulsing sequenced bass',
                                    'punchy drum machine', 'arcade bleeps', 'neon night chase', 'video game soundtrack',
                                    'great production quality']),
            ('[Theme]', 30000, [], ['heroic lead synth melody', 'big snares']),
            ('[Pressure]', 25000, [], ['tense', 'filtered bass', 'ticking percussion', 'rising']),
            ('[Theme]', 30000, [], ['full energy', 'heroic lead synth', 'gated reverb toms']),
            ('[Drive]', 30000, [], ['main drive groove', 'steady', 'no ending', 'no fade out']),
        ],
        'negative': ['vocals', 'singing', 'fade out'],
    },
    'end': {
        'title': 'Payout!', 'bpm': 122, 'loop': True,
        'loopcut': {'lo': (0.0, 0.12), 'hi': (0.75, 0.97), 'phrase': 8, 'lenw': 0.6},
        'chunks': [
            ('[Intro]', 10000, [], _CORE + ['122 BPM', 'A major', 'celebration', 'jackpot bells', 'instrumental']),
            ('[Verse]', 20000, ['The lights are flashing, the bells are ringing',
                                'Forty years and the machine is singing',
                                'Every shelf is shining, every gate is free',
                                'You cleared the Colossus, now the whole world can see'],
             ['joyful soulful female lead vocal', 'funky groove']),
            ('[Chorus]', 22000, ['Payout! (Payout!)', 'Raining coins on the arcade floor',
                                 'Payout! (Payout!)', 'Nobody ever did this before'],
             ['euphoric chorus', 'gospel choir backing', 'gang vocal shouts', 'full band']),
            ('[Break]', 14000, [], ['instrumental', 'triumphant synth brass', 'slap bass solo']),
            ('[Chorus]', 22000, ['Payout! (Payout!)', 'One billion tokens on the floor',
                                 'Payout! (Payout!)', 'Insert a coin and play once more'],
             ['euphoric chorus', 'gospel choir backing', 'key change up']),
            ('[Outro]', 10000, [], ['instrumental groove', 'same groove as the intro', 'no fade out']),
        ],
    },
}

# ---------------------------------------------------------------------------------------------------------------
# In-game voice lines (the Colossus). `sub` is the subtitle; `say` is what the actor reads, with eleven_v3 tags.
# Vo.cs plays them; Story.cs decides when.
# ---------------------------------------------------------------------------------------------------------------
VO = {
    'intro_1': ('colossus', 'Well, well, WELL! A customer! ...A very, very small customer.',
                '[excited] Well, well, WELL! A customer! ... ...A very, very small customer.'),
    'intro_2': ('colossus', 'Welcome inside the Coin-Pusher Colossus! One billion tokens. Six shelves. And ONE payout slot.',
                '[excited] Welcome inside the Coin-Pusher Colossus! One billion tokens. Six shelves. And ONE payout slot.'),
    'intro_3': ('colossus', "Nobody's cleared me since 1984. Go on, kid. Grab a handful.",
                "[mischievously] Nobody's cleared me since nineteen eighty-four. [laughs] Go on, kid. Grab a handful."),
    'welcome_back': ('colossus', "Back for more? The tokens missed you. I didn't.",
                     "[sarcastic] Back for more? The tokens missed you. ... I didn't."),
    'first_scoop': ('colossus', 'Ooh, a whole handful! Only nine hundred and ninety-nine million to go.',
                    '[sarcastic] Ooh, a whole handful! Only nine hundred and ninety-nine million to go.'),
    'first_bank': ('colossus', 'Your first deposit! Look at that counter go... down. Slightly.',
                   '[sarcastic] Your first deposit! Look at that counter go... ... down. Slightly.'),
    'first_upgrade': ('colossus', 'Shopping already? I LOVE a big spender.',
                      '[happy] Shopping already? I LOVE a big spender!'),
    'shovel': ('colossus', "A shovel?! In MY machine? That's just rude.",
               "[annoyed] A shovel?! In MY machine? That's just rude."),
    'gate_2': ('colossus', "Shelf two, the Pachinko Pins. Beginner's luck, kid. Enjoy it while it lasts.",
               "[sarcastic] Shelf two, the Pachinko Pins. Beginner's luck, kid. Enjoy it while it lasts."),
    'gate_3': ('colossus', "The Spinner Shelf? Hey, those coins are worth double. Don't get any ideas.",
               "[nervous] The Spinner Shelf? Hey, those coins are worth double. [quickly] Don't get any ideas."),
    'gate_4': ('colossus', "The Pin Run. Okay. Nobody's been down there since some guy wrote AAA on my trophy in 1987.",
               "[nervous] The Pin Run. Okay. Okay. Nobody's been down there since some guy wrote triple-A on my trophy in nineteen eighty-seven."),
    'gate_5': ('colossus', "Bumper Alley. Listen... what if we call it a draw? I'll throw in a plush. A BIG one.",
               "[nervous] Bumper Alley. Listen... what if we call it a draw? I'll throw in a plush. [excited] A BIG one."),
    'gate_6': ('colossus', 'The Payout Trough! Those are my HOLO coins! My shiny, beautiful... turn back. Please.',
               '[shouting] The Payout Trough! Those are my HOLO coins! My shiny, beautiful... [whispers] turn back. Please.'),
    'magnet': ('colossus', 'A magnet. Of course. Why dig like an honest person?',
               '[sarcastic] A magnet. Of course. Why dig like an honest person?'),
    'bots': ('colossus', 'Robots? You hired ROBOTS? To rob a ROBOT?!',
             '[shouting] Robots? You hired ROBOTS? To rob a ROBOT?!'),
    'hopper': ('colossus', 'Portable hoppers. Very clever. I hate it.',
               '[annoyed] Portable hoppers. Very clever. ... I hate it.'),
    'vortex': ('colossus', 'Is that a TORNADO CANNON?! That is NOT in the rules! ...There are no rules. But STILL!',
               '[shouting] Is that a TORNADO CANNON?! That is NOT in the rules! ... ...There are no rules. [shouting] But STILL!'),
    'relic_1': ('colossus', "Hey! That's from my lost and found!", "[gasps] Hey! That's from my lost and found!"),
    'relic_2': ('colossus', "Put that back, that's vintage!", "[annoyed] Put that back, that's vintage!"),
    'relic_3': ('colossus', "I've been looking for that since 1984.", "[sighs] I've been looking for that since nineteen eighty-four."),
    'jackpot_1': ('colossus', 'A jackpot capsule. Fine. FINE. Fever time.', '[annoyed] A jackpot capsule. Fine. FINE. [sighs] Fever time.'),
    'jackpot_2': ('colossus', 'Ugh. Somebody always finds those.', '[sighs] Ugh. Somebody always finds those.'),
    'achieve_1': ('colossus', "Achievement unlocked. I'm contractually obligated to say congratulations.",
                  "[sarcastic] Achievement unlocked. I'm contractually obligated to say... congratulations."),
    'achieve_2': ('colossus', 'Okay. That was... kind of impressive.', '[curious] Okay. That was... kind of impressive.'),
    'bag_full': ('colossus', 'Pockets full? The Token Exchange is back on the Service Deck. No rush. Take forever.',
                 '[mischievously] Pockets full? The Token Exchange is back on the Service Deck. No rush. [laughs] Take forever.'),
    'half': ('colossus', "Half a billion. HALF! I'm feeling... lighter. I don't like it.",
             "[nervous] Half a billion. HALF! I'm feeling... lighter. ... I don't like it."),
    'payout_1': ('colossus', 'No. No, no, no... You actually did it.', '[gasps] No. No, no, no... You actually did it.'),
    'payout_2': ('colossus', 'Payout! PAYOUT! Forty years! Forty YEARS I waited to say it! JACKPOT!',
                 '[shouting] Payout! PAYOUT! [laughs] Forty years! Forty YEARS I waited to say it! [shouting] JACKPOT!'),
    'payout_3': ('colossus', 'Thanks for playing the Coin-Pusher Colossus, kid. Insert token to play again.',
                 '[happy] Thanks for playing the Coin-Pusher Colossus, kid. ... Insert token to play again.'),
}

# ---------------------------------------------------------------------------------------------------------------
# Trailer: voice-over, its own sound design and its score. art/trailer/edit.py cuts the picture to these.
# ---------------------------------------------------------------------------------------------------------------
TRAILER_VO = {
    'n1': ('narrator', 'Every arcade has a legend.', '[softly] Every arcade has a legend.'),
    'n2': ('narrator', 'The Coin-Pusher Colossus.', 'The Coin-Pusher Colossus.'),
    'n3': ('narrator', 'Six shelves. One payout slot. And exactly... one billion tokens.',
           'Six shelves. One payout slot. And exactly... ... one billion tokens.'),
    'c1': ('colossus', 'Forty years, and NOBODY has ever cleared me. NOBODY!',
           '[laughs] Forty years, and NOBODY has ever cleared me. [shouting] NOBODY!'),
    'n4': ('narrator', 'Until tonight.', 'Until tonight.'),
    'c2': ('colossus', 'Oh look, a customer! ...A very... small customer.',
           '[excited] Oh look, a customer! ... ...A very... [sarcastic] small customer.'),
    'p1': ('tech', "I'm gonna need a bigger shovel.", "[deadpan] I'm gonna need a bigger shovel."),
    'c3': ('colossus', 'Hey! Those are MY coins!', '[shouting] Hey! Those are MY coins!'),
    'c4': ('colossus', 'Is that a TORNADO CANNON?!', '[shouting] Is that a TORNADO CANNON?!'),
    'c5': ('colossus', 'Okay, okay! What if we call it a draw?', '[nervous] Okay, okay! What if we call it a draw?'),
    'n5': ('narrator', 'One billion tokens.', 'One billion tokens.'),
    'n6': ('narrator', 'One way out.', 'One way out.'),
    'c6': ('colossus', "Don't you DARE—", "[shouting] Don't you DARE-"),
    'c7': ('colossus', '...Insert token to continue.', '[sighs] ...Insert token to continue.'),
}

TRAILER_SFX = {
    'coin_drop': dict(dur=4.0, keep=4.0, fade=1.5, level=-12, infl=0.6,
                      prompt='A single coin falling and bouncing on a hard floor in a huge, dark, empty hall, long echo. Cinematic, no music.'),
    'braam': dict(dur=5.0, keep=5.0, fade=2.0, level=-8, infl=0.5,
                  prompt='Deep cinematic trailer braam: a huge low brass hit with a sub-bass boom. No voices.'),
    'whoosh': dict(n=3, dur=1.2, keep=1.1, fade=0.4, level=-12, infl=0.6,
                   prompt='Fast cinematic whoosh transition, air swish passing by. No voices, no music.'),
    'riser': dict(dur=7.0, keep=7.0, fade=0.05, level=-12, infl=0.5,
                  prompt='Cinematic tension riser building up for seven seconds, rising pitch and noise, ending abruptly. No voices.'),
    'power_down': dict(dur=1.5, keep=1.4, fade=0.3, level=-12, infl=0.6,
                       prompt='Arcade machine power down: electricity cuts out with a falling pitch whine. No voices, no music.'),
    'impact': dict(n=2, dur=3.0, keep=3.0, fade=1.2, level=-8, infl=0.5,
                   prompt='Massive cinematic impact hit with a shower of metal coins scattering. No voices, no music.'),
    'logo_slam': dict(dur=4.0, keep=4.0, fade=1.6, level=-8, infl=0.5,
                      prompt='Huge arcade jackpot slam: a big metal impact, coins exploding everywhere and bells ringing. No voices.'),
    'shrink': dict(dur=1.5, keep=1.4, fade=0.3, level=-12, infl=0.6,
                   prompt='Cartoon sci-fi shrinking zap: a quick wobbling laser with a fast descending pitch. No voices, no music.'),
}

TRAILER_MUSIC = {
    'title': 'One Billion Tokens (Trailer)', 'bpm': 128,
    'chunks': [
        ('[Intro]', 18000, [], ['cinematic trailer intro', 'mysterious music box melody', 'arcade attract mode', 'warm analog pad',
                                'ticking clockwork', 'sparse', 'E minor', 'great production quality']),
        ('[Build]', 14000, [], ['rising tension', 'pulsing synth bass', 'building arpeggios', 'snare roll crescendo',
                                'ends on a sudden stop']),
        ('[Drop]', 22000, ['One! Billion! Tokens!', 'One! Billion! Tokens!', 'Dig it! Bank it!', 'Go deeper!'],
         ['explosive drop', '128 BPM', '1980s arcade synth-funk', 'gang vocal chant', 'slap bass', 'gated reverb drums',
          'huge energy', 'bright analog synth lead']),
        ('[Montage]', 16000, ['One! Billion! Tokens!', 'Every coin, every shelf', 'All the way down!'],
         ['high energy', 'gang vocal chant', 'synth brass stabs', 'driving']),
        ('[Climax]', 12000, [], ['epic half-time climax', 'choir', 'massive drums', 'cinematic', 'ends on a hard stop']),
        ('[Button]', 8000, [], ['one huge final chord hit', 'arcade jingle tail', 'bells', 'ends']),
    ],
}
