"""Look-dev previews for the gameplay machines built by machines.py (no FBX export).
Renders a 3/4 front view at human eye height (1.6 m) for each machine, plus a side view of the
DepositMachine, to art/reference/previews/machines/<Name>.png.

Run: blender -b --factory-startup -P art/blender/preview_machines.py [-- Name1 Name2 ...] [-- --res 1024]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import common as C
import machines as M

OUT = os.path.join(C.ROOT, 'art', 'reference', 'previews', 'machines')
EYE = 1.6

# Where each machine sits for its portrait (mirrors how the game places it)
STAGING = {
    'WallChute': dict(z=1.55, wall=0.15),      # mounted on a wall 1.55 m up (VaultLayout.WallChuteTransform)
    'SweeperBot': dict(z=1.25),                # hovers ~1.25 m above the pile
}
AZ = -32.0   # front-left three-quarter, like the concept hero shots
VIEWS = {
    'DepositMachine': [('', AZ), ('_Side', 90.0)],
}


def tex_path(name):
    return os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures', name)


def preview_materials():
    """Blender-side stand-ins for Unity-only effects: transparent glass, triplanar textures."""
    for m in bpy.data.materials:
        nt = m.node_tree
        if not nt:
            continue
        b = nt.nodes.get('Principled BSDF')
        if m.name == 'Glass':
            b.inputs['Alpha'].default_value = 0.14
            b.inputs['Roughness'].default_value = 0.04
            b.inputs['Base Color'].default_value = (0.75, 0.86, 0.9, 1)
            if hasattr(m, 'surface_render_method'):
                m.surface_render_method = 'BLENDED'
            continue
        entry = C.PALETTE.get(m.name)
        extra = entry[5] if entry and len(entry) > 5 and entry[5] else None
        if extra and extra.get('tex') and int(extra.get('mode', 1)) == 2 and os.path.exists(tex_path(extra['tex'])):
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = bpy.data.images.load(tex_path(extra['tex']), check_existing=True)
            tn.projection = 'BOX'
            tn.projection_blend = 0.25
            tc = nt.nodes.new('ShaderNodeTexCoord')
            mp = nt.nodes.new('ShaderNodeMapping')
            s = float(extra.get('tile', 0.3))
            mp.inputs['Scale'].default_value = (s, s, s)
            nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
            nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            mix.inputs[6].default_value = b.inputs['Base Color'].default_value
            nt.links.new(tn.outputs['Color'], mix.inputs[7])
            nt.links.new(mix.outputs[2], b.inputs['Base Color'])


def stage(obj, name):
    st = STAGING.get(name, {})
    obj.location.z += st.get('z', 0.0)
    # Gray studio floor
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.active_object
    fm = bpy.data.materials.new('PreviewFloor')
    fm.use_nodes = True
    fb = fm.node_tree.nodes['Principled BSDF']
    fb.inputs['Base Color'].default_value = (0.20, 0.20, 0.21, 1)
    fb.inputs['Roughness'].default_value = 0.85
    floor.data.materials.append(fm)
    if 'wall' in st:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, st['wall'] + 0.1, 2.0))
        wall = bpy.context.active_object
        wall.scale = (8, 0.2, 4)
        wm = bpy.data.materials.new('PreviewWall')
        wm.use_nodes = True
        wb = wm.node_tree.nodes['Principled BSDF']
        wb.inputs['Base Color'].default_value = (0.30, 0.30, 0.31, 1)
        wb.inputs['Roughness'].default_value = 0.9
        wall.data.materials.append(wm)


def lights(center, radius):
    def area(name, loc, energy, color, size):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = loc
        d = Vector(center) - Vector(loc)
        lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return lo
    s = max(1.0, radius)
    c = Vector(center)
    area('Key', c + Vector((-2.6, -2.6, 2.6)) * s, 520 * s * s, (1.0, 0.84, 0.64), 2.5 * s)
    area('Fill', c + Vector((3.2, -2.0, 1.0)) * s, 150 * s * s, (0.70, 0.82, 1.0), 3.0 * s)
    area('Rim', c + Vector((0.8, 3.2, 2.8)) * s, 420 * s * s, (1.0, 0.92, 0.80), 2.0 * s)


def world():
    w = bpy.data.worlds.new('PreviewWorld')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.20, 0.20, 0.21, 1)
    bg.inputs['Strength'].default_value = 0.45
    bpy.context.scene.world = w


def bounds(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def camera(target, radius, az_deg, eye=EYE):
    cd = bpy.data.cameras.new('Cam')
    cd.lens = 50
    cd.sensor_width = 36
    co = bpy.data.objects.new('Cam', cd)
    bpy.context.scene.collection.objects.link(co)
    fov = 2 * math.atan(18 / 50)
    dist = radius / math.tan(fov / 2) * 1.12
    a = math.radians(az_deg)
    flat = Vector((math.sin(a), -math.cos(a), 0)) * dist
    pos = Vector((target.x + flat.x, target.y + flat.y, eye))
    # keep the full radius in frame when the eye is well above/below the target
    dz = eye - target.z
    if abs(dz) > 1e-3:
        horiz = math.sqrt(max(1e-6, dist * dist - dz * dz)) if dist > abs(dz) else dist * 0.5
        flat = Vector((math.sin(a), -math.cos(a), 0)) * max(horiz, dist * 0.85)
        pos = Vector((target.x + flat.x, target.y + flat.y, eye))
    co.location = pos
    co.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co
    return co


def render_setup(res):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.film_transparent = False
    ee = sc.eevee
    for k, v in (('taa_render_samples', 48), ('use_raytracing', True), ('use_shadows', True),
                 ('shadow_ray_count', 2), ('use_fast_gi', True)):
        if hasattr(ee, k):
            setattr(ee, k, v)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [
        i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'


def _install_stats():
    orig = C.join

    def join(objs, name):
        objs = [o for o in objs if o]
        agg = {}
        for o in objs:
            key = o.name.rstrip('0123456789-_.').split('_')[0]
            agg[key] = agg.get(key, 0) + M.K.tris(o)
        top = sorted(agg.items(), key=lambda kv: -kv[1])[:18]
        print('[stats] ' + name + ': ' + ', '.join(f'{k}={v}' for k, v in top))
        return orig(objs, name)
    C.join = join


def run(names, res):
    os.makedirs(OUT, exist_ok=True)
    if os.environ.get('STATS'):
        _install_stats()
    for name, fn, rel, kw in M.MACHINES:
        if names and name not in names:
            continue
        M.reset()
        obj = fn()
        print(f'[preview] {name}: {M.K.tris(obj)} tris')
        stage(obj, name)
        preview_materials()
        world()
        lo, hi = bounds(obj)
        center = (lo + hi) * 0.5
        radius = (hi - lo).length * 0.5
        lights(center, radius)
        render_setup(res)
        views = VIEWS.get(name, [('', AZ)])
        out_dir = os.environ.get('PREVIEW_OUT', OUT)
        if os.environ.get('PREVIEW_VIEWS'):   # debug: "az[:zoom[:targetZ]]" list, e.g. "0:0.5:1.7,32"
            views = []
            for i, tok in enumerate(os.environ['PREVIEW_VIEWS'].split(',')):
                views.append((f'_dbg{i}', tok))
        for suffix, az in views:
            zoom, tz = 1.0, None
            if isinstance(az, str):
                f = az.split(':')
                az = float(f[0])
                zoom = float(f[1]) if len(f) > 1 else 1.0
                tz = float(f[2]) if len(f) > 2 else None
            tgt = center.copy()
            if tz is not None:
                tgt.z = tz
            cam = camera(tgt, radius * zoom, az)
            bpy.context.scene.render.filepath = os.path.join(out_dir, f'{name}{suffix}.png')
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(cam)
            print(f'[preview] wrote {name}{suffix}.png')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    res = 1024
    if '--res' in argv:
        i = argv.index('--res')
        res = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    run(argv or None, res)
