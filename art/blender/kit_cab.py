"""Helpers for the Coin-Pusher Colossus structure kit (art/blender/cabinet.py).

Axis note (matches the existing pipeline, see vault.py / preview_env.py): a Blender point (x, y, z)
imports into Unity as (-x, z, -y). So the Unity front (+Z) is Blender -Y, Unity up (+Y) is Blender +Z
and Unity local +X is Blender -X. Every builder in cabinet.py works in Blender space with the
front at -Y; anything that is not mirror-symmetric in X (the ramp) runs along Blender -X.

finish() joins the parts, culls faces that can never be seen, triangulates EVERYTHING, bakes the
vertex AO/wear/variation colours and exports through common.export()."""
import bpy, bmesh, math, os
from mathutils import Vector
import common as C
import kit_env as K

TRI_LOG = {}
BUDGET = {}


def bx(name, x0, x1, y0, y1, z0, z1, m, bv=0.01, seg=1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    return C.box(name, (x1 - x0, y1 - y0, z1 - z0), m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), bv=bv, seg=seg)


def mesh_obj(name, verts, faces, mats, face_mats=None, uvs=None, smooth_angle=40):
    """Build an object from raw verts/faces. mats = list of material names (slot order),
    face_mats = per-face slot index, uvs = per-face list of per-corner (u, v)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(C.mat(m))
    if face_mats:
        for p, mi in zip(me.polygons, face_mats):
            p.material_index = mi
    if uvs:
        uvl = me.uv_layers.new(name='UVMap')
        for p, fu in zip(me.polygons, uvs):
            for li, uv in zip(p.loop_indices, fu):
                uvl.data[li].uv = uv
    return C.smooth(o, smooth_angle)


def bulb(name, loc, r, m, facing='-y', n=8, collar=None, collar_r=1.3):
    """Chase-light bulb: low dome (n segments, ~3n tris) on an optional chrome collar band (2n tris).
    facing = '-y' (front wall), '+y', '-z' (hanging from a ceiling) or '+z' (on a floor/top)."""
    x, y, z = loc
    prof = [(r, 0.0), (r * 0.8, r * 0.72), (0.0, r * 1.06)]
    parts = []
    off = 0.0
    if collar:
        h = r * 0.42
        parts.append(K.lathe(name + 'C', [(r * collar_r, 0.0), (r * collar_r * 0.94, h)], collar, n=n, angle=50))
        off = h * 0.6
    parts.append(C.lathe(name + 'G', [(a, b + off) for a, b in prof], m, n=n, angle=80))
    rot = {'-y': (90, 0, 0), '+y': (-90, 0, 0), '-z': (180, 0, 0), '+z': (0, 0, 0)}[facing]
    for p in parts:
        C.xform(p, (x, y, z), rot)
    return parts


def half_bulb(name, loc, r, m, side, n=4):
    """Half of a -Y facing bulb dome, cut by the plane x = loc.x. side=+1 keeps x <= loc.x (the +X edge of a
    module), side=-1 keeps x >= loc.x. Two neighbouring modules complete one bulb on their shared seam."""
    x0, y0, z0 = loc
    prof = [(r, 0.0), (r * 0.8, r * 0.72)]
    th0 = math.pi / 2 if side > 0 else -math.pi / 2
    bm = bmesh.new()
    rows = []
    for rho, h in prof:
        rows.append([bm.verts.new((x0 + rho * math.cos(th0 + math.pi * i / n), y0 - h, z0 + rho * math.sin(th0 + math.pi * i / n))) for i in range(n + 1)])
    tip = bm.verts.new((x0, y0 - r * 1.06, z0))
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for i in range(n):
        bm.faces.new((rows[-1][i], rows[-1][i + 1], tip))
    for f in bm.faces:   # outward (away from the dome axis / toward -y)
        c = f.calc_center_median()
        out = Vector((c.x - x0, c.y - y0, c.z - z0))
        if f.normal.dot(out) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = C.link(me, name, m)
    return C.smooth(o, 80)


def rivet(name, loc, r, m='Cab_Chrome', facing='-y', n=6):
    """Domed rivet head (open back, ~3n tris), facing the given direction."""
    o = C.lathe(name, [(r, 0.0), (r * 0.78, r * 0.34), (0.0, r * 0.56)], m, n=n, angle=80)
    rot = {'-y': (90, 0, 0), '+y': (-90, 0, 0), '-z': (180, 0, 0), '+z': (0, 0, 0)}[facing]
    C.xform(o, loc, rot)
    return o


def frame(name, cx, cz, w, h, t, d0, d1, m, bv=0.012):
    """Rectangular frame of 4 single-segment bevelled bars in the XZ plane (y from d0 to d1)."""
    return [
        bx(name + 'B', cx - w / 2, cx + w / 2, d0, d1, cz - h / 2, cz - h / 2 + t, m, bv=bv),
        bx(name + 'T', cx - w / 2, cx + w / 2, d0, d1, cz + h / 2 - t, cz + h / 2, m, bv=bv),
        bx(name + 'L', cx - w / 2, cx - w / 2 + t, d0, d1, cz - h / 2 + t, cz + h / 2 - t, m, bv=bv),
        bx(name + 'R', cx + w / 2 - t, cx + w / 2, d0, d1, cz - h / 2 + t, cz + h / 2 - t, m, bv=bv),
    ]


def chevron(cx, cz, w, h, t, up=True, dir=None):
    """Closed (x, z) outline of a solid chevron centred at (cx, cz). w = extent across the pointing axis,
    h = extent along it, t = stroke measured perpendicular to the arms (feet cut square to the axis).
    dir: 'up' | 'down' | 'left' | 'right' (default from `up`)."""
    dir = dir or ('up' if up else 'down')
    hw = w / 2
    k = t / math.cos(math.atan2(h, hw))   # vertical offset between the parallel outer and inner arm edges
    k = min(k, h * 0.7)                     # keep a real notch (k >= h would collapse it into a triangle)
    fx = hw * (1.0 - k / h)                 # inner foot: where the inner edge meets the foot line
    pts = [(-hw, -h / 2), (0.0, h / 2), (hw, -h / 2), (fx, -h / 2), (0.0, h / 2 - k), (-fx, -h / 2)]
    rot = {'up': lambda x, z: (x, z), 'down': lambda x, z: (x, -z),
           'right': lambda x, z: (z, -x), 'left': lambda x, z: (-z, x)}[dir]
    return [(cx + rot(x, z)[0], cz + rot(x, z)[1]) for x, z in pts]


def uv_box_planar(o, axis, u0, u1, v0, v1, bounds, flip_u=False, flip_v=False):
    """Planar UV on an object: axis 'z' maps (x, y), axis 'y' maps (x, z). Bounds map onto [u0,u1]x[v0,v1]."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
    a0, a1, b0, b1 = bounds
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            a, b = (co.x, co.y) if axis == 'z' else (co.x, co.z)
            ta = (a - a0) / (a1 - a0)
            tb = (b - b0) / (b1 - b0)
            if flip_u:
                ta = 1 - ta
            if flip_v:
                tb = 1 - tb
            lp[uv].uv = (u0 + ta * (u1 - u0), v0 + tb * (v1 - v0))
    bm.to_mesh(me)
    bm.free()
    return o


def cull(o, pred):
    """Delete faces for which pred(center, normal) is True."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    dead = [f for f in bm.faces if pred(f.calc_center_median(), f.normal)]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    return o


def floor_cull(z0=0.0):
    return lambda c, n: n.z < -0.95 and c.z <= z0 + 1e-3


def finish(parts, name, rel, budget, ao_dist=0.6, ground=None, bake=True, cull_pred=None):
    if os.environ.get('CAB_DEBUG'):
        agg = {}
        for p in parts:
            if p:
                k = ''.join(ch for ch in p.name.split('.')[0] if not ch.isdigit() and ch not in '-_')
                agg[k] = agg.get(k, 0) + sum(len(f.vertices) - 2 for f in p.data.polygons)
        print(f'[cab:debug] {name}:', sorted(agg.items(), key=lambda kv: -kv[1])[:16])
    o = C.join(parts, name)
    names = [u.name for u in o.data.uv_layers]
    if len(names) > 1 or (names and names[0] != 'UVMap'):
        raise RuntimeError(f'{name}: expected a single UVMap layer, got {names}')
    if cull_pred:
        cull(o, cull_pred)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    # Split hard (sharp / flat-shaded) edges so every vertex normal equals its flat face normal. The AO bake
    # samples along vertex normals; with averaged normals it darkens whole flat caps of chevrons and panels.
    # Unity splits these vertices on import anyway, so the shading and the triangle count do not change.
    hard = [e for e in bm.edges if not e.smooth or not all(f.smooth for f in e.link_faces)]
    if hard:
        bmesh.ops.split_edges(bm, edges=hard)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    tris = len(o.data.polygons)
    nonTri = sum(1 for p in o.data.polygons if len(p.vertices) != 3)
    TRI_LOG[name] = tris
    BUDGET[name] = budget
    xs = [v.co.x for v in o.data.vertices]
    ys = [v.co.y for v in o.data.vertices]
    zs = [v.co.z for v in o.data.vertices]
    # Report bounds in Unity local terms: X = -bx, Y = bz, Z = -by
    ub = (-max(xs), -min(xs), min(zs), max(zs), -max(ys), -min(ys))
    flag = '' if tris <= budget else '  <-- OVER BUDGET'
    print(f'[cab] {name}: {tris} tris (budget {budget}){flag}, non-tri faces {nonTri}, '
          f'Unity bounds X[{ub[0]:.3f},{ub[1]:.3f}] Y[{ub[2]:.3f},{ub[3]:.3f}] Z[{ub[4]:.3f},{ub[5]:.3f}], '
          f'mats={[m.name for m in o.data.materials]}')
    TRI_LOG[name + '__bounds'] = ub
    C.export(o, rel, do_bake=bake, ao_dist=ao_dist, ground=ground)
    return o
