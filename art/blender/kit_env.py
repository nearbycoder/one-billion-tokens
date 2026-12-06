"""Environment architecture kit for vault.py: extruded 2D profiles (moldings, arches, frames),
AO dicing for big flat faces, marquee bulbs, sconces, pendants, emblems and a join+export wrapper
that triangulates concave n-gons and reports triangle counts.
Units: metres, Z up, front = -Y (Unity +Z after import), Blender +X = viewer's right."""
import bpy, bmesh, math, os
from mathutils import Vector
import common as C

TRI_LOG = {}


# ------------------------------------------------------------------ 2D helpers
def area(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def ccw(pts):
    return list(pts) if area(pts) > 0 else list(reversed(pts))


def dedupe(pts, eps=1e-5):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


def arc(cx, cy, rx, ry, a0, a1, n):
    """Points along an elliptical arc from angle a0 to a1 (degrees), n segments, inclusive."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rrect(cx, cy, w, h, r, n=4):
    """Rounded rectangle (CCW)."""
    r = min(r, w * 0.5 - 1e-4, h * 0.5 - 1e-4)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    if r <= 1e-4:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    pts += arc(x1 - r, y0 + r, r, r, -90, 0, n)
    pts += arc(x1 - r, y1 - r, r, r, 0, 90, n)
    pts += arc(x0 + r, y1 - r, r, r, 90, 180, n)
    pts += arc(x0 + r, y0 + r, r, r, 180, 270, n)
    return dedupe(pts)


def arch_path(half_w, z0, zs, rise, n=16):
    """Open path of an arched opening: up the left jamb, over the (elliptical) arch, down the right jamb."""
    pts = [(-half_w, z0)]
    pts += arc(0, zs, half_w, rise, 180, 0, n)
    pts += [(half_w, z0)]
    return dedupe(pts)


def star_pts(r_out, r_in, k=5, rot=90.0, cx=0.0, cy=0.0):
    pts = []
    for i in range(2 * k):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + 180.0 * i / k)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ------------------------------------------------------------------ mesh builders
def _obj(name, bm, m):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return C.link(me, name, m)


def prism(name, pts, d0, d1, m, axis='y', bv=0.0, seg=1, angle=35, smooth=38):
    """Extrude a closed 2D polygon. axis='y': pts are (x, z) extruded over y in [d0, d1];
    axis='x': pts are (y, z) over x; axis='z': pts are (x, y) over z."""
    pts = ccw(dedupe(pts))
    bm = bmesh.new()

    def P(u, v, d):
        if axis == 'y':
            return (u, d, v)
        if axis == 'x':
            return (d, u, v)
        return (u, v, d)

    A = [bm.verts.new(P(u, v, d0)) for u, v in pts]
    B = [bm.verts.new(P(u, v, d1)) for u, v in pts]
    bm.faces.new(A)
    bm.faces.new(B)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _obj(name, bm, m)
    if bv:
        C.bevel(o, bv, seg, angle)
    return C.smooth(o, smooth)


def molding(name, prof_yz, x0, x1, m, bv=0.0, seg=1, smooth=38):
    """Run a (y, z) cross-section profile along X from x0 to x1 (baseboards, copings, cornices)."""
    return prism(name, prof_yz, x0, x1, m, axis='x', bv=bv, seg=seg, smooth=smooth)


def band(name, outer, inner, d0, d1, m, axis='y', bv=0.0, seg=1):
    """U-shaped band between two open paths with matching ends (arch frames)."""
    return prism(name, list(outer) + list(reversed(inner)), d0, d1, m, axis=axis, bv=bv, seg=seg)


def frame_rect(name, cx, cz, w, h, t, d0, d1, m, bv=0.006):
    """Rectangular picture/panel frame (4 mitred-looking bars) in the XZ plane."""
    return [
        C.box(name + 'B', (w, d1 - d0, t), m, (cx, (d0 + d1) / 2, cz - h / 2 + t / 2), bv=bv),
        C.box(name + 'T', (w, d1 - d0, t), m, (cx, (d0 + d1) / 2, cz + h / 2 - t / 2), bv=bv),
        C.box(name + 'L', (t, d1 - d0, h - 2 * t), m, (cx - w / 2 + t / 2, (d0 + d1) / 2, cz), bv=bv),
        C.box(name + 'R', (t, d1 - d0, h - 2 * t), m, (cx + w / 2 - t / 2, (d0 + d1) / 2, cz), bv=bv),
    ]


def dice(o, sx=0.0, sy=0.0, sz=0.0):
    """Split big faces on a world-aligned grid so per-vertex AO stays local (no 8 m gradients)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for axis, s in ((0, sx), (1, sy), (2, sz)):
        if not s:
            continue
        lo = min(v.co[axis] for v in bm.verts)
        hi = max(v.co[axis] for v in bm.verts)
        k = math.floor(lo / s) + 1
        while k * s < hi - 1e-3:
            c = k * s
            if c > lo + 1e-3:
                co = [0.0, 0.0, 0.0]
                no = [0.0, 0.0, 0.0]
                co[axis] = c
                no[axis] = 1.0
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
            k += 1
    bm.to_mesh(o.data)
    bm.free()
    return C.smooth(o, 38)


def lathe(name, prof, m, loc=(0, 0, 0), rot=(0, 0, 0), n=24, angle=40, closed=False):
    """Revolve an (r, z) profile around Z. closed=True also joins the last profile point back to the first
    (for ring cross-sections that do not start/end on the axis)."""
    prof = list(prof)
    if closed:
        prof = prof + [prof[0]]
    o = C.lathe(name, prof, m, loc, rot, n=n, angle=angle)
    if closed:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        C.smooth(o, angle)
    return o


def bulb(name, loc, r=0.075, m_glow='Env_Bulb', m_collar='Env_Brass', facing='-y'):
    """Marquee bulb on a brass collar, mounted on a wall that faces `facing`."""
    x, y, z = loc
    if facing == '-y':
        col = C.cyl(name + 'C', r * 1.25, r * 0.5, m_collar, (x, y - r * 0.25, z), rot=(90, 0, 0), bv=0, n=8)
        glo = C.sphere(name + 'G', r, m_glow, (x, y - r * 0.5 - r * 0.85, z), u=8, v=5)
    else:  # hanging down (-z)
        col = C.cyl(name + 'C', r * 1.25, r * 0.5, m_collar, (x, y, z - r * 0.25), bv=0, n=8)
        glo = C.sphere(name + 'G', r, m_glow, (x, y, z - r * 0.5 - r * 0.85), u=8, v=5)
    return [col, glo]


def sconce(name, loc, s=1.0, m_metal='Env_Brass', m_glow='Env_Bulb'):
    """Art-deco wall torchiere sconce: brass backplate, arm, fluted cup and glowing tulip glass (wall faces -Y)."""
    x, y, z = loc
    parts = [
        C.box(name + 'Plate', (0.20 * s, 0.04 * s, 0.42 * s), m_metal, (x, y - 0.01 * s, z), bv=0.012, seg=1),
        C.cyl(name + 'Arm', 0.025 * s, 0.20 * s, m_metal, (x, y - 0.12 * s, z - 0.06 * s), rot=(90, 0, 0), bv=0, n=8),
        lathe(name + 'Cup', [(a * s, b * s) for a, b in [(0.0, -0.10), (0.04, -0.09), (0.11, 0.02), (0.125, 0.05), (0.0, 0.0)]],
              m_metal, loc=(x, y - 0.24 * s, z - 0.02 * s), n=10),
        lathe(name + 'Glass', [(a * s, b * s) for a, b in [(0.0, 0.03), (0.095, 0.04), (0.11, 0.10), (0.085, 0.17), (0.0, 0.19)]],
              m_glow, loc=(x, y - 0.24 * s, z - 0.02 * s), n=10, angle=60),
    ]
    return parts


def emblem(name, loc, r, depth, m_disc='Env_Brass', m_star='Env_Cream', m_ring='Env_BrassDark', facing='-y'):
    """Star-token medallion: rimmed brass disc with a raised five-point star (faces -Y)."""
    x, y, z = loc
    parts = [
        C.cyl(name + 'Disc', r, depth, m_disc, (x, y + depth / 2, z), rot=(90, 0, 0), bv=min(0.02, depth * 0.3), seg=1, n=24),
        C.torus(name + 'Rim', r * 0.92, r * 0.05, m_ring, (x, y - r * 0.02, z), rot=(90, 0, 0), n=24, k=4),
        prism(name + 'Star', [(px, pz) for px, pz in star_pts(r * 0.68, r * 0.29, 5, 90, x, z)],
              y - r * 0.07, y + 0.005, m_star, bv=min(0.012, r * 0.02), smooth=30),
    ]
    return parts


def pendant(name, loc, drop, s=1.0, m_shade='Env_Brass', m_glow='Env_Bulb', m_cord='Env_Rubber'):
    """Deco industrial pendant: canopy, cord, stepped brass dome shade, glowing glass bowl.
    loc = point on the ceiling; the glowing bowl ends `drop` metres below it."""
    x, y, z = loc
    zb = z - drop
    shade = [(0.0, 0.62), (0.12, 0.62), (0.20, 0.50), (0.24, 0.40), (0.42, 0.28), (0.60, 0.12),
             (0.66, 0.02), (0.60, 0.0), (0.38, 0.24), (0.0, 0.30)]
    bowl = [(0.0, 0.02), (0.56, 0.02), (0.46, -0.13), (0.0, -0.22)]
    parts = [
        C.cyl(name + 'Can', 0.16 * s, 0.10, m_shade, (x, y, z - 0.05), bv=0.0, n=10),
        C.cyl(name + 'Cord', 0.022, drop - 0.60 * s, m_cord, (x, y, z - (drop - 0.60 * s) / 2), bv=0.0, n=5),
        lathe(name + 'Shade', [(r * s, zz * s) for r, zz in shade], m_shade, loc=(x, y, zb + 0.06 * s), n=16),
        lathe(name + 'Bowl', [(r * s, zz * s) for r, zz in bowl], m_glow, loc=(x, y, zb + 0.06 * s), n=16, angle=60),
        C.torus(name + 'Band', 0.62 * s, 0.025 * s, 'Env_BrassDark', (x, y, zb + 0.10 * s), n=16, k=4),
    ]
    return parts


def uv_planar(o, axis='z', u0=0.0, u1=1.0, v0=0.0, v1=1.0, bounds=None):
    """Planar UVs (top/bottom = XY, front = XZ) remapped from bounds to [u0,u1]x[v0,v1]."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    if bounds is None:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        bounds = (min(xs), max(xs), min(ys), max(ys)) if axis == 'z' else (min(xs), max(xs), min(zs), max(zs))
    a0, a1, b0, b1 = bounds
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            a, b = (co.x, co.y) if axis == 'z' else (co.x, co.z)
            lp[uv].uv = (u0 + (a - a0) / (a1 - a0) * (u1 - u0), v0 + (b - b0) / (b1 - b0) * (v1 - v0))
    bm.to_mesh(me)
    bm.free()
    return o


# ------------------------------------------------------------------ export
def cull(o, back_y=None, floor_z=None, top_z=None):
    """Delete faces that can never be seen: +Y-facing faces at/behind `back_y` (wall modules backed by void),
    -Z-facing faces resting on `floor_z` and +Z-facing faces at/above `top_z` (roof side of a ceiling)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dead = []
    for f in bm.faces:
        n = f.normal
        if back_y is not None and n.y > 0.95 and min(v.co.y for v in f.verts) >= back_y - 1e-3:
            dead.append(f)
        elif floor_z is not None and n.z < -0.95 and max(v.co.z for v in f.verts) <= floor_z + 1e-3:
            dead.append(f)
        elif top_z is not None and n.z > 0.95 and min(v.co.z for v in f.verts) >= top_z - 1e-3:
            dead.append(f)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    return o


def finish(parts, name, rel, ao_dist=0.6, ground=None, bake=True, back_y=None, floor_z=None, top_z=None):
    if os.environ.get('ENV_DEBUG'):
        rows = []
        for p in parts:
            if p:
                rows.append((sum(len(f.vertices) - 2 for f in p.data.polygons), p.name))
        rows.sort(reverse=True)
        agg = {}
        for t, n in rows:
            k = ''.join(ch for ch in n.split('.')[0] if not ch.isdigit() and ch not in '-_')
            agg[k] = agg.get(k, 0) + t
        print(f'[env:debug] {name}:', sorted(agg.items(), key=lambda kv: -kv[1])[:14])
    o = C.join(parts, name)
    if back_y is not None or floor_z is not None or top_z is not None:
        cull(o, back_y, floor_z, top_z)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big:
        bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    TRI_LOG[name] = tris
    print(f'[env] {name}: {tris} tris, {len(o.data.vertices)} verts, mats={[m.name for m in o.data.materials]}')
    C.export(o, rel, do_bake=bake, ao_dist=ao_dist, ground=ground)
    return o


def bx(name, x0, x1, y0, y1, z0, z1, m, bv=0.01, seg=1):
    """Axis-aligned box from bounds (handy for architecture laid out in absolute coordinates)."""
    return C.box(name, (x1 - x0, y1 - y0, z1 - z0), m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), bv=bv, seg=seg)


def gooseneck(name, loc, m_metal='Env_Brass', m_glow='Env_Bulb'):
    """Barn-style gooseneck wall light (lobby concept): backplate, curved arm, dome shade, glowing bulb. Wall faces -Y."""
    x, y, z = loc
    arm = [(x, y - 0.03, z), (x, y - 0.16, z + 0.10), (x, y - 0.30, z + 0.16), (x, y - 0.44, z + 0.13), (x, y - 0.52, z + 0.04)]
    shade = [(0.0, 0.10), (0.04, 0.10), (0.06, 0.06), (0.10, 0.02), (0.20, -0.06), (0.25, -0.12), (0.26, -0.15), (0.23, -0.15), (0.17, -0.09), (0.0, -0.02)]
    return [
        C.cyl(name + 'Plate', 0.09, 0.03, m_metal, (x, y - 0.015, z), rot=(90, 0, 0), bv=0.006, n=16),
        C.tube(name + 'Arm', arm, 0.02, m_metal, n=8),
        lathe(name + 'Shade', shade, m_metal, loc=(x, y - 0.55, z - 0.02), n=18),
        C.sphere(name + 'Bulb', 0.075, m_glow, (x, y - 0.55, z - 0.12), u=10, v=6),
    ]
