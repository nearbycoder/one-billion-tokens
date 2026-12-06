"""Coin-Pusher Colossus hero pieces + Service Deck palette (auto-merged into common.PALETTE -> palette.json).
Used by art/blender/cabinet_heroes.py. Look: stylized "premium indie" hard surface — mirror chrome,
glossy candy enamels, warm marquee bulbs and LED strips.
Entry: (hex, metallic, smoothness, emission, bump[, {'tex', 'mode', 'tile', 'crisp'}])
mode 2 = world-space triplanar (tile = repeats per metre), mode 1 = UV-mapped (multiplied by hex).
Bloom threshold in Unity is 1.25: bulbs / LEDs sit above it, glow panels below."""

PALETTE = {
    # ---- Metals ----
    'CabH_Chrome':       ('#e8edf4', 0.96, 0.88, 0.0, 'none'),    # mirror chrome frames, rails, bezels
    'CabH_ChromeDark':   ('#a3acb9', 0.92, 0.74, 0.0, 'metal'),   # satin chrome (brackets, trays, clamps)
    'CabH_Gunmetal':     ('#3b4350', 0.78, 0.58, 0.0, 'metal'),   # kick plates, ceiling plate, girders' webs
    'CabH_Gold':         ('#f5bf48', 0.95, 0.80, 0.0, 'none'),    # polished gold trim, rivets, medallions
    'CabH_Copper':       ('#e3895a', 0.92, 0.70, 0.0, 'metal'),   # pipes, coil wire

    # ---- Candy enamels (glossy, no grit) ----
    'CabH_Red':          ('#e5374b', 0.06, 0.84, 0.0, 'none'),    # cherry candy enamel
    'CabH_RedDeep':      ('#a81d39', 0.06, 0.80, 0.0, 'none'),
    'CabH_Navy':         ('#1f2b62', 0.10, 0.80, 0.0, 'none'),    # deep blue enamel bodies / backing
    'CabH_Purple':       ('#6a3fd8', 0.08, 0.82, 0.0, 'none'),
    'CabH_Teal':         ('#1fb9ae', 0.06, 0.82, 0.0, 'none'),
    'CabH_Blue':         ('#2f6ce8', 0.06, 0.84, 0.0, 'none'),
    'CabH_Cream':        ('#f7edd6', 0.02, 0.74, 0.0, 'none'),
    'CabH_Yellow':       ('#ffc22b', 0.04, 0.80, 0.0, 'none'),    # safety yellow
    'CabH_Black':        ('#16181f', 0.12, 0.72, 0.0, 'none'),    # breaker toggles, LED bases
    'CabH_Rubber':       ('#1d1e26', 0.00, 0.30, 0.0, 'none'),    # cable jackets (dark)
    'CabH_Recess':       ('#120c12', 0.10, 0.35, 0.0, 'none'),    # payout recess / chute interior

    # ---- Textured surfaces ----
    'CabH_ArcadeWall':   ('#ffffff', 0.00, 0.42, 0.32, 'none',  {'tex': 'ArcadeWall.png', 'mode': 2, 'tile': 0.125}),  # 8 m mural tile (art/textures/arcade_wall.py)
    'CabH_PosterComet':  ('#ffffff', 0.00, 0.70, 0.22, 'none',  {'tex': 'PosterCoinComet.png', 'mode': 1}),   # backlit poster boxes
    'CabH_PosterBlaster':('#ffffff', 0.00, 0.70, 0.22, 'none',  {'tex': 'PosterStarBlaster.png', 'mode': 1}),
    'CabH_DeckPlate':    ('#8a929c', 0.70, 0.55, 0.0, 'grip',   {'tex': 'DeckGraphics.png', 'mode': 2, 'tile': 0.5}),
    'CabH_Tread':        ('#dfe4ea', 0.70, 0.50, 0.0, 'grip',   {'tex': 'TreadPlate.png', 'mode': 2, 'tile': 1.0}),
    'CabH_Hazard':       ('#ffffff', 0.05, 0.62, 0.0, 'none',   {'tex': 'HazardStripes.png', 'mode': 2, 'tile': 0.6}),
    'CabH_HazardUV':     ('#ffffff', 0.05, 0.62, 0.0, 'none',   {'tex': 'HazardStripes.png', 'mode': 1}),
    'CabH_WheelFace':    ('#ffffff', 0.00, 0.72, 0.35, 'none',  {'tex': 'WheelFace.png', 'mode': 1, 'crisp': True}),
    'CabH_PayoutSign':   ('#ffffff', 0.00, 0.60, 1.10, 'none',  {'tex': 'PayoutSign.png', 'mode': 1, 'crisp': True}),
    'CabH_LedPanel':     ('#07090f', 0.30, 0.90, 0.0, 'none',   {'crisp': True}),   # counter sign face (digits drawn by Unity)
    'CabH_GaugeFace':    ('#fbf3dd', 0.00, 0.62, 0.28, 'none'),  # softly backlit dial

    # ---- Light sources ----
    'CabH_Bulb':         ('#ffe2a4', 0.0, 0.60, 2.6, 'none'),    # warm marquee bulbs
    'CabH_ChaseA':       ('#ffcf5a', 0.0, 0.60, 2.4, 'none'),    # payout chase lights, phase A (animatable)
    'CabH_ChaseB':       ('#ff5fae', 0.0, 0.60, 2.4, 'none'),    # payout chase lights, phase B (animatable)
    'CabH_LedTeal':      ('#3cf2e2', 0.0, 0.60, 2.4, 'none'),
    'CabH_LedPink':      ('#ff4fb0', 0.0, 0.60, 2.4, 'none'),
    'CabH_LedAmber':     ('#ffab38', 0.0, 0.60, 2.4, 'none'),
    'CabH_LedWhite':     ('#e9f5ff', 0.0, 0.60, 2.2, 'none'),
    'CabH_LedWarm':      ('#ffe1a6', 0.0, 0.60, 2.2, 'none'),    # ceiling light boxes
    'CabH_LedRed':       ('#ff3b3b', 0.0, 0.60, 2.6, 'none'),
    'CabH_LedGreen':     ('#4dff7a', 0.0, 0.60, 2.6, 'none'),
    'CabH_SlotGlow':     ('#ff8f2e', 0.0, 0.50, 2.2, 'none'),    # payout recess warm glow
    'CabH_SlotHot':      ('#ffd47a', 0.0, 0.50, 3.4, 'none'),    # payout glow core
}
