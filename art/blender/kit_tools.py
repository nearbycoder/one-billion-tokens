"""Modelling kit for the first-person tool viewmodels (art/blender/tools.py).

Everything here builds bmesh geometry in metres (Blender: Z up, -Y = tool forward) and finishes parts
with smooth-by-angle + Weighted Normals so flat panels stay flat while generous bevels read soft.
Custom normals survive C.join and the FBX export (Unity imports them: normalImportMode = Import)."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import common as C

UP = Vector((0, 0, 1))


def V(*a):
    if len(a) == 1:
        return Vector(a[0])
    return Vector(a)


# ------------------------------------------------------------------ object plumbing
def to_obj(name, bm, m, smooth_angle=38.0, weighted=True, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    return finish(o, smooth_angle, weighted)


def finish(o, angle=38.0, weighted=True):
    C.smooth(o, angle)
    if weighted:
        md = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
        md.mode = 'FACE_AREA'
        md.weight = 50
        md.keep_sharp = True
        C.apply_mods(o)
    return o


def basis(z_dir, x_hint=None):
    z = Vector(z_dir).normalized()
    if x_hint is None:
        x_hint = Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
    x = Vector(x_hint)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    M = Matrix((x, y, z)).transposed()
    return M


def place(o, loc=(0, 0, 0), z_dir=(0, 0, 1), x_hint=None, rot=None):
    """Transform mesh data: local +Z -> z_dir (x_hint fixes roll), then translate."""
    if rot is not None:
        R = C.Euler([math.radians(a) for a in rot]).to_matrix()
    else:
        R = basis(z_dir, x_hint)
    M = R.to_4x4()
    M.translation = Vector(loc)
    o.data.transform(M)
    o.data.update()
    return o


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


# ------------------------------------------------------------------ 2D sections
def rrect(w, h, r, seg=3):
    """Closed CCW rounded rectangle centred at origin."""
    r = min(r, w * 0.499, h * 0.499)
    pts = []
    cs = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for cx, cy, a0 in cs:
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ellipse(a, b, n=16, p=2.0, phase=0.0):
    """Superellipse |x/a|^p + |y/b|^p = 1 (p=2 ellipse, p>2 boxier)."""
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n + phase
        c, s = math.cos(t), math.sin(t)
        x = a * math.copysign(abs(c) ** (2.0 / p), c)
        y = b * math.copysign(abs(s) ** (2.0 / p), s)
        pts.append((x, y))
    return pts


# ------------------------------------------------------------------ paths
def frames(P, closed=False, up=None):
    """Parallel-transport frames (T, N, B) along polyline P. N starts as 'up' projected."""
    n = len(P)
    T = []
    for i in range(n):
        if closed:
            a, b = P[i - 1], P[(i + 1) % n]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        T.append((b - a).normalized())
    up = Vector(up) if up is not None else UP
    if abs(T[0].dot(up)) > 0.98:
        up = Vector((0, 1, 0)) if abs(T[0].y) < 0.9 else Vector((1, 0, 0))
    N = [(up - T[0] * up.dot(T[0])).normalized()]
    for i in range(1, n):
        p = N[-1]
        q = (p - T[i] * p.dot(T[i]))
        if q.length < 1e-8:
            q = p
        N.append(q.normalized())
    B = [T[i].cross(N[i]).normalized() for i in range(n)]
    return T, N, B


def resample(P, step):
    """Resample polyline at roughly uniform arc length."""
    P = [Vector(p) for p in P]
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        k = max(1, int(math.ceil(L / step)))
        for i in range(1, k + 1):
            out.append(a.lerp(b, i / k))
    return out


def catmull(P, samples=8, closed=False):
    P = [Vector(p) for p in P]
    n = len(P)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = P[(i - 1) % n] if closed else P[max(i - 1, 0)]
        p1 = P[i]
        p2 = P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed else P[min(i + 2, n - 1)]
        for k in range(samples):
            t = k / samples
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-1])
    return out


def arc_pts(center, radius, a0, a1, n, plane='XY', z=0.0):
    out = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        c, s = math.cos(a) * radius, math.sin(a) * radius
        if plane == 'XY':
            out.append(Vector((center[0] + c, center[1] + s, z)))
        elif plane == 'XZ':
            out.append(Vector((center[0] + c, z, center[1] + s)))
        else:
            out.append(Vector((z, center[0] + c, center[1] + s)))
    return out


def helix(p0, axis, radius, pitch, turns, steps=20, x_hint=None, r_fn=None):
    M = basis(axis, x_hint)
    out = []
    N = int(turns * steps)
    for i in range(N + 1):
        t = i / steps
        a = 2 * math.pi * t
        rr = r_fn(i / N) if r_fn else radius
        out.append(Vector(p0) + M @ Vector((rr * math.cos(a), rr * math.sin(a), pitch * t)))
    return out


# ------------------------------------------------------------------ sweeps
def sweep(name, path, section, m, closed=False, cap=True, scale=None, up=None, smooth_angle=40.0,
          weighted=True, uv=None, section_fn=None, offset_fn=None):
    """Sweep a closed 2D section (list of (x, y): x along binormal, y along normal) along path.
    scale(t) -> (sx, sy) or float; section_fn(i, t, pt) -> pt for per-ring deformation;
    uv=(u_repeat, v_per_metre) writes a UVMap (u around, v along)."""
    P = [Vector(p) for p in path]
    T, N, B = frames(P, closed, up)
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    total = max(L[-1], 1e-9)
    bm = bmesh.new()
    rings = []
    ns = len(section)
    for i, p in enumerate(P):
        t = L[i] / total
        sx = sy = 1.0
        if scale:
            s = scale(t)
            sx, sy = (s, s) if isinstance(s, (int, float)) else s
        ring = []
        for k, (x, y) in enumerate(section):
            if section_fn:
                x, y = section_fn(i, t, (x, y), k)
            q = p + B[i] * (x * sx) + N[i] * (y * sy)
            if offset_fn:
                q = q + offset_fn(i, t, k)
            ring.append(bm.verts.new(q))
        rings.append(ring)
    faces = []
    R = len(rings)
    for i in range(R if closed else R - 1):
        a, b = rings[i], rings[(i + 1) % R]
        for k in range(ns):
            faces.append(bm.faces.new((a[k], a[(k + 1) % ns], b[(k + 1) % ns], b[k])))
    if not closed and cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    if uv:
        lay = bm.loops.layers.uv.new('UVMap')
        bm.verts.index_update()
        idx = {}
        for i, ring in enumerate(rings):
            for k, v in enumerate(ring):
                idx[v] = (i, k)
        for f in faces:
            ks = [idx[v][1] for v in f.verts]
            wrap = max(ks) - min(ks) > ns // 2
            for lp in f.loops:
                i, k = idx[lp.vert]
                if wrap and k == 0:
                    k = ns
                lp[lay].uv = (uv[0] * k / ns, L[i] * uv[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    return finish(o, smooth_angle, weighted)


def tube(name, path, r, m, n=12, closed=False, cap=True, radii=None, smooth_angle=60.0, up=None):
    sec = ellipse(r, r, n)
    sc = None
    if radii is not None:
        # radii: callable(t) -> radius
        sc = lambda t: radii(t) / r
    return sweep(name, path, sec, m, closed=closed, cap=cap, scale=sc, smooth_angle=smooth_angle, weighted=False, up=up)


def ring_band(name, center, axis, r_in, r_out, width, m, n=32, bev=0.002, x_hint=None):
    """Flat collar/band: rectangular section with rounded corners swept round an axis."""
    sec = rrect(r_out - r_in, width, bev, 2)
    sec = [(x + (r_in + r_out) * 0.5, y) for (x, y) in sec]
    # lathe the section: x = radius, y = axial
    bm = bmesh.new()
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rings.append([bm.verts.new((x * math.cos(a), x * math.sin(a), y)) for (x, y) in sec])
    ns = len(sec)
    for i in range(n):
        A, Bq = rings[i], rings[(i + 1) % n]
        for k in range(ns):
            bm.faces.new((A[k], A[(k + 1) % ns], Bq[(k + 1) % ns], Bq[k]))
    o = to_obj(name, bm, m, 40)
    return place_after(o, center, axis, x_hint)


def place_after(o, loc, z_dir, x_hint=None):
    """place() for already finished parts: re-finish so weighted normals follow the transform."""
    place(o, loc, z_dir, x_hint)
    return o


def lathe(name, profile, m, loc=(0, 0, 0), axis=(0, 0, 1), n=32, smooth_angle=40.0, x_hint=None, weighted=True):
    """profile: list of (r, z) from one pole to the other; r=0 collapses to a pole vertex."""
    o = C.lathe(name, profile, m, n=n, angle=smooth_angle)
    place(o, loc, axis, x_hint)
    return finish(o, smooth_angle, weighted)


def rbox(name, size, r, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=3, z_dir=None, x_hint=None, smooth_angle=38.0, taper=None):
    """Rounded box; taper=(sx, sy) scales the +Z face for wedge shapes."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if taper:
        for v in bm.verts:
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
    r = min(r, min(size) * 0.49)
    if r > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, offset_type='OFFSET', segments=seg, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    if z_dir is not None:
        place(o, loc, z_dir, x_hint)
    else:
        C.xform(o, loc, rot)
    return finish(o, smooth_angle, True)


def extrude_outline(name, pts2d, depth, m, bev=0.002, seg=2, loc=(0, 0, 0), z_dir=(0, 0, 1), x_hint=None, smooth_angle=38.0):
    """Extrude a closed 2D outline (XY) along Z by depth (centred), bevel all edges, then place."""
    bm = bmesh.new()
    vb = [bm.verts.new((x, y, -depth / 2)) for (x, y) in pts2d]
    vt = [bm.verts.new((x, y, depth / 2)) for (x, y) in pts2d]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev > 0:
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(30)]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type='OFFSET', segments=seg, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    place(o, loc, z_dir, x_hint)
    return finish(o, smooth_angle, True)


# ------------------------------------------------------------------ small hardware
def bolt(name, loc, normal, r=0.005, h=0.0028, m='Tool_Brass', n=10, kind='dome'):
    if kind == 'hex':
        prof = [(0, h), (r * 0.8, h), (r, h * 0.75), (r, 0.0), (r * 0.9, -0.002), (0, -0.002)]
        n = 6
    else:
        prof = [(0, h), (r * 0.45, h * 0.94), (r * 0.8, h * 0.7), (r, h * 0.3), (r, -0.0015), (0, -0.0015)]
    return lathe(name, prof, m, loc, normal, n=n, smooth_angle=50 if kind != 'hex' else 35, weighted=kind == 'hex')


def bolt_ring(prefix, center, axis, radius, count, r=0.0045, m='Tool_Brass', phase=0.0, x_hint=None):
    M = basis(axis, x_hint)
    out = []
    for i in range(count):
        a = phase + 2 * math.pi * i / count
        p = Vector(center) + M @ Vector((radius * math.cos(a), radius * math.sin(a), 0))
        out.append(bolt(f'{prefix}_{i}', p, axis, r, r * 0.55, m))
    return out


def gauge(prefix, loc, normal, R, x_hint=None, needle_deg=40.0, m_bezel='Tool_Brass', red_zone=True, ticks=9):
    """Analog dial: brass bezel cup + cream face + ink ticks + red needle + hub. Faces along normal."""
    Mb = basis(normal, x_hint)
    nrm = Vector(normal).normalized()
    c = Vector(loc)
    parts = [
        lathe(f'{prefix}_Body', [(0, -0.010 * R / 0.03), (R * 0.92, -0.010 * R / 0.03), (R * 1.0, -0.004), (R * 1.08, 0.0),
                                 (R * 1.1, 0.0035), (R * 1.04, 0.0062), (R * 0.9, 0.0058), (R * 0.88, 0.003), (0, 0.003)],
              m_bezel, c, nrm, n=36, x_hint=x_hint),
        lathe(f'{prefix}_Face', [(0, 0.0034), (R * 0.88, 0.0034), (R * 0.88, 0.0024), (0, 0.0024)], 'Tool_GaugeFace', c, nrm, n=32,
              x_hint=x_hint),
    ]
    # ticks on a 270 degree sweep
    for i in range(ticks):
        a = math.radians(225 - 270 * i / (ticks - 1))
        rr = R * 0.70
        p = c + Mb @ Vector((rr * math.cos(a), rr * math.sin(a), 0.0038))
        tk = rbox(f'{prefix}_Tick{i}', (R * 0.05, R * (0.2 if i % 2 == 0 else 0.13), 0.0012), 0.0003, 'Tool_Ink', seg=1)
        R2 = Mb @ Matrix.Rotation(a - math.pi / 2, 3, 'Z')
        M4 = R2.to_4x4()
        M4.translation = p
        tk.data.transform(M4)
        parts.append(tk)
    if red_zone:
        arc = [c + Mb @ Vector((R * 0.76 * math.cos(math.radians(a)), R * 0.76 * math.sin(math.radians(a)), 0.0037))
               for a in range(-45, 2, 6)]
        parts.append(sweep(f'{prefix}_Red', arc, rrect(R * 0.14, 0.001, 0.0003, 1), 'Tool_NeedleRed', up=nrm, weighted=False))
    a = math.radians(needle_deg)
    nd = [(-R * 0.03, -R * 0.12), (R * 0.03, -R * 0.12), (R * 0.012, R * 0.72), (-R * 0.012, R * 0.72)]
    needle = extrude_outline(f'{prefix}_Needle', nd, 0.0012, 'Tool_NeedleRed', bev=0.0002, seg=1)
    R2 = Mb @ Matrix.Rotation(a - math.pi / 2, 3, 'Z')
    M4 = R2.to_4x4()
    M4.translation = c + nrm * 0.0048
    needle.data.transform(M4)
    parts.append(needle)
    parts.append(bolt(f'{prefix}_Hub', c + nrm * 0.0042, nrm, R * 0.11, R * 0.07, m_bezel, n=12))
    return parts


# ------------------------------------------------------------------ surface projection (glove pads, plates)
def bvh_of(objs):
    verts, polys = [], []
    for o in objs:
        base = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        polys += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(verts, polys, epsilon=0)


def project_grid(name, outline2d, bvh, m, origin, z_dir, height_fn, res=0.003, x_hint=None, thickness=0.0,
                 smooth_angle=60.0, weighted=False, sink=0.0008):
    """Builds a pillow/plate conforming to the surface under it.
    outline2d: closed polygon in the projection plane (local x, y); rays shoot along -z_dir from origin plane.
    height_fn(d) -> height above surface given distance d to the outline (metres).
    thickness>0 adds an underside (for plates). Returns object or None."""
    M = basis(z_dir, x_hint)
    org = Vector(origin)
    zd = Vector(z_dir).normalized()
    xs = [p[0] for p in outline2d]
    ys = [p[1] for p in outline2d]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    nx = max(2, int((x1 - x0) / res) + 1)
    ny = max(2, int((y1 - y0) / res) + 1)

    def inside(x, y):
        c = False
        n = len(outline2d)
        for i in range(n):
            ax, ay = outline2d[i]
            bx, by = outline2d[(i + 1) % n]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax:
                c = not c
        return c

    def edge_dist(x, y):
        best = 1e9
        n = len(outline2d)
        for i in range(n):
            ax, ay = outline2d[i]
            bx, by = outline2d[(i + 1) % n]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = 0 if L2 < 1e-12 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
            px, py = ax + dx * t, ay + dy * t
            best = min(best, math.hypot(x - px, y - py))
        return best

    # build a grid clipped to the outline; boundary vertices snapped onto the outline for a clean edge
    bm = bmesh.new()
    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = x0 + (x1 - x0) * i / nx
            y = y0 + (y1 - y0) * j / ny
            grid[(i, j)] = (x, y, inside(x, y))
    verts = {}

    def snap(x, y):
        best, bp = 1e9, (x, y)
        n = len(outline2d)
        for k in range(n):
            ax, ay = outline2d[k]
            bx, by = outline2d[(k + 1) % n]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = 0 if L2 < 1e-12 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
            px, py = ax + dx * t, ay + dy * t
            d = math.hypot(x - px, y - py)
            if d < best:
                best, bp = d, (px, py)
        return bp

    def vert(i, j):
        if (i, j) in verts:
            return verts[(i, j)]
        x, y, ins = grid[(i, j)]
        if not ins:
            x, y = snap(x, y)
        d = 0.0 if not ins else edge_dist(x, y)
        h = height_fn(d)
        p0 = org + M @ Vector((x, y, 0))
        hit, nrm, _, _ = bvh.ray_cast(p0, -zd, 1.0)
        if hit is None:
            verts[(i, j)] = None
            return None
        v = bm.verts.new(hit + nrm * (h - sink))
        verts[(i, j)] = v
        return v

    for i in range(nx):
        for j in range(ny):
            cells = [grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]]
            if not any(c[2] for c in cells):
                continue
            vs = [vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)]
            if any(v is None for v in vs):
                continue
            uniq = []
            for v in vs:
                if v not in uniq:
                    uniq.append(v)
            if len(uniq) >= 3:
                try:
                    bm.faces.new(uniq)
                except ValueError:
                    pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    for f in list(bm.faces):
        if f.calc_area() < 1e-9:
            bm.faces.remove(f)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    if len(bm.faces) == 0:
        bm.free()
        return None
    for f in bm.faces:
        if f.normal.dot(zd) < 0:
            f.normal_flip()
    bm.normal_update()
    for f in bm.faces:
        if f.calc_center_median().dot(zd) < -10:
            pass
    if thickness > 0:
        ret = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        ev = [e for e in ret['geom'] if isinstance(e, bmesh.types.BMVert)]
        for v in ev:
            v.co -= v.normal * 0  # placeholder to keep API happy
        bmesh.ops.translate(bm, verts=ev, vec=-zd * thickness)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    return finish(o, smooth_angle, weighted)


def pillow(height, feather):
    """Height profile: 0 at the outline, rises smoothly to `height` over `feather` metres."""
    def f(d):
        t = min(1.0, d / max(feather, 1e-6))
        return height * math.sin(t * math.pi / 2) ** 0.8
    return f


def stitches_along(prefix, pts, bvh, m='Tool_Stitch', spacing=0.0055, length=0.0032, width=0.0011, lift=0.0004,
                   probe=0.02):
    """Small raised stitch dashes along a 3D polyline, each dropped onto the nearest surface."""
    P = resample(pts, spacing / 4)
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    out = []
    bm = bmesh.new()
    s = spacing * 0.5
    i = 0
    while s < L[-1] - spacing * 0.3:
        while i < len(L) - 2 and L[i + 1] < s:
            i += 1
        t = (s - L[i]) / max(L[i + 1] - L[i], 1e-9)
        p = P[i].lerp(P[i + 1], t)
        tan = (P[i + 1] - P[i]).normalized()
        loc, nrm, _, _ = bvh.find_nearest(p, probe)
        if loc is not None:
            nrm = nrm.normalized()
            tn = (tan - nrm * tan.dot(nrm)).normalized()
            bn = nrm.cross(tn)
            c = loc + nrm * lift
            hl, hw = length / 2, width / 2
            quad = [c - tn * hl - bn * hw, c + tn * hl - bn * hw, c + tn * hl + bn * hw, c - tn * hl + bn * hw]
            top = [q + nrm * 0.0007 for q in quad]
            bot = [q - nrm * 0.0006 for q in quad]
            vt = [bm.verts.new(q) for q in top]
            vb = [bm.verts.new(q) for q in bot]
            bm.faces.new(vt)
            for k in range(4):
                bm.faces.new((vb[k], vb[(k + 1) % 4], vt[(k + 1) % 4], vt[k]))
        s += spacing
    if not bm.verts:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(prefix)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, prefix, m)
    return finish(o, 30, False)


# ------------------------------------------------------------------ viewmodel framing (mirrors ViewModel.cs)
VM_POS = {
    'Hands':      (0.32, -0.26, 0.44),
    'Shovel':     (0.30, -0.28, 0.56),
    'Magnet':     (0.28, -0.22, 0.46),
    'HopperTool': (0.30, -0.24, 0.48),
    'Vortex':     (0.30, -0.25, 0.52),
}
VM_ROT = {
    'Hands':      (12, -14, 6),
    'Shovel':     (16, -12, 4),
    'Magnet':     (10, -16, 14),
    'HopperTool': (8, -18, 0),
    'Vortex':     (6, -10, 0),
}
VM_MUZZLE = (0.28, -0.14, 0.72)


def unity_euler(rx, ry, rz):
    """Quaternion.Euler(x, y, z) as a 3x3 matrix (applied Z, then X, then Y)."""
    return (Matrix.Rotation(math.radians(ry), 3, 'Y') @ Matrix.Rotation(math.radians(rx), 3, 'X')
            @ Matrix.Rotation(math.radians(rz), 3, 'Z'))


def cam_to_local(tool, c, point=True):
    """Unity camera-space point/direction -> this tool's Blender model space."""
    R = unity_euler(*VM_ROT[tool])
    v = Vector(c) - (Vector(VM_POS[tool]) if point else Vector((0, 0, 0)))
    u = R.transposed() @ v
    return Vector((-u.x, -u.z, u.y))


def local_to_cam(tool, b, point=True):
    u = Vector((-b[0], b[2], -b[1]))
    v = unity_euler(*VM_ROT[tool]) @ u
    return v + (Vector(VM_POS[tool]) if point else Vector((0, 0, 0)))


def frame_from(fwd, up):
    """Rotation taking canonical tool axes (-Y fwd, +Z up) to the given local directions."""
    f = Vector(fwd).normalized()
    u = Vector(up)
    u = (u - f * u.dot(f)).normalized()
    x = u.cross(f).normalized()
    return Matrix((x, -f, u)).transposed()


def resample_closed(pts2d, n):
    P = [Vector((p[0], p[1], 0)) for p in pts2d] 
    P = P + [P[0]]
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    out = []
    j = 0
    for k in range(n):
        s = L[-1] * k / n
        while L[j + 1] < s:
            j += 1
        t = (s - L[j]) / max(L[j + 1] - L[j], 1e-12)
        q = P[j].lerp(P[j + 1], t)
        out.append((q.x, q.y))
    return out


def smooth_closed(pts2d, iters=2, amt=0.5):
    P = list(pts2d)
    for _ in range(iters):
        n = len(P)
        P = [((1 - amt) * P[i][0] + amt * 0.5 * (P[i - 1][0] + P[(i + 1) % n][0]),
              (1 - amt) * P[i][1] + amt * 0.5 * (P[i - 1][1] + P[(i + 1) % n][1])) for i in range(n)]
    return P


def edge_distance(pts2d, x, y):
    best = 1e9
    n = len(pts2d)
    for i in range(n):
        ax, ay = pts2d[i]
        bx, by = pts2d[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = 0 if L2 < 1e-12 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
        best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t))
    return best


def project_pillow(name, outline2d, bvh, m, origin, z_dir, height_fn, rings=9, n=48, x_hint=None, sink=0.0008,
                   smooth_angle=70.0, weighted=False, round_iters=2):
    """Pillow/plate conforming to the surface below: concentric rings of the (star-convex) outline are dropped
    along -z_dir onto bvh and lifted by height_fn(distance to outline). Clean quad topology, no clipping spikes."""
    M = basis(z_dir, x_hint)
    org = Vector(origin)
    zd = Vector(z_dir).normalized()
    ol = smooth_closed(resample_closed(outline2d, n), round_iters, 0.5)
    cx = sum(p[0] for p in ol) / n
    cy = sum(p[1] for p in ol) / n
    bm = bmesh.new()
    rings_v = []
    for k in range(rings + 1):
        u = k / rings
        s = 1.0 - u ** 1.35
        ring = []
        for (x, y) in ol:
            px, py = cx + (x - cx) * s, cy + (y - cy) * s
            d = 0.0 if k == 0 else edge_distance(ol, px, py)
            h = height_fn(d)
            p0 = org + M @ Vector((px, py, 0))
            hit, nrm, _, _ = bvh.ray_cast(p0, -zd, 1.0)
            if hit is None:
                hit, nrm, _, _ = bvh.find_nearest(p0 - zd * (p0 - org).dot(zd) - zd * 0.06, 1.0)
            ring.append(bm.verts.new(hit + nrm.normalized() * (h - sink)))
        rings_v.append(ring)
    for k in range(rings):
        a, b = rings_v[k], rings_v[k + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings_v[-1])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(zd) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return finish(o, smooth_angle, weighted)


def inset_outline(pts2d, d, n=64):
    ol = resample_closed(pts2d, n)
    cx = sum(p[0] for p in ol) / n
    cy = sum(p[1] for p in ol) / n
    out = []
    for (x, y) in ol:
        vx, vy = cx - x, cy - y
        L = math.hypot(vx, vy)
        out.append((x + vx / L * d, y + vy / L * d) if L > d * 1.5 else (x, y))
    return out


def lathe_closed(name, profile, m, loc=(0, 0, 0), axis=(0, 0, 1), n=32, smooth_angle=40.0, x_hint=None, weighted=True):
    """Lathe a CLOSED (r, z) profile with no poles (rings, shells, bells): last point joins the first."""
    o = C.lathe(name, list(profile) + [profile[0]], m, n=n, angle=smooth_angle)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    place(o, loc, axis, x_hint)
    return finish(o, smooth_angle, weighted)
