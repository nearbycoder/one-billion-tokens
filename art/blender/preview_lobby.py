"""Look-dev renders for the lobby props & relics (Eevee, warm key + neon rims, dark floor).
Writes art/reference/previews/lobby/<Name>.png, Lineup.png and Relics.png.

Run: blender -b --factory-startup -P art/blender/preview_lobby.py [-- Name1,Name2 | lineup | relics]
Vertex AO (R channel) is multiplied into base colour so the bake can be judged like in Unity."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import common as C
import kit_lobby as K
import lobby_props as LP
RL = None  # relics module imported lazily (only when relic previews are requested)

OUT = os.path.join(C.ROOT, 'art', 'reference', 'previews', 'lobby')
os.makedirs(OUT, exist_ok=True)


def lookdev_materials():
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        b = nt.nodes.get('Principled BSDF')
        if not b:
            continue
        if m.name == 'Glass':
            b.inputs['Base Color'].default_value = (0.75, 0.85, 0.9, 1)
            b.inputs['Alpha'].default_value = 0.0 if os.environ.get('PREVIEW_NOGLASS') else 0.10
            b.inputs['Roughness'].default_value = 0.04
            m.surface_render_method = 'BLENDED'
            continue
        # base colour *= mix(0.5, 1, AO)
        attr = nt.nodes.new('ShaderNodeVertexColor')
        attr.layer_name = 'Col'
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(attr.outputs['Color'], sep.inputs['Color'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = 0.5
        nt.links.new(sep.outputs['Red'], mr.inputs['Value'])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
        if src is not None:
            nt.links.new(src, mix.inputs[6])
        else:
            mix.inputs[6].default_value = b.inputs['Base Color'].default_value
        nt.links.new(mr.outputs['Result'], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])


def area_light(name, loc, target, color, energy, size):
    L = bpy.data.lights.new(name, 'AREA')
    L.energy = energy
    L.color = color
    L.size = size
    o = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o


def stage(objs, cam_dir=(-0.62, -1.0), eye=1.6, res=(1100, 1100), lens=50, pad=1.06, small=False):
    sc = bpy.context.scene
    lookdev_materials()
    mn = Vector((1e9, 1e9, 1e9))
    mx = -mn
    for o in objs:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
    ctr = (mn + mx) / 2
    rad = (mx - mn).length / 2
    # floor
    fm = bpy.data.materials.new('PreviewFloor')
    fm.use_nodes = True
    fb = fm.node_tree.nodes['Principled BSDF']
    fb.inputs['Base Color'].default_value = (0.035, 0.032, 0.04, 1)
    fb.inputs['Roughness'].default_value = 0.42
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(fm)
    # world
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.011, 0.02, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    sc.world = w
    s = max(rad, 0.4)
    area_light('Key', (ctr.x - 3.0 * s, ctr.y - 3.4 * s, ctr.z + 3.2 * s), ctr, (1.0, 0.80, 0.60), 420 * s * s, 2.4 * s)
    area_light('Fill', (ctr.x + 3.4 * s, ctr.y - 2.6 * s, ctr.z + 0.6 * s), ctr, (0.70, 0.78, 1.0), 70 * s * s, 3.0 * s)
    area_light('RimPink', (ctr.x + 2.6 * s, ctr.y + 2.8 * s, ctr.z + 2.4 * s), ctr, (1.0, 0.25, 0.75), 300 * s * s, 1.4 * s)
    area_light('RimCyan', (ctr.x - 2.8 * s, ctr.y + 2.4 * s, ctr.z + 1.0 * s), ctr, (0.2, 0.85, 1.0), 260 * s * s, 1.6 * s)
    # camera
    cam = bpy.data.cameras.new('Cam')
    cam.lens = lens
    co = bpy.data.objects.new('Cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    d = Vector((cam_dir[0], cam_dir[1], 0)).normalized()
    fov = 2 * math.atan(math.tan(math.atan(18.0 / lens)) * min(res) / max(res))
    dist = rad * pad / math.sin(fov / 2)
    cz = eye if not small else ctr.z + dist * 0.55
    horiz = math.sqrt(max(0.01, dist * dist - (cz - ctr.z) ** 2))
    co.location = (ctr.x + d.x * horiz, ctr.y + d.y * horiz, cz)
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    # render
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.eevee.taa_render_samples = 48
    try:
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.0


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('Rendered', path)


def one(name):
    C.reset()
    o, _ = LP.make(name)
    stage([o])
    render(os.path.join(OUT, f'{name}.png'))
    return K.tri_count(o)


def lineup():
    C.reset()
    objs = []
    x = 0.0
    order = ['ArcadeCabRed', 'ArcadeCabPink', 'PinballMachine', 'SodaMachine', 'ArcadeStool', 'TrophyCase']
    for name in order:
        if name not in LP.BUILDERS:
            continue
        o, _ = LP.make(name)
        w = o.dimensions.x
        x += w / 2
        o.location.x = x
        x += w / 2 + 0.35
        objs.append(o)
    for o in objs:
        o.location.x -= x / 2
    bpy.context.view_layer.update()
    stage(objs, cam_dir=(-0.25, -1.0), eye=1.55, res=(2400, 1000), lens=40, pad=0.50)
    render(os.path.join(OUT, 'Lineup.png'))


def relic(name):
    C.reset()
    o = RL.make(name)
    stage([o], cam_dir=(-0.6, -1.0), res=(800, 800), lens=60, pad=1.15, small=True)
    render(os.path.join(OUT, f'Relic_{name}.png'))
    return K.tri_count(o)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    arg = argv[0] if argv else 'all'
    if arg in ('all', 'relics') or arg.startswith('relic:'):
        import relics as RL
    tris = {}
    if arg in ('all', 'props'):
        for n in LP.BUILDERS:
            tris[n] = one(n)
        lineup()
    elif arg == 'lineup':
        lineup()
    elif arg == 'relics' or arg.startswith('relic:'):
        names = RL.BUILDERS.keys() if arg == 'relics' else arg[6:].split(',')
        for n in names:
            tris['Relic_' + n] = relic(n)
    else:
        for n in arg.split(','):
            tris[n] = one(n)
    if arg == 'all' and RL:
        for n in RL.BUILDERS:
            tris['Relic_' + n] = relic(n)
    for k, v in tris.items():
        print(f'PREVIEW {k}: {v} tris')
