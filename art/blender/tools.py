"""First-person tool viewmodels for One Billion Tokens (concepts: art/concepts/v2_tool_*.png).
  1. Hands.fbx       padded fingerless oxblood glove, brass knuckle plate, teal stitched wrist strap
  2. Shovel.fbx      power shovel: wide cupped steel scoop, pneumatic piston + gauge, coiled air line, D-grip
  3. Magnet.fbx      red/blue horseshoe magnet, copper coil, teal housing + bridge grip, ceramic pole insulators
  4. HopperTool.fbx  pocket hopper: teal box, flared brass funnel, dial gauge, coin chute, folding crank
  5. Vortex.fbx      cyclone token vacuum: brass-ringed intake, glass canister of swirling tokens, twin grips, hose

Axes: Blender -Y = tool forward (Unity +Z), +Z = up, +X = the player's LEFT once imported in Unity
(FBX + Unity handedness flip). The player therefore sees each tool's +X side, +Y back and +Z top.
Origins/sizes match the previous models so ViewModel.cs BasePos/BaseRot keep framing them.
Preview: blender -b --factory-startup -P art/blender/preview_vm.py
Run:     blender -b --factory-startup -P art/blender/tools.py [-- --only Hands,Shovel]"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import common as C
import kit_tools as K
from kit_tools import V

STATS = {}
# Hands pose in Unity camera space (+x right, +y up, +z fwd): wrist point, finger axis, back-of-hand normal, forearm dir
HAND_CAM = dict(wrist=(0.30, -0.25, 0.40), fingers=(-0.58, 0.42, 0.70), back=(-0.35, 0.75, -0.56), arm=(0.45, -0.45, -0.77),
                scale=1.22)
FLEX = [1.0, 1.0, 1.0]
SCOOP_TILT = 18.0  # scoop nose-up relative to the shaft (degrees)
SHOVEL_POSE = [6.0, 0.03]  # whole-model nose-up pitch (deg), lift (m)


def ship(parts, name, ao_dist):
    parts = [p for p in parts if p]
    if os.environ.get('TOOLS_DEBUG'):
        agg = {}
        for p in parts:
            k = p.name.rstrip('0123456789.-_')
            agg[k] = agg.get(k, 0) + K.tris(p)
        for k, v in sorted(agg.items(), key=lambda kv: -kv[1])[:25]:
            print(f'   {name}.{k}: {v}')
    o = C.join(parts, name)
    STATS[name] = K.tris(o)
    C.export(o, f'Tools/{name}.fbx', ao_dist=ao_dist)
    print(f'TOOL {name}: {STATS[name]} tris, dims {tuple(round(v, 3) for v in o.dimensions)}')


# =====================================================================================
# 1. HANDS: right hand, palm down, fingers along -Y, thumb on +X, back of hand +Z
# =====================================================================================
def finger_path(base, yaw_deg, lengths, flex, droop=0.0, start_back=0.011, step=0.0040, joint_r=0.006):
    """Polyline from inside the glove through MCP/PIP/DIP to the tip with rounded joint bends.
    Returns (points, joint arc-length positions, frame-up hint)."""
    yaw = math.radians(yaw_deg)
    fwd = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
    side = fwd.cross(Vector((0, 0, 1))).normalized()  # bend axis

    def bend(d, deg):
        return (Matrix.Rotation(math.radians(-deg), 3, side) @ d).normalized()

    d0 = bend(fwd, droop)
    pts = [Vector(base) - d0 * start_back, Vector(base)]
    d = d0
    p = Vector(base)
    joints = []
    for L, ang in zip(lengths, flex):
        # bend through the joint as a short arc
        nseg = 3
        for k in range(nseg):
            d = bend(d, ang / nseg)
            p = p + d * (joint_r * math.radians(ang) / nseg if ang else 0)
            pts.append(p.copy())
        joints.append(p.copy())
        q = p + d * L
        pts.append(q)
        p = q
    P = K.resample(pts, step)
    return P, joints, side


def build_hands():
    C.reset()
    parts = []
    # ---- forearm + wrist line (slightly extended wrist: arm rises toward the camera)
    arm_dir = V(0.0, 1.0, 0.0)  # canonical; groups are re-oriented in camera terms at the end
    wrist = V(0.004, 0.006, 0.002)
    arm_pts = [wrist + arm_dir * (s * 0.012 + 0.036) for s in range(0, 22)]
    arm_sec = K.ellipse(1, 1, 22, 2.1)

    def arm_scale(t):
        return (0.0285 + 0.012 * t ** 0.8, 0.0205 + 0.012 * t ** 0.8)
    parts.append(K.sweep('Forearm', arm_pts, arm_sec, 'Tool_Skin', scale=arm_scale, up=(0, 0, 1), smooth_angle=70, weighted=False))
    # rolled navy work sleeve further up the forearm
    sl0 = wrist + arm_dir * 0.175
    sl_pts = [sl0 + arm_dir * (s * 0.015) for s in range(0, 12)]
    parts.append(K.sweep('Sleeve', sl_pts, K.ellipse(1, 1, 22, 2.1), 'Tool_Sleeve',
                         scale=lambda t: (0.043 + 0.008 * t, 0.036 + 0.008 * t), up=(0, 0, 1), smooth_angle=70, weighted=False,
                         section_fn=lambda i, t, p, k: (p[0] * (1 + 0.018 * math.sin(k * 2.1 + i)), p[1] * (1 + 0.018 * math.cos(k * 1.7 + i)))))
    roll = [sl0 + arm_dir * 0.004 + K.basis(arm_dir, (1, 0, 0)) @ V(0.046 * math.cos(a), 0.039 * math.sin(a), 0)
            for a in [2 * math.pi * k / 28 for k in range(28)]]
    parts.append(K.sweep('SleeveRoll', roll, K.ellipse(0.007, 0.010, 10), 'Tool_Sleeve', closed=True, smooth_angle=70,
                         weighted=False, up=arm_dir))

    # ---- glove palm (mitt) lofted along the hand axis
    hand_axis = [V(0.004, 0.046 - s * 0.0054, 0.002 - 0.0045 * (max(0.0, s * 0.0054 - 0.024) / 0.125) ** 1.3) for s in range(0, 28)]
    mitt_sec = K.ellipse(1, 1, 28, 2.5)

    def mitt_fn(i, t, p, k):
        x, y = p
        # width / dorsal height / palm depth along the hand (t: wrist -> knuckles)
        # t < 0.16 is the part hidden in the cuff: match the cuff opening so no forearm shows through
        tc = max(0.0, (t - 0.16) / 0.84)
        a = 0.031 + 0.012 * min(1, tc / 0.6) ** 0.9 - 0.002 * max(0, tc - 0.85) / 0.15
        bt = 0.0165 - 0.0035 * tc
        bb = 0.0175 + 0.002 * math.sin(tc * math.pi) - 0.004 * tc
        if t < 0.2:
            g = 1 - t / 0.2
            a += 0.0012 * g
            bt += 0.0055 * g
            bb += 0.004 * g
        t = 0.16 + 0.84 * tc if t >= 0.16 else t
        # thenar / hypothenar fullness on the palm side, flatter back
        xs = x * a + (0.003 * (1 - abs(y)) if y < 0 else 0)
        ys = y * (bt if y > 0 else bb)
        if y > 0:
            ys -= 0.004 * (x * x)  # back of hand gently arched
        cap = 1.0
        if tc > 0.86:
            u = (tc - 0.86) / 0.14
            cap = max(0.3, math.sqrt(max(0.0, 1 - u * u)))
            ys = ys * (0.55 + 0.45 * cap)
            xs = xs * (0.9 + 0.1 * cap)
        return xs, ys

    mitt = K.sweep('Mitt', hand_axis, mitt_sec, 'Tool_Oxblood', section_fn=mitt_fn, up=(0, 0, 1), smooth_angle=75, weighted=False)
    parts.append(mitt)

    # ---- fingers (index -> pinky): (base, yaw, lengths, flex MCP/PIP/DIP, half-width)
    fingers = [
        ((0.0285, -0.088, 0.0005), 15.0, (0.043, 0.027, 0.022), (FLEX[0] * 8, FLEX[1] * 15, FLEX[2] * 9), 0.0097),
        ((0.0098, -0.093, 0.0012), 4.0, (0.048, 0.030, 0.023), (FLEX[0] * 11, FLEX[1] * 19, FLEX[2] * 11), 0.0100),
        ((-0.0090, -0.090, 0.0003), -9.0, (0.045, 0.029, 0.022), (FLEX[0] * 14, FLEX[1] * 24, FLEX[2] * 13), 0.0094),
        ((-0.0262, -0.081, -0.0025), -23.0, (0.036, 0.023, 0.020), (FLEX[0] * 18, FLEX[1] * 29, FLEX[2] * 15), 0.0083),
    ]
    sleeve_objs = []
    for fi, (base, yaw, Ls, flex, a) in enumerate(fingers):
        P, joints, side = finger_path(base, yaw, Ls, flex, droop=4.0)
        L = [0.0]
        for p0, p1 in zip(P, P[1:]):
            L.append(L[-1] + (p1 - p0).length)
        tot = L[-1]
        # arc position of joints
        jl = []
        for j in joints:
            jl.append(min(range(len(P)), key=lambda i: (P[i] - j).length))
        s_pip, s_dip = L[jl[1]], L[jl[2]]
        s_mcp = L[jl[0]]
        b = a * 0.86
        sec = K.ellipse(1, 1, 14, 2.15)
        tip_len = 0.011

        def fsec(i, t, p, k, L=L, tot=tot, s_pip=s_pip, s_dip=s_dip, a=a, b=b, tip_len=tip_len):
            s = L[i]
            x, y = p
            # phalanx taper + joint fullness
            w = a * (1.0 - 0.16 * (s / tot))
            w *= 1.0 + 0.07 * math.exp(-((s - s_pip) / 0.006) ** 2) + 0.05 * math.exp(-((s - s_dip) / 0.005) ** 2)
            h = b * (1.0 - 0.12 * (s / tot))
            yy = y * h
            if y > 0:  # dorsal knuckle bumps
                yy += 0.0011 * y * (math.exp(-((s - s_pip) / 0.0045) ** 2) + 0.7 * math.exp(-((s - s_dip) / 0.004) ** 2))
            else:      # fleshy pads under each phalanx
                yy -= 0.0008 * (-y) * (math.sin(max(0, min(1, (s - s_dip) / (tot - s_dip))) * math.pi))
            # rounded fingertip
            e = tot - s
            if e < tip_len:
                u = 1 - e / tip_len
                f = math.sqrt(max(0.0, 1 - u ** 2.2))
                w *= max(0.12, f)
                yy *= max(0.12, f) if y > 0 else max(0.12, f ** 0.8)
                yy -= 0.0018 * u * u  # pad sits lower than the nail at the tip
            return x * w, yy

        up = V(0, 0, 1)
        parts.append(K.sweep(f'Finger{fi}', P, sec, 'Tool_Skin', section_fn=fsec, up=up, smooth_angle=80, weighted=False))
        # nail: thin crescent shell on the dorsal side of the distal phalanx
        n0 = next(i for i in range(len(P)) if L[i] > s_dip + 0.35 * (tot - s_dip))
        n1 = next(i for i in range(len(P)) if L[i] > tot - 0.0042)
        nail_P = P[n0:n1 + 1]
        T, Nn, Bn = K.frames(P, False, up)
        nail_sec = []
        for kk in range(9):
            ang = math.radians(40 + 100 * kk / 8)
            nail_sec.append((math.cos(ang) * 1.0, math.sin(ang) * 1.0))
        for kk in range(8, -1, -1):
            ang = math.radians(40 + 100 * kk / 8)
            nail_sec.append((math.cos(ang) * 0.9, math.sin(ang) * 0.9))

        def nsec(i, t, p, k, base_i=n0, fsec=fsec):
            gi = base_i + i
            wx, wy = fsec(gi, 0, (1.0, 1.0), 0)
            return p[0] * wx * 0.98 + 0.0, p[1] * (wy + 0.0007) - (0 if k < 9 else 0.0)
        parts.append(K.sweep(f'Nail{fi}', nail_P, nail_sec, 'Tool_Nail', section_fn=nsec, up=up, smooth_angle=60, weighted=False,
                             scale=lambda t: (1.0, 1.0)))
        # leather finger sleeve (covers ~45% of the proximal phalanx) + rolled welt
        s_end = s_mcp + 0.26 * Ls[0] + 0.003
        e_i = next(i for i in range(len(P)) if L[i] >= s_end)
        sP = P[:e_i + 1]

        def ssec(i, t, p, k, a=a, b=b, n=len(sP)):
            flare = 1.0 + 0.05 * (i / max(1, n - 1)) ** 3
            puff = 1.0 + 0.16 * max(0.0, p[1]) ** 2 * math.sin(math.pi * min(1.0, i / max(1, n - 1)))
            return p[0] * a * 1.20 * flare, p[1] * (b * 1.30 * puff if p[1] > 0 else b * 1.22) * flare
        sl = K.sweep(f'FSleeve{fi}', sP, K.ellipse(1, 1, 16, 2.2), 'Tool_Oxblood', section_fn=ssec, up=up, smooth_angle=75,
                     weighted=False, cap=True)
        parts.append(sl)
        sleeve_objs.append(sl)
        Te, Ne, Be = T[e_i], Nn[e_i], Bn[e_i]
        welt = []
        for kk in range(16):
            ang = 2 * math.pi * kk / 16
            welt.append(P[e_i] + Be * math.cos(ang) * a * 1.27 + Ne * math.sin(ang) * (b * 1.36 if math.sin(ang) > 0 else b * 1.28))
        parts.append(K.sweep(f'FWelt{fi}', welt, K.ellipse(0.0019, 0.0024, 6), 'Tool_OxbloodDk', closed=True, up=Te,
                             smooth_angle=80, weighted=False))

    # ---- thumb: metacarpal sleeve out of the palm, then skin phalanges
    t_base = V(0.016, -0.004, -0.007)
    t_mcp = V(0.047, -0.044, -0.013)
    t_dir1 = (t_mcp - t_base).normalized()
    t_up = V(0.55, 0.15, 0.82).normalized()
    t_side = t_dir1.cross(t_up).normalized()
    d2 = (Matrix.Rotation(math.radians(-16), 3, t_side) @ (Matrix.Rotation(math.radians(-12), 3, t_up) @ t_dir1)).normalized()
    t_ip = t_mcp + d2 * 0.033
    d3 = (Matrix.Rotation(math.radians(-14), 3, t_side) @ d2).normalized()
    t_tip = t_ip + d3 * 0.027
    tP = K.resample(K.catmull([t_base, t_base.lerp(t_mcp, 0.5), t_mcp, t_ip, t_tip], 6), 0.0033)
    tL = [0.0]
    for p0, p1 in zip(tP, tP[1:]):
        tL.append(tL[-1] + (p1 - p0).length)
    ttot = tL[-1]
    s_tmcp = tL[min(range(len(tP)), key=lambda i: (tP[i] - t_mcp).length)]
    s_tip = tL[min(range(len(tP)), key=lambda i: (tP[i] - t_ip).length)]

    def tsec(i, t, p, k):
        s = tL[i]
        x, y = p
        w = 0.0125 - 0.0018 * (s / ttot) + 0.0012 * math.exp(-((s - s_tip) / 0.006) ** 2)
        h = 0.0108 - 0.0014 * (s / ttot)
        if s < s_tmcp:  # fleshy metacarpal / web
            w += 0.0035 * (1 - s / s_tmcp)
            h += 0.002 * (1 - s / s_tmcp)
        yy = y * h
        if y > 0:
            yy += 0.0010 * y * math.exp(-((s - s_tip) / 0.0045) ** 2)
        e = ttot - s
        if e < 0.012:
            u = 1 - e / 0.012
            f = math.sqrt(max(0.0, 1 - u ** 2.2))
            w *= max(0.12, f)
            yy *= max(0.12, f)
            yy -= 0.0016 * u * u
        return x * w, yy
    parts.append(K.sweep('Thumb', tP, K.ellipse(1, 1, 16, 2.15), 'Tool_Skin', section_fn=tsec, up=t_up, smooth_angle=80,
                         weighted=False))
    # thumb nail
    tT, tN, tB = K.frames(tP, False, t_up)
    n0 = next(i for i in range(len(tP)) if tL[i] > s_tip + 0.010)
    n1 = next(i for i in range(len(tP)) if tL[i] > ttot - 0.0045)
    nail_sec = [(math.cos(math.radians(40 + 100 * kk / 8)), math.sin(math.radians(40 + 100 * kk / 8))) for kk in range(9)]
    nail_sec += [(math.cos(math.radians(40 + 100 * kk / 8)) * 0.9, math.sin(math.radians(40 + 100 * kk / 8)) * 0.9)
                 for kk in range(8, -1, -1)]

    def tnsec(i, t, p, k):
        wx, wy = tsec(n0 + i, 0, (1.0, 1.0), 0)
        return p[0] * wx * 0.98, p[1] * (wy + 0.0007)
    parts.append(K.sweep('ThumbNail', tP[n0:n1 + 1], nail_sec, 'Tool_Nail', section_fn=tnsec, up=t_up, smooth_angle=60,
                         weighted=False))
    # thumb leather sleeve over metacarpal + first third of the proximal phalanx
    s_cut = s_tmcp + 0.011
    c_i = next(i for i in range(len(tP)) if tL[i] >= s_cut)

    def tssec(i, t, p, k):
        x, y = tsec(i, 0, p, k)
        fl = 1.0 + 0.10 * (i / max(1, c_i)) ** 3
        return x * 1.24 * fl, y * 1.30 * fl
    parts.append(K.sweep('ThumbSleeve', tP[:c_i + 1], K.ellipse(1, 1, 20, 2.15), 'Tool_Oxblood', section_fn=tssec, up=t_up,
                         smooth_angle=75, weighted=False))
    welt = []
    wx, wy = tsec(c_i, 0, (1.0, 1.0), 0)
    for kk in range(22):
        ang = 2 * math.pi * kk / 22
        welt.append(tP[c_i] + tB[c_i] * math.cos(ang) * wx * 1.32 + tN[c_i] * math.sin(ang) * wy * 1.38)
    parts.append(K.sweep('ThumbWelt', welt, K.ellipse(0.0020, 0.0025, 8), 'Tool_OxbloodDk', closed=True, up=tT[c_i],
                         smooth_angle=80, weighted=False))

    # ---- quilted dorsal pads projected onto the mitt (three lobes fanning from the wrist to the knuckles)
    bvh = K.bvh_of([mitt])
    pads = []
    pad_specs = [
        # outline in XY (top view), pillow height, feather
        ([(0.0090, -0.004), (0.0100, -0.040), (0.0150, -0.081), (-0.0060, -0.083), (-0.0090, -0.040), (-0.0075, -0.004)], 0.0046, 0.0058),
        ([(-0.0100, -0.004), (-0.0120, -0.040), (-0.0085, -0.080), (-0.0235, -0.075), (-0.0330, -0.060), (-0.0345, -0.030), (-0.0270, -0.004)], 0.0044, 0.0058),
    ]
    for pi, (ol, hgt, fea) in enumerate(pad_specs):
        pd = K.project_pillow(f'Pad{pi}', ol, bvh, 'Tool_Oxblood', (0, 0, 0.08), (0, 0, 1), K.pillow(hgt, fea), rings=7, n=40)
        pads.append(pd)
    parts += pads

    # ---- brass knuckle plate on the radial (thumb) side of the back of the hand
    pl_dir = V(0.42, 0.0, 0.91).normalized()
    pl_c = V(0.026, -0.044, 0.012)
    pl_org = pl_c + pl_dir * 0.06
    ol = []
    for k in range(40):
        ang = 2 * math.pi * k / 40
        x, y = math.cos(ang), math.sin(ang)
        r = 1.0 / max(abs(x) ** 2.8 + abs(y) ** 2.8, 1e-6) ** (1 / 2.8)
        xx, yy = x * r * 0.0128, y * r * 0.0225
        xx *= 1.0 - 0.22 * (yy / 0.0225)  # shield: broad toward the knuckles, tapering to the wrist
        ol.append((xx, yy))
    bvh2 = K.bvh_of([mitt])

    def plate_h(d):
        return 0.0030 * math.sin(min(1.0, d / 0.0024) * math.pi / 2) ** 0.6 + 0.0006 * min(1.0, d / 0.010)
    plate = K.project_pillow('BrassPlate', ol, bvh2, 'Tool_Brass', pl_org, pl_dir, plate_h, rings=7, n=40, x_hint=(0, 1, 0),
                             smooth_angle=55, sink=0.0005, round_iters=1)
    parts.append(plate)
    bvhp = K.bvh_of([plate])
    Mb = K.basis(pl_dir, (0, 1, 0))
    for ri, (rx, ry) in enumerate([(0.0, 0.0145), (0.0, -0.0145)]):
        p0 = pl_org + Mb @ V(rx, ry, 0)
        hit, nrm, _, _ = bvhp.ray_cast(p0, -pl_dir, 0.2)
        if hit is not None:
            parts.append(K.bolt(f'PlateRivet{ri}', hit - nrm * 0.0004, nrm, 0.0026, 0.0016, 'Tool_Brass', n=12))

    # ---- stitching just inside each pad border
    bvh3 = K.bvh_of(pads)
    for pi, (ol, hgt, fea) in enumerate(pad_specs):
        inner = K.smooth_closed(K.inset_outline(ol, 0.0021, 64), 2, 0.5)
        pts3 = []
        for (x, y) in inner + [inner[0]]:
            hit, nrm, _, _ = bvh3.ray_cast(V(x, y, 0.08), V(0, 0, -1), 0.2)
            if hit is not None:
                pts3.append(hit)
        if len(pts3) > 2:
            parts.append(K.stitches_along(f'PadStitch{pi}', pts3, bvh3, spacing=0.0052))

    # ---- glove cuff, teal strap, buckle, stud
    cuff_c = wrist + arm_dir * 0.032
    Mc = K.basis(arm_dir, (1, 0, 0))

    def loop(center, ax, ay, n=32, z=0.0):
        return [center + Mc @ V(ax * math.cos(2 * math.pi * k / n), ay * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    cuff_pts = [cuff_c + arm_dir * (s * 0.005 - 0.022) for s in range(0, 10)]
    parts.append(K.sweep('Cuff', cuff_pts, K.ellipse(1, 1, 26, 2.2), 'Tool_Oxblood', up=(0, 0, 1),
                         scale=lambda t: (0.0335 + 0.002 * t, 0.0245 + 0.002 * t), smooth_angle=70, weighted=False))
    parts.append(K.sweep('CuffRoll', loop(cuff_c + arm_dir * 0.0235, 0.0352, 0.0262), K.ellipse(0.0042, 0.0042, 10),
                         'Tool_OxbloodDk', closed=True, up=arm_dir, smooth_angle=80, weighted=False))
    parts.append(K.sweep('CuffRollF', loop(cuff_c - arm_dir * 0.021, 0.0345, 0.0255), K.ellipse(0.0026, 0.0026, 8),
                         'Tool_OxbloodDk', closed=True, up=arm_dir, smooth_angle=80, weighted=False))
    strap_c = cuff_c + arm_dir * 0.002
    parts.append(K.sweep('Strap', loop(strap_c, 0.0372, 0.0282, 40), K.rrect(0.0042, 0.021, 0.0015, 2), 'Tool_LeatherTeal',
                         closed=True, up=arm_dir, smooth_angle=50, weighted=True))
    bvh_s = None
    # stitching along both strap edges
    strap_obj = parts[-1]
    bvh_s = K.bvh_of([strap_obj])
    for side_s in (-1, 1):
        ln = loop(strap_c + arm_dir * side_s * 0.0078, 0.0395, 0.0305, 48)
        parts.append(K.stitches_along(f'StrapStitch{side_s}', ln + [ln[0]], bvh_s, spacing=0.0062, probe=0.01))
    # buckle on the thumb (+X) side, facing out
    bk_n = (Mc @ V(1, 0, 0)).normalized()
    bk_c = strap_c + bk_n * 0.0395 + Mc @ V(0, 0.010, 0)
    frame = K.rrect(0.030, 0.021, 0.005, 3)
    hole = list(reversed(K.rrect(0.021, 0.012, 0.0025, 3)))
    bm = bmesh.new()
    vo = [bm.verts.new((x, y, 0)) for (x, y) in frame]
    vi = [bm.verts.new((x, y, 0)) for (x, y) in hole]
    # build a frame ring by bridging outer/inner loops (equal counts)
    n = len(frame)
    for k in range(n):
        a0, a1 = vo[k], vo[(k + 1) % n]
        b0, b1 = vi[(n - 1 - k) % n], vi[(n - 2 - k) % n]
        bm.faces.new((a0, a1, b1, b0))
    ext = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    bmesh.ops.translate(bm, verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, 0.0032))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(40)]
    bmesh.ops.bevel(bm, geom=sharp, offset=0.0008, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    buckle = K.to_obj('Buckle', bm, 'Tool_Brass', 40)
    K.place(buckle, bk_c, bk_n, x_hint=arm_dir)
    parts.append(buckle)
    parts.append(K.rbox('BucklePin', (0.0028, 0.020, 0.0028), 0.0010, 'Tool_Brass', loc=bk_c + bk_n * 0.0022, z_dir=bk_n,
                        x_hint=arm_dir))
    tail_c = bk_c + Mc @ V(0, -0.018, 0) - bk_n * 0.0005
    parts.append(K.rbox('StrapTail', (0.0042, 0.020, 0.024), 0.0016, 'Tool_LeatherTeal', loc=tail_c - bk_n * 0.001, z_dir=Mc @ V(0, 1, 0),
                        x_hint=bk_n))
    top_n = (Mc @ V(0, 1, 0)).normalized()
    parts.append(K.bolt('StrapStud', strap_c + top_n * 0.0300, top_n, 0.0042, 0.0028, 'Tool_Brass', n=14))
    parts.append(K.bolt('StrapStud2', strap_c + (Mc @ V(-0.65, 0.76, 0)).normalized() * 0.0345, (Mc @ V(-0.65, 0.76, 0)).normalized(),
                        0.0034, 0.0024, 'Tool_Brass', n=12))
    # ---- pose: aim hand / cuff / forearm groups by camera-space targets (see HAND_CAM), pivot at the wrist
    arm_names = ('Forearm', 'Sleeve', 'SleeveRoll')
    cuff_names = ('Cuff', 'CuffRoll', 'CuffRollF', 'Strap', 'Buckle', 'BucklePin', 'StrapTail', 'StrapStud', 'StrapStud2')
    piv = wrist + V(0, -0.004, 0)
    hc = HAND_CAM
    w_loc = K.cam_to_local('Hands', hc['wrist'])
    f_loc = K.cam_to_local('Hands', hc['fingers'], False)
    d_loc = K.cam_to_local('Hands', hc['back'], False)
    a_loc = K.cam_to_local('Hands', hc['arm'], False)
    Rh = K.frame_from(f_loc, d_loc)
    Ra = K.frame_from(-a_loc, d_loc)
    Rc = Rh.to_quaternion().slerp(Ra.to_quaternion(), 0.35).to_matrix()
    S = Matrix.Diagonal((hc['scale'],) * 3).to_4x4()

    def M_of(R):
        return Matrix.Translation(w_loc) @ R.to_4x4() @ S @ Matrix.Translation(-piv)
    Mh, Ma, Mc_ = M_of(Rh), M_of(Ra), M_of(Rc)
    for p in parts:
        if not p:
            continue
        nm = p.name.split('.')[0]
        if nm in arm_names:
            p.data.transform(Ma)
        elif nm in cuff_names or nm.startswith('StrapStitch'):
            p.data.transform(Mc_)
        else:
            p.data.transform(Mh)
        p.data.update()
    ship(parts, 'Hands', ao_dist=0.06)



# =====================================================================================
# 2. POWER SHOVEL: scoop forward (-Y), D-grip back (+Y); player sees the +X flank, back and top
# =====================================================================================
def scoop_shell(W, L, H_back, H_front, R, flare, thick):
    """Open-top/open-front tray: rounded floor-wall and back corners, flared walls tapering toward the lip.
    Built at origin: back wall inner face at y=0, floor inner face z=0, front lip at y=-L. Returns (obj, deform)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(W, L, H_back), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, -L / 2, H_back / 2), verts=bm.verts)
    bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if f.normal.z > 0.9 or f.normal.y < -0.9]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    inner = [e for e in bm.edges if len(e.link_faces) == 2]
    bmesh.ops.bevel(bm, geom=inner, offset=R, offset_type='OFFSET', segments=5, profile=0.5, affect='EDGES', clamp_overlap=True)
    # extra loops along the length and height so the taper/flare deformation stays smooth
    long_edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().y) > 0.98]
    bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=7, use_grid_fill=True)
    up_edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized().z) > 0.98 and
                (e.verts[0].co - e.verts[1].co).length > H_back * 0.3]
    bmesh.ops.subdivide_edges(bm, edges=up_edges, cuts=1, use_grid_fill=True)

    def hfun(y):
        u = min(1.0, max(0.0, -y / L))
        return H_back + (H_front - H_back) * (u ** 1.6)

    def deform(co):
        x, y, z = co
        hz = z * hfun(y) / H_back
        return Vector((x * (1.0 + flare * hz / H_back), y, hz))
    for v in bm.verts:
        v.co = deform(v.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('ScoopShell')
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, 'ScoopShell', 'Tool_Steel')
    # make normals point into the tray, then solidify outward
    md = o.modifiers.new('sol', 'SOLIDIFY')
    md.thickness = thick
    md.offset = 1.0
    md.use_even_offset = True
    md.use_rim = True
    C.apply_mods(o)
    md = o.modifiers.new('bev', 'BEVEL')
    md.width = thick * 0.42
    md.segments = 3
    md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(50)
    C.apply_mods(o)
    K.finish(o, 34, True)
    return o, deform, hfun


def build_shovel():
    C.reset()
    parts = []
    W, L, HB, HF, R, FL, TH = 0.40, 0.43, 0.110, 0.038, 0.048, 0.30, 0.009
    shell, deform, hfun = scoop_shell(W, L, HB, HF, R, FL, TH)
    scoop = [shell]
    # inner floor ribs: up the back wall, round the corner, along the floor
    for sx in (-0.055, 0.055):
        path = [V(sx, -0.004, HB * 0.8), V(sx, -0.004, R)]
        for k in range(1, 8):
            a = math.radians(90 * k / 8)
            path.append(V(sx, -R + (R - 0.004) * math.cos(a), R - (R - 0.004) * math.sin(a)))
        path += [V(sx, -R - 0.02, 0.004), V(sx, -L * 0.66, 0.004)]
        path = [deform(p) for p in K.resample(path[:2], 0.03)[:-1] + path[1:-1] + K.resample(path[-2:], 0.03)]
        rib = K.sweep(f'Rib{sx}', path, K.rrect(0.020, 0.010, 0.004, 2), 'Tool_Steel', up=(0, 0, 1),
                      scale=lambda t: (1.0, 1.0 if t < 0.93 else max(0.2, 1 - (t - 0.93) / 0.07)))
        scoop.append(rib)
        scoop.append(K.bolt(f'RibRivet{sx}', deform(V(sx, -L * 0.60, 0.009)), (0, 0, 1), 0.0062, 0.004, 'Tool_Brass', n=12))
    # rolled rim along the wall tops and the back
    rim = []
    for k in range(0, 13):
        y = -L + (L - R) * k / 12
        rim.append(V(-W / 2, y, HB))
    for k in range(1, 8):
        a = math.radians(180 - 90 * k / 8)
        rim.append(V(-W / 2 + R + R * math.cos(a), -R + R * math.sin(a), HB))
    for k in range(0, 9):
        rim.append(V(-W / 2 + R + (W - 2 * R) * k / 8, 0, HB))
    for k in range(1, 8):
        a = math.radians(90 - 90 * k / 8)
        rim.append(V(W / 2 - R + R * math.cos(a), -R + R * math.sin(a), HB))
    for k in range(0, 13):
        rim.append(V(W / 2, -R - (L - R) * k / 12, HB))
    rim = [deform(p) for p in rim]
    # push the rim to sit on the wall's centreline (half thickness outward)
    rimp = []
    for p in rim:
        n = V(p.x, min(0.0, p.y + R) if p.y > -R else 0.0, 0)
        if abs(p.y) < 1e-6 or p.y > -R:
            n = V(p.x * 0.3 if abs(p.x) > W / 2 - R else 0.0, 1.0, 0)
        n = n.normalized() if n.length > 1e-6 else V(0, 1, 0)
        if p.y < -R + 1e-4:
            n = V(math.copysign(1, p.x), 0, 0)
        rimp.append(p + n * TH * 0.5 + V(0, 0, 0.001))
    scoop.append(K.sweep('Rim', rimp, K.ellipse(0.0075, 0.0065, 10), 'Tool_Steel', up=(0, 0, 1), smooth_angle=60, weighted=False))
    # hardened front lip
    lip_y = -L + 0.012
    scoop.append(K.rbox('Lip', (W * (1 + FL * 0.0) + 0.006, 0.026, 0.014), 0.005, 'Tool_SteelDk', loc=(0, lip_y, -0.002)))

    # teal cheek plates on the outer walls with maroon inset + cream piping + brass bolts
    def wall_x(z, side, off):
        return side * ((W / 2 + TH) * (1.0 + FL * z / HB) + off)

    plate_ol = [(0.006, -0.004), (0.006, 0.118), (-0.05, 0.122), (-0.15, 0.07), (-0.25, 0.012), (-0.27, -0.004)]
    plate_ol = K.smooth_closed(K.resample_closed(plate_ol, 40), 3, 0.5)
    inset_ol = K.smooth_closed(K.inset_outline(plate_ol, 0.018, 40), 3, 0.5)

    def wrap(o, side, off0):
        me = o.data
        for v in me.vertices:
            yy, zz, ww = v.co.x, v.co.y, v.co.z
            v.co = V(wall_x(zz, side, off0 + ww), yy - 0.006, zz + 0.004)
        me.update()
        if side < 0:
            me.flip_normals()
        return K.finish(o, 36, True)

    for side in (-1, 1):
        pl = K.extrude_outline(f'Cheek{side}', plate_ol, 0.010, 'Tool_Teal', bev=0.003, seg=2)
        for v in pl.data.vertices:
            v.co.z += 0.005
        scoop.append(wrap(pl, side, 0.0))
        ins = K.extrude_outline(f'CheekInset{side}', inset_ol, 0.004, 'Tool_Maroon', bev=0.0012, seg=2)
        for v in ins.data.vertices:
            v.co.z += 0.010
        scoop.append(wrap(ins, side, 0.0))
        pip = [V(x, y, 0.0122) for (x, y) in K.inset_outline(plate_ol, 0.0085, 32)]
        pipo = K.sweep(f'CheekPipe{side}', pip, K.ellipse(0.0022, 0.0022, 6), 'Tool_Cream', closed=True, up=(0, 0, 1),
                       smooth_angle=70, weighted=False)
        scoop.append(wrap(pipo, side, 0.0))
        for (by, bz) in [(-0.010, 0.008), (-0.010, 0.100), (-0.235, 0.006), (-0.11, 0.008)]:
            p = V(wall_x(bz + 0.004, side, 0.0124), by - 0.006, bz + 0.004)
            scoop.append(K.bolt(f'CheekBolt{side}_{by}', p, (side, 0, 0), 0.0065, 0.0042, 'Tool_Brass', n=8))
    # teal reinforcement plate on the outer back wall (the face the player sees) + bolts
    bpw = W - 2 * R + 0.02
    scoop.append(K.rbox('BackPlate', (bpw, 0.008, HB * 0.62), 0.0035, 'Tool_Teal', loc=(0, TH + 0.0035, HB * 0.46)))
    scoop.append(K.rbox('BackInset', (bpw - 0.05, 0.004, HB * 0.36), 0.0018, 'Tool_Maroon', loc=(0, TH + 0.0085, HB * 0.46)))
    for bx in (-bpw / 2 + 0.013, bpw / 2 - 0.013):
        for bz in (HB * 0.46 - HB * 0.22, HB * 0.46 + HB * 0.22):
            scoop.append(K.bolt(f'BackBolt{bx}{bz}', (bx, TH + 0.0075, bz), (0, 1, 0), 0.0055, 0.0035, 'Tool_Brass'))
    # hinge clevis lugs on the back wall + pivot pin
    hz = HB + 0.022
    for sx in (-0.042, 0.042):
        lug = K.extrude_outline(f'Lug{sx}', K.smooth_closed(K.resample_closed([(0.012, -0.006), (0.040, -0.006), (0.038, 0.050),
                                                                               (0.012, 0.062), (-0.012, 0.050), (-0.016, -0.006)], 28), 3, 0.5),
                                0.016, 'Tool_Teal', bev=0.003, seg=2)
        me = lug.data
        for v in me.vertices:
            v.co = V(sx + v.co.z, v.co.x + 0.006, v.co.y + HB - 0.012)
        me.update()
        scoop.append(K.finish(lug, 36, True))
        scoop.append(K.lathe(f'Bush{sx}', [(0, 0.012), (0.014, 0.012), (0.017, 0.009), (0.017, -0.009), (0.014, -0.012), (0, -0.012)],
                             'Tool_Brass', loc=(sx + math.copysign(0.009, sx), 0.0, hz), axis=(1, 0, 0), n=20))
    scoop.append(K.lathe('HingePin', [(0, 0.07), (0.009, 0.07), (0.009, -0.07), (0, -0.07)], 'Tool_SteelDk', loc=(0, 0.0, hz),
                         axis=(1, 0, 0), n=14))
    # tilt the scoop nose-down a little and hang it from the hinge
    hinge = V(0, -0.300, 0.0)
    Ms = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(SCOOP_TILT), 4, 'X') @ Matrix.Translation(V(0, 0, -hz))
    for o in scoop:
        if o:
            o.data.transform(Ms)
            o.data.update()
    parts += scoop

    # ---- piston rod + pneumatic housing
    parts.append(K.lathe('Rod', [(0, 0.0), (0.0105, 0.0), (0.0105, 0.13), (0, 0.13)], 'Tool_Chrome', loc=(0, -0.300, 0.0),
                         axis=(0, 1, 0), n=20))
    parts.append(K.lathe('RodEye', [(0, -0.018), (0.016, -0.018), (0.019, -0.014), (0.019, 0.014), (0.016, 0.018), (0, 0.018)],
                         'Tool_SteelDk', loc=(0, -0.300, 0.0), axis=(1, 0, 0), n=20))
    cyl_y0, cyl_y1, CR = -0.205, -0.035, 0.040
    parts.append(K.lathe('Cyl', [(0, cyl_y0), (CR - 0.004, cyl_y0), (CR, cyl_y0 + 0.004), (CR, cyl_y1 - 0.004), (CR - 0.004, cyl_y1),
                                 (0, cyl_y1)], 'Tool_Maroon', axis=(0, 1, 0), n=36, loc=(0, 0, 0), x_hint=(1, 0, 0)))
    # rings: cream + brass at each end
    for yy, m, r, w in [(cyl_y0 + 0.012, 'Tool_Cream', CR + 0.005, 0.016), (cyl_y1 - 0.012, 'Tool_Cream', CR + 0.005, 0.016),
                        (cyl_y0 + 0.030, 'Tool_Brass', CR + 0.0025, 0.007), (cyl_y1 - 0.030, 'Tool_Brass', CR + 0.0025, 0.007)]:
        parts.append(K.lathe(f'Band{yy}{m}', [(0, w / 2), (r - 0.002, w / 2), (r, w / 2 - 0.002), (r, -w / 2 + 0.002), (r - 0.002, -w / 2), (0, -w / 2)],
                             m, loc=(0, yy, 0), axis=(0, 1, 0), n=36))
    parts.append(K.lathe('FrontCap', [(0, -0.030), (0.012, -0.030), (0.020, -0.026), (0.030, -0.018), (0.034, -0.008), (0.034, 0.0), (0, 0.0)],
                         'Tool_Brass', loc=(0, cyl_y0, 0), axis=(0, 1, 0), n=32))
    parts.append(K.lathe('GlandNut', [(0, 0.012), (0.018, 0.012), (0.018, -0.012), (0, -0.012)], 'Tool_Brass',
                         loc=(0, cyl_y0 - 0.034, 0), axis=(0, 1, 0), n=6))
    parts.append(K.lathe('RearCap', [(0, 0.0), (0.034, 0.0), (0.034, 0.008), (0.028, 0.016), (0.020, 0.020), (0, 0.020)],
                         'Tool_Brass', loc=(0, cyl_y1, 0), axis=(0, 1, 0), n=32))
    # cap screws round the end caps
    parts += K.bolt_ring('CapBoltF', (0, cyl_y0 - 0.002, 0), (0, -1, 0), 0.031, 6, r=0.0038, m='Tool_BrassDk')
    # teal receiver frame cradling the cylinder, with red glow slots on the visible (+X) flank
    parts.append(K.rbox('Frame', (0.070, 0.235, 0.040), 0.012, 'Tool_Teal', loc=(0, -0.140, -0.036)))
    parts.append(K.rbox('FrameNose', (0.058, 0.090, 0.030), 0.010, 'Tool_Teal', loc=(0, -0.262, -0.034),
                        rot=(-14, 0, 0)))
    parts.append(K.rbox('FrameTail', (0.060, 0.050, 0.044), 0.012, 'Tool_Teal', loc=(0, 0.000, -0.012)))
    for side in (-1, 1):
        parts.append(K.rbox(f'FrameCheek{side}', (0.010, 0.170, 0.050), 0.004, 'Tool_Teal', loc=(side * 0.040, -0.120, -0.022)))
        for k in range(3):
            parts.append(K.rbox(f'Slot{side}{k}', (0.004, 0.044, 0.0065), 0.0022, 'Tool_NeonRed', seg=1,
                                loc=(side * 0.0452, -0.110, -0.010 - k * 0.0115)))
        parts.append(K.rbox(f'SlotBezel{side}', (0.004, 0.058, 0.044), 0.003, 'Tool_TealDk', loc=(side * 0.0435, -0.110, -0.0215)))
        for (by, bz) in [(-0.048, -0.004), (-0.048, -0.040), (-0.190, -0.004), (-0.190, -0.040)]:
            parts.append(K.bolt(f'FrameBolt{side}{by}{bz}', (side * 0.0455, by, bz), (side, 0, 0), 0.0048, 0.003, 'Tool_Brass', n=8))
    # pressure gauge on a short stem, tilted back toward the player
    gn = V(0.30, 0.62, 0.72).normalized()
    gstem = V(0.0, -0.105, CR)
    parts.append(K.lathe('GaugeStem', [(0, 0.0), (0.008, 0.0), (0.008, 0.022), (0.011, 0.024), (0.011, 0.030), (0, 0.030)],
                         'Tool_Brass', loc=gstem, axis=(0, 0, 1), n=12))
    gc = gstem + V(0, 0, 0.030) + gn * 0.006
    parts += K.gauge('Gauge', gc, gn, 0.030, x_hint=(1, 0, 0), needle_deg=55)
    # brass air fitting + coiled red air line on the +X flank
    fit = V(0.040, -0.060, 0.012)
    parts.append(K.lathe('AirFit', [(0, 0.0), (0.008, 0.0), (0.008, 0.010), (0.0105, 0.012), (0.0105, 0.020), (0.007, 0.022), (0, 0.022)],
                         'Tool_Brass', loc=fit - V(0.004, 0, 0), axis=(1, 0, 0), n=12))
    elbow0 = fit + V(0.020, 0, 0)
    coil_axis_p = V(0.074, -0.050, -0.040)
    lead = [elbow0, elbow0 + V(0.012, 0.004, -0.008), elbow0 + V(0.020, 0.008, -0.026), coil_axis_p + V(0.0, -0.010, 0.016)]
    coil = K.helix(coil_axis_p, (0, 1, 0), 0.016, 0.0115, 6.2, steps=12, x_hint=(0, 0, 1))
    tail0 = coil[-1]
    tail = [tail0 + V(0, 0.010, 0), tail0 + V(-0.012, 0.025, -0.006), V(0.034, 0.030, -0.040), V(0.022, 0.032, -0.040)]
    hose = K.catmull(lead, 4)[:-1] + coil + K.catmull(tail, 4)[1:]
    parts.append(K.tube('AirLine', hose, 0.0052, 'Tool_HoseRed', n=7))
    parts.append(K.lathe('AirFit2', [(0, 0.0), (0.0075, 0.0), (0.0075, 0.016), (0, 0.016)], 'Tool_Brass', loc=V(0.022, 0.032, -0.040),
                         axis=(-1, 0, 0), n=10))

    # ---- brass collar, wood shaft (UV grain), ferrule, teal D-grip with maroon ribbed handle
    parts.append(K.lathe('Collar', [(0, 0.0), (0.030, 0.0), (0.032, 0.004), (0.032, 0.030), (0.027, 0.036), (0.024, 0.040), (0, 0.040)],
                         'Tool_Brass', loc=(0, 0.018, 0), axis=(0, 1, 0), n=28))
    parts += K.bolt_ring('CollarBolt', (0, 0.036, 0), (0, 1, 0), 0.0, 1)[:0]
    for k in range(4):
        a = math.radians(45 + 90 * k)
        n = V(math.cos(a), 0, math.sin(a))
        parts.append(K.bolt(f'CollarScrew{k}', V(0, 0.034, 0) + n * 0.0318, n, 0.0042, 0.0026, 'Tool_BrassDk'))
    shaft = [V(0, 0.050 + 0.22 * k / 5, 0) for k in range(6)]
    parts.append(K.sweep('Shaft', shaft, K.ellipse(0.0205, 0.0205, 20), 'Tool_Wood', up=(0, 0, 1), uv=(0.5, 1.7),
                         smooth_angle=60, weighted=False))
    parts.append(K.lathe('Ferrule', [(0, 0.0), (0.024, 0.0), (0.026, 0.004), (0.026, 0.034), (0.023, 0.040), (0, 0.040)],
                         'Tool_Brass', loc=(0, 0.262, 0), axis=(0, 1, 0), n=24))
    parts.append(K.lathe('FerrulePin', [(0, 0.033), (0.0055, 0.033), (0.0055, -0.033), (0, -0.033)], 'Tool_BrassDk',
                         loc=(0, 0.282, 0), axis=(1, 0, 0), n=10))
    for sx in (-1, 1):
        arm = K.catmull([V(sx * 0.016, 0.285, 0), V(sx * 0.040, 0.318, 0), V(sx * 0.060, 0.372, 0), V(sx * 0.058, 0.420, 0)], 6)
        parts.append(K.sweep(f'DArm{sx}', arm, K.rrect(0.020, 0.024, 0.007, 2), 'Tool_Teal', up=(0, 0, 1)))
        inner = [p + V(-sx * 0.0105, 0, 0) for p in arm]
        parts.append(K.tube(f'DPipe{sx}', inner, 0.0028, 'Tool_Cream', n=6))
        parts.append(K.lathe(f'DCap{sx}', [(0, -0.008), (0.020, -0.008), (0.022, -0.004), (0.022, 0.006), (0.016, 0.010), (0, 0.010)],
                             'Tool_Brass', loc=(sx * 0.058, 0.428, 0), axis=(sx, 0, 0), n=20))
    rib = [(0, -0.050)]
    for k in range(13):
        z = -0.048 + 0.096 * k / 12
        rib.append((0.0175 + (0.0028 if k % 2 else 0.0), z))
    rib.append((0, 0.050))
    prof = [(0, -0.050), (0.016, -0.050)] + [(0.0168 + 0.0030 * (0.5 + 0.5 * math.cos(2 * math.pi * k / 3.0)), -0.046 + 0.092 * k / 27)
                                              for k in range(28)] + [(0.016, 0.050), (0, 0.050)]
    parts.append(K.lathe('DGrip', prof, 'Tool_GripRed', loc=(0, 0.428, 0), axis=(1, 0, 0), n=14, smooth_angle=70, weighted=False))
    # model-level pose: lift the business end into view under ViewModel.cs BaseRot (16 deg pitch)
    Mpose = Matrix.Translation(V(0, 0, SHOVEL_POSE[1])) @ Matrix.Rotation(math.radians(SHOVEL_POSE[0]), 4, 'X')
    for o in parts:
        if o:
            o.data.transform(Mpose)
            o.data.update()
    ship(parts, 'Shovel', ao_dist=0.08)


# =====================================================================================
# 3. HORSESHOE MAGNET: lies flat (broad face +Z), arch toward the player (+Y), poles forward (-Y)
#    red pole on +X (player's left), blue on -X
# =====================================================================================
MAG = dict(Rc=0.098, yc=0.0, leg=0.128)
MAG_POSE = [-13.0, 0.020, -0.030]  # pitch about X (neg = poles up), lift z, shift y
HOP_POSE = [-10.0, 0.020, 0.0]  # pitch about X (neg = top toward the player), lift z, shift y
VTX = dict(zc=0.020)
VTX_POSE = [-4.0, 0.010, 0.0, 10.0]  # pitch about X (neg = nose up), lift z, shift y, yaw about the mouth (deg)


def u_path(off, s0, s1, step=0.006):
    """Points on the U centreline offset radially by `off` (outward +), by arc length s from the +X leg tip."""
    Rc, yc, Lg = MAG['Rc'], MAG['yc'], MAG['leg']
    arc = math.pi * Rc
    S = 2 * Lg + arc

    def at(s):
        if s <= Lg:
            return V(Rc + off, yc - Lg + s, 0)
        if s >= Lg + arc:
            return V(-Rc - off, yc - (s - Lg - arc), 0)
        a = (s - Lg) / Rc
        return V((Rc + off) * math.cos(a), yc + (Rc + off) * math.sin(a), 0)
    s0 = max(0.0, s0)
    s1 = min(S, s1)
    # fine steps round the arc, coarse steps along the straight legs
    cuts = sorted({s0, s1} | {c for c in (Lg, Lg + arc) if s0 < c < s1})
    ss = [s0]
    for a, b in zip(cuts, cuts[1:]):
        straight = b <= Lg + 1e-9 or a >= Lg + arc - 1e-9
        st = max(step, 0.035) if straight else step
        n = max(1, int(math.ceil((b - a) / st)))
        ss += [a + (b - a) * k / n for k in range(1, n + 1)]
    return [at(x) for x in ss]


def build_magnet():
    C.reset()
    parts = []
    Rc, yc, Lg = MAG['Rc'], MAG['yc'], MAG['leg']
    S = 2 * Lg + math.pi * Rc
    mid = S / 2
    # radial layout (outward +): core [-0.035, 0.035], cream band ~0.039, teal housing [0.043, 0.083]
    core = K.rrect(0.070, 0.066, 0.013, 3)
    parts.append(K.sweep('CoreRed', u_path(0.0, 0.0, mid), core, 'Tool_MagRed', up=(0, 0, 1)))
    parts.append(K.sweep('CoreBlue', u_path(0.0, mid, S), core, 'Tool_MagBlue', up=(0, 0, 1)))
    # dark seam plate where the two halves meet (inner face of the arch)
    parts.append(K.sweep('CoreSeam', u_path(0.0, mid - 0.005, mid + 0.005, 0.005), K.rrect(0.073, 0.069, 0.014, 3), 'Tool_TealDk',
                         up=(0, 0, 1)))
    cream = [(x + 0.039, y) for (x, y) in K.rrect(0.011, 0.072, 0.004, 2)]
    parts.append(K.sweep('CreamBand', u_path(0.0, 0.024, S - 0.024), cream, 'Tool_Cream', up=(0, 0, 1)))
    hous = [(x + 0.063, y) for (x, y) in K.rrect(0.040, 0.084, 0.012, 3)]
    parts.append(K.sweep('Housing', u_path(0.0, 0.036, S - 0.036), hous, 'Tool_Teal', up=(0, 0, 1)))
    for side in (1, -1):
        parts.append(K.rbox(f'HousCap{side}', (0.042, 0.012, 0.084), 0.006, 'Tool_TealDk',
                            loc=(side * (Rc + 0.063), yc - Lg + 0.036, 0)))

    # copper coil: a straight drum wound across the top of the arch, brass clamp collars + screws
    cy = yc + Rc + 0.040
    half = 0.046
    wr, R0 = 0.0042, 0.046
    parts.append(K.lathe('CoilCore', [(0, -half - 0.004), (R0 - 0.003, -half - 0.004), (R0 - 0.003, half + 0.004), (0, half + 0.004)],
                         'Tool_BrassDk', loc=(0, cy, 0), axis=(1, 0, 0), n=24))
    pitch = 2 * wr * 1.02
    turns = (2 * half - 2 * wr) / pitch
    hel = K.helix(V(-half + wr, cy, 0), (1, 0, 0), R0 + wr * 0.6, pitch, turns, steps=14, x_hint=(0, 1, 0))
    parts.append(K.tube('Coil', hel, wr, 'Tool_Copper', n=6, smooth_angle=70))
    for side in (1, -1):
        cx = side * (half + 0.007)
        parts.append(K.lathe(f'Clamp{side}', [(R0 - 0.004, -0.008), (R0 + 0.008, -0.008), (R0 + 0.011, -0.005), (R0 + 0.011, 0.005),
                                              (R0 + 0.008, 0.008), (R0 - 0.004, 0.008)], 'Tool_Brass',
                             loc=(cx, cy, 0), axis=(1, 0, 0), n=32, smooth_angle=50))
        for d in (V(0, 0, 1), V(0, 0.80, 0.60), V(0, 1, 0)):
            d = d.normalized()
            parts.append(K.bolt(f'ClampScrew{side}{d.y:.1f}', V(cx, cy, 0) + d * (R0 + 0.0105), d, 0.0058, 0.0030, 'Tool_Brass', n=10))
            parts.append(K.rbox(f'ScrewSlot{side}{d.y:.1f}', (0.0072, 0.0012, 0.0010), 0.0003, 'Tool_BrassDk', seg=1,
                                loc=V(cx, cy, 0) + d * (R0 + 0.0137), z_dir=d, x_hint=(1, 0.3, 0)))
    # cyan accent strips on the housing top either side of the coil
    for ai, (sa, sb) in enumerate(((Lg + Rc * math.radians(22), Lg + Rc * math.radians(52)),
                                   (Lg + Rc * math.radians(128), Lg + Rc * math.radians(158)))):
        pth = [p + V(0, 0, 0.0425) for p in u_path(0.063, sa, sb, 0.006)]
        parts.append(K.sweep(f'Glow{ai}', pth, K.rrect(0.011, 0.004, 0.0018, 2), 'Tool_NeonCyan', up=(0, 0, 1)))
        for e in (pth[0], pth[-1]):
            parts.append(K.bolt(f'GlowCap{ai}{e.x:.3f}', e + V(0, 0, 0.001), (0, 0, 1), 0.0054, 0.0032, 'Tool_Brass', n=10))

    # carry handle over the coil (teal posts from the housing shoulders, brass caps, maroon ribbed grip)
    gy = yc + Rc + 0.150
    for side in (1, -1):
        a = math.radians(90 - side * 46)
        rad = V(math.cos(a), math.sin(a), 0)
        base = V(0, yc, 0) + rad * (Rc + 0.063)
        post = K.catmull([base - rad * 0.012, base + rad * 0.024, V(side * 0.076, gy - 0.020, 0), V(side * 0.062, gy, 0)], 6)
        parts.append(K.sweep(f'Post{side}', post, K.rrect(0.026, 0.036, 0.009, 2), 'Tool_Teal', up=(0, 0, 1)))
        parts.append(K.lathe(f'GripCap{side}', [(0, -0.008), (0.021, -0.008), (0.023, -0.004), (0.023, 0.005), (0.018, 0.010), (0, 0.010)],
                             'Tool_Brass', loc=(side * 0.055, gy, 0), axis=(-side, 0, 0), n=18))
        parts.append(K.bolt(f'PostBolt{side}', base + rad * 0.008 + V(0, 0, 0.0185), (0, 0, 1), 0.0058, 0.0034, 'Tool_Brass'))
        parts.append(K.bolt(f'CapBolt{side}', V(side * 0.062, gy, 0.0185), (0, 0, 1), 0.0050, 0.0030, 'Tool_Brass'))
    prof = [(0, -0.049), (0.0155, -0.049)] + [(0.0160 + 0.0032 * (0.5 + 0.5 * math.cos(2 * math.pi * k / 4.0)), -0.046 + 0.092 * k / 36)
                                              for k in range(37)] + [(0.0155, 0.049), (0, 0.049)]
    parts.append(K.lathe('Grip', prof, 'Tool_GripRed', loc=(0, gy, 0), axis=(1, 0, 0), n=14, smooth_angle=70, weighted=False))

    # copper pipes along the outer rim (leg panels up to the coil collars) with brass saddle clamps
    for side in (1, -1):
        if side > 0:
            sa, sb = 0.055, Lg + Rc * math.radians(58)
        else:
            sa, sb = Lg + Rc * math.radians(122), S - 0.055
        pth = [p + V(0, 0, 0.021) for p in u_path(0.088, sa, sb, 0.008)]
        parts.append(K.tube(f'Pipe{side}', pth, 0.0058, 'Tool_Copper', n=10))
        T, Nn, B = K.frames(pth, False, (0, 0, 1))
        for k in (0.16, 0.52, 0.86):
            i = int(k * (len(pth) - 1))
            ring = [pth[i] + (B[i] * math.cos(2 * math.pi * j / 12) + Nn[i] * math.sin(2 * math.pi * j / 12)) * 0.0082 for j in range(12)]
            parts.append(K.sweep(f'PipeClamp{side}{k}', ring, K.rrect(0.0065, 0.0026, 0.001, 1), 'Tool_Brass', closed=True, up=T[i],
                                 smooth_angle=50, weighted=False))
    # maroon leg panels with brass vent grilles on the outer flanks
    for side in (1, -1):
        px = side * (Rc + 0.0835)
        py = yc - Lg + 0.078
        parts.append(K.rbox(f'LegPanel{side}', (0.012, 0.092, 0.074), 0.004, 'Tool_Maroon', loc=(px, py, 0)))
        parts.append(K.rbox(f'Vent{side}', (0.004, 0.050, 0.040), 0.002, 'Tool_Brass', loc=(px + side * 0.0065, py, -0.004)))
        for k in range(4):
            parts.append(K.rbox(f'VentSlot{side}{k}', (0.004, 0.040, 0.0045), 0.0015, 'Tool_Ink', seg=1,
                                loc=(px + side * 0.0080, py, -0.017 + k * 0.0088)))
        for (dy, dz) in ((-0.038, 0.029), (0.038, 0.029), (-0.038, -0.029), (0.038, -0.029)):
            parts.append(K.bolt(f'PanelBolt{side}{dy}{dz}', (px + side * 0.006, py + dy, dz), (side, 0, 0), 0.0042, 0.0026, 'Tool_Brass', n=8))

    # pole stacks: cream hex collar, copper ring, ribbed ceramic insulator, steel face + cyan ring (pointing -Y)
    for side in (1, -1):
        x = side * (Rc + 0.010)
        y0 = yc - Lg
        parts.append(K.lathe(f'Hex{side}', [(0, 0.0), (0.054, 0.0), (0.058, -0.004), (0.058, -0.024), (0.054, -0.028), (0, -0.028)],
                             'Tool_Ceramic', loc=(x, y0 + 0.006, 0), axis=(0, 1, 0), n=6, x_hint=(1, 0, 0), smooth_angle=35))
        parts.append(K.lathe(f'CopRing{side}', [(0, 0.0), (0.042, 0.0), (0.044, -0.003), (0.044, -0.009), (0.042, -0.012), (0, -0.012)],
                             'Tool_Copper', loc=(x, y0 - 0.022, 0), axis=(0, 1, 0), n=28))
        ins = [(0, 0.0)]
        for k in range(3):
            z = -0.011 * k
            ins += [(0.033, z), (0.038, z - 0.003), (0.038, z - 0.007), (0.032, z - 0.010)]
        ins += [(0.031, -0.034), (0, -0.034)]
        parts.append(K.lathe(f'Insul{side}', ins, 'Tool_Ceramic', loc=(x, y0 - 0.034, 0), axis=(0, 1, 0), n=22, smooth_angle=50))
        parts.append(K.lathe(f'PoleFace{side}', [(0, 0.0), (0.031, 0.0), (0.031, -0.006), (0.027, -0.009), (0, -0.009)],
                             'Tool_SteelDk', loc=(x, y0 - 0.068, 0), axis=(0, 1, 0), n=28))
        ring = [V(x, y0 - 0.075, 0) + V(math.cos(2 * math.pi * k / 24), 0, math.sin(2 * math.pi * k / 24)) * 0.022 for k in range(24)]
        parts.append(K.tube(f'PoleGlow{side}', ring, 0.0037, 'Tool_NeonCyan', n=6, closed=True))
        parts.append(K.lathe(f'PoleCore{side}', [(0, 0.0), (0.013, 0.0), (0.011, -0.004), (0, -0.005)], 'Tool_NeonCyan',
                             loc=(x, y0 - 0.075, 0), axis=(0, 1, 0), n=16))
    # model-level pose: poles raised toward MuzzlePos, broad face tipped toward the player
    Mpose = Matrix.Translation(V(0, MAG_POSE[2], MAG_POSE[1])) @ Matrix.Rotation(math.radians(MAG_POSE[0]), 4, 'X')
    for o in parts:
        if o:
            o.data.transform(Mpose)
            o.data.update()
    ship(parts, 'Magnet', ao_dist=0.07)


# =====================================================================================
# 4. POCKET HOPPER: teal box with brass funnel; gauge face toward the player (+Y), crank on +X
# =====================================================================================
def coin(name, loc, normal, R=0.021, T=0.0066, x_hint=None, m='Tool_Coin'):
    """Little star token: raised rim lathe + embossed five-point star."""
    h = T / 2
    prof = [(0, h - 0.0011), (R * 0.70, h - 0.0011), (R * 0.76, h), (R * 0.95, h), (R, h - 0.0013),
            (R, -h + 0.0013), (R * 0.95, -h), (0, -h)]
    out = [K.lathe(name, prof, m, loc, normal, n=16, smooth_angle=45, x_hint=x_hint)]
    star = []
    for k in range(10):
        a = math.pi / 2 + math.pi * k / 5
        rr = R * (0.56 if k % 2 == 0 else 0.24)
        star.append((rr * math.cos(a), rr * math.sin(a)))
    nrm = V(normal).normalized()
    out.append(K.extrude_outline(name + 'Star', star, 0.0016, m, bev=0.0004, seg=1, loc=V(loc) + nrm * (h - 0.0008),
                                 z_dir=nrm, x_hint=x_hint))
    return out


def build_hopper():
    C.reset()
    parts = []
    rnd = random.Random(7)
    cx, cy, cz = 0.0, -0.060, -0.030
    hx, hy, hz = 0.105, 0.085, 0.088
    top, bot, fy, sx = cz + hz, cz - hz, cy + hy, cx + hx  # top z, bottom z, front(+Y) face y, side(+X) face x
    parts.append(K.rbox('Box', (2 * hx, 2 * hy, 2 * hz), 0.014, 'Tool_Teal', loc=(cx, cy, cz)))
    # brass triangular corner plates with screws (a cube corner clipped by the diagonal plane)
    cs = 0.058
    for ix in (1, -1):
        for iy in (1, -1):
            for iz in (1, -1):
                sg = V((ix, iy, iz))
                outer = V((cx + ix * (hx + 0.0032), cy + iy * (hy + 0.0032), cz + iz * (hz + 0.0032)))
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=cs)
                bmesh.ops.translate(bm, vec=outer - sg * (cs / 2), verts=bm.verts)
                res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-6,
                                             plane_co=outer - sg * (cs * 0.96 / 3), plane_no=-sg, clear_outer=True)
                bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > math.radians(30)], offset=0.0032,
                                offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
                me = bpy.data.meshes.new(f'Corner{ix}{iy}{iz}')
                bm.to_mesh(me)
                bm.free()
                parts.append(K.finish(C.link(me, f'Corner{ix}{iy}{iz}', 'Tool_Brass'), 38, True))
                for ax in range(3):
                    if ax == 2 and iz < 0:
                        continue
                    nrm = V((ix if ax == 0 else 0, iy if ax == 1 else 0, iz if ax == 2 else 0))
                    p = outer - sg * (cs * 0.28)
                    p[ax] = outer[ax]
                    parts.append(K.bolt(f'CScrew{ix}{iy}{iz}{ax}', p, nrm, 0.0046, 0.0024, 'Tool_Brass', n=8))
    # feet: brass spool + maroon pad
    for ix in (1, -1):
        for iy in (1, -1):
            fl = (cx + ix * 0.070, cy + iy * 0.052, bot)
            parts.append(K.lathe(f'Foot{ix}{iy}', [(0, 0.002), (0.015, 0.002), (0.017, -0.004), (0.013, -0.009), (0.017, -0.014), (0, -0.014)],
                                 'Tool_Brass', loc=fl, axis=(0, 0, 1), n=16))
            parts.append(K.lathe(f'FootPad{ix}{iy}', [(0, 0.0), (0.019, 0.0), (0.021, -0.003), (0.020, -0.008), (0, -0.008)],
                                 'Tool_Maroon', loc=(fl[0], fl[1], bot - 0.014), axis=(0, 0, 1), n=16))

    # ---- funnel: riveted collar, flared brass cone with ribs + rolled rim, dark liner, heap of coins
    fz0, fz1 = top + 0.026, top + 0.122
    rb, rt = 0.060, 0.128

    def fr(z):
        t = min(1.0, max(0.0, (z - fz0) / (fz1 - fz0)))
        return rb + (rt - rb) * t ** 1.18
    parts.append(K.ring_band('Collar', (cx, cy, top + 0.014), (0, 0, 1), 0.050, 0.068, 0.030, 'Tool_Brass', n=36, bev=0.004))
    parts.append(K.ring_band('CollarBead', (cx, cy, top + 0.031), (0, 0, 1), 0.050, 0.064, 0.006, 'Tool_BrassDk', n=32, bev=0.002))
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        d = V(math.cos(a), math.sin(a), 0)
        parts.append(K.bolt(f'Rivet{k}', V(cx, cy, top + 0.014) + d * 0.068, d, 0.0042, 0.0028, 'Tool_Copper', n=8))
    prof = [(0, fz0 - 0.004), (rb - 0.004, fz0 - 0.004)]
    for k in range(9):
        z = fz0 + (fz1 - fz0) * k / 8
        prof.append((fr(z), z))
    prof += [(rt + 0.006, fz1 + 0.002), (rt + 0.008, fz1 + 0.006), (rt + 0.005, fz1 + 0.010), (rt - 0.001, fz1 + 0.009),
             (rt - 0.006, fz1 + 0.004)]
    for k in range(8, -1, -1):
        z = fz0 + 0.014 + (fz1 - 0.002 - fz0 - 0.014) * k / 8
        prof.append((fr(z) - 0.006, z))
    prof.append((0, fz0 + 0.014))
    parts.append(K.lathe('Funnel', prof, 'Tool_Brass', loc=(cx, cy, 0), axis=(0, 0, 1), n=44, smooth_angle=50))
    # inner liner (darker brass) so the bowl reads from above
    lin = [(fr(z) - 0.0068, z) for z in [fz0 + 0.02 + (fz1 - 0.006 - fz0 - 0.02) * k / 5 for k in range(6)]]
    parts.append(K.lathe('Liner', [(lin[0][0] - 0.004, lin[0][1] - 0.002)] + lin + [(lin[-1][0] - 0.0006, lin[-1][1] + 0.001)],
                         'Tool_BrassDk', loc=(cx, cy, 0), axis=(0, 0, 1), n=44, smooth_angle=50, weighted=False))
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.31
        d = V(math.cos(a), math.sin(a), 0)
        pth = [V(cx, cy, 0) + d * (fr(z) + 0.0012) + V(0, 0, z) for z in [fz0 + 0.008 + (fz1 - fz0 - 0.010) * j / 5 for j in range(6)]]
        parts.append(K.sweep(f'Rib{k}', pth, K.rrect(0.0075, 0.0036, 0.0014, 1), 'Tool_BrassDk', up=d, weighted=False, smooth_angle=50))
    # coin heap
    hz0 = fz1 - 0.028
    parts.append(K.lathe('Heap', [(0, hz0 + 0.012), (0.06, hz0 + 0.006), (fr(hz0) - 0.007, hz0 - 0.002), (fr(hz0) - 0.007, hz0 - 0.008),
                                  (0, hz0 - 0.008)], 'Tool_Coin', loc=(cx, cy, 0), axis=(0, 0, 1), n=24, weighted=False))
    spots = [(0.0, 0.0)] + [(0.046, 2 * math.pi * k / 5 + 0.4) for k in range(5)] + [(0.088, 2 * math.pi * k / 7 + 0.1) for k in range(7)]
    for i, (r, a) in enumerate(spots):
        d = V(math.cos(a), math.sin(a), 0)
        zc = hz0 + 0.020 * (1 - (r / 0.11) ** 2) + 0.006 + rnd.uniform(-0.002, 0.003)
        tilt = math.radians(8 + 26 * r / 0.09 + rnd.uniform(-6, 6))
        nrm = (V(0, 0, 1) * math.cos(tilt) + d * math.sin(tilt)).normalized()
        jit = V(rnd.uniform(-0.006, 0.006), rnd.uniform(-0.006, 0.006), 0)
        parts += coin(f'Coin{i}', V(cx, cy, 0) + d * r + jit + V(0, 0, zc), nrm, R=0.0235,
                      x_hint=V(math.cos(rnd.uniform(0, 6.28)), math.sin(rnd.uniform(0, 6.28)), 0))

    # ---- player-facing (+Y) face: gauge, maroon vent pills, cyan lamps, coin chute
    gz = cz + 0.022
    parts += K.gauge('Gauge', (cx, fy + 0.001, gz), (0, 1, 0), 0.040, x_hint=(-1, 0, 0), needle_deg=38)
    for side in (1, -1):
        vx = cx + side * 0.071
        for k in range(4):
            parts.append(K.extrude_outline(f'Vent{side}{k}', K.rrect(0.030, 0.0082, 0.0041, 2), 0.008, 'Tool_Maroon', bev=0.0015, seg=1,
                                           loc=(vx, fy + 0.001, gz - 0.030 + k * 0.0145), z_dir=(0, 1, 0), x_hint=(1, 0, 0)))
        parts.append(K.extrude_outline(f'LampRim{side}', K.rrect(0.026, 0.0095, 0.0047, 3), 0.006, 'Tool_TealDk', bev=0.001, seg=1,
                                       loc=(cx + side * 0.064, fy + 0.0015, gz + 0.040), z_dir=(0, 1, 0), x_hint=(1, 0, 0)))
        parts.append(K.extrude_outline(f'Lamp{side}', K.rrect(0.021, 0.0056, 0.0028, 3), 0.006, 'Tool_NeonCyan', bev=0.001, seg=1,
                                       loc=(cx + side * 0.064, fy + 0.0035, gz + 0.040), z_dir=(0, 1, 0), x_hint=(1, 0, 0)))
    # chute: maroon hood over a dark mouth, cream tray with side walls sliding coins out
    hzb, hzt = bot + 0.008, gz - 0.054
    parts.append(K.rbox('ChuteMouth', (0.066, 0.006, hzt - hzb - 0.010), 0.002, 'Tool_Ink', loc=(cx, fy + 0.001, (hzb + hzt) / 2 - 0.006), seg=1))
    parts.append(K.rbox('HoodTop', (0.094, 0.026, 0.016), 0.006, 'Tool_Maroon', loc=(cx, fy + 0.011, hzt - 0.004)))
    for side in (1, -1):
        parts.append(K.rbox(f'HoodLeg{side}', (0.016, 0.026, hzt - hzb), 0.006, 'Tool_Maroon', loc=(cx + side * 0.039, fy + 0.011, (hzb + hzt) / 2 - 0.004)))
        parts.append(K.bolt(f'HoodBolt{side}', (cx + side * 0.033, fy + 0.0245, hzt - 0.004), (0, 1, 0), 0.0042, 0.0026, 'Tool_Brass', n=8))
    tilt = math.radians(28)
    td = V(0, math.cos(tilt), -math.sin(tilt))
    tn = V(0, math.sin(tilt), math.cos(tilt))
    t0 = V(cx, fy + 0.006, hzb + 0.004)
    tl = 0.080
    parts.append(K.rbox('Tray', (0.062, tl, 0.006), 0.0025, 'Tool_Cream', loc=t0 + td * (tl / 2), z_dir=tn, x_hint=(1, 0, 0), seg=2))
    for side in (1, -1):
        wall = K.extrude_outline(f'TrayWall{side}', [(0, 0), (tl, 0), (tl, 0.010), (0.006, 0.026), (0, 0.026)], 0.006, 'Tool_Cream',
                                 bev=0.0018, seg=2)
        Mw = Matrix((td, tn, V((1, 0, 0)))).transposed().to_4x4()
        Mw.translation = t0 + V(side * 0.034, 0, 0) - tn * 0.003
        wall.data.transform(Mw)
        wall.data.update()
        parts.append(wall)
    for i, (u, w) in enumerate(((0.030, -0.010), (0.060, 0.012))):
        parts += coin(f'TrayCoin{i}', t0 + td * u + V(w, 0, 0) + tn * 0.0075, (tn + td * 0.18).normalized(), x_hint=(1, 0.2 * i, 0))

    # ---- +X side: crank on a brass hub plate, three cream stripes
    hub = V(sx, cy + 0.022, cz + 0.004)
    parts.append(K.lathe('HubPlate', [(0, 0.0055), (0.026, 0.0055), (0.030, 0.0025), (0.030, -0.002), (0, -0.002)], 'Tool_Brass',
                         loc=hub, axis=(1, 0, 0), n=28))
    parts += K.bolt_ring('HubBolt', hub + V(0.0055, 0, 0), (1, 0, 0), 0.022, 4, r=0.0036, phase=math.radians(45))
    parts.append(K.lathe('HubBoss', [(0, 0.020), (0.010, 0.020), (0.0125, 0.017), (0.0125, 0.004), (0.016, 0.0), (0, 0.0)], 'Tool_BrassDk',
                         loc=hub + V(0.005, 0, 0), axis=(1, 0, 0), n=20))
    knob_c = hub + V(0, 0.034, -0.052)
    arm_dir = (knob_c - hub).normalized()
    alen = (knob_c - hub).length
    arm_ol = ([(math.cos(a) * 0.0115, math.sin(a) * 0.0115) for a in [math.pi / 2 + math.pi * k / 10 for k in range(11)]] +
              [(alen + math.cos(a) * 0.0095, math.sin(a) * 0.0095) for a in [-math.pi / 2 + math.pi * k / 10 for k in range(11)]])
    arm = K.extrude_outline('CrankArm', arm_ol, 0.007, 'Tool_Brass', bev=0.002, seg=2)
    Ma = Matrix((arm_dir, V((1, 0, 0)).cross(arm_dir), V((1, 0, 0)))).transposed().to_4x4()
    Ma.translation = hub + V(0.024, 0, 0)
    arm.data.transform(Ma)
    arm.data.update()
    parts.append(arm)
    parts.append(K.bolt('ArmNut', hub + V(0.0275, 0, 0), (1, 0, 0), 0.0075, 0.0045, 'Tool_Brass', kind='hex'))
    kp = [(0, -0.002), (0.0095, -0.002), (0.0105, 0.002)] + [(0.0125 + 0.0012 * (0.5 + 0.5 * math.cos(2 * math.pi * k / 3.0)), 0.004 + 0.036 * k / 18)
                                                             for k in range(19)] + [(0.0115, 0.042), (0, 0.042)]
    parts.append(K.lathe('Knob', kp, 'Tool_GripRed', loc=knob_c + V(0.0275, 0, 0), axis=(1, 0, 0), n=14, smooth_angle=60, weighted=False))
    parts.append(K.lathe('KnobCap', [(0, 0.0), (0.0128, 0.0), (0.0132, 0.003), (0.010, 0.0062), (0, 0.0068)], 'Tool_Brass',
                         loc=knob_c + V(0.0695, 0, 0), axis=(1, 0, 0), n=16))
    for k in range(3):
        parts.append(K.extrude_outline(f'Stripe{k}', K.rrect(0.0085, 0.072, 0.00425, 2), 0.005, 'Tool_Cream', bev=0.0012, seg=1,
                                       loc=(sx + 0.001, cy - 0.032 - 0.016 * k, cz - 0.018), z_dir=(1, 0, 0), x_hint=(0, 1, 0)))
    # folding carry handle at the back-top corner on the crank side, tilted back
    hy0 = cy - hy + 0.018
    lean = math.radians(32)
    up = V(0, -math.sin(lean), math.cos(lean))
    hl = 0.058
    for i, px in enumerate((cx + 0.030, cx + 0.093)):
        piv = V(px, hy0, top + 0.006)
        parts.append(K.lathe(f'HingeBoss{i}', [(0, -0.008), (0.010, -0.008), (0.011, -0.005), (0.011, 0.005), (0.010, 0.008), (0, 0.008)],
                             'Tool_BrassDk', loc=piv, axis=(1, 0, 0), n=14))
        strap = K.rbox(f'Strap{i}', (0.0065, 0.015, hl + 0.012), 0.0028, 'Tool_Brass', seg=2, loc=piv + up * (hl / 2) + V(0.0065 * (1 if i else -1), 0, 0),
                       z_dir=up, x_hint=(1, 0, 0))
        parts.append(strap)
        parts.append(K.bolt(f'StrapBolt{i}', piv + V(0.010 * (1 if i else -1), 0, 0), (1 if i else -1, 0, 0), 0.0042, 0.0026, 'Tool_Brass', n=8))
    gc = V((cx + 0.030 + cx + 0.093) / 2, hy0, top + 0.006) + up * hl
    gp = [(0, -0.026), (0.0105, -0.026)] + [(0.0108 + 0.0016 * (0.5 + 0.5 * math.cos(2 * math.pi * k / 4.0)), -0.024 + 0.048 * k / 20)
                                           for k in range(21)] + [(0.0105, 0.026), (0, 0.026)]
    parts.append(K.lathe('HandleGrip', gp, 'Tool_Cream', loc=gc, axis=(1, 0, 0), n=14, smooth_angle=60, weighted=False))
    # model-level pose: top tipped toward the player so the coin-filled funnel and the gauge both read
    Mpose = Matrix.Translation(V(0, HOP_POSE[2], HOP_POSE[1])) @ Matrix.Rotation(math.radians(HOP_POSE[0]), 4, 'X')
    for o in parts:
        if o:
            o.data.transform(Mpose)
            o.data.update()
    ship(parts, 'HopperTool', ao_dist=0.07)


# =====================================================================================
# 5. CYCLONE VORTEX CANNON: barrel along Y, intake bell forward (-Y), glass coin canister,
#    rear pistol grip + ribbed hose toward the player (+Y); cyan indicator on the +X side
# =====================================================================================
def build_vortex():
    C.reset()
    parts = []
    rnd = random.Random(11)
    zc = VTX['zc']
    AX = (0, 1, 0)

    def at(y, z=0.0, x=0.0):
        return V(x, y, zc + z)
    # ---- intake bell: brass mouth ring + screws, teal flared shroud, cream cone with radial vanes, brass hub
    yM, yB = -0.350, -0.242          # mouth / bell bottom
    def cone_r(y):
        return 0.030 + (0.110 - 0.030) * ((yB - y) / (yB - yM)) ** 0.9
    ys = [yM + 0.004 + (yB - yM - 0.004) * k / 6 for k in range(7)]
    bell = [(cone_r(y), y) for y in ys] + [(0.0, yB + 0.002)]
    bell = [(cone_r(yM + 0.004) + 0.006, yM + 0.004)] + bell
    parts.append(K.lathe('Bell', [(0, yB + 0.008)] + [(r + 0.0, y) for (r, y) in reversed(bell[1:-1])] + [(bell[0][0], bell[0][1])],
                         'Tool_Cream', loc=at(0) - V(0, 0, 0), axis=AX, n=40, smooth_angle=50))
    shroud = [(0.112, yM + 0.010), (0.124, yM + 0.010), (0.126, yM + 0.022), (0.121, -0.305), (0.110, -0.276), (0.100, -0.254), (0.097, yB + 0.004),
              (0.080, yB + 0.004)] + [(cone_r(y) + 0.004, y) for y in reversed(ys[1:-1])]
    parts.append(K.lathe_closed('Shroud', shroud, 'Tool_Teal', loc=at(0), axis=AX, n=40, smooth_angle=40))
    parts.append(K.ring_band('MouthRing', at(yM + 0.001), AX, 0.104, 0.132, 0.024, 'Tool_Brass', n=36, bev=0.005))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        p = at(yM - 0.0112, 0.118 * math.sin(a), 0.118 * math.cos(a))
        parts.append(K.bolt(f'MouthScrew{k}', p, (0, -1, 0), 0.0058, 0.0030, 'Tool_Brass', n=8))
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.2
        ol = [(0.028, yB - 0.004), (cone_r(yB - 0.004) + 0.001, yB - 0.004), (cone_r(yM + 0.012) + 0.001, yM + 0.012), (0.060, yM + 0.012)]
        vane = K.extrude_outline(f'Vane{k}', ol, 0.0034, 'Tool_Cream', bev=0.0009, seg=1)
        R3 = Matrix(((math.cos(a), 0, -math.sin(a)), (0, 1, 0), (math.sin(a), 0, math.cos(a))))
        Mv = (R3 @ Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1)))).to_4x4()
        Mv.translation = at(0)
        vane.data.transform(Mv)
        vane.data.update()
        parts.append(vane)
    parts.append(K.lathe('Hub', [(0, yB - 0.030), (0.010, yB - 0.028), (0.022, yB - 0.018), (0.030, yB - 0.004), (0.030, yB + 0.004), (0, yB + 0.004)],
                         'Tool_BrassDk', loc=at(0), axis=AX, n=24))
    # side cheeks with brass louvres on the shroud
    for side in (1, -1):
        cxp = side * 0.104
        parts.append(K.rbox(f'Cheek{side}', (0.036, 0.066, 0.078), 0.010, 'Tool_Teal', loc=at(-0.286, 0.0, cxp)))
        parts.append(K.rbox(f'CheekRecess{side}', (0.006, 0.050, 0.058), 0.002, 'Tool_TealDk', loc=at(-0.286, 0.0, cxp + side * 0.0172), seg=1))
        for k in range(5):
            parts.append(K.rbox(f'CheekSlat{side}{k}', (0.008, 0.046, 0.0058), 0.0022, 'Tool_Brass', seg=1,
                                loc=at(-0.286, -0.0216 + 0.0108 * k, cxp + side * 0.0195)))
    # ---- glass canister with swirling golden tokens, copper bands either end
    y0, y1, Rg = -0.232, 0.004, 0.084
    parts.append(K.lathe('Canister', [(Rg - 0.002, y0 - 0.004), (Rg, y0), (Rg, y1), (Rg - 0.002, y1 + 0.004)], 'Glass', loc=at(0), axis=AX, n=44,
                         smooth_angle=60, weighted=False))
    for i, yb in enumerate((y0 - 0.002, y1 + 0.004)):
        parts.append(K.ring_band(f'Band{i}', at(yb), AX, 0.076, 0.098, 0.024, 'Tool_Copper', n=28, bev=0.004))
        for k, a in enumerate((60, 100, 140)):
            ar = math.radians(a)
            d = V(math.cos(ar), 0, math.sin(ar))
            parts.append(K.bolt(f'BandScrew{i}{k}', at(yb) + d * 0.098, d, 0.0052, 0.0028, 'Tool_Brass', n=8))
    parts.append(K.lathe('CanCore', [(0, y0), (0.012, y0), (0.012, y1), (0, y1)], 'Tool_BrassDk', loc=at(0), axis=AX, n=12))
    for i in range(16):
        t = (i + 0.5) / 16
        a = 2 * math.pi * 2.1 * t + 0.4
        r = 0.046 + 0.014 * math.sin(7.0 * t + 1.0)
        pos = at(y0 + 0.022 + (y1 - y0 - 0.044) * t, r * math.sin(a), r * math.cos(a))
        rad = V(math.cos(a), 0, math.sin(a))
        tng = V(-math.sin(a), 0, math.cos(a))
        nrm = (tng * 0.75 + V(0, 1, 0) * rnd.uniform(-0.5, 0.5) + rad * rnd.uniform(-0.3, 0.3)).normalized()
        parts += coin(f'VCoin{i}', pos, nrm, R=0.0205, T=0.0062, x_hint=rad, m='Tool_TokenGlow')
    for j in range(3):
        ph = 2 * math.pi * j / 3
        pth, ups = [], []
        for k in range(34):
            t = k / 33
            a = ph + 2 * math.pi * 1.25 * t
            r = 0.026 + 0.040 * math.sin(math.pi * t) ** 0.7
            pth.append(at(y0 + 0.010 + (y1 - y0 - 0.020) * t, r * math.sin(a), r * math.cos(a)))
        parts.append(K.sweep(f'Swirl{j}', pth, [(0.00425, 0.0008), (-0.00425, 0.0008), (-0.00425, -0.0008), (0.00425, -0.0008)],
                             'Tool_SwirlGlow', up=(0, 1, 0), weighted=False,
                             scale=lambda t: (0.35 + 0.65 * math.sin(math.pi * t) ** 0.5, 1.0)))
    # ---- top carry handle: cream posts, maroon ribbed grip between brass caps
    hz = 0.150
    for i, (yb, yt) in enumerate(((-0.262, -0.232), (0.000, -0.030))):
        post = K.catmull([at(yb, 0.080), at(yb + (yt - yb) * 0.25, 0.112), at(yt, hz - 0.010), at(yt + (0.010 if i == 0 else -0.010), hz)], 5)
        parts.append(K.sweep(f'TopPost{i}', post, K.rrect(0.030, 0.024, 0.008, 2), 'Tool_Cream', up=(1, 0, 0)))
        parts.append(K.bolt(f'TopPostBolt{i}', at(yb + (yt - yb) * 0.3, 0.118, 0.0151), (1, 0, 0), 0.0050, 0.0028, 'Tool_Brass', n=8))
        parts.append(K.lathe(f'TopCap{i}', [(0, -0.009), (0.019, -0.009), (0.021, -0.005), (0.021, 0.005), (0.017, 0.009), (0, 0.009)], 'Tool_Brass',
                             loc=at(-0.223 if i == 0 else -0.039, hz), axis=AX, n=16))
    gp = [(0, -0.084), (0.0160, -0.084)] + [(0.0165 + 0.0035 * (0.5 + 0.5 * math.cos(2 * math.pi * k / 3.0)), -0.080 + 0.160 * k / 30)
                                            for k in range(31)] + [(0.016, 0.084), (0, 0.084)]
    parts.append(K.lathe('TopGrip', gp, 'Tool_GripRed', loc=at(-0.131, hz), axis=AX, n=14, smooth_angle=60, weighted=False))
    # ---- belly rail (cream, slotted) + maroon skids with brass pads
    parts.append(K.rbox('Rail', (0.058, 0.250, 0.030), 0.008, 'Tool_Cream', loc=at(-0.115, -0.098)))
    for k in range(6):
        parts.append(K.rbox(f'RailSlot{k}', (0.004, 0.022, 0.0075), 0.0025, 'Tool_Ink', seg=1, loc=at(-0.185 + 0.028 * k, -0.100, 0.0285)))
    for i, (yc_, ln) in enumerate(((-0.288, 0.070), (0.072, 0.092))):
        parts.append(K.rbox(f'Skid{i}', (0.104, ln, 0.026), 0.008, 'Tool_Maroon', loc=at(yc_, -0.112)))
        for sx_ in (1, -1):
            parts.append(K.lathe(f'SkidPad{i}{sx_}', [(0, 0.0), (0.012, 0.0), (0.013, -0.004), (0.010, -0.007), (0, -0.007)], 'Tool_Brass',
                                 loc=at(yc_, -0.125, sx_ * 0.034), axis=(0, 0, 1), n=12))
    # ---- rear housing (octagonal teal), louvres on the upper flank, cyan indicator on the +X side
    yr0, yr1, Rr = 0.016, 0.128, 0.104
    parts.append(K.lathe('RearHousing', [(0, yr0), (Rr - 0.008, yr0), (Rr, yr0 + 0.008), (Rr, yr1 - 0.008), (Rr - 0.008, yr1), (0, yr1)],
                         'Tool_Teal', loc=at(0), axis=AX, n=8, x_hint=(math.cos(math.radians(22.5)), 0, math.sin(math.radians(22.5))),
                         smooth_angle=30))
    fd = Rr * math.cos(math.radians(22.5))  # flat-face distance
    for side in (1, -1):
        nrm = V(side * math.cos(math.radians(45)), 0, math.sin(math.radians(45)))
        c0 = at(0.072) + nrm * fd
        parts.append(K.rbox(f'RearRecess{side}', (0.072, 0.054, 0.008), 0.003, 'Tool_TealDk', loc=c0, z_dir=nrm, x_hint=(0, 1, 0), seg=1))
        tx = nrm.cross(V(0, 1, 0)).normalized()
        for k in range(5):
            parts.append(K.rbox(f'RearSlat{side}{k}', (0.066, 0.0062, 0.006), 0.0022, 'Tool_Brass', seg=1,
                                loc=c0 + nrm * 0.0035 + tx * (-0.020 + 0.010 * k), z_dir=nrm, x_hint=(0, 1, 0)))
    ic = at(0.072, 0.0, fd)
    parts.append(K.rbox('IndPlate', (0.006, 0.052, 0.036), 0.004, 'Tool_TealDk', loc=ic + V(0.002, 0, 0), seg=2))
    for k in range(3):
        parts.append(K.rbox(f'IndBar{k}', (0.004, 0.034, 0.0056), 0.0025, 'Tool_NeonCyan', seg=1, loc=ic + V(0.0045, 0, -0.010 + 0.010 * k)))
    for dy, dz in ((-0.021, 0.013), (0.021, 0.013), (-0.021, -0.013), (0.021, -0.013)):
        parts.append(K.bolt(f'IndScrew{dy}{dz}', ic + V(0.005, dy, dz), (1, 0, 0), 0.0030, 0.0018, 'Tool_Brass', n=8))
    # ---- hose coupling + ribbed black hose looping back and down
    hc = at(yr1, -0.034)
    parts.append(K.rbox('Coupler', (0.074, 0.050, 0.064), 0.012, 'Tool_Maroon', loc=hc + V(0, 0.018, 0)))
    for k, (yy, rr, w) in enumerate(((0.048, 0.034, 0.014), (0.068, 0.030, 0.010))):
        parts.append(K.ring_band(f'HoseRing{k}', hc + V(0, yy, 0), AX, rr - 0.010, rr, w, 'Tool_Brass', n=18, bev=0.003))
    hp = K.catmull([hc + V(0, 0.070, 0), hc + V(0, 0.110, -0.004), hc + V(0.010, 0.150, -0.040), hc + V(0.018, 0.160, -0.110),
                    hc + V(0.022, 0.135, -0.180)], 10)
    hp = K.resample(hp, 0.0045)
    parts.append(K.tube('Hose', hp, 0.024, 'Tool_Rubber', n=10, radii=lambda t: 0.0225 + 0.0030 * math.cos(2 * math.pi * t * 44)))
    # ---- rear pistol grip: teal frame rising off the housing, cream grip with finger grooves, red trigger
    fr = K.catmull([at(0.030, 0.090), at(0.040, 0.150), at(0.080, 0.168), at(0.150, 0.168), at(0.186, 0.140)], 6)
    parts.append(K.sweep('GripFrame', fr, K.rrect(0.026, 0.030, 0.009, 2), 'Tool_Teal', up=(1, 0, 0)))
    gpath = K.catmull([at(0.178, 0.150), at(0.198, 0.100), at(0.200, 0.040), at(0.185, 0.000)], 6)
    parts.append(K.sweep('GripHandle', gpath, K.rrect(0.030, 0.034, 0.012, 2), 'Tool_Cream', up=(1, 0, 0),
                         scale=lambda t: (1.0, 1.0 + 0.10 * max(0.0, math.sin(t * math.pi * 4)) * (1 if 0.1 < t < 0.9 else 0))))
    parts.append(K.lathe('GripDome', [(0, 0.010), (0.006, 0.0095), (0.011, 0.006), (0.013, 0.0), (0.013, -0.004), (0, -0.004)], 'Tool_Brass',
                         loc=at(0.044, 0.172), axis=(0, 0, 1), n=16))
    trig = K.catmull([at(0.150, 0.150), at(0.146, 0.128), at(0.152, 0.110)], 5)
    parts.append(K.sweep('Trigger', trig, K.rrect(0.010, 0.008, 0.003, 2), 'Tool_MagRed', up=(1, 0, 0)))
    parts.append(K.bolt('GripPin', at(0.170, 0.150, 0.0135), (1, 0, 0), 0.0045, 0.0026, 'Tool_Brass', n=8))
    # model-level pose: yaw about the intake mouth (rear swings to the player's right so the canister flank shows),
    # then a slight nose-up pitch
    piv = at(yM)
    Myaw = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(VTX_POSE[3]), 4, 'Z') @ Matrix.Translation(-piv)
    Mpose = Matrix.Translation(V(0, VTX_POSE[2], VTX_POSE[1])) @ Matrix.Rotation(math.radians(VTX_POSE[0]), 4, 'X') @ Myaw
    for o in parts:
        if o:
            o.data.transform(Mpose)
            o.data.update()
    ship(parts, 'Vortex', ao_dist=0.07)


BUILDERS = {'Hands': build_hands, 'Shovel': build_shovel, 'Magnet': build_magnet, 'HopperTool': build_hopper,
            'Vortex': build_vortex}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = None
    if '--only' in argv:
        only = argv[argv.index('--only') + 1].split(',')
    if os.environ.get('HAND_CAM'):
        v = [float(x) for x in os.environ['HAND_CAM'].split(',')]
        HAND_CAM.update(wrist=tuple(v[0:3]), fingers=tuple(v[3:6]), back=tuple(v[6:9]), arm=tuple(v[9:12]), scale=v[12])
    if os.environ.get('SHOVEL_POSE'):
        SHOVEL_POSE[:] = [float(x) for x in os.environ['SHOVEL_POSE'].split(',')]
    if os.environ.get('MAG_POSE'):
        MAG_POSE[:] = [float(x) for x in os.environ['MAG_POSE'].split(',')]
    if os.environ.get('HOP_POSE'):
        HOP_POSE[:] = [float(x) for x in os.environ['HOP_POSE'].split(',')]
    if os.environ.get('VTX_POSE'):
        VTX_POSE[:] = [float(x) for x in os.environ['VTX_POSE'].split(',')]
    if os.environ.get('HAND_FLEX'):
        FLEX[:] = [float(x) for x in os.environ['HAND_FLEX'].split(',')]
    C.reset()
    C.write_palette()
    for name, fn in BUILDERS.items():
        if only and name not in only:
            continue
        fn()
    print('TOOLS DONE', STATS)
