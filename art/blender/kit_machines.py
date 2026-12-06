"""Hard-surface kit for the gameplay machines (art/blender/machines.py).

Every solid is smooth-shaded and bevelled by angle with HARDENED normals, so big flat panels stay
crisp while the generous bevels catch the light (the premium stylized look). Builders take a
location/rotation (degrees XYZ) and return one object; assembly helpers return lists.
Units metres, Z up, front = -Y (Unity +Z)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler, Quaternion
import common as C

RAD = math.radians
FACING = {'-y': (90, 0, 0), '+y': (-90, 0, 0), '+x': (0, 90, 0), '-x': (0, -90, 0), '+z': (0, 0, 0), '-z': (180, 0, 0)}


# ---------------------------------------------------------------- low level
def _obj(name, bm, m):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.link(me, name, m)


def place(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    return C.xform(o, loc, rot)


def finish(o, bv=0.0, seg=2, angle=40, harden=True, profile=0.5):
    """Smooth + angle-limited bevel with hardened normals (flat faces stay flat)."""
    o.data.shade_smooth()
    if bv > 0:
        b = o.modifiers.new('bv', 'BEVEL')
        b.width = bv
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = RAD(angle)
        b.harden_normals = harden
        b.use_clamp_overlap = True
        b.profile = profile
        C.apply_mods(o)
    return o


def auto_smooth(o, angle=40):
    """Smooth faces, mark edges sharper than `angle` as sharp (no custom normals)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    _auto_smooth_bm(bm, angle)
    bm.to_mesh(o.data)
    bm.free()
    return o


def _auto_smooth_bm(bm, angle, faces=None):
    lim = RAD(angle)
    for f in (faces if faces is not None else bm.faces):
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) <= lim
        else:
            e.smooth = False


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


# ---------------------------------------------------------------- 2D outlines
def fillet(pts, r, seg=4, closed=True):
    """Rounds every corner of a 2D polygon (convex or concave). r: scalar or per-corner list."""
    P = [Vector((p[0], p[1])) for p in pts]
    n = len(P)
    out = []
    for i in range(n):
        p = P[i]
        if not closed and (i == 0 or i == n - 1):
            out.append(p)
            continue
        a, b = P[i - 1], P[(i + 1) % n]
        rr = r[i] if isinstance(r, (list, tuple)) else r
        d1, d2 = a - p, b - p
        l1, l2 = d1.length, d2.length
        d1.normalize()
        d2.normalize()
        ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        if rr <= 1e-6 or ang < 1e-3 or ang > math.pi - 1e-3:
            out.append(p)
            continue
        t = rr / math.tan(ang * 0.5)
        tmax = min(l1, l2) * 0.5
        if t > tmax:
            t = tmax
            rr = t * math.tan(ang * 0.5)
        p1, p2 = p + d1 * t, p + d2 * t
        c = p + (d1 + d2).normalized() * (rr / math.sin(ang * 0.5))
        a1 = math.atan2(p1.y - c.y, p1.x - c.x)
        a2 = math.atan2(p2.y - c.y, p2.x - c.x)
        da = a2 - a1
        while da > math.pi:
            da -= 2 * math.pi
        while da < -math.pi:
            da += 2 * math.pi
        for k in range(seg + 1):
            aa = a1 + da * k / seg
            out.append(Vector((c.x + rr * math.cos(aa), c.y + rr * math.sin(aa))))
    return [(v.x, v.y) for v in out]


def rrect(w, h, r, seg=4, cx=0.0, cy=0.0):
    """Rounded rectangle, CCW. r scalar or (br, tr, tl, bl)."""
    pts = [(cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2), (cx - w / 2, cy - h / 2)]
    return fillet(pts, list(r) if isinstance(r, (list, tuple)) else r, seg)


def circle(r, n=24, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def star_pts(ro, ri, n=5, a0=90.0):
    return [((ro if i % 2 == 0 else ri) * math.cos(RAD(a0) + math.pi * i / n),
             (ro if i % 2 == 0 else ri) * math.sin(RAD(a0) + math.pi * i / n)) for i in range(2 * n)]


def fillet3d(pts, r, seg=4):
    """Rounds interior corners of a 3D polyline (for pipes & rails)."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        p, a, b = P[i], P[i - 1], P[i + 1]
        d1, d2 = a - p, b - p
        l1, l2 = d1.length, d2.length
        d1.normalize()
        d2.normalize()
        ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        if ang > math.pi - 1e-3:
            out.append(p)
            continue
        rr = r
        t = rr / math.tan(ang * 0.5)
        tmax = min(l1, l2) * 0.5
        if t > tmax:
            t = tmax
            rr = t * math.tan(ang * 0.5)
        p1, p2 = p + d1 * t, p + d2 * t
        c = p + (d1 + d2).normalized() * (rr / math.sin(ang * 0.5))
        v1, v2 = p1 - c, p2 - c
        q = v1.rotation_difference(v2)
        for k in range(seg + 1):
            out.append(c + Quaternion().slerp(q, k / seg) @ v1)
    out.append(P[-1])
    return [tuple(v) for v in out]


# ---------------------------------------------------------------- solids
def _map(axis, a, b, d):
    if axis == 'y':
        return Vector((a, d, b))   # outline in XZ, depth along Y
    if axis == 'x':
        return Vector((d, a, b))   # outline in YZ, depth along X
    return Vector((a, b, d))       # outline in XY, depth along Z


def prism(name, pts, depth, m, axis='y', loc=(0, 0, 0), rot=(0, 0, 0), bv=0.01, seg=2, angle=40, pts2=None):
    """Extrudes a 2D outline (centred on 0 along `axis`). pts2 = optional far-cap outline (taper)."""
    bm = bmesh.new()
    h = depth * 0.5
    A = [bm.verts.new(_map(axis, a, b, -h)) for a, b in pts]
    B = [bm.verts.new(_map(axis, a, b, h)) for a, b in (pts2 or pts)]
    bm.faces.new(A)
    bm.faces.new(B)
    n = len(A)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _obj(name, bm, m)
    finish(o, bv, seg, angle)
    return place(o, loc, rot)


def ring_prism(name, outer, inner, depth, m, axis='y', loc=(0, 0, 0), rot=(0, 0, 0), bv=0.006, seg=2, angle=40):
    """Frame / bezel: region between two outlines with equal vertex counts."""
    bm = bmesh.new()
    h = depth * 0.5
    Ao = [bm.verts.new(_map(axis, a, b, -h)) for a, b in outer]
    Ai = [bm.verts.new(_map(axis, a, b, -h)) for a, b in inner]
    Bo = [bm.verts.new(_map(axis, a, b, h)) for a, b in outer]
    Bi = [bm.verts.new(_map(axis, a, b, h)) for a, b in inner]
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((Ao[i], Ao[j], Ai[j], Ai[i]))
        bm.faces.new((Bo[i], Bi[i], Bi[j], Bo[j]))
        bm.faces.new((Ao[i], Bo[i], Bo[j], Ao[j]))
        bm.faces.new((Ai[i], Ai[j], Bi[j], Bi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _obj(name, bm, m)
    finish(o, bv, seg, angle)
    return place(o, loc, rot)


def loft(name, loops, m, cap_first=True, cap_last=True, bv=0.0, seg=2, angle=40, loc=(0, 0, 0), rot=(0, 0, 0), smooth_angle=40):
    """Lofts closed 3D loops (equal counts) into a shell: trays, hoppers, funnels."""
    bm = bmesh.new()
    V = [[bm.verts.new(Vector(p)) for p in lp] for lp in loops]
    n = len(V[0])
    for a, b in zip(V, V[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_first:
        bm.faces.new(V[0])
    if cap_last:
        bm.faces.new(V[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not bv:
        _auto_smooth_bm(bm, smooth_angle)
    o = _obj(name, bm, m)
    if bv:
        finish(o, bv, seg, angle)
    return place(o, loc, rot)


def rbox(name, size, m, loc=(0, 0, 0), rot=(0, 0, 0), bv=0.012, seg=2, angle=40):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = _obj(name, bm, m)
    finish(o, min(bv, min(size) * 0.45), seg, angle)
    return place(o, loc, rot)


def cyl(name, r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), n=24, bv=0.006, seg=2, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = _obj(name, bm, m)
    finish(o, min(bv, min(r, h) * 0.4), seg, 50)
    return place(o, loc, rot)


def lathe(name, prof, m, loc=(0, 0, 0), rot=(0, 0, 0), n=24, smooth_angle=40, scale=(1, 1, 1)):
    o = C.lathe(name, prof, m, n=n, angle=smooth_angle, scale=scale)
    return place(o, loc, rot)


def capsule(name, r, length, m, loc=(0, 0, 0), rot=(0, 0, 0), n=12, k=3):
    """Pill along Z (total length incl. caps)."""
    hl = max(0.0, length * 0.5 - r)
    prof = [(0.0, -hl - r)]
    for i in range(1, k + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / k
        prof.append((r * math.cos(a), -hl + r * math.sin(a)))
    for i in range(0, k):
        a = (math.pi / 2) * i / k
        prof.append((r * math.cos(a), hl + r * math.sin(a)))
    prof.append((0.0, hl + r))
    o = C.lathe(name, prof, m, n=n, angle=80)
    return place(o, loc, rot)


def sweep(name, path, prof, m, up=(0, 0, 1), closed=False, caps=True, smooth_angle=40):
    """Sweeps a 2D profile (u = side, v = up) along a 3D path."""
    P = [Vector(p) for p in path]
    n = len(P)
    U = Vector(up)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(P):
        if closed:
            t = P[(i + 1) % n] - P[i - 1]
        else:
            t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t.normalize()
        side = t.cross(U)
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        nv = side.cross(t)
        rings.append([bm.verts.new(p + side * u + nv * v) for u, v in prof])
    k = len(prof)
    L = n if closed else n - 1
    for i in range(L):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(k):
            jj = (j + 1) % k
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    if caps and not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _auto_smooth_bm(bm, smooth_angle)
    return _obj(name, bm, m)


def pipe(name, pts, r, m, n=12, bend=None, seg=5):
    """Round pipe through a polyline, corners filleted with radius `bend` (default 2.2 r)."""
    path = fillet3d(pts, bend if bend else r * 2.2, seg)
    return C.tube(name, path, r, m, n=n)


# ---------------------------------------------------------------- details
def screw(name, r, m='Mach_Brass', loc=(0, 0, 0), facing='-y', n=8):
    """Low-poly dome-head screw/rivet sitting on a surface, dome pointing along `facing`."""
    h = r * 0.62
    prof = [(r, -r * 0.2), (r, 0.0), (r * 0.78, h * 0.72), (0.0, h)]
    o = C.lathe(name, prof, m, n=n, angle=85)
    return place(o, loc, FACING[facing])


def screws(prefix, pts, r, m='Mach_Brass', facing='-y', n=8):
    return [screw(f'{prefix}_{i}', r, m, p, facing, n) for i, p in enumerate(pts)]


def rect_pts(cx, cz, w, h, nx, nz, y, plane='xz'):
    """Perimeter points of a rectangle (nx per horizontal edge, nz per vertical edge), for screw rows."""
    out = []
    for i in range(nx):
        x = cx - w / 2 + w * i / max(1, nx - 1)
        out += [(x, cz - h / 2), (x, cz + h / 2)]
    for k in range(1, nz - 1):
        z = cz - h / 2 + h * k / max(1, nz - 1)
        out += [(cx - w / 2, z), (cx + w / 2, z)]
    if plane == 'xz':
        return [(a, y, b) for a, b in out]
    return [(y, a, b) for a, b in out]  # 'yz': first coord is y


_TOKEN_CACHE = {}


def _token_mesh(r, n, both, m):
    key = (round(r, 4), n, both, m)
    if key in _TOKEN_CACHE:
        return _TOKEN_CACHE[key]
    t = r * 0.24
    h = t * 0.5
    f = h - t * 0.16
    top = [(0.0, f), (0.70 * r, f), (0.80 * r, h), (0.93 * r, h), (r, h * 0.42)]
    prof = [(rr, -z) for rr, z in top] + list(reversed(top))
    bm = bmesh.new()
    rings = []
    for rr, z in prof:
        if rr < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((rr * math.cos(2 * math.pi * i / n), rr * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _auto_smooth_bm(bm, 33)
    star_faces = []
    for side in ((1, -1) if both else (1,)):
        sp = star_pts(0.60 * r, 0.25 * r)
        z0 = side * (f - 0.001)
        base = [bm.verts.new((x, y, z0)) for x, y in sp]
        rim = [bm.verts.new((x * 0.93, y * 0.93, side * (f + t * 0.07))) for x, y in sp]
        apex = bm.verts.new((0, 0, side * (f + t * 0.30)))
        k = len(sp)
        for i in range(k):
            j = (i + 1) % k
            q = (base[i], base[j], rim[j], rim[i]) if side > 0 else (base[j], base[i], rim[i], rim[j])
            star_faces.append(bm.faces.new(q))
            tr = (rim[i], rim[j], apex) if side > 0 else (rim[j], rim[i], apex)
            star_faces.append(bm.faces.new(tr))
    for fc in star_faces:
        fc.smooth = False
    me = bpy.data.meshes.new('TokenSrc')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(C.mat(m))
    _TOKEN_CACHE[key] = me
    return me


def token(name, r, loc=(0, 0, 0), rot=(0, 0, 0), m='Mach_TokenGold', n=18, both=True):
    """Chunky star token (v2_token.png): raised rim, recessed field, faceted embossed star. Faces +-Z."""
    me = _token_mesh(r, n, both, m).copy()
    me.name = name
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return place(o, loc, rot)


def token_pile(prefix, specs, r, n=16, both=False):
    """specs: list of (x, y, z, rx, ry, rz)."""
    return [token(f'{prefix}_{i}', r, s[:3], s[3:], n=n, both=both) for i, s in enumerate(specs)]


def star_relief(name, ro, ri, h, m, loc=(0, 0, 0), rot=(0, 0, 0), wall=0.25):
    """Faceted raised star (emblems). Built facing +Z on z=0."""
    bm = bmesh.new()
    sp = star_pts(ro, ri)
    base = [bm.verts.new((x, y, 0)) for x, y in sp]
    rim = [bm.verts.new((x * 0.94, y * 0.94, h * wall)) for x, y in sp]
    apex = bm.verts.new((0, 0, h))
    k = len(sp)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((base[i], base[j], rim[j], rim[i]))
        bm.faces.new((rim[i], rim[j], apex))
    bm.faces.new(base[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        fc.smooth = False
    o = _obj(name, bm, m)
    return place(o, loc, rot)


def spoked_gear(prefix, r, teeth, thick, m, loc=(0, 0, 0), rot=(0, 0, 0), spokes=5, rim=0.15, tooth=0.15,
                hub_m=None, spoke_w=0.13):
    """Brass gear wheel w/ teeth, rim, spokes & hub (axis = local Z)."""
    r_root = r * (1.0 - tooth)
    r_in = r_root - r * rim
    po, pi = [], []
    for i in range(teeth):
        for fr, rad in ((0.0, r_root), (0.17, r), (0.50, r), (0.67, r_root)):
            a = 2 * math.pi * (i + fr) / teeth
            po.append((rad * math.cos(a), rad * math.sin(a)))
            pi.append((r_in * math.cos(a), r_in * math.sin(a)))
    parts = [ring_prism(f'{prefix}_Ring', po, pi, thick, m, axis='z', bv=min(0.008, thick * 0.18), seg=1)]
    hub_r = r * 0.22
    for k in range(spokes):
        a = 360.0 * k / spokes
        L = r_in - hub_r * 0.6 + 0.01
        cx = (hub_r * 0.6 + L * 0.5)
        o = rbox(f'{prefix}_Spoke{k}', (L, r * spoke_w, thick * 0.62), m, bv=min(0.008, r * 0.03), seg=1)
        place(o, (cx, 0, 0))
        place(o, (0, 0, 0), (0, 0, a))
        parts.append(o)
    parts.append(cyl(f'{prefix}_Hub', hub_r, thick * 1.35, m, n=20, bv=0.008, seg=2))
    parts.append(cyl(f'{prefix}_Axle', hub_r * 0.45, thick * 1.9, hub_m or 'Mach_SteelDark', n=12, bv=0.004, seg=1))
    for o in parts:
        place(o, loc, rot)
    return parts


def caged_lamp(prefix, r, loc, m_glass='Mach_LampAmber', m_metal='Mach_Brass', down=False, n=16):
    """Industrial caged dome lamp (dome up, or hanging down)."""
    parts = [
        cyl(f'{prefix}_Base', r * 1.22, r * 0.34, m_metal, (0, 0, r * 0.17), n=n, bv=0.01),
        lathe(f'{prefix}_Dome', [(r, r * 0.30), (r * 0.98, r * 0.62), (r * 0.86, r * 0.98), (r * 0.58, r * 1.26), (0.0, r * 1.40)],
              m_glass, n=n, smooth_angle=80),
        C.torus(f'{prefix}_RingA', r * 1.04, r * 0.07, m_metal, (0, 0, r * 0.62), n=n, k=6),
        C.torus(f'{prefix}_ArcA', r * 1.02, r * 0.07, m_metal, (0, 0, r * 0.30), rot=(90, 0, 0), n=12, k=6, arc=0.5,
                scale=(1, 1, 1.12)),
        C.torus(f'{prefix}_ArcB', r * 1.02, r * 0.07, m_metal, (0, 0, r * 0.30), rot=(90, 0, 90), n=12, k=6, arc=0.5,
                scale=(1, 1, 1.12)),
        cyl(f'{prefix}_Cap', r * 0.22, r * 0.14, m_metal, (0, 0, r * 1.44), n=10, bv=0.004, seg=1),
    ]
    rot = (180, 0, 0) if down else (0, 0, 0)
    for o in parts:
        place(o, loc, rot)
    return parts


def neon_tube(prefix, r, length, loc, m_glow, m_frame='Mach_Brass', axis='z', frame_pad=0.025, facing='-y', depth=0.03):
    """Neon capsule set in a rounded brass bezel, mounted on a surface facing `facing`."""
    w = r * 2 + frame_pad * 2
    hh = length + frame_pad * 2
    outer = rrect(w, hh, w * 0.5 - 0.001, seg=4)
    inner = rrect(w - frame_pad * 1.3, hh - frame_pad * 1.3, (w - frame_pad * 1.3) * 0.5 - 0.001, seg=4)
    parts = [
        ring_prism(f'{prefix}_Bezel', outer, inner, depth, m_frame, axis='y', loc=(0, -depth * 0.5, 0), bv=0.005, seg=1),
        capsule(f'{prefix}_Glow', r, length, m_glow, (0, -depth * 0.35, 0), n=10),
        prism(f'{prefix}_Back', inner, 0.01, 'Mach_Rubber', axis='y', loc=(0, -0.004, 0), bv=0.0),
    ]
    yaw = {'-y': 0, '+x': 90, '-x': -90, '+y': 180}[facing]
    roll = 90 if axis == 'x' else 0
    for o in parts:
        place(o, (0, 0, 0), (0, roll, 0))
        place(o, loc, (0, 0, yaw))
    return parts


def louvre(prefix, w, h, n, loc, facing='-y', m_frame='Mach_Brass', m_slat='Mach_Brass', depth=0.035, r=0.03, seg=2):
    """Vent grille: rounded frame, dark back, n angled horizontal slats. Mounted on a surface."""
    b = min(w, h) * 0.12
    outer = rrect(w, h, r, seg=3)
    inner = rrect(w - 2 * b, h - 2 * b, r * 0.5, seg=3)
    parts = [
        ring_prism(f'{prefix}_Frame', outer, inner, depth, m_frame, axis='y', loc=(0, -depth * 0.5, 0), bv=0.006, seg=seg),
        prism(f'{prefix}_Back', inner, 0.01, 'Mach_Rubber', axis='y', loc=(0, -0.003, 0), bv=0.0),
    ]
    ih = h - 2 * b
    sh = ih / n
    for i in range(n):
        z = -ih / 2 + sh * (i + 0.5)
        parts.append(rbox(f'{prefix}_Slat{i}', (w - 2 * b - 0.006, depth * 0.45, sh * 0.62), m_slat,
                          (0, -depth * 0.45, z), (-28, 0, 0), bv=0.004, seg=1))
    yaw = {'-y': 0, '+x': 90, '-x': -90, '+y': 180}[facing]
    for o in parts:
        place(o, loc, (0, 0, yaw))
    return parts


def arcade_button(prefix, r, loc, m_cap, rot=(0, 0, 0), m_ring='Mach_Brass'):
    parts = [
        cyl(f'{prefix}_Ring', r * 1.28, r * 0.30, m_ring, (0, 0, r * 0.15), n=20, bv=0.006),
        lathe(f'{prefix}_Cap', [(r, 0.0), (r, r * 0.38), (r * 0.94, r * 0.52), (r * 0.6, r * 0.60), (0, r * 0.62)], m_cap, n=20,
              smooth_angle=50),
    ]
    for o in parts:
        place(o, (0, 0, r * 0.12), (0, 0, 0))
        place(o, loc, rot)
    return parts


# ---------------------------------------------------------------- UV helpers
def curved_quad(name, w, h, m, loc=(0, 0, 0), rot=(0, 0, 0), bulge=0.0, nx=10, nz=8):
    """Screen/marquee/glass sheet facing -Y with 0..1 UVs; centre bulges toward -Y."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    V = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / nz
            x, z = (u - 0.5) * w, (v - 0.5) * h
            y = -bulge * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)
            row.append(bm.verts.new((x, y, z)))
        V.append(row)
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            f.smooth = True
            for lp in f.loops:
                co = lp.vert.co
                lp[uv].uv = (co.x / w + 0.5, co.z / h + 0.5)
    o = _obj(name, bm, m)
    return place(o, loc, rot)


def uv_box(o, tile=1.0, offset=(0.0, 0.0)):
    """Cube-projection UVs (object space, call BEFORE place) — for tiling decals like hazard stripes."""
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    uvl = me.uv_layers.active.data
    for p in me.polygons:
        nx, ny, nz = (abs(c) for c in p.normal)
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                u, v = co.x, co.y
            elif nx >= ny:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            uvl[li].uv = (u * tile + offset[0], v * tile + offset[1])
    return o


def bar(name, p0, p1, w, h, m, up=(0, 0, 1), bv=0.008, seg=2):
    """Rounded box running from p0 to p1 (width w across, height h along the `up` side)."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    o = rbox(name, (L, w, h), m, bv=bv, seg=seg)
    x = d.normalized()
    U = Vector(up)
    y = U.cross(x)
    if y.length < 1e-6:
        y = Vector((0, 1, 0)).cross(x)
    y.normalize()
    z = x.cross(y)
    R = Matrix((x, y, z)).transposed().to_4x4()
    o.data.transform(Matrix.Translation((a + b) * 0.5) @ R)
    o.data.update()
    return o


def slanted_loop(w, d, r, center, back_to_front, seg=4):
    """Rounded-rect loop lying in a plane spanned by X and `back_to_front` (unit-less), centred at `center`."""
    C0 = Vector(center)
    D = Vector(back_to_front).normalized()
    X = Vector((1, 0, 0))
    return [tuple(C0 + X * u + D * (-v)) for u, v in rrect(w, d, r, seg)]
