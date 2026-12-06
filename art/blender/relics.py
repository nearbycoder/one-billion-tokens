"""10 hero collectible Arcade Relics for One Billion Tokens (buried in the token pile).

Each relic is a chunky, highly readable little object (~25-40 cm) that pairs gold/chrome with a
strong non-gold accent (cherry, teal, royal purple, neon) so it never vanishes into the gold pile.
Exports game/Assets/Art/Models/Props/Relic_<id>.fbx (object name Relic_<id>, pivot bottom centre,
front -Y). Materials come from pal_lobby.py. Budget <= 4k tris each.
Run: blender -b --factory-startup -P art/blender/relics.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh, bpy
from mathutils import Vector
import common as C
import kit_lobby as K


def gem(name, r, m, loc, rot=(0, 0, 0), n=6):
    """Faceted cut gem (table top, pavilion point), local +Z up."""
    return K.lathe(name, [(0, r * 0.55), (r * 0.62, r * 0.55), (r, r * 0.1), (r * 0.9, 0.0), (0, -r * 0.75)], m, loc=loc, rot=rot, n=n, angle=5)


def ribbon(name, pts_yz, w, t, m, x=0.0):
    """Swept flat strip (width w along X, thickness t) following a (y, z) polyline."""
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    rings = []
    P = [Vector((0, y, z)) for (y, z) in pts_yz]
    for i, p in enumerate(P):
        a = P[max(0, i - 1)]
        b = P[min(len(P) - 1, i + 1)]
        tng = (b - a).normalized()
        nrm = Vector((0, -tng.z, tng.y))  # up-ish normal in the YZ plane
        if nrm.z < 0:
            nrm = -nrm
        ring = []
        for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            ring.append(bm.verts.new((x + sx * w / 2, p.y + nrm.y * sn * t / 2, p.z + nrm.z * sn * t / 2)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    C.bevel(o, min(0.0015, t * 0.3), 1, 40)
    return C.smooth(o, 40)


def resample(pts, step):
    """Even arc-length resampling of a 2D polyline."""
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out, j = [], 0
    n = int(cum[-1] / step)
    for i in range(n + 1):
        d = i * step
        while j < len(cum) - 2 and cum[j + 1] < d:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        f = min(1.0, max(0.0, (d - cum[j]) / seg))
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


# -------------------------------------------------------------------------------- 0 joystick
def r_joystick():
    P = []
    z0 = 0.008
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(C.cyl(f'Foot{sx}{sy}', 0.018, 0.01, 'Rubber_Dark', (sx * 0.12, sy * 0.07, 0.005), bv=0.003, seg=1, n=10))
    P.append(K.slab('Base', 0.32, 0.22, 0.075, 0.045, 'Lobby_CabRed', loc=(0, 0, z0), bv=0.014, seg=3))
    top = z0 + 0.075
    P.append(K.slab('TopPlate', 0.29, 0.19, 0.008, 0.035, 'Lobby_Cream', loc=(0, 0, top - 0.002), bv=0.003, seg=1))
    P.append(K.slab('TopStripe', 0.29, 0.026, 0.0085, 0.006, 'Lobby_Teal', loc=(0, 0.062, top - 0.0015), bv=0.002, seg=1, cseg=1))
    top += 0.006
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(K.stud(f'Screw{sx}{sy}', 0.009, 'Lobby_Brass', loc=(sx * 0.122, sy * 0.072, top), n=8))
    sx0 = -0.055
    P.append(K.lathe('Boot', [(0, 0.03), (0.013, 0.03), (0.022, 0.016), (0.042, 0.004), (0.046, 0.0), (0, 0.0)], 'Lobby_BlackGloss', loc=(sx0, 0, top), n=20))
    P.append(C.cyl('Shaft', 0.011, 0.13, 'Lobby_BlackGloss', (sx0, 0, top + 0.09), bv=0.002, seg=1, n=12))
    P.append(C.sphere('Ball', 0.062, 'Lobby_Gold', (sx0, 0, top + 0.205), u=28, v=18))
    P.extend(K.button('BtnA', 0.022, 'Lobby_BtnRed', 'Lobby_BlackGloss', loc=(0.075, -0.035, top), n=18))
    P.extend(K.button('BtnB', 0.022, 'Lobby_BtnTeal', 'Lobby_BlackGloss', loc=(0.08, 0.04, top), n=18))
    # front badge
    P.append(K.panel('Badge', 0.09, 0.03, 0.006, 0.012, 'Lobby_Brass', loc=(0, -0.112, z0 + 0.04), bv=0.002, seg=1))
    return P


# -------------------------------------------------------------------------------- 1 tickets
def r_tickets():
    P = []
    cz = 0.128
    P.append(C.cyl('Roll', 0.104, 0.118, 'Lobby_TicketRed', (0, 0, cz), rot=(0, 90, 0), bv=0.004, seg=1, n=36))
    for sx in (-1, 1):
        P.append(C.cyl(f'RollEdge{sx}', 0.1045, 0.008, 'Lobby_Cream', (sx * 0.047, 0, cz), rot=(0, 90, 0), bv=0, n=36))
        # brass spool flange with rolled lip
        P.append(K.lathe(f'Flange{sx}', [(0.02, -0.007), (0.122, -0.007), (0.13, -0.002), (0.13, 0.003), (0.122, 0.007), (0.02, 0.007)],
                         'Lobby_Brass', loc=(sx * 0.067, 0, cz), rot=(0, 90, 0), n=36, closed=True))
        P.append(K.lathe(f'Hub{sx}', [(0, 0.026), (0.022, 0.024), (0.034, 0.012), (0.036, 0.0), (0, 0.0)], 'Lobby_BrassDk',
                         loc=(sx * 0.074, 0, cz), rot=(0, sx * 90, 0), n=20))
        st = K.prism(f'HubStar{sx}', K.star(0.028, 0.012), 'x', 0, sx * 0.006, 'Lobby_BtnRed', bv=0.0)
        C.xform(st, (sx * 0.099, 0, cz))
        P.append(st)
        for k in range(6):
            a = math.radians(60 * k + 30)
            P.append(K.stud(f'Rivet{sx}{k}', 0.007, 'Lobby_BrassDk', loc=(sx * 0.075, 0.09 * math.cos(a), cz + 0.09 * math.sin(a)), rot=(0, sx * 90, 0), n=6))
    # ticket strip unrolling from the front of the roll down onto the floor
    path = K.bez((-0.104, cz), (-0.108, 0.07), (-0.12, 0.012), (-0.18, 0.005), 8)
    path += K.bez((-0.18, 0.005), (-0.24, 0.0), (-0.27, 0.03), (-0.32, 0.028), 6, include_start=False)
    path += K.bez((-0.32, 0.028), (-0.36, 0.026), (-0.38, 0.004), (-0.43, 0.006), 6, include_start=False)
    pts = resample(path, 0.004)
    tl = 0.058
    gap = 0.004
    per = int(tl / 0.004)
    k = 0
    idx = 0
    while idx + per < len(pts):
        seg = pts[idx:idx + per]
        P.append(ribbon(f'Ticket{k}', seg, 0.108, 0.004, 'Lobby_TicketRed' if k % 2 == 0 else 'Lobby_BtnPink'))
        mid = seg[len(seg) // 2]
        a, b = seg[max(0, len(seg) // 2 - 2)], seg[min(len(seg) - 1, len(seg) // 2 + 2)]
        tilt = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        st = K.prism(f'TStar{k}', K.star(0.018, 0.0078, 5, 0), 'z', 0.0, 0.0012, 'Lobby_Cream')
        C.xform(st, (0, mid[0], mid[1] + 0.0016), (tilt if b[0] > a[0] else tilt - 180, 0, 0))
        P.append(st)
        k += 1
        idx += per + int(gap / 0.004)
    P.append(C.cyl('Axle', 0.014, 0.2, 'Lobby_Steel', (0, 0, cz), rot=(0, 90, 0), bv=0.002, seg=1, n=12))
    return P


# -------------------------------------------------------------------------------- 2 cartridge
def r_cartridge():
    P = []
    W, D, Hc = 0.24, 0.056, 0.30
    shell = K.fillet([(-W / 2, 0.03), (W / 2, 0.03), (W / 2, Hc - 0.045), (W / 2 - 0.045, Hc), (-W / 2 + 0.045, Hc), (-W / 2, Hc - 0.045)],
                     [0.01, 0.01, 0.012, 0.012, 0.012, 0.012], 3)
    P.append(K.prism('Shell', shell, 'y', -D / 2, D / 2, 'Lobby_Gold', bv=0.008, seg=2))
    P.append(C.box('Connector', (W - 0.05, D - 0.016, 0.034), 'Lobby_BlackGloss', (0, 0, 0.017), bv=0.004, seg=1))
    for k in range(9):
        x = -0.072 + k * 0.018
        for sy in (-1, 1):
            P.append(C.box(f'Pin{k}{sy}', (0.009, 0.002, 0.022), 'Lobby_Gold', (x, sy * (D / 2 - 0.008), 0.015), bv=0))
    # recessed label bezel + UV-mapped COIN COMET label art
    lw, lh = 0.19, 0.147
    lz = 0.165
    P.append(K.frame('LabelBezel', K.rrect(lw + 0.022, lh + 0.022, 0.014, 3), K.rrect(lw, lh, 0.006, 3), 'Lobby_BlackGloss', 0.006,
                     inner_depth=0.004, loc=(0, -D / 2 - 0.004, lz)))
    P.append(K.uv_plane('Label', lw, lh, 'Lobby_CartLabel', uvr=(0.0, 0.43, 1.0, 1.0), loc=(0, -D / 2 - 0.0005, lz)))
    # grip ridges + red competition band
    for k in range(5):
        P.append(C.box(f'Ridge{k}', (0.13, 0.007, 0.007), 'Lobby_Gold', (0, -D / 2 - 0.002, 0.255 + k * 0.009), bv=0.002, seg=1))
    P.append(K.panel('Band', 0.20, 0.024, 0.006, 0.008, 'Lobby_BtnRed', loc=(0, -D / 2 - 0.002, 0.065), bv=0.002, seg=1))
    for sx in (-1, 1):
        P.append(K.panel(f'BackBand{sx}', 0.06, 0.20, 0.006, 0.012, 'Lobby_BtnRed', loc=(sx * 0.06, D / 2 + 0.002, 0.15), bv=0.002, seg=1))
    return P


# -------------------------------------------------------------------------------- 3 bumper
def r_bumper():
    P = []
    P.append(K.lathe('Base', [(0, 0.022), (0.14, 0.022), (0.155, 0.014), (0.158, 0.004), (0.152, 0.0), (0, 0.0)], 'Lobby_Chrome', n=40))
    P.append(K.lathe('Skirt', [(0, 0.05), (0.118, 0.05), (0.13, 0.04), (0.132, 0.022), (0, 0.022)], 'Lobby_BtnCream', n=36))
    P.append(K.lathe('Body', [(0, 0.135), (0.085, 0.135), (0.085, 0.05), (0, 0.05)], 'Lobby_LitAmber', n=32))
    P.append(C.torus('Ring', 0.098, 0.012, 'Lobby_Chrome', (0, 0, 0.08), n=40, k=10))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        P.append(C.cyl(f'Rod{k}', 0.006, 0.07, 'Lobby_Chrome', (0.098 * math.cos(a), 0.098 * math.sin(a), 0.055), bv=0, n=8))
    P.append(K.lathe('Cap', [(0, 0.205), (0.05, 0.203), (0.095, 0.192), (0.118, 0.172), (0.124, 0.152), (0.118, 0.135), (0, 0.135)], 'Lobby_BtnRed', n=36))
    P.append(K.prism('CapStar', K.star(0.07, 0.03), 'z', 0.2015, 0.2075, 'Lobby_BtnCream', bv=0.0015))
    P.append(K.lathe('CapBolt', [(0, 0.214), (0.01, 0.212), (0.014, 0.205), (0, 0.2)], 'Lobby_Chrome', n=12))
    return P


# -------------------------------------------------------------------------------- 4 headset
def r_headset():
    P = []
    cz = 0.095
    for sx, nm in ((-1, 'L'), (1, 'R')):
        cx = sx * 0.13
        rot = (0, sx * 90, 0)
        P.append(K.lathe(f'Cup{nm}', [(0, 0.0), (0.078, 0.0), (0.092, 0.012), (0.096, 0.034), (0.088, 0.056), (0.055, 0.068), (0, 0.07)],
                         'Lobby_Teal', loc=(cx, 0, cz), rot=rot, n=22))
        P.append(C.torus(f'Cushion{nm}', 0.066, 0.024, 'Lobby_BlackMatte', (cx - sx * 0.006, 0, cz), rot=(0, 90, 0), n=22, k=8))
        P.append(C.torus(f'CapRing{nm}', 0.05, 0.007, 'Lobby_NeonPink', (cx + sx * 0.064, 0, cz), rot=(0, 90, 0), n=22, k=5))
        st = K.prism(f'CapStar{nm}', K.star(0.03, 0.013), 'x', 0, sx * 0.006, 'Lobby_Cream', bv=0.001)
        C.xform(st, (cx + sx * 0.068, 0, cz))
        P.append(st)
        # yoke fork (outside the cup shell) + slider up into the band
        fx = cx + sx * 0.035
        fork = [(fx, 0.106 * math.cos(math.radians(a)), cz + 0.106 * math.sin(math.radians(a))) for a in range(0, 181, 20)]
        P.append(C.tube(f'Yoke{nm}', fork, 0.0065, 'Lobby_Steel', n=6))
        for yy in (-0.106, 0.106):
            P.append(C.sphere(f'Pivot{nm}{yy}', 0.011, 'Lobby_Steel', (fx, yy, cz), u=10, v=8))
        P.append(C.tube(f'Slider{nm}', [(fx, 0, cz + 0.106), (fx - sx * 0.008, 0, cz + 0.13), (sx * 0.142, 0, cz + 0.155)], 0.008, 'Lobby_Steel', n=8))
    # padded headband arc
    band = []
    for k in range(15):
        a = math.radians(16 + 148 * k / 14)
        band.append((0.145 * math.cos(a), 0, cz + 0.12 + 0.11 * math.sin(a)))
    P.append(C.tube('Band', band, 0.022, 'Lobby_CabPink', n=10))
    stitch = [(x, -0.0215, z) for (x, _, z) in band[2:-2]]
    P.append(C.tube('BandStitch', stitch, 0.003, 'Lobby_Cream', n=5))
    # mic boom with foam tip + lit tally lamp
    boom = [(-0.17, -0.03, cz - 0.01), (-0.17, -0.09, cz - 0.03), (-0.13, -0.15, cz - 0.05), (-0.07, -0.18, cz - 0.05)]
    P.append(C.tube('Boom', boom, 0.006, 'Lobby_BlackGloss', n=8))
    P.append(C.sphere('Foam', 0.02, 'Lobby_BlackMatte', (-0.06, -0.185, cz - 0.05), scale=(1.3, 1, 1), u=14, v=10))
    P.append(C.sphere('Tally', 0.008, 'Lobby_LitRed', (-0.17, -0.035, cz + 0.006), u=10, v=6))
    return P


# -------------------------------------------------------------------------------- 5 neon
def r_neon():
    P = []
    P.append(K.slab('Transformer', 0.26, 0.11, 0.06, 0.022, 'Lobby_BlackMatte', bv=0.008, seg=2))
    P.append(K.slab('TrimBand', 0.264, 0.114, 0.012, 0.024, 'Lobby_Brass', loc=(0, 0, 0.044), bv=0.003, seg=1))
    P.append(K.lathe('Knob', [(0, 0.018), (0.014, 0.017), (0.016, 0.0), (0, 0.0)], 'Lobby_Brass', loc=(0.09, -0.055, 0.026), rot=(90, 0, 0), n=12))
    P.append(C.sphere('OnLamp', 0.008, 'Lobby_LitRed', (-0.09, -0.056, 0.026), u=10, v=6))
    pc = 0.06 + 0.165
    P.append(K.panel('Plate', 0.34, 0.31, 0.022, 0.05, 'Lobby_Navy', loc=(0, 0.015, pc), bv=0.005))
    P.append(K.frame('PlateFrame', K.rrect(0.36, 0.33, 0.06, 4), K.rrect(0.32, 0.29, 0.04, 4), 'Lobby_Brass', 0.03, inner_depth=0.02, loc=(0, -0.002, pc)))
    star = K.fillet(K.star(0.12, 0.052, 5, 90), 0.014, 3)
    P.append(C.xform(K.tube_poly('StarTube', star, 'y', -0.03, 0.011, 'Lobby_NeonPink', n=8, closed=True), (0, 0, pc)))
    P.append(C.xform(K.tube_poly('Halo', K.circle(0.034, 20), 'y', -0.026, 0.0075, 'Lobby_NeonTeal', n=6, closed=True), (0, 0, pc)))
    # standoff clips at the star tips
    for k in range(5):
        a = math.radians(90 + 72 * k)
        P.append(C.cyl(f'Standoff{k}', 0.006, 0.03, 'Lobby_Steel', (0.1 * math.cos(a), -0.012, pc + 0.1 * math.sin(a)), rot=(90, 0, 0), bv=0, n=8))
    for sx in (-1, 1):
        P.append(C.cyl(f'Lead{sx}', 0.005, 0.07, 'Lobby_BlackGloss', (sx * 0.035, -0.012, 0.085), bv=0, n=6))
    return P


# -------------------------------------------------------------------------------- 6 key
def r_key():
    P = []
    T = 0.036
    bx = -0.105
    P.append(K.lathe('Bow', [(0.046, 0.005), (0.052, 0.0), (0.076, 0.0), (0.084, 0.008), (0.084, T - 0.008), (0.076, T), (0.052, T), (0.046, T - 0.005)],
                     'Lobby_Gold', loc=(bx, 0, 0), n=36, closed=True))
    P.append(K.lathe('Enamel', [(0, T - 0.01), (0.048, T - 0.01), (0.048, 0.006), (0, 0.006)], 'Lobby_BtnTeal', loc=(bx, 0, 0), n=28))
    P.append(K.prism('BowStar', K.star(0.04, 0.017, 5, 90), 'z', T - 0.011, T - 0.003, 'Lobby_Gold', bv=0.0015, loc=(bx, 0, 0)))
    P.append(gem('Gem', 0.011, 'Lobby_NeonPink', (bx, 0, T - 0.002)))
    for k in range(3):  # crown bumps on the bow
        a = math.radians(180 + (k - 1) * 32)
        P.append(C.sphere(f'Bead{k}', 0.012, 'Lobby_Gold', (bx + 0.088 * math.cos(a), 0.088 * math.sin(a), T / 2), u=12, v=8))
    sx0, sx1 = bx + 0.08, 0.215
    P.append(C.cyl('Shaft', 0.016, sx1 - sx0, 'Lobby_Gold', ((sx0 + sx1) / 2, 0, T / 2), rot=(0, 90, 0), bv=0.003, seg=1, n=16))
    for k, xx in enumerate((sx0 + 0.012, sx0 + 0.036)):
        P.append(C.torus(f'Collar{k}', 0.018, 0.006, 'Lobby_Gold', (xx, 0, T / 2), rot=(0, 90, 0), n=16, k=6))
    P.append(C.torus('RedBand', 0.0175, 0.0045, 'Lobby_BtnRed', (sx0 + 0.024, 0, T / 2), rot=(0, 90, 0), n=16, k=6))
    bit = [(0.14, 0.006), (0.215, 0.006), (0.215, -0.075), (0.198, -0.075), (0.198, -0.052), (0.182, -0.052), (0.182, -0.075),
           (0.165, -0.075), (0.165, -0.042), (0.152, -0.042), (0.152, -0.062), (0.14, -0.062)]
    P.append(K.prism('Bit', bit, 'z', 0.005, T - 0.005, 'Lobby_Gold', bv=0.002, seg=1))
    P.append(C.sphere('TipCap', 0.019, 'Lobby_Gold', (sx1, 0, T / 2), u=14, v=10))
    return P


# -------------------------------------------------------------------------------- 7 chip
def chip(tag, R, T, z, body, rim, inserts, rot=0.0, off=(0, 0), hero=False):
    P = []
    ox, oy = off
    P.append(K.lathe(f'Chip{tag}', [(0, T), (R - 0.01, T), (R, T - 0.008), (R, 0.008), (R - 0.01, 0.0), (0, 0.0)], body, loc=(ox, oy, z), n=40, angle=50))
    for k in range(8):
        a = math.radians(rot + 45 * k)
        P.append(C.box(f'Insert{tag}{k}', (0.008, 0.044, T - 0.014), inserts, (ox + (R - 0.002) * math.cos(a), oy + (R - 0.002) * math.sin(a), z + T / 2),
                       rot=(0, 0, math.degrees(a)), bv=0.002, seg=1))
    P.append(K.lathe(f'Rim{tag}', [(R - 0.045, T + 0.0025), (R - 0.016, T + 0.0025), (R - 0.016, T - 0.001), (R - 0.045, T - 0.001)], rim,
                     loc=(ox, oy, z), n=40, closed=True))
    if hero:
        P.append(K.lathe(f'Medal{tag}', [(0, T + 0.009), (0.078, T + 0.009), (0.086, T + 0.004), (0.086, T - 0.001), (0, T - 0.001)], 'Lobby_Royal', loc=(ox, oy, z), n=36))
        P.append(K.prism(f'Star{tag}', K.star(0.062, 0.027, 5, 90 + rot), 'z', T + 0.008, T + 0.016, 'Lobby_Gold', bv=0.002, loc=(ox, oy, z)))
        P.append(C.torus(f'Glow{tag}', R - 0.03, 0.0035, 'Lobby_NeonPink', (ox, oy, z + T + 0.003), n=40, k=5))
    return P


def r_chip():
    P = []
    P += chip('A', 0.15, 0.042, 0.0, 'Lobby_Royal', 'Lobby_Cream', 'Lobby_Cream', rot=10, off=(0.02, 0.015))
    P += chip('B', 0.15, 0.042, 0.042, 'Lobby_BtnPink', 'Lobby_Cream', 'Lobby_Cream', rot=30, off=(-0.012, -0.006))
    P += chip('C', 0.158, 0.05, 0.084, 'Lobby_Chrome', 'Lobby_Royal', 'Lobby_Royal', rot=0, off=(0.0, 0.0), hero=True)
    return P


# -------------------------------------------------------------------------------- 8 trophy
def r_trophy():
    P = []
    P.append(K.slab('Plinth', 0.19, 0.19, 0.04, 0.02, 'Lobby_BlackGloss', bv=0.008, seg=2))
    P.append(K.slab('Plinth2', 0.15, 0.15, 0.05, 0.016, 'Lobby_Burgundy', loc=(0, 0, 0.04), bv=0.008, seg=2))
    P.append(K.panel('Plaque', 0.10, 0.03, 0.006, 0.006, 'Lobby_Brass', loc=(0, -0.076, 0.065), bv=0.002, seg=1))
    s = 1.12
    z0 = 0.09 - 0.058 * s
    P.append(K.lathe('Cup', [(0, 0.058), (0.04, 0.058), (0.042, 0.064), (0.014, 0.086), (0.012, 0.11), (0.028, 0.12), (0.014, 0.132), (0.02, 0.145),
                             (0.068, 0.168), (0.085, 0.215), (0.088, 0.262), (0.08, 0.27), (0.072, 0.262), (0, 0.224)],
                     'Lobby_Gold', loc=(0, 0, z0), scale=(s, s, s), n=28, angle=50))
    for sx in (-1, 1):
        pts = []
        for k in range(10):
            a = math.radians(-75 + 150 * k / 9)
            pts.append((sx * s * (0.082 + 0.042 * math.cos(a)), 0, z0 + s * (0.21 + 0.045 * math.sin(a))))
        P.append(C.tube(f'Handle{sx}', pts, 0.009 * s, 'Lobby_Gold', n=8))
    st = K.prism('Star', K.star(0.04, 0.017), 'y', -0.008, 0.0, 'Lobby_BtnRed', bv=0.0015)
    C.xform(st, (0, -0.086 * s, z0 + 0.212 * s))
    P.append(st)
    P.append(C.torus('LipBand', 0.084 * s, 0.004, 'Lobby_Gold', (0, 0, z0 + 0.25 * s), n=28, k=6))
    return P


# -------------------------------------------------------------------------------- 9 founder
def r_founder():
    P = []
    R, T = 0.17, 0.052
    h = T / 2
    prof = [(0, h - 0.009), (R - 0.032, h - 0.009), (R - 0.024, h), (R - 0.006, h), (R, h - 0.007), (R, -h + 0.007), (R - 0.006, -h),
            (R - 0.024, -h), (R - 0.032, -h + 0.009), (0, -h + 0.009)]
    rot = (90, 0, 0)
    loc = (0, 0, R)
    P.append(K.lathe('Coin', prof, 'Lobby_Gold', loc=loc, rot=rot, n=40, angle=40))
    crown = [(-0.06, -0.035), (0.06, -0.035), (0.06, -0.005), (0.075, 0.045), (0.035, 0.012), (0.0, 0.06), (-0.035, 0.012), (-0.075, 0.045), (-0.06, -0.005)]
    for side, sy in (('F', -1), ('B', 1)):
        face = sy * (h - 0.009)
        # enamel ring + gold dots
        ring = K.lathe(f'Enamel{side}', [(0.0, 0.0035), (0.132, 0.0035), (0.134, 0.0), (0.0, 0.0)], 'Lobby_Royal', n=32)
        C.xform(ring, (0, face, R), (90 if sy < 0 else -90, 0, 0))
        P.append(ring)
        for k in range(12):
            a = math.radians(15 + 30 * k)
            P.append(K.stud(f'Dot{side}{k}', 0.0065, 'Lobby_Gold', loc=(0.115 * math.cos(a), face + sy * 0.0035, R + 0.115 * math.sin(a)),
                            rot=(90 if sy < 0 else -90, 0, 0), n=6))
        cr = K.prism(f'Crown{side}', K.fillet(crown, [0.004] * 9, 2), 'y', 0.0, sy * 0.012, 'Lobby_Gold', bv=0.002, seg=1)
        C.xform(cr, (0, face + sy * 0.003, R - 0.005))
        P.append(cr)
        band = K.prism(f'CrownBand{side}', K.rrect(0.13, 0.022, 0.006, 2), 'y', 0.0, sy * 0.016, 'Lobby_Gold', bv=0.002, seg=1)
        C.xform(band, (0, face + sy * 0.003, R - 0.04))
        P.append(band)
        for k, (gx, gz, gm) in enumerate(((-0.075, 0.045, 'Lobby_NeonTeal'), (0.0, 0.06, 'Lobby_LitRed'), (0.075, 0.045, 'Lobby_NeonTeal'))):
            P.append(C.sphere(f'Tip{side}{k}', 0.011, gm, (gx, face + sy * 0.008, R - 0.005 + gz), u=10, v=8))
        for k, gx in enumerate((-0.038, 0.0, 0.038)):
            P.append(gem(f'BandGem{side}{k}', 0.009, 'Lobby_NeonPink' if k == 1 else 'Lobby_LitRed', (gx, face + sy * 0.016, R - 0.04),
                         rot=(90 if sy < 0 else -90, 0, 0)))
    return P


BUILDERS = {
    'joystick': r_joystick, 'tickets': r_tickets, 'cartridge': r_cartridge, 'bumper': r_bumper, 'headset': r_headset,
    'neon': r_neon, 'key': r_key, 'chip': r_chip, 'trophy': r_trophy, 'founder': r_founder,
}


def make(rid):
    return K.assemble(BUILDERS[rid](), f'Relic_{rid}', ao_dist=0.2, ground=0.0)


if __name__ == '__main__':
    report = []
    for rid in BUILDERS:
        C.reset()
        o = make(rid)
        K.export_fbx(o, f'Props/Relic_{rid}.fbx')
        report.append((rid, K.tri_count(o), tuple(round(d, 3) for d in o.dimensions)))
    C.write_palette()
    for rid, t, d in report:
        print(f'RELIC {rid}: {t} tris, size {d}')
