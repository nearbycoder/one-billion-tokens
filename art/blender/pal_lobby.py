"""Lobby props + relics palette (auto-merged into common.PALETTE -> game/Assets/Art/palette.json).
Format: name: (hex, metallic, smoothness, emission, bump[, {'tex', 'mode', 'tile', 'crisp'}])
Premium stylized 80s arcade: teal / burgundy / cream lacquer, warm brass trim, glossy plastics,
lit screens & marquees. UV-mapped art uses white base colour so the texture shows true."""

PALETTE = {
    # ---- Lacquered cabinet paints (satin, clean; Unity grime/wear comes from vertex colours) ----
    'Lobby_CabRed':     ('#a3202f', 0.00, 0.46, 0.0, 'none'),   # cherry cabinet lacquer
    'Lobby_CabRedDk':   ('#5c1220', 0.00, 0.40, 0.0, 'none'),   # oxblood front panels / recesses
    'Lobby_CabPink':    ('#d23c86', 0.00, 0.48, 0.0, 'none'),   # hot-pink cabinet lacquer
    'Lobby_Plum':       ('#33183f', 0.00, 0.40, 0.0, 'none'),   # deep plum front panels
    'Lobby_Teal':       ('#1f6f73', 0.00, 0.44, 0.0, 'none'),   # signature lobby teal
    'Lobby_TealDk':     ('#133f47', 0.00, 0.40, 0.0, 'none'),
    'Lobby_Burgundy':   ('#7c1a2e', 0.00, 0.44, 0.0, 'none'),
    'Lobby_Cream':      ('#ead6aa', 0.00, 0.42, 0.0, 'none'),   # vintage cream stripe / trim
    'Lobby_Navy':       ('#1b2340', 0.00, 0.40, 0.0, 'none'),
    'Lobby_Velvet':     ('#3a0f1e', 0.00, 0.12, 0.0, 'none'),   # trophy case backing velvet
    'Lobby_Playfield':  ('#15384a', 0.00, 0.46, 0.0, 'none'),   # clear-coated pinball playfield
    'Lobby_Royal':      ('#4b2a8f', 0.00, 0.60, 0.0, 'none'),   # royal purple enamel (founder token, chip)
    'Lobby_Vinyl':      ('#8f1c33', 0.00, 0.56, 0.0, 'none'),   # tufted stool vinyl

    # ---- Metals ----
    'Lobby_Brass':      ('#d5a24e', 0.82, 0.52, 0.0, 'metal'),  # warm polished brass trim
    'Lobby_BrassDk':    ('#8c6329', 0.78, 0.40, 0.0, 'metal'),  # shadowed brass (vents, feet)
    'Lobby_Steel':      ('#b4b8be', 0.86, 0.48, 0.0, 'metal'),  # brushed coin-door steel
    'Lobby_Chrome':     ('#d8dde4', 0.95, 0.72, 0.0, 'none'),   # bright chrome (pinball ball, bumper)
    'Lobby_Gold':       ('#f0bd4f', 0.92, 0.62, 0.0, 'none'),   # trophy / relic gold

    # ---- Plastics ----
    'Lobby_BlackGloss': ('#121318', 0.00, 0.64, 0.0, 'none'),   # CRT bezel, glossy black plastic
    'Lobby_BlackMatte': ('#18191e', 0.00, 0.24, 0.0, 'none'),   # speaker cloth, slots, kick recess
    'Lobby_BtnRed':     ('#e8333b', 0.00, 0.68, 0.0, 'none'),
    'Lobby_BtnCream':   ('#f4e6c2', 0.00, 0.64, 0.0, 'none'),
    'Lobby_BtnYellow':  ('#f5b82e', 0.00, 0.66, 0.0, 'none'),
    'Lobby_BtnTeal':    ('#2bb3b1', 0.00, 0.66, 0.0, 'none'),
    'Lobby_BtnPink':    ('#ff5aa8', 0.00, 0.66, 0.0, 'none'),
    'Lobby_BtnBlue':    ('#3577e6', 0.00, 0.66, 0.0, 'none'),
    'Lobby_TicketRed':  ('#e0483a', 0.00, 0.30, 0.0, 'none'),   # relic ticket stock

    # ---- Lit elements (emissive) ----
    'Lobby_LitRed':     ('#ff3d33', 0.00, 0.50, 2.2, 'none'),   # coin-slot lamps, beacons
    'Lobby_LitAmber':   ('#ffb245', 0.00, 0.50, 2.0, 'none'),
    'Lobby_LitCream':   ('#ffe7b8', 0.00, 0.50, 1.6, 'none'),   # selection buttons, case downlight
    'Lobby_NeonTeal':   ('#3ee6df', 0.00, 0.40, 2.4, 'none'),
    'Lobby_NeonPink':   ('#ff4fb4', 0.00, 0.40, 2.4, 'none'),

    # ---- UV-mapped art (white base so the texture reads true) ----
    'Lobby_SideArt':    ('#f6f1e8', 0.00, 0.40, 0.0, 'none', {'tex': 'CabinetArt.png', 'mode': 1}),
    'Lobby_CRT_StarBlaster':  ('#ffffff', 0.00, 0.62, 1.0, 'none', {'tex': 'ArcadeScreen2.png', 'mode': 1, 'crisp': True}),
    'Lobby_CRT_NeonNibbler':  ('#ffffff', 0.00, 0.62, 1.0, 'none', {'tex': 'ArcadeScreen.png', 'mode': 1, 'crisp': True}),
    'Lobby_Marquee_StarBlaster': ('#ffffff', 0.00, 0.50, 1.1, 'none', {'tex': 'PosterStarBlaster.png', 'mode': 1, 'crisp': True}),
    'Lobby_Marquee_NeonNibbler': ('#ffffff', 0.00, 0.50, 1.1, 'none', {'tex': 'PosterNeonNibbler.png', 'mode': 1, 'crisp': True}),
    'Lobby_Backglass':  ('#ffffff', 0.00, 0.58, 0.9, 'none', {'tex': 'PinballBackglass.png', 'mode': 1, 'crisp': True}),
    'Lobby_SodaFront':  ('#ffffff', 0.00, 0.58, 0.9, 'none', {'tex': 'SodaFront.png', 'mode': 1, 'crisp': True}),
    'Lobby_CartLabel':  ('#ffffff', 0.00, 0.40, 0.0, 'none', {'tex': 'PosterCoinComet.png', 'mode': 1, 'crisp': True}),
}
