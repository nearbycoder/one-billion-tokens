"""Coin-Pusher Colossus hero pieces + Service Deck kit (prefix CabH_, exported to game/Assets/Art/Models/Env/).

Heroes (all face Unity local +Z = Blender -Y; the game places the front-wall pieces with yaw 180):
  CabH_BonusWheelFrame  pivot = wheel hub. Ring housing + marquee bulbs, flapper, struts to x +-9 and the
                        16 x 1.8 m counter-sign face (centre (0, 6.6), flat at local z +0.35).
  CabH_BonusWheelDisc   pivot = hub, spins about local Z. 11.6 m, front face z +0.2, WheelFace.png UVs 0..1.
  CabH_DropChute        pivot = top centre (ceiling). Mouth centre at local (0, -7.2, +1.2), opening +Z.
  CabH_PayoutSlot       pivot = bottom centre on the front wall's inner face. 11 x 2 m slot, recess to z -3.
Service Deck (1:1 replacements of the vault.py lobby kit — same footprints, pivots and spacing):
  CabH_SvcWall / SvcWallA / SvcWallB / SvcWallBreaker   4 m wide (x -2..2), 8.5 m tall, wall line y = 0.
  CabH_SvcFloor 2 x 2 m, top at 0.   CabH_SvcCeil 4 x 4 m at the ceiling plane.
  CabH_SvcHatch pillars at x +-7.2, top <= 8.15, footprint y -0.40..0.60.   CabH_SvcRail 2 m module.

Front space (x, u, f) used below = (right, up, Unity +Z); Blender = (x, -f, u) — see kit_cabhero.F.

Run:  blender -b --factory-startup -P art/blender/cabinet_heroes.py              (all pieces)
      blender -b --factory-startup -P art/blender/cabinet_heroes.py -- Svc Drop   (name prefixes, no CabH_)"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import common as C
import kit_env as K
import kit_cabhero as H
from kit_env import bx
from kit_cabhero import F, fb, fprism, fband, flathe, fcyl, lathe_arc, bulbs, studs, fitems

ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
EXTENTS = {}


def want(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


def finish(parts, name, **kw):
    o = H.finish(parts, 'CabH_' + name, **kw)
    xs = [v.co.x for v in o.data.vertices]
    ys = [v.co.y for v in o.data.vertices]
    zs = [v.co.z for v in o.data.vertices]
    # report in front space (x, u = up, f = Unity local +Z)
    EXTENTS['CabH_' + name] = ((min(xs), max(xs)), (min(zs), max(zs)), (-max(ys), -min(ys)))
    return o


# =========================================================================================
# 1. BONUS WHEEL FRAME
# =========================================================================================
R_DISC = 5.8
PEG_R, PEG_N = 5.33, 16   # WheelFace.png has 16 wedges; pegs sit on wedge boundaries
SIGN_W, SIGN_H, SIGN_U, SIGN_F = 16.0, 1.8, 6.6, 0.35
SIGN_U0, SIGN_U1 = SIGN_U - SIGN_H / 2, SIGN_U + SIGN_H / 2       # 5.7 .. 7.5
BAR_U0 = 5.48                                                    # bottom bezel bar (peg tops reach 5.40)
GAP_A = 66.5                                                     # ring stops under the sign (66.5..113.5 deg)


def build_wheel_frame():
    P = []
    # ---- ring housing (long way round, under the sign it hides behind the panel)
    drum = [(5.93, -0.86), (6.15, -0.86), (6.19, -0.82), (6.19, 0.14), (5.93, 0.14)]
    P.append(lathe_arc('Drum', drum, 180 - GAP_A, 360 + GAP_A, 88, 'CabH_Red'))
    bez = [(5.64, 0.245), (5.67, 0.305), (5.75, 0.335), (6.08, 0.335), (6.165, 0.31), (6.19, 0.25),
           (6.19, 0.14), (5.93, 0.14), (5.93, 0.235), (5.70, 0.235)]
    P.append(lathe_arc('Bezel', bez, 180 - GAP_A, 360 + GAP_A, 88, 'CabH_Chrome'))
    # gold pin-stripe ring recessed into the drum wall (stays inside r 6.2)
    P.append(lathe_arc('Stripe', [(6.17, -0.42), (6.195, -0.42), (6.195, -0.30), (6.17, -0.30)],
                       180 - GAP_A, 360 + GAP_A, 88, 'CabH_Gold'))
    # end clamps where the ring tucks under the sign
    for s in (-1, 1):
        phi = 90 - s * (90 - GAP_A)
        cl = fb(f'Clamp{s}', 5.58, 6.26, -0.19, 0.19, -0.86, 0.30, 'CabH_ChromeDark', bv=0.03)
        C.xform(cl, rot=(0, -phi, 0))
        P.append(cl)
        for k, rr in enumerate((5.75, 6.08)):
            P += studs(f'ClampRiv{s}{k}', [(F(rr * math.cos(math.radians(phi)), rr * math.sin(math.radians(phi)), 0.30),
                                            F(0, 0, 1) - F(0, 0, 0))], r=0.045)
    # backing plate + axle boss
    P.append(fcyl('Back', 5.95, -0.90, -0.80, 'CabH_Navy', n=96))
    P.append(fcyl('Axle', 0.62, -0.80, -0.22, 'CabH_ChromeDark', n=32, bv=0.03))
    P.append(flathe('AxleFl', [(0.62, -0.80), (1.05, -0.80), (1.05, -0.72), (0.62, -0.62)], 'CabH_Gold', n=32, closed=True))
    # marquee bulbs on the bezel face (skipped where the sign covers the top)
    items = []
    nb = 31
    top = 63.5
    for k in range(-nb, nb + 1):
        a = math.radians(-90 + (90 + top) * k / nb)
        items.append((F(5.915 * math.cos(a), 5.915 * math.sin(a), 0.335), F(0, 0, 1) - F(0, 0, 0)))
    P += bulbs('RingBulb', items, r=0.105)

    # ---- struts (red girders with chrome flanges, chrome diagonal tubes, wall mount plates)
    for s in (-1, 1):
        xa, xb = sorted((s * 6.05, s * 8.5))
        P.append(fb(f'GWeb{s}', xa, xb, -0.32, 0.32, -0.78, -0.18, 'CabH_Navy', bv=0.02))
        for su in (-1, 1):
            ua, ub_ = sorted((su * 0.32, su * 0.46))
            P.append(fb(f'GFl{s}{su}', xa, xb, ua, ub_, -0.88, -0.06, 'CabH_Chrome', bv=0.025))
        P += studs(f'GRiv{s}', fitems([(s * (6.55 + 0.45 * k), su * 0.39) for k in range(5) for su in (-1, 1)], -0.06), r=0.035)
        for su in (-1, 1):
            p0, p1 = F(s * 5.15, su * 3.45, -0.5), F(s * 8.42, su * 1.35, -0.5)
            P.append(C.tube(f'Brace{s}{su}', [p0, p1], 0.17, 'CabH_Chrome', n=16))
            P.append(C.sphere(f'BraceBall{s}{su}', 0.25, 'CabH_Gold', tuple(p1), u=16, v=10))
            P.append(C.sphere(f'BraceBallI{s}{su}', 0.24, 'CabH_Gold', tuple(p0), u=16, v=10))
        # candy-red pillar (wall mount for the girders) carrying the sign ear, amber capsule light inset
        xa, xb = sorted((s * 8.42, s * 9.18))
        P.append(fb(f'Pillar{s}', xa, xb, -3.3, 5.22, -0.88, -0.12, 'CabH_Red', bv=0.09, seg=2))
        xa, xb = sorted((s * 8.36, s * 9.24))
        P.append(fb(f'PilCapT{s}', xa, xb, 4.82, 5.22, -0.92, -0.08, 'CabH_Chrome', bv=0.05, seg=2))
        P.append(fb(f'PilCapB{s}', xa, xb, -3.62, -3.2, -0.92, -0.08, 'CabH_Chrome', bv=0.05, seg=2))
        P.append(C.sphere(f'PilFinial{s}', 0.24, 'CabH_Gold', tuple(F(s * 8.8, -3.72, -0.5)), u=14, v=8))
        P.append(fprism(f'CapsRim{s}', K.rrect(s * 8.8, 0.85, 0.40, 6.9, 0.2, n=5), -0.14, -0.07, 'CabH_Chrome', bv=0.02))
        P.append(fprism(f'Caps{s}', K.rrect(s * 8.8, 0.85, 0.26, 6.76, 0.13, n=5), -0.10, -0.04, 'CabH_LedAmber', bv=0.02))
        P += studs(f'PilRiv{s}', fitems([(s * 8.8 + dx, u) for dx in (-0.27, 0.27) for u in (-2.9, 4.55)], -0.12), r=0.04)

    # ---- counter sign: flat dark face exactly 16 x 1.8 at f = 0.35, bulb bezel on sides + bottom
    P.append(fb('SignFace', -SIGN_W / 2, SIGN_W / 2, SIGN_U0, SIGN_U1, SIGN_F - 0.05, SIGN_F, 'CabH_LedPanel', bv=0))
    for s in (-1, 1):
        xa, xb = sorted((s * 1.3, s * 8.0))
        P.append(fb(f'SignBody{s}', xa, xb, SIGN_U0, SIGN_U1, -0.72, SIGN_F - 0.05, 'CabH_Navy', bv=0))
        P.append(fb(f'SignUnder{s}', min(s * 2.0, s * 8.0), max(s * 2.0, s * 8.0), BAR_U0, SIGN_U0, -0.72, 0.26, 'CabH_Navy', bv=0))
    # centre: the disc top (r 5.8) passes behind here, so the body is notched and stays in front of it
    P.append(fb('SignBodyC', -1.3, 1.3, 5.86, SIGN_U1, -0.72, SIGN_F - 0.05, 'CabH_Navy', bv=0))
    P.append(fb('SignSlabC', -1.3, 1.3, SIGN_U0, 5.86, 0.26, SIGN_F - 0.05, 'CabH_Navy', bv=0))
    P.append(fb('BarB', -8.42, 8.42, BAR_U0, SIGN_U0, 0.26, 0.52, 'CabH_Chrome', bv=0.035, seg=2))
    for s in (-1, 1):
        xa, xb = sorted((s * 8.0, s * 8.42))
        P.append(fb(f'BarS{s}', xa, xb, BAR_U0, SIGN_U1, -0.72, 0.52, 'CabH_Chrome', bv=0.035, seg=2))
    sb = [(x, 5.59) for x in [-8.1 + 0.45 * k for k in range(37)] if abs(x) > 0.6]
    sb += [(s * 8.21, 5.95 + 0.38 * k) for s in (-1, 1) for k in range(4)]
    P += bulbs('SignBulb', fitems(sb, 0.52), r=0.075)
    # ears (candy red fins with gold token emblems) carried by the columns
    for s in (-1, 1):
        ear = [(8.42, 5.22), (9.05, 5.22), (9.5, 5.67), (9.5, SIGN_U1), (8.42, SIGN_U1)]
        P.append(fprism(f'Ear{s}', [(s * x, u) for x, u in ear], -0.62, 0.40, 'CabH_Red', bv=0.04, seg=2))
        P.append(fprism(f'EarRim{s}', [(s * x, u) for x, u in [(8.42, 5.12), (9.1, 5.12), (9.6, 5.62), (9.6, SIGN_U1), (8.42, SIGN_U1)]],
                        -0.66, 0.30, 'CabH_Chrome', bv=0.03))
        P += K.emblem(f'EarEm{s}', tuple(F(s * 8.98, 6.42, 0.40)), 0.34, 0.06, 'CabH_Red', 'CabH_Gold', 'CabH_Chrome')
        P += bulbs(f'EarBulb{s}', fitems([(s * 8.98, 7.18), (s * 8.98, 5.62)], 0.40), r=0.07)
    # ---- flapper / pointer hanging from the bottom bar, in front of the pegs (pegs reach f 0.425)
    P.append(fb('Hinge', -0.42, 0.42, 5.36, 5.68, 0.52, 0.68, 'CabH_ChromeDark', bv=0.035))
    P.append(fcyl('HingePin', 0.08, 0.50, 0.72, 'CabH_Gold', cx=0, cu=5.52, n=12))
    flap = [(-0.52, 5.52), (0.52, 5.52), (0.40, 5.0), (0.0, 4.30), (-0.40, 5.0)]
    P.append(fprism('Flapper', flap, 0.50, 0.62, 'CabH_Red', bv=0.03, seg=2))
    P.append(fprism('FlapperRim', [(x * 1.14, 5.52 + (u - 5.52) * 1.09) for x, u in flap], 0.465, 0.535, 'CabH_Gold', bv=0.015))
    P.append(fprism('FlapStar', K.star_pts(0.17, 0.075, 5, 90, 0.0, 5.05), 0.60, 0.65, 'CabH_Gold', bv=0.008))
    P.append(C.sphere('FlapTip', 0.07, 'CabH_Bulb', tuple(F(0, 4.52, 0.63)), u=10, v=6))
    finish(P, 'BonusWheelFrame', ao_dist=0.9)


# =========================================================================================
# 2. BONUS WHEEL DISC — pivot at the hub, spins about local Z (front axis)
# =========================================================================================
def build_wheel_disc():
    # WheelFace.png paints its own chrome ring outside r = 0.91 of the circle: map uv_r = 6.0 so the wedges meet the rim
    P = [H.disc_uv('Face', 5.5, 0.2, 'CabH_WheelFace', n=96, uv_r=6.0)]
    rim = [(5.46, 0.19), (5.50, 0.222), (5.58, 0.228), (5.66, 0.205), (5.76, 0.17), (5.80, 0.12),
           (5.80, -0.15), (5.74, -0.20), (5.46, -0.20)]
    P.append(flathe('Rim', rim, 'CabH_Chrome', n=96, closed=True, angle=50))
    P.append(H.disc_uv('BackFace', 5.47, -0.2, 'CabH_Navy', n=48, back=True))
    # pegs between the segments (peg heads stay under f 0.425 so the flapper clears them)
    pin_items, cap_items = [], []
    for k in range(PEG_N):
        a = 2 * math.pi * (k + 0.5) / PEG_N + math.pi / 2
        x, u = PEG_R * math.cos(a), PEG_R * math.sin(a)
        pin_items.append((F(x, u, 0.2), F(0, 0, 1) - F(0, 0, 0)))
        cap_items.append((F(x, u, 0.33), F(0, 0, 1) - F(0, 0, 0)))
    P += studs('Peg', pin_items, r=0.055, m='CabH_Chrome', kind='pin', h=0.15)
    P += studs('PegCap', cap_items, r=0.07, m='CabH_Gold', kind='dome')
    # chrome hub cap with a gold ring and star
    cap = [(0.0, 0.62), (0.45, 0.60), (0.80, 0.53), (1.05, 0.42), (1.22, 0.31), (1.30, 0.24), (1.32, 0.2), (0.0, 0.2)]
    P.append(flathe('Hub', cap, 'CabH_Chrome', n=48, angle=50))
    P.append(flathe('HubRing', [(1.30, 0.2), (1.46, 0.2), (1.46, 0.27), (1.36, 0.31), (1.30, 0.28)], 'CabH_Gold', n=48, closed=True))
    P.append(fcyl('HubRed', 0.62, 0.55, 0.64, 'CabH_Red', n=32, bv=0.02))
    P.append(fprism('HubStar', K.star_pts(0.52, 0.22, 5, 90), 0.60, 0.69, 'CabH_Gold', bv=0.015))
    finish(P, 'BonusWheelDisc', ao_dist=0.5)


# =========================================================================================
# 3. DROP CHUTE — pivot at the top centre (ceiling), mouth centre at (0, -7.2, +1.2) facing +f
# =========================================================================================
MOUTH = (0.0, -7.2, 1.2)


def uv_band(name, r, z0, z1, m, n=48, tile=1.6):
    """Vertical cylinder band (Blender Z axis) with a split UV seam; 1 texture tile = `tile` metres."""
    circ = 2 * math.pi * r
    k = max(1, round(circ / tile))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    lo, hi = [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        lo.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z0)))
        hi.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z1)))
    for i in range(n):
        f = bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
        for lp in f.loops:
            j = (lo + hi).index(lp.vert) % (n + 1)
            lp[uvl].uv = (k * j / n, (lp.vert.co.z - z0) / tile)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.smooth(C.link(me, name, m), 60)


def build_drop_chute():
    P = []
    up_n = Vector((0, 0, -1))
    # ceiling mount: square navy plate, chrome flange, gold bolts
    P.append(fb('Plate', -1.6, 1.6, -0.14, 0.0, -1.6, 1.6, 'CabH_Navy', bv=0.04, seg=2))
    P += studs('PlateBolt', [(F(x, -0.14, f), up_n) for x in (-1.38, 1.38) for f in (-1.38, 1.38)], r=0.08, kind='hex')
    P.append(K.lathe('Flange', [(0.0, -0.14), (1.45, -0.14), (1.48, -0.18), (1.48, -0.30), (1.40, -0.38), (0.9, -0.40), (0.0, -0.40)],
                     'CabH_Chrome', n=48))
    P += studs('FlBolt', [(Vector((1.22 * math.cos(a), 1.22 * math.sin(a), -0.39)), up_n)
                          for a in [2 * math.pi * i / 16 for i in range(16)]], r=0.05, kind='hex', m='CabH_Gold')
    # main tube
    P.append(K.lathe('Tube', [(1.0, -0.38), (1.0, -3.9)], 'CabH_Chrome', n=48))
    P.append(K.lathe('BandRed', [(0.99, -0.95), (1.05, -0.98), (1.065, -1.02), (1.065, -1.33), (1.05, -1.37), (0.99, -1.40)],
                     'CabH_Red', n=48, closed=True))
    P += studs('BandRiv', [(Vector((1.065 * math.cos(a), 1.065 * math.sin(a), -1.175)), Vector((math.cos(a), math.sin(a), 0)))
                           for a in [2 * math.pi * (i + 0.5) / 18 for i in range(18)]], r=0.035)
    P += K.emblem('Star', tuple(F(0, -1.17, 1.07)), 0.3, 0.06, 'CabH_Red', 'CabH_Gold', 'CabH_Chrome')
    P.append(uv_band('Hazard', 1.02, -3.15, -2.7, 'CabH_HazardUV', tile=1.6))
    for z in (-2.7, -3.15):
        P.append(K.lathe(f'HzRing{z}', [(0.99, z - 0.05), (1.06, z - 0.04), (1.06, z + 0.04), (0.99, z + 0.05)], 'CabH_ChromeDark', n=48, closed=True))
    # sight glass on the front with tumbling tokens inside
    P += K.frame_rect('Win', 0.0, -2.0, 0.72, 1.0, 0.09, -1.12, -0.86, 'CabH_Gold', bv=0.02)
    P.append(fb('WinBack', -0.27, 0.27, -2.42, -1.58, 0.86, 0.92, 'CabH_Recess', bv=0))
    for i, (x, u, rx, rz) in enumerate([(-0.1, -1.75, 70, 20), (0.08, -1.95, 80, -30), (-0.06, -2.18, 60, 50), (0.1, -2.32, 85, 10)]):
        P.append(C.cyl(f'WinCoin{i}', 0.17, 0.05, 'CabH_Gold', tuple(F(x, u, 0.98)), rot=(rx, 0, rz), bv=0.01, n=16))
    P.append(H.quad_uv('WinGlass', -0.27, 0.27, -2.42, -1.58, 1.07, 'Glass'))
    # warning beacons
    for i, (x, f) in enumerate(((1.0, 0.0), (-1.0, 0.0), (0.0, -1.0))):
        n = Vector((x, -f, 0))
        P += bulbs(f'Beacon{i}', [(F(x, -3.45, f), n)], r=0.13, m_glow='CabH_LedAmber', m_collar='CabH_ChromeDark', seg=12)
    # funnel: chrome rim collar with bulbs, candy-red cone, chrome neck
    P.append(K.lathe('Collar', [(0.96, -3.84), (1.42, -3.84), (1.48, -3.90), (1.48, -4.10), (1.42, -4.17), (0.96, -4.17)],
                     'CabH_Chrome', n=48, closed=True))
    P += bulbs('RimBulb', [(Vector((1.48 * math.cos(a), 1.48 * math.sin(a), -4.0)), Vector((math.cos(a), math.sin(a), 0)))
                           for a in [2 * math.pi * (i + 0.5) / 16 for i in range(16)]], r=0.075)
    P.append(K.lathe('Funnel', [(1.40, -4.16), (1.30, -4.42), (0.66, -5.55), (0.60, -5.70)], 'CabH_Red', n=48))
    P += studs('FunRiv', [(Vector((1.27 * math.cos(a), 1.27 * math.sin(a), -4.45)), Vector((math.cos(a), math.sin(a), 0.5)))
                          for a in [2 * math.pi * (i + 0.5) / 16 for i in range(16)]], r=0.035)
    P.append(K.lathe('Neck', [(0.56, -5.50), (0.64, -5.56), (0.64, -6.00), (0.60, -6.06), (0.56, -6.06)], 'CabH_Chrome', n=40, closed=True))
    # curved spout: quarter bend (R 1.2) from straight down to +f; superelliptic coin-chute section
    path, rx, ry = [F(0, -5.75, 0.0)], [0.55], [0.55]
    NB = 14
    for i in range(NB + 1):
        th = math.radians(90 * i / NB)
        path.append(F(0, -6.0 - 1.2 * math.sin(th), 1.2 - 1.2 * math.cos(th)))
        t = i / NB
        rx.append(0.55 + 0.04 * t)
        ry.append(0.55 - 0.22 * t)
    P.append(H.sweep('Spout', path, rx, ry, 'CabH_Chrome', n=26, cap0=False, cap1=False, sq=2.6))
    P.append(H.sweep('SpoutIn', path[4:], [r - 0.05 for r in rx[4:]], [r - 0.05 for r in ry[4:]], 'CabH_Recess', n=24,
                     cap0=True, cap1=False, inward=True, sq=2.6))
    # mouth lip (gold rolled edge) exactly around the mouth plane f = 1.2
    lip = []
    for k in range(40):
        th = 2 * math.pi * k / 40
        c, s = math.cos(th), math.sin(th)
        e = 2.0 / 2.6
        lip.append(F(MOUTH[0] + math.copysign(abs(c) ** e, c) * (rx[-1] - 0.025), MOUTH[1] + math.copysign(abs(s) ** e, s) * (ry[-1] - 0.025), MOUTH[2]))
    P.append(C.tube('Lip', lip, 0.05, 'CabH_Gold', n=10, closed=True))
    # spout bands
    for j, i0 in enumerate((5, 10)):
        P.append(H.sweep(f'SBand{j}', path[i0:i0 + 2], [r + 0.025 for r in rx[i0:i0 + 2]], [r + 0.025 for r in ry[i0:i0 + 2]],
                         'CabH_Red', n=26, sq=2.6))
    # hanger rods from the plate corners down to the collar
    for sx in (-1, 1):
        for sf in (-1, 1):
            a, b = F(sx * 1.4, -0.14, sf * 1.4), F(sx * 1.0, -3.86, sf * 1.0)
            P.append(C.tube(f'Rod{sx}{sf}', [a, b], 0.045, 'CabH_ChromeDark', n=8))
            P.append(C.cyl(f'Turn{sx}{sf}', 0.08, 0.32, 'CabH_Gold', tuple(a.lerp(b, 0.45)), bv=0.01, n=8))
    finish(P, 'DropChute', ao_dist=0.7)


# =========================================================================================
# 4. PAYOUT SLOT — pivot bottom centre on the front wall's inner face (f = 0), faces +f
# =========================================================================================
def fquad(name, pts, m, toward):
    """Single quad from 4 front-space points, normal flipped to face `toward` (front-space vector)."""
    bm = bmesh.new()
    vs = [bm.verts.new(F(*p)) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(F(*toward) - F(0, 0, 0)) < 0:
        f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.link(me, name, m)


def build_payout():
    P = []
    HW, SH = 5.5, 2.0          # slot half width, height
    FD = -3.0                  # recess depth
    # backing wall panel (navy) with the slot cut out
    outline = [(-7.0, 0.0), (-HW, 0.0), (-HW, SH), (HW, SH), (HW, 0.0), (7.0, 0.0), (7.0, 6.25), (-7.0, 6.25)]
    P.append(fprism('Panel', outline, 0.0, 0.18, 'CabH_Navy', bv=0.0))
    # ---- recess: dark box, sloped token floor, glowing pit + back glow
    P.append(H.inner_box('Recess', -HW, HW, -0.9, SH, FD, 0.0, 'CabH_Recess', skip=('front', 'bottom')))
    P.append(fquad('RFloor', [(-HW, 0.0, 0.0), (HW, 0.0, 0.0), (HW, -0.55, -2.2), (-HW, -0.55, -2.2)], 'CabH_Gunmetal', (0, 1, 0)))
    P.append(fquad('RPit', [(-HW, -0.9, -2.2), (HW, -0.9, -2.2), (HW, -0.9, FD), (-HW, -0.9, FD)], 'CabH_SlotHot', (0, 1, 0)))
    P.append(fquad('RPitLip', [(-HW, -0.55, -2.2), (HW, -0.55, -2.2), (HW, -0.9, -2.2), (-HW, -0.9, -2.2)], 'CabH_SlotGlow', (0, 0, -1)))
    P.append(fquad('RBackHot', [(-HW, -0.9, FD + 0.01), (HW, -0.9, FD + 0.01), (HW, 0.15, FD + 0.01), (-HW, 0.15, FD + 0.01)], 'CabH_SlotHot', (0, 0, 1)))
    P.append(fquad('RBackGlow', [(-HW, 0.15, FD + 0.01), (HW, 0.15, FD + 0.01), (HW, 1.05, FD + 0.01), (-HW, 1.05, FD + 0.01)], 'CabH_SlotGlow', (0, 0, 1)))
    for s in (-1, 1):
        x = s * (HW - 0.01)
        P.append(fquad(f'RSideGlow{s}', [(x, -0.9, -2.75), (x, -0.9, -2.45), (x, 1.3, -2.45), (x, 1.3, -2.75)], 'CabH_SlotGlow', (-s, 0, 0)))
    # ceiling baffles (chrome-dark fins lit from below)
    for i, x in enumerate((-4.4, -2.2, 0.0, 2.2, 4.4)):
        P.append(fb(f'Baffle{i}', x - 0.06, x + 0.06, 1.62, SH, FD + 0.1, -0.05, 'CabH_ChromeDark', bv=0.01))
    # chrome lip on the floor edge (top flush at u = 0) and a rolled lip around sides and top
    P.append(fb('LipFloor', -HW, HW, -0.24, 0.0, -0.14, 0.30, 'CabH_Chrome', bv=0.06, seg=3))
    inner = H.upath(HW, SH, 0.12, n=4)
    outer = H.upath(HW + 0.55, SH + 0.42, 0.5, n=4)
    P.append(fband('SlotFrame', outer, inner, 0.0, 0.44, 'CabH_Chrome', bv=0.03))
    P.append(C.tube('SlotRoll', [F(x, u, 0.44) for x, u in H.upath(HW + 0.02, SH + 0.02, 0.14, n=4)], 0.06, 'CabH_Gold', n=10))
    # tokens sliding into the glow
    rnd = random.Random(7)
    for i in range(16):
        x = rnd.uniform(-4.8, 4.8)
        f = rnd.uniform(-2.1, -0.4)
        u = -0.55 * (-f / 2.2) + 0.035
        P.append(C.cyl(f'Tok{i}', 0.22, 0.06, 'CabH_Gold', tuple(F(x, u, f)), rot=(rnd.uniform(-14, 4) - 14, rnd.uniform(-8, 8), rnd.uniform(0, 360)),
                       bv=0.012, n=16))
    for i in range(5):
        P.append(C.cyl(f'TokFall{i}', 0.22, 0.06, 'CabH_Gold', tuple(F(rnd.uniform(-4, 4), -0.6 + rnd.uniform(-0.1, 0.3), rnd.uniform(-2.8, -2.35))),
                       rot=(rnd.uniform(40, 80), rnd.uniform(-30, 30), rnd.uniform(0, 360)), bv=0.012, n=16))
    # ---- pilasters with downward chase chevrons
    for s in (-1, 1):
        xa, xb = sorted((s * 6.14, s * 7.0))
        P.append(fb(f'Pil{s}', xa, xb, 0.0, 6.25, 0.18, 0.55, 'CabH_Red', bv=0.05, seg=2))
        for x0 in (6.06, 6.94):
            xa2, xb2 = sorted((s * x0, s * (x0 + 0.1)))
            P.append(fb(f'PilEdge{s}{x0}', xa2, xb2, 0.0, 6.25, 0.18, 0.62, 'CabH_Chrome', bv=0.03))
        xa, xb = sorted((s * 6.14, s * 7.0))
        P.append(fb(f'PilKick{s}', xa, xb, 0.0, 0.42, 0.55, 0.62, 'CabH_Hazard', bv=0.01))
        P.append(fb(f'PilCap{s}', min(s * 6.0, s * 7.1), max(s * 6.0, s * 7.1), 6.25, 6.45, 0.12, 0.66, 'CabH_Chrome', bv=0.04))
        cx = s * 6.57
        P += K.emblem(f'PilStar{s}', tuple(F(cx, 5.86, 0.55)), 0.3, 0.06, 'CabH_Red', 'CabH_Gold', 'CabH_Chrome')
        for k, ut in enumerate((1.0, 2.35, 3.7, 5.05)):
            pts = [(cx, ut), (cx - 0.17, ut + 0.19), (cx + 0.17, ut + 0.19), (cx - 0.31, ut + 0.38), (cx + 0.31, ut + 0.38)]
            P += bulbs(f'Chev{s}{k}', fitems(pts, 0.55), r=0.07, m_glow='CabH_ChaseA' if k % 2 == 0 else 'CabH_ChaseB')
    # ---- glowing down-arrows between the slot frame and the sign
    for i, x in enumerate([-4.5, -3.0, -1.5, 0.0, 1.5, 3.0, 4.5]):
        tri = [(x - 0.24, 2.80), (x + 0.24, 2.80), (x, 2.48)]
        P.append(fprism(f'Arrow{i}', tri, 0.18, 0.27, 'CabH_ChaseA' if i % 2 == 0 else 'CabH_ChaseB', bv=0.01))
        P.append(fprism(f'ArrowRim{i}', [(x - 0.31, 2.84), (x + 0.31, 2.84), (x, 2.42)], 0.18, 0.23, 'CabH_Chrome', bv=0.01))
    # ---- PAYOUT sign (4:1) with chrome bezel and alternating chase bulbs
    SX0, SX1, SU0, SU1, SF = -5.2, 5.2, 3.0, 5.6, 0.42
    P.append(fb('SignBody', -5.45, 5.45, 2.95, 5.65, 0.18, SF - 0.01, 'CabH_Navy', bv=0.02))
    P.append(H.quad_uv('SignFace', SX0, SX1, SU0, SU1, SF, 'CabH_PayoutSign'))
    P += [fb('BzT', -5.64, 5.64, SU1, SU1 + 0.24, 0.18, 0.52, 'CabH_Chrome', bv=0.035, seg=2),
          fb('BzB', -5.64, 5.64, SU0 - 0.24, SU0, 0.18, 0.52, 'CabH_Chrome', bv=0.035, seg=2),
          fb('BzL', -5.64, SX0, SU0, SU1, 0.18, 0.52, 'CabH_Chrome', bv=0.035, seg=2),
          fb('BzR', SX1, 5.64, SU0, SU1, 0.18, 0.52, 'CabH_Chrome', bv=0.035, seg=2)]
    ring = [(-5.42, SU0 - 0.12), (5.42, SU0 - 0.12), (5.42, SU1 + 0.12), (-5.42, SU1 + 0.12)]
    pts = [p for p, _ in H.resample(ring, 0.42, closed=True)]
    A = [(p.x, p.y) for i, p in enumerate(pts) if i % 2 == 0]
    B = [(p.x, p.y) for i, p in enumerate(pts) if i % 2 == 1]
    P += bulbs('SignBulbA', fitems(A, 0.52), r=0.072, m_glow='CabH_ChaseA')
    P += bulbs('SignBulbB', fitems(B, 0.52), r=0.072, m_glow='CabH_Bulb')
    # ---- sunburst crest with a token medallion
    cu = SU1 + 0.24
    rays = 9
    for i in range(rays):
        a0, a1 = 180.0 * i / rays, 180.0 * (i + 1) / rays
        wedge = [(0.0, cu)] + K.arc(0.0, cu, 1.3, 1.3, a0, a1, 4)
        P.append(fprism(f'Ray{i}', wedge, 0.18, 0.30 if i % 2 else 0.27, 'CabH_Red' if i % 2 else 'CabH_Cream', bv=0.01))
    P.append(lathe_arc('CrestRim', [(1.28, 0.18), (1.44, 0.18), (1.44, 0.40), (1.28, 0.40)], 0, 180, 24, 'CabH_Chrome', center=(0, cu, 0)))
    P += bulbs('CrestBulb', [(F(1.36 * math.cos(math.radians(a)), cu + 1.36 * math.sin(math.radians(a)), 0.40), F(0, 0, 1) - F(0, 0, 0))
                             for a in [180.0 * (k + 0.5) / 9 for k in range(9)]], r=0.065, m_glow='CabH_ChaseB')
    P += K.emblem('Medal', tuple(F(0, cu + 0.36, 0.34)), 0.48, 0.08, 'CabH_Red', 'CabH_Gold', 'CabH_Chrome')
    finish(P, 'PayoutSlot', ao_dist=0.8, back_y=0.0)


# =========================================================================================
# 5. SERVICE DECK KIT (Blender coords: wall line y = 0, room toward -y, z up)
# =========================================================================================
def label(prefix, cx, cz, s=1.0):
    """Yellow HIGH-VOLTAGE plate with a black border and bolt (wall faces -y)."""
    P = [K.prism(prefix + 'Plate', K.rrect(cx, cz, 0.7 * s, 0.7 * s, 0.08 * s), -0.03, 0.0, 'CabH_Yellow', bv=0.008)]
    P += K.frame_rect(prefix + 'Bd', cx, cz, 0.6 * s, 0.6 * s, 0.035 * s, -0.04, -0.025, 'CabH_Black', bv=0)
    bolt = [(0.05, 0.22), (-0.10, 0.0), (0.0, 0.0), (-0.05, -0.22), (0.11, 0.04), (0.01, 0.04)]
    P.append(K.prism(prefix + 'Bolt', [(cx + x * s, cz + z * s) for x, z in bolt], -0.042, -0.025, 'CabH_Black', bv=0))
    return P


def status_leds(prefix, x0, z, mats=('CabH_LedGreen', 'CabH_LedAmber', 'CabH_LedRed')):
    P = [bx(prefix + 'Base', x0 - 0.06, x0 + 0.06 + 0.16 * (len(mats) - 1), -0.04, 0.0, z - 0.07, z + 0.07, 'CabH_Black', bv=0.01)]
    for i, m in enumerate(mats):
        P.append(C.sphere(f'{prefix}{i}', 0.032, m, (x0 + 0.16 * i, -0.045, z), u=6, v=4))
    return P


def svc_wall_base(variant):
    P = [
        K.dice(bx('Panel', -2, 2, 0.0, 0.5, 0.0, 8.5, 'CabH_ArcadeWall', bv=0), sx=1.0, sz=1.0),
        bx('Kick', -2, 2, -0.07, 0.0, 0.0, 0.30, 'CabH_Gunmetal', bv=0.012),
        bx('KickCap', -2, 2, -0.085, 0.0, 0.29, 0.35, 'CabH_Chrome', bv=0.015),
        bx('Rail', -2, 2, -0.06, 0.0, 2.50, 2.80, 'CabH_Chrome', bv=0.018, seg=2),
        bx('RailLed', -2, 2, -0.072, -0.05, 2.61, 2.69, 'CabH_LedTeal', bv=0),
        # cable tray
        bx('TrayBot', -2, 2, -0.50, 0.0, 6.22, 6.26, 'CabH_ChromeDark', bv=0.006),
        bx('TrayLip', -2, 2, -0.52, -0.48, 6.22, 6.54, 'CabH_ChromeDark', bv=0.01),
        bx('TrayLipC', -2, 2, -0.535, -0.465, 6.53, 6.57, 'CabH_Chrome', bv=0.012),
        bx('TrayLed', -2, 2, -0.42, -0.06, 6.205, 6.221, 'CabH_LedWarm', bv=0),
        # crown beam + bulbs
        bx('Crown', -2, 2, -0.18, 0.0, 7.90, 8.5, 'CabH_Navy', bv=0.02),
        bx('CrownLip', -2, 2, -0.21, 0.0, 7.86, 7.94, 'CabH_Chrome', bv=0.015),
        bx('CrownTop', -2, 2, -0.21, 0.0, 8.40, 8.5, 'CabH_Chrome', bv=0.015),
    ]
    P += bulbs('CrownBulb', [((-2.0 + 4.0 / 6 * (k + 0.5), -0.18, 8.17), (0, -1, 0)) for k in range(6)], r=0.06, seg=6, v=4)
    for s in (-1, 1):
        x = s * 1.0
        P.append(K.molding(f'Bracket{s}', [(0.0, 6.22), (-0.46, 6.22), (-0.46, 6.18), (0.0, 5.82)], x - 0.03, x + 0.03, 'CabH_ChromeDark', bv=0.004))
    for i, (m, y, z, r) in enumerate((('CabH_Red', -0.13, 6.335, 0.072), ('CabH_Blue', -0.28, 6.325, 0.062), ('CabH_Yellow', -0.40, 6.31, 0.05),
                                      ('CabH_Rubber', -0.21, 6.45, 0.06), ('CabH_Teal', -0.35, 6.43, 0.046), ('CabH_Purple', -0.07, 6.45, 0.04))):
        P.append(C.tube(f'Cable{i}', [(-2.0, y, z), (2.0, y, z)], r, m, n=8))
    for s in (-1, 1):
        P.append(C.tube(f'Tie{s}', [(s * 0.55, -0.02, 6.27), (s * 0.55, -0.47, 6.27), (s * 0.55, -0.47, 6.50), (s * 0.55, -0.02, 6.50)], 0.012, 'CabH_Black', n=6))
    # seam posts (chrome half-posts with gold rivets, dark groove on the seam)
    for s in (-1, 1):
        xa, xb = sorted((s * 1.86, s * 1.985))
        P.append(bx(f'Post{s}', xa, xb, -0.11, 0.0, 0.35, 7.86, 'CabH_Chrome', bv=0.016, seg=1))
        xa, xb = sorted((s * 1.985, s * 2.0))
        P.append(bx(f'Groove{s}', xa, xb, -0.07, 0.0, 0.35, 7.86, 'CabH_Gunmetal', bv=0))
        P += studs(f'PostRiv{s}', [((s * 1.92, -0.11, z), (0, -1, 0)) for z in (0.7, 3.2, 5.6, 7.4)], r=0.026, seg=6)
    return P


def build_svc_wall(name, variant):
    P = svc_wall_base(variant)
    if variant == 'plain':
        P += label('Lbl', 0.95, 1.75)
        P += status_leds('Led', -1.25, 1.75)
        # vertical "trace" conduit feeding the tray
        P.append(C.tube('Cond', [(-0.6, -0.07, 2.80), (-0.6, -0.07, 6.22)], 0.045, 'CabH_ChromeDark', n=10))
        for z in (3.6, 5.0):
            P.append(bx(f'CondClip{z}', -0.68, -0.52, -0.125, 0.0, z - 0.04, z + 0.04, 'CabH_Chrome', bv=0.01))
    elif variant == 'posters':
        # two backlit arcade posters in chrome frames, each ringed by a neon tube, between the rail and the cable tray
        cz, w, h = 4.45, 1.2, 1.6
        for i, (cx, pm, neon) in enumerate(((-0.93, 'CabH_PosterComet', 'CabH_LedPink'), (0.93, 'CabH_PosterBlaster', 'CabH_LedTeal'))):
            P.append(bx(f'PBack{i}', cx - w / 2 - 0.1, cx + w / 2 + 0.1, -0.05, 0.0, cz - h / 2 - 0.1, cz + h / 2 + 0.1, 'CabH_Navy', bv=0.02))
            P += K.frame_rect(f'PFrm{i}', cx, cz, w + 0.12, h + 0.12, 0.07, -0.10, -0.045, 'CabH_Chrome', bv=0.012)
            P.append(C.uv_quad_front(f'PImg{i}', w, h, pm, (cx, -0.06, cz)))
            # neon loop with rounded corners, held off the wall on small clips
            hx, hz, cr = w / 2 + 0.17, h / 2 + 0.17, 0.09
            loop = []
            for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                ox, oz = cx + sx * (hx - cr), cz + sz * (hz - cr)
                for k in range(4):
                    a = math.radians(a0 + 30 * k)
                    loop.append((ox + math.cos(a) * cr, -0.085, oz + math.sin(a) * cr))
            P.append(C.tube(f'PNeon{i}', loop, 0.02, neon, n=8, closed=True))
            for k, (px, pz) in enumerate(((cx, cz + hz), (cx, cz - hz), (cx - hx, cz), (cx + hx, cz))):
                P.append(C.cyl(f'PClip{i}{k}', 0.012, 0.085, 'CabH_ChromeDark', (px, -0.0425, pz), rot=(90, 0, 0), bv=0, n=6))
        P += status_leds('Led', -1.25, 1.75)
    elif variant == 'junction':
        # big wiring junction panel (open front) with DIN rails, terminals and looping wires
        jx0, jx1, jz0, jz1 = -1.6, 0.45, 2.95, 4.75
        cx, cz, w, h = (jx0 + jx1) / 2, (jz0 + jz1) / 2, jx1 - jx0, jz1 - jz0
        P.append(bx('JBack', jx0, jx1, -0.10, 0.0, jz0, jz1, 'CabH_Gunmetal', bv=0.01))
        P += K.frame_rect('JBox', cx, cz, w, h, 0.1, -0.28, -0.10, 'CabH_Teal', bv=0)
        P += K.frame_rect('JLip', cx, cz, w + 0.04, h + 0.04, 0.06, -0.31, -0.26, 'CabH_Chrome', bv=0.012)
        cols = ('CabH_Red', 'CabH_Black', 'CabH_Yellow', 'CabH_Blue')
        for r, z in enumerate((3.35, 3.85, 4.35)):
            P.append(bx(f'Din{r}', jx0 + 0.15, jx1 - 0.15, -0.14, -0.10, z - 0.05, z + 0.05, 'CabH_Chrome', bv=0))
            for k in range(7):
                x = jx0 + 0.30 + k * 0.24
                P.append(bx(f'Term{r}{k}', x - 0.075, x + 0.075, -0.22, -0.12, z - 0.11, z + 0.11, cols[(k + r) % 4], bv=0))
        for i, (x, m) in enumerate(((-1.33, 'CabH_Red'), (-0.95, 'CabH_Blue'), (-0.57, 'CabH_Yellow'), (-0.19, 'CabH_Teal'))):
            P.append(C.tube(f'Wire{i}', [(x, -0.2, 3.22), (x + 0.05, -0.24, 3.10), (x + 0.12, -0.2, 3.05), (x + 0.2, -0.14, 3.12)], 0.022, m, n=6))
        for i, x in enumerate((-1.25, -0.85)):
            P.append(C.tube(f'JCond{i}', [(x, -0.14, jz1), (x, -0.14, 6.22)], 0.06, 'CabH_ChromeDark', n=12))
            P.append(C.cyl(f'JGland{i}', 0.09, 0.08, 'CabH_Chrome', (x, -0.14, jz1 + 0.04), bv=0, n=10))
        # analogue gauges
        for i, (gx, gz, gr, ang) in enumerate(((1.2, 3.3, 0.32, 35), (1.2, 4.35, 0.32, -20), (0.85, 5.4, 0.22, 60))):
            P.append(C.cyl(f'GCan{i}', gr * 0.95, 0.08, 'CabH_Gunmetal', (gx, -0.04, gz), rot=(90, 0, 0), bv=0, n=12))
            P.append(K.lathe(f'GBez{i}', [(gr * 0.86, 0.08), (gr * 1.08, 0.08), (gr * 1.04, 0.15), (gr * 0.86, 0.13)],
                             'CabH_Chrome', loc=(gx, 0, gz), rot=(90, 0, 0), n=18, closed=True))
            P.append(H.disc_uv(f'GFace{i}', gr * 0.9, 0.095, 'CabH_GaugeFace', n=18, cx=gx, cu=gz))
            for t in range(5 if gr > 0.3 else 0):
                a = math.radians(225 - 270 * t / 4)
                tk = bx(f'Tick{i}{t}', -0.008, 0.008, -0.004, 0.0, gr * 0.62, gr * 0.78, 'CabH_Black' if t < 4 else 'CabH_Red', bv=0)
                C.xform(tk, rot=(0, -(math.degrees(a) - 90), 0))
                C.xform(tk, loc=(gx, -0.1, gz))
                P.append(tk)
            nd = K.prism(f'Needle{i}', [(-0.014, -0.05), (0.014, -0.05), (0.004, gr * 0.74), (-0.004, gr * 0.74)], -0.116, -0.104, 'CabH_Red', bv=0)
            C.xform(nd, loc=(-0.0, 0, 0))
            C.xform(nd, rot=(0, ang, 0))
            C.xform(nd, loc=(gx, 0, gz))
            P.append(nd)
            P.append(C.sphere(f'NCap{i}', 0.03, 'CabH_Chrome', (gx, -0.115, gz), u=6, v=4))
        P.append(C.tube('GPipe', [(1.2, -0.075, 0.35), (1.2, -0.075, 2.98)], 0.035, 'CabH_Copper', n=10))
        P.append(C.tube('GPipe2', [(1.2, -0.075, 3.62), (1.2, -0.075, 4.03)], 0.035, 'CabH_Copper', n=10))
        P.append(C.torus('Valve', 0.11, 0.022, 'CabH_Red', (1.2, -0.14, 1.65), rot=(90, 0, 0), n=12, k=4))
        P.append(C.cyl('ValveStem', 0.025, 0.07, 'CabH_ChromeDark', (1.2, -0.11, 1.65), rot=(90, 0, 0), bv=0, n=8))
        P += status_leds('Led', -1.25, 1.75)
    elif variant == 'breaker':
        P.append(bx('BCab', -0.8, 0.8, -0.30, 0.0, 2.55, 4.6, 'CabH_Red', bv=0.05, seg=2))
        P.append(bx('BHaz', -0.8, 0.8, -0.312, -0.0, 2.55, 2.72, 'CabH_Hazard', bv=0.01))
        P += K.frame_rect('BDoor', 0.0, 3.65, 1.36, 1.72, 0.07, -0.335, -0.29, 'CabH_Chrome', bv=0.012)
        P.append(bx('BIn', -0.61, 0.61, -0.31, -0.28, 2.86, 4.44, 'CabH_Gunmetal', bv=0))
        for r in range(6):
            z = 2.98 + r * 0.25
            for c, x in enumerate((-0.3, 0.3)):
                P.append(bx(f'Brk{r}{c}', x - 0.22, x + 0.22, -0.36, -0.31, z, z + 0.17, 'CabH_Black', bv=0))
                on = (r * 2 + c) % 5 != 3
                P.append(bx(f'Tog{r}{c}', x - 0.045, x + 0.045, -0.42, -0.355, z + 0.04 + (0.05 if on else 0), z + 0.09 + (0.05 if on else 0),
                            'CabH_Cream' if on else 'CabH_Red', bv=0))
                P.append(bx(f'BLed{r}{c}', x + 0.14, x + 0.18, -0.37, -0.355, z + 0.065, z + 0.105, 'CabH_LedGreen' if on else 'CabH_LedRed', bv=0))
        # knife switch
        P.append(bx('KBase', 0.86, 1.2, -0.20, 0.0, 3.0, 3.95, 'CabH_Gunmetal', bv=0.03))
        P.append(bx('KPlate', 0.9, 1.16, -0.24, -0.19, 3.1, 3.85, 'CabH_Cream', bv=0.01))
        P.append(C.cyl('KPivot', 0.05, 0.36, 'CabH_ChromeDark', (1.03, -0.27, 3.25), rot=(0, 90, 0), bv=0.006, n=10))
        P.append(C.tube('KArm', [(1.03, -0.27, 3.25), (1.03, -0.50, 3.62), (1.03, -0.60, 3.85)], 0.035, 'CabH_Chrome', n=10))
        P.append(C.sphere('KKnob', 0.085, 'CabH_Red', (1.03, -0.63, 3.9), u=10, v=6))
        for i, x in enumerate((-0.4, 0.4)):
            P.append(C.tube(f'BCond{i}', [(x, -0.15, 4.6), (x, -0.15, 6.22)], 0.06, 'CabH_ChromeDark', n=12))
            P.append(C.cyl(f'BGland{i}', 0.09, 0.08, 'CabH_Chrome', (x, -0.15, 4.64), bv=0, n=10))
        P += label('Lbl', 0.0, 5.05, 0.9)
        P += status_leds('Led', -1.4, 1.75)
    finish(P, name, ao_dist=0.6, ground=0.0, back_y=0.5)


def build_svc_floor():
    """2 x 2 m deck plate, top at 0: DeckGraphics plate with yellow corner safety marks (form '+' crosses on the grid)."""
    a, w = 0.34, 0.07       # L-mark arm length and width
    plate = [(-1 + a, -1), (1 - a, -1), (1 - a, -1 + w), (1 - w, -1 + w), (1 - w, -1 + a), (1, -1 + a),
             (1, 1 - a), (1 - w, 1 - a), (1 - w, 1 - w), (1 - a, 1 - w), (1 - a, 1), (-1 + a, 1),
             (-1 + a, 1 - w), (-1 + w, 1 - w), (-1 + w, 1 - a), (-1, 1 - a), (-1, -1 + a), (-1 + w, -1 + a),
             (-1 + w, -1 + w), (-1 + a, -1 + w)]
    P = [K.bx('Base', -1, 1, -1, 1, -0.28, -0.03, 'CabH_DeckPlate', bv=0.012),
         K.prism('Plate', plate, -0.03, 0.0, 'CabH_DeckPlate', axis='z', bv=0.012)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            L = [(sx * 1, sy * 1), (sx * (1 - a), sy * 1), (sx * (1 - a), sy * (1 - w)), (sx * (1 - w), sy * (1 - w)),
                 (sx * (1 - w), sy * (1 - a)), (sx * 1, sy * (1 - a))]
            P.append(K.prism(f'Mark{sx}{sy}', L, -0.03, 0.0, 'CabH_Yellow', axis='z', bv=0.008))
    finish(P, 'SvcFloor', ao_dist=0.3, floor_z=-0.28)


def build_svc_ceil():
    """4 x 4 m ceiling module (origin on the ceiling plane, hangs down to -0.64)."""
    P = [bx('Plate', -2, 2, -2, 2, 0.0, 0.10, 'CabH_Navy', bv=0)]
    # main beams along y (toward the hatch) at the x seams, as half-beams
    for s in (-1, 1):
        xa, xb = sorted((s * 1.84, s * 2.0))
        P.append(bx(f'BWeb{s}', xa, xb, -2, 2, -0.44, 0.0, 'CabH_Gunmetal', bv=0.01))
        xa, xb = sorted((s * 1.76, s * 2.0))
        P.append(bx(f'BFl{s}', xa, xb, -2, 2, -0.50, -0.43, 'CabH_Chrome', bv=0.012))
        P += studs(f'BRiv{s}', [((s * 1.85, y, -0.465), (-s, 0, 0)) for y in (-1.5, -0.5, 0.5, 1.5)], r=0.022, m='CabH_Gold')
    for s in (-1, 1):
        ya, yb = sorted((s * 1.9, s * 2.0))
        P.append(bx(f'Purl{s}', -1.84, 1.84, ya, yb, -0.22, 0.0, 'CabH_ChromeDark', bv=0.008))
    # LED tube panel (runs toward the hatch)
    P.append(bx('LPBack', -0.62, 0.62, -1.25, 1.25, -0.03, 0.0, 'CabH_Chrome', bv=0))
    for s in (-1, 1):
        xa, xb = sorted((s * 0.62, s * 0.70))
        P.append(bx(f'LPx{s}', xa, xb, -1.33, 1.33, -0.18, 0.0, 'CabH_Chrome', bv=0.012))
        ya, yb = sorted((s * 1.25, s * 1.33))
        P.append(bx(f'LPy{s}', -0.62, 0.62, ya, yb, -0.18, 0.0, 'CabH_Chrome', bv=0.012))
    for i, x in enumerate((-0.38, 0.0, 0.38)):
        P.append(C.tube(f'LTube{i}', [(x, -1.18, -0.10), (x, 1.18, -0.10)], 0.045, 'CabH_LedWarm', n=10))
        for s in (-1, 1):
            P.append(C.cyl(f'LEnd{i}{s}', 0.055, 0.08, 'CabH_Gunmetal', (x, s * 1.2, -0.10), rot=(90, 0, 0), bv=0.006, n=10))
    # cable tray along y, glowing pink underside
    tx0, tx1 = 0.98, 1.58
    P += [bx('TBot', tx0, tx1, -2, 2, -0.64, -0.61, 'CabH_ChromeDark', bv=0.005),
          bx('TL', tx0, tx0 + 0.03, -2, 2, -0.64, -0.48, 'CabH_ChromeDark', bv=0.006),
          bx('TR', tx1 - 0.03, tx1, -2, 2, -0.64, -0.48, 'CabH_ChromeDark', bv=0.006)]
    for i, (x, z, r, m) in enumerate(((1.10, -0.55, 0.055, 'CabH_Red'), (1.27, -0.555, 0.05, 'CabH_Blue'), (1.44, -0.56, 0.045, 'CabH_Yellow'),
                                      (1.19, -0.46, 0.045, 'CabH_Rubber'), (1.36, -0.47, 0.04, 'CabH_Teal'))):
        P.append(C.tube(f'TCab{i}', [(x, -2.0, z), (x, 2.0, z)], r, m, n=10))
    for y in (-1.0, 1.0):
        for x in (tx0 + 0.015, tx1 - 0.015):
            P.append(C.cyl(f'Hang{x}{y}', 0.014, 0.62, 'CabH_ChromeDark', (x, y, -0.31), bv=0, n=6))
        P.append(bx(f'HangBar{y}', tx0 - 0.04, tx1 + 0.04, y - 0.025, y + 0.025, -0.68, -0.64, 'CabH_ChromeDark', bv=0.005))
    # pipes along x, passing through the beam webs with collars
    for i, (y, z, r, m) in enumerate(((-1.45, -0.30, 0.075, 'CabH_Copper'), (-1.22, -0.27, 0.05, 'CabH_Chrome'))):
        P.append(C.tube(f'Pipe{i}', [(-2.0, y, z), (2.0, y, z)], r, m, n=12))
        for s in (-1, 1):
            P.append(C.cyl(f'PCol{i}{s}', r + 0.025, 0.06, 'CabH_Gold', (s * 1.81, y, z), rot=(0, 90, 0), bv=0.006, n=12))
        P.append(bx(f'PClamp{i}', -0.03, 0.03, y - r - 0.015, y + r + 0.015, z - r - 0.01, 0.0, 'CabH_ChromeDark', bv=0.004))
    finish(P, 'SvcCeil', ao_dist=0.5, top_z=0.10)


def build_svc_hatch():
    """Service hatch frame around the deck's front opening; front (-y) faces the token sea, back (+y) the deck."""
    Y0, Y1 = -0.28, 0.48          # body depth (footprint with bezels: -0.40..0.60)
    outer = H.upath(7.95, 8.15, 1.0, n=10)
    inner = H.upath(6.5, 6.7, 1.1, n=10)
    P = [K.band('Body', outer, inner, Y0, Y1, 'CabH_ChromeDark', bv=0.03)]
    rim_in = H.upath(7.76, 7.96, 0.82, n=10)
    lip_out = H.upath(6.74, 6.94, 1.34, n=10)
    for side, (d0, d1) in (('F', (-0.40, Y0 + 0.01)), ('B', (Y1 - 0.01, 0.60))):
        P.append(K.band('Rim' + side, outer, rim_in, d0, d1, 'CabH_Chrome', bv=0.025))
        P.append(K.band('Lip' + side, lip_out, inner, d0, d1, 'CabH_Chrome', bv=0.025))
    # hazard-striped reveal liner
    P.append(K.band('Reveal', inner, H.upath(6.46, 6.66, 1.06, n=10), Y0 + 0.02, Y1 - 0.02, 'CabH_Hazard', bv=0))
    # bulbs on both faces between rim and lip; medallions top centre
    mid = H.upath(7.25, 7.45, 1.2, n=10)
    pts = [p for p, _ in H.resample(mid, 0.5)]
    pts = [(p.x, p.y) for p in pts if p.y > 0.55 and not (abs(p.x) < 0.8 and p.y > 7.0)]
    P += bulbs('BulbF', [((x, Y0 - 0.015, z), (0, -1, 0)) for x, z in pts], r=0.08)
    P += bulbs('BulbB', [((x, Y1 + 0.015, z), (0, 1, 0)) for x, z in pts], r=0.08)
    P += K.emblem('Crest', (0.0, Y0 - 0.02, 7.44), 0.44, 0.07, 'CabH_Red', 'CabH_Gold', 'CabH_Chrome')
    for part in K.emblem('CrestB', (0.0, Y0 - 0.02, 7.44), 0.44, 0.07, 'CabH_Red', 'CabH_Gold', 'CabH_Chrome'):
        C.xform(part, rot=(0, 0, 180))
        C.xform(part, loc=(0, Y0 + Y1, 0))
        P.append(part)
    # red enamel inner band behind the bulbs + gold bolt rows along the outer band
    band_o, band_i = H.upath(7.70, 7.90, 0.86, n=10), H.upath(6.80, 7.00, 1.28, n=10)
    P.append(K.band('RedF', band_o, band_i, Y0 - 0.015, Y0 + 0.01, 'CabH_Red', bv=0.006))
    P.append(K.band('RedB', band_o, band_i, Y1 - 0.01, Y1 + 0.015, 'CabH_Red', bv=0.006))
    bpts = [(p.x, p.y) for p, _ in H.resample(H.upath(7.62, 7.82, 0.95, n=10), 0.62) if p.y > 0.7]
    P += studs('RivF', [((x, Y0 - 0.015, z), (0, -1, 0)) for x, z in bpts], r=0.035, seg=6)
    P += studs('RivB', [((x, Y1 + 0.015, z), (0, 1, 0)) for x, z in bpts], r=0.035, seg=6)
    # big hex bolts at the corners, both faces
    for side, y, n in (('F', Y0, (0, -1, 0)), ('B', Y1, (0, 1, 0))):
        P += studs('Bolt' + side, [((sx * 7.45, y, z), n) for sx in (-1, 1) for z in (0.42, 7.72)], r=0.1, m='CabH_Gold', kind='hex')
    # gunmetal feet with hazard caps (walkable side stays flush with the old arch bases)
    for s in (-1, 1):
        xa, xb = sorted((s * 6.42, s * 7.98))
        P.append(bx(f'Foot{s}', xa, xb, -0.40, 0.60, 0.0, 0.42, 'CabH_Gunmetal', bv=0.03, seg=2))
        P.append(bx(f'FootHz{s}', xa + 0.02, xb - 0.02, -0.41, 0.61, 0.30, 0.40, 'CabH_Hazard', bv=0.01))
    # glowing teal LED strips running up the inner lips (both faces)
    for side, y in (('F', -0.405), ('B', 0.605)):
        led = H.upath(6.62, 6.82, 1.22, n=10, u0=0.45)
        P.append(C.tube('Led' + side, [(x, y, z) for x, z in led], 0.022, 'CabH_LedTeal', n=6))
    finish(P, 'SvcHatch', ao_dist=0.7, ground=0.0)


def build_svc_rail():
    """2 m safety rail module (posts at x +-0.5, footprint y -0.10..0.10): candy-yellow top rail over a teal LED,
    chrome posts and mid rails, hazard toe board."""
    P = [
        bx('Toe', -1, 1, -0.07, 0.07, 0.0, 0.16, 'CabH_Hazard', bv=0.012),
        bx('ToeCap', -1, 1, -0.08, 0.08, 0.15, 0.19, 'CabH_Chrome', bv=0.012),
        C.tube('Top', [(-1.0, 0, 1.05), (1.0, 0, 1.05)], 0.052, 'CabH_Yellow', n=14),
        bx('Led', -1, 1, -0.016, 0.016, 0.978, 1.002, 'CabH_LedTeal', bv=0),
        bx('LedHood', -1, 1, -0.03, 0.03, 0.996, 1.03, 'CabH_ChromeDark', bv=0.006),
        C.tube('Mid', [(-1.0, 0, 0.72), (1.0, 0, 0.72)], 0.026, 'CabH_Chrome', n=10),
        C.tube('Low', [(-1.0, 0, 0.42), (1.0, 0, 0.42)], 0.026, 'CabH_Chrome', n=10),
    ]
    for s in (-1, 1):
        x = s * 0.5
        P += [C.cyl(f'Post{s}', 0.04, 0.84, 'CabH_Chrome', (x, 0, 0.19 + 0.42), bv=0, n=12),
              C.cyl(f'PostFoot{s}', 0.075, 0.07, 'CabH_Chrome', (x, 0, 0.225), bv=0.015, n=12),
              C.cyl(f'PostRing{s}', 0.055, 0.05, 'CabH_Yellow', (x, 0, 0.32), bv=0.01, n=12)]
        for z in (0.42, 0.72):
            P.append(C.sphere(f'Joint{s}{z}', 0.048, 'CabH_ChromeDark', (x, 0, z), u=10, v=6))
    finish(P, 'SvcRail', ao_dist=0.4, ground=0.0)


# =========================================================================================
PIECES = [('BonusWheelFrame', build_wheel_frame), ('BonusWheelDisc', build_wheel_disc), ('DropChute', build_drop_chute),
          ('PayoutSlot', build_payout),
          ('SvcWall', lambda: build_svc_wall('SvcWall', 'plain')),
          ('SvcWallA', lambda: build_svc_wall('SvcWallA', 'posters')),
          ('SvcWallB', lambda: build_svc_wall('SvcWallB', 'junction')),
          ('SvcWallBreaker', lambda: build_svc_wall('SvcWallBreaker', 'breaker')),
          ('SvcFloor', build_svc_floor), ('SvcCeil', build_svc_ceil), ('SvcHatch', build_svc_hatch), ('SvcRail', build_svc_rail)]

if __name__ == '__main__':
    C.write_palette()
    for name, fn in PIECES:
        if want(name):
            C.reset()
            fn()
    TEX = os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures')
    print('[cabh] triangle budget report:')
    for k, v in K.TRI_LOG.items():
        print(f'[cabh]   {k:24s} {v:7d}')
    print('[cabh] extents in front space (x, up, front=Unity local +Z):')
    for k, (xr, ur, fr) in EXTENTS.items():
        print(f'[cabh]   {k:24s} x {xr[0]:+.3f}..{xr[1]:+.3f}  y {ur[0]:+.3f}..{ur[1]:+.3f}  z {fr[0]:+.3f}..{fr[1]:+.3f}')
    for t in ('WheelFace.png', 'PayoutSign.png', 'ArcadeWall.png', 'DeckGraphics.png', 'HazardStripes.png', 'PosterCoinComet.png', 'PosterStarBlaster.png'):
        if not os.path.exists(os.path.join(TEX, t)):
            print(f'[cabh] NOTE texture not found yet (referenced by name): {t}')
    print('Cabinet hero pieces built.')
