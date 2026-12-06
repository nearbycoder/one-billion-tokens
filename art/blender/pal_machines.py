"""Machine palette (auto-merged into common.PALETTE -> game/Assets/Art/palette.json).
Premium stylized enamel + brass look for the gameplay machines (art/blender/machines.py).
Entry: (hex, metallic, smoothness, emission, bump[, {'tex', 'mode', 'tile', 'crisp'}])
Unity grime/wear multiplies enamels down ~15%, so base colours sit a touch above the concept swatches."""

PALETTE = {
    # Lacquered enamels (glossy, no bump: clean chunky panels)
    'Mach_Maroon':      ('#771a28', 0.08, 0.56, 0.0, 'none'),
    'Mach_MaroonDark':  ('#4e111b', 0.08, 0.50, 0.0, 'none'),
    'Mach_Teal':        ('#21686b', 0.08, 0.56, 0.0, 'none'),
    'Mach_TealDark':    ('#153f45', 0.08, 0.50, 0.0, 'none'),
    'Mach_Cream':       ('#e6d0a2', 0.00, 0.50, 0.0, 'none'),

    # Metals
    'Mach_Brass':       ('#d9a648', 0.92, 0.64, 0.0, 'metal'),
    'Mach_BrassDark':   ('#9c712e', 0.88, 0.52, 0.0, 'metal'),
    'Mach_Copper':      ('#c8714a', 0.90, 0.60, 0.0, 'metal'),
    'Mach_Steel':       ('#ccd1d6', 0.94, 0.72, 0.0, 'metal'),      # brushed stainless tray
    'Mach_SteelDark':   ('#5d636c', 0.82, 0.50, 0.0, 'metal'),      # pipes, axles, cables
    'Mach_Tread':       ('#e2e6ea', 0.70, 0.46, 0.0, 'grip', {'tex': 'TreadPlate.png', 'mode': 2, 'tile': 0.5}),

    # Glossy arcade plastics (buttons, joystick ball)
    'Mach_BtnRed':      ('#d42a32', 0.00, 0.74, 0.0, 'none', {'crisp': True}),
    'Mach_BtnYellow':   ('#f4c21e', 0.00, 0.74, 0.0, 'none', {'crisp': True}),
    'Mach_BtnCyan':     ('#22bfc0', 0.00, 0.74, 0.0, 'none', {'crisp': True}),

    # Dark / utility
    'Mach_Rubber':      ('#1c1d22', 0.00, 0.24, 0.0, 'none'),
    'Mach_Interior':    ('#1e2c30', 0.10, 0.34, 0.0, 'none'),
    'Mach_Display':     ('#07090c', 0.30, 0.82, 0.0, 'none', {'crisp': True}),
    'Mach_GaugeFace':   ('#f1e6c8', 0.00, 0.50, 0.0, 'none', {'crisp': True}),
    'Mach_TokenGold':   ('#ffc840', 0.85, 0.74, 0.0, 'none', {'crisp': True}),

    # Lamps / neon (modest emission so bloom stays tasteful)
    'Mach_LampRed':     ('#ff4458', 0.0, 0.50, 2.2, 'none'),
    'Mach_LampCyan':    ('#3ff0e4', 0.0, 0.50, 2.2, 'none'),
    'Mach_LampPink':    ('#ff58b4', 0.0, 0.50, 2.2, 'none'),
    'Mach_LampAmber':   ('#ffa62b', 0.0, 0.50, 2.2, 'none'),
    'Mach_LampWarm':    ('#ffd894', 0.0, 0.50, 1.8, 'none'),
    'Mach_LampGold':    ('#ffcf4a', 0.0, 0.50, 2.0, 'none'),

    # UV-mapped decals & screens (crisp: no grime)
    'Mach_MarqExchange': ('#ffffff', 0.0, 0.45, 1.10, 'none', {'tex': 'MarqueeExchange.png', 'mode': 1, 'crisp': True}),
    'Mach_MarqUpgrades': ('#ffffff', 0.0, 0.45, 1.10, 'none', {'tex': 'MarqueeUpgrades.png', 'mode': 1, 'crisp': True}),
    'Mach_KioskScreen':  ('#ffffff', 0.0, 0.70, 1.15, 'none', {'tex': 'KioskScreen.png', 'mode': 1, 'crisp': True}),
    'Mach_Hazard':       ('#ffffff', 0.05, 0.42, 0.0, 'none', {'tex': 'HazardStripes.png', 'mode': 1}),
}
