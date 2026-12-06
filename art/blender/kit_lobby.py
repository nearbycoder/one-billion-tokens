"""Lobby prop kit (used by lobby_props.py, relics.py and preview_lobby.py).

2D profile tools (fillets, offsets, half-plane clipping), extruded prisms with clean
caps, rounded-rect panels & frames, arcade buttons, bulged CRT screens, UV decals,
and a glass-aware per-part AO bake + FBX export that matches common.export().
Units: metres, Z up, front = -Y, origin at floor centre."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler
import common as C


# ---------------------------------------------------------------- 2D helpers
def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _add(a, b): return (a[0] + b[0], a[1] + b[1])
def _mul(a, s): return (a[0] * s, a[1] * s)
def _len(a): return math.hypot(a[0], a[1])
def _nrm(a):
    l = _len(a)
    return (a[0] / l, a[1] / l) if l > 1e-9 else (0.0, 0.0)
def _cross(a, b): return a[0] * b[1] - a[1] * b[0]


def area(pts):
    return 0.5 * sum(_cross(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))


def ccw(pts):
    return list(pts) if area(pts) > 0 else list(reversed(pts))


def bez(p0, p1, p2, p3, n=8, include_start=True):
    out = []
    for i in range(0 if include_start else 1, n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def fillet(pts, radius, seg=4, closed=True):
    """Rounds every corner of a polyline/polygon. radius: float or per-point list (0 = keep sharp)."""
    n = len(pts)
    rads = radius if isinstance(radius, (list, tuple)) else [radius] * n
    out = []
    for i in range(n):
        p = pts[i]
        r = rads[i]
        if (not closed and (i == 0 or i == n - 1)) or r <= 0:
            out.append(p)
            continue
        a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        d0, d1 = _nrm(_sub(p, a)), _nrm(_sub(b, p))
        cosang = max(-1.0, min(1.0, -(d0[0] * d1[0] + d0[1] * d1[1])))
        phi = math.acos(cosang)  # interior corner angle
        if phi > math.radians(178) or phi < 1e-3:
            out.append(p)
            continue
        t = r / math.tan(phi / 2)
        t = min(t, 0.48 * _len(_sub(p, a)), 0.48 * _len(_sub(b, p)))
        A, B = _sub(p, _mul(d0, t)), _add(p, _mul(d1, t))
        for k in range(seg + 1):
            s = k / seg
            q = ((1 - s) ** 2 * A[0] + 2 * (1 - s) * s * p[0] + s * s * B[0],
                 (1 - s) ** 2 * A[1] + 2 * (1 - s) * s * p[1] + s * s * B[1])
            out.append(q)
    return out


def offset(pts, d):
    """Offsets a CCW polygon inward by d (negative = outward)."""
    pts = ccw(pts)
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        e = _nrm(_sub(b, a))
        nl = (-e[1], e[0])  # inward for CCW
        lines.append((_add(a, _mul(nl, d)), e))
    out = []
    for i in range(n):
        (p0, e0), (p1, e1) = lines[i - 1], lines[i]
        den = _cross(e0, e1)
        if abs(den) < 1e-6:
            out.append(p1)
            continue
        t = _cross(_sub(p1, p0), e1) / den
        q = _add(p0, _mul(e0, t))
        # guard against spikes at very sharp corners
        if _len(_sub(q, pts[i])) > abs(d) * 4:
            q = p1
        out.append(q)
    return out


def clip(pts, a, b):
    """Sutherland-Hodgman: keeps the part of polygon left of the directed line a->b."""
    def side(p): return _cross(_sub(b, a), _sub(p, a))
    out = []
    n = len(pts)
    for i in range(n):
        cur, nxt = pts[i], pts[(i + 1) % n]
        sc, sn = side(cur), side(nxt)
        if sc >= 0:
            out.append(cur)
        if (sc >= 0) != (sn >= 0):
            t = sc / (sc - sn)
            out.append(_add(cur, _mul(_sub(nxt, cur), t)))
    # drop near-duplicates
    res = []
    for p in out:
        if not res or _len(_sub(p, res[-1])) > 1e-5:
            res.append(p)
    if len(res) > 2 and _len(_sub(res[0], res[-1])) < 1e-5:
        res.pop()
    return res


def rrect(w, h, r, seg=4, cx=0.0, cy=0.0):
    """CCW rounded rectangle, 4*(seg+1) points, starting bottom-right corner."""
    r = min(r, w * 0.5 - 1e-4, h * 0.5 - 1e-4)
    out = []
    corners = [(w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)]
    for (x, y, a0) in corners:
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            out.append((cx + x + r * math.cos(a), cy + y + r * math.sin(a)))
    return out


def star(r_out, r_in, n=5, rot=90.0, cx=0.0, cy=0.0):
    out = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + 180.0 * i / n)
        out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def circle(r, n=24, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


# ---------------------------------------------------------------- mesh helpers
def _map(axis, a, u, v):
    if axis == 'x':
        return Vector((a, u, v))
    if axis == 'y':
        return Vector((u, a, v))
    return Vector((u, v, a))


def ensure_uv(o):
    if not o.data.uv_layers:
        o.data.uv_layers.new(name='UVMap')
    return o


def prism(name, pts, axis, a0, a1, m, bv=0.0, seg=2, angle=35, loc=(0, 0, 0), rot=(0, 0, 0), smooth_angle=40, uv=None):
    """Extrudes 2D polygon pts=(u, v) along axis between a0 and a1.
    axis 'x': (u, v) = (y, z) | 'y': (x, z) | 'z': (x, y). uv(u, v, a) -> (s, t) optional."""
    pts = ccw(pts)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    A = [bm.verts.new(_map(axis, a0, u, v)) for (u, v) in pts]
    B = [bm.verts.new(_map(axis, a1, u, v)) for (u, v) in pts]
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if uv:
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                uu, vv, aa = (co.y, co.z, co.x) if axis == 'x' else ((co.x, co.z, co.y) if axis == 'y' else (co.x, co.y, co.z))
                lp[uvl].uv = uv(uu, vv, aa)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    if bv:
        C.bevel(o, bv, seg, angle)
    C.xform(o, loc, rot)
    return C.smooth(o, smooth_angle)


def decal(name, pts, axis, a, m, facing, uv=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Single flat ngon on plane axis=a, normal along +axis (facing=+1) or -axis (facing=-1)."""
    pts = ccw(pts)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(_map(axis, a, u, v)) for (u, v) in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    want = _map(axis, 1.0 * facing, 0, 0) - _map(axis, 0.0, 0, 0)
    if f.normal.dot(want) < 0:
        f.normal_flip()
    if uv:
        for lp in f.loops:
            co = lp.vert.co
            uu, vv = (co.y, co.z) if axis == 'x' else ((co.x, co.z) if axis == 'y' else (co.x, co.y))
            lp[uvl].uv = uv(uu, vv)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    C.xform(o, loc, rot)
    return o


def frame(name, outer, inner, m, depth, inner_depth=None, bv=0.0, seg=2, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Ring panel between two equal-count loops in XZ (front face at y=0, depth into +Y).
    Builds front ring, outer wall, inner tunnel wall (inner_depth) and back ring."""
    outer, inner = ccw(outer), ccw(inner)
    assert len(outer) == len(inner)
    idp = depth if inner_depth is None else inner_depth
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    of = [bm.verts.new((u, 0, v)) for (u, v) in outer]
    ob = [bm.verts.new((u, depth, v)) for (u, v) in outer]
    inf = [bm.verts.new((u, 0, v)) for (u, v) in inner]
    ib = [bm.verts.new((u, idp, v)) for (u, v) in inner]
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((of[i], of[j], inf[j], inf[i]))
        bm.faces.new((of[j], of[i], ob[i], ob[j]))
        bm.faces.new((inf[i], inf[j], ib[j], ib[i]))
        bm.faces.new((ob[i], ob[j], ib[j], ib[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    if bv:
        C.bevel(o, bv, seg, 35)
    C.xform(o, loc, rot)
    return C.smooth(o, 40)


def panel(name, w, h, d, r, m, loc=(0, 0, 0), rot=(0, 0, 0), bv=0.006, seg=2, cseg=4):
    """Rounded-rectangle slab: w (x) by h (z), thickness d along +Y from y=-d/2..d/2."""
    return prism(name, rrect(w, h, r, cseg), 'y', -d / 2, d / 2, m, bv=bv, seg=seg, loc=loc, rot=rot)


def slab(name, w, dpt, h, r, m, loc=(0, 0, 0), rot=(0, 0, 0), bv=0.006, seg=2, cseg=4):
    """Rounded-rectangle slab lying flat: w (x) by dpt (y) footprint, thickness h along Z (bottom at 0)."""
    return prism(name, rrect(w, dpt, r, cseg), 'z', 0, h, m, bv=bv, seg=seg, loc=loc, rot=rot)


def uv_plane(name, w, h, m, uvr=(0, 0, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), nx=1, ny=1, bulge=0.0, flip_u=False):
    """Front-facing (-Y) plane in XZ with UVs remapped to uvr=(u0, v0, u1, v1); optional CRT bulge toward -Y."""
    u0, v0, u1, v1 = uvr
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            s, t = i / nx, j / ny
            x, z = (s - 0.5) * w, (t - 0.5) * h
            y = -bulge * (1 - (2 * s - 1) ** 2) * (1 - (2 * t - 1) ** 2)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp in f.loops:
                co = lp.vert.co
                s, t = co.x / w + 0.5, co.z / h + 0.5
                if flip_u:
                    s = 1 - s
                lp[uvl].uv = (u0 + (u1 - u0) * s, v0 + (v1 - v0) * t)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y > 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    C.xform(o, loc, rot)
    return C.smooth(o, 60)


def lathe(name, prof, m, loc=(0, 0, 0), rot=(0, 0, 0), n=24, scale=(1, 1, 1), angle=42, closed=False, a0=0.0):
    """Revolves profile [(r, z), ...] around Z. Normals are oriented from the profile itself
    (outside = away from the region enclosed by the profile + axis), so open shells are safe
    under back-face culling. closed=True joins the last point back to the first (ring sections)."""
    P = list(prof)
    poly = P if closed else P + [(0.0, P[-1][1]), (0.0, P[0][1])]
    sgn = 1.0 if area(poly) > 0 else -1.0  # CCW in (r, z) -> outward is the right-hand normal
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    rings = []
    for (r, z) in P:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(a0 + 2 * math.pi * i / n), r * math.sin(a0 + 2 * math.pi * i / n), z)) for i in range(n)])
    segs = list(zip(range(len(P) - 1), range(1, len(P))))
    if closed:
        segs.append((len(P) - 1, 0))
    for ia, ib in segs:
        A, B = rings[ia], rings[ib]
        d = _nrm(_sub(P[ib], P[ia]))
        nout = (d[1] * sgn, -d[0] * sgn)
        for i in range(n):
            j = (i + 1) % n
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                vs = (A[0], B[i], B[j])
            elif len(B) == 1:
                vs = (A[i], A[j], B[0])
            else:
                vs = (A[i], A[j], B[j], B[i])
            f = bm.faces.new(vs)
            f.normal_update()
            am = 2 * math.pi * (i + 0.5) / n + a0
            want = Vector((nout[0] * math.cos(am), nout[0] * math.sin(am), nout[1]))
            if f.normal.dot(want) < 0:
                f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    C.xform(o, loc, rot, scale)
    return C.smooth(o, angle)


def button(name, r, cap_m, ring_m, loc=(0, 0, 0), rot=(0, 0, 0), n=16, h=0.026):
    """Chunky concave arcade push button with a separate bezel ring (local +Z up)."""
    ring = lathe(name + 'Ring', [(r * 0.98, 0.0), (r * 1.36, 0.0), (r * 1.42, 0.004), (r * 1.38, 0.011),
                                 (r * 1.20, 0.014), (r * 1.04, 0.012), (r * 0.98, 0.006)], ring_m, n=n, angle=50, closed=True)
    cap = lathe(name + 'Cap', [(0.0, h - 0.005), (r * 0.55, h - 0.004), (r * 0.84, h), (r * 0.94, h - 0.002),
                               (r * 0.97, h - 0.008), (r * 0.94, 0.004), (0.0, 0.004)], cap_m, n=n, angle=50)
    for o in (ring, cap):
        C.xform(o, loc, rot)
    return [ring, cap]


def stud(name, r, m, loc=(0, 0, 0), rot=(0, 0, 0), n=8, h=None):
    """Low domed rivet / screw head (local +Z up)."""
    h = r * 0.55 if h is None else h
    return lathe(name, [(0.0, h), (r * 0.6, h * 0.9), (r * 0.95, h * 0.45), (r, 0.0), (0.0, 0.0)], m, loc=loc, rot=rot, n=n, angle=60)


def on_plane(origin, rot_x, local):
    """World position of a point given in a frame tilted about X by rot_x degrees."""
    R = Euler((math.radians(rot_x), 0, 0)).to_matrix()
    return tuple(Vector(origin) + R @ Vector(local))


def tube_poly(name, pts2, axis, a, r, m, n=8, closed=False, push=0.0):
    """Tube following a 2D polyline lying on plane axis=a. push offsets points along the outward 2D normal."""
    P = list(pts2)
    if push:
        sgn = 1.0 if area(P) > 0 else -1.0
        Q = []
        for i, p in enumerate(P):
            a0 = P[i - 1] if (closed or i > 0) else p
            b0 = P[(i + 1) % len(P)] if (closed or i < len(P) - 1) else p
            t = _nrm(_sub(b0, a0))
            nout = (t[1] * sgn, -t[0] * sgn)
            Q.append(_add(p, _mul(nout, push)))
        P = Q
    return C.tube(name, [tuple(_map(axis, a, u, v)) for (u, v) in P], r, m, n=n, closed=closed)


# ---------------------------------------------------------------- finish / export
def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def triangulate(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return o


def _mat_names(o):
    return {s.material.name for s in o.material_slots if s.material}


def assemble(parts, name, ao_dist=0.45, ground=0.0, see_through=('Glass',)):
    """Per-part AO/wear/variation bake (glass does not occlude), join, triangulate."""
    parts = [p for p in parts if p]
    for p in parts:
        ensure_uv(p)
    solid = [p for p in parts if not (_mat_names(p) and _mat_names(p) <= set(see_through))]
    clear = [p for p in parts if p not in solid]
    C.bake_ao(solid, dist=ao_dist, ground=ground)
    if clear:
        C.bake_ao(clear, dist=ao_dist, ground=None)
    o = C.join(parts, name)
    triangulate(o)
    return o


def export_fbx(o, rel_path):
    out = os.path.join(C.MODELS, rel_path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(
        filepath=out,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        colors_type='LINEAR',
        bake_anim=False,
    )
    print(f'Exported {rel_path}: {tri_count(o)} tris, mats={sorted(_mat_names(o))}')
    return out
