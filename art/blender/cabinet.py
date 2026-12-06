"""COIN-PUSHER COLOSSUS structure kit (prefix Cab_) -> game/Assets/Art/Models/Env/Cab_<Name>.fbx

Premium toy-like hard surface: mirror chrome, glossy candy enamel, chase-light bulbs, bold chevrons.
Layout contract: docs/LEVEL_SPEC.md. Dimensions/pivots below are quoted in UNITY local terms.

Axis note (existing pipeline, verified against vault.py's Stair + VaultLayout.FloorAt): a Blender point
(x, y, z) imports into Unity as (-x, z, -y). So in this file the Unity front (+Z) is Blender -Y,
Unity up is Blender +Z, and Unity local +X is Blender -X (only matters for the ramp).

Run:  blender -b --factory-startup -P art/blender/cabinet.py                 (all pieces)
      blender -b --factory-startup -P art/blender/cabinet.py -- Cab_Riser     (name prefixes)"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import common as C
import kit_env as K
import kit_cab as KC
from kit_cab import bx

ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def want(name):
    return not ONLY or any(name.startswith(o) for o in ONLY)


CHASE = ('Cab_Bulb', 'Cab_BulbAmber')


def back_cull(y_back, floor=True, top=None):
    """Cull +Y faces at/behind the hidden back plane, floor-resting -Z faces and (optionally) +Z roof faces."""
    def pred(c, n):
        if n.y > 0.95 and c.y >= y_back - 1e-3:
            return True
        if floor and n.z < -0.95 and c.z <= 1e-3:
            return True
        if top is not None and n.z > 0.95 and c.z >= top - 1e-3:
            return True
        return False
    return pred


# =========================================================================================
# 1. DECK TILES — 2 x 2 m, top at y = 0 (pivot top-centre), 0.3 m thick. ~1,000 instances.
#    DeckGraphics.png UV-mapped once per tile (chevrons point to Unity +Z = downhill), tinted per
#    shelf, plus a thin accent border (S6: gold) so the 2 m grid reads under the tokens.
# =========================================================================================
def build_deck(l):
    B = 0.035
    cs = [-1.0, -1.0 + B, 1.0 - B, 1.0]
    verts, idx = [], {}
    for i, x in enumerate(cs):
        for j, y in enumerate(cs):
            idx[i, j] = len(verts)
            verts.append((x, y, 0.0))
    faces, fm, uvs = [], [], []

    def uvof(v):
        # u grows toward Unity +X (Blender -X), v grows toward Unity +Z (Blender -Y): chevrons point downhill
        return ((1.0 - v[0]) * 0.5, (1.0 - v[1]) * 0.5)
    for i in range(3):
        for j in range(3):
            f = [idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]]
            faces.append(f)
            fm.append(0 if (i == 1 and j == 1) else 1)
            uvs.append([uvof(verts[k]) for k in f])
    ring = [idx[i, 0] for i in range(4)] + [idx[3, j] for j in range(1, 4)] + [idx[i, 3] for i in (2, 1, 0)] + [idx[0, j] for j in (2, 1)]
    bot = []
    for k in ring:
        x, y, _ = verts[k]
        bot.append(len(verts))
        verts.append((x, y, -0.3))
    n = len(ring)
    for a in range(n):
        b = (a + 1) % n
        f = [ring[a], bot[a], bot[b], ring[b]]
        faces.append(f)
        fm.append(1)
        uvs.append([(0.0, 0.0)] * 4)
    border = 'Cab_Gold' if l == 5 else f'Cab_Accent{l}'
    o = KC.mesh_obj(f'Cab_Deck{l}', verts, faces, [f'Cab_Deck{l}', border], fm, uvs, smooth_angle=30)
    KC.finish([o], f'Cab_Deck{l}', f'Env/Cab_Deck{l}.fbx', 200, ao_dist=0.3)


# =========================================================================================
# 2/3. RISERS — 8 m wide (x +-4), 4.5 m tall; pivot at bottom-centre of the FRONT face (z = 0),
#      body back to z = -0.6. Neutral chrome / navy enamel (used on every shelf).
#      Bay: open 1.7 m pusher slot (dark interior, back plate at z = -4.3, guide rails).
#      Lip: rounded chrome bumper, top at y = 4.55, overhang 0.25 m (+Z).
# =========================================================================================
SLOT = 1.70
LINTEL = [(0.02, 1.70), (-0.035, 1.70), (-0.07, 1.725), (-0.088, 1.775), (-0.088, 1.905), (-0.07, 1.955), (-0.035, 1.98), (0.02, 1.98)]
RAIL_LO = [(0.02, 2.28), (-0.045, 2.28), (-0.065, 2.295), (-0.065, 2.345), (-0.045, 2.36), (0.02, 2.36)]
RAIL_HI = [(0.02, 3.64), (-0.06, 3.64), (-0.085, 3.66), (-0.085, 3.70), (-0.06, 3.72), (0.02, 3.72)]
# Lip profile (Blender y, z): y = -Unity z. Top 4.55, front-most y = -0.25 (0.25 m overhang). Back tail sits on
# the upper deck (deck top = 4.5) so tokens slide over a smooth 5 cm hump.
LIP = [(0.36, 4.503), (0.22, 4.528), (0.09, 4.547), (-0.02, 4.55), (-0.11, 4.542), (-0.172, 4.522), (-0.215, 4.49),
       (-0.24, 4.448), (-0.25, 4.40), (-0.25, 4.33), (-0.242, 4.275), (-0.218, 4.222), (-0.18, 4.178), (-0.13, 4.146),
       (-0.07, 4.128), (0.0, 4.12), (0.02, 4.06), (0.36, 4.06)]
LIP_STRIPE = 4.40   # thin gold pinstripe line height on the lip nose


def riser_upper(P, band_mat):
    """Everything above the slot: lintel, band, framed panels with rivets, chase bulbs, seam posts, lip."""
    P.append(K.molding('Lintel', LINTEL, -4, 4, 'Cab_Chrome', smooth=50))
    P.append(bx('Band', -4, 4, -0.03, 0.05, 1.98, 2.28, band_mat, bv=0))
    P.append(K.molding('RailLo', RAIL_LO, -4, 4, 'Cab_Chrome', smooth=50))
    P.append(K.dice(bx('Body', -4, 4, 0.0, 0.6, 1.78, 4.15, 'Cab_ChromeSatin', bv=0), sx=2.0, sz=1.2))
    # three framed panels
    for k, cx in enumerate((-2.6, 0.0, 2.6)):
        P += KC.frame(f'Frm{k}', cx, 3.0, 2.3, 1.10, 0.075, -0.065, 0.0, 'Cab_Chrome', bv=0.012)
        if k == 1:
            P.append(bx('PanC', cx - 1.075, cx + 1.075, -0.03, 0.0, 2.52, 3.48, 'Cab_EnamelCream', bv=0.006))
            # gold token medallion (rolled rim, recessed field, raised star) flanked by two lamps
            P.append(C.cyl('MedRing', 0.40, 0.05, 'Cab_Gold', (cx, -0.045, 3.0), rot=(90, 0, 0), bv=0.012, seg=1, n=20))
            P.append(C.cyl('MedDisc', 0.33, 0.03, 'Cab_EnamelNavy', (cx, -0.06, 3.0), rot=(90, 0, 0), bv=0.0, n=20))
            P.append(K.prism('MedStar', K.star_pts(0.25, 0.105, 5, 90, cx, 3.0), -0.10, -0.06, 'Cab_Gold', bv=0, smooth=20))
            for s in (-1, 1):
                bz = C.lathe(f'PLmpBz{s}', [(0.112, 0.0), (0.106, 0.026), (0.07, 0.034)], 'Cab_Chrome', n=12, angle=60)
                P.append(C.xform(bz, (cx + s * 0.74, -0.02, 3.0), (90, 0, 0)) or bz)
                P += KC.bulb(f'PLmp{s}', (cx + s * 0.74, -0.045, 3.0), 0.075, 'Cab_LampRed', '-y', n=10)
        else:
            P.append(bx(f'Pan{k}', cx - 1.075, cx + 1.075, -0.02, 0.0, 2.52, 3.48, 'Cab_EnamelNavy', bv=0.004))
            for i, z in enumerate((2.68, 2.88, 3.08, 3.28)):   # louvre slats
                P.append(C.box(f'Lv{k}{i}', (1.95, 0.11, 0.035), 'Cab_ChromeSatin', (cx, -0.05, z), rot=(-32, 0, 0), bv=0.008, seg=1))
        for sx in (-1, 1):
            for sz in (-1, 1):
                P.append(KC.rivet(f'Rv{k}{sx}{sz}', (cx + sx * 1.1125, -0.065, 3.0 + sz * 0.5125), 0.045))
    # seam half-posts (neighbours form one 0.28 m chrome post)
    for s in (-1, 1):
        P.append(bx(f'Post{s}', s * 3.86, s * 4.0, -0.1, 0.0, 1.98, 4.07, 'Cab_ChromeSatin', bv=0.012))
        for z in (2.5, 3.5):
            P.append(KC.rivet(f'PRv{s}{z}', (s * 3.93, -0.1, z), 0.04))
    P.append(K.molding('RailHi', RAIL_HI, -4, 4, 'Cab_Chrome', smooth=50))
    # chase-light channel
    P.append(bx('Channel', -3.86, 3.86, -0.02, 0.01, 3.72, 4.07, 'Cab_EnamelInk', bv=0))
    for i in range(16):
        x = -3.75 + i * 0.5
        P += KC.bulb(f'B{i}', (x, -0.02, 3.895), 0.105, CHASE[i % 2], '-y', n=8, collar='Cab_Chrome', collar_r=1.25)
    # bumper lip + gold pinstripe groove
    P.append(K.molding('Lip', LIP, -4, 4, 'Cab_Chrome', smooth=48))
    P.append(K.molding('LipStripe', [(-0.235, LIP_STRIPE - 0.02), (-0.246, LIP_STRIPE - 0.02), (-0.2502, LIP_STRIPE),
                                     (-0.246, LIP_STRIPE + 0.02), (-0.235, LIP_STRIPE + 0.02)], -4, 4, 'Cab_Gold', smooth=60))


def build_riser_bay():
    P = []
    # --- pusher slot (open full width, 0..1.7) ---
    P.append(bx('SlotFloor', -4, 4, 0.0, 4.3, -0.12, 0.0, 'Cab_Steel', bv=0))
    for x in (-3.0, -1.0, 1.0, 3.0):
        P.append(bx(f'Track{x}', x - 0.06, x + 0.06, 0.0, 4.3, 0.0, 0.012, 'Cab_ChromeSatin', bv=0))
    P.append(bx('SlotCeil', -4, 4, 0.02, 4.3, SLOT, 1.78, 'Cab_SlotDark', bv=0))
    for x in (-3.2, 3.2):   # top guide rails (pusher top is 1.5, rails stop at 1.6)
        P.append(bx(f'Guide{x}', x - 0.07, x + 0.07, 0.06, 4.28, 1.60, SLOT, 'Cab_ChromeSatin', bv=0.01))
        for y in (0.6, 2.2, 3.8):
            P.append(bx(f'Hang{x}{y}', x - 0.11, x + 0.11, y - 0.06, y + 0.06, 1.64, SLOT, 'Cab_Steel', bv=0))
    for s in (-1, 1):       # side jambs (pusher is +-3.95)
        P.append(bx(f'Jamb{s}', s * 3.96, s * 4.0, 0.0, 4.3, 0.0, SLOT, 'Cab_ChromeSatin', bv=0))
    P.append(bx('SlotBack', -4, 4, 4.3, 4.42, 0.0, 1.78, 'Cab_SlotDark', bv=0))
    P.append(bx('SlotGlow', -3.9, 3.9, 4.27, 4.3, 1.55, 1.64, 'Cab_SlotGlow', bv=0))
    riser_upper(P, 'Cab_Hazard')

    def pred(c, n):
        if n.y > 0.95 and c.y >= 0.6 - 1e-3 and c.z > SLOT:
            return True       # back of the riser body (under the deck above)
        if n.y > 0.95 and c.y >= 4.42 - 1e-3:
            return True       # back of the slot back plate
        if n.z < -0.95 and c.z <= -0.12 + 1e-3:
            return True       # underside of the slot floor
        if n.z > 0.95 and abs(c.z - 1.78) < 1e-3 and c.y > 0.6:
            return True       # top of the slot ceiling (enclosed under the deck above)
        return False
    KC.finish(P, 'Cab_RiserBay', 'Env/Cab_RiserBay.fbx', 4000, ao_dist=0.7, ground=0.0, cull_pred=pred)


def build_riser_solid():
    P = []
    P.append(K.dice(bx('LowBody', -4, 4, 0.0, 0.6, 0.0, 1.78, 'Cab_ChromeSatin', bv=0), sx=2.0))
    P.append(K.molding('Kick', [(0.02, 0.0), (-0.07, 0.0), (-0.085, 0.02), (-0.085, 0.20), (-0.065, 0.225), (0.02, 0.225)], -4, 4, 'Cab_Chrome', smooth=50))
    P.append(bx('LowPanel', -3.86, 3.86, -0.02, 0.0, 0.32, 1.62, 'Cab_EnamelNavy', bv=0.004))
    for k in range(8):   # vertical light strips in chrome channels (1 m rhythm across modules)
        x = -3.5 + k * 1.0
        P.append(bx(f'Ch{k}', x - 0.08, x + 0.08, -0.055, 0.0, 0.42, 1.52, 'Cab_ChromeSatin', bv=0))
        P.append(bx(f'Ls{k}', x - 0.035, x + 0.035, -0.07, -0.05, 0.48, 1.46, 'Cab_LightStrip', bv=0))
    riser_upper(P, 'Cab_EnamelCream')
    KC.finish(P, 'Cab_RiserSolid', 'Env/Cab_RiserSolid.fbx', 3000, ao_dist=0.7, ground=0.0, cull_pred=back_cull(0.6))


# =========================================================================================
# 4. PUSHER — 7.9 m wide (x +-3.95), 4.0 m deep (front z = 0, back z = -4), 1.5 m tall (top flat at
#    y = 1.5). Pivot front-bottom-centre. Front: bumper strip, PushStencil decal, bold chevrons, lamps.
# =========================================================================================
def build_pusher():
    W, CAP = 3.95, 3.58
    P = []
    P.append(bx('Body', -W, W, 0.36, 4.0, 0.0, 1.42, 'Cab_Chrome', bv=0.035, seg=2))
    P.append(bx('BodyF', -CAP, CAP, 0.08, 0.37, 0.0, 1.42, 'Cab_Chrome', bv=0.0))
    top = bx('Top', -W, W, 0.08, 4.0, 1.42, 1.5, 'Cab_PusherTop', bv=0.018, seg=2)
    KC.uv_box_planar(top, 'z', 0.0, 4.0, 0.0, 2.0, (-4.0, 4.0, 0.0, 4.0), flip_u=True, flip_v=True)
    P.append(top)
    # candy-red end caps wrap the front corners (sides stay mirror chrome behind them)
    CAPY = 0.055
    for s in (-1, 1):
        # caps sit 5.5 cm behind the pivot plane so their rivets and lamp stay inside the 0..-4 m footprint
        P.append(bx(f'Cap{s}', s * CAP, s * W, CAPY, 0.42, 0.0, 1.40, 'Cab_EnamelRed', bv=0.045, seg=2))
        P.append(bx(f'CapBand{s}', s * (CAP + 0.04), s * (W - 0.04), CAPY - 0.004, CAPY + 0.02, 1.08, 1.16, 'Cab_Chrome', bv=0.0))
        for z in (0.32, 1.12):
            P.append(KC.rivet(f'CapRv{s}{z}', (s * (CAP + W) / 2, CAPY, z - 0.1), 0.045))
        P += KC.bulb(f'CapLamp{s}', (s * (CAP + W) / 2, CAPY + 0.02, 0.74), 0.07, 'Cab_LampAmber', '-y', n=10)
        P.append(bx(f'SideGroove{s}', s * (W - 0.004), s * W, 0.5, 3.85, 0.62, 0.68, 'Cab_ChevInk', bv=0))
    # front face between the caps
    P.append(bx('Face', -CAP, CAP, 0.04, 0.09, 0.36, 1.405, 'Cab_ChevInk', bv=0.01))
    P.append(K.molding('Trim', [(0.09, 1.40), (0.02, 1.40), (0.004, 1.415), (0.0, 1.44), (0.0, 1.475), (0.008, 1.494), (0.03, 1.5), (0.09, 1.5)],
                       -W, W, 'Cab_Chrome', smooth=50))
    P.append(K.molding('Bumper', [(0.07, 0.08), (0.03, 0.08), (0.008, 0.095), (0.0, 0.13), (0.0, 0.31), (0.008, 0.345), (0.03, 0.36), (0.07, 0.36)],
                       -CAP, CAP, 'Cab_Chrome', smooth=50))
    P.append(bx('Skid', -CAP, CAP, 0.035, 0.09, 0.0, 0.08, 'Cab_Rubber', bv=0.01))
    P.append(bx('BumperBand', -CAP + 0.02, CAP - 0.02, -0.004, 0.02, 0.205, 0.235, 'Cab_EnamelRed', bv=0))
    # decal + bezel
    P.append(C.uv_quad_front('Decal', 2.2, 1.0, 'Cab_PushDecal', (0.0, 0.028, 0.885)))
    P += KC.frame('Bez', 0.0, 0.885, 2.32, 1.12, 0.06, 0.0, 0.04, 'Cab_Chrome', bv=0.01)
    # bold chevrons
    for s in (-1, 1):   # bold chevrons pointing in at the decal (>> PUSH <<), like the concept
        for i, cx in enumerate((3.02, 2.52, 2.02)):
            P.append(K.prism(f'Chev{s}{i}', KC.chevron(s * cx, 0.86, 0.72, 0.38, 0.13, dir='left' if s > 0 else 'right'),
                             0.012, 0.04, 'Cab_ChevYellow', bv=0, smooth=20))
    for s in (-1, 1):
        P.append(C.cyl(f'LampBz{s}', 0.1, 0.03, 'Cab_Chrome', (s * 1.38, 0.035, 0.86), rot=(90, 0, 0), bv=0.008, seg=1, n=12))
        P += KC.bulb(f'Lamp{s}', (s * 1.38, 0.066, 0.86), 0.062, 'Cab_LampRed', '-y', n=10)
    KC.finish(P, 'Cab_Pusher', 'Env/Cab_Pusher.fbx', 3000, ao_dist=0.5, ground=0.0, cull_pred=back_cull(4.0))


# =========================================================================================
# 5. RAMP — top at local (0, 0), bottom at (9, -4.5); walking surface EXACTLY y = -0.5 x, |z| <= 1.25.
#    Runs along Unity local +X = Blender -X. Rails at |z| 1.25..1.4 (1.0 m), skirts to y = -4.5.
# =========================================================================================
def build_ramp():
    P = []
    L, Hd = 9.0, 4.5

    def sy(xu):                 # walking surface height at Unity local x
        return -0.5 * xu
    E = 0.12                    # yellow edge-line width
    us = [0.0, 0.15, L - 0.15, L]
    ws = [-1.25, -1.25 + E, 1.25 - E, 1.25]
    verts, idx = [], {}
    for i, xu in enumerate(us):
        for j, w in enumerate(ws):
            idx[i, j] = len(verts)
            verts.append((-xu, w, sy(xu)))
    faces, fm = [], []
    for i in range(3):
        for j in range(3):
            faces.append([idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]])
            fm.append(0 if (i == 1 and j == 1) else 1)
    P.append(KC.mesh_obj('Walk', verts, faces, ['Cab_Tread', 'Cab_SafetyLine'], fm, smooth_angle=10))
    for s in (-1, 1):
        y0, y1 = sorted((s * 1.25, s * 1.38))
        skirt = [(0.0, 0.12), (-L, -Hd + 0.12), (-L, -Hd), (0.0, -Hd)]
        P.append(K.dice(K.prism(f'Skirt{s}', skirt, y0, y1, 'Cab_EnamelNavy', axis='y', bv=0.012), sx=1.5, sz=1.5))
        c0, c1 = sorted((s * 1.235, s * 1.40))
        cap = [(0.0, 0.18), (-L, -Hd + 0.18), (-L, -Hd + 0.12), (0.0, 0.12)]
        P.append(K.prism(f'Cap{s}', cap, c0, c1, 'Cab_Chrome', axis='y', bv=0.012))
        o0, o1 = sorted((s * 1.38, s * 1.40))
        strip = [(-0.4, -0.2 - 0.32), (-7.7, -3.85 - 0.32), (-7.7, -3.85 - 0.38), (-0.4, -0.2 - 0.38)]
        P.append(K.prism(f'Strip{s}', strip, o0, o1, 'Cab_LightStrip', axis='y'))
        P.append(bx(f'Kick{s}', -L + 0.3, 0.0, s * 1.375, s * 1.40, -Hd, -Hd + 0.09, 'Cab_Chrome', bv=0.006))
        yc = s * 1.325
        # looped chrome handrail (runs down into the cap at both ends, like the concept) + mid rail
        loop = [(0.3, 0.18), (0.3, 0.74), (0.34, 0.86), (0.46, 0.92), (8.64, 0.92), (8.76, 0.86), (8.8, 0.74), (8.8, 0.18)]
        P.append(C.tube(f'Hand{s}', [(-xu, yc, sy(xu) + h) for xu, h in loop], 0.05, 'Cab_Chrome', n=10))
        P.append(C.tube(f'Mid{s}', [(-0.3, yc, sy(0.3) + 0.52), (-8.8, yc, sy(8.8) + 0.52)], 0.028, 'Cab_ChromeSatin', n=8))
        for xu in (0.3, 8.8):
            P.append(C.cyl(f'EndFt{s}{xu}', 0.075, 0.05, 'Cab_ChromeSatin', (-xu, yc, sy(xu) + 0.205), bv=0.008, seg=1, n=10))
        for k, xu in enumerate((1.72, 3.14, 4.56, 5.98, 7.4)):
            zb = sy(xu) + 0.18
            zt = sy(xu) + 0.92
            P.append(C.cyl(f'Post{s}{k}', 0.04, zt - zb, 'Cab_Chrome', (-xu, yc, (zb + zt) / 2), bv=0, n=8))
            P.append(C.cyl(f'PostFt{s}{k}', 0.065, 0.05, 'Cab_ChromeSatin', (-xu, yc, zb + 0.025), bv=0.008, seg=1, n=8))
            P.append(C.sphere(f'Fin{s}{k}', 0.068, CHASE[k % 2], (-xu, yc, zt + 0.1), u=8, v=5))

    def pred(c, n):
        return n.z < -0.95 and c.z <= -Hd + 1e-3
    KC.finish(P, 'Cab_Ramp', 'Env/Cab_Ramp.fbx', 4000, ao_dist=0.5, ground=-Hd, cull_pred=pred)


# =========================================================================================
# 6. GLASS BAY — 8 m wide, 41 m tall (y 0..41). Pivot bottom-centre of the INNER face (inner face -> +z,
#    structure lies at z <= 0). Half mullions at both edges with bulb channels, transoms (0.35 m) at the
#    shelf levels, 'Glass' panes recessed 0.25 m. Instanced 24x.
# =========================================================================================
TRANSOMS = (0.0, 4.5, 9.0, 13.5, 18.0, 22.5, 27.0, 34.0, 41.0)


def transom_span(zt):
    return (40.65, 41.0) if zt >= 41.0 else (zt, zt + 0.35)


def build_glass_bay():
    P = []
    H = 41.0
    for s in (-1, 1):
        # 0.4 m chrome pier + half of a 0.2 m bulb channel on the seam; the neighbour completes it
        P.append(bx(f'Pier{s}', s * 3.5, s * 3.9, 0.0, 0.5, 0.0, H, 'Cab_Chrome', bv=0.02, seg=2))
        P.append(bx(f'ChBack{s}', s * 3.9, s * 4.0, 0.09, 0.5, 0.0, H, 'Cab_EnamelInk', bv=0))
        P.append(bx(f'ChGlow{s}', s * 3.97, s * 4.0, 0.08, 0.09, 0.0, H, 'Cab_LightStrip', bv=0))
    spans = [transom_span(z) for z in TRANSOMS]
    for k, (z0, z1) in enumerate(spans):
        P.append(bx(f'Tr{k}', -3.5, 3.5, 0.03, 0.44, z0, z1, 'Cab_EnamelNavy', bv=0.012, seg=1))
        for e, (a0, a1) in enumerate(((z0, z0 + 0.045), (z1 - 0.045, z1))):
            P.append(bx(f'TrC{k}{e}', -3.5, 3.5, 0.012, 0.44, max(z0, a0), min(z1, a1), 'Cab_Chrome', bv=0.01, seg=1))
        if 0 < k < len(spans) - 1:
            P.append(bx(f'TrGlow{k}', -3.46, 3.46, 0.0, 0.03, z0 + 0.15, z0 + 0.2, 'Cab_LightStrip', bv=0))
    for k in range(len(spans) - 1):
        a, b = spans[k][1], spans[k + 1][0]
        P.append(C.uv_quad_front(f'Pane{k}', 7.0, b - a, 'Glass', (0.0, 0.25, (a + b) / 2)))
    # half bulbs on the seams, one every 0.75 m (positions identical in every module so the halves meet)
    nb = int(H / 0.75)
    for i in range(nb):
        z = (i + 0.5) * H / nb
        if any(z0 - 0.08 <= z <= z1 + 0.08 for z0, z1 in spans):
            continue
        for s in (-1, 1):
            P.append(KC.half_bulb(f'HB{i}{s}', (s * 4.0, 0.08, z), 0.075, CHASE[i % 2], s, n=4))
    KC.finish(P, 'Cab_GlassBay', 'Env/Cab_GlassBay.fbx', 4000, ao_dist=0.6, cull_pred=back_cull(0.5))


# =========================================================================================
# 7. BACK PANEL — 8 m wide, 14 m tall, pivot bottom-centre front face, faces +z. Machine back interior:
#    dark enamel, vent grille, fan, big rivets, vertical light strips (every 4 m across the wall).
#    Bands line up with the Back Header: chase-bulb row at y 8.5..9.06, cornice 13.55..14.
# =========================================================================================
CORNICE = [(0.02, 13.55), (-0.07, 13.55), (-0.11, 13.6), (-0.17, 13.72), (-0.21, 13.85), (-0.21, 14.0), (0.02, 14.0)]


def seam_posts(P, half, z0, z1, rivets=()):
    for s in (-1, 1):
        P.append(bx(f'Post{s}', s * (half - 0.16), s * half, -0.12, 0.0, z0, z1, 'Cab_ChromeSatin', bv=0.014))
        P.append(bx(f'PostLs{s}', s * (half - 0.03), s * half, -0.142, -0.115, z0 + 0.15, z1 - 0.15, 'Cab_LightStrip', bv=0))
        for z in rivets:
            P.append(KC.rivet(f'PRv{s}{z}', (s * (half - 0.09), -0.12, z), 0.05))


def bulb_band(P, half, z0, z1, n):
    P.append(K.molding('BandLo', [(0.0, z0), (-0.07, z0), (-0.09, z0 + 0.02), (-0.09, z0 + 0.06), (-0.07, z0 + 0.08), (0.0, z0 + 0.08)], -half, half, 'Cab_Chrome', smooth=50))
    P.append(K.molding('BandHi', [(0.0, z1 - 0.08), (-0.07, z1 - 0.08), (-0.09, z1 - 0.06), (-0.09, z1 - 0.02), (-0.07, z1), (0.0, z1)], -half, half, 'Cab_Chrome', smooth=50))
    P.append(bx('BandCh', -half, half, -0.02, 0.01, z0 + 0.08, z1 - 0.08, 'Cab_EnamelInk', bv=0))
    sp = 2 * half / n
    for i in range(n):
        P += KC.bulb(f'BB{i}', (-half + sp * (i + 0.5), -0.02, (z0 + z1) / 2), 0.085, CHASE[i % 2], '-y', n=8, collar='Cab_Chrome', collar_r=1.28)


def build_back_panel():
    P = []
    P.append(K.dice(bx('Body', -4, 4, 0.0, 0.5, 0.0, 14.0, 'Cab_EnamelNavy', bv=0), sx=2.0, sz=2.0))
    P.append(K.molding('Kick', [(0.02, 0.0), (-0.09, 0.0), (-0.11, 0.025), (-0.11, 0.40), (-0.085, 0.45), (0.02, 0.45)], -4, 4, 'Cab_Chrome', smooth=50))
    seam_posts(P, 4.0, 0.45, 13.55, rivets=(1.0, 4.4, 8.0, 12.6))
    # lower vent grille
    P += KC.frame('VFr', 0.0, 2.45, 6.9, 3.5, 0.12, -0.09, 0.0, 'Cab_Chrome', bv=0.016)
    P.append(bx('VBack', -3.33, 3.33, -0.01, 0.0, 0.82, 4.08, 'Cab_EnamelInk', bv=0))
    for i in range(8):
        z = 1.05 + i * 0.4
        P.append(C.box(f'Slat{i}', (6.62, 0.16, 0.04), 'Cab_ChromeSatin', (0.0, -0.055, z), rot=(-35, 0, 0), bv=0.01, seg=1))
    for sx in (-1, 1):
        for sz in (-1, 1):
            P.append(KC.rivet(f'VRv{sx}{sz}', (sx * 3.39, -0.09, 2.45 + sz * 1.69), 0.07))
    P.append(K.molding('MidRail', [(0.02, 4.42), (-0.07, 4.42), (-0.09, 4.445), (-0.09, 4.555), (-0.07, 4.58), (0.02, 4.58)], -4, 4, 'Cab_Chrome', smooth=50))
    # two tall framed enamel panels + centre light strip
    for k, cx in enumerate((-1.97, 1.97)):
        P += KC.frame(f'PFr{k}', cx, 6.46, 3.4, 3.62, 0.1, -0.075, 0.0, 'Cab_Chrome', bv=0.014)
        P.append(bx(f'PIn{k}', cx - 1.6, cx + 1.6, -0.025, 0.0, 4.75, 8.17, 'Cab_EnamelInk', bv=0.006))
        P.append(bx(f'PStripe{k}', cx - 1.36, cx + 1.36, -0.04, -0.02, 7.74, 7.80, 'Cab_EnamelCream', bv=0))
        P.append(bx(f'PStripe2{k}', cx - 1.36, cx + 1.36, -0.04, -0.02, 5.12, 5.18, 'Cab_EnamelCream', bv=0))
        for sx in (-1, 1):
            for sz in (-1, 1):
                P.append(KC.rivet(f'PRv{k}{sx}{sz}', (cx + sx * 1.65, -0.075, 6.46 + sz * 1.76), 0.075))
    P.append(bx('CCh', -0.1, 0.1, -0.06, 0.0, 4.75, 8.17, 'Cab_ChromeSatin', bv=0.012))
    P.append(bx('CLs', -0.045, 0.045, -0.075, -0.055, 4.85, 8.07, 'Cab_LightStrip', bv=0.006))
    bulb_band(P, 4.0, 8.42, 9.06, 16)
    # big round fan vent
    fz = 11.3
    P.append(K.lathe('FanRing', [(1.42, 0.0), (1.72, 0.0), (1.74, -0.06), (1.68, -0.13), (1.48, -0.13), (1.42, -0.08)],
                     'Cab_Chrome', loc=(0, 0, fz), rot=(-90, 0, 0), n=24, closed=True))
    P.append(C.cyl('FanBack', 1.44, 0.04, 'Cab_EnamelInk', (0, 0.0, fz), rot=(90, 0, 0), bv=0, n=24))
    for b in range(6):
        P.append(C.box(f'Blade{b}', (1.3, 0.035, 0.42), 'Cab_ChromeSatin', (0, -0.06, fz), rot=(0, b * 60 + 15, 0), bv=0.01, seg=1))
    P.append(C.cyl('FanHub', 0.34, 0.16, 'Cab_Chrome', (0, -0.09, fz), rot=(90, 0, 0), bv=0.04, seg=1, n=16))
    P.append(C.cyl('FanCap', 0.16, 0.04, 'Cab_EnamelRed', (0, -0.18, fz), rot=(90, 0, 0), bv=0.012, seg=1, n=12))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        P.append(KC.rivet(f'FRv{k}', (math.cos(a) * 1.58, -0.13, fz + math.sin(a) * 1.58), 0.05))
    # side slot vents
    for s in (-1, 1):
        cx = s * 2.95
        P.append(K.prism(f'SVFr{s}', K.rrect(cx, fz, 1.2, 3.2, 0.3, 3), -0.06, 0.0, 'Cab_Chrome', bv=0.012))
        P.append(K.prism(f'SVIn{s}', K.rrect(cx, fz, 1.0, 3.0, 0.22, 3), -0.075, -0.06, 'Cab_EnamelInk'))
        for i in range(4):
            z = fz - 1.05 + i * 0.7
            P.append(bx(f'SVSl{s}{i}', cx - 0.31, cx + 0.31, -0.085, -0.075, z - 0.06, z + 0.06, 'Cab_SlotDark', bv=0))
    P.append(K.molding('Cornice', CORNICE, -4, 4, 'Cab_Chrome', smooth=40))
    KC.finish(P, 'Cab_BackPanel', 'Env/Cab_BackPanel.fbx', 4000, ao_dist=0.7, ground=0.0, cull_pred=back_cull(0.5, top=14.0))


# =========================================================================================
# 8. BACK HEADER — 4 m wide, 5.5 m tall; pivot bottom-centre front face; placed at y = 8.5 above the
#    Service Deck opening. Bulb strip along the bottom edge lines up with the Back Panel bulb band.
# =========================================================================================
def build_back_header():
    P = []
    P.append(K.dice(bx('Body', -2, 2, 0.0, 0.5, 0.0, 5.5, 'Cab_EnamelNavy', bv=0), sx=2.0, sz=1.5))
    # soffit bar under the bulbs (its underside is the head of the opening)
    bulb_band(P, 2.0, 0.0, 0.56, 8)
    seam_posts(P, 2.0, 0.56, 5.05, rivets=(1.2, 4.6))
    P += KC.frame('Fr', 0.0, 2.86, 3.36, 3.9, 0.1, -0.075, 0.0, 'Cab_Chrome', bv=0.014)
    P.append(bx('In', -1.58, 1.58, -0.02, 0.0, 1.01, 4.71, 'Cab_EnamelInk', bv=0.006))
    for i, cz in enumerate((3.85, 2.95, 2.05)):   # down chevrons pointing at the Service Deck opening
        P.append(K.prism(f'Chev{i}', KC.chevron(0.0, cz, 2.1, 0.74, 0.2, up=False), -0.05, -0.02, 'Cab_EnamelCream', bv=0, smooth=20))
    for sx in (-1, 1):
        for sz in (-1, 1):
            P.append(KC.rivet(f'Rv{sx}{sz}', (sx * 1.63, -0.075, 2.86 + sz * 1.9), 0.07))
    P.append(K.molding('Cornice', [(y, z - 8.5) for y, z in CORNICE], -2, 2, 'Cab_Chrome', smooth=40))
    KC.finish(P, 'Cab_BackHeader', 'Env/Cab_BackHeader.fbx', 2000, ao_dist=0.6, cull_pred=back_cull(0.5, floor=False, top=5.5))


# =========================================================================================
# 9. TOP PANEL — 8 x 8 m ceiling module, pivot at the centre of its BOTTOM face (placed at y = 14),
#    everything sits in y 0..0.72 (nothing hangs below the interior top). Chrome ribs, warm light bars,
#    marquee bulbs recessed on the centre rib.
# =========================================================================================
def build_top_panel():
    P = []
    P.append(K.dice(bx('Skin', -4, 4, -4, 4, 0.6, 0.72, 'Cab_CeilRed', bv=0), sx=2.0, sy=2.0))
    for s in (-1, 1):
        P.append(bx(f'RibX{s}', -4, 4, s * 3.8, s * 4.0, 0.0, 0.6, 'Cab_ChromeSatin', bv=0.025, seg=2))
        P.append(bx(f'RibY{s}', s * 3.8, s * 4.0, -3.8, 3.8, 0.0, 0.6, 'Cab_ChromeSatin', bv=0.025, seg=2))
    P.append(bx('RibC', -3.8, 3.8, -0.16, 0.16, 0.14, 0.6, 'Cab_Chrome', bv=0.03, seg=2))
    for i, x in enumerate((-3.0, -1.5, 0.0, 1.5, 3.0)):
        P += KC.bulb(f'MB{i}', (x, 0.0, 0.14), 0.09, CHASE[i % 2], '-z', n=8, collar='Cab_Chrome', collar_r=1.3)
    for s in (-1, 1):
        yc = s * 1.98
        P.append(bx(f'BarHs{s}', -3.42, 3.42, yc - 0.5, yc + 0.5, 0.40, 0.6, 'Cab_Chrome', bv=0.03, seg=2))
        P.append(bx(f'Bar{s}', -3.3, 3.3, yc - 0.38, yc + 0.38, 0.385, 0.40, 'Cab_LightBar', bv=0))
        for x in (-1.1, 1.1):   # diffuser mullions
            P.append(bx(f'BarM{s}{x}', x - 0.03, x + 0.03, yc - 0.38, yc + 0.38, 0.375, 0.40, 'Cab_ChromeSatin', bv=0))
        for x in (-3.6, 3.6):
            P.append(KC.rivet(f'RRv{s}{x}', (x, yc, 0.6), 0.07, m='Cab_Chrome', facing='-z'))
    KC.finish(P, 'Cab_TopPanel', 'Env/Cab_TopPanel.fbx', 3000, ao_dist=0.8, cull_pred=lambda c, n: n.z > 0.95 and c.z >= 0.72 - 1e-3)


# =========================================================================================
# 10. PIN — pachinko pin: chrome post r 0.35, PIN_H tall (= VaultLayout.PinH), flared base, gold collars, ball head.
# =========================================================================================
PIN_H = 3.4


def build_pin():
    prof = [(0.0, 0.0), (0.74, 0.0), (0.74, 0.05), (0.69, 0.11), (0.56, 0.2), (0.45, 0.34), (0.39, 0.52), (0.36, 0.72), (0.35, 0.9)]
    gold = []
    for c in (1.2,):
        prof += [(0.35, c - 0.14), (0.425, c - 0.09), (0.425, c + 0.09), (0.35, c + 0.14)]
        gold.append((c - 0.12, c + 0.12))
    # gold neck collar + polished ball head (r 0.55, top at exactly PIN_H)
    nk = PIN_H - 1.45
    prof += [(0.35, nk), (0.43, nk + 0.05), (0.43, nk + 0.19), (0.35, nk + 0.24)]
    gold.append((nk + 0.02, nk + 0.22))
    R, zc = 0.55, PIN_H - 0.55
    for a in (-62, -40, -15, 10, 35, 60, 80, 90):
        r = R * math.cos(math.radians(a))
        prof.append((0.0 if a == 90 else r, zc + R * math.sin(math.radians(a))))
    o = C.lathe('Pin', prof, 'Cab_Chrome', n=18, angle=40)
    o.data.materials.append(C.mat('Cab_Gold'))
    for p in o.data.polygons:
        z = p.center.z
        if any(a <= z <= b for a, b in gold) and math.hypot(p.center.x, p.center.y) > 0.352:
            p.material_index = 1
    KC.finish([o], 'Cab_Pin', 'Env/Cab_Pin.fbx', 1500, ao_dist=0.6, ground=0.0, cull_pred=KC.floor_cull(0.0))


# =========================================================================================
# 11. POP BUMPER — r 1.2, 2.2 m tall: chrome skirt, magenta body, black rubber band, chrome collar,
#     glowing cap with bulbs, chrome button.
# =========================================================================================
def build_bumper():
    n = 32
    P = [
        K.lathe('Base', [(1.2, 0.0), (1.2, 0.08), (1.17, 0.14), (1.08, 0.165)], 'Cab_Accent4', n=n, angle=50),
        K.lathe('Plate', [(1.08, 0.165), (1.08, 0.2), (1.02, 0.245), (0.6, 0.25)], 'Cab_Chrome', n=n, angle=50),
        C.cyl('Post', 0.36, 0.7, 'Cab_ChromeSatin', (0, 0, 0.58), bv=0, n=12),
        C.torus('Rubber', 1.04, 0.15, 'Cab_Rubber', (0, 0, 1.02), n=n, k=8),
    ]
    # chrome spring (4 turns)
    pts = []
    for i in range(37):
        a = 2 * math.pi * 4 * i / 36
        pts.append((0.5 * math.cos(a), 0.5 * math.sin(a), 0.3 + 0.56 * i / 36))
    P.append(C.tube('Spring', pts, 0.065, 'Cab_Chrome', n=6))
    # magenta mushroom dome with glowing cream windows
    prof = [(0.4, 0.86), (0.98, 0.93), (1.0, 1.12), (0.98, 1.27), (0.92, 1.45), (0.79, 1.64), (0.6, 1.8), (0.42, 1.89)]
    dome = C.lathe('Dome', prof, 'Cab_Accent4', n=40, angle=50)
    dome.data.materials.append(C.mat('Cab_BumperGlow'))
    for p in dome.data.polygons:
        z = p.center.z
        a = (math.degrees(math.atan2(p.center.y, p.center.x)) + 360) % 360
        if 1.28 <= z <= 1.62 and int(a // 9) % 4 in (1, 2):
            p.material_index = 1
    P.append(dome)
    P.append(K.lathe('Button', [(0.42, 1.89), (0.44, 1.93), (0.44, 2.06), (0.38, 2.16), (0.22, 2.2), (0.0, 2.2)], 'Cab_BumperGlow', n=n, angle=50))
    P.append(C.torus('BtnRing', 0.45, 0.035, 'Cab_Chrome', (0, 0, 1.91), n=n, k=6))
    for k in range(8):   # chase bulbs ringing the dome shoulder
        a = 2 * math.pi * (k + 0.5) / 8
        parts = KC.bulb(f'CB{k}', (0, 0, 0), 0.06, CHASE[k % 2], '+z', n=8, collar='Cab_Chrome', collar_r=1.3)
        for p in parts:
            C.xform(p, rot=(0, 48, 0))
            C.xform(p, (0.7, 0, 1.73))
            C.xform(p, rot=(0, 0, math.degrees(a)))
        P += parts
    KC.finish(P, 'Cab_Bumper', 'Env/Cab_Bumper.fbx', 3000, ao_dist=0.5, ground=0.0, cull_pred=KC.floor_cull(0.0))


# =========================================================================================
# 12. SPINNER — flush floor disc r 1.6, top <= 0.06, pivot at its centre (y = 0). Swirled orange/cream
#     pinwheel wedges (S3) with a chrome hub and rim; rotates about its pivot in game.
# =========================================================================================
def build_spinner():
    N, BL = 48, 6
    rings = [(0.16, 0.058), (0.27, 0.052), (0.31, 0.044), (0.8, 0.044), (1.26, 0.044), (1.31, 0.057), (1.37, 0.038), (1.55, 0.036), (1.585, 0.026), (1.6, 0.0), (1.6, -0.06)]
    twist = 1.45
    verts = [(0.0, 0.0, 0.06)]
    ring_idx = []
    for r, z in rings:
        row = []
        for i in range(N):
            a = 2 * math.pi * i / N + twist * min(max(0.0, r - 0.31), 1.26 - 0.31)
            row.append(len(verts))
            verts.append((r * math.cos(a), r * math.sin(a), z))
        ring_idx.append(row)
    faces, fm = [], []
    for i in range(N):   # centre fan (hub)
        j = (i + 1) % N
        faces.append([0, ring_idx[0][i], ring_idx[0][j]])
        fm.append(0)
    for k in range(len(rings) - 1):
        r0 = rings[k][0]
        for i in range(N):
            j = (i + 1) % N
            faces.append([ring_idx[k][i], ring_idx[k + 1][i], ring_idx[k + 1][j], ring_idx[k][j]])
            if 0.31 <= r0 < 1.26:
                fm.append(1 if (i // (N // (2 * BL))) % 2 == 0 else 2)
            else:
                fm.append(0)
    o = KC.mesh_obj('Spinner', verts, faces, ['Cab_Chrome', 'Cab_SpinOrange', 'Cab_SpinCream'], fm, smooth_angle=35)
    for p in o.data.polygons:
        if p.normal.z < -0.2 and p.center.z > -0.01:
            p.flip()
    o.data.update()
    P = [o]
    for k in range(6):   # rim rivets on the flat outer ring (bead at r 1.31); rivet tops stay under 0.06
        a = 2 * math.pi * (k + 0.5) / 6
        P.append(KC.rivet(f'Rv{k}', (math.cos(a) * 1.46, math.sin(a) * 1.46, 0.036), 0.042, facing='+z'))
    for k in range(BL):  # flush amber dots near the outer end of each orange blade
        a = 2 * math.pi * (k + 0.25) / BL + twist * (1.1 - 0.31)
        P.append(C.cyl(f'Dot{k}', 0.06, 0.012, 'Cab_BulbAmber', (math.cos(a) * 1.1, math.sin(a) * 1.1, 0.047), bv=0, n=10))
    KC.finish(P, 'Cab_Spinner', 'Env/Cab_Spinner.fbx', 1500, ao_dist=0.25)

# =========================================================================================
# 13. BACKDROP — inward-facing open cylinder r 140, y -80..110, 64 segments; u = angle (clockwise seen
#     from above so the panorama reads left-to-right from inside, u = 0.5 faces Unity +Z), v = bottom..top.
#     Dark floor disc at y = -80. No AO bake.
# =========================================================================================
def build_backdrop():
    R, Y0, Y1, N = 140.0, -80.0, 110.0, 64
    verts, faces, uvs = [], [], []
    for i in range(N + 1):
        phi = math.radians(90.0 - 360.0 * i / N)   # Blender angle; i/N == u
        verts.append((R * math.cos(phi), R * math.sin(phi), Y0))
        verts.append((R * math.cos(phi), R * math.sin(phi), Y1))
    for i in range(N):
        b0, t0, b1, t1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        f = [b0, b1, t1, t0]
        faces.append(f)
        u0, u1 = i / N, (i + 1) / N
        uvs.append([(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])
    cyl = KC.mesh_obj('Backdrop', verts, faces, ['Cab_Backdrop'], None, uvs, smooth_angle=10)
    for p in cyl.data.polygons:   # enforce inward normals
        c = p.center
        if p.normal.x * c.x + p.normal.y * c.y > 0:
            p.flip()
    cyl.data.update()
    fv = [(0.0, 0.0, Y0)] + [(R * math.cos(2 * math.pi * i / N), R * math.sin(2 * math.pi * i / N), Y0) for i in range(N)]
    ff = [[0, 1 + i, 1 + (i + 1) % N] for i in range(N)]
    floor = KC.mesh_obj('BackdropFloor', fv, ff, ['Cab_BackdropFloor'], None, [[(0.5, 0.5)] * 3] * N, smooth_angle=10)
    for p in floor.data.polygons:
        if p.normal.z < 0:
            p.flip()
    floor.data.update()
    KC.finish([cyl, floor], 'Cab_Backdrop', 'Env/Cab_Backdrop.fbx', 400, bake=False)


# =========================================================================================
PIECES = [(f'Cab_Deck{l}', (lambda l=l: build_deck(l))) for l in range(6)]
PIECES += [('Cab_RiserBay', build_riser_bay), ('Cab_RiserSolid', build_riser_solid), ('Cab_Pusher', build_pusher),
           ('Cab_Ramp', build_ramp), ('Cab_GlassBay', build_glass_bay), ('Cab_BackPanel', build_back_panel),
           ('Cab_BackHeader', build_back_header), ('Cab_TopPanel', build_top_panel), ('Cab_Pin', build_pin),
           ('Cab_Bumper', build_bumper), ('Cab_Spinner', build_spinner), ('Cab_Backdrop', build_backdrop)]

C.write_palette()
tex_dir = os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures')
for k, v in C.PALETTE.items():
    if k.startswith('Cab_') and len(v) > 5 and v[5] and v[5].get('tex'):
        if not os.path.exists(os.path.join(tex_dir, v[5]['tex'])):
            print(f'[cab] WARNING: {k} references missing texture {v[5]["tex"]}')
for name, fn in PIECES:
    if want(name):
        C.reset()
        fn()

print('[cab] triangle budget report:')
for k, v in KC.TRI_LOG.items():
    if not k.endswith('__bounds'):
        b = KC.BUDGET.get(k, 0)
        print(f'[cab]   {k:16s} {v:6d} / {b:5d}{"  OVER" if v > b else ""}')
print('Coin-Pusher Colossus structure kit built.')
