"""Helpers for cabinet_heroes.py (Coin-Pusher Colossus hero pieces + Service Deck kit).

"Front space" (x, u, f): x = right as seen from the front, u = up, f = toward the viewer (the piece's
front, Unity local +Z). Blender = (x, -f, u). Lathes built with rot=(90, 0, 0) revolve around the f axis
and their profile pairs are (radius, f).

Instanced details (bulbs, rivets, bolts) are stamped as mesh copies of one prototype so heavy marquee
borders stay fast to build."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
import common as C
import kit_env as K

LATHE_F = (90, 0, 0)


def F(x, u, f):
    """Front space -> Blender coordinates."""
    return Vector((x, -f, u))


def fb(name, x0, x1, u0, u1, f0, f1, m, bv=0.01, seg=1):
    """Axis-aligned box from front-space bounds."""
    return K.bx(name, x0, x1, -f1, -f0, u0, u1, m, bv=bv, seg=seg)


def fprism(name, pts_xu, f0, f1, m, bv=0.0, seg=1, smooth=38):
    """Extrude a closed (x, u) polygon between f0 and f1 (front space)."""
    return K.prism(name, pts_xu, -f1, -f0, m, axis='y', bv=bv, seg=seg, smooth=smooth)


def fband(name, outer, inner, f0, f1, m, bv=0.0, seg=1):
    """U band between two open (x, u) paths with matching ends, extruded over f0..f1."""
    return K.band(name, outer, inner, -f1, -f0, m, axis='y', bv=bv, seg=seg)


def flathe(name, prof, m, center=(0, 0, 0), n=32, closed=False, angle=40):
    """Revolve a (radius, f) profile around the front axis through `center` (front space)."""
    return K.lathe(name, prof, m, loc=tuple(F(*center)), rot=LATHE_F, n=n, angle=angle, closed=closed)


def fcyl(name, r, f0, f1, m, cx=0.0, cu=0.0, n=24, bv=0.0, seg=1):
    """Cylinder along the front axis from f0 to f1 centred at (cx, cu)."""
    return C.cyl(name, r, f1 - f0, m, tuple(F(cx, cu, (f0 + f1) / 2)), rot=LATHE_F, bv=bv, seg=seg, n=n)


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


# ------------------------------------------------------------------ meshes
def _obj(name, bm, m, smooth=40):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    return C.smooth(o, smooth)


def lathe_arc(name, prof, a0, a1, n, m, closed=True, caps=True, center=(0, 0, 0), smooth=40):
    """Partial revolution (degrees a0..a1, measured from +x toward +u) of a (radius, f) profile around
    the front axis. closed=True treats the profile as a closed cross-section; caps close the two ends."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(F(center[0] + r * ca, center[1] + r * sa, center[2] + f)) for r, f in prof])
    P = len(prof)
    for i in range(n):
        for j in range(P if closed else P - 1):
            k = (j + 1) % P
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k]))
    if caps and closed:
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, m, smooth)


def disc_uv(name, r, f, m, n=96, cx=0.0, cu=0.0, uv_r=None, back=False):
    """Flat n-gon disc in the x/u plane at depth f, UVs mapping the circle of radius uv_r (default r) to 0..1.
    Faces +f unless back=True."""
    uv_r = uv_r or r
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(F(cx + r * math.cos(2 * math.pi * i / n), cu + r * math.sin(2 * math.pi * i / n), f)) for i in range(n)]
    fc = bm.faces.new(vs if not back else list(reversed(vs)))
    fc.normal_update()
    want = F(0, 0, 1) - F(0, 0, 0)
    if (fc.normal.dot(want) < 0) != back:
        fc.normal_flip()
    for lp in fc.loops:
        co = lp.vert.co
        lp[uvl].uv = ((co.x - cx) / (2 * uv_r) + 0.5, (co.z - cu) / (2 * uv_r) + 0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.link(me, name, m)


def quad_uv(name, x0, x1, u0, u1, f, m, uv=(0, 0, 1, 1)):
    """Flat quad facing +f with UVs (u0v0..u1v1) — signs and labels."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    a, b, c, d = (bm.verts.new(F(x0, u0, f)), bm.verts.new(F(x1, u0, f)),
                  bm.verts.new(F(x1, u1, f)), bm.verts.new(F(x0, u1, f)))
    fc = bm.faces.new((a, b, c, d))
    fc.normal_update()
    if fc.normal.y > 0:     # must face -Y (= +f)
        fc.normal_flip()
    for lp in fc.loops:
        co = lp.vert.co
        s = (co.x - x0) / (x1 - x0)
        t = (co.z - u0) / (u1 - u0)
        lp[uvl].uv = (uv[0] + s * (uv[2] - uv[0]), uv[1] + t * (uv[3] - uv[1]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.link(me, name, m)


def sweep(name, pts, rx, ry, m, n=20, side=(1, 0, 0), cap0=True, cap1=True, inward=False, smooth=60, sq=2.0):
    """Sweep an ellipse / superellipse (exponent sq) along a planar path of Blender points. `side` is a fixed
    unit vector perpendicular to the path plane; rx runs along it, ry along tangent x side.
    rx / ry may be scalars or per-point lists. inward=True flips normals (interior shells)."""
    P = [Vector(p) for p in pts]
    S = Vector(side).normalized()
    RX = rx if isinstance(rx, (list, tuple)) else [rx] * len(P)
    RY = ry if isinstance(ry, (list, tuple)) else [ry] * len(P)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(P):
        a = P[i - 1] if i > 0 else p
        b = P[i + 1] if i < len(P) - 1 else p
        t = (b - a).normalized()
        nrm = t.cross(S).normalized()
        ring = []
        for k in range(n):
            th = 2 * math.pi * k / n
            c, s = math.cos(th), math.sin(th)
            e = 2.0 / sq
            cc = math.copysign(abs(c) ** e, c)
            ss = math.copysign(abs(s) ** e, s)
            ring.append(bm.verts.new(p + S * (cc * RX[i]) + nrm * (ss * RY[i])))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]))
    if cap0:
        bm.faces.new(rings[0][::-1])
    if cap1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if inward:
        for fc in bm.faces:
            fc.normal_flip()
    return _obj(name, bm, m, smooth)


def inner_box(name, x0, x1, u0, u1, f0, f1, m, skip=('front',)):
    """Open box whose faces point INTO the volume (recesses). Faces: back (f0), left, right, top, bottom, front (f1)."""
    bm = bmesh.new()
    c = {}
    for ix, x in enumerate((x0, x1)):
        for iu, u in enumerate((u0, u1)):
            for i_f, f in enumerate((f0, f1)):
                c[ix, iu, i_f] = bm.verts.new(F(x, u, f))
    quads = {
        'back':   ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)),
        'front':  ((0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1)),
        'left':   ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)),
        'right':  ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)),
        'bottom': ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)),
        'top':    ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
    }
    centre = F((x0 + x1) / 2, (u0 + u1) / 2, (f0 + f1) / 2)
    for k, q in quads.items():
        if k in skip:
            continue
        fc = bm.faces.new([c[i] for i in q])
        fc.normal_update()
        if fc.normal.dot(centre - fc.calc_center_median()) < 0:
            fc.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.link(me, name, m)


# ------------------------------------------------------------------ paths
def upath(hw, h, r, n=8, u0=0.0):
    """Open path of a rounded-top U: up the left side from (-hw, u0), around two corners of radius r,
    down to (hw, u0)."""
    pts = [(-hw, u0)]
    pts += K.arc(-hw + r, h - r, r, r, 180, 90, n)
    pts += K.arc(hw - r, h - r, r, r, 90, 0, n)
    pts += [(hw, u0)]
    return K.dedupe(pts)


def resample(path, spacing, closed=False, start_offset=None):
    """Evenly spaced points (and unit tangents) along a 2D polyline."""
    pts = [Vector((p[0], p[1])) for p in path]
    if closed:
        pts.append(pts[0])
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum((b - a).length for a, b in segs)
    cnt = max(1, int(round(total / spacing)))
    step = total / cnt
    out = []
    d = step / 2 if start_offset is None else start_offset
    acc = 0.0
    si = 0
    while d <= total + 1e-6 and si < len(segs):
        a, b = segs[si]
        L = (b - a).length
        if d <= acc + L or si == len(segs) - 1:
            t = 0 if L < 1e-9 else min(1.0, (d - acc) / L)
            out.append((a.lerp(b, t), (b - a).normalized() if L > 1e-9 else Vector((1, 0))))
            d += step
        else:
            acc += L
            si += 1
    return out


# ------------------------------------------------------------------ instancing
def _proto_copies(proto, items, name):
    out = []
    for i, (p, nrm) in enumerate(items):
        n = Vector(nrm).normalized()
        up = Vector((0, 0, 1)) if abs(n.z) < 0.99 else Vector((0, 1, 0))
        x = up.cross(n).normalized()
        y = n.cross(x)
        R = Matrix((x, y, n)).transposed().to_4x4()
        M = Matrix.Translation(Vector(p)) @ R
        me = proto.data.copy()
        me.transform(M)
        o = bpy.data.objects.new(f'{name}{i}', me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    bpy.data.objects.remove(proto, do_unlink=True)
    return out


def bulbs(name, items, r=0.08, m_glow='CabH_Bulb', m_collar='CabH_Chrome', seg=8, v=5):
    """Marquee bulbs: items = [(position, outward normal)] in Blender coordinates. Base sits on the surface."""
    if not items:
        return []
    col = C.cyl(name + 'PC', r * 1.32, r * 0.55, m_collar, (0, 0, r * 0.275), bv=0, n=seg)
    glo = C.sphere(name + 'PG', r, m_glow, (0, 0, r * 0.55 + r * 0.78), u=seg, v=v)
    proto = C.join([col, glo], name + 'Proto')
    return _proto_copies(proto, items, name)


def studs(name, items, r=0.03, m='CabH_Gold', kind='dome', h=None, seg=8):
    """Rivets (dome), hex bolts (hex) or round pins (pin) stamped on surfaces: items = [(pos, normal)]."""
    if not items:
        return []
    if kind == 'dome':
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=4, radius=r)
        dead = [v for v in bm.verts if v.co.z < -1e-4]
        bmesh.ops.delete(bm, geom=dead, context='VERTS')
        bmesh.ops.scale(bm, vec=(1, 1, 0.7), verts=bm.verts)
        me = bpy.data.meshes.new(name + 'P')
        bm.to_mesh(me)
        bm.free()
        proto = C.smooth(C.link(me, name + 'P', m), 80)
    elif kind == 'hex':
        hh = h or r * 0.6
        proto = C.cyl(name + 'P', r, hh, m, (0, 0, hh / 2), bv=min(0.01, r * 0.15), seg=1, n=6)
    else:
        hh = h or r * 1.2
        proto = C.cyl(name + 'P', r, hh, m, (0, 0, hh / 2), bv=0, n=seg)
    return _proto_copies(proto, items, name)


def fitems(pts_xu, f, normal=(0, 0, 1)):
    """Front-space (x, u) points at depth f with a front-space normal -> Blender (pos, normal) items."""
    nb = F(*normal) - F(0, 0, 0)
    return [(F(x, u, f), nb) for x, u in pts_xu]


def finish(parts, name, ao_dist=0.6, ground=None, back_y=None, floor_z=None, top_z=None):
    """Join, cull, triangulate n-gons, report tris and export to Env/<name>.fbx (via kit_env.finish)."""
    return K.finish([p for p in parts if p], name, f'Env/{name}.fbx', ao_dist=ao_dist, ground=ground,
                    back_y=back_y, floor_z=floor_z, top_z=top_z)
