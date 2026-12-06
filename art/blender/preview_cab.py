"""Preview assembler for the Coin-Pusher Colossus structure kit (Cab_*).

Imports the exported Env/Cab_*.fbx modules, places them with the docs/LEVEL_SPEC.md transforms
(Unity coordinates + yaw, converted exactly like SceneBuilder/Unity would), rebuilds the palette
materials the way OBT/Prop shades them (tint x texture x vertex AO, crisp vs grime), drops in a
gold heightfield per shelf as the token sea, lights the interior warm and the hall outside
violet/teal, and renders eye-height views (76 deg vertical FOV, 1600x900) to
art/reference/previews/cab/*.png.

Run: blender -b --factory-startup -P art/blender/preview_cab.py [-- view ...] [res=WxH] [samples=N]"""
import bpy, bmesh, os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from mathutils import Vector

OUT = os.path.join(C.ROOT, 'art', 'reference', 'previews', 'cab')
TEX = os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = (1600, 900)
SAMPLES = 48
for a in list(ARGS):
    if a.startswith('res='):
        w, h = a[4:].split('x')
        RES = (int(w), int(h))
        ARGS.remove(a)
    elif a.startswith('samples='):
        SAMPLES = int(a[8:])
        ARGS.remove(a)

# ---------------------------------------------------------------- LEVEL_SPEC mirror (Unity coordinates)
SHELF_Z = [-32, -22, -12, -2, 8, 18, 32]
LANE_X = [-14.5, 28.5, -28.5, 28.5, -28.5, 28.5]
PUSH_X = [-20, -12, -4, 4, 12, 20]
PINS = [(1, x, -17.5) for x in (-20, -10, 0, 10, 20)] + [(1, x, -14.5) for x in (-15, -5, 5, 15)] + [(3, x, 3.0) for x in (-18, -6, 6, 18)]
BUMPERS = [(4, -10, 13), (4, 10, 13), (4, 0, 14.5), (4, -18, 15.5), (4, 18, 15.5)]
SPINNERS = [(2, -12, -7), (2, 0, -5), (2, 12, -7)]


def level_y(l):
    return -4.5 * (l + 1)


def top_y(l):
    return 0.0 if l == 0 else level_y(l - 1)


def ub(p):
    """Unity world position -> Blender world position."""
    return Vector((-p[0], -p[2], p[1]))


# ---------------------------------------------------------------- materials (mirror of OBT/Prop)
def build_material(name):
    base = name.split('.')[0]
    key = 'PV_' + base
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N.get('Principled BSDF')
    entry = C.PALETTE.get(base)
    if base == 'Glass':
        # OBT/Glass: very light tint (alpha 0.08) + fresnel rim
        bsdf.inputs['Base Color'].default_value = (0.76, 0.86, 0.88, 1)
        bsdf.inputs['Roughness'].default_value = 0.04
        bsdf.inputs['Alpha'].default_value = 0.07
        bsdf.inputs['Specular IOR Level'].default_value = 0.35
        m.surface_render_method = 'BLENDED'
        m.use_backface_culling = True
        return m
    if entry is None:
        entry = ('#808080', 0.0, 0.3, 0.0, 'none')
    hx, metal, smooth, em = entry[0], entry[1], entry[2], entry[3]
    extra = entry[5] if len(entry) > 5 and entry[5] else {}
    tint = C.srgb(hx)
    crisp = bool(extra.get('crisp'))
    grime = 1.0 if (em > 0 or crisp) else (0.88 if extra.get('tex') else 0.80)
    tex = extra.get('tex')
    mode = int(extra.get('mode', 1)) if tex else 0
    tile = float(extra.get('tile', 0.3))
    col_out = None
    if tex and os.path.exists(os.path.join(TEX, tex)):
        img = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        if mode == 1:
            t = N.new('ShaderNodeTexImage')
            t.image = img
            t.interpolation = 'Cubic'
            uvn = N.new('ShaderNodeUVMap')
            L.new(uvn.outputs['UV'], t.inputs['Vector'])
            col_out = t.outputs['Color']
        else:
            geo = N.new('ShaderNodeNewGeometry')
            sep = N.new('ShaderNodeSeparateXYZ')
            L.new(geo.outputs['Position'], sep.inputs['Vector'])

            def neg(sock):
                mm = N.new('ShaderNodeMath')
                mm.operation = 'MULTIPLY'
                mm.inputs[1].default_value = -1.0
                L.new(sock, mm.inputs[0])
                return mm.outputs[0]
            Xu, Yu, Zu = neg(sep.outputs['X']), sep.outputs['Z'], neg(sep.outputs['Y'])

            def sample(a, b):
                cmb = N.new('ShaderNodeCombineXYZ')
                L.new(a, cmb.inputs['X'])
                L.new(b, cmb.inputs['Y'])
                sc = N.new('ShaderNodeVectorMath')
                sc.operation = 'SCALE'
                sc.inputs['Scale'].default_value = tile
                L.new(cmb.outputs['Vector'], sc.inputs[0])
                t = N.new('ShaderNodeTexImage')
                t.image = img
                L.new(sc.outputs['Vector'], t.inputs['Vector'])
                return t.outputs['Color']
            cx, cy, cz = sample(Zu, Yu), sample(Xu, Zu), sample(Xu, Yu)
            nsep = N.new('ShaderNodeSeparateXYZ')
            L.new(geo.outputs['Normal'], nsep.inputs['Vector'])

            def wpow(sock):
                a = N.new('ShaderNodeMath')
                a.operation = 'ABSOLUTE'
                L.new(sock, a.inputs[0])
                p = N.new('ShaderNodeMath')
                p.operation = 'POWER'
                p.inputs[1].default_value = 5.0
                L.new(a.outputs[0], p.inputs[0])
                return p.outputs[0]
            wx, wy, wz = wpow(nsep.outputs['X']), wpow(nsep.outputs['Z']), wpow(nsep.outputs['Y'])
            s1 = N.new('ShaderNodeMath'); s1.operation = 'ADD'
            L.new(wx, s1.inputs[0]); L.new(wy, s1.inputs[1])
            s2 = N.new('ShaderNodeMath'); s2.operation = 'ADD'
            L.new(s1.outputs[0], s2.inputs[0]); L.new(wz, s2.inputs[1])
            acc = None
            for c, w in ((cx, wx), (cy, wy), (cz, wz)):
                d = N.new('ShaderNodeMath'); d.operation = 'DIVIDE'
                L.new(w, d.inputs[0]); L.new(s2.outputs[0], d.inputs[1])
                sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'
                L.new(c, sc.inputs[0]); L.new(d.outputs[0], sc.inputs['Scale'])
                if acc is None:
                    acc = sc.outputs['Vector']
                else:
                    ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'
                    L.new(acc, ad.inputs[0]); L.new(sc.outputs['Vector'], ad.inputs[1])
                    acc = ad.outputs['Vector']
            col_out = acc
    elif tex:
        print('[preview] missing texture', tex)
    mul = N.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    mul.inputs[6].default_value = tuple(c * grime for c in tint[:3]) + (1.0,)
    if col_out is not None:
        L.new(col_out, mul.inputs[7])
    else:
        mul.inputs[7].default_value = (1, 1, 1, 1)
    va = N.new('ShaderNodeVertexColor')
    va.layer_name = 'Col'
    vsep = N.new('ShaderNodeSeparateColor')
    L.new(va.outputs['Color'], vsep.inputs['Color'])
    aom = N.new('ShaderNodeMapRange')
    aom.inputs['To Min'].default_value = 0.5 if em <= 0 else 1.0
    aom.inputs['To Max'].default_value = 1.0
    L.new(vsep.outputs['Red'], aom.inputs['Value'])
    mul2 = N.new('ShaderNodeVectorMath'); mul2.operation = 'SCALE'
    L.new(mul.outputs[2], mul2.inputs[0]); L.new(aom.outputs['Result'], mul2.inputs['Scale'])
    L.new(mul2.outputs['Vector'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = max(0.04, 1.0 - smooth)
    if em > 0:
        em2 = N.new('ShaderNodeMix')
        em2.data_type = 'RGBA'
        em2.blend_type = 'MULTIPLY'
        em2.inputs['Factor'].default_value = 1.0
        L.new(mul.outputs[2], em2.inputs[6])
        em2.inputs[7].default_value = tuple(tint[:3]) + (1.0,) if col_out is not None else (1, 1, 1, 1)
        L.new(em2.outputs[2], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = em * 1.6
    return m


# ---------------------------------------------------------------- library + placement
LIB, COLL = {}, {}


def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
        COLL[name] = c
    return COLL[name]


def load(rel):
    if rel in LIB:
        return LIB[rel]
    path = os.path.join(C.MODELS, rel + '.fbx')
    if not os.path.exists(path):
        print('[preview] missing', rel)
        LIB[rel] = None
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, colors_type='LINEAR')
    new = [o for o in bpy.data.objects if o not in before]
    datas = []
    for o in new:
        if o.type != 'MESH':
            continue
        me = o.data.copy()
        me.transform(o.matrix_world)
        for i, sl in enumerate(me.materials):
            if sl:
                me.materials[i] = build_material(sl.name)
        datas.append(me)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    LIB[rel] = datas
    return datas


def put(rel, upos, yaw=0.0, group='Env', shadows=True):
    datas = load(rel)
    if not datas:
        return []
    obs = []
    for me in datas:
        ob = bpy.data.objects.new(rel.split('/')[-1], me)
        ob.location = ub(upos)
        ob.rotation_euler = (0, 0, math.radians(-yaw))
        ob.visible_shadow = shadows
        coll(group).objects.link(ob)
        obs.append(ob)
    return obs


def pusher_front(l, phase):
    return SHELF_Z[l] + 0.6 + 2.6 * (0.5 - 0.5 * math.cos(2 * math.pi * phase))


def build_layout():
    for l in range(6):
        y = level_y(l)
        z0, z1 = SHELF_Z[l], SHELF_Z[l + 1]
        # deck tiles
        for i in range(32):
            for j in range(int((z1 - z0) / 2)):
                put(f'Env/Cab_Deck{l}', (-31 + 2 * i, y, z0 + 1 + 2 * j), 0, group='Deck', shadows=False)
        # riser l at its back
        for X in range(-28, 29, 8):
            put('Env/Cab_RiserBay' if abs(X) < 24 else 'Env/Cab_RiserSolid', (X, y, z0), 0, group='Riser')
        # pushers (half extended, phase varies per bay like the stroke formula)
        for k, X in enumerate(PUSH_X):
            if l == 0 and X == -12:
                continue
            put('Env/Cab_Pusher', (X, y, pusher_front(l, 0.25 + 0.37 * l + 0.11 * k)), 0, group='Pusher')
        put('Env/Cab_Ramp', (LANE_X[l], top_y(l), z0), -90, group='Ramp')
    for zc in range(-28, 29, 8):
        put('Env/Cab_GlassBay', (32, -27, zc), -90, group='Glass', shadows=False)
        put('Env/Cab_GlassBay', (-32, -27, zc), 90, group='Glass', shadows=False)
        put('Env/Cab_GlassBay', (zc, -27, 32), 180, group='Glass', shadows=False)
    for X in (-28, -20, 20, 28):
        put('Env/Cab_BackPanel', (X, 0, -32), 0, group='Back')
    for X in range(-14, 15, 4):
        put('Env/Cab_BackHeader', (X, 8.5, -32), 0, group='Back')
    for X in range(-28, 29, 8):
        for Z in range(-28, 29, 8):
            put('Env/Cab_TopPanel', (X, 14, Z), 0, group='Top', shadows=False)
    for l, x, z in PINS:
        put('Env/Cab_Pin', (x, level_y(l), z), 0, group='Props')
    for l, x, z in BUMPERS:
        put('Env/Cab_Bumper', (x, level_y(l), z), 0, group='Props')
    for l, x, z in SPINNERS:
        put('Env/Cab_Spinner', (x, level_y(l), z), 20 * x, group='Props')
    put('Env/Cab_Backdrop', (0, 0, 0), 0, group='Backdrop', shadows=False)
    # stand-in service deck floor + side walls (CabH_ hero kit is built elsewhere)
    deck_mat = build_material('Cab_Tread')
    for nm, x0, x1, z0, z1, y0, y1 in (('SvcFloor', -16, 16, -48, -32, -0.3, 0.0),):
        me = bpy.data.meshes.new(nm)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(nm, me)
        ob.scale = ((x1 - x0), (z1 - z0), (y1 - y0))
        ob.location = ub(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        me.materials.append(deck_mat)
        coll('Svc').objects.link(ob)


# ---------------------------------------------------------------- token sea stand-in
def gold_material():
    m = bpy.data.materials.new('PV_TokenSea')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.42
    b.inputs['Specular Tint'].default_value = (0.8, 0.45, 0.08, 1)
    tc = N.new('ShaderNodeTexCoord')
    vor = N.new('ShaderNodeTexVoronoi')   # smooth coin-sized domes (the shadowed under-layer of the pile)
    vor.feature = 'F1'
    vor.inputs['Scale'].default_value = 4.5
    L.new(tc.outputs['Object'], vor.inputs['Vector'])
    vor2 = N.new('ShaderNodeTexVoronoi')
    vor2.inputs['Scale'].default_value = 2.3
    L.new(tc.outputs['Object'], vor2.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.3, 0.13, 0.02, 1)
    ramp.color_ramp.elements[1].color = (0.58, 0.3, 0.045, 1)
    L.new(vor2.outputs['Distance'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.5
    bump.inputs['Distance'].default_value = 0.04
    L.new(vor.outputs['Distance'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


TOKEN_GN = None


def token_material():
    m = bpy.data.materials.get('PV_Token')
    if m:
        return m
    m = bpy.data.materials.new('PV_Token')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.8, 0.42, 0.045, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.38
    b.inputs['Specular Tint'].default_value = (0.95, 0.6, 0.12, 1)   # gold F82 edge tint: no white grazing sheen
    return m


def scatter_tokens(ob):
    """Geometry-nodes scatter of 44 cm token discs over a sea surface (preview only)."""
    global TOKEN_GN
    if TOKEN_GN is None:
        ng = bpy.data.node_groups.new('TokenScatter', 'GeometryNodeTree')
        ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        N, L = ng.nodes, ng.links
        gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
        dist = N.new('GeometryNodeDistributePointsOnFaces')
        dist.distribute_method = 'POISSON'
        dist.inputs['Distance Min'].default_value = 0.3
        dist.inputs['Density Max'].default_value = 14.0
        cylm = N.new('GeometryNodeMeshCylinder')
        cylm.inputs['Vertices'].default_value = 24
        cylm.inputs['Radius'].default_value = 0.22
        cylm.inputs['Depth'].default_value = 0.065
        setm = N.new('GeometryNodeSetMaterial')
        setm.inputs['Material'].default_value = token_material()
        L.new(cylm.outputs['Mesh'], setm.inputs['Geometry'])
        rnd = N.new('FunctionNodeRandomValue')
        rnd.data_type = 'FLOAT_VECTOR'
        rnd.inputs['Min'].default_value = (-0.32, -0.32, 0.0)
        rnd.inputs['Max'].default_value = (0.32, 0.32, 6.28)
        inst = N.new('GeometryNodeInstanceOnPoints')
        L.new(gi.outputs[0], dist.inputs['Mesh'])
        L.new(dist.outputs['Points'], inst.inputs['Points'])
        L.new(setm.outputs['Geometry'], inst.inputs['Instance'])
        L.new(rnd.outputs['Value'], inst.inputs['Rotation'])
        join = N.new('GeometryNodeJoinGeometry')
        L.new(gi.outputs[0], join.inputs[0])
        L.new(inst.outputs['Instances'], join.inputs[0])
        L.new(join.outputs[0], go.inputs[0])
        TOKEN_GN = ng
    md = ob.modifiers.new('Tokens', 'NODES')
    md.node_group = TOKEN_GN


def token_sea(fill=1.0):
    """Gold heightfield on every shelf: low near the pusher slots (pushers show), heaped mid-shelf,
    draining toward the front ledge so the chrome lip stays visible. fill scales the depth."""
    random.seed(4)
    m = gold_material()
    for l in range(6):
        y = level_y(l)
        z0, z1 = SHELF_Z[l], SHELF_Z[l + 1]
        bm = bmesh.new()
        nx, nz = 128, int((z1 - z0) / 0.5)
        V = {}
        for i in range(nx + 1):
            for j in range(nz + 1):
                x = -31.95 + 63.9 * i / nx
                z = z0 + 2.6 + (z1 - z0 - 2.6 - 0.05) * j / nz
                t = (z - z0) / (z1 - z0)
                front = min(1.0, (z1 - z) / 1.6)
                h = (0.35 + 0.9 * math.sin(math.pi * min(1.0, t * 1.1)) ** 0.8) * fill
                h = h * (0.25 + 0.75 * front ** 0.6) + 0.16 * math.sin(x * 0.9 + l) * math.cos(z * 0.7) + 0.07 * math.sin(x * 2.3 + z * 1.7)
                h = max(0.04, h)
                V[i, j] = bm.verts.new(ub((x, y + h, z)))
        for i in range(nx):
            for j in range(nz):
                bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f'Sea{l}')
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        if me.polygons[0].normal.z < 0:
            me.flip_normals()
        me.materials.append(m)
        ob = bpy.data.objects.new(f'Sea{l}', me)
        coll('Tokens').objects.link(ob)
        scatter_tokens(ob)


# ---------------------------------------------------------------- lights
def area(name, upos, utarget, col, watts, size, size_y=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.color = col
    ld.energy = watts
    if size_y:
        ld.shape = 'RECTANGLE'
        ld.size, ld.size_y = size, size_y
    else:
        ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = ub(upos)
    ob.rotation_euler = (ub(utarget) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    coll('Lights').objects.link(ob)
    return ob


def point(name, upos, col, watts, radius=0.3):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.color = col
    ld.energy = watts
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = ub(upos)
    coll('Lights').objects.link(ob)
    return ob


def lights():
    warm = (1.0, 0.80, 0.56)
    # warm key from the ceiling light bars (one soft area per 8 m top panel row)
    for Z in range(-28, 29, 8):
        area(f'Ceil{Z}', (0, 13.4, Z), (0, -30, Z), warm, 4200, 60, 6)
    # warm amber fill per shelf, low over the token sea
    for l in range(6):
        zc = (SHELF_Z[l] + SHELF_Z[l + 1]) / 2
        for X in (-18, 0, 18):
            point(f'Fill{l}{X}', (X, level_y(l) + 5.0, zc), (1.0, 0.70, 0.42), 450, 1.5)
    # exterior hall light: violet from the left (-X), teal from the right (+X), magenta front
    area('HallViolet', (-70, 10, 0), (0, -8, 0), (0.62, 0.36, 1.0), 26000, 50, 70)
    area('HallTeal', (70, 10, 0), (0, -8, 0), (0.28, 0.85, 0.95), 20000, 50, 70)
    area('HallFront', (0, 6, 75), (0, -10, 0), (0.95, 0.40, 0.85), 14000, 70, 40)


def world_and_render():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.10, 0.07, 0.16, 1)
    bg.inputs['Strength'].default_value = 1.0
    sc.world = w
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = SAMPLES
    sc.eevee.use_shadows = True
    try:
        sc.eevee.shadow_pool_size = '1024'
    except Exception:
        pass
    try:
        sc.eevee.use_raytracing = True
        sc.eevee.ray_tracing_method = 'SCREEN'
        sc.eevee.ray_tracing_options.resolution_scale = '2'
    except Exception as e:
        print('[preview] raytracing setup:', e)
    vt = [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items]
    for cand in ('AgX', 'Filmic'):
        if cand in vt:
            sc.view_settings.view_transform = cand
            break
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX' in sc.view_settings.view_transform else 'None'
    except Exception:
        pass
    sc.view_settings.exposure = -0.35
    # reflection capture inside the cabinet (stands in for a baked Unity reflection probe)
    try:
        pd = bpy.data.lightprobes.new('Refl', 'SPHERE')
        pd.influence_distance = 70
        po = bpy.data.objects.new('Refl', pd)
        po.location = ub((0, -6, 0))
        coll('Lights').objects.link(po)
    except Exception as e:
        print('[preview] probe skipped:', e)
    _bloom(sc)


def _bloom(sc):
    try:
        ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
        sc.compositing_node_group = ng
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers')
        gl = ng.nodes.new('CompositorNodeGlare')
        out = ng.nodes.new('NodeGroupOutput')
        for nm, val in (('Type', 'Bloom'), ('Quality', 'Medium'), ('Threshold', 1.1), ('Strength', 0.4), ('Size', 0.6)):
            if nm in gl.inputs:
                try:
                    gl.inputs[nm].default_value = val
                except Exception:
                    pass
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], out.inputs[0])
    except Exception as e:
        print('[preview] bloom setup skipped:', e)


def camera(name, upos, target, fov=76.0):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = 'VERTICAL'
    cd.angle_y = math.radians(fov)
    cd.clip_start = 0.1
    cd.clip_end = 600
    ob = bpy.data.objects.new(name, cd)
    ob.location = ub(upos)
    ob.rotation_euler = (ub(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- kit lineup (studio, far from the machine)
KX = 600.0


def build_kit():
    y = 0.0
    # walls row (z = 0)
    put('Env/Cab_RiserBay', (KX, y, 0), 0, group='Kit')
    put('Env/Cab_Pusher', (KX, y, 1.9), 0, group='Kit')
    put('Env/Cab_RiserSolid', (KX + 8.0, y, 0), 0, group='Kit')
    put('Env/Cab_BackHeader', (KX + 14.5, y, 0), 0, group='Kit')
    put('Env/Cab_BackPanel', (KX + 21.0, y, 0), 0, group='Kit')
    put('Env/Cab_GlassBay', (KX + 29.5, y - 18.0, 0), 0, group='Kit')
    # props row
    for l in range(6):
        put(f'Env/Cab_Deck{l}', (KX + 40 + 2 * l, y, 3.0), 0, group='Kit')
        put(f'Env/Cab_Deck{l}', (KX + 40 + 2 * l, y, 5.0), 0, group='Kit')
    put('Env/Cab_Spinner', (KX + 42, y + 0.01, 9.0), 25, group='Kit')
    put('Env/Cab_Bumper', (KX + 46.5, y, 9.0), 0, group='Kit')
    put('Env/Cab_Pin', (KX + 50.5, y, 9.0), 0, group='Kit')
    put('Env/Cab_Ramp', (KX + 55.0, y + 4.5, 1.5), -90, group='Kit')
    me = bpy.data.meshes.new('KitFloor')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=120)
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new('KitGrey')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.16, 0.17, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
    me.materials.append(m)
    ob = bpy.data.objects.new('KitFloor', me)
    ob.location = ub((KX + 30, -0.31, 0))
    coll('Kit').objects.link(ob)
    for cx in (KX + 10, KX + 48):
        area(f'KitKey{cx}', (cx - 6, 14, 22), (cx, 1, 0), (1.0, 0.93, 0.84), 9000, 24)
        area(f'KitRim{cx}', (cx + 14, 9, -10), (cx, 1, 0), (0.6, 0.8, 1.0), 4000, 16)
        area(f'KitFill{cx}', (cx - 20, 5, 10), (cx, 1, 0), (0.9, 0.8, 1.0), 2500, 20)


# ---------------------------------------------------------------- views: (eye, target, fov)
VIEWS = {
    'overview':     ((5.0, 1.62, -32.6), (0.0, -14.0, 8.0), 76),
    'riser_face':   ((-7.0, -9.0 + 2.4, -15.0), (-4.5, -7.4, -22.0), 76),
    'pusher_close': ((6.5, -13.5 + 2.3, -7.0), (3.5, -13.0, -12.0), 76),
    'ramp':         ((22.5, -9.0 + 2.4, -10.0), (28.5, -6.4, -20.0), 76),
    'side_glass':   ((20.0, -13.5 + 2.4, -5.0), (32.0, -8.0, 2.0), 76),
    'ceiling':      ((2.0, -4.5 + 2.4, -27.0), (0.0, 14.0, -12.0), 76),
    'back_wall':    ((12.0, -13.5 + 2.6, -6.0), (8.0, 2.0, -32.0), 76),
    'bumpers':      ((-3.0, -22.5 + 2.2, 23.0), (0.0, -21.8, 13.0), 76),
    'downhill':     ((-3.0, -9.0 + 2.6, -20.5), (0.0, -24.0, 24.0), 76),
    'kit_riser':    ((KX + 4.5, 3.2, 11.0), (KX + 4.0, 2.0, 0.0), 55),
    'kit_back':     ((KX + 21.5, 7.0, 17.0), (KX + 21.5, 6.5, 0.0), 55),
    'kit_props':    ((KX + 47.5, 4.2, 18.5), (KX + 47.5, 1.6, 5.0), 55),
    'kit_ramp':     ((KX + 50.0, 3.5, 10.0), (KX + 58.0, 0.5, 1.5), 55),
}


def render(view):
    pos, tgt, fov = VIEWS[view]
    cam = camera('Cam_' + view, pos, tgt, fov)
    bpy.context.scene.camera = cam
    os.makedirs(OUT, exist_ok=True)
    bpy.context.scene.render.filepath = os.path.join(OUT, view + '.png')
    bpy.ops.render.render(write_still=True)
    print('[preview] wrote', bpy.context.scene.render.filepath)


def main():
    C.reset()
    world_and_render()
    views = [a for a in ARGS if a in VIEWS] or list(VIEWS)
    if any(not v.startswith('kit') for v in views):
        build_layout()
        token_sea(0.0 if 'empty' in ARGS else 1.0)
        lights()
    if any(v.startswith('kit') for v in views):
        build_kit()
    for v in views:
        render(v)


main()
