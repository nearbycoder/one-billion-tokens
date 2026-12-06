"""Gameplay machines for 1 Billion Tokens — premium stylized enamel & brass remodel (v2 concepts).

  DepositMachine.fbx  art/concepts/v2_machine_deposit.png   TOKEN EXCHANGE cabinet, gear window, steel tray
  ArcadeKiosk.fbx     art/concepts/v2_machine_kiosk.png     UPGRADES shop cabinet, curved CRT, coin cup
  WallChute.fbx       art/concepts/v2_machine_chute.png     wall-mounted brass collection mouth
  PocketHopper.fbx    art/concepts/v2_machine_minihopper.png deployable mini-bank on four stubby legs
  SweeperBot.fbx      art/concepts/v2_machine_sweeper.png   hovering disc bot w/ CRT face & brush roller
  CargoLift.fbx       art/concepts/v2_machine_lift.png      open cage lift w/ hazard deck & call post
  Conveyor.fbx        4 m motorised belt segment
  JackpotPod.fbx      buried prize capsule

Lobby props (ArcadeCabRed/Pink, Pinball, Soda, Stool, TrophyCase) live in lobby_props.py.
Materials: shared palette names + Mach_* entries from pal_machines.py. Hard-surface kit: kit_machines.py.
Conventions: origin at floor centre (WallChute: wall-mount centre; SweeperBot: body centre), front = -Y.

Run: blender -b --factory-startup -P art/blender/machines.py [-- Name1 Name2 ...]"""
import os, sys, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import kit_machines as K


def reset():
    C.reset()
    K._TOKEN_CACHE.clear()


def join(parts, name):
    """Joins parts and makes the (single) UV map active for render + FBX."""
    o = C.join(parts, name)
    if o.data.uv_layers:
        o.data.uv_layers.active = o.data.uv_layers[0]
        o.data.uv_layers[0].active_render = True
    return o


def mirror_x(fn):
    """Calls fn(sign) for sign in (-1, +1) and concatenates the returned part lists."""
    out = []
    for s in (-1, 1):
        r = fn(s)
        out += r if isinstance(r, list) else [r]
    return out


def mound_pile(prefix, rng, n, c, radii, r_tok, tok_n=10, face=(0.0, -0.75, 0.6)):
    """Gold heap: flattened half-ellipsoid mound with tokens lying on (and tilted with) its surface."""
    cx, cy, cz = c
    a, b, h = radii
    parts = [C.sphere(f'{prefix}_Mound', 1.0, 'Mach_TokenGold', (cx, cy, cz), scale=(a, b, h), u=18, v=10)]
    for i in range(n):
        ang = rng.random() * 2 * math.pi
        rr = math.sqrt(rng.random()) * 0.92
        dx, dy = math.cos(ang) * rr * a, math.sin(ang) * rr * b
        q = max(0.0, 1.0 - (dx / a) ** 2 - (dy / b) ** 2)
        dz = h * math.sqrt(q)
        nrm = Vector((dx / a ** 2, dy / b ** 2, (dz / h ** 2) if dz > 1e-4 else 1.0)).normalized()
        nrm = (nrm * 0.6 + Vector(face) + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(-0.1, 0.2)))).normalized()
        e = nrm.to_track_quat('Z', 'Y').to_euler()
        o = K.token(f'{prefix}_{i}', r_tok, (0, 0, 0), (0, 0, rng.uniform(0, 360)), n=tok_n, both=False)
        o.data.transform(Matrix.Translation((cx + dx, cy + dy, cz + dz + r_tok * 0.06)) @ e.to_matrix().to_4x4())
        parts.append(o)
    return parts


def scatter_pile(rng, n, cx, cy, sx, sy, z0, height, tilt=38):
    """Deterministic heap of tokens: lower rings wide, upper rings narrow."""
    specs = []
    for i in range(n):
        f = i / max(1, n - 1)
        rr = math.sqrt(rng.random()) * (1.0 - 0.55 * f)
        a = rng.random() * 2 * math.pi
        x = cx + math.cos(a) * rr * sx
        y = cy + math.sin(a) * rr * sy
        z = z0 + height * (1.0 - rr) * (0.35 + 0.65 * f) + rng.uniform(0, 0.01)
        specs.append((x, y, z, rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 360)))
    return specs


# =========================================================================
# 1. DEPOSIT MACHINE — "TOKEN EXCHANGE"
#    Anchors (Blender): tray centre (0, -0.58, 1.32); counter display 0.95 x 0.18, front face y=-0.36, z=2.38
# =========================================================================
def build_deposit():
    P = []
    # ---- brass plinth (stepped, flared)
    P.append(K.prism('PlinthLow', K.rrect(1.76, 1.04, 0.08), 0.07, 'Mach_Brass', axis='z', loc=(0, 0.02, 0.035),
                     pts2=K.rrect(1.70, 0.98, 0.06), bv=0.018, seg=2))
    P.append(K.prism('PlinthTop', K.rrect(1.66, 0.94, 0.05), 0.06, 'Mach_BrassDark', axis='z', loc=(0, 0.02, 0.10),
                     bv=0.014, seg=2))
    # ---- maroon lower cabinet
    P.append(K.rbox('LowerCab', (1.56, 0.86, 1.06), 'Mach_Maroon', (0, 0.03, 0.65), bv=0.035, seg=3))
    yF = -0.40  # lower cabinet front face
    for s in (-1, 1):
        cx = s * 0.47
        P.append(K.ring_prism(f'PanelFrame{s}', K.rrect(0.50, 0.70, 0.07, seg=3), K.rrect(0.40, 0.60, 0.04, seg=3), 0.03, 'Mach_Maroon',
                              loc=(cx, yF - 0.012, 0.64), bv=0.009, seg=2))
        P.append(K.prism(f'PanelPlate{s}', K.rrect(0.41, 0.61, 0.04), 0.012, 'Mach_MaroonDark', loc=(cx, yF - 0.004, 0.64),
                         bv=0.004, seg=1))
        P += K.screws(f'PanelScrew{s}', [(cx + dx, yF - 0.027, 0.64 + dz) for dx in (-0.205, 0.205) for dz in (-0.305, 0.305)],
                      0.013)
    # centre fluted grille
    P.append(K.ring_prism('GrilleFrame', K.rrect(0.32, 0.66, 0.05), K.rrect(0.24, 0.58, 0.03), 0.034, 'Mach_Maroon',
                          loc=(0, yF - 0.014, 0.64), bv=0.009, seg=2))
    P.append(K.prism('GrilleBack', K.rrect(0.25, 0.59, 0.03), 0.01, 'Mach_MaroonDark', loc=(0, yF - 0.002, 0.64), bv=0.0))
    for i in range(7):
        P.append(K.capsule(f'Flute{i}', 0.0125, 0.52, 'Mach_Maroon', (-0.093 + i * 0.031, yF - 0.012, 0.64), n=8, k=2))
    # side louvres + side screws
    for s in (-1, 1):
        P += K.louvre(f'SideVent{s}', 0.42, 0.26, 5, (s * 0.78, 0.05, 0.80), facing='+x' if s > 0 else '-x',
                      m_frame='Mach_Brass', m_slat='Mach_MaroonDark', depth=0.03)
        P += K.screws(f'SideScrew{s}', [(s * 0.782, y, z) for y in (-0.33, 0.42) for z in (0.22, 1.10)], 0.012,
                      facing='+x' if s > 0 else '-x')
    # brass junction band
    P.append(K.rbox('Band', (1.62, 0.92, 0.06), 'Mach_Brass', (0, 0.03, 1.20), bv=0.02, seg=2))

    # ---- stainless receiving tray (centre 0, -0.58, 1.32) + chin + brackets
    zb, zt = 1.25, 1.39
    loops = []
    for (w, d, r, z) in ((0.98, 0.40, 0.05, zb), (1.06, 0.46, 0.07, zt), (1.00, 0.40, 0.045, zt), (0.94, 0.34, 0.03, zb + 0.022)):
        loops.append([(x, -0.58 + y, z) for x, y in K.rrect(w, d, r, seg=4)])
    P.append(K.loft('Tray', loops, 'Mach_Steel', bv=0.011, seg=2, angle=35))
    chin = K.fillet([(-0.40, 1.10), (-0.40, 1.25), (-0.74, 1.25), (-0.74, 1.225), (-0.56, 1.14)], [0, 0, 0.015, 0.04, 0.10], 4)
    P.append(K.prism('TrayChin', chin, 0.98, 'Mach_BrassDark', axis='x', bv=0.012, seg=2))
    for s in (-1, 1):
        P.append(K.rbox(f'TrayBracket{s}', (0.07, 0.34, 0.05), 'Mach_Brass', (s * 0.555, -0.58, 1.31), bv=0.015, seg=2))

    # ---- upper shell: teal lower shell (holds the tray) + cream upper shell, split on a diagonal seam,
    #      cream pinstripes on the teal, brass edge trims
    Y_FR = -0.44   # cheek front face
    low = K.fillet([(0.44, 1.23), (-0.40, 1.23), (-0.57, 1.23), (-0.57, 1.42), (-0.46, 1.64), (-0.44, 1.78), (-0.44, 1.88),
                    (0.44, 1.46)], [0, 0, 0.04, 0.06, 0.10, 0.06, 0, 0], 4)
    up = K.fillet([(0.44, 1.46), (-0.44, 1.88), (-0.44, 2.60), (0.44, 2.60)], [0, 0, 0.05, 0.05], 4)
    for s in (-1, 1):
        xc = s * 0.69
        fx = '+x' if s > 0 else '-x'
        P.append(K.prism(f'ShellLow{s}', low, 0.22, 'Mach_Teal', axis='x', loc=(xc, 0, 0), bv=0.02, seg=3))
        P.append(K.prism(f'ShellUp{s}', up, 0.22, 'Mach_Cream', axis='x', loc=(xc, 0, 0), bv=0.02, seg=3))
        xo = s * 0.802
        for k, off in enumerate((0.085, 0.15)):
            za, zb = 1.88 - off, 1.46 - off
            strip = [(0.425, zb), (-0.40, za + 0.002), (-0.40, za + 0.026), (0.425, zb + 0.024)]
            P.append(K.prism(f'StripeSide{s}{k}', strip, 0.012, 'Mach_Cream', axis='x', loc=(xo, 0, 0), bv=0.003, seg=1))
        xi, xo2 = s * 0.60, s * 0.785
        for k, off in enumerate((0.07, 0.125)):
            st = [(xi, 1.88 - off - 0.08), (xo2, 1.88 - off), (xo2, 1.88 - off + 0.022), (xi, 1.88 - off - 0.08 + 0.022)]
            if s < 0:
                st = st[::-1]
            P.append(K.prism(f'StripeFront{s}{k}', st, 0.012, 'Mach_Cream', axis='y', loc=(0, Y_FR - 0.003, 0), bv=0.003, seg=1))
        path = [(-0.575, 1.24), (-0.575, 1.42), (-0.462, 1.60), (-0.452, 1.78), (-0.452, 2.585)]
        for xe in (s * 0.792, s * 0.588):
            P.append(K.pipe(f'EdgeTrim{s}{xe}', [(xe, y, z) for y, z in path], 0.016, 'Mach_Brass', n=8, bend=0.08))
        P += K.screws(f'CheekScrew{s}', [(xo, y, z) for y, z in ((-0.36, 2.52), (0.38, 2.52), (0.38, 1.62), (-0.30, 2.06),
                                                                   (0.38, 1.30), (-0.46, 1.30))], 0.012, facing=fx)
        # framed side panel on the lower cabinet
        P.append(K.ring_prism(f'SideFrame{s}', K.rrect(0.66, 0.78, 0.07, seg=3), K.rrect(0.56, 0.68, 0.045, seg=3), 0.026, 'Mach_Maroon',
                              axis='x', loc=(s * 0.792, 0.05, 0.64), bv=0.008, seg=1))

    # ---- window bay interior
    P.append(K.rbox('BayBack', (1.16, 0.06, 0.92), 'Mach_Interior', (0, 0.23, 1.80), bv=0.01, seg=1))
    P.append(K.rbox('BayFloor', (1.16, 0.66, 0.05), 'Mach_Interior', (0, -0.07, 1.385), bv=0.01, seg=1))
    for s in (-1, 1):
        P.append(K.rbox(f'BaySide{s}', (0.02, 0.62, 0.86), 'Mach_Interior', (s * 0.568, -0.06, 1.80), bv=0.005, seg=1))
    P.append(K.rbox('BackShell', (1.20, 0.25, 0.92), 'Mach_Cream', (0, 0.335, 1.80), bv=0.02, seg=2))
    P.append(K.rbox('BayLamp', (0.96, 0.035, 0.022), 'Mach_LampWarm', (0, -0.20, 2.205), bv=0.006, seg=1))
    # gears (brass, copper, gold-brass)
    P += K.spoked_gear('GearA', 0.25, 18, 0.05, 'Mach_Brass', (-0.17, 0.15, 1.87), (90, 0, 0), spokes=5)
    P += K.spoked_gear('GearB', 0.16, 12, 0.045, 'Mach_BrassDark', (0.145, 0.09, 1.69), (90, 0, 8), spokes=4)
    P += K.spoked_gear('GearC', 0.11, 10, 0.04, 'Mach_Copper', (0.12, 0.17, 2.05), (90, 0, 4), spokes=4)
    # copper pipes w/ brass couplings (left)
    for i, x in enumerate((-0.50, -0.43)):
        P.append(K.pipe(f'Pipe{i}', [(x, 0.06 - i * 0.05, 1.40), (x, 0.06 - i * 0.05, 2.12), (x, 0.21, 2.12)], 0.022, 'Mach_Copper',
                        n=10, bend=0.06))
        for z in (1.62, 1.98):
            P.append(K.cyl(f'PipeClamp{i}{z}', 0.03, 0.035, 'Mach_Brass', (x, 0.06 - i * 0.05, z), n=12, bv=0.006))
    # spiral token ramp + red beacon (right)
    cx, cy = 0.34, -0.08
    P.append(K.cyl('RampCol', 0.032, 0.74, 'Mach_SteelDark', (cx, cy, 1.78), n=12, bv=0.006))
    hel = []
    turns, z0, z1, R = 1.6, 2.05, 1.47, 0.115
    steps = 44
    for i in range(steps + 1):
        a = -math.pi * 0.5 + 2 * math.pi * turns * i / steps
        hel.append((cx + R * math.cos(a), cy + R * math.sin(a), z0 + (z1 - z0) * i / steps))
    prof = [(-0.05, -0.008), (0.05, -0.008), (0.05, 0.035), (0.036, 0.035), (0.036, 0.006), (-0.05, 0.006)]
    P.append(K.sweep('Ramp', hel, prof, 'Mach_Brass', smooth_angle=35))
    for i, fr in enumerate((0.10, 0.30, 0.50, 0.70, 0.90)):
        a = -math.pi * 0.5 + 2 * math.pi * turns * fr
        z = z0 + (z1 - z0) * fr
        P.append(K.token(f'RampTok{i}', 0.042, (cx + R * math.cos(a), cy + R * math.sin(a), z + 0.02),
                         (8, -14, math.degrees(a)), n=14, both=False))
    P.append(K.cyl('BeaconBase', 0.05, 0.03, 'Mach_Brass', (cx, cy, 2.155), n=14, bv=0.008))
    P.append(K.capsule('Beacon', 0.04, 0.09, 'Mach_LampRed', (cx, cy, 2.17), n=12))
    # heap of tokens on the bay floor
    rng = random.Random(7)
    P += mound_pile('BayTok', rng, 24, (-0.10, -0.12, 1.40), (0.36, 0.17, 0.11), 0.066)

    # ---- window frame + curved glass (tilted 7 deg, top leaning back)
    P.append(K.ring_prism('WinFrame', K.rrect(1.16, 0.88, 0.10, seg=5), K.rrect(1.04, 0.78, 0.07, seg=5), 0.05, 'Mach_Brass',
                          loc=(0, -0.345, 1.80), rot=(-7, 0, 0), bv=0.012, seg=2))
    P.append(K.curved_quad('WinGlass', 1.06, 0.80, 'Glass', (0, -0.312, 1.80), (-7, 0, 0), bulge=0.035, nx=8, nz=6))

    # ---- counter housing: cream header, brass riveted bezel, dark recessed display (front face y = -0.36)
    P.append(K.rbox('Header', (1.18, 0.815, 0.40), 'Mach_Cream', (0, 0.0525, 2.40), bv=0.02, seg=2))
    P.append(K.rbox('Display', (0.99, 0.05, 0.21), 'Mach_Display', (0, -0.335, 2.38), bv=0.004, seg=1))
    P.append(K.ring_prism('CounterBezel', K.rrect(1.14, 0.31, 0.05), K.rrect(0.97, 0.20, 0.02), 0.065, 'Mach_Brass',
                          loc=(0, -0.3875, 2.38), bv=0.01, seg=2))
    rv = [(x, -0.423, z) for x in [(-0.51 + i * 0.102) for i in range(11)] for z in (2.38 - 0.128, 2.38 + 0.128)]
    rv += [(x, -0.423, 2.38) for x in (-0.545, 0.545)]
    P += K.screws('CounterRivet', rv, 0.011, n=6)
    for s in (-1, 1):
        P += K.neon_tube(f'CyanLamp{s}', 0.024, 0.17, (s * 0.69, -0.447, 2.38), 'Mach_LampCyan')

    # ---- marquee lightbox
    P.append(K.rbox('MarqBody', (1.66, 0.92, 0.46), 'Mach_Cream', (0, 0.0, 2.83), bv=0.035, seg=3))
    P.append(K.ring_prism('MarqFrame', K.rrect(1.58, 0.44, 0.10, seg=5), K.rrect(1.42, 0.34, 0.06, seg=5), 0.05, 'Mach_Brass',
                          loc=(0, -0.475, 2.83), bv=0.012, seg=2))
    P.append(C.uv_quad_front('MarqFace', 1.44, 0.36, 'Mach_MarqExchange', (0, -0.468, 2.83)))
    P += K.screws('MarqScrew', [(x, -0.502, z) for x in (-0.74, 0.74) for z in (2.70, 2.96)], 0.012)

    # ---- teal crown w/ red neon bars & brass deco fins
    crown = K.fillet([(-0.46, 3.06), (0.46, 3.06), (0.46, 3.15), (0.36, 3.22), (-0.30, 3.22), (-0.46, 3.15)],
                     [0, 0, 0.03, 0.05, 0.05, 0.03], 4)
    P.append(K.prism('Crown', crown, 1.58, 'Mach_Teal', axis='x', bv=0.02, seg=2))
    for s in (-1, 1):
        P += K.neon_tube(f'RedBar{s}', 0.02, 0.30, (s * 0.46, -0.462, 3.11), 'Mach_LampRed', axis='x', frame_pad=0.018)
    for i, (x, h) in enumerate(((-0.12, 0.13), (-0.06, 0.19), (0.0, 0.25), (0.06, 0.19), (0.12, 0.13))):
        P.append(K.rbox(f'DecoFin{i}', (0.042, 0.26, h), 'Mach_Brass', (x, -0.33, 3.08 + h * 0.5), bv=0.017, seg=2))

    # ---- a few tokens resting in the tray
    P += K.token_pile('TrayTok', [(-0.33, -0.63, 1.29, 4, -6, 20), (-0.25, -0.55, 1.29, -5, 3, 70), (-0.30, -0.56, 1.31, 18, 8, 140),
                                  (0.30, -0.62, 1.29, -3, 5, 200), (0.37, -0.53, 1.30, 12, -14, 250)], 0.055, n=16)
    return join(P, 'DepositMachine')


# =========================================================================
# 2. ARCADE KIOSK — "UPGRADES" shop cabinet (KioskScreen.png CRT, MarqueeUpgrades.png marquee)
# =========================================================================
def build_kiosk():
    P = []
    XS = 0.565          # side panel centre |x|
    TS = 0.07           # side panel thickness
    XO = XS + TS / 2    # outer side face |x|
    side = [(-0.50, 0.10), (-0.50, 0.86), (-0.62, 0.92), (-0.62, 1.02), (-0.40, 1.10), (-0.35, 1.14), (-0.27, 1.80),
            (-0.37, 1.87), (-0.39, 2.22), (0.40, 2.13), (0.40, 0.10)]
    rad = [0.02, 0.03, 0.03, 0.04, 0.05, 0.03, 0.03, 0.04, 0.07, 0.05, 0.02]
    prof = K.fillet(side, rad, 4)
    # split the side silhouette on a diagonal seam: maroon below, teal above (two solids, same outline)
    seam = lambda y: 0.70 + (y + 0.50) * (0.42 / 0.90)

    def clip(poly, below):
        out = []
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            fa, fb = a[1] - seam(a[0]), b[1] - seam(b[0])
            ina, inb = (fa <= 0) if below else (fa >= 0), (fb <= 0) if below else (fb >= 0)
            if ina:
                out.append(a)
            if ina != inb:
                t = fa / (fa - fb)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out
    low_pts, up_pts = clip(prof, True), clip(prof, False)
    for s in (-1, 1):
        fx = '+x' if s > 0 else '-x'
        P.append(K.prism(f'SideLow{s}', low_pts, TS, 'Mach_Maroon', axis='x', loc=(s * XS, 0, 0), bv=0.018, seg=2))
        P.append(K.prism(f'SideUp{s}', up_pts, TS, 'Mach_Teal', axis='x', loc=(s * XS, 0, 0), bv=0.018, seg=2))
        # cream band over the seam (side face + front edge)
        band = [(-0.49, seam(-0.49) - 0.035), (0.39, seam(0.39) - 0.035), (0.39, seam(0.39) + 0.035), (-0.49, seam(-0.49) + 0.035)]
        P.append(K.prism(f'BandSide{s}', band, 0.012, 'Mach_Cream', axis='x', loc=(s * (XO + 0.002), 0, 0), bv=0.004, seg=1))
        bf = [(s * (XS - TS / 2 + 0.004), 0.665), (s * (XO - 0.004), 0.665), (s * (XO - 0.004), 0.735), (s * (XS - TS / 2 + 0.004), 0.735)]
        if s < 0:
            bf = bf[::-1]
        P.append(K.prism(f'BandFront{s}', bf, 0.012, 'Mach_Cream', axis='y', loc=(0, -0.503, 0), bv=0.004, seg=1))
        # copper T-molding along the front profile
        edge = [(y, z) for (y, z) in side[:9]]
        P.append(K.pipe(f'TMold{s}', [(s * XO, y - 0.004, z) for y, z in edge], 0.018, 'Mach_Copper', n=8, bend=0.05))
        # porthole: brass flange + ring, glowing cyan glass, cross bars, screws
        pc = (s * (XO + 0.004), -0.02, 1.62)
        rot = (0, 90, 0)
        P.append(K.cyl(f'PortFlange{s}', 0.165, 0.02, 'Mach_Brass', pc, rot, n=24, bv=0.006))
        P.append(C.torus(f'PortRing{s}', 0.13, 0.026, 'Mach_Brass', (pc[0] + s * 0.018, pc[1], pc[2]), rot=(0, 90, 0), n=24, k=8))
        P.append(K.cyl(f'PortGlass{s}', 0.118, 0.02, 'Mach_LampCyan', (pc[0] + s * 0.006, pc[1], pc[2]), rot, n=20, bv=0.004))
        for a in (0, 90):
            P.append(K.rbox(f'PortBar{s}{a}', (0.016, 0.24, 0.022), 'Mach_Brass', (pc[0] + s * 0.02, pc[1], pc[2]), (a, 0, 0),
                            bv=0.006, seg=1))
        P += K.screws(f'PortScrew{s}', [(pc[0] + s * 0.01, pc[1] + 0.148 * math.cos(a), pc[2] + 0.148 * math.sin(a))
                                        for a in [math.radians(30 + 60 * i) for i in range(6)]], 0.011, facing=fx)
        # copper pipe with brass couplings running down the side into a flange
        px = s * (XO + 0.04)
        P.append(K.pipe(f'SidePipe{s}', [(s * XO, 0.12, 1.40), (px, 0.12, 1.40), (px, 0.12, 0.52), (px, 0.30, 0.52), (s * XO, 0.30, 0.52)],
                        0.026, 'Mach_Copper', n=10, bend=0.06))
        for z in (1.18, 0.80):
            P.append(K.cyl(f'PipeCoup{s}{z}', 0.036, 0.05, 'Mach_Brass', (px, 0.12, z), n=12, bv=0.008))
        for y, z in ((0.12, 1.40), (0.30, 0.52)):
            P.append(K.cyl(f'PipeFlange{s}{z}', 0.05, 0.016, 'Mach_Brass', (s * (XO + 0.008), y, z), (0, 90, 0), n=12, bv=0.005))
        # cyan neon bars at the top front corner + vent low on the side
        for k, z in enumerate((2.06, 2.00)):
            P += K.neon_tube(f'TopNeon{s}{k}', 0.014, 0.16, (s * XO, -0.22, z), 'Mach_LampCyan', axis='x', frame_pad=0.014,
                             facing=fx, depth=0.02)
        P += K.louvre(f'Vent{s}', 0.30, 0.17, 4, (s * XO, 0.22, 0.30), facing=fx, m_frame='Mach_MaroonDark', m_slat='Mach_Rubber',
                      depth=0.025)
        P += K.screws(f'SideScrew{s}', [(s * (XO + 0.002), y, z) for y, z in ((-0.44, 0.18), (0.34, 0.18), (0.34, 2.06), (0.34, 1.10))],
                      0.012, facing=fx)

    # inner body between the side panels
    WI = 2 * (XS - TS / 2) + 0.004
    body = K.fillet([(-0.30, 0.12), (-0.30, 0.84), (-0.47, 0.84), (-0.47, 0.90), (-0.34, 1.10), (-0.25, 1.84), (0.38, 1.84), (0.38, 0.12)],
                    [0, 0, 0, 0.02, 0.03, 0.02, 0, 0], 3)
    P.append(K.prism('Body', body, WI, 'Mach_Teal', axis='x', bv=0.012, seg=2))
    # lower front panel with the coin-cup opening (frame around a hole)
    P.append(K.ring_prism('FrontPanel', K.rrect(WI, 0.70, 0.01, seg=3, cy=0.49 - 0.52), K.rrect(0.33, 0.21, 0.03, seg=3), 0.04,
                          'Mach_Teal', loc=(0, -0.45, 0.52), bv=0.008, seg=1))
    top = K.fillet([(-0.24, 1.82), (0.39, 1.82), (0.39, 2.11), (-0.24, 2.19)], [0, 0, 0.03, 0.04], 3)
    P.append(K.prism('TopCap', top, 2 * (XS - TS / 2) + 0.004, 'Mach_TealDark', axis='x', bv=0.012, seg=2))
    # maroon base band w/ screws + brass feet
    P.append(K.rbox('BaseBand', (1.24, 0.98, 0.12), 'Mach_Maroon', (0, -0.05, 0.14), bv=0.025, seg=2))
    P += K.screws('BaseScrew', [(x, -0.543, 0.14) for x in (-0.52, -0.26, 0.0, 0.26, 0.52)], 0.012)
    for x in (-0.46, 0.46):
        for y in (-0.42, 0.30):
            P.append(K.cyl(f'Foot{x}{y}', 0.075, 0.09, 'Mach_Brass', (x, y, 0.045), n=18, bv=0.015))

    # ---- lower front: cream pillars w/ pink neon + glowing brass coin cup w/ tokens
    zc = 0.52
    for s in (-1, 1):
        P.append(K.rbox(f'Pillar{s}', (0.17, 0.06, 0.56), 'Mach_Cream', (s * 0.36, -0.49, zc), bv=0.02, seg=2))
        for k in (-1, 1):
            P.append(K.capsule(f'PinkNeon{s}{k}', 0.016, 0.34, 'Mach_LampPink', (s * 0.36 + k * 0.032, -0.523, zc), n=8))
        P.append(K.rbox(f'PinkBack{s}', (0.11, 0.01, 0.40), 'Mach_Rubber', (s * 0.36, -0.521, zc), bv=0.004, seg=1))
    P.append(K.ring_prism('CupFrame', K.rrect(0.44, 0.32, 0.06), K.rrect(0.33, 0.21, 0.03), 0.05, 'Mach_Cream',
                          loc=(0, -0.50, zc), bv=0.01, seg=2))
    P.append(K.ring_prism('CupBrass', K.rrect(0.35, 0.23, 0.035), K.rrect(0.31, 0.19, 0.025), 0.07, 'Mach_Brass',
                          loc=(0, -0.495, zc), bv=0.006, seg=1))
    cup = []
    for (w, h, y) in ((0.33, 0.21, -0.44), (0.29, 0.17, -0.29)):
        cup.append([(x, y, zc + z) for x, z in K.rrect(w, h, 0.025, seg=3)])
    P.append(K.loft('CupWell', cup[:2], 'Mach_LampWarm', cap_first=False, cap_last=True))
    P += K.token_pile('CupTok', [(-0.06, -0.40, zc - 0.075, 70, 0, 10), (0.05, -0.41, zc - 0.07, 64, 12, -8),
                                 (0.0, -0.36, zc - 0.04, 40, -6, 0), (-0.09, -0.35, zc - 0.07, 12, 8, 30)], 0.06, n=14)
    P += K.screws('CupScrew', [(x, -0.528, zc + z) for x in (-0.19, 0.19) for z in (-0.13, 0.13)], 0.011)

    # ---- control deck: cream slab, teal inset top, joystick + three big buttons
    deck = K.fillet([(-0.34, 0.86), (-0.62, 0.90), (-0.64, 0.96), (-0.62, 1.03), (-0.36, 1.115), (-0.30, 1.10)], [0, 0.03, 0.03, 0.03, 0.02, 0], 3)
    P.append(K.prism('Deck', deck, 1.20, 'Mach_Cream', axis='x', bv=0.02, seg=3))
    ang = math.degrees(math.atan2(1.115 - 1.03, -0.36 + 0.62))   # deck top slope
    dmid = ((-0.62 - 0.36) / 2, (1.03 + 1.115) / 2)
    P.append(K.rbox('DeckInset', (1.02, 0.20, 0.012), 'Mach_Teal', (0, dmid[0] + 0.005, dmid[1] + 0.006), (ang, 0, 0), bv=0.004, seg=1))
    slope = lambda y: 1.03 + (y + 0.62) * math.tan(math.radians(ang)) + 0.012
    jx, jy = -0.32, -0.50
    P += [K.cyl('JoyPlate', 0.07, 0.012, 'Mach_Brass', (jx, jy, slope(jy)), (ang, 0, 0), n=18, bv=0.004),
          C.torus('JoyRing', 0.055, 0.012, 'Mach_Brass', (jx, jy, slope(jy) + 0.01), rot=(ang, 0, 0), n=18, k=6),
          K.cyl('JoyBoot', 0.028, 0.03, 'Mach_Rubber', (jx, jy, slope(jy) + 0.02), (ang, 0, 0), n=12, bv=0.006),
          K.cyl('JoyShaft', 0.011, 0.15, 'Mach_Brass', (jx, jy, slope(jy) + 0.09), n=10, bv=0.003),
          C.sphere('JoyBall', 0.05, 'Mach_BtnRed', (jx, jy, slope(jy) + 0.18), u=16, v=10)]
    P += K.screws('JoyScrew', [(jx + 0.055 * math.cos(a), jy + 0.055 * math.sin(a), slope(jy + 0.055 * math.sin(a)) + 0.008)
                               for a in [math.radians(45 + 90 * i) for i in range(4)]], 0.007, facing='+z', n=6)
    for i, (x, mcap) in enumerate(((-0.02, 'Mach_BtnYellow'), (0.16, 'Mach_BtnCyan'), (0.34, 'Mach_BtnRed'))):
        P += K.arcade_button(f'Btn{i}', 0.055, (x, -0.49, slope(-0.49)), mcap, rot=(ang, 0, 0))
    P += K.screws('DeckScrew', [(x, -0.64, 0.96) for x in (-0.54, 0.54)], 0.012)

    # ---- CRT: thick cream bezel, copper lip, curved KioskScreen glass (UV 0..1, 4:3)
    tilt = -math.degrees(math.atan2(0.08, 0.66))
    sc = (0, -0.335, 1.47)
    P.append(K.ring_prism('CrtBezel', K.rrect(1.02, 0.80, 0.11, seg=5), K.rrect(0.84, 0.64, 0.08, seg=5), 0.09, 'Mach_Cream',
                          loc=sc, rot=(tilt, 0, 0), bv=0.022, seg=3))
    P.append(K.ring_prism('CrtLip', K.rrect(0.85, 0.65, 0.08, seg=5), K.rrect(0.80, 0.60, 0.065, seg=5), 0.05, 'Mach_Copper',
                          loc=(sc[0], sc[1] + 0.03, sc[2]), rot=(tilt, 0, 0), bv=0.006, seg=1))
    P.append(K.rbox('CrtBack', (0.84, 0.06, 0.64), 'Mach_Display', (sc[0], sc[1] + 0.06, sc[2]), (tilt, 0, 0), bv=0.01, seg=1))
    P.append(K.curved_quad('CrtScreen', 0.80, 0.60, 'Mach_KioskScreen', (sc[0], sc[1] + 0.03, sc[2]), (tilt, 0, 0), bulge=0.03, nx=10, nz=8))
    P += K.screws('CrtScrew', [(x, sc[1] - 0.05, z) for x in (-0.47, 0.47) for z in (1.14, 1.80)], 0.013)

    # ---- marquee: copper sign frame w/ chamfered ends, MarqueeUpgrades face, tilted forward
    mc, mt = (0, -0.37, 2.02), 8
    P.append(K.rbox('MarqBox', (1.14, 0.22, 0.30), 'Mach_TealDark', (0, -0.215, 2.03), (mt, 0, 0), bv=0.025, seg=2))
    outer = K.fillet([(0.64, -0.12), (0.64, 0.12), (0.57, 0.19), (-0.57, 0.19), (-0.64, 0.12), (-0.64, -0.12), (-0.57, -0.19), (0.57, -0.19)],
                     0.02, 2)
    inner = K.fillet([(0.55, -0.105), (0.55, 0.105), (0.53, 0.13), (-0.53, 0.13), (-0.55, 0.105), (-0.55, -0.105), (-0.53, -0.13), (0.53, -0.13)],
                     0.01, 2)
    P.append(K.ring_prism('MarqFrame', outer, inner, 0.06, 'Mach_Copper', loc=mc, rot=(mt, 0, 0), bv=0.01, seg=2))
    P.append(K.prism('MarqBack', inner, 0.02, 'Mach_Cream', loc=(mc[0], mc[1] + 0.03, mc[2]), rot=(mt, 0, 0), bv=0.0))
    P.append(C.uv_quad_front('MarqFace', 1.04, 0.26, 'Mach_MarqUpgrades', (0, 0, 0)))
    K.place(P[-1], (mc[0], mc[1] + 0.018, mc[2]), (mt, 0, 0))
    P += K.screws('MarqScrew', [(x, mc[1] - 0.035, mc[2] + z) for x in (-0.60, 0.60) for z in (-0.06, 0.06)], 0.012)
    return join(P, 'ArcadeKiosk')


# =========================================================================
# 3. WALL CHUTE — origin = wall-mount centre; backing plate fills y 0..+0.14 (wall side), mouth faces -Y
# =========================================================================
def build_chute():
    P = []

    def plate(sh, tab_w, tab_top, bottom):
        return [(sh[0], bottom), (sh[0], sh[1]), (tab_w, sh[1]), (tab_w, tab_top), (-tab_w, tab_top), (-tab_w, sh[1]),
                (-sh[0], sh[1]), (-sh[0], bottom)]
    layers = [  # (outline, radius, depth, y-centre, material)
        (plate((0.68, 0.68), 0.27, 0.88, -0.72), 0.10, 0.09, 0.095, 'Mach_Cream'),
        (plate((0.63, 0.63), 0.22, 0.83, -0.67), 0.08, 0.04, 0.035, 'Mach_Maroon'),
        (plate((0.58, 0.58), 0.17, 0.78, -0.62), 0.06, 0.03, 0.005, 'Mach_Teal'),
    ]
    for i, (pts, r, d, yc, m) in enumerate(layers):
        P.append(K.prism(f'Plate{i}', K.fillet(pts, r, 4), d, m, axis='y', loc=(0, yc, 0), bv=0.016 if i == 0 else 0.01, seg=2))
    P += K.screws('PlateScrew', [(x, -0.012, z) for x in (-0.50, 0.50) for z in (-0.54, 0.50)], 0.026, n=10)
    P += K.screws('BandScrew', [(x, 0.012, z) for x in (-0.605, 0.605) for z in (-0.40, 0.0, 0.36)] +
                  [(x, 0.012, -0.645) for x in (-0.3, 0.0, 0.3)], 0.012)

    # brass mouth: flared, rolled rim, tilted up/forward (rim centre ~ (0, -0.43, 0.37))
    rim_c = (0.0, -0.43, 0.37)
    slope = (0.0, -0.82, -0.26)
    o_bot = [(x, -0.27 + y, -0.02) for x, y in K.rrect(0.72, 0.46, 0.06)]
    o_top = K.slanted_loop(1.00, 0.86, 0.10, rim_c, slope)
    i_top = K.slanted_loop(0.94, 0.80, 0.075, (rim_c[0], rim_c[1], rim_c[2] - 0.004), slope)
    i_bot = [(x, -0.27 + y, 0.03) for x, y in K.rrect(0.64, 0.38, 0.03)]
    P.append(K.loft('Mouth', [o_bot, o_top, i_top, i_bot], 'Mach_Brass', bv=0.012, seg=2, angle=35))
    P.append(C.tube('MouthRim', o_top, 0.024, 'Mach_Brass', n=8, closed=True))
    P += K.screws('MouthScrew', [o_top[i] for i in (2, 7, 12, 17)], 0.016)
    rng = random.Random(3)
    P += K.token_pile('MouthTok', scatter_pile(rng, 11, 0.0, -0.36, 0.26, 0.20, 0.10, 0.16, tilt=26), 0.075, n=14)
    P += K.token_pile('LipTok', [(-0.16, -0.62, 0.21, -18, 8, 30), (0.02, -0.66, 0.23, -22, -4, 110), (0.19, -0.60, 0.22, -14, 12, 200),
                                 (-0.05, -0.55, 0.25, -10, 6, 60)], 0.075, n=14)

    # maroon wedge body under the mouth (slanted front), teal base band w/ cyan lamps + copper grille,
    # cream braces on the slanted front corners, cream pinstripes
    body = K.fillet([(0.0, -0.44), (-0.54, -0.44), (-0.82, 0.20), (-0.50, -0.03), (0.0, -0.03)], [0, 0.05, 0.03, 0.02, 0], 4)
    P.append(K.prism('Body', body, 0.80, 'Mach_Maroon', axis='x', bv=0.035, seg=3))
    P.append(K.rbox('Base', (0.86, 0.64, 0.12), 'Mach_Teal', (0, -0.30, -0.48), bv=0.03, seg=2))
    fd = Vector((0, -0.28, 0.64)).normalized()          # slanted front face direction (bottom -> top)
    fn = Vector((0, -fd.z, fd.y))                         # its outward normal (front/down)
    f0 = Vector((0, -0.54, -0.44))
    on_face = lambda x, t, off: tuple(Vector((x, 0, 0)) + f0 + fd * t + fn * off)
    for s in (-1, 1):
        P.append(K.capsule(f'CyanLamp{s}', 0.018, 0.13, 'Mach_LampCyan', (s * 0.25, -0.625, -0.48), (0, 90, 0), n=8))
        P.append(K.rbox(f'CyanBack{s}', (0.16, 0.01, 0.05), 'Mach_Rubber', (s * 0.25, -0.618, -0.48), bv=0.004, seg=1))
        P.append(K.bar(f'Brace{s}', on_face(s * 0.335, 0.06, 0.016), on_face(s * 0.36, 0.60, 0.016), 0.075, 0.03, 'Mach_Cream',
                       up=tuple(fn), bv=0.012))
        P += K.screws(f'BraceScrew{s}', [on_face(s * 0.337, 0.11, 0.032), on_face(s * 0.358, 0.55, 0.032)], 0.016, facing='-y')
        for k, t in enumerate((0.16, 0.21)):
            P.append(K.bar(f'PinFront{s}{k}', on_face(s * 0.05, t, 0.004), on_face(s * 0.28, t, 0.004), 0.018, 0.008, 'Mach_Cream',
                           up=tuple(fn), bv=0.003, seg=1))
            P.append(K.rbox(f'PinSide{s}{k}', (0.006, 0.40, 0.018), 'Mach_Cream', (s * 0.402, -0.25, -0.33 + k * 0.045), bv=0.003, seg=1))
    P.append(K.ring_prism('GrilleFrame', K.rrect(0.26, 0.15, 0.05), K.rrect(0.20, 0.09, 0.025), 0.05, 'Mach_Copper',
                          loc=(0, -0.63, -0.46), bv=0.008, seg=2))
    for i in range(3):
        P.append(K.capsule(f'GrilleBar{i}', 0.016, 0.12, 'Mach_Copper', (-0.06 + i * 0.06, -0.64, -0.46), n=8, k=2))

    # steel elbow pipe from a bolted wall flange into the body's left flank
    P.append(K.pipe('Elbow', [(-0.53, 0.0, -0.06), (-0.53, -0.26, -0.06), (-0.38, -0.26, -0.06)], 0.075, 'Mach_Steel', n=14, bend=0.13, seg=7))
    for i, t in enumerate((0.25, 0.55)):
        a = math.radians(90 * t)
        P.append(C.torus(f'ElbowRib{i}', 0.078, 0.008, 'Mach_SteelDark', (-0.53 + 0.13 * (1 - math.cos(a)), -0.13 - 0.13 * math.sin(a), -0.06),
                         rot=(90, 0, 90 * t), n=14, k=5))
    P.append(K.cyl('WallFlange', 0.13, 0.035, 'Mach_Brass', (-0.53, -0.012, -0.06), (90, 0, 0), n=20, bv=0.008))
    P += K.screws('WallFlangeBolt', [(-0.53 + 0.10 * math.cos(a), -0.03, -0.06 + 0.10 * math.sin(a))
                                     for a in [math.radians(60 * i) for i in range(6)]], 0.013, n=6)
    P.append(K.cyl('BodyFlange', 0.10, 0.03, 'Mach_Brass', (-0.40, -0.26, -0.06), (0, 90, 0), n=18, bv=0.008))
    P += K.screws('BodyFlangeBolt', [(-0.416, -0.26 + 0.078 * math.cos(a), -0.06 + 0.078 * math.sin(a))
                                     for a in [math.radians(60 * i + 30) for i in range(6)]], 0.011, facing='-x', n=6)

    # hazard plate above the mouth + caged amber lamp on the top tab
    hz = K.rbox('Hazard', (0.70, 0.024, 0.12), 'Mach_Hazard', bv=0.008, seg=1)
    K.uv_box(hz, tile=1.6)
    P.append(K.place(hz, (0, -0.016, 0.535)))
    P.append(K.ring_prism('HazardFrame', K.rrect(0.76, 0.18, 0.03), K.rrect(0.70, 0.12, 0.012), 0.02, 'Mach_Rubber',
                          loc=(0, -0.012, 0.535), bv=0.005, seg=1))
    P.append(K.rbox('LampShelf', (0.28, 0.17, 0.035), 'Mach_Brass', (0, -0.08, 0.625), bv=0.01, seg=2))
    P += K.caged_lamp('Lamp', 0.10, (0, -0.095, 0.642), 'Mach_LampAmber', 'Mach_Brass')
    return join(P, 'WallChute')


# =========================================================================
# 4. POCKET HOPPER — deployable mini-bank (origin floor centre; DepositStation tray = origin + 1.05 up)
# =========================================================================
def build_hopper():
    P = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.215, sy * 0.175
            P.append(K.rbox(f'Foot{sx}{sy}', (0.16, 0.14, 0.035), 'Mach_Brass', (x + sx * 0.012, y + sy * 0.01, 0.0175), bv=0.012, seg=2))
            P.append(K.prism(f'Leg{sx}{sy}', K.rrect(0.11, 0.10, 0.03), 0.13, 'Mach_Cream', axis='z', loc=(x, y, 0.10),
                             pts2=K.rrect(0.085, 0.075, 0.022), bv=0.012, seg=2))
            P.append(K.screw(f'FootScrew{sx}{sy}', 0.011, 'Mach_BrassDark', (x + sx * 0.05, y + sy * 0.03, 0.035), '+z', n=6))
    P.append(K.rbox('Band', (0.64, 0.56, 0.075), 'Mach_Maroon', (0, 0, 0.195), bv=0.025, seg=2))
    P += K.screws('BandScrew', [(x, -0.282, 0.195) for x in (-0.24, -0.08, 0.08, 0.24)], 0.011)
    P += K.screws('BandScrewR', [(0.322, y, 0.195) for y in (-0.17, 0.0, 0.17)], 0.011, facing='+x')
    P += K.screws('BandScrewL', [(-0.322, y, 0.195) for y in (-0.17, 0.0, 0.17)], 0.011, facing='-x')
    P.append(K.rbox('Body', (0.58, 0.50, 0.37), 'Mach_Teal', (0, 0, 0.405), bv=0.06, seg=3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(K.rbox(f'CornerCap{sx}{sy}', (0.12, 0.12, 0.075), 'Mach_Brass', (sx * 0.245, sy * 0.205, 0.565), bv=0.035, seg=3))
    # collar + flared brass funnel with straps
    P.append(K.cyl('CollarMaroon', 0.175, 0.045, 'Mach_Maroon', (0, 0, 0.612), n=28, bv=0.01))
    P.append(K.cyl('CollarCream', 0.158, 0.05, 'Mach_Cream', (0, 0, 0.655), n=28, bv=0.01))
    for k in range(8):
        P.append(K.place(K.screw(f'CollarScrew{k}', 0.011, 'Mach_Brass', (0.178, 0, 0.612), '+x', n=6), (0, 0, 0), (0, 0, 22.5 + 45 * k)))
    prof = [(0.0, 0.692), (0.10, 0.692), (0.335, 0.885), (0.348, 0.893), (0.372, 0.896), (0.382, 0.884), (0.36, 0.868),
            (0.145, 0.672), (0.14, 0.64)]
    P.append(K.lathe('Funnel', prof, 'Mach_Brass', n=36, smooth_angle=42))
    P.append(C.torus('FunnelRim', 0.364, 0.016, 'Mach_Brass', (0, 0, 0.893), n=36, k=8))
    P.append(K.cyl('FunnelThroat', 0.10, 0.008, 'Mach_Interior', (0, 0, 0.694), n=20, bv=0.0))
    for i in range(4):
        a = math.radians(45 + 90 * i)
        d = Vector((math.cos(a), math.sin(a), 0))
        p0 = d * 0.16 + Vector((0, 0, 0.686))
        p1 = d * 0.355 + Vector((0, 0, 0.864))
        nrm = Vector((d.x * 0.196, d.y * 0.196, -0.215)).normalized()   # outward normal of the cone
        P.append(K.bar(f'Strap{i}', tuple(p0 + nrm * 0.007), tuple(p1 + nrm * 0.007), 0.045, 0.012, 'Mach_BrassDark', up=tuple(nrm), bv=0.004, seg=1))
        for j, pp in enumerate((p0 + (p1 - p0) * 0.12, p0 + (p1 - p0) * 0.88)):
            sc = K.screw(f'StrapScrew{i}{j}', 0.010, 'Mach_Brass', (0, 0, 0), '+z', n=6)
            sc.data.transform(Matrix.Translation(pp + nrm * 0.013) @ nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4())
            P.append(sc)
    # front: half-dial gauge between two pink neon tubes
    gz = 0.445
    arc_o = [(0.135 * math.cos(math.radians(a)), 0.135 * math.sin(math.radians(a))) for a in range(0, 181, 15)] + [(-0.135, -0.045), (0.135, -0.045)]
    arc_i = [(0.108 * math.cos(math.radians(a)), 0.108 * math.sin(math.radians(a))) for a in range(0, 181, 15)] + [(-0.108, -0.022), (0.108, -0.022)]
    P.append(K.ring_prism('GaugeBezel', K.fillet(arc_o, 0.012, 1), K.fillet(arc_i, 0.008, 1), 0.035, 'Mach_Brass', loc=(0, -0.262, gz - 0.03),
                          bv=0.007, seg=2))
    P.append(K.prism('GaugeFace', K.fillet(arc_i, 0.008, 1), 0.012, 'Mach_GaugeFace', loc=(0, -0.252, gz - 0.03), bv=0.0))
    for k, a in enumerate((25, 57, 90, 123, 155)):
        r0 = 0.083
        P.append(K.rbox(f'Tick{k}', (0.006, 0.006, 0.022), 'Mach_Rubber', (r0 * math.cos(math.radians(a)), -0.259, gz - 0.03 + r0 * math.sin(math.radians(a))),
                        (0, 90 - a, 0), bv=0.0))
    P.append(K.rbox('Needle', (0.008, 0.006, 0.085), 'Mach_Maroon', (0.03, -0.262, gz - 0.03 + 0.033), (0, 42, 0), bv=0.0))
    P.append(K.cyl('NeedleHub', 0.016, 0.014, 'Mach_Brass', (0, -0.264, gz - 0.03), (90, 0, 0), n=12, bv=0.004))
    for sx in (-1, 1):
        P += K.neon_tube(f'Neon{sx}', 0.017, 0.12, (sx * 0.20, -0.25, gz), 'Mach_LampPink', m_frame='Mach_Brass', frame_pad=0.016, depth=0.025)
    # coin chute (cream U-channel) w/ frame and tokens sliding out
    P.append(K.ring_prism('ChuteFrame', K.rrect(0.27, 0.17, 0.04), K.rrect(0.20, 0.10, 0.02), 0.03, 'Mach_Cream', loc=(0, -0.262, 0.31), bv=0.008, seg=2))
    P.append(K.prism('ChuteHole', K.rrect(0.205, 0.105, 0.02), 0.01, 'Mach_Interior', loc=(0, -0.252, 0.31), bv=0.0))
    path = [(0, -0.24, 0.27), (0, -0.33, 0.215), (0, -0.43, 0.165)]
    uprof = [(-0.11, -0.014), (0.11, -0.014), (0.11, 0.07), (0.092, 0.07), (0.092, 0.0), (-0.092, 0.0), (-0.092, 0.07), (-0.11, 0.07)]
    P.append(K.sweep('Chute', path, uprof, 'Mach_Cream', smooth_angle=35))
    P += K.token_pile('ChuteTok', [(0.0, -0.39, 0.205, 58, 0, 0), (0.0, -0.33, 0.235, 52, 0, 0), (0.01, -0.28, 0.27, 60, 0, 12)], 0.062, n=16, both=True)
    # crank (+X) and vent (-X)
    P.append(K.cyl('CrankFlange', 0.085, 0.025, 'Mach_Maroon', (0.302, 0.0, 0.40), (0, 90, 0), n=20, bv=0.007))
    P.append(K.cyl('CrankHub', 0.04, 0.05, 'Mach_Brass', (0.33, 0.0, 0.40), (0, 90, 0), n=14, bv=0.008))
    P.append(K.bar('CrankArm', (0.355, 0.0, 0.40), (0.365, -0.07, 0.27), 0.035, 0.03, 'Mach_Brass', up=(1, 0, 0), bv=0.01))
    P.append(K.capsule('CrankGrip', 0.026, 0.11, 'Mach_Maroon', (0.41, -0.07, 0.27), (0, 90, 0), n=12))
    P += K.louvre('Vent', 0.22, 0.19, 5, (-0.29, 0.02, 0.40), facing='-x', m_frame='Mach_Cream', m_slat='Mach_Cream', depth=0.03)
    # copper pipe over the top-left shoulder
    P.append(K.pipe('Pipe', [(-0.10, 0.10, 0.60), (-0.23, 0.10, 0.60), (-0.305, 0.10, 0.52), (-0.305, 0.10, 0.30)], 0.017, 'Mach_Copper', n=8, bend=0.05))
    for z in (0.52, 0.34):
        P.append(K.cyl(f'PipeClip{z}', 0.026, 0.03, 'Mach_Brass', (-0.305, 0.10, z), n=10, bv=0.005))
    return join(P, 'PocketHopper')


# =========================================================================
# 5. SWEEPER BOT — hovering disc (origin = body centre), CRT face w/ cyan pixel eyes, brush roller, thrusters
# =========================================================================
def build_sweeper():
    P = []
    N = 24
    P.append(K.lathe('HullLow', [(0.0, -0.21), (0.30, -0.21), (0.40, -0.15), (0.445, -0.08)], 'Mach_Teal', n=N, smooth_angle=50))
    P.append(K.lathe('Bumper', [(0.44, -0.10), (0.49, -0.095), (0.505, -0.06), (0.505, -0.01), (0.49, 0.025), (0.44, 0.03)], 'Mach_Brass',
                     n=N + 4, smooth_angle=50))
    P.append(K.cyl('Band', 0.432, 0.15, 'Mach_Maroon', (0, 0, 0.105), n=N, bv=0.012))
    P.append(K.lathe('Dome', [(0.433, 0.178), (0.425, 0.22), (0.37, 0.29), (0.24, 0.335), (0.0, 0.345)], 'Mach_Teal', n=N, smooth_angle=60))
    P.append(C.torus('DomeRing', 0.25, 0.018, 'Mach_Cream', (0, 0, 0.327), n=N, k=6))
    P.append(K.cyl('BeaconBase', 0.085, 0.04, 'Mach_Brass', (0, 0, 0.35), n=18, bv=0.01))
    P.append(K.lathe('Beacon', [(0.062, 0.36), (0.062, 0.395), (0.057, 0.425), (0.044, 0.447), (0.024, 0.461), (0.0, 0.466)], 'Mach_LampRed',
                     n=16, smooth_angle=70))
    P.append(C.torus('BeaconBand', 0.063, 0.006, 'Mach_Brass', (0, 0, 0.395), n=16, k=4))
    for i in range(10):
        a = 360.0 * i / 10 + 18
        sc = K.screw(f'BumpRivet{i}', 0.016, 'Mach_BrassDark', (0.505, 0, -0.035), '+x', n=6)
        K.place(sc, (0, 0, 0), (0, 0, a))
        P.append(sc)
    # CRT face
    P.append(K.ring_prism('FaceBezel', K.rrect(0.50, 0.30, 0.09, seg=4), K.rrect(0.40, 0.22, 0.06, seg=4), 0.15, 'Mach_Cream',
                          loc=(0, -0.43, 0.13), bv=0.018, seg=2))
    P.append(K.rbox('FaceBack', (0.41, 0.03, 0.23), 'Mach_Display', (0, -0.44, 0.13), bv=0.01, seg=1))
    P.append(K.curved_quad('Screen', 0.40, 0.22, 'Mach_Display', (0, -0.458, 0.13), bulge=0.012, nx=6, nz=4))
    px = 0.021
    eye = [(-2, -1), (-2, 0), (-1, 1), (0, 1.35), (1, 1), (2, 0), (2, -1)]
    for s in (-1, 1):
        for k, (gx, gz) in enumerate(eye):
            P.append(K.rbox(f'Eye{s}{k}', (px * 0.92, 0.008, px * 0.92), 'Mach_LampCyan', (s * 0.085 + gx * px, -0.471, 0.12 + gz * px), bv=0.0))
    # red lamp bars + brass grilles on the band flanks
    for s in (-1, 1):
        for k, z in enumerate((0.07, 0.105, 0.14)):
            cap = K.capsule(f'RedBar{s}{k}', 0.011, 0.09, 'Mach_LampRed', (0, 0, 0), (90, 0, 0), n=6, k=2)
            K.place(cap, (0.433, 0, z), (0, 0, 0))
            K.place(cap, (0, 0, 0), (0, 0, -90 + s * 52))
            P.append(cap)
        for o in K.louvre(f'Grille{s}', 0.18, 0.11, 3, (0, 0, 0), facing='-y', m_frame='Mach_Brass', m_slat='Mach_Brass', depth=0.02, seg=1):
            K.place(o, (0, -0.43, 0.105), (0, 0, 0))
            K.place(o, (0, 0, 0), (0, 0, s * 100))
            P.append(o)
    # brush roller (helical maroon/cream stripes) on maroon arms, cream scoop
    rl = 0.46
    ring = [(0.068 * math.cos(2 * math.pi * i / 14), 0.068 * math.sin(2 * math.pi * i / 14)) for i in range(14)]
    roller = K.sweep('Roller', [(-rl / 2 + rl * i / 10, -0.37, -0.29) for i in range(11)], ring, 'Mach_Maroon', up=(0, 0, 1), smooth_angle=60)
    roller.data.materials.append(C.mat('Mach_Cream'))
    for f in roller.data.polygons:
        c = f.center
        if len(f.vertices) == 4:
            ang = math.atan2(c.z + 0.29, c.y + 0.37)
            f.material_index = int(math.floor(ang / (2 * math.pi) * 3 + (c.x + rl) * 6.5)) % 2
    P.append(roller)
    for s in (-1, 1):
        P.append(K.cyl(f'RollerCap{s}', 0.05, 0.03, 'Mach_Brass', (s * (rl * 0.5 + 0.015), -0.37, -0.29), (0, 90, 0), n=10, bv=0.006, seg=1))
        P.append(K.bar(f'Arm{s}', (s * 0.27, -0.10, -0.17), (s * 0.27, -0.37, -0.29), 0.06, 0.05, 'Mach_Maroon', up=(1, 0, 0), bv=0.015))
        P.append(K.cyl(f'ArmPivot{s}', 0.04, 0.07, 'Mach_Brass', (s * 0.27, -0.37, -0.29), (0, 90, 0), n=10, bv=0.008, seg=1))
    scoop = K.fillet([(-0.33, -0.36), (-0.36, -0.385), (-0.60, -0.385), (-0.62, -0.365), (-0.46, -0.345), (-0.40, -0.335)], [0, 0.01, 0.01, 0.01, 0.02, 0], 2)
    P.append(K.prism('Scoop', scoop, 0.54, 'Mach_Cream', axis='x', bv=0.008, seg=2))
    for i, x in enumerate((-0.15, 0.0, 0.15)):
        P.append(K.rbox(f'ScoopRib{i}', (0.02, 0.18, 0.016), 'Mach_Cream', (x, -0.52, -0.353), (-5, 0, 0), bv=0.006, seg=1))
    for s in (-1, 1):
        P.append(K.rbox(f'ScoopCheek{s}', (0.02, 0.18, 0.09), 'Mach_Cream', (s * 0.27, -0.47, -0.34), bv=0.008, seg=1))
    # twin thrusters
    for s in (-1, 1):
        P.append(K.cyl(f'Thruster{s}', 0.075, 0.09, 'Mach_Brass', (s * 0.24, 0.13, -0.235), n=14, bv=0.012, seg=1))
        P.append(K.cyl(f'ThrusterRing{s}', 0.068, 0.02, 'Mach_SteelDark', (s * 0.24, 0.13, -0.285), n=14, bv=0.0))
        P.append(K.cyl(f'ThrustGlow{s}', 0.054, 0.012, 'Mach_LampCyan', (s * 0.24, 0.13, -0.296), n=14, bv=0.0))
    return join(P, 'SweeperBot')


# =========================================================================
# 6. CARGO LIFT — open cage lift (origin floor centre, loading opening at -Y, deck top z 0.20)
# =========================================================================
def build_lift():
    P = []
    H = 1.10
    P.append(K.rbox('Under', (2.28, 2.28, 0.10), 'Mach_SteelDark', (0, 0, 0.09), bv=0.02, seg=1))
    P.append(K.rbox('Deck', (2.24, 2.24, 0.06), 'Mach_Tread', (0, 0, 0.17), bv=0.01, seg=1))
    for nm, size, loc in (('HzF', (2.44, 0.12, 0.16), (0, -1.16, 0.13)), ('HzB', (2.44, 0.12, 0.16), (0, 1.16, 0.13)),
                          ('HzL', (0.12, 2.20, 0.16), (-1.16, 0, 0.13)), ('HzR', (0.12, 2.20, 0.16), (1.16, 0, 0.13))):
        o = K.rbox(nm, size, 'Mach_Hazard', bv=0.02, seg=2)
        K.uv_box(o, tile=1.0)
        P.append(K.place(o, loc))
    P += K.screws('DeckScrew', [(x, y, 0.20) for x in (-1.04, 1.04) for y in (-1.04, 0.0, 1.04)] +
                  [(x, y, 0.20) for x in (-0.35, 0.35) for y in (-1.04, 1.04)], 0.016, facing='+z', n=6)
    # posts: teal w/ maroon foot + cap blocks, brass foot pads, cream name plates on the front pair
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.12, sy * 1.12
            P.append(K.rbox(f'FootPad{sx}{sy}', (0.34, 0.34, 0.05), 'Mach_Brass', (x, y, 0.025), bv=0.015, seg=2))
            P.append(K.rbox(f'PostBase{sx}{sy}', (0.24, 0.24, 0.20), 'Mach_Maroon', (x, y, 0.15), bv=0.03, seg=2))
            P.append(K.rbox(f'Post{sx}{sy}', (0.16, 0.16, 2.40), 'Mach_Teal', (x, y, 1.40), bv=0.025, seg=2))
            P.append(K.rbox(f'PostCap{sx}{sy}', (0.24, 0.24, 0.14), 'Mach_Cream', (x, y, 2.68), bv=0.03, seg=2))
            P.append(K.rbox(f'PostCapTop{sx}{sy}', (0.20, 0.20, 0.08), 'Mach_Maroon', (x, y, 2.79), bv=0.025, seg=2))
            P += K.screws(f'PadBolt{sx}{sy}', [(x + dx, y + dy, 0.05) for dx in (-0.13, 0.13) for dy in (-0.13, 0.13)], 0.018, 'Mach_BrassDark',
                          facing='+z', n=6)
        P.append(K.rbox(f'NamePlate{sx}', (0.11, 0.02, 0.62), 'Mach_Cream', (sx * 1.12, -1.205, 1.62), bv=0.008, seg=2))
        P += K.screws(f'PlateScrew{sx}', [(sx * 1.12, -1.218, z) for z in (1.36, 1.88)], 0.013)
    # top frame: front header w/ star emblem + red bars, side & back beams, hanging cage lamps
    P.append(K.rbox('Header', (2.40, 0.26, 0.32), 'Mach_Teal', (0, -1.12, 2.62), bv=0.035, seg=2))
    P.append(K.rbox('BeamB', (2.40, 0.18, 0.22), 'Mach_Teal', (0, 1.12, 2.62), bv=0.03, seg=2))
    for sx in (-1, 1):
        P.append(K.rbox(f'BeamS{sx}', (0.18, 2.20, 0.22), 'Mach_Teal', (sx * 1.12, 0, 2.62), bv=0.03, seg=2))
        P += K.neon_tube(f'RedBar{sx}', 0.022, 0.42, (sx * 0.62, -1.25, 2.62), 'Mach_LampRed', axis='x', frame_pad=0.02, depth=0.025)
        P += K.caged_lamp(f'CageLamp{sx}', 0.075, (sx * 0.55, -1.02, 2.455), 'Mach_LampWarm', 'Mach_Brass', down=True)
    P.append(K.prism('Emblem', K.fillet([(0.26, -0.13), (0.26, 0.13), (-0.26, 0.13), (-0.26, -0.13)], 0.05, 3), 0.05, 'Mach_Maroon',
                     loc=(0, -1.27, 2.62), bv=0.012, seg=2))
    P.append(C.torus('EmblemRing', 0.105, 0.014, 'Mach_Brass', (0, -1.30, 2.62), rot=(90, 0, 0), n=24, k=6))
    P.append(K.cyl('EmblemDisc', 0.095, 0.02, 'Mach_BrassDark', (0, -1.298, 2.62), (90, 0, 0), n=24, bv=0.004))
    P.append(K.star_relief('EmblemStar', 0.082, 0.034, 0.03, 'Mach_Brass', (0, -1.307, 2.62), (90, 0, 0)))
    P += K.screws('EmblemScrew', [(x, -1.297, z) for x in (-0.22, 0.22) for z in (2.53, 2.71)], 0.012)
    # winch drum with coiled cable on top
    P.append(K.cyl('Drum', 0.13, 0.80, 'Mach_SteelDark', (0, 0.35, 2.92), (0, 90, 0), n=18, bv=0.01))
    for i in range(9):
        P.append(C.torus(f'Coil{i}', 0.135, 0.016, 'Mach_SteelDark', (-0.32 + i * 0.08, 0.35, 2.92), rot=(0, 90, 0), n=16, k=5))
    for sx in (-1, 1):
        P.append(K.cyl(f'DrumFlange{sx}', 0.19, 0.045, 'Mach_Brass', (sx * 0.42, 0.35, 2.92), (0, 90, 0), n=22, bv=0.01))
        P.append(K.rbox(f'DrumBlock{sx}', (0.10, 0.30, 0.20), 'Mach_Maroon', (sx * 0.52, 0.35, 2.84), bv=0.025, seg=2))
        P.append(K.cyl(f'Cable{sx}', 0.011, 2.50, 'Mach_SteelDark', (sx * 0.22, 0.95, 1.53), n=6, bv=0.0))
    P.append(K.rbox('DrumBeam', (2.30, 0.20, 0.10), 'Mach_Teal', (0, 0.35, 2.74), bv=0.025, seg=2))
    # back + upper side X-bracing
    for nm, a, b in (('BrB1', (-1.08, 1.14, 0.40), (1.08, 1.14, 2.45)), ('BrB2', (1.08, 1.14, 0.40), (-1.08, 1.14, 2.45))):
        P.append(K.bar(nm, a, b, 0.07, 0.05, 'Mach_Teal', up=(0, -1, 0), bv=0.015))
    for sx in (-1, 1):
        for nm, a, b in ((f'BrS1{sx}', (sx * 1.14, -1.08, 1.30), (sx * 1.14, 1.08, 2.45)), (f'BrS2{sx}', (sx * 1.14, 1.08, 1.30), (sx * 1.14, -1.08, 2.45))):
            P.append(K.bar(nm, a, b, 0.06, 0.045, 'Mach_Teal', up=(sx, 0, 0), bv=0.012))
        P.append(K.rbox(f'BrSH{sx}', (0.06, 2.10, 0.07), 'Mach_Teal', (sx * 1.14, 0, 1.30), bv=0.015, seg=2))
    P.append(K.rbox('BrBH', (2.10, 0.06, 0.07), 'Mach_Teal', (0, 1.14, 1.42), bv=0.015, seg=2))
    # brass waist rails (opening at the front), kick plates
    zt, zm = 1.08, 0.66
    top = [(-0.60, -1.02, 0.20), (-0.60, -1.02, zt), (-1.02, -1.02, zt), (-1.02, 1.02, zt), (1.02, 1.02, zt), (1.02, -1.02, zt), (0.60, -1.02, zt),
           (0.60, -1.02, 0.20)]
    P.append(K.pipe('RailTop', top, 0.028, 'Mach_Brass', n=10, bend=0.12, seg=4))
    mid = [(-0.60, -1.02, zm), (-1.02, -1.02, zm), (-1.02, 1.02, zm), (1.02, 1.02, zm), (1.02, -1.02, zm), (0.60, -1.02, zm)]
    P.append(K.pipe('RailMid', mid, 0.022, 'Mach_Brass', n=8, bend=0.12, seg=4))
    for i, (x, y) in enumerate(((-1.02, 0.0), (1.02, 0.0), (0.0, 1.02), (-1.02, -1.02), (1.02, -1.02), (-1.02, 1.02), (1.02, 1.02))):
        P.append(K.cyl(f'RailPost{i}', 0.022, zt - 0.20, 'Mach_Brass', (x, y, 0.20 + (zt - 0.20) * 0.5), n=8, bv=0.0))
        P.append(K.cyl(f'RailFoot{i}', 0.04, 0.03, 'Mach_BrassDark', (x, y, 0.215), n=10, bv=0.006))
    for i, (x, y) in enumerate(((-0.60, -1.02), (0.60, -1.02))):
        P.append(K.cyl(f'RailFootF{i}', 0.04, 0.03, 'Mach_BrassDark', (x, y, 0.215), n=10, bv=0.006))
    for nm, size, loc in (('KickL', (0.03, 1.96, 0.24), (-1.035, 0, 0.33)), ('KickR', (0.03, 1.96, 0.24), (1.035, 0, 0.33)),
                          ('KickB', (1.96, 0.03, 0.24), (0, 1.035, 0.33)), ('KickFL', (0.38, 0.03, 0.24), (-0.81, -1.035, 0.33)),
                          ('KickFR', (0.38, 0.03, 0.24), (0.81, -1.035, 0.33))):
        P.append(K.rbox(nm, size, 'Mach_Maroon', loc, bv=0.01, seg=2))
    # call post with the big red button (front-right, outside the cage)
    cx, cy = 1.00, -1.38
    P.append(K.rbox('CallBase', (0.24, 0.24, 0.12), 'Mach_Maroon', (cx, cy, 0.06), bv=0.025, seg=2))
    P.append(K.rbox('CallPost', (0.16, 0.16, 0.98), 'Mach_Teal', (cx, cy, 0.61), bv=0.025, seg=2))
    P.append(K.rbox('CallHead', (0.26, 0.24, 0.09), 'Mach_Cream', (cx, cy - 0.02, 1.13), (-24, 0, 0), bv=0.025, seg=2))
    P.append(K.cyl('CallBezel', 0.072, 0.03, 'Mach_Brass', (cx, cy - 0.035, 1.17), (-24, 0, 0), n=20, bv=0.008))
    P.append(K.lathe('CallButton', [(0.055, 0.0), (0.055, 0.03), (0.045, 0.05), (0.0, 0.058)], 'Mach_LampRed', (cx, cy - 0.04, 1.18), (-24, 0, 0),
                     n=18, smooth_angle=60))
    for k, dx in enumerate((-0.04, 0.04)):
        P.append(K.pipe(f'Conduit{k}', [(cx + dx, cy + 0.085, 1.05), (cx + dx, cy + 0.085, 0.14)], 0.016, 'Mach_Copper', n=8))
    return join(P, 'CargoLift')


# =========================================================================
# 7. CONVEYOR — 4 m belt segment (origin floor centre, belt along X, top of belt z 0.32)
# =========================================================================
def build_conveyor():
    P = []
    L = 4.0
    P.append(K.prism('Belt', K.rrect(L - 0.04, 0.12, 0.059, seg=5), 1.06, 'Mach_Rubber', axis='y', loc=(0, 0, 0.26), bv=0.006, seg=1))
    P.append(K.rbox('Pan', (L - 0.2, 1.0, 0.04), 'Mach_SteelDark', (0, 0, 0.18), bv=0.01, seg=1))
    for s in (-1, 1):
        P.append(K.rbox(f'Frame{s}', (L, 0.10, 0.24), 'Mach_Teal', (0, s * 0.60, 0.29), bv=0.035, seg=2))
        P.append(K.rbox(f'Lamp{s}', (L - 0.30, 0.012, 0.028), 'Mach_LampAmber', (0, s * 0.656, 0.33), bv=0.004, seg=1))
        P.append(K.rbox(f'Pin{s}', (L - 0.30, 0.008, 0.018), 'Mach_Cream', (0, s * 0.654, 0.265), bv=0.003, seg=1))
        for x in (-1.92, 1.92):
            P.append(K.cyl(f'RollerCap{s}{x}', 0.075, 0.03, 'Mach_Brass', (x, s * 0.665, 0.27), (90, 0, 0), n=14, bv=0.008))
            P.append(K.screw(f'RollerHub{s}{x}', 0.02, 'Mach_BrassDark', (x, s * 0.68, 0.27), '+y' if s > 0 else '-y', n=6))
        P += K.screws(f'FrameScrew{s}', [(x, s * 0.652, 0.37) for x in (-1.3, -0.65, 0.0, 0.65, 1.3)], 0.011,
                      facing='+y' if s > 0 else '-y', n=6)
        for x in (-1.6, 0.0, 1.6):
            P.append(K.rbox(f'Leg{s}{x}', (0.08, 0.08, 0.18), 'Mach_SteelDark', (x, s * 0.60, 0.09 + 0.02), bv=0.012, seg=1))
            P.append(K.rbox(f'LegFoot{s}{x}', (0.15, 0.15, 0.03), 'Mach_Brass', (x, s * 0.60, 0.015), bv=0.008, seg=1))
    for i in range(8):
        x0 = -1.80 + i * 0.50
        for s in (-1, 1):
            P.append(K.bar(f'Cleat{i}{s}', (x0, s * 0.44, 0.325), (x0 + 0.16, 0.0, 0.325), 0.05, 0.022, 'Mach_SteelDark', bv=0.008, seg=1))
    return join(P, 'Conveyor')


# =========================================================================
# 8. JACKPOT POD — buried prize capsule (origin floor centre, 0.94 x 0.66 x 0.78)
# =========================================================================
def build_pod():
    P = []
    P.append(K.rbox('Plinth', (0.94, 0.66, 0.05), 'Mach_Brass', (0, 0, 0.025), bv=0.015, seg=2))
    P.append(K.rbox('Chest', (0.88, 0.60, 0.37), 'Mach_Maroon', (0, 0, 0.235), bv=0.035, seg=3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(K.rbox(f'Corner{sx}{sy}', (0.085, 0.085, 0.37), 'Mach_Brass', (sx * 0.418, sy * 0.278, 0.235), bv=0.025, seg=2))
        P.append(C.torus(f'Handle{sx}', 0.07, 0.014, 'Mach_Brass', (sx * 0.452, 0, 0.26), rot=(90, 0, 90), n=12, k=6, arc=0.5))
        P += K.screws(f'HandleScrew{sx}', [(sx * 0.442, y, 0.26) for y in (-0.085, 0.085)], 0.012, facing='+x' if sx > 0 else '-x', n=6)
    P.append(K.rbox('Seam', (0.86, 0.58, 0.022), 'Mach_LampPink', (0, 0, 0.428), bv=0.006, seg=1))
    arch = [(-0.30 * math.cos(math.radians(a)), 0.44 + 0.33 * math.sin(math.radians(a))) for a in range(0, 181, 12)]
    P.append(K.prism('Lid', arch, 0.88, 'Mach_Teal', axis='x', bv=0.03, seg=2, angle=30))
    for sx in (-1, 1):
        path = [(sx * 0.27, -0.312 * math.cos(math.radians(a)), 0.44 + 0.342 * math.sin(math.radians(a))) for a in range(0, 181, 12)]
        P.append(K.sweep(f'Strap{sx}', path, [(-0.012, -0.04), (0.006, -0.04), (0.006, 0.04), (-0.012, 0.04)], 'Mach_Brass', up=(1, 0, 0),
                         smooth_angle=35))
        P.append(K.rbox(f'LidEnd{sx}', (0.02, 0.60, 0.04), 'Mach_Brass', (sx * 0.44, 0, 0.455), bv=0.008, seg=1))
    # glowing gold star medallion on the lid front + brass hasp & padlock
    a = math.radians(30)
    my, mz = -0.30 * math.cos(a) - 0.01, 0.44 + 0.33 * math.sin(a)
    tilt = 90 - 32
    P.append(K.cyl('Medal', 0.12, 0.03, 'Mach_Brass', (0, my, mz), (tilt, 0, 0), n=24, bv=0.008))
    P.append(K.star_relief('MedalStar', 0.095, 0.04, 0.03, 'Mach_LampGold', (0, 0, 0), (0, 0, 0)))
    K.place(P[-1], (0, 0, 0.014), (0, 0, 0))
    K.place(P[-1], (0, my, mz), (tilt, 0, 0))
    P.append(K.rbox('Hasp', (0.12, 0.025, 0.15), 'Mach_Brass', (0, -0.31, 0.39), bv=0.01, seg=2))
    P.append(K.rbox('Lock', (0.10, 0.05, 0.09), 'Mach_LampGold', (0, -0.33, 0.32), bv=0.02, seg=2))
    P.append(C.torus('Shackle', 0.035, 0.009, 'Mach_Brass', (0, -0.33, 0.365), rot=(90, 0, 0), n=12, k=5, arc=0.5))
    P += K.screws('ChestScrew', [(x, -0.302, z) for x in (-0.30, -0.15, 0.15, 0.30) for z in (0.12,)], 0.012, n=6)
    return join(P, 'JackpotPod')


# =========================================================================
# Registry: (name, builder, fbx path, export kwargs)
# =========================================================================
MACHINES = [
    ('DepositMachine', build_deposit, 'Machines/DepositMachine.fbx', dict(ao_dist=0.5, ground=0)),
    ('ArcadeKiosk', build_kiosk, 'Machines/ArcadeKiosk.fbx', dict(ao_dist=0.5, ground=0)),
    ('WallChute', build_chute, 'Machines/WallChute.fbx', dict(ao_dist=0.45)),
    ('PocketHopper', build_hopper, 'Machines/PocketHopper.fbx', dict(ao_dist=0.35, ground=0)),
    ('SweeperBot', build_sweeper, 'Machines/SweeperBot.fbx', dict(ao_dist=0.35)),
    ('CargoLift', build_lift, 'Machines/CargoLift.fbx', dict(ao_dist=0.5, ground=0)),
    ('Conveyor', build_conveyor, 'Machines/Conveyor.fbx', dict(ao_dist=0.4, ground=0)),
    ('JackpotPod', build_pod, 'Machines/JackpotPod.fbx', dict(ao_dist=0.35, ground=0)),
]


def main(names=None):
    C.write_palette()
    for name, fn, rel, kw in MACHINES:
        if names and name not in names:
            continue
        reset()
        o = fn()
        print(f'{name}: {K.tris(o)} tris, {len(o.data.materials)} materials')
        C.export(o, rel, **kw)
    print('Machines exported.')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    main(argv or None)
