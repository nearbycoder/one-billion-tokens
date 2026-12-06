"""Generates the modular architecture of the 1 Billion Tokens arcade vault: a warm, polished
stylized retro-arcade vault — deep teal paint, oxblood panels, ivory coping & cornices, brass trims,
marquee bulbs and a few neon accents — plus the mezzanine lobby kit.

Every module keeps the exact footprint, pivot and snapping that game/Assets/Editor/SceneBuilder.cs and
game/Assets/Scripts/Pile/VaultLayout.cs expect (see the comment above each builder).
Axis note: Blender (x, y, z) imports into Unity as (-x, z, -y); Blender -Y (front) faces the
Unity +Z of the placed piece and Blender +X stays on the viewer's right.

Run:  blender -b --factory-startup -P art/blender/vault.py              (all pieces)
      blender -b --factory-startup -P art/blender/vault.py -- WallBay Riser   (name prefixes)"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import kit_env as K
from kit_env import bx

ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def want(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


# Per-terrace themes: (riser field, recessed panel, frieze band, lamp, floor)
LEVELS = [
    ('Env_Teal',     'Env_Maroon',    'Env_MaroonDark', 'Env_Bulb',      'carpet'),     # B0 Main Arcade Floor
    ('Env_Green',    'Env_Cream',     'Env_TealDark',   'Env_NeonAmber', 'concrete'),   # B1 Ticket Backroom
    ('Env_Navy',     'Env_Plum',      'Env_Iron',       'Env_NeonTeal',  'checker'),    # B2 Midnight Pinball Pit
    ('Env_Maroon',   'Env_Wood',      'Env_MaroonDark', 'Env_Bulb',      'wood'),       # B3 Smoke-Stained Lounge
    ('Env_Steel',    'Env_Iron',      'Env_Iron',       'Env_NeonAmber', 'tread'),      # B4 Sub-Basement Boiler
    ('Env_TealDark', 'Env_BrassDark', 'Env_Iron',       'Env_GlowGold',  'sump'),       # B5 The Token Sump
]

# Shared profiles -------------------------------------------------------------------------
# Terrace coping: ivory bullnose that covers the upper slab edge; top face only in front of the
# wall line (y <= 0) so it never overlaps the floor tile above (no Z-fighting).
COPING = [(0.0, -0.29), (-0.105, -0.29), (-0.14, -0.265), (-0.155, -0.23), (-0.155, -0.05),
          (-0.135, -0.01), (-0.11, 0.0), (0.0, 0.0)]
# Wall-bay string course (z 8.5..9.0, lines up with the lobby ceiling / header soffit)
STRING = [(0.0, 8.5), (-0.10, 8.5), (-0.15, 8.55), (-0.27, 8.62), (-0.30, 8.70), (-0.30, 8.86),
          (-0.26, 8.93), (-0.12, 8.97), (0.0, 9.0)]
# Wall-bay crown cornice (z 12.97..13.82) — cove + fascia
CORNICE = [(0.0, 12.97), (-0.16, 12.97), (-0.22, 13.02), (-0.30, 13.12), (-0.40, 13.26), (-0.48, 13.40),
           (-0.52, 13.45), (-0.52, 13.78), (-0.48, 13.82), (0.0, 13.82)]
ARCH_W, ARCH_Z0, ARCH_ZS, ARCH_RISE = 2.8, 0.95, 5.0, 2.4


def cornice_parts(x0, x1, bulbs):
    """Shared crown for WallBay / Header: teal frieze with marquee bulbs, brass fillet, ivory cove, teal cap."""
    P = [
        bx('Frieze', x0, x1, -0.10, 0.5, 12.4, 12.9, 'Env_TealDark', bv=0.012),
        bx('Fillet', x0, x1, -0.17, 0.5, 12.9, 12.97, 'Env_Brass', bv=0.008),
        K.molding('Cornice', CORNICE, x0, x1, 'Env_Cream', bv=0.012),
        bx('CapBand', x0, x1, -0.46, 0.5, 13.82, 14.0, 'Env_TealDark', bv=0.01),
    ]
    for i, x in enumerate(bulbs):
        P += K.bulb(f'CB{i}', (x, -0.10, 12.65), r=0.07)
    return P


def grille_parts(w, cx=0.0, cz=10.75, h=2.3, fins=11):
    """Upper-zone art-deco light grille: ivory frame, warm backlight, brass fins."""
    P = K.frame_rect('GrF', cx, cz, w, h, 0.14, -0.13, 0.0, 'Env_Cream', bv=0.012)
    P.append(bx('GrGlow', cx - w / 2 + 0.1, cx + w / 2 - 0.1, -0.035, -0.0, cz - h / 2 + 0.1, cz + h / 2 - 0.1, 'Env_GlowWarm', bv=0))
    span = w - 0.28
    for i in range(fins):
        x = cx - span / 2 + span * (i + 0.5) / fins
        P.append(bx(f'Fin{i}', x - 0.035, x + 0.035, -0.11, -0.03, cz - h / 2 + 0.14, cz + h / 2 - 0.14, 'Env_Brass', bv=0))
    return P


def half_pilaster(s, x_in, outer, z0, z1, depth, m, bands=(), band_m='Env_Copper', chan=0.04):
    """Half pilaster at a module seam (s=+1 right end, -1 left end), from |x|=x_in to the module edge
    `outer`. Neighbouring halves meet in a recessed vertical channel so the seam never shows."""
    xc = outer - chan
    lo, hi = sorted((s * x_in, s * xc))
    clo, chi = sorted((s * xc, s * outer))
    P = [
        bx('Pil', lo, hi, -depth, 0.3, z0, z1, m, bv=0.02, seg=1),
        bx('PilCh', clo, chi, -depth * 0.7, 0.3, z0, z1, 'Env_Iron', bv=0),
    ]
    for i, (b0, b1) in enumerate(bands):
        blo, bhi = sorted((s * (x_in - 0.04), s * xc))
        P.append(bx(f'PilBand{i}', blo, bhi, -depth - 0.04, 0.3, b0, b1, band_m, bv=0.006))
    return P


# =========================================================================================
# 1. WALL BAY — 8 m wide (x -4..4), 14 m tall, wall line y=0 (body behind, y 0..0.5).
#    SceneBuilder: every 8 m around the pit at y=0 (N/E/W walls + south wall where |x|>16).
# =========================================================================================
def build_wallbay():
    P = []
    # Plinth on the riser coping + ivory cap
    P.append(bx('Plinth', -4, 4, -0.12, 0.5, 0.0, 0.84, 'Env_MaroonDark', bv=0.02))
    P.append(K.molding('PlinthCap', [(0.0, 0.84), (-0.17, 0.84), (-0.17, 0.89), (-0.13, 0.95), (0.0, 0.95)], -4, 4, 'Env_Cream', bv=0.006))
    # Lower field with a deep arched alcove notch
    path = K.arch_path(ARCH_W, ARCH_Z0, ARCH_ZS, ARCH_RISE, n=14)
    field = [(-4.0, ARCH_Z0)] + path + [(4.0, ARCH_Z0), (4.0, 8.5), (-4.0, 8.5)]
    P.append(K.dice(K.prism('FieldLo', field, 0.0, 0.5, 'Env_TealBlock', bv=0.02), sx=2.0, sz=1.5))
    P.append(K.dice(K.prism('AlcoveBack', path, 0.30, 0.5, 'Env_Maroon'), sx=1.4, sz=1.5))
    # Ivory archivolt + pink neon outline
    outer = K.arch_path(ARCH_W + 0.26, ARCH_Z0, ARCH_ZS, ARCH_RISE + 0.26, n=14)
    P.append(K.band('Archivolt', outer, path, -0.09, 0.02, 'Env_Cream', bv=0.018))
    neon = K.arch_path(ARCH_W + 0.13, ARCH_Z0, ARCH_ZS, ARCH_RISE + 0.13, n=14)[1:-1]
    neon = [(neon[0][0], 1.35)] + neon + [(neon[-1][0], 1.35)]
    P.append(C.tube('ArchNeon', [(x, -0.13, z) for x, z in neon], 0.03, 'Env_NeonPink', n=6))
    for s in (-1, 1):
        P.append(C.cyl(f'NeonCap{s}', 0.045, 0.1, 'Env_Iron', (s * (ARCH_W + 0.13), -0.13, 1.30), bv=0, n=8))
    # Alcove: sill uplight + star-token medallion
    P.append(bx('SillGlow', -ARCH_W + 0.15, ARCH_W - 0.15, 0.24, 0.30, ARCH_Z0, ARCH_Z0 + 0.08, 'Env_GlowWarm', bv=0))
    P += K.emblem('Med', (0.0, 0.20, 4.35), 1.15, 0.10)
    # Flanking sconces
    for s in (-1, 1):
        P += K.sconce(f'Sc{s}', (s * 3.32, 0.0, 4.9))
    # String course (dies into the pilasters) + teal neon line
    P.append(K.molding('String', STRING, -3.6, 3.6, 'Env_Cream', bv=0.01))
    P.append(C.tube('StringNeon', [(-3.5, -0.19, 8.43), (3.5, -0.19, 8.43)], 0.026, 'Env_NeonTeal', n=8))
    # Upper field + art-deco light grille
    P.append(K.dice(bx('FieldHi', -4, 4, 0.0, 0.5, 9.0, 12.4, 'Env_TealBlock', bv=0), sx=2.0, sz=1.7))
    P += grille_parts(5.6)
    # Half pilasters at both seams: ivory base, teal shaft with copper bands, ivory capital
    for s in (-1, 1):
        P.append(bx(f'PBase{s}', min(s * 3.52, s * 3.96), max(s * 3.52, s * 3.96), -0.50, 0.3, 0.0, 1.25, 'Env_Cream', bv=0.02))
        P.append(bx(f'PBaseCh{s}', min(s * 3.96, s * 4.0), max(s * 3.96, s * 4.0), -0.36, 0.3, 0.0, 1.25, 'Env_Iron', bv=0))
        P += half_pilaster(s, 3.6, 4.0, 1.25, 11.6, 0.42, 'Env_TealDark', bands=((4.25, 4.45), (8.46, 9.04)))
        P.append(bx(f'PCap{s}', min(s * 3.52, s * 3.96), max(s * 3.52, s * 3.96), -0.50, 0.3, 11.6, 12.4, 'Env_Cream', bv=0.02))
        P.append(bx(f'PCapB{s}', min(s * 3.56, s * 3.96), max(s * 3.56, s * 3.96), -0.53, 0.3, 11.78, 11.88, 'Env_Brass', bv=0.008))
        P.append(bx(f'PCapCh{s}', min(s * 3.96, s * 4.0), max(s * 3.96, s * 4.0), -0.36, 0.3, 11.6, 12.4, 'Env_Iron', bv=0))
    P += cornice_parts(-4.0, 4.0, (-3.0, -1.0, 1.0, 3.0))
    K.finish(P, 'WallBay', 'Env/WallBay.fbx', ao_dist=0.8, back_y=0.3, floor_z=0.0)


# =========================================================================================
# 2. HEADER — 4 m module above the lobby opening (z 8.5..14), wall line y=0, faces the pit.
#    SceneBuilder: x = -14..14 step 4 at z=-32 (yaw 0). Bottom at 8.5 = lobby ceiling.
# =========================================================================================
def build_header():
    P = [
        K.molding('String', STRING, -2.0, 2.0, 'Env_Cream', bv=0.01),
        # Lintel behind the string course sits just above the lobby ceiling slab (8.6) — no coplanar soffit
        bx('Lintel', -2, 2, 0.0, 0.65, 8.62, 9.0, 'Env_TealDark', bv=0),
        C.tube('StringNeon', [(-2.0, -0.19, 8.43), (2.0, -0.19, 8.43)], 0.026, 'Env_NeonTeal', n=8),
        K.dice(bx('FieldHi', -2, 2, 0.0, 0.5, 9.0, 12.4, 'Env_TealBlock', bv=0), sx=2.0, sz=1.7),
    ]
    P += grille_parts(3.0, fins=6)
    P += cornice_parts(-2.0, 2.0, (-1.0, 1.0))
    K.finish(P, 'Header', 'Env/Header.fbx', ao_dist=0.8, back_y=0.5)


# =========================================================================================
# 3. GRAND DOME CEILING — origin at (0, 14, 0). Ceiling line z=0 (=14 m), roof deck z 2.5.
#    Primary girders run along Unity Z (Blender Y) so the claw gantry bridge (spanning X, moving
#    along Z between Unity z -6.3..15.3, below 14 m) never intersects them. No pendant hangs in
#    that band. Gantry runway beams line the east/west walls.
# =========================================================================================
def build_dome():
    P = []
    R_IN, R_OUT = 10.3, 10.9
    DECK = 2.5
    E = 32.6
    # Roof deck with a round opening for the dome (4 slabs + 4 pendentive corners)
    P.append(K.dice(bx('DeckN', -E, E, R_OUT, E, DECK, DECK + 0.2, 'Env_Deck', bv=0), sx=4, sy=4))
    P.append(K.dice(bx('DeckS', -E, E, -E, -R_OUT, DECK, DECK + 0.2, 'Env_Deck', bv=0), sx=4, sy=4))
    P.append(K.dice(bx('DeckE', R_OUT, E, -R_OUT, R_OUT, DECK, DECK + 0.2, 'Env_Deck', bv=0), sx=4, sy=4))
    P.append(K.dice(bx('DeckW', -E, -R_OUT, -R_OUT, R_OUT, DECK, DECK + 0.2, 'Env_Deck', bv=0), sx=4, sy=4))
    for q in range(4):
        a0 = q * 90
        cs, sn = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        def rot(p):
            return (p[0] * cs - p[1] * sn, p[0] * sn + p[1] * cs)
        pts = [rot(p) for p in [(R_OUT, 0.0), (R_OUT, R_OUT), (0.0, R_OUT)] + K.arc(0, 0, R_OUT - 0.25, R_OUT - 0.25, 90, 0, 12)]
        P.append(K.prism(f'Pend{q}', pts, DECK - 0.1, DECK + 0.2, 'Env_Deck', axis='z'))
    # Perimeter seal walls above the wall bays (outside the wall line)
    for s in (-1, 1):
        P.append(bx(f'SealX{s}', min(s * 32.0, s * 32.6), max(s * 32.0, s * 32.6), -E, E, -0.02, DECK + 0.2, 'Env_TealDark', bv=0))
        P.append(bx(f'SealY{s}', -E, E, min(s * 32.0, s * 32.6), max(s * 32.0, s * 32.6), -0.02, DECK + 0.2, 'Env_TealDark', bv=0))
    # Dome ring beam + coffered dome shell + oculus
    P.append(K.lathe('RingBeam', [(R_IN, 0.0), (R_OUT, 0.0), (R_OUT, DECK - 0.1), (R_IN, DECK - 0.1)], 'Env_Cream', n=96, angle=30, closed=True))
    P.append(K.lathe('RingBand', [(R_IN - 0.06, 0.55), (R_OUT + 0.06, 0.55), (R_OUT + 0.06, 0.75), (R_IN - 0.06, 0.75)], 'Env_Brass', n=96, angle=30, closed=True))
    inner = [(R_IN, DECK - 0.1), (10.1, 3.1), (9.5, 3.9), (8.5, 4.6), (7.1, 5.2), (5.4, 5.65), (3.6, 5.95), (2.6, 6.05)]
    outer = [(2.6, 6.35), (3.6, 6.25), (5.4, 5.95), (7.1, 5.5), (8.5, 4.9), (9.5, 4.2), (10.4, 3.3), (R_OUT, DECK - 0.1)]
    P.append(K.lathe('DomeShell', inner + outer, 'Env_Teal', n=64, angle=30, closed=True))
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        pts = [((r - 0.06) * math.cos(a), (r - 0.06) * math.sin(a), z - 0.04) for r, z in inner[1:]]
        P.append(C.tube(f'Rib{k}', pts, 0.07, 'Env_Brass', n=6))
    P.append(K.lathe('OculusRing', [(2.3, 5.9), (2.75, 5.9), (2.75, 6.3), (2.3, 6.3)], 'Env_Brass', n=48, closed=True))
    P.append(C.cyl('Oculus', 2.35, 0.08, 'Env_GlowGold', (0, 0, 6.22), bv=0, n=48))
    P.append(C.torus('DomeNeon', R_IN - 0.05, 0.06, 'Env_NeonPink', (0, 0, -0.06), n=96, k=6))
    P.append(C.torus('OculusNeon', 2.2, 0.045, 'Env_NeonTeal', (0, 0, 5.85), n=48, k=6))
    # Ivory latitude rings: with the brass ribs they read as coffers inside the dome
    for j, t in enumerate((0.30, 0.62)):
        i0 = int(t * (len(inner) - 1))
        f = t * (len(inner) - 1) - i0
        r = inner[i0][0] + (inner[i0 + 1][0] - inner[i0][0]) * f
        z = inner[i0][1] + (inner[i0 + 1][1] - inner[i0][1]) * f
        P.append(C.torus(f'DomeRing{j}', r - 0.08, 0.07, 'Env_Cream', (0, 0, z - 0.06), n=48, k=4))
    # Glazed lay-light strips in the roof deck (the concept's skylight), two per pendant line, with iron mullions.
    # Secondary beams and ducts pass underneath them, so the roof reads as lit steelwork instead of a void.
    strips = []
    for cx in (-16.0, 0.0, 16.0):
        for side in (-1, 1):
            x0, x1 = cx + side * 1.4, cx + side * 4.6
            x0, x1 = min(x0, x1), max(x0, x1)
            if cx == 0.0:
                strips += [(x0, x1, -31.4, -11.6), (x0, x1, 11.6, 31.4)]
            else:
                strips.append((x0, x1, -31.4, 31.4))
    for k, (x0, x1, y0, y1) in enumerate(strips):
        P.append(bx(f'Sky{k}', x0, x1, y0, y1, DECK - 0.05, DECK - 0.04, 'Env_Skylight', bv=0))
        for e, (a0, a1) in enumerate(((x0 - 0.12, x0), (x1, x1 + 0.12))):
            P.append(bx(f'SkyRail{k}_{e}', a0, a1, y0 - 0.12, y1 + 0.12, DECK - 0.16, DECK, 'Env_Iron', bv=0))
        for e, yy in enumerate((y0 - 0.12, y1)):
            P.append(bx(f'SkyEnd{k}_{e}', x0, x1, yy, yy + 0.12, DECK - 0.16, DECK, 'Env_Iron', bv=0))
        P.append(bx(f'SkySpine{k}', (x0 + x1) / 2 - 0.035, (x0 + x1) / 2 + 0.035, y0, y1, DECK - 0.11, DECK - 0.05, 'Env_Iron', bv=0))
        yy = y0 + 2.0
        while yy < y1 - 0.5:
            P.append(bx(f'SkyBar{k}_{int(yy)}', x0, x1, yy - 0.035, yy + 0.035, DECK - 0.11, DECK - 0.05, 'Env_Iron', bv=0))
            yy += 2.0
    # Primary plate girders along Y (with warm LED strip under the bottom flange)
    for gx in (-24, -8, 8, 24):
        segs = [(-E, E)]
        if abs(gx) < R_OUT:
            c = math.sqrt(R_OUT ** 2 - gx ** 2)
            segs = [(-E, -c), (c, E)]
        for i, (y0, y1) in enumerate(segs):
            P.append(K.dice(bx(f'GB{gx}_{i}', gx - 0.3, gx + 0.3, y0, y1, 0.0, 0.1, 'Env_TealDark', bv=0.01), sy=4))
            P.append(K.dice(bx(f'GW{gx}_{i}', gx - 0.07, gx + 0.07, y0, y1, 0.1, 1.6, 'Env_TealDark', bv=0), sy=4))
            P.append(K.dice(bx(f'GT{gx}_{i}', gx - 0.3, gx + 0.3, y0, y1, 1.6, 1.7, 'Env_TealDark', bv=0.01), sy=4))
            P.append(bx(f'GL{gx}_{i}', gx - 0.05, gx + 0.05, y0 + 0.4, y1 - 0.4, -0.025, 0.0, 'Env_GlowWarm', bv=0))
    # Secondary beams along X on top of the girders
    for gy in (-28, -20, -12, -4, 4, 12, 20, 28):
        segs = [(-E, E)]
        if abs(gy) < R_OUT:
            c = math.sqrt(R_OUT ** 2 - gy ** 2)
            segs = [(-E, -c), (c, E)]
        for i, (x0, x1) in enumerate(segs):
            P.append(K.dice(bx(f'SB{gy}_{i}', x0, x1, gy - 0.18, gy + 0.18, 1.7, DECK, 'Env_TealDark', bv=0.01), sx=4))
    # Round HVAC ducts with flanges and hangers
    for dx in (-20, 20):
        P.append(K.dice(C.cyl(f'Duct{dx}', 0.55, 62.0, 'Env_Duct', (dx, 0, 0.95), rot=(90, 0, 0), bv=0, n=16), sy=4))
        for fy in range(-28, 29, 4):
            P.append(C.cyl(f'Fl{dx}_{fy}', 0.6, 0.08, 'Env_Duct', (dx, fy, 0.95), rot=(90, 0, 0), bv=0, n=16))
        for hy in range(-24, 25, 8):
            P.append(C.cyl(f'Hg{dx}_{hy}', 0.03, DECK - 1.5, 'Env_Iron', (dx, hy, 1.5 + (DECK - 1.5) / 2), bv=0, n=6))
    # Gantry runway beams along the east/west walls (Unity x = +-30.6), bottom at 13.4 m
    for s in (-1, 1):
        x = s * 30.6
        P.append(K.dice(bx(f'RwB{s}', x - 0.26, x + 0.26, -27.5, 27.5, -0.60, -0.52, 'Env_Iron', bv=0.01), sy=4))
        P.append(K.dice(bx(f'RwW{s}', x - 0.06, x + 0.06, -27.5, 27.5, -0.52, -0.08, 'Env_Iron', bv=0), sy=4))
        P.append(K.dice(bx(f'RwT{s}', x - 0.26, x + 0.26, -27.5, 27.5, -0.08, 0.0, 'Env_Iron', bv=0.01), sy=4))
        P.append(bx(f'RwStripe{s}', x - 0.265, x + 0.265, -27.4, 27.4, -0.50, -0.44, 'Env_Hazard', bv=0))
        for by in range(-24, 25, 8):
            P.append(bx(f'RwBr{s}_{by}', min(x, s * 31.6), max(x, s * 31.6), by - 0.12, by + 0.12, -0.55, -0.05, 'Env_Iron', bv=0.01))
    # Pendant lamps (Unity X in {-16,0,16}, Z in {-22,-14,17,24}) — clear of the gantry band
    for px in (-16, 0, 16):
        for pz in (-22, -14, 17, 24):
            P += K.pendant(f'Pd{px}_{pz}', (-px, -pz, DECK), DECK + 1.7)
    K.finish(P, 'GrandDome', 'Env/GrandDome.fbx', ao_dist=1.6, top_z=DECK + 0.2)


# =========================================================================================
# 4. CLAW GANTRY — origin at (0, 14.5, 4.5); World.cs slides it along Unity Z by +-9.5 m.
#    Under-hung bridge spanning Unity X (-30.6..30.6), everything below 13.9 m.
# =========================================================================================
def build_gantry():
    P = []
    L = 30.3
    for s in (-1, 1):
        y = s * 0.75
        # Box girders: oxblood with ivory stripe, brass edge, marquee bulbs on the outer face
        P.append(K.dice(bx(f'Gird{s}', -L, L, y - 0.18, y + 0.18, -2.25, -1.35, 'Env_Maroon', bv=0.03), sx=3))
        P.append(bx(f'GStripe{s}', -L + 0.2, L - 0.2, y + s * 0.18 - 0.01, y + s * 0.18 + 0.01, -1.86, -1.74, 'Env_Cream', bv=0))
        P.append(bx(f'GRail{s}', -L, L, y - 0.13, y + 0.13, -1.35, -1.28, 'Env_Iron', bv=0.01))
        P.append(bx(f'GLip{s}', -L, L, y - 0.20, y + 0.20, -2.30, -2.25, 'Env_Brass', bv=0.008))
        for i in range(30):
            x = -29.0 + i * 2.0
            if abs(x) < 1.6:
                continue
            col = C.cyl(f'GBc{s}_{i}', 0.08, 0.05, 'Env_Brass', (x, y + s * 0.205, -2.02), rot=(90, 0, 0), bv=0.004, n=8)
            glo = C.sphere(f'GBg{s}_{i}', 0.07, 'Env_Bulb', (x, y + s * 0.29, -2.02), u=8, v=5)
            P += [col, glo]
    # Cross ties under the girders
    for i, x in enumerate(range(-28, 29, 4)):
        P.append(bx(f'Tie{i}', x - 0.08, x + 0.08, -0.93, 0.93, -2.30, -2.18, 'Env_Iron', bv=0.008))
    # End trucks riding under the runway beams
    for s in (-1, 1):
        x = s * 30.6
        P.append(bx(f'Truck{s}', x - 0.28, x + 0.28, -1.25, 1.25, -1.70, -1.18, 'Env_TealDark', bv=0.03, seg=2))
        P.append(bx(f'TruckSt{s}', x - 0.29, x + 0.29, -1.26, 1.26, -1.50, -1.40, 'Env_Hazard', bv=0))
        P.append(bx(f'Bumper{s}', x - 0.18, x + 0.18, -1.38, 1.38, -1.62, -1.30, 'Env_Rubber', bv=0.03))
        for wy in (-0.8, 0.8):
            P.append(C.cyl(f'Wheel{s}_{wy}', 0.16, 0.12, 'Env_Iron', (x, wy, -1.12), rot=(0, 90, 0), bv=0.01, n=12))
        P.append(bx(f'TruckLink{s}', min(s * 29.9, s * 30.4), max(s * 29.9, s * 30.4), -0.95, 0.95, -2.30, -1.55, 'Env_TealDark', bv=0.02))
    # Trolley carriage riding on the girders
    body = K.rrect(0, 0, 2.6, 2.3, 0.45, 4)
    P.append(K.prism('TrolleyBody', body, -1.28, -0.70, 'Env_Maroon', axis='z', bv=0.04, seg=2))
    P.append(K.prism('TrolleyBand', K.rrect(0, 0, 2.66, 2.36, 0.48, 4), -1.10, -0.98, 'Env_Cream', axis='z', bv=0.01))
    P.append(K.prism('TrolleyTop', K.rrect(0, 0, 2.2, 1.9, 0.35, 4), -0.70, -0.62, 'Env_Brass', axis='z', bv=0.01))
    P.append(C.torus('TrolleyNeon', 0.62, 0.04, 'Env_NeonTeal', (0, 0, -0.61), n=24, k=6))
    P.append(C.cyl('Beacon', 0.18, 0.14, 'Env_NeonAmber', (0, 0, -0.55), bv=0.02, n=12))
    P.append(C.cyl('Drum', 0.32, 1.3, 'Env_Iron', (0, 0, -1.55), rot=(0, 90, 0), bv=0.02, n=16))
    # Cables + claw head + 3 brass prongs
    for cx, cy in ((-0.12, -0.12), (0.12, 0.12), (-0.12, 0.12), (0.12, -0.12)):
        P.append(C.cyl(f'Cable{cx}{cy}', 0.022, 3.6, 'Env_Chrome', (cx, cy, -3.65), bv=0, n=6))
    P.append(K.lathe('ClawHead', [(0.0, 0.25), (0.28, 0.25), (0.42, 0.12), (0.62, 0.0), (0.66, -0.18), (0.55, -0.40),
                                  (0.32, -0.52), (0.0, -0.55)], 'Env_Brass', loc=(0, 0, -5.6), n=24))
    P.append(C.torus('ClawRing', 0.64, 0.05, 'Env_NeonAmber', (0, 0, -5.68), n=24, k=6))
    P.append(C.cyl('ClawCollar', 0.30, 0.22, 'Env_Maroon', (0, 0, -5.28), bv=0.03, n=16))
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 6
        ca, sa = math.cos(a), math.sin(a)
        pr = [(ca * 0.45, sa * 0.45, -5.95), (ca * 1.05, sa * 1.05, -6.35), (ca * 1.30, sa * 1.30, -7.05),
              (ca * 1.10, sa * 1.10, -7.75), (ca * 0.70, sa * 0.70, -8.05)]
        P.append(C.tube(f'Prong{k}', pr, 0.1, 'Env_Chrome', n=10, radii=[0.13, 0.12, 0.11, 0.09, 0.05]))
        P.append(C.sphere(f'Knuckle{k}', 0.17, 'Env_Brass', (ca * 1.05, sa * 1.05, -6.35), u=12, v=8))
        P.append(C.sphere(f'Tip{k}', 0.08, 'Env_Brass', (ca * 0.68, sa * 0.68, -8.06), u=8, v=6))
    K.finish(P, 'ClawGantry', 'Env/ClawGantry.fbx', ao_dist=0.6)


# =========================================================================================
# 5. CORNER TOWER — round column at each pit corner (30.25, 30.25), z -4.5 (B0 floor) .. 14.
#    Rotated 0/90/180/270 by SceneBuilder, so it is radially symmetric.
# =========================================================================================
def build_corner():
    P = []
    n = 40
    P.append(K.lathe('Plinth', [(0.0, -4.5), (2.10, -4.5), (2.10, -3.85), (2.02, -3.75), (1.96, -3.62), (0.0, -3.62)], 'Env_Cream', n=n, angle=30))
    # Fluted teal shaft
    pts = []
    fl = 20
    for i in range(fl):
        for j, (t, r) in enumerate(((0.0, 1.86), (0.25, 1.81), (0.5, 1.79), (0.75, 1.81))):
            a = 2 * math.pi * (i + t) / fl
            pts.append((r * math.cos(a), r * math.sin(a)))
    P.append(K.dice(K.prism('Shaft', pts, -3.62, 11.6, 'Env_TealDark', axis='z', smooth=50), sz=1.5))
    for i, (z0, z1) in enumerate(((-0.30, 0.10), (4.20, 4.40), (8.46, 9.04))):
        P.append(K.lathe(f'Band{i}', [(1.80, z0), (1.95, z0), (1.99, z0 + 0.04), (1.99, z1 - 0.04), (1.95, z1), (1.80, z1)], 'Env_Copper', n=n, angle=30))
    P.append(C.torus('NeonRing', 1.95, 0.03, 'Env_NeonTeal', (0, 0, 8.42), n=n, k=6))
    for a in (45, 225):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for k, (z0, z1) in enumerate(((0.5, 3.9), (4.7, 8.1), (9.4, 11.3))):
            P.append(C.tube(f'VNeon{a}_{k}', [(ca * 1.85, sa * 1.85, z0), (ca * 1.85, sa * 1.85, z1)], 0.03, 'Env_NeonPink', n=6))
    P.append(K.lathe('Capital', [(1.80, 11.6), (1.98, 11.6), (2.02, 11.75), (2.02, 11.85), (2.12, 11.95), (2.30, 12.25),
                                 (2.34, 12.4), (1.8, 12.4)], 'Env_Cream', n=n, angle=30))
    P.append(K.lathe('Frieze', [(1.8, 12.4), (2.0, 12.4), (2.0, 12.9), (1.8, 12.9)], 'Env_TealDark', n=n, angle=30))
    P.append(K.lathe('Fillet', [(1.8, 12.9), (2.07, 12.9), (2.07, 12.97), (1.8, 12.97)], 'Env_Brass', n=n, angle=30))
    P.append(K.lathe('Cornice', [(1.8, 12.97)] + [(2.0 - y, z) for y, z in CORNICE[1:-1]] + [(1.8, 13.82)], 'Env_Cream', n=n, angle=30))
    P.append(K.lathe('Top', [(1.8, 13.82), (2.46, 13.82), (2.46, 14.0), (1.8, 14.0)], 'Env_TealDark', n=n, angle=30))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        ca, sa = math.cos(a), math.sin(a)
        P.append(C.sphere(f'TB{k}', 0.07, 'Env_Bulb', (ca * 2.08, sa * 2.08, 12.65), u=8, v=5))
    K.finish(P, 'CornerTower', 'Env/CornerTower.fbx', ao_dist=0.8)


# =========================================================================================
# 6. MEGA MARQUEE — origin = sign centre at (0, 8.1, 31.45) yaw 180. The dark counter face is
#    16.4 x 3.7 m with its front plane at y=-0.30 (Unity draws the TextMeshes at y=-0.47).
#    Back stays at y<=0.10 so it clears the wall bay pilasters/cornice (wall line is y=0.55).
# =========================================================================================
def build_marquee():
    P = []
    P.append(bx('Screen', -8.2, 8.2, -0.30, -0.18, -1.85, 1.85, 'Env_Display', bv=0))
    P.append(K.prism('Body', K.rrect(0, 0, 19.0, 5.1, 0.6, 5), -0.20, 0.10, 'Env_Maroon', bv=0.03))
    # Ivory bezel bars + brass inner lip
    P.append(bx('BezT', -8.75, 8.75, -0.42, -0.18, 1.85, 2.38, 'Env_Cream', bv=0.04, seg=2))
    P.append(bx('BezB', -8.75, 8.75, -0.42, -0.18, -2.38, -1.85, 'Env_Cream', bv=0.04, seg=2))
    for s in (-1, 1):
        P.append(bx(f'BezS{s}', min(s * 8.2, s * 8.75), max(s * 8.2, s * 8.75), -0.42, -0.18, -1.85, 1.85, 'Env_Cream', bv=0.04, seg=2))
    P += K.frame_rect('Lip', 0, 0, 16.48, 3.78, 0.05, -0.36, -0.29, 'Env_Brass', bv=0.008)
    # Chaser bulbs around the bezel
    i = 0
    for k in range(29):
        x = -8.4 + k * 0.6
        for z in (2.115, -2.115):
            P += K.bulb(f'MB{i}', (x, -0.42, z), r=0.085)
            i += 1
    for s in (-1, 1):
        for k in range(6):
            P += K.bulb(f'MB{i}', (s * 8.475, -0.42, -1.5 + k * 0.6), r=0.085)
            i += 1
    # Side wings with deco speed lines
    for s in (-1, 1):
        P.append(K.prism(f'Wing{s}', K.rrect(s * 10.0, 0, 2.6, 3.6, 1.2, 6), -0.24, 0.08, 'Env_Maroon', bv=0.03))
        for k, (z, m) in enumerate(((0.95, 'Env_NeonPink'), (0.0, 'Env_NeonTeal'), (-0.95, 'Env_NeonPink'))):
            x0, x1 = s * 9.3, s * (11.9 - abs(z) * 0.5)
            P.append(bx(f'Spd{s}_{k}', min(x0, x1), max(x0, x1), -0.30, -0.22, z - 0.16, z + 0.16, 'Env_Cream', bv=0.02))
            P.append(C.tube(f'SpdN{s}_{k}', [(x0, -0.34, z), (x1 - s * 0.1, -0.34, z)], 0.04, m, n=8))
    # Art-deco fan crest
    zc = 2.55
    P.append(K.prism('Fan', [(-2.6, zc)] + K.arc(0, zc, 2.6, 2.6, 180, 0, 28)[1:-1] + [(2.6, zc)], -0.18, 0.08, 'Env_Maroon'))
    P.append(K.band('FanRim', K.arc(0, zc, 2.6, 2.6, 180, 0, 28), K.arc(0, zc, 2.3, 2.3, 180, 0, 28), -0.27, 0.08, 'Env_Cream', bv=0.015))
    for k in range(9):
        a = 18 + k * 18
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        P.append(C.box(f'Ray{k}', (1.65, 0.06, 0.07), 'Env_Brass', (ca * 1.45, -0.21, zc + sa * 1.45), rot=(0, -a, 0), bv=0.01))
    P.append(K.prism('FanHub', [(-0.62, zc)] + K.arc(0, zc, 0.62, 0.62, 180, 0, 16)[1:-1] + [(0.62, zc)], -0.30, 0.08, 'Env_Cream', bv=0.02))
    P.append(C.tube('FanNeon', [(x, -0.33, z) for x, z in K.arc(0, zc, 2.45, 2.45, 172, 8, 28)], 0.04, 'Env_NeonTeal', n=8))
    for s in (-1, 1):
        P.append(bx(f'Step1{s}', min(s * 2.7, s * 4.9), max(s * 2.7, s * 4.9), -0.22, 0.08, zc - 0.05, zc + 0.6, 'Env_Cream', bv=0.03))
        P.append(bx(f'Step2{s}', min(s * 2.7, s * 3.9), max(s * 2.7, s * 3.9), -0.22, 0.08, zc + 0.6, zc + 1.15, 'Env_Maroon', bv=0.03))
        P.append(bx(f'Step3{s}', min(s * 2.7, s * 3.25), max(s * 2.7, s * 3.25), -0.22, 0.08, zc + 1.15, zc + 1.6, 'Env_Cream', bv=0.03))
        P.append(C.tube(f'StepN{s}', [(s * 2.85, -0.26, zc + 0.35), (s * 4.75, -0.26, zc + 0.35)], 0.03, 'Env_NeonPink', n=6))
    # Wall standoffs (into the bay alcoves/fields at x = +-4)
    for s in (-1, 1):
        for z in (-1.2, 0.0, 1.2):
            P.append(bx(f'Stand{s}{z}', s * 4 - 0.12, s * 4 + 0.12, 0.08, 0.62, z - 0.12, z + 0.12, 'Env_Iron', bv=0.01))
    K.finish(P, 'MegaMarquee', 'Env/MegaMarquee.fbx', ao_dist=0.6)


# =========================================================================================
# 7. TERRACE RISERS — 2 m wide (x -1..1), 4.5 m tall; wall line y=0; front faces the terrace
#    below. Top coping meets the floor slab above (z 4.5) without overlapping it.
# =========================================================================================
def build_riser(lvl):
    field, panel, frieze, lamp, _ = LEVELS[lvl]
    P = [
        bx('Body', -1, 1, 0.0, 0.45, 0.0, 4.20, field, bv=0.01),
        bx('Plinth', -1, 1, -0.08, 0.1, 0.0, 0.30, 'Env_MaroonDark', bv=0.02),
        bx('RailLo', -1, 1, -0.06, 0.1, 0.30, 1.00, field, bv=0.012),
        bx('StileL', -1, -0.80, -0.06, 0.1, 1.00, 3.30, field, bv=0.012),
        bx('StileR', 0.80, 1, -0.06, 0.1, 1.00, 3.30, field, bv=0.012),
        bx('RailHi', -1, 1, -0.06, 0.1, 3.30, 3.62, field, bv=0.012),
        bx('Panel', -0.80, 0.80, -0.014, 0.1, 1.00, 3.30, panel, bv=0),
        bx('Fillet', -1, 1, -0.085, 0.1, 3.62, 3.68, 'Env_Brass', bv=0.008),
        bx('Frieze', -1, 1, -0.04, 0.1, 3.68, 4.21, frieze, bv=0.008),
    ]
    P += K.frame_rect('Bead', 0, 2.15, 1.60, 2.30, 0.05, -0.085, -0.01, 'Env_Brass', bv=0.008)
    P += K.frame_rect('Inner', 0, 2.15, 1.10, 1.80, 0.025, -0.04, -0.01, 'Env_Brass' if lvl != 5 else 'Env_Cream', bv=0.004)
    for i, x in enumerate((-0.5, 0.5)):
        P.append(C.cyl(f'BC{i}', 0.085, 0.04, 'Env_Brass', (x, -0.06, 3.945), rot=(90, 0, 0), bv=0.004, n=10))
        P.append(C.sphere(f'BG{i}', 0.068, lamp, (x, -0.115, 3.945), u=10, v=6))
    P.append(K.molding('Coping', [(y, z + 4.5) for y, z in COPING], -1, 1, 'Env_Cream', bv=0.006))
    K.finish(P, f'Riser{lvl}', f'Env/Riser{lvl}.fbx', ao_dist=0.6, ground=0.0)


# =========================================================================================
# 8. TERRACE FLOOR TILES — 2 x 2 m slab, top at z=0, 0.28 thick (same coverage as before).
# =========================================================================================
def build_floor(lvl):
    kind = LEVELS[lvl][4]
    P = []
    if kind == 'carpet':
        P.append(bx('Slab', -1, 1, -1, 1, -0.28, 0.0, 'Env_Carpet', bv=0))
    elif kind == 'concrete':   # warm polished concrete with a brass inlay line on two edges -> 2 m grid
        P.append(bx('Slab', -1, 0.975, -1, 0.975, -0.28, 0.0, 'Env_ConcreteWarm', bv=0))
        P.append(bx('InlayX', 0.975, 1.0, -1, 1, -0.28, 0.0, 'Env_Brass', bv=0))
        P.append(bx('InlayY', -1, 0.975, 0.975, 1.0, -0.28, 0.0, 'Env_Brass', bv=0))
    elif kind == 'checker':    # 0.5 m navy / ivory checkerboard
        for i in range(4):
            for j in range(4):
                m = 'Env_CheckCream' if (i + j) % 2 == 0 else 'Env_CheckNavy'
                P.append(bx(f'Ck{i}{j}', -1 + i * 0.5, -0.5 + i * 0.5, -1 + j * 0.5, -0.5 + j * 0.5, -0.28, 0.0, m, bv=0))
    elif kind == 'wood':
        P.append(bx('Slab', -1, 1, -1, 1, -0.28, 0.0, 'Env_WoodFloor', bv=0))
    elif kind == 'tread':
        P.append(bx('Slab', -1, 1, -1, 1, -0.28, 0.0, 'Env_Tread', bv=0))
    else:                      # sump: cool stone flags with soft joints
        P.append(bx('Slab', -1, 1, -1, 1, -0.28, 0.0, 'Env_ConcreteCool', bv=0.012))
    K.finish(P, f'Floor{lvl}', f'Env/Floor{lvl}.fbx', ao_dist=0.35)


# =========================================================================================
# 9. STAIR — top (pivot) at z=0, descends 4.5 m over a 9 m run along Blender -X
#    (= Unity local +X, matching VaultLayout.StairTransform/FloorAt: "stair runs along +X 0..9").
#    Width |y| <= 1.25; the terrace riser it hugs is on the +Y side. Treads sit on the ramp
#    line (tread top = ramp height at tread centre). Solid body only where FloorAt has stair
#    heights (run -0.6..9); landing slab extends to run -1.5 to bridge the gap to the terrace.
# =========================================================================================
def build_stair():
    P = []
    n, run, rise = 18, 0.5, 0.25
    YW, YO = 1.15, -1.07         # wall-side / open-side edges of the tread field
    zt = [-(i + 0.5) * rise for i in range(n)]
    # Landing (tread plate) with hazard edge
    P.append(bx('Landing', 0.07, 1.5, YO, YW, -0.30, 0.0, 'Env_Tread', bv=0.01))
    P.append(bx('LandEdge', 0.0, 0.07, YO, YW, -0.30, 0.0, 'Env_Hazard', bv=0.006))
    # Treads + brass nosings
    for i in range(n):
        x1 = -i * run
        x0 = -(i + 1) * run
        P.append(bx(f'Tr{i}', x0 + 0.06, x1, YO, YW, zt[i] - 0.05, zt[i], 'Env_Tread', bv=0.006))
        P.append(bx(f'No{i}', x0 - 0.012, x0 + 0.06, YO, YW, zt[i] - 0.06, zt[i], 'Env_Brass', bv=0.008))
    # Solid steel body under the treads (sawtooth top), down to the terrace below
    body = [(0.6, -4.5), (0.6, -0.30), (0.0, -0.30)]
    for i in range(n):
        body += [(-i * run, zt[i] - 0.05), (-(i + 1) * run + 0.0, zt[i] - 0.05)]
    body += [(-9.0, -4.5)]
    P.append(K.prism('Body', body, YO, YW, 'Env_Iron'))
    # Open-side cheek wall with ivory cap (slope 0.5)
    cheek = [(1.5, 0.12), (-0.36, 0.12), (-9.0, -4.20), (-9.0, -4.5), (0.6, -4.5), (0.6, -0.30), (1.5, -0.30)]
    P.append(K.dice(K.prism('Cheek', cheek, -1.25, YO, 'Env_TealDark', bv=0.012), sx=1.0, sz=1.0))
    cap_top = [(1.5, 0.20), (-0.36, 0.20), (-9.0, -4.12)]
    cap_bot = [(1.5, 0.12), (-0.36, 0.12), (-9.0, -4.20)]
    P.append(K.band('CheekCap', cap_top, cap_bot, -1.29, -1.03, 'Env_Cream', axis='y', bv=0.012))
    P.append(C.tube('CheekNeon', [(1.4, -1.27, -0.05), (-0.36, -1.27, -0.05), (-8.9, -1.27, -4.32)], 0.022, 'Env_NeonAmber', n=6))

    def cap_z(x):  # top of cheek cap
        return 0.20 if x >= -0.36 else 0.38 + x * 0.5

    def rail_z(x):  # handrail height (1.0 over landing, 0.95 above the nosing line on the slope)
        return 1.0 if x >= -0.15 else 1.075 + x * 0.5
    yr = -1.16
    # Newel posts (ivory + brass ball) at the top and bottom
    for nx in (1.42, -8.92):
        zc = cap_z(nx)
        P.append(bx(f'Newel{nx}', nx - 0.09, nx + 0.09, yr - 0.09, yr + 0.09, zc, rail_z(nx) + 0.06, 'Env_Cream', bv=0.02))
        P.append(bx(f'NewelB{nx}', nx - 0.1, nx + 0.1, yr - 0.1, yr + 0.1, rail_z(nx) + 0.06, rail_z(nx) + 0.12, 'Env_Brass', bv=0.015))
        P.append(C.sphere(f'NewelBall{nx}', 0.075, 'Env_Brass', (nx, yr, rail_z(nx) + 0.19), u=12, v=8))
    # Balusters every 0.5 m
    x = 1.0
    k = 0
    while x > -8.7:
        z0, z1 = cap_z(x), rail_z(x)
        P.append(C.cyl(f'Bal{k}', 0.016, z1 - z0, 'Env_Brass', (x, yr, (z0 + z1) / 2), bv=0, n=6))
        x -= 0.5
        k += 1
    P.append(C.tube('Handrail', [(1.42, yr, 1.0), (-0.15, yr, 1.0), (-8.92, yr, rail_z(-8.92))], 0.042, 'Env_Brass', n=10))
    P.append(C.tube('MidRail', [(1.42, yr, 0.55), (-0.15, yr, 0.55), (-8.92, yr, rail_z(-8.92) - 0.45)], 0.018, 'Env_Brass', n=6))
    # Foot threshold plate (1.5 cm proud of the terrace floor, no Z-fight)
    P.append(bx('Foot', -9.6, -9.0, YO, YW, -4.5, -4.485, 'Env_Hazard', bv=0.004))
    K.finish(P, 'Stair', 'Env/Stair.fbx', ao_dist=0.55)


# =========================================================================================
# 10. LOBBY WALLS — 4 m wide (x -2..2), 8.5 m tall to the lobby ceiling; wall line y=0.
#     Variants keep their names; poster walls now carry two posters each.
# =========================================================================================
def build_lobby_wall(name, decor):
    P = [
        K.dice(bx('Block', -2, 2, 0.0, 0.5, 0.0, 8.5, 'Env_LobbyBlock', bv=0), sx=1.0, sz=1.0),
        K.molding('Base', [(0.0, 0.0), (-0.045, 0.0), (-0.045, 0.16), (-0.03, 0.19), (-0.012, 0.205), (0.0, 0.205)], -2, 2, 'Env_MaroonDark', bv=0.004),
        bx('Wainscot', -2, 2, -0.035, 0.1, 0.205, 1.20, 'Env_Wood', bv=0.004),
        K.molding('ChairRail', [(0.0, 1.19), (-0.06, 1.19), (-0.078, 1.22), (-0.078, 1.27), (-0.058, 1.30), (0.0, 1.31)], -2, 2, 'Env_BrassDark', bv=0.004),
        K.molding('Crown', [(0.0, 7.86), (-0.05, 7.86), (-0.065, 7.93), (-0.11, 8.0), (-0.17, 8.08), (-0.19, 8.15), (-0.19, 8.5), (0.0, 8.5)],
                  -2, 2, 'Env_Cream', bv=0.006),
    ]
    # Two pink neon tubes with electrode caps
    for k, z in enumerate((6.92, 7.14)):
        P.append(C.tube(f'Neon{k}', [(-1.72, -0.075, z), (1.72, -0.075, z)], 0.022, 'Env_NeonPink', n=8))
        for s in (-1, 1):
            P.append(C.cyl(f'NeonCap{k}{s}', 0.032, 0.07, 'Env_Iron', (s * 1.75, -0.075, z), rot=(0, 90, 0), bv=0.004, n=8))
            P.append(C.cyl(f'NeonClip{k}{s}', 0.012, 0.075, 'Env_Iron', (s * 1.62, -0.04, z), rot=(90, 0, 0), bv=0, n=6))
    # Half pilasters at both seams (teal, brass capital) — channel hides the module seam
    for s in (-1, 1):
        P.append(bx(f'Pil{s}', min(s * 1.84, s * 1.98), max(s * 1.84, s * 1.98), -0.10, 0.1, 0.0, 7.86, 'Env_TealDark', bv=0.012, seg=2))
        P.append(bx(f'PilCh{s}', min(s * 1.98, s * 2.0), max(s * 1.98, s * 2.0), -0.06, 0.1, 0.0, 7.86, 'Env_Iron', bv=0))
        P.append(bx(f'PilBase{s}', min(s * 1.82, s * 1.98), max(s * 1.82, s * 1.98), -0.12, 0.1, 0.0, 0.32, 'Env_MaroonDark', bv=0.01))
        P.append(bx(f'PilCap{s}', min(s * 1.82, s * 1.98), max(s * 1.82, s * 1.98), -0.13, 0.1, 7.62, 7.86, 'Env_Brass', bv=0.01))
        P.append(bx(f'PilBand{s}', min(s * 1.83, s * 1.98), max(s * 1.83, s * 1.98), -0.115, 0.1, 1.19, 1.31, 'Env_BrassDark', bv=0.006))
    if decor in ('poster_a', 'poster_b'):
        pics = ('Env_PosterRaiders', 'Env_PosterComet') if decor == 'poster_a' else ('Env_PosterBlaster', 'Env_PosterNibbler')
        for i, (cx, pm) in enumerate(zip((-0.93, 0.93), pics)):
            P.append(bx(f'Back{i}', cx - 0.64, cx + 0.64, -0.02, 0.05, 3.55 - 0.84, 3.55 + 0.84, 'Env_MaroonDark', bv=0.006))
            P += K.frame_rect(f'Frm{i}', cx, 3.55, 1.30, 1.72, 0.065, -0.07, -0.01, 'Env_Brass', bv=0.01)
            P.append(C.uv_quad_front(f'Img{i}', 1.17, 1.56, pm, (cx, -0.035, 3.55)))
            # Picture light
            P.append(C.cyl(f'PLArm{i}', 0.014, 0.26, 'Env_Brass', (cx, -0.13, 4.52), rot=(90, 0, 0), bv=0, n=6))
            P.append(C.cyl(f'PLHood{i}', 0.045, 0.62, 'Env_Brass', (cx, -0.26, 4.52), rot=(0, 90, 0), bv=0.006, n=12))
            P.append(bx(f'PLGlow{i}', cx - 0.28, cx + 0.28, -0.29, -0.23, 4.465, 4.485, 'Env_Bulb', bv=0))
            P.append(C.cyl(f'PLPlate{i}', 0.045, 0.02, 'Env_Brass', (cx, -0.01, 4.52), rot=(90, 0, 0), bv=0.004, n=10))
    elif decor == 'breaker':
        P += [
            bx('Cab', -0.45, 0.45, -0.20, 0.0, 2.95, 4.25, 'Env_Steel', bv=0.02, seg=2),
            bx('Door', -0.39, 0.39, -0.225, -0.19, 3.01, 4.06, 'Env_Iron', bv=0.008),
            bx('Warn', -0.30, 0.30, -0.235, -0.215, 4.09, 4.21, 'Env_Hazard', bv=0.004),
            bx('Handle', 0.28, 0.32, -0.26, -0.22, 3.40, 3.62, 'Env_Brass', bv=0.006),
            C.sphere('Led1', 0.022, 'Env_NeonTeal', (-0.26, -0.235, 3.95), u=8, v=5),
            C.sphere('Led2', 0.022, 'Env_NeonAmber', (-0.18, -0.235, 3.95), u=8, v=5),
            C.cyl('Cond1', 0.045, 3.62, 'Env_Copper', (-0.18, -0.08, 4.25 + 3.62 / 2), bv=0, n=10),
            C.cyl('Cond2', 0.038, 3.62, 'Env_Duct', (0.16, -0.08, 4.25 + 3.62 / 2), bv=0, n=10),
        ]
        for z in (5.2, 6.4, 7.5):
            P.append(bx(f'Strap{z}', -0.26, 0.24, -0.135, -0.03, z - 0.03, z + 0.03, 'Env_Iron', bv=0.004))
        P += K.gooseneck('Lamp', (1.15, 0.0, 5.3))
    else:
        P += K.gooseneck('Lamp', (0.0, 0.0, 5.3))
    K.finish(P, name, f'Env/{name}.fbx', ao_dist=0.6, ground=0.0)


# =========================================================================================
# 10b. LOBBY ARCH — pit entrance at (0, 0, -32.25) yaw 0; pillars at x=+-7.2, top <= 8.15 so it
#      tucks under the lobby ceiling's edge beam. Footprint y -0.40..0.60 (never past the coping).
# =========================================================================================
def build_arch():
    P = []
    for s in (-1, 1):
        x = s * 7.2
        P += [
            bx(f'Base{s}', x - 0.75, x + 0.75, -0.40, 0.60, 0.0, 0.95, 'Env_Cream', bv=0.03, seg=2),
            bx(f'BaseB{s}', x - 0.78, x + 0.78, -0.43, 0.63, 0.82, 0.90, 'Env_Brass', bv=0.01),
            bx(f'Shaft{s}', x - 0.6, x + 0.6, -0.32, 0.52, 0.95, 6.85, 'Env_TealDark', bv=0.03, seg=2),
            bx(f'Band1{s}', x - 0.64, x + 0.64, -0.36, 0.56, 3.0, 3.25, 'Env_Copper', bv=0.012),
            bx(f'Band2{s}', x - 0.64, x + 0.64, -0.36, 0.56, 5.4, 5.65, 'Env_Copper', bv=0.012),
            bx(f'Cap1{s}', x - 0.7, x + 0.7, -0.38, 0.58, 6.85, 7.1, 'Env_Cream', bv=0.02),
            bx(f'Cap2{s}', x - 0.78, x + 0.78, -0.42, 0.62, 7.1, 7.35, 'Env_Cream', bv=0.02),
        ]
        # Brass flutes on the pit & lobby faces, pink neon on the opening-facing side
        for f in (-0.3, 0.0, 0.3):
            for yy in (-0.34, 0.54):
                P.append(bx(f'Flute{s}{f}{yy}', x + f - 0.035, x + f + 0.035, yy - 0.02, yy + 0.02, 1.2, 6.6, 'Env_Brass', bv=0.006))
        xi = x - s * 0.62
        P.append(C.tube(f'PNeon{s}', [(xi, 0.10, 1.3), (xi, 0.10, 6.5)], 0.035, 'Env_NeonPink', n=8))
        for z in (1.25, 6.55):
            P.append(C.cyl(f'PNeonCap{s}{z}', 0.05, 0.1, 'Env_Iron', (xi, 0.10, z), bv=0.004, n=8))
    # Lintel with chaser bulbs on both faces
    P.append(bx('Lintel', -7.98, 7.98, -0.40, 0.60, 7.35, 8.15, 'Env_MaroonDark', bv=0.03, seg=2))
    for yy, sgn in ((-0.40, -1), (0.60, 1)):
        P.append(bx(f'LinF{yy}', -7.98, 7.98, yy - 0.02, yy + 0.02, 7.40, 7.47, 'Env_Brass', bv=0.006))
        P.append(bx(f'LinT{yy}', -7.98, 7.98, yy - 0.02, yy + 0.02, 8.06, 8.12, 'Env_Brass', bv=0.006))
        for k in range(27):
            x = -7.6 + k * 0.585
            if abs(x) < 0.75:
                continue
            col = C.cyl(f'LB{yy}{k}', 0.075, 0.04, 'Env_Brass', (x, yy + sgn * 0.02, 7.76), rot=(90, 0, 0), bv=0.004, n=8)
            glo = C.sphere(f'LG{yy}{k}', 0.062, 'Env_Bulb', (x, yy + sgn * 0.08, 7.76), u=8, v=5)
            P += [col, glo]
    P += K.emblem('Crest', (0.0, -0.46, 7.75), 0.36, 0.06)
    # mirrored crest on the lobby face
    for part in K.emblem('CrestBack', (0.0, -0.06, 7.75), 0.36, 0.06):
        C.xform(part, rot=(0, 0, 180))
        C.xform(part, loc=(0, 0.60, 0))
        P.append(part)
    # Ivory segmental valance under the lintel with pink neon along the intrados
    hw, zs, rise = 6.6, 6.55, 0.62
    val = [(hw, 7.35), (-hw, 7.35)] + K.arc(0, zs, hw, rise, 180, 0, 28)
    P.append(K.prism('Valance', val, -0.30, 0.50, 'Env_Cream', bv=0.02))
    intr = K.arc(0, zs - 0.06, hw - 0.04, rise, 176, 4, 30)
    for yy in (-0.34, 0.54):
        P.append(C.tube(f'VNeon{yy}', [(x, yy, z) for x, z in intr], 0.032, 'Env_NeonPink', n=8))
    K.finish(P, 'LobbyArch', 'Env/LobbyArch.fbx', ao_dist=0.7, ground=0.0)


# 10c. Lobby carpet tile — 2 x 2 m, top at 0 (seamless world-space ArcadeCarpet).
def build_floor_lobby():
    K.finish([bx('LFloor', -1, 1, -1, 1, -0.28, 0.0, 'Env_Carpet', bv=0)], 'FloorLobby', 'Env/FloorLobby.fbx', ao_dist=0.35)


# 10d. Lobby ceiling — 4 x 4 m module at y=8.5: UV-mapped drop-ceiling tiles (6 x 6 per module,
#      grid-continuous across modules), walnut half-beams on every edge (0.4 m coffers beams),
#      and a centred deco light (2 x 2 tiles).
def build_lobby_ceil():
    tile = bx('Tiles', -2, 2, -2, 2, 0.0, 0.10, 'Env_CeilTile', bv=0)
    K.uv_planar(tile, 'z', 0.0, 1.5, 0.0, 1.5, bounds=(-2, 2, -2, 2))
    P = [tile]
    P += [
        bx('BmXn', -2, -1.8, -2, 2, -0.35, 0.0, 'Env_Wood', bv=0.012),
        bx('BmXp', 1.8, 2, -2, 2, -0.35, 0.0, 'Env_Wood', bv=0.012),
        bx('BmYn', -1.8, 1.8, -2, -1.8, -0.35, 0.0, 'Env_Wood', bv=0.012),
        bx('BmYp', -1.8, 1.8, 1.8, 2, -0.35, 0.0, 'Env_Wood', bv=0.012),
    ]
    for s in (-1, 1):
        P.append(bx(f'BmBx{s}', min(s * 1.8, s * 1.83), max(s * 1.8, s * 1.83), -1.8, 1.8, -0.30, -0.26, 'Env_BrassDark', bv=0.004))
        P.append(bx(f'BmBy{s}', -1.8, 1.8, min(s * 1.8, s * 1.83), max(s * 1.8, s * 1.83), -0.30, -0.26, 'Env_BrassDark', bv=0.004))
    w = 4.0 / 6.0
    P.append(bx('LiteGlow', -w + 0.06, w - 0.06, -w + 0.06, w - 0.06, -0.045, -0.015, 'Env_GlowWarm', bv=0))
    for s in (-1, 1):
        P.append(bx(f'LFx{s}', min(s * w, s * (w - 0.07)), max(s * w, s * (w - 0.07)), -w, w, -0.07, 0.0, 'Env_Brass', bv=0.008))
        P.append(bx(f'LFy{s}', -w + 0.07, w - 0.07, min(s * w, s * (w - 0.07)), max(s * w, s * (w - 0.07)), -0.07, 0.0, 'Env_Brass', bv=0.008))
    P.append(bx('LXbar', -w + 0.07, w - 0.07, -0.02, 0.02, -0.06, -0.01, 'Env_Brass', bv=0.004))
    P.append(bx('LYbar', -0.02, 0.02, -w + 0.07, w - 0.07, -0.06, -0.01, 'Env_Brass', bv=0.004))
    K.finish(P, 'LobbyCeil', 'Env/LobbyCeil.fbx', ao_dist=0.5)


# 10e. Lobby edge rail — 2 m module at z=-32.25 (front faces the pit). Posts at x=+-0.5 give a
#      uniform 1 m rhythm across modules; seam panels are split in halves.
def build_rail():
    P = [
        bx('Curb', -1, 1, -0.10, 0.10, 0.0, 0.10, 'Env_Iron', bv=0.012),
        C.tube('TopRail', [(-1.0, 0, 1.05), (1.0, 0, 1.05)], 0.045, 'Env_Brass', n=12),
        C.tube('SubRail', [(-1.0, 0, 0.86), (1.0, 0, 0.86)], 0.02, 'Env_Brass', n=8),
        bx('FrameT', -1, 1, -0.035, 0.035, 0.76, 0.80, 'Env_Brass', bv=0.006),
        bx('FrameB', -1, 1, -0.035, 0.035, 0.18, 0.22, 'Env_Brass', bv=0.006),
    ]
    for x0, x1 in ((-0.46, 0.46), (0.54, 1.0), (-1.0, -0.54)):
        P.append(bx(f'Pan{x0}', x0, x1, -0.022, 0.022, 0.22, 0.76, 'Env_Maroon', bv=0))
    for s in (-1, 1):
        x = s * 0.5
        P += [
            C.cyl(f'Post{s}', 0.034, 0.95, 'Env_Brass', (x, 0, 0.10 + 0.475), bv=0, n=10),
            C.cyl(f'PostFoot{s}', 0.06, 0.08, 'Env_Brass', (x, 0, 0.14), bv=0.01, n=10),
            C.sphere(f'PostKnob{s}', 0.05, 'Env_Brass', (x, 0, 0.86), u=10, v=6),
        ]
    chev = [(-0.17, 0.66), (-0.09, 0.66), (0.0, 0.45), (0.09, 0.66), (0.17, 0.66), (0.0, 0.34)]
    P.append(K.prism('Chev', chev, -0.03, 0.03, 'Env_Cream', bv=0.004))
    P.append(K.prism('ChevL', [(x - 1.0, z) for x, z in [(0.0, 0.45), (0.09, 0.66), (0.17, 0.66), (0.0, 0.34)]], -0.03, 0.03, 'Env_Cream', bv=0.004))
    P.append(K.prism('ChevR', [(x + 1.0, z) for x, z in [(-0.17, 0.66), (-0.09, 0.66), (0.0, 0.45), (0.0, 0.34)]], -0.03, 0.03, 'Env_Cream', bv=0.004))
    K.finish(P, 'Rail', 'Env/Rail.fbx', ao_dist=0.4, ground=0.0)


# =========================================================================================
# 11. TOKEN SUMP FINALE — floor medallion (origin 2 cm above the B5 floor), lamp standards
#     at (+-7.6, +-7.6) and the vault door filling the 8 m gap in the north B5 riser.
# =========================================================================================
def build_medallion():
    P = [
        C.cyl('Base', 4.6, 0.06, 'Env_TealDark', (0, 0, 0.01), bv=0.01, n=64),
        K.lathe('Rim', [(4.30, -0.02), (4.62, -0.02), (4.66, 0.03), (4.62, 0.07), (4.30, 0.07)], 'Env_Brass', n=64, angle=30, closed=True),
        K.lathe('Band', [(3.55, -0.02), (3.95, -0.02), (3.95, 0.055), (3.55, 0.055)], 'Env_Cream', n=64, angle=30, closed=True),
        K.lathe('Field', [(1.25, -0.02), (3.55, -0.02), (3.55, 0.045), (1.25, 0.045)], 'Env_Maroon', n=64, angle=30, closed=True),
        C.torus('Glow', 4.12, 0.04, 'Env_NeonAmber', (0, 0, 0.06), n=64, k=6),
        # Kept as a low inlay (<= 10 cm) so the player walks over it without sinking into the star
        K.lathe('Hub', [(0.0, -0.02), (1.30, -0.02), (1.30, 0.05), (1.20, 0.065), (0.0, 0.065)], 'Env_BrassDark', n=48, angle=30),
        K.prism('Star', K.star_pts(1.05, 0.44, 5, 90), 0.055, 0.10, 'Env_Brass', axis='z', bv=0.012),
    ]
    for k in range(16):
        a = math.radians(k * 22.5)
        r0, r1, w = 1.4, 3.45, 0.22 if k % 2 == 0 else 0.12
        tip = (math.cos(a) * r1, math.sin(a) * r1)
        b0 = (math.cos(a) * r0 - math.sin(a) * w, math.sin(a) * r0 + math.cos(a) * w)
        b1 = (math.cos(a) * r0 + math.sin(a) * w, math.sin(a) * r0 - math.cos(a) * w)
        P.append(K.prism(f'Ray{k}', [b0, tip, b1], 0.03, 0.06, 'Env_Cream' if k % 2 == 0 else 'Env_Brass', axis='z'))
    K.finish(P, 'Medallion', 'Env/Medallion.fbx', ao_dist=0.5)


def build_obelisk():
    P = [
        bx('Step1', -0.62, 0.62, -0.62, 0.62, 0.0, 0.25, 'Env_Cream', bv=0.03, seg=2),
        bx('Step2', -0.50, 0.50, -0.50, 0.50, 0.25, 0.62, 'Env_Cream', bv=0.03, seg=2),
        bx('Ring1', -0.40, 0.40, -0.40, 0.40, 0.62, 0.72, 'Env_Copper', bv=0.012),
    ]
    shaft = [(-0.33, -0.33), (0.33, -0.33), (0.33, 0.33), (-0.33, 0.33)]
    o = K.prism('Shaft', shaft, 0.72, 3.15, 'Env_TealDark', axis='z', bv=0.025, seg=2)
    for v in o.data.vertices:  # gentle taper
        t = (v.co.z - 0.72) / (3.15 - 0.72)
        v.co.x *= 1.0 - 0.2 * t
        v.co.y *= 1.0 - 0.2 * t
    P.append(o)
    for a in range(4):
        ca, sa = math.cos(math.radians(a * 90)), math.sin(math.radians(a * 90))
        p0 = (ca * 0.335, sa * 0.335, 1.0)
        p1 = (ca * 0.275, sa * 0.275, 2.85)
        P.append(C.tube(f'Neon{a}', [p0, p1], 0.025, 'Env_NeonAmber', n=6))
    P += [
        bx('Ring2', -0.31, 0.31, -0.31, 0.31, 2.95, 3.05, 'Env_Copper', bv=0.01),
        bx('Cap', -0.38, 0.38, -0.38, 0.38, 3.15, 3.33, 'Env_Cream', bv=0.02, seg=2),
        K.lathe('Cup', [(0.0, 3.33), (0.16, 3.33), (0.22, 3.42), (0.30, 3.50), (0.26, 3.52), (0.0, 3.45)], 'Env_Brass', n=20),
        C.sphere('Globe', 0.26, 'Env_Bulb', (0, 0, 3.74), u=16, v=10),
        C.torus('Cage', 0.27, 0.014, 'Env_Brass', (0, 0, 3.74), n=20, k=5),
        K.lathe('Finial', [(0.0, 3.96), (0.09, 3.97), (0.05, 4.05), (0.0, 4.22)], 'Env_Brass', n=12),
    ]
    for a in range(4):
        ang = a * 90 + 45
        P.append(C.torus(f'CageV{a}', 0.27, 0.012, 'Env_Brass', (0, 0, 3.74), rot=(90, 0, ang), n=20, k=5, arc=0.5))
    K.finish(P, 'SanctumObelisk', 'Env/SanctumObelisk.fbx', ao_dist=0.5, ground=0.0)


def build_vault_door():
    """Origin 0.1 m in front of the B5 north wall line (wall line = y +0.10). Fills x -4..4, z 0..4.5."""
    P = []
    W = 0.10  # wall line
    P.append(bx('Surround', -4, 4, W, W + 0.6, 0.0, 4.21, 'Env_TealDark', bv=0.01))
    P.append(K.molding('Coping', [(y + W, z + 4.5) for y, z in COPING], -4, 4, 'Env_Cream', bv=0.006))
    P.append(bx('Frieze', -4, 4, W - 0.04, W + 0.2, 3.68, 4.21, 'Env_Iron', bv=0.008))
    P.append(bx('Fillet', -4, 4, W - 0.085, W + 0.2, 3.62, 3.68, 'Env_Brass', bv=0.008))
    P.append(bx('Plinth', -4, 4, W - 0.08, W + 0.2, 0.0, 0.30, 'Env_MaroonDark', bv=0.02))
    # Side panels like the risers, with gold lamps
    for s in (-1, 1):
        xc = s * 3.2
        P.append(bx(f'SPanel{s}', xc - 0.62, xc + 0.62, W - 0.014, W + 0.1, 0.55, 3.35, 'Env_Maroon', bv=0))
        P += K.frame_rect(f'SBead{s}', xc, 1.95, 1.24, 2.80, 0.05, W - 0.085, W - 0.01, 'Env_Brass', bv=0.008)
        P += K.sconce(f'Sc{s}', (xc, W - 0.01, 2.55))
        for bxp in (-0.5, 0.5):
            P += K.bulb(f'FB{s}{bxp}', (xc + bxp, W - 0.04, 3.945), r=0.068, m_glow='Env_GlowGold')
    # Portal: stepped ivory square surround around the round door
    P.append(bx('Portal1', -2.55, 2.55, W - 0.16, W + 0.05, 0.0, 4.15, 'Env_Cream', bv=0.03, seg=2))
    P.append(bx('Portal2', -2.30, 2.30, W - 0.24, W - 0.10, 0.12, 4.05, 'Env_Iron', bv=0.02, seg=2))
    zc = 2.1
    # Door: heavy rings and stepped disc (lathe around the Y axis; profile z = distance toward -Y)
    # Depth kept shallow (wheel ~0.65 m proud of the wall line) so the door doesn't push into the sanctum floor
    ring = [(2.08, 0.0), (2.08, 0.14), (2.0, 0.20), (1.86, 0.21), (1.86, 0.0)]
    P.append(K.lathe('DoorRing', ring, 'Env_Brass', loc=(0, W - 0.22, zc), rot=(90, 0, 0), n=64, angle=30))
    disc = [(0.0, 0.25), (0.55, 0.25), (0.62, 0.23), (1.15, 0.23), (1.22, 0.19), (1.62, 0.19), (1.70, 0.15), (1.84, 0.13), (1.84, 0.0), (0.0, 0.0)]
    P.append(K.lathe('DoorDisc', disc, 'Env_Steel', loc=(0, W - 0.22, zc), rot=(90, 0, 0), n=64, angle=30))
    P.append(C.torus('DoorNeon', 2.14, 0.04, 'Env_NeonAmber', (0, W - 0.30, zc), rot=(90, 0, 0), n=64, k=6))
    P.append(C.torus('DiscBand', 1.40, 0.035, 'Env_Brass', (0, W - 0.22 - 0.20, zc), rot=(90, 0, 0), n=48, k=6))
    for k in range(16):  # locking bolts
        a = 2 * math.pi * k / 16
        ca, sa = math.cos(a), math.sin(a)
        P.append(C.cyl(f'Bolt{k}', 0.07, 0.10, 'Env_Chrome', (ca * 1.95, W - 0.22 - 0.20, zc + sa * 1.95), rot=(90, 0, 0), bv=0.012, n=12))
    for k in range(24):  # rivets on the disc
        a = 2 * math.pi * (k + 0.5) / 24
        P.append(C.sphere(f'Rv{k}', 0.035, 'Env_Brass', (math.cos(a) * 1.55, W - 0.22 - 0.20, zc + math.sin(a) * 1.55), u=6, v=4))
    # Hinges (right side)
    for hz in (1.0, 3.2):
        P.append(C.cyl(f'Hinge{hz}', 0.15, 0.62, 'Env_Steel', (2.18, W - 0.36, zc + (hz - 2.1)), bv=0.02, n=16))
        P.append(bx(f'HingeP{hz}', 1.55, 2.18, W - 0.48, W - 0.38, zc + hz - 2.1 - 0.16, zc + hz - 2.1 + 0.16, 'Env_Steel', bv=0.015))
    # Spoked wheel handle + emblem hub
    yh = W - 0.22 - 0.38
    P.append(C.torus('Wheel', 0.78, 0.055, 'Env_Brass', (0, yh, zc), rot=(90, 0, 0), n=40, k=8))
    for k in range(6):
        a = k * 60
        P.append(C.cyl(f'Spoke{k}', 0.035, 1.5, 'Env_Brass', (0, yh, zc), rot=(0, a, 0), bv=0, n=8))
        ca, sa = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90))
        P.append(C.sphere(f'Grip{k}', 0.07, 'Env_BrassDark', (ca * 0.78, yh, zc + sa * 0.78), u=10, v=6))
    P.append(C.cyl('Axle', 0.12, 0.16, 'Env_Steel', (0, W - 0.22 - 0.31, zc), rot=(90, 0, 0), bv=0.02, n=16))
    P += K.emblem('Hub', (0.0, yh - 0.02, zc), 0.36, 0.08)
    K.finish(P, 'VaultDoor', 'Env/VaultDoor.fbx', ao_dist=0.7, ground=0.0)


# =========================================================================================
PIECES = [('WallBay', build_wallbay), ('Header', build_header), ('GrandDome', build_dome),
          ('ClawGantry', build_gantry), ('CornerTower', build_corner), ('MegaMarquee', build_marquee)]
PIECES += [(f'Riser{l}', (lambda l=l: build_riser(l))) for l in range(6)]
PIECES += [(f'Floor{l}', (lambda l=l: build_floor(l))) for l in range(6)]
PIECES += [('Stair', build_stair),
           ('LobbyWall', lambda: build_lobby_wall('LobbyWall', 'plain')),
           ('LobbyWallPosterA', lambda: build_lobby_wall('LobbyWallPosterA', 'poster_a')),
           ('LobbyWallPosterB', lambda: build_lobby_wall('LobbyWallPosterB', 'poster_b')),
           ('LobbyWallBreaker', lambda: build_lobby_wall('LobbyWallBreaker', 'breaker')),
           ('LobbyArch', build_arch), ('FloorLobby', build_floor_lobby), ('LobbyCeil', build_lobby_ceil),
           ('Rail', build_rail), ('Medallion', build_medallion), ('SanctumObelisk', build_obelisk),
           ('VaultDoor', build_vault_door)]

C.write_palette()
for name, fn in PIECES:
    if want(name):
        C.reset()
        fn()

print('[env] triangle budget report:')
for k, v in K.TRI_LOG.items():
    print(f'[env]   {k:18s} {v:7d}')
print('Vault environment kit built.')
