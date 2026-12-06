"""Palette entries for the first-person tool viewmodels (merged into common.PALETTE -> palette.json).
(hex, metallic, smoothness, emission, bump[, {'tex', 'mode', 'tile', 'crisp'}])
Viewmodel colours: saturated teal / maroon / cream enamels, warm brass & copper, oxblood leather,
red/blue magnet poles. Kept away from token-gold so tools read clearly over the coin sea."""

PALETTE = {
    # Leather glove + skin
    'Tool_Oxblood':     ('#6c1d22', 0.00, 0.40, 0.0, 'concrete'),   # padded oxblood glove leather
    'Tool_OxbloodDk':   ('#4a1216', 0.00, 0.34, 0.0, 'concrete'),   # rolled cuff / sleeve welts
    'Tool_LeatherTeal': ('#1f6e68', 0.00, 0.38, 0.0, 'concrete'),   # teal wrist strap
    'Tool_Stitch':      ('#e6d3a2', 0.00, 0.22, 0.0, 'none'),       # cream saddle stitching
    'Tool_Skin':        ('#d0906c', 0.00, 0.30, 0.0, 'none'),       # warm stylised skin
    'Tool_Nail':        ('#e8b4a0', 0.00, 0.55, 0.0, 'none'),       # finger nails
    'Tool_Sleeve':      ('#2b3954', 0.00, 0.16, 0.0, 'concrete'),   # navy canvas work-jacket sleeve

    # Metals
    'Tool_Brass':       ('#b07d2e', 0.85, 0.56, 0.0, 'metal'),      # warm polished brass hardware
    'Tool_BrassDk':     ('#7a5420', 0.80, 0.42, 0.0, 'metal'),      # shadowed brass (hubs, inner rims)
    'Tool_Copper':      ('#b4613a', 0.85, 0.52, 0.0, 'metal'),      # copper coils, pipes, bands
    'Tool_Steel':       ('#8a9199', 0.85, 0.48, 0.0, 'metal'),      # brushed scoop steel
    'Tool_SteelDk':     ('#4e555e', 0.80, 0.40, 0.0, 'metal'),      # dark gunmetal brackets
    'Tool_Chrome':      ('#d6dce2', 1.00, 0.80, 0.0, 'none'),       # piston rod

    # Enamels & plastics
    'Tool_Teal':        ('#1c6066', 0.10, 0.52, 0.0, 'none'),       # deep teal enamel bodywork
    'Tool_TealDk':      ('#123f46', 0.10, 0.46, 0.0, 'none'),       # recessed teal
    'Tool_Maroon':      ('#7e1e2c', 0.08, 0.50, 0.0, 'none'),       # maroon enamel panels
    'Tool_Cream':       ('#e2d2ac', 0.00, 0.46, 0.0, 'none'),       # cream bakelite trim
    'Tool_MagRed':      ('#c0302a', 0.05, 0.50, 0.0, 'none'),       # magnet north pole
    'Tool_MagBlue':     ('#2650b4', 0.05, 0.50, 0.0, 'none'),       # magnet south pole
    'Tool_Ceramic':     ('#ece0c4', 0.00, 0.70, 0.0, 'none'),       # glazed insulators

    # Rubber, hose, wood
    'Tool_GripRed':     ('#7a1e28', 0.00, 0.30, 0.0, 'grip'),       # ribbed maroon rubber grips
    'Tool_Rubber':      ('#2c2829', 0.00, 0.28, 0.0, 'grip'),       # black ribbed hose rubber
    'Tool_HoseRed':     ('#b8302a', 0.00, 0.55, 0.0, 'none'),       # coiled red air line
    'Tool_Wood':        ('#ffe6c8', 0.00, 0.42, 0.0, 'none', {'tex': 'WoodPanel.png', 'mode': 1}),  # UV-mapped grain

    # Gauges
    'Tool_GaugeFace':   ('#f0e6cc', 0.00, 0.50, 0.0, 'none', {'crisp': True}),
    'Tool_Ink':         ('#1c1816', 0.00, 0.30, 0.0, 'none', {'crisp': True}),
    'Tool_NeedleRed':   ('#c4262c', 0.00, 0.50, 0.0, 'none', {'crisp': True}),

    # Glows
    'Tool_NeonCyan':    ('#45e2f2', 0.00, 0.40, 2.40, 'none'),
    'Tool_NeonRed':     ('#ff4836', 0.00, 0.40, 2.20, 'none'),
    'Tool_Coin':        ('#e8a420', 0.90, 0.62, 0.0, 'none'),       # little star coins heaped in the hopper funnel
    'Tool_TokenGlow':   ('#ffb424', 0.50, 0.60, 0.55, 'none'),      # tokens swirling in the vortex canister
    'Tool_SwirlGlow':   ('#ffbf3c', 0.00, 0.40, 0.95, 'none'),      # golden cyclone ribbons
}
