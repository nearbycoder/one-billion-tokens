"""First-person viewmodel preview rig for One Billion Tokens tool FBXs.

Imports the exported tool FBXs and renders them exactly where Unity puts them:
  camera  -> ViewModel (identity) -> ToolPivot (BasePos / BaseRot from ViewModel.cs) -> FBX root.
Unity camera space (+x right, +y up, +z fwd) maps to this Blender rig as (x, y, z) -> (-x, -z, y)
(Blender camera at the rig origin looking down -Y, up +Z, vertical FOV 76, 1600x900, near clip 0.12).
The FBX round trip (axis_forward='-Z', axis_up='Y', Unity's handedness flip) means a tool modelled in
Blender with its nose along -Y, top along +Z shows up in Unity with Blender +X on the player's LEFT.

Views:
  fp      first-person framing over a gold token floor (art/reference/previews/tools/<Tool>_fp.png)
  studio  3/4 hero view on neutral gray                (art/reference/previews/tools/<Tool>_studio.png)

Run:
  blender -b --factory-startup -P art/blender/preview_vm.py -- \
      [--src DIR] [--tools Hands,Shovel,...] [--views fp,studio] [--out DIR] [--suffix _x]
      [--engine eevee|cycles] [--samples 48] [--muzzle] [--pose Tool:px,py,pz:rx,ry,rz ...]
"""
import os, sys, math, random, argparse
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

TOOLS = ['Hands', 'Shovel', 'Magnet', 'HopperTool', 'Vortex']
import kit_tools as K
# Mirrors game/Assets/Scripts/Player/ViewModel.cs (camera space, Unity Euler degrees)
BASE_POS = dict(K.VM_POS)
BASE_ROT = dict(K.VM_ROT)
MUZZLE = K.VM_MUZZLE
EYE_H = 1.62
FOV_Y = 76.0
NEAR = 0.12
STUDIO_YAW = {}
STUDIO_DIR = {'Magnet': (0.32, -0.55, 1.0), 'HopperTool': (0.95, 1.0, 0.62)}  # per-tool 3/4 studio view direction (model space)
PITCH = 14.0  # rig looks slightly down at the coins (tool rides along with the camera)

# Unity camera/local space -> Blender rig space
S = Matrix(((-1, 0, 0), (0, 0, -1), (0, 1, 0)))


def unity_euler(rx, ry, rz):
    """Quaternion.Euler(x, y, z): applied Z, then X, then Y (numerically R = Ry @ Rx @ Rz)."""
    def R(axis, d):
        return Matrix.Rotation(math.radians(d), 3, axis)
    return R('Y', ry) @ R('X', rx) @ R('Z', rz)


def unity_to_blender(pos, rot):
    Rb = S @ unity_euler(*rot) @ S.transposed()
    M = Rb.to_4x4()
    M.translation = S @ Vector(pos)
    return M


def rig_matrix():
    return Matrix.Translation((0, 0, EYE_H)) @ Matrix.Rotation(math.radians(PITCH), 4, 'X')


# ---------------------------------------------------------------- materials
def _strip(n):
    return n.split('.')[0] if '.' in n and n.rsplit('.', 1)[1].isdigit() else n


def preview_material(name, col_attr):
    key = _strip(name)
    pm = bpy.data.materials.get('PV_' + key)
    if pm:
        return pm
    entry = C.PALETTE.get(key)
    pm = bpy.data.materials.new('PV_' + key)
    pm.use_nodes = True
    nt = pm.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    if entry is None:
        b.inputs['Base Color'].default_value = (1, 0, 1, 1)
        print('!! preview: material not in palette:', key)
        return pm
    hx, metal, smooth, em = entry[0], entry[1], entry[2], entry[3]
    bump_kind = entry[4]
    extra = entry[5] if len(entry) > 5 and entry[5] else {}
    c = C.srgb(hx)
    if key == 'Glass':
        pm.surface_render_method = 'BLENDED' if hasattr(pm, 'surface_render_method') else None
        # mirror OBT/Glass: alpha = 0.08 + rim * 0.26, colour leans to the rim tint at grazing angles
        b.inputs['Base Color'].default_value = (0.76, 0.86, 0.88, 1)
        b.inputs['Roughness'].default_value = 0.08
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.5
        pw = nt.nodes.new('ShaderNodeMath')
        pw.operation = 'POWER'
        pw.inputs[1].default_value = 2.0
        nt.links.new(lw.outputs['Facing'], pw.inputs[0])
        ma = nt.nodes.new('ShaderNodeMath')
        ma.operation = 'MULTIPLY_ADD'
        ma.inputs[1].default_value = 0.26
        ma.inputs[2].default_value = 0.08
        nt.links.new(pw.outputs[0], ma.inputs[0])
        nt.links.new(ma.outputs[0], b.inputs['Alpha'])
        return pm
    base = nt.nodes.new('ShaderNodeRGB')
    base.outputs[0].default_value = c
    colsock = base.outputs[0]
    if extra.get('tex') and int(extra.get('mode', 1)) in (1, 2):
        tp = os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures', extra['tex'])
        if os.path.exists(tp):
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = bpy.data.images.load(tp, check_existing=True)
            if int(extra.get('mode', 1)) == 2:
                tc = nt.nodes.new('ShaderNodeTexCoord')
                mp = nt.nodes.new('ShaderNodeMapping')
                mp.inputs['Scale'].default_value = (extra.get('tile', 0.3),) * 3
                nt.links.new(tc.outputs['Object'], mp.inputs[0])
                nt.links.new(mp.outputs[0], tn.inputs[0])
                tn.projection = 'BOX'
                tn.projection_blend = 0.3
            mul = nt.nodes.new('ShaderNodeMix')
            mul.data_type = 'RGBA'
            mul.blend_type = 'MULTIPLY'
            mul.inputs['Factor'].default_value = 1.0
            nt.links.new(colsock, mul.inputs[6])
            nt.links.new(tn.outputs['Color'], mul.inputs[7])
            colsock = mul.outputs[2]
    emit_src = colsock
    if col_attr and not em:
        # Emulate OBT/Prop viewmodel: AO darkens, light edge wear lightens toward a dusty tint
        va = nt.nodes.new('ShaderNodeVertexColor')
        va.layer_name = col_attr
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(va.outputs['Color'], sep.inputs[0])
        aom = nt.nodes.new('ShaderNodeMapRange')
        aom.inputs['To Min'].default_value = 0.42
        aom.inputs['To Max'].default_value = 1.0
        nt.links.new(sep.outputs[0], aom.inputs['Value'])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(colsock, mix.inputs[6])
        nt.links.new(aom.outputs[0], mix.inputs[7])
        colsock = mix.outputs[2]
        wm = nt.nodes.new('ShaderNodeMath')
        wm.operation = 'MULTIPLY'
        wm.inputs[1].default_value = 0.16 if metal < 0.3 else 0.10
        nt.links.new(sep.outputs[1], wm.inputs[0])
        wmix = nt.nodes.new('ShaderNodeMix')
        wmix.data_type = 'RGBA'
        nt.links.new(wm.outputs[0], wmix.inputs['Factor'])
        nt.links.new(colsock, wmix.inputs[6])
        wmix.inputs[7].default_value = (0.54, 0.50, 0.44, 1)
        colsock = wmix.outputs[2]
    nt.links.new(colsock, b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = max(0.05, 1.0 - smooth)
    if em:
        nt.links.new(emit_src, b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = em * float(os.environ.get('PREVIEW_EMIT', '1.0'))
    if bump_kind in ('concrete', 'metal', 'grip'):
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = {'concrete': 180.0, 'metal': 90.0, 'grip': 260.0}[bump_kind]
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = 0.08 if bump_kind != 'grip' else 0.2
        bp.inputs['Distance'].default_value = 0.002
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return pm


def apply_preview_materials(o):
    me = o.data
    ca = me.color_attributes[0].name if me.color_attributes else None
    for i, slot in enumerate(o.material_slots):
        if slot.material:
            o.material_slots[i].material = preview_material(slot.material.name, ca)


# ---------------------------------------------------------------- coins
def coin_mesh():
    R, H = 0.22, 0.026
    top = [(0.000, H - 0.0062), (0.700 * R, H - 0.0062), (0.735 * R, H - 0.0050), (0.780 * R, H - 0.0006),
           (0.800 * R, H), (0.925 * R, H), (0.960 * R, H - 0.0014), (0.988 * R, H - 0.0050), (1.000 * R, H - 0.0100)]
    prof = [(r, -z) for (r, z) in top] + list(reversed(top))
    o = C.lathe('CoinBody', prof, 'Gold', n=40, angle=40)
    # faceted raised star on both faces
    parts = [o]
    for sgn in (1, -1):
        bm = bmesh.new()
        zb = sgn * (H - 0.0062)
        ctr = bm.verts.new((0, 0, sgn * (H + 0.004)))
        ring = []
        for k in range(10):
            a = math.pi / 2 + k * math.pi / 5
            rr = 0.118 if k % 2 == 0 else 0.050
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), zb)))
        for k in range(10):
            bm.faces.new((ctr, ring[k], ring[(k + 1) % 10]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('Star')
        bm.to_mesh(me)
        bm.free()
        s = C.link(me, 'Star', 'Gold')
        parts.append(s)
    j = C.join(parts, 'Coin')
    return j


def gold_material():
    m = bpy.data.materials.new('PV_Coin')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = C.srgb('#e3a73c')
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.30
    return m


def build_coin_floor():
    random.seed(5)
    coll = bpy.data.collections.new('CoinFloor')
    bpy.context.scene.collection.children.link(coll)
    gm = gold_material()
    proto = coin_mesh()
    proto.data.materials.clear()
    proto.data.materials.append(gm)
    me = proto.data
    bpy.data.objects.remove(proto)
    # far-field textured plane
    pm = bpy.data.materials.new('PV_Packed')
    pm.use_nodes = True
    nt = pm.node_tree
    b = nt.nodes['Principled BSDF']
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures', 'PackedTokens.png'))
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.4, 0.4, 0.4)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    nt.links.new(mp.outputs[0], tn.inputs[0])
    hue = nt.nodes.new('ShaderNodeMix')
    hue.data_type = 'RGBA'
    hue.blend_type = 'MULTIPLY'
    hue.inputs['Factor'].default_value = 1.0
    hue.inputs[7].default_value = (3.2, 2.3, 0.9, 1)
    nt.links.new(tn.outputs['Color'], hue.inputs[6])
    nt.links.new(hue.outputs[2], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.38
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.02))
    pl = bpy.context.active_object
    pl.data.materials.append(pm)
    for c in pl.users_collection:
        c.objects.unlink(pl)
    coll.objects.link(pl)

    def h(x, y):
        return 0.10 * math.sin(x * 0.7 + 1.3) * math.cos(y * 0.5) + 0.06 * math.sin(y * 1.3 + x * 0.4)

    for layer in range(2):
        step = 0.34
        y = 1.0
        while y > -16.0:
            x = -12.0
            while x < 12.0:
                # cull outside the view cone (roughly)
                if abs(x) < 1.6 + (-y) * 1.3:
                    jx = x + random.uniform(-0.12, 0.12) + layer * step * 0.5
                    jy = y + random.uniform(-0.12, 0.12) + layer * step * 0.5
                    o = bpy.data.objects.new('Coin', me)
                    o.location = (jx, jy, h(jx, jy) + 0.03 + layer * 0.045)
                    o.rotation_euler = (random.uniform(-0.32, 0.32), random.uniform(-0.32, 0.32), random.uniform(0, 6.28))
                    coll.objects.link(o)
                x += step * (1.0 if y > -5 else 1.6)
            y -= step * (1.0 if y > -5 else 1.6)
    return coll


# ---------------------------------------------------------------- scene
def setup_render(engine, samples, res=(1600, 900)):
    sc = bpy.context.scene
    if engine == 'cycles':
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type = 'METAL'
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            sc.cycles.device = 'GPU'
        except Exception as e:
            print('cycles gpu setup failed', e)
    else:
        sc.render.engine = 'BLENDER_EEVEE'
        ee = sc.eevee
        ee.taa_render_samples = samples
        for attr, val in (('use_raytracing', True), ('use_shadows', True), ('fast_gi_method', 'GLOBAL_ILLUMINATION')):
            if hasattr(ee, attr):
                try:
                    setattr(ee, attr, val)
                except Exception:
                    pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    if os.environ.get('PREVIEW_VIEW', 'neutral') == 'neutral':   # game uses URP Neutral tonemapping (SceneBuilder)
        sc.view_settings.view_transform = 'Khronos PBR Neutral'
    else:                                                          # PREVIEW_VIEW=agx: the original calibration look
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'


def world(color, strength):
    w = bpy.data.worlds.get('PV_World') or bpy.data.worlds.new('PV_World')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*color, 1)
    bg.inputs['Strength'].default_value = strength
    bpy.context.scene.world = w


def light(name, kind, loc, rot, energy, color, size=1.0, coll=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    if kind == 'SUN':
        ld.angle = math.radians(size)
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def import_tool(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward='-Z', axis_up='Y')
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    # bake any import-time node transform into the mesh so the object sits at identity = FBX root
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    if len(meshes) > 1:
        tool = C.join(meshes, name)
    else:
        tool = meshes[0]
    tool.name = name
    apply_preview_materials(tool)
    for p in tool.data.polygons:
        p.use_smooth = True  # FBX import keeps custom split normals; smooth flag just enables them
    return tool


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(C.MODELS, 'Tools'))
    ap.add_argument('--tools', default=','.join(TOOLS))
    ap.add_argument('--views', default='fp,studio')
    ap.add_argument('--out', default=os.path.join(C.ROOT, 'art', 'reference', 'previews', 'tools'))
    ap.add_argument('--suffix', default='')
    ap.add_argument('--engine', default='eevee')
    ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--muzzle', action='store_true')
    ap.add_argument('--res', default='1600x900')
    ap.add_argument('--pose', action='append', default=[])
    ap.add_argument('--yaw', type=float, default=None)
    a = ap.parse_args(argv)
    res = tuple(int(v) for v in a.res.split('x'))
    if a.yaw is not None:
        STUDIO_YAW['Hands'] = a.yaw
    for p in a.pose:
        t, ps, rs = p.split(':')
        BASE_POS[t] = tuple(float(v) for v in ps.split(','))
        BASE_ROT[t] = tuple(float(v) for v in rs.split(','))
    os.makedirs(a.out, exist_ok=True)
    views = a.views.split(',')

    C.reset()
    sc = bpy.context.scene
    setup_render(a.engine, a.samples, res)
    rig = rig_matrix()

    # cameras
    cam_fp = bpy.data.objects.new('CamFP', bpy.data.cameras.new('CamFP'))
    cam_fp.data.sensor_fit = 'VERTICAL'
    cam_fp.data.angle_y = math.radians(FOV_Y)
    cam_fp.data.clip_start = NEAR
    cam_fp.data.clip_end = 200
    cam_fp.matrix_world = rig @ Euler((math.radians(90), 0, math.radians(180))).to_matrix().to_4x4()
    sc.collection.objects.link(cam_fp)
    cam_st = bpy.data.objects.new('CamStudio', bpy.data.cameras.new('CamStudio'))
    cam_st.data.lens = 70
    cam_st.data.clip_start = 0.01
    sc.collection.objects.link(cam_st)

    fp_coll = bpy.data.collections.new('FPSet')
    sc.collection.children.link(fp_coll)
    st_coll = bpy.data.collections.new('StudioSet')
    sc.collection.children.link(st_coll)
    coins = build_coin_floor() if 'fp' in views else None
    # FP lights: warm tungsten key from above-front, cool-ish bounce, gold up-bounce
    light('Key', 'SUN', (0, 0, 10), (38, 0, 150), 3.2, (1.0, 0.82, 0.62), size=6, coll=fp_coll)
    light('Lamp', 'AREA', (0.6, -0.6, EYE_H + 1.4), (20, 0, 0), 60, (1.0, 0.78, 0.5), size=1.2, coll=fp_coll)
    light('Bounce', 'AREA', (0.3, -0.5, 0.4), (180, 0, 0), 25, (1.0, 0.75, 0.35), size=3, coll=fp_coll)
    light('Rim', 'AREA', (-1.2, -2.0, EYE_H + 0.6), (70, 0, -150), 40, (0.6, 0.75, 1.0), size=1.5, coll=fp_coll)
    muz = None
    if a.muzzle:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012)
        muz = bpy.context.active_object
        mm = bpy.data.materials.new('PV_Muzzle')
        mm.use_nodes = True
        mm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0, 1, 1, 1)
        mm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 20
        muz.data.materials.append(mm)
        muz.matrix_world = rig @ Matrix.Translation(S @ Vector(MUZZLE))
        for c in muz.users_collection:
            c.objects.unlink(muz)
        fp_coll.objects.link(muz)
    # Studio set: gray sweep + 3 point lights
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    fm = bpy.data.materials.new('PV_Studio')
    fm.use_nodes = True
    fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.21, 0.21, 0.21, 1)
    fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    floor.data.materials.append(fm)
    for c in floor.users_collection:
        c.objects.unlink(floor)
    st_coll.objects.link(floor)
    st_key = light('SKey', 'AREA', (0, 0, 0), (0, 0, 0), 120, (1.0, 0.94, 0.86), size=1.4, coll=st_coll)
    st_fill = light('SFill', 'AREA', (0, 0, 0), (0, 0, 0), 45, (0.85, 0.9, 1.0), size=2.0, coll=st_coll)
    st_rim = light('SRim', 'AREA', (0, 0, 0), (0, 0, 0), 90, (1.0, 0.95, 0.9), size=1.0, coll=st_coll)

    def track(o, target):
        d = (Vector(target) - o.location)
        o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

    for name in a.tools.split(','):
        path = os.path.join(a.src, name + '.fbx')
        if not os.path.exists(path):
            print('!! missing', path)
            continue
        tool = import_tool(path, name)
        print(f'PREVIEW {name}: {tri_count(tool)} tris, dims {tuple(round(v, 3) for v in tool.dimensions)}')
        local = unity_to_blender(BASE_POS[name], BASE_ROT[name])
        if 'fp' in views:
            fp_coll.hide_render = False
            st_coll.hide_render = True
            if coins:
                coins.hide_render = False
            tool.matrix_world = rig @ local
            sc.camera = cam_fp
            world((0.055, 0.045, 0.04), 1.0)
            sc.render.resolution_x, sc.render.resolution_y = res
            sc.render.film_transparent = False
            sc.render.filepath = os.path.join(a.out, f'{name}_fp{a.suffix}.png')
            bpy.ops.render.render(write_still=True)
        if 'studio' in views:
            fp_coll.hide_render = True
            st_coll.hide_render = False
            if coins:
                coins.hide_render = True
            tool.matrix_world = Matrix.Identity(4)
            bpy.context.view_layer.update()
            me = tool.data
            allv = [v.co for v in me.vertices]
            lo_all = Vector((min(p.x for p in allv), min(p.y for p in allv), min(p.z for p in allv)))
            if name == 'Hands':
                # frame the glove, not the whole forearm; look from roughly where the player's eye is
                mi = {i for i, ms in enumerate(tool.material_slots) if ms.material and 'Oxblood' in ms.material.name}
                gv = {vi for p in me.polygons if p.material_index in mi for vi in p.vertices}
                g = [me.vertices[i].co for i in gv]
                cen = sum(g, Vector()) / max(1, len(g))
                pts = [c for c in allv if (c - cen).length < 0.13]
                eye = K.cam_to_local('Hands', (0, 0, 0)) - cen
                d = (Matrix.Rotation(math.radians(STUDIO_YAW.get(name, 28)), 3, 'Z') @ eye.normalized())
                d = (d + Vector((0, 0, 0.25))).normalized()
            else:
                pts = allv
                d = Vector(STUDIO_DIR.get(name, (1.0, -0.85, 0.62))).normalized()
            lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            ctr = (lo + hi) * 0.5
            rad = (hi - lo).length * 0.5
            floor.location = (ctr.x, ctr.y, lo_all.z - 0.002)
            dist = rad / math.tan(math.radians(12.5)) * 1.02
            cam_st.location = ctr + d * dist
            track(cam_st, ctr)
            st_key.location = ctr + Vector((1.2, -1.0, 1.6)) * rad * 3
            track(st_key, ctr)
            st_fill.location = ctr + Vector((-1.6, -0.8, 0.5)) * rad * 3
            track(st_fill, ctr)
            st_rim.location = ctr + Vector((-0.4, 1.6, 1.2)) * rad * 3
            track(st_rim, ctr)
            for l, e in ((st_key, 175), (st_fill, 70), (st_rim, 150)):
                l.data.energy = e * (rad / 0.35) ** 2
                l.data.size = rad * 2.0
            sc.camera = cam_st
            world((0.36, 0.36, 0.37), 0.55)
            sc.render.resolution_x, sc.render.resolution_y = 1200, 900
            sc.render.filepath = os.path.join(a.out, f'{name}_studio{a.suffix}.png')
            bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(tool)


if __name__ == '__main__':
    main()
