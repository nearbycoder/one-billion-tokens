"""Environment palette (auto-merged into common.PALETTE -> game/Assets/Art/palette.json).
Warm stylized retro-arcade vault: deep teal paint, oxblood accent panels, ivory coping & cornices,
polished brass trims, warm marquee bulbs and a few neon accents (art/blender/vault.py).
Entry: (hex, metallic, smoothness, emission, bump[, {'tex', 'mode', 'tile', 'crisp'}])
mode 2 = world-space triplanar (tile = repeats per metre), mode 1 = UV-mapped.
Unity's grime pass darkens flat paints ~15%, so base colours sit a touch above the concept swatches."""

PALETTE = {
    # ---- Painted architecture (satin, lightly textured) ----
    'Env_Teal':        ('#2f7a74', 0.04, 0.38, 0.0, 'concrete'),   # main painted panels / riser fields
    'Env_TealBlock':   ('#2e7570', 0.00, 0.30, 0.0, 'brick'),      # painted block wall fields (brick relief bump)
    'Env_TealDark':    ('#1b4a47', 0.10, 0.36, 0.0, 'metal'),      # pilasters, friezes, girders
    'Env_Green':       ('#2f6248', 0.04, 0.36, 0.0, 'concrete'),   # B1 bottle-green backroom paint
    'Env_Navy':        ('#25335a', 0.04, 0.36, 0.0, 'concrete'),   # B2 midnight blue
    'Env_Plum':        ('#55305f', 0.04, 0.40, 0.0, 'concrete'),   # B2 accent panels
    'Env_Maroon':      ('#8a2639', 0.02, 0.42, 0.0, 'concrete'),   # oxblood accent panels
    'Env_MaroonDark':  ('#521824', 0.02, 0.36, 0.0, 'concrete'),   # plinths, friezes, baseboards
    'Env_Cream':       ('#ecdcb4', 0.00, 0.36, 0.0, 'concrete'),   # ivory coping, cornices, frames
    'Env_Steel':       ('#5d666e', 0.45, 0.38, 0.0, 'metal'),      # B4 boiler-room plate
    'Env_Iron':        ('#2a3036', 0.40, 0.36, 0.0, 'metal'),      # dark structural steel
    'Env_Rubber':      ('#1d1d22', 0.00, 0.22, 0.0, 'none'),       # kick strips, cable
    'Env_Deck':        ('#24393d', 0.10, 0.22, 0.0, 'metal'),      # roof deck above the girders

    # ---- Metals ----
    'Env_Brass':       ('#d8a64e', 0.88, 0.56, 0.0, 'metal'),
    'Env_BrassDark':   ('#946b31', 0.82, 0.46, 0.0, 'metal'),
    'Env_Copper':      ('#c8714a', 0.86, 0.52, 0.0, 'metal'),
    'Env_Chrome':      ('#cfd4da', 0.92, 0.66, 0.0, 'metal'),
    'Env_Duct':        ('#8c9399', 0.70, 0.42, 0.0, 'metal'),

    # ---- Textured surfaces (world triplanar so modules tile seamlessly) ----
    # WallBrick.png averages a dark slate (#2b3643); a near-white teal tint + a faint self-lift (textured emission
    # = albedo x emission, far below bloom) keeps the lobby block reading as dusty teal brick like the concept.
    'Env_LobbyBlock':  ('#d4fbf2', 0.00, 0.24, 0.35, 'concrete', {'tex': 'WallBrick.png', 'mode': 2, 'tile': 0.3125}),
    'Env_Wood':        ('#ffffff', 0.00, 0.44, 0.0, 'concrete', {'tex': 'WoodPanel.png', 'mode': 2, 'tile': 0.4444}),
    'Env_WoodFloor':   ('#f4e4d2', 0.00, 0.42, 0.0, 'concrete', {'tex': 'WoodPanel.png', 'mode': 2, 'tile': 0.4444}),
    'Env_Carpet':      ('#ffffff', 0.00, 0.06, 0.0, 'none',     {'tex': 'ArcadeCarpet.png', 'mode': 2, 'tile': 0.5}),
    'Env_ConcreteWarm':('#eee2d0', 0.00, 0.36, 0.0, 'concrete', {'tex': 'ConcreteFloor.png', 'mode': 2, 'tile': 0.25}),
    'Env_ConcreteCool':('#aebdbd', 0.00, 0.32, 0.0, 'concrete', {'tex': 'ConcreteFloor.png', 'mode': 2, 'tile': 0.25}),
    'Env_Tread':       ('#d6dce2', 0.65, 0.44, 0.0, 'grip',     {'tex': 'TreadPlate.png', 'mode': 2, 'tile': 1.0}),
    'Env_Hazard':      ('#ffffff', 0.05, 0.40, 0.0, 'none',     {'tex': 'HazardStripes.png', 'mode': 2, 'tile': 2.0}),
    'Env_CeilTile':    ('#efe7d6', 0.00, 0.18, 0.0, 'none',     {'tex': 'CeilingTile.png', 'mode': 1}),
    'Env_CheckCream':  ('#e8dab8', 0.00, 0.48, 0.0, 'none'),
    'Env_CheckNavy':   ('#1f2a4c', 0.02, 0.48, 0.0, 'none'),

    # ---- Posters (UV-mapped, crisp: no grime) ----
    'Env_PosterRaiders':  ('#ffffff', 0.0, 0.30, 0.0, 'none', {'tex': 'ArcadePoster.png', 'mode': 1, 'crisp': True}),
    'Env_PosterBlaster':  ('#ffffff', 0.0, 0.30, 0.0, 'none', {'tex': 'PosterStarBlaster.png', 'mode': 1, 'crisp': True}),
    'Env_PosterComet':    ('#ffffff', 0.0, 0.30, 0.0, 'none', {'tex': 'PosterCoinComet.png', 'mode': 1, 'crisp': True}),
    'Env_PosterNibbler':  ('#ffffff', 0.0, 0.30, 0.0, 'none', {'tex': 'PosterNeonNibbler.png', 'mode': 1, 'crisp': True}),
    'Env_Display':        ('#0c0f16', 0.20, 0.70, 0.0, 'none', {'crisp': True}),   # marquee counter face

    # ---- Light sources (bloom threshold is 1.25: bulbs/neon bloom, glow panels stay soft) ----
    'Env_Bulb':        ('#ffd89c', 0.0, 0.50, 2.4, 'none'),   # warm marquee bulbs & sconce glass
    'Env_GlowWarm':    ('#f0a85c', 0.0, 0.40, 0.9, 'none'),   # diffusers, grille backlight
    'Env_GlowGold':    ('#ffcc58', 0.0, 0.40, 1.7, 'none'),   # dome oculus
    'Env_Skylight':    ('#a9ded8', 0.0, 0.60, 0.75, 'none'),   # roof lay-light glazing (soft, stays under bloom)
    'Env_NeonPink':    ('#ff4fa8', 0.0, 0.50, 2.6, 'none'),
    'Env_NeonTeal':    ('#3cefe0', 0.0, 0.50, 2.4, 'none'),
    'Env_NeonAmber':   ('#ffa636', 0.0, 0.50, 2.4, 'none'),
}
