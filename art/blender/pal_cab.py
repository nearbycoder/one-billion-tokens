"""Coin-Pusher Colossus structure-kit palette (auto-merged into common.PALETTE -> game/Assets/Art/palette.json).
Premium toy-like hard surface for art/blender/cabinet.py: mirror chrome, glossy candy enamels,
chase-light bulbs and one accent colour per shelf (S1 teal ... S6 deep red + gold).
Entry: (hex, metallic, smoothness, emission, bump[, {'tex', 'mode', 'tile', 'crisp'}])
mode 1 = UV-mapped (texture x hex), mode 2 = world triplanar (tile = repeats per metre).
'crisp' keeps Unity's grime/wear pass off, so chrome and enamel stay clean and glossy.
Bloom threshold in Unity is ~1.25: bulbs/strips sit above it, soft glow panels below it."""

_C = {'crisp': True}


def _deck(hx):
    # DeckGraphics.png is a neutral light-grey plate with white chevrons (1 tile = 2 m, UV-mapped per tile).
    return (hx, 0.25, 0.52, 0.0, 'none', {'tex': 'DeckGraphics.png', 'mode': 1, 'crisp': True})


PALETTE = {
    # ---- Metals ----
    'Cab_Chrome':       ('#eef1f5', 1.00, 0.90, 0.0, 'none', _C),     # polished mirror chrome (frames, lips, posts)
    'Cab_ChromeSatin':  ('#c3cad3', 0.92, 0.70, 0.0, 'none', _C),     # satin steel (rails, ribs, slot jambs)
    'Cab_Steel':        ('#6f7884', 0.85, 0.56, 0.0, 'metal', _C),    # darker brushed steel (slot floor, vents)
    'Cab_Gold':         ('#f4c24f', 0.95, 0.80, 0.0, 'none', _C),     # gold trim (S6 border, pin collars)
    'Cab_PusherTop':    ('#d4dae2', 0.80, 0.66, 0.0, 'none',          # pusher top: chevron steel plate (moves -> UV mapped)
                         {'tex': 'DeckGraphics.png', 'mode': 1, 'crisp': True}),

    # ---- Candy enamels (glossy, no bump) ----
    'Cab_EnamelNavy':   ('#1c2347', 0.10, 0.78, 0.0, 'none', _C),     # neutral body enamel (risers, back wall, skirts)
    'Cab_EnamelInk':    ('#11152b', 0.12, 0.74, 0.0, 'none', _C),     # recesses / panel surrounds
    'Cab_EnamelCream':  ('#f3ead6', 0.00, 0.74, 0.0, 'none', _C),     # ivory pinstripes and bands
    'Cab_EnamelRed':    ('#e0283d', 0.05, 0.80, 0.0, 'none', _C),     # pusher end caps, fan cap
    'Cab_CeilRed':      ('#8f1a2b', 0.10, 0.74, 0.0, 'none', _C),     # machine-top ceiling skin (warm cherry)
    'Cab_ChevYellow':   ('#ffc414', 0.00, 0.76, 0.0, 'none', _C),     # bold chevrons
    'Cab_ChevInk':      ('#16171d', 0.10, 0.70, 0.0, 'none', _C),     # chevron backing
    'Cab_SlotDark':     ('#0a0c12', 0.30, 0.42, 0.0, 'none'),         # pusher slot interior (stays dark)
    'Cab_Rubber':       ('#191a20', 0.00, 0.38, 0.0, 'none', _C),     # bumper rubber, handrail grips

    # ---- Per-shelf accents (S1 teal, S2 purple, S3 orange, S4 lime, S5 magenta, S6 deep red) ----
    'Cab_Accent0':      ('#14b8b2', 0.05, 0.80, 0.0, 'none', _C),
    'Cab_Accent1':      ('#6c3fd8', 0.05, 0.80, 0.0, 'none', _C),
    'Cab_Accent2':      ('#ff6a12', 0.05, 0.80, 0.0, 'none', _C),
    'Cab_Accent3':      ('#7fd02a', 0.05, 0.80, 0.0, 'none', _C),
    'Cab_Accent4':      ('#ec2f9d', 0.05, 0.80, 0.0, 'none', _C),
    'Cab_Accent5':      ('#c0142c', 0.05, 0.80, 0.0, 'none', _C),

    # ---- Deck plates: DeckGraphics tinted per shelf, kept desaturated/mid so gold tokens pop ----
    'Cab_Deck0':        _deck('#8ecdca'),
    'Cab_Deck1':        _deck('#a89ad8'),
    'Cab_Deck2':        _deck('#e6a986'),
    'Cab_Deck3':        _deck('#afd08a'),
    'Cab_Deck4':        _deck('#da94c2'),
    'Cab_Deck5':        _deck('#d48a8f'),

    # ---- Walkways ----
    'Cab_Tread':        ('#ffffff', 0.55, 0.62, 0.0, 'grip', {'tex': 'TreadPlate.png', 'mode': 2, 'tile': 0.5}),  # TreadPlate averages ~#3c4044
    'Cab_SafetyLine':   ('#ffd21c', 0.00, 0.62, 0.45, 'none', _C),    # yellow edge lines (faint self-lift, no bloom)
    'Cab_Hazard':       ('#ffffff', 0.05, 0.62, 0.0, 'none', {'tex': 'HazardStripes.png', 'mode': 2, 'tile': 0.4, 'crisp': True}),

    # ---- Decals ----
    'Cab_PushDecal':    ('#ffffff', 0.00, 0.66, 0.0, 'none', {'tex': 'PushStencil.png', 'mode': 1, 'crisp': True}),

    # ---- Lights ----
    'Cab_Bulb':         ('#ffe2a8', 0.0, 0.60, 2.6, 'none'),          # warm white chase bulbs
    'Cab_BulbAmber':    ('#ffa531', 0.0, 0.60, 2.4, 'none'),          # alternating amber chase bulbs
    'Cab_LightStrip':   ('#ffc977', 0.0, 0.55, 1.7, 'none'),          # vertical / diagonal light strips
    'Cab_LightBar':     ('#ffd9a0', 0.0, 0.50, 1.45, 'none'),         # ceiling light bars (warm key from above)
    'Cab_SlotGlow':     ('#ff7a2e', 0.0, 0.50, 1.1, 'none'),          # deep warm line at the back of each slot
    'Cab_LampRed':      ('#ff3b4e', 0.0, 0.60, 2.2, 'none'),          # pusher lamps
    'Cab_LampAmber':    ('#ffb02e', 0.0, 0.60, 2.2, 'none'),
    'Cab_BumperGlow':   ('#ffe6c2', 0.0, 0.70, 1.5, 'none'),          # pop bumper windows + button (cream glow)
    'Cab_SpinOrange':   ('#ff6d16', 0.05, 0.78, 0.0, 'none', _C),     # spinner wedges (S3 orange)
    'Cab_SpinCream':    ('#fff1d6', 0.00, 0.78, 0.0, 'none', _C),

    # ---- Backdrop (giant arcade hall seen through the glass) ----
    'Cab_Backdrop':     ('#ffffff', 0.0, 0.0, 1.0, 'none', {'tex': 'GiantArcadePano.png', 'mode': 1, 'crisp': True}),
    'Cab_BackdropFloor': ('#160e24', 0.0, 0.10, 0.0, 'none', _C),
}
