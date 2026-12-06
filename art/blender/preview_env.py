"""Preview assembler for the vault environment kit.

Imports the exported Env/*.fbx modules (plus lobby machines for context), places them with the
same transforms SceneBuilder.cs uses, rebuilds palette materials with the same world-space
triplanar mapping as OBT/Prop, mirrors the Unity lights, drops a gold heightfield in for the
token pile and renders eye-height views to art/reference/previews/env/*.png.

Run: blender -b --factory-startup -P art/blender/preview_env.py [-- view_name ...]"""
import bpy, os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from mathutils import Vector, Euler, Matrix

OUT = os.path.join(C.ROOT, 'art', 'reference', 'previews', 'env')
TEX = os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = (1600, 900)
for a in list(ARGS):
    if a.startswith('res='):
        w, h = a[4:].split('x')
        RES = (int(w), int(h))
        ARGS.remove(a)

# ---------------------------------------------------------------- VaultLayout mirror
HALF, DROP = 32.0, 4.5
LEVEL_HALF = [32, 28, 24, 20, 16, 12]
LOBBY_BACK, LOBBY_FRONT, LOBBY_HX, LOBBY_CEIL = -48.0, -32.0, 16.0, 8.5


def level_y(l):
    return -(l + 1) * DROP


def stair_transform(level):
    h = LEVEL_HALF[level]
    y = 0.0 if level == 0 else level_y(level - 1)
    k = level % 4
    if k == 0:
        return (-15.0 if level == 0 else -(h - 1.5), y, -h + 1.25), 0.0
    if k == 1:
        return (h - 1.25, y, -(h - 1.5)), -90.0
    if k == 2:
        return (h - 1.5, y, h - 1.25), 180.0
    return (-(h - 1.25), y, h - 1.5), 90.0


def ub(p):
    """Unity world position -> Blender world position."""
    return Vector((-p[0], -p[2], p[1]))


def udir(pitch, yaw):
    """Forward vector of a Unity Euler(pitch, yaw, 0) in Blender coordinates."""
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    f = (cp * sy, -sp, cp * cy)
    return Vector((-f[0], -f[2], f[1]))


# ---------------------------------------------------------------- materials
def _lin(hx):
    return C.srgb(hx)


def _img(path):
    return bpy.data.images.load(path, check_existing=True)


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
    if base == 'Glass' or entry is None and 'Glass' in base:
        bsdf.inputs['Base Color'].default_value = (0.7, 0.85, 0.9, 1)
        bsdf.inputs['Roughness'].default_value = 0.05
        bsdf.inputs['Transmission Weight'].default_value = 0.9
        bsdf.inputs['Alpha'].default_value = 0.25
        m.surface_render_method = 'BLENDED'
        return m
    if entry is None:
        entry = ('#808080', 0.0, 0.3, 0.0, 'none')
    hx, metal, smooth, em = entry[0], entry[1], entry[2], entry[3]
    extra = entry[5] if len(entry) > 5 and entry[5] else {}
    tint = _lin(hx)
    crisp = bool(extra.get('crisp')) or base.startswith(('Poster', 'Env_Poster', 'Marquee', 'CRT', 'Mach_Marq', 'Mach_Kiosk'))
    grime = 1.0 if (em > 0 or crisp) else (0.88 if extra.get('tex') else 0.80)
    col_out = None
    tex = extra.get('tex')
    mode = int(extra.get('mode', 1)) if tex else 0
    # legacy hard-coded texture bindings from SceneBuilder
    legacy = {'Poster_Art': ('ArcadePoster.png', 1), 'Poster_Space': ('PosterStarBlaster.png', 1),
              'Marquee_Exchange': ('MarqueeExchange.png', 1), 'Carpet_80s': ('ArcadeCarpet.png', 1),
              'CRT_Game': ('ArcadeScreen.png', 1), 'CRT_Shooter': ('ArcadeScreen2.png', 1), 'Cab_SideArt': ('CabinetArt.png', 1),
              'Palace_Indigo': ('WallBrick.png', 2), 'Vault_Brick': ('WallBrick.png', 2), 'Wood_Panel': ('WoodPanel.png', 2)}
    tile = float(extra.get('tile', 0.3))
    if not tex and base in legacy:
        tex, mode = legacy[base]
        tile = 0.28 if 'Brick' in tex else 0.44
    if tex and os.path.exists(os.path.join(TEX, tex)):
        img = _img(os.path.join(TEX, tex))
        if mode == 1:
            t = N.new('ShaderNodeTexImage')
            t.image = img
            uvn = N.new('ShaderNodeUVMap')
            L.new(uvn.outputs['UV'], t.inputs['Vector'])
            col_out = t.outputs['Color']
        else:
            geo = N.new('ShaderNodeNewGeometry')
            sep = N.new('ShaderNodeSeparateXYZ')
            L.new(geo.outputs['Position'], sep.inputs['Vector'])
            # Unity world = (-x, z, -y)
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
    # tint * texture * grime * vertex AO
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
    aom.inputs['To Min'].default_value = 0.42 if em <= 0 else 1.0
    aom.inputs['To Max'].default_value = 1.0
    L.new(vsep.outputs['Red'], aom.inputs['Value'])
    mul2 = N.new('ShaderNodeVectorMath'); mul2.operation = 'SCALE'
    L.new(mul.outputs[2], mul2.inputs[0]); L.new(aom.outputs['Result'], mul2.inputs['Scale'])
    L.new(mul2.outputs['Vector'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = max(0.05, 1.0 - smooth)
    if em > 0 and col_out is not None:
        # Prop.shader: emit = (tex * tint) * _Emission, and SceneBuilder sets _Emission = tint * strength
        em2 = N.new('ShaderNodeMix')
        em2.data_type = 'RGBA'
        em2.blend_type = 'MULTIPLY'
        em2.inputs['Factor'].default_value = 1.0
        L.new(mul.outputs[2], em2.inputs[6])
        em2.inputs[7].default_value = tuple(tint[:3]) + (1.0,)
        L.new(em2.outputs[2], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = em * 1.6
    elif em > 0:
        L.new(mul.outputs[2], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = em * 1.6
    return m


# ---------------------------------------------------------------- library + placement
LIB = {}
COLL = {}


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
    meshes = [o for o in new if o.type == 'MESH']
    datas = []
    for o in meshes:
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


def put(rel, upos, yaw=0.0, group='Env', shadows=False):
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


# ---------------------------------------------------------------- scene assembly (SceneBuilder.BuildVaultAndLighting)
def build_scene(machines=True):
    H = HALF
    for i in range(8):
        c = -28.0 + i * 8.0
        put('Env/WallBay', (c, 0, H), 180)
        put('Env/WallBay', (H, 0, c), -90)
        put('Env/WallBay', (-H, 0, c), 90)
        if abs(c) > 16:
            put('Env/WallBay', (c, 0, -H), 0)
    for i in range(8):
        put('Env/Header', (-14.0 + i * 4.0, 0, -H), 0)
    tc = H - 1.75
    for k, p in enumerate([(-tc, 0, -tc), (tc, 0, -tc), (tc, 0, tc), (-tc, 0, tc)]):
        put('Env/CornerTower', p, k * 90.0)
    put('Env/MegaMarquee', (0, 8.1, H - 0.55), 180)
    put('Env/GrandDome', (0, 14.0, 0), 0)
    put('Env/ClawGantry', (0, 14.5, 4.5 + GANTRY_Z), 0, group='Gantry')
    for l in range(6):
        h = LEVEL_HALF[l]
        y = level_y(l)
        n = int(round(h))
        for i in range(n):
            c = -h + 1.0 + i * 2.0
            r = f'Env/Riser{l}'
            if not (l == 5 and abs(c) < 3.6):
                put(r, (c, y, h), 180)
            put(r, (c, y, -h), 0)
            put(r, (h, y, c), -90)
            put(r, (-h, y, c), 90)
        inner = LEVEL_HALF[l + 1] if l + 1 < 6 else 0.0
        for x in range(n):
            for z in range(n):
                px, pz = -h + 1.0 + x * 2.0, -h + 1.0 + z * 2.0
                if max(abs(px), abs(pz)) < inner:
                    continue
                put(f'Env/Floor{l}', (px, y, pz), 0)
        sp, syaw = stair_transform(l)
        put('Env/Stair', sp, syaw)
        if machines:
            for side in range(4):
                p, yaw = wall_chute(l, side)
                put('Machines/WallChute', p, yaw, group='Machines', shadows=True)
            hh = h - 2.0
            put('Machines/CargoLift', (-hh, y, -hh + 5.5), 45, group='Machines', shadows=True)
    b5 = level_y(5)
    put('Env/Medallion', (0, b5 + 0.02, 0), 0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            put('Env/SanctumObelisk', (sx * 7.6, b5, sz * 7.6), 0)
    put('Env/VaultDoor', (0, b5, LEVEL_HALF[5] - 0.1), 180)
    bz, fz, lx = LOBBY_BACK, LOBBY_FRONT, LOBBY_HX
    back = ['LobbyWall', 'LobbyWallPosterA', 'LobbyWall', 'LobbyWallBreaker', 'LobbyWall', 'LobbyWallPosterB', 'LobbyWall', 'LobbyWall']
    left = ['LobbyWall', 'LobbyWallPosterB', 'LobbyWall', 'LobbyWallBreaker']
    right = ['LobbyWall', 'LobbyWallPosterA', 'LobbyWall', 'LobbyWall']
    for i in range(8):
        put('Env/' + back[i], (-14.0 + i * 4.0, 0, bz), 0)
    for i in range(4):
        put('Env/' + left[i], (-lx, 0, bz + 2.0 + i * 4.0), 90)
        put('Env/' + right[i], (lx, 0, bz + 2.0 + i * 4.0), -90)
    for x in range(16):
        for z in range(8):
            put('Env/FloorLobby', (-15.0 + x * 2.0, 0, bz + 1.0 + z * 2.0), 0)
    for x in range(8):
        for z in range(4):
            put('Env/LobbyCeil', (-14.0 + x * 4.0, LOBBY_CEIL, bz + 2.0 + z * 4.0), 0)
    put('Env/LobbyArch', (0, 0, fz - 0.25), 0)
    for i in range(4):
        put('Env/Rail', (-14.6 + i * 2.0, 0, fz - 0.25), 0)
        put('Env/Rail', (8.6 + i * 2.0, 0, fz - 0.25), 0)
    if machines:
        M = lambda n, p, yaw: put('Machines/' + n, p, yaw, group='Machines', shadows=True)
        M('DepositMachine', (-5.5, 0, -35.8), 22)
        M('ArcadeKiosk', (6.0, 0, -35.8), -25)
        M('SodaMachine', (-11.2, 0, bz + 1.05), 8)
        M('PinballMachine', (-7.8, 0, bz + 1.45), 12)
        M('PinballMachine', (-5.4, 0, bz + 1.45), 6)
        M('TrophyCase', (-2.2, 0, bz + 1.15), 0)
        M('ArcadeCabRed', (1.6, 0, bz + 1.05), -6)
        M('ArcadeCabPink', (3.6, 0, bz + 1.05), -2)
        M('ArcadeKiosk', (5.6, 0, bz + 1.05), -8)
        M('ArcadeStool', (1.8, 0, bz + 2.45), 24)
        M('ArcadeStool', (5.5, 0, bz + 2.55), -18)
        M('TrophyCase', (9.2, 0, bz + 1.15), 0)
        cabs = ['ArcadeCabRed', 'ArcadeCabPink', 'ArcadeKiosk']
        for i in range(3):
            M(cabs[i], (-14.6, 0, -44.8 + i * 2.6), 90)
            M(cabs[(i + 1) % 3], (14.6, 0, -44.8 + i * 2.6), -90)
        M('ArcadeStool', (-13.1, 0, -42.2), 15)
        M('ArcadeStool', (13.1, 0, -44.8), -35)
    marquee_text()


def wall_chute(level, side):
    h = LEVEL_HALF[level]
    y = level_y(level) + 1.55
    off = 4.0 if level % 2 == 0 else -4.0
    s = side % 4
    if s == 0:
        return (off, y, h - 0.15), 180.0
    if s == 1:
        return (h - 0.15, y, off), -90.0
    if s == 2:
        return (-off, y, -h + 0.15), 0.0
    return (-h + 0.15, y, -off), 90.0


def marquee_text():
    for body, pos, size, col in (("1 BILLION TOKENS · ARCADE VAULT", (0, 9.10, HALF - 1.02), 0.70, (0.88, 0.72, 0.42)),
                                 ("1,000,000,000", (0, 7.55, HALF - 1.02), 1.38, (1.0, 0.74, 0.24))):
        cu = bpy.data.curves.new('T', 'FONT')
        cu.body = body
        cu.size = size
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        try:
            cu.font = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf', check_existing=True)
        except Exception:
            pass
        ob = bpy.data.objects.new('MarqueeText', cu)
        ob.location = ub(pos)
        ob.rotation_euler = (math.radians(90), 0, math.radians(180))
        m = bpy.data.materials.new('TextMat')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Emission Color'].default_value = (*col, 1)
        b.inputs['Emission Strength'].default_value = 1.2
        cu.materials.append(m)
        coll('Text').objects.link(ob)


# ---------------------------------------------------------------- token pile stand-in
def gold_material():
    m = bpy.data.materials.new('PV_Gold')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (1.0, 0.62, 0.17, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.32
    tc = N.new('ShaderNodeTexCoord')
    vor = N.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs['Scale'].default_value = 2.4
    L.new(tc.outputs['Object'], vor.inputs['Vector'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.08
    L.new(vor.outputs['Distance'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def floor_at(x, z):
    m = max(abs(x), abs(z))
    base = level_y(5)
    for l in range(6):
        inner = LEVEL_HALF[l + 1] if l + 1 < 6 else -1
        if m >= inner:
            return level_y(l)
    return base


def pile(top, mound=3.0, dig=None, res=1.0):
    """Gold heightfield inside the pit: a soft mound around `top`, never below the terrace floors.
    dig = (x, z, radius, depth) carves a crater so terraces show."""
    import bmesh
    bm = bmesh.new()
    n = int(64 / res)
    verts = {}
    clamped = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x = -31.95 + i * (63.9 / n)
            z = -31.95 + j * (63.9 / n)
            r = math.hypot(x, z) / 32.0
            h = top + mound * max(0.0, 1.0 - r * r) + 0.25 * math.sin(x * 0.7) * math.cos(z * 0.6)
            if dig:
                dx, dz, rad, dep = dig
                d = math.hypot(x - dx, z - dz) / rad
                if d < 1:
                    h -= dep * (1 - d * d)
            fl = floor_at(x, z) + 0.05
            clamped[i, j] = h <= fl
            h = max(h, fl)
            verts[i, j] = bm.verts.new(ub((x, h, z)))
    for i in range(n):
        for j in range(n):
            q = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            if all(clamped[k] for k in q):
                continue  # bare terrace floor: leave it visible
            bm.faces.new([verts[k] for k in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Pile')
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = True
    ob = bpy.data.objects.new('Pile', me)
    me.materials.append(gold_material())
    coll('Pile').objects.link(ob)
    # face up
    if ob.data.polygons[0].normal.z < 0:
        me.flip_normals()
    return ob


# ---------------------------------------------------------------- lights (SceneBuilder)
def lamp(upos, col, intensity, rng, kind='POINT', pitch=None, yaw=0.0, spot=95.0, name='Lamp'):
    ld = bpy.data.lights.new(name, kind)
    ld.color = col
    ld.energy = intensity * 4 * math.pi ** 2  # URP intensity/d^2 -> Blender watts
    ld.use_custom_distance = True
    ld.cutoff_distance = rng
    ld.shadow_soft_size = 0.25
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot)
        ld.spot_blend = 0.52
    ob = bpy.data.objects.new(name, ld)
    ob.location = ub(upos)
    if pitch is not None:
        ob.rotation_euler = udir(pitch, yaw).to_track_quat('-Z', 'Y').to_euler()
    coll('Lights').objects.link(ob)
    return ob


def lights(extra=True):
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.color = (1.0, 0.87, 0.66)
    sd.energy = 1.95 * math.pi * 0.55   # the vault is lit by bounce/ambient as much as the sun; tone down a touch
    sd.angle = math.radians(3)
    so = bpy.data.objects.new('Sun', sd)
    so.rotation_euler = udir(52, -32).to_track_quat('-Z', 'Y').to_euler()
    coll('Lights').objects.link(so)
    warm = (1.0, 0.78, 0.48)
    for p in ((-16, 12.2, -14), (16, 12.2, -14), (-16, 12.2, 16), (16, 12.2, 16)):
        lamp(p, warm, 22, 36, 'SPOT', 90, 0, 118)
    lamp((0, level_y(2) + 3.0, 0), (0.55, 0.78, 0.85), 26, 34)
    lamp((0, level_y(5) + 4.2, 0), (0.95, 0.72, 0.42), 36, 28)
    bz = LOBBY_BACK
    lamp((-5.5 + 0.8, LOBBY_CEIL - 0.6, -35.8 + 2.0), (1.0, 0.84, 0.56), 46, 16, 'SPOT', 76, -18, 68)
    lamp((-10.5, LOBBY_CEIL - 0.8, bz + 6.5), (0.95, 0.58, 0.36), 34, 18, 'SPOT', 78, 20, 92)
    lamp((-5.2, LOBBY_CEIL - 0.9, bz + 4.2), (1.0, 0.82, 0.54), 26, 16)
    lamp((10.0, LOBBY_CEIL - 0.8, bz + 6.5), (0.38, 0.78, 0.92), 30, 18, 'SPOT', 78, -20, 92)
    if extra:
        for p, c, i, r in EXTRA_LIGHTS:
            lamp(p, c, i, r, name='Suggested')


# Suggested additional Unity lights (reported to the lead); toggled with the 'extra' view flag
EXTRA_LIGHTS = [
    ((0.0, 17.2, 0.0), (1.0, 0.80, 0.56), 9.0, 13.0),          # inside the dome: lights the coffers & ribs
    ((0.0, -27.0 + 3.2, 9.4), (1.0, 0.78, 0.50), 10.0, 9.0),   # warm key on the vault door / sanctum
]


# ---------------------------------------------------------------- kit lineup (isolated modules, away from the vault)
KIT_A = (400.0, 0.0, 0.0)   # tall modules
KIT_B = (500.0, 0.0, 0.0)   # terrace + sanctum modules


def build_kit():
    ax, ay, az = KIT_A
    put('Env/CornerTower', (ax - 9.0, ay + 4.5, az + 1.75), 0, group='Kit')
    put('Env/WallBay', (ax - 3.0, ay, az), 0, group='Kit')
    put('Env/Header', (ax + 3.0, ay, az), 0, group='Kit')
    put('Env/Header', (ax + 7.0, ay, az), 0, group='Kit')
    for i, n in enumerate(['LobbyWall', 'LobbyWallPosterA', 'LobbyWallPosterB', 'LobbyWallBreaker']):
        put('Env/' + n, (ax + 12.0 + i * 4.0, ay, az), 0, group='Kit')
    for x in range(10):
        for z in range(3):
            put('Env/FloorLobby', (ax + 11.0 + x * 2.0, ay, az + 1.0 + z * 2.0), 0, group='Kit')
    for x in range(4):
        put('Env/LobbyCeil', (ax + 12.0 + x * 4.0, ay + LOBBY_CEIL, az + 2.0), 0, group='Kit')
    bx_, by, bz = KIT_B
    for l in range(6):
        x = bx_ - 10.0 + l * 4.0
        for k in (-1, 1):
            put(f'Env/Riser{l}', (x + k * 1.0, by, bz), 0, group='Kit')
            for z in range(2):
                put(f'Env/Floor{l}', (x + k * 1.0, by, bz + 1.0 + z * 2.0), 0, group='Kit')
                put(f'Env/Floor{l}', (x + k * 1.0, by + DROP, bz - 1.0 - z * 2.0), 0, group='Kit')
    put('Env/Stair', (bx_ + 16.0, by + DROP, bz + 1.25), 0, group='Kit')
    for i in range(3):
        put('Env/Rail', (bx_ + 22.0 + i * 2.0, by, bz + 4.0), 0, group='Kit')
    put('Env/SanctumObelisk', (bx_ + 31.0, by, bz + 3.0), 0, group='Kit')
    put('Env/Medallion', (bx_ + 36.0, by + 0.02, bz + 5.0), 0, group='Kit')
    put('Env/VaultDoor', (bx_ + 36.0, by, bz - 0.1), 0, group='Kit')
    for p, tgt in (((ax + 4.0, 9.0, 30.0), (ax + 4.0, 6.0, 0.0)), ((bx_ + 12.0, 8.0, 30.0), (bx_ + 12.0, 2.0, 0.0))):
        ld = bpy.data.lights.new('KitKey', 'AREA')
        ld.energy = 26000
        ld.size = 18
        ld.color = (1.0, 0.86, 0.68)
        ob = bpy.data.objects.new('KitKey', ld)
        ob.location = ub(p)
        ob.rotation_euler = (ub(tgt) - ob.location).to_track_quat('-Z', 'Y').to_euler()
        coll('Lights').objects.link(ob)


def world_and_render():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.20, 0.18, 0.15, 1)
    bg.inputs['Strength'].default_value = 1.0
    sc.world = w
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = 32
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    try:
        sc.eevee.use_fast_gi = False
    except Exception:
        pass
    vt = [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items]
    for cand in ('ACES 1.3', 'ACES 2.0', 'ACES', 'AgX', 'Filmic'):
        if cand in vt:
            sc.view_settings.view_transform = cand
            break
    try:
        sc.view_settings.look = 'None'
    except Exception:
        pass
    sc.view_settings.exposure = 0.15
    _bloom(sc)


def _bloom(sc):
    """Compositor glare ~ Unity bloom (threshold 1.25, intensity 0.22)."""
    try:
        sc.use_nodes = True
    except Exception:
        pass
    try:
        if hasattr(sc, 'compositing_node_group'):
            ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
            sc.compositing_node_group = ng
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            rl = ng.nodes.new('CompositorNodeRLayers')
            gl = ng.nodes.new('CompositorNodeGlare')
            out = ng.nodes.new('NodeGroupOutput')
        else:
            ng = sc.node_tree
            rl = ng.nodes.get('Render Layers') or ng.nodes.new('CompositorNodeRLayers')
            gl = ng.nodes.new('CompositorNodeGlare')
            out = ng.nodes.get('Composite') or ng.nodes.new('CompositorNodeComposite')
        for attr, val in (('glare_type', 'BLOOM'), ('quality', 'MEDIUM'), ('threshold', 1.1), ('mix', -0.55), ('size', 7)):
            if hasattr(gl, attr):
                try:
                    setattr(gl, attr, val)
                except Exception:
                    pass
        for nm, val in (('Type', 'Bloom'), ('Quality', 'Medium'), ('Threshold', 1.1), ('Strength', 0.45), ('Size', 0.6)):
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
    cd.angle_y = math.radians(fov)  # Unity fieldOfView is vertical (Settings.Fov default 76)
    cd.clip_start = 0.12
    cd.clip_end = 200
    ob = bpy.data.objects.new(name, cd)
    ob.location = ub(upos)
    d = ub(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- views
GANTRY_Z = 0.0
VIEWS = {
    # name: (eye pos (Unity), look-at (Unity), pile top, dig, fov)
    'overlook':  ((0.0, 1.62, -33.2), (0.0, 4.0, 10.0), -1.2, None, 76),
    'spawn':     ((0.0, 1.62, -38.5), (0.0, 3.0, 0.0), -1.2, None, 76),
    'terraces':  ((14.0, -13.5 + 1.62, -22.0), (-10.0, -6.0, 18.0), -16.5, None, 76),
    'stair':     ((24.5, -9.0 + 1.62, -11.0), (27.5, -6.5, -24.0), -15.0, None, 76),
    'corner':    ((-26.0, -4.5 + 1.62, 26.0), (-31.0, 4.0, 31.0), -12.0, None, 76),
    'walls_up':  ((-2.0, -4.5 + 1.62, 29.2), (6.0, 9.0, 31.5), -12.0, None, 76),
    'lobby':     ((11.5, 1.62, -35.0), (-14.0, 2.6, -46.5), -1.2, None, 76),
    'lobby_arch': ((-3.0, 1.62, -45.0), (1.0, 3.0, -31.0), -1.2, None, 76),
    'sump':      ((0.0, -27.0 + 1.62, -9.0), (0.0, -25.0, 12.0), -40.0, None, 76),
    'ceiling':   ((0.0, 1.62, -30.0), (0.0, 14.0, 0.0), -1.2, None, 76),
    'gantry':    ((9.0, 4.0, -8.0), (0.0, 10.0, 4.5), -1.2, None, 76),
    'kit_walls': ((404.0, 7.0, 25.0), (404.0, 6.2, 0.0), -99, None, 60),
    'kit_terrace': ((512.0, 7.0, 31.0), (512.0, 2.2, 0.0), -99, None, 60),
}


def render(view):
    pos, tgt, top, dig, fov = VIEWS[view]
    for o in list(coll('Pile').objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if -39 < top:
        pile(top, mound=2.6 if top > -5 else 1.5, dig=dig)
    cam = camera('Cam_' + view, pos, tgt, fov)
    bpy.context.scene.camera = cam
    os.makedirs(OUT, exist_ok=True)
    bpy.context.scene.render.filepath = os.path.join(OUT, view + '.png')
    bpy.ops.render.render(write_still=True)
    print('[preview] wrote', bpy.context.scene.render.filepath)


def main():
    C.reset()
    world_and_render()
    build_scene(machines='nomachines' not in ARGS)
    lights(extra='extra' in ARGS)
    views = [a for a in ARGS if a in VIEWS] or list(VIEWS)
    if any(v.startswith('kit') for v in views):
        build_kit()
    for v in views:
        render(v)


main()
