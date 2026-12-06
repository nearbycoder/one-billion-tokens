"""Preview assembler for the Coin-Pusher Colossus hero pieces + Service Deck (cabinet_heroes.py).

Imports the exported Env/CabH_*.fbx pieces and the existing lobby machines, places them with the transforms
SceneBuilder.cs uses for the lobby (LobbyWall* -> CabH_SvcWall*, FloorLobby -> SvcFloor, LobbyCeil -> SvcCeil,
LobbyArch -> SvcHatch, Rail -> SvcRail) and the LEVEL_SPEC hero anchors, adds simple stand-ins for the
cabinet structure (shelves, risers, glass walls with mullions, machine top, header), a gold token-sea per
shelf and the arcade-hall panorama outside. Materials mimic Unity's palette shader (tint x texture, world
triplanar for mode 2, vertex AO). Renders at Unity's 76 deg vertical FOV, 1600 x 900.

Run: blender -b --factory-startup -P art/blender/preview_cabhero.py [-- view ...]
Views: deck, front, chute (required) + wheel, payout, deck_side, kit (extra close-ups).
Output: art/reference/previews/cabhero/<view>.png"""
import bpy, bmesh, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from mathutils import Vector

OUT = os.path.join(C.ROOT, 'art', 'reference', 'previews', 'cabhero')
TEX = os.path.join(C.ROOT, 'game', 'Assets', 'Art', 'Textures')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = (1600, 900)
SAMPLES = 32
for a in list(ARGS):
    if a.startswith('res='):
        w, h = a[4:].split('x')
        RES = (int(w), int(h))
        ARGS.remove(a)
    elif a.startswith('samples='):
        SAMPLES = int(a[8:])
        ARGS.remove(a)

# ---------------------------------------------------------------- LEVEL_SPEC mirror
SHELF_Z = [-32, -22, -12, -2, 8, 18, 32]
LOBBY_BACK, LOBBY_FRONT, LOBBY_HX, LOBBY_CEIL = -48.0, -32.0, 16.0, 8.5
TOP_Y = 14.0
LIP_COLORS = ['#22c3b6', '#6b3fd8', '#ff7a1f', '#7fd62a', '#e83fae', '#d8233c']   # teal, purple, orange, lime, magenta, red


def level_y(l):
    return -4.5 * (l + 1)


def ub(p):
    """Unity world position -> Blender world position (the FBX import is a proper rotation: Unity = (-x, z, -y))."""
    return Vector((-p[0], -p[2], p[1]))


def udir(pitch, yaw):
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    f = (cp * sy, -sp, cp * cy)
    return Vector((-f[0], -f[2], f[1]))


# ---------------------------------------------------------------- materials (Unity palette shader look-alike)
def _img(path):
    return bpy.data.images.load(path, check_existing=True)


def _triplanar(N, L, img, tile):
    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], sep.inputs['Vector'])

    def neg(sock):
        mm = N.new('ShaderNodeMath')
        mm.operation = 'MULTIPLY'
        mm.inputs[1].default_value = -1.0
        L.new(sock, mm.inputs[0])
        return mm.outputs[0]
    Xu, Yu, Zu = neg(sep.outputs['X']), sep.outputs['Z'], neg(sep.outputs['Y'])   # Unity world coords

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
        a = N.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'
        L.new(sock, a.inputs[0])
        p = N.new('ShaderNodeMath'); p.operation = 'POWER'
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
    return acc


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
        bsdf.inputs['Base Color'].default_value = (0.75, 0.88, 0.95, 1)
        bsdf.inputs['Roughness'].default_value = 0.04
        bsdf.inputs['Alpha'].default_value = 0.12
        m.surface_render_method = 'BLENDED'
        return m
    if entry is None:
        entry = ('#808080', 0.0, 0.3, 0.0, 'none')
    hx, metal, smooth, em = entry[0], entry[1], entry[2], entry[3]
    extra = entry[5] if len(entry) > 5 and entry[5] else {}
    tint = C.srgb(hx)
    crisp = bool(extra.get('crisp')) or base.startswith(('Poster', 'Env_Poster', 'Marquee', 'CRT', 'Mach_Marq', 'Mach_Kiosk', 'CabH_'))
    grime = 1.0 if (em > 0 or crisp) else (0.88 if extra.get('tex') else 0.85)
    col_out = None
    tex = extra.get('tex')
    mode = int(extra.get('mode', 1)) if tex else 0
    legacy = {'Poster_Art': ('ArcadePoster.png', 1), 'Poster_Space': ('PosterStarBlaster.png', 1),
              'Marquee_Exchange': ('MarqueeExchange.png', 1), 'Carpet_80s': ('ArcadeCarpet.png', 1),
              'CRT_Game': ('ArcadeScreen.png', 1), 'CRT_Shooter': ('ArcadeScreen2.png', 1), 'Cab_SideArt': ('CabinetArt.png', 1)}
    tile = float(extra.get('tile', 0.3))
    if not tex and base in legacy:
        tex, mode = legacy[base]
    if tex and os.path.exists(os.path.join(TEX, tex)):
        img = _img(os.path.join(TEX, tex))
        if mode == 1:
            t = N.new('ShaderNodeTexImage')
            t.image = img
            uvn = N.new('ShaderNodeUVMap')
            L.new(uvn.outputs['UV'], t.inputs['Vector'])
            col_out = t.outputs['Color']
        else:
            col_out = _triplanar(N, L, img, tile)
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
    aom.inputs['To Min'].default_value = 0.45 if em <= 0 else 1.0
    aom.inputs['To Max'].default_value = 1.0
    L.new(vsep.outputs['Red'], aom.inputs['Value'])
    mul2 = N.new('ShaderNodeVectorMath'); mul2.operation = 'SCALE'
    L.new(mul.outputs[2], mul2.inputs[0]); L.new(aom.outputs['Result'], mul2.inputs['Scale'])
    L.new(mul2.outputs['Vector'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = max(0.05, 1.0 - smooth)
    if em > 0 and col_out is not None:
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


def flat_material(name, hx, metal=0.0, rough=0.4, em=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = C.srgb(hx)
    b.inputs['Base Color'].default_value = c
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if em:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = em
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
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


def ubox(name, x0, x1, y0, y1, z0, z1, mat, group='Stand'):
    """Axis-aligned stand-in box from Unity-space bounds."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    a, b = ub((x0, y0, z0)), ub((x1, y1, z1))
    ob.location = (a + b) / 2
    ob.scale = (abs(b.x - a.x), abs(b.y - a.y), abs(b.z - a.z))
    me.materials.append(mat)
    coll(group).objects.link(ob)
    return ob


# ---------------------------------------------------------------- scene
def build_deck():
    """SceneBuilder lobby section with the CabH Service Deck pieces swapped in 1:1."""
    bz, fz, lx = LOBBY_BACK, LOBBY_FRONT, LOBBY_HX
    sw = {'LobbyWall': 'CabH_SvcWall', 'LobbyWallPosterA': 'CabH_SvcWallA', 'LobbyWallPosterB': 'CabH_SvcWallB', 'LobbyWallBreaker': 'CabH_SvcWallBreaker'}
    back = ['LobbyWall', 'LobbyWallPosterA', 'LobbyWall', 'LobbyWallBreaker', 'LobbyWall', 'LobbyWallPosterB', 'LobbyWall', 'LobbyWall']
    left = ['LobbyWall', 'LobbyWallPosterB', 'LobbyWall', 'LobbyWallBreaker']
    right = ['LobbyWall', 'LobbyWallPosterA', 'LobbyWall', 'LobbyWall']
    for i in range(8):
        put('Env/' + sw[back[i]], (-14.0 + i * 4.0, 0, bz), 0)
    for i in range(4):
        put('Env/' + sw[left[i]], (-lx, 0, bz + 2.0 + i * 4.0), 90)
        put('Env/' + sw[right[i]], (lx, 0, bz + 2.0 + i * 4.0), -90)
    for x in range(16):
        for z in range(8):
            put('Env/CabH_SvcFloor', (-15.0 + x * 2.0, 0, bz + 1.0 + z * 2.0), 0, shadows=False)
    for x in range(8):
        for z in range(4):
            put('Env/CabH_SvcCeil', (-14.0 + x * 4.0, LOBBY_CEIL, bz + 2.0 + z * 4.0), 0)
    put('Env/CabH_SvcHatch', (0, 0, fz - 0.25), 0)
    for i in range(1, 4):
        put('Env/CabH_SvcRail', (-14.6 + i * 2.0, 0, fz - 0.25), 0)
    for i in range(4):
        put('Env/CabH_SvcRail', (8.6 + i * 2.0, 0, fz - 0.25), 0)
    M = lambda n, p, yaw: put('Machines/' + n, p, yaw, group='Machines')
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


def build_heroes():
    put('Env/CabH_BonusWheelFrame', (0, 6.5, 31.0), 180, group='Heroes')
    disc = put('Env/CabH_BonusWheelDisc', (0, 6.5, 31.0), 180, group='Heroes')
    put('Env/CabH_DropChute', (0, TOP_Y, -26.0), 0, group='Heroes')
    put('Env/CabH_PayoutSlot', (0, -27.0, 32.0), 180, group='Heroes')
    # counter digits (Unity draws these in front of the sign face at local z +0.35)
    cu = bpy.data.curves.new('Digits', 'FONT')
    cu.body = '1,000,000,000'
    cu.size = 1.45
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    try:
        cu.font = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf', check_existing=True)
    except Exception:
        pass
    cu.materials.append(flat_material('DigitMat', '#ffb02e', em=3.2))
    ob = bpy.data.objects.new('Digits', cu)
    ob.location = ub((0, 6.5 + 6.6, 31.0 - 0.38))
    ob.rotation_euler = (math.radians(90), 0, math.radians(180))   # readable from inside the machine (looking +Z)
    coll('Heroes').objects.link(ob)
    return disc


def gold_material():
    m = bpy.data.materials.new('PV_TokenSea')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.30
    path = os.path.join(TEX, 'PackedTokens.png')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / 3.4, 1 / 3.4, 1)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    if os.path.exists(path):
        t = N.new('ShaderNodeTexImage')
        t.image = _img(path)
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        mul = N.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs[6].default_value = (1.0, 0.78, 0.36, 1)
        L.new(t.outputs['Color'], mul.inputs[7])
        gain = N.new('ShaderNodeVectorMath'); gain.operation = 'SCALE'
        gain.inputs['Scale'].default_value = 2.2
        L.new(mul.outputs[2], gain.inputs[0])
        L.new(gain.outputs['Vector'], b.inputs['Base Color'])
        bw = N.new('ShaderNodeRGBToBW')
        L.new(t.outputs['Color'], bw.inputs['Color'])
        bump = N.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.8
        bump.inputs['Distance'].default_value = 0.05
        L.new(bw.outputs['Val'], bump.inputs['Height'])
        L.new(bump.outputs['Normal'], b.inputs['Normal'])
    else:
        b.inputs['Base Color'].default_value = (1.0, 0.62, 0.17, 1)
    return m


def uplane(name, x0, x1, z0, z1, y, mat, group='Pile'):
    bm = bmesh.new()
    vs = [bm.verts.new(ub(p)) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll(group).objects.link(ob)
    return ob


def build_cabinet(sea_depth):
    """Stand-ins for the cabinet structure (cabinet.py pieces are built by another agent)."""
    chrome = flat_material('SI_Chrome', '#8d96a3', 1.0, 0.32)
    navy = flat_material('SI_Navy', '#1f2b62', 0.2, 0.3)
    dark = flat_material('SI_Dark', '#20222c', 0.4, 0.4)
    glass = flat_material('SI_Glass', '#bfe6ff', 0.0, 0.03, alpha=0.08)
    light = flat_material('SI_Light', '#ffe0a8', em=3.0)
    gold = gold_material()
    # shelves: deck slab with a coloured lip and a riser behind
    for l in range(6):
        y = level_y(l)
        z0, z1 = SHELF_Z[l], SHELF_Z[l + 1]
        lip = flat_material(f'SI_Lip{l}', LIP_COLORS[l], 0.1, 0.25)
        ubox(f'Deck{l}', -32, 32, y - 1.0, y, z0, z1, dark)
        ubox(f'Lip{l}', -32, 32, y - 0.9, y + 0.15, z1 - 0.6, z1, lip)
        top = 0.0 if l == 0 else level_y(l - 1)
        ubox(f'Riser{l}', -32, 32, y, top, z0 - 0.5, z0, lip if l else navy)
        d = sea_depth if l < 5 else 0.5
        uplane(f'Sea{l}', -32, 32, z0, z1 - (0.0 if l == 5 else 0.5), y + d, gold)
    # glass walls with chrome mullions and transoms
    for s in (-1, 1):
        ubox(f'GlassS{s}', s * 32 - 0.02, s * 32 + 0.02, -27, TOP_Y, -32, 32, glass, group='Glass')
        for i in range(9):
            z = -32 + 8 * i
            ubox(f'MulS{s}{i}', s * 32 - 0.3, s * 32 + 0.3, -27, TOP_Y, z - 0.25, z + 0.25, chrome)
        for l in range(-1, 6):
            yy = 0.0 if l < 0 else level_y(l)
            ubox(f'TrS{s}{l}', s * 32 - 0.28, s * 32 + 0.28, yy - 0.2, yy + 0.2, -32, 32, chrome)
    ubox('GlassF', -32, 32, -27, TOP_Y, 31.98, 32.02, glass, group='Glass')
    for i in range(9):
        x = -32 + 8 * i
        ubox(f'MulF{i}', x - 0.25, x + 0.25, -27, TOP_Y, 31.7, 32.3, chrome)
    for l in range(-1, 5):
        yy = 0.0 if l < 0 else level_y(l)
        ubox(f'TrF{l}', -32, 32, yy - 0.2, yy + 0.2, 31.72, 32.28, chrome)
    # back wall above the deck lip: panels |x| > 16 and the header over the opening
    for s in (-1, 1):
        ubox(f'BackP{s}', s * 16, s * 32, 0, TOP_Y, -32.6, -32.0, navy)
    ubox('Header', -16, 16, LOBBY_CEIL, TOP_Y, -32.6, -32.0, navy)
    ubox('HeaderTrim', -16, 16, LOBBY_CEIL + 0.0, LOBBY_CEIL + 0.35, -32.1, -31.9, chrome)
    # machine top with light bars
    ubox('Top', -32, 32, TOP_Y, TOP_Y + 0.6, -32, 32, navy)
    for i in range(8):
        x = -28 + 8 * i
        ubox(f'Bar{i}', x - 0.3, x + 0.3, TOP_Y - 0.12, TOP_Y, -30, 30, light)
    # deck exterior shell (outside the service-deck walls) so light does not leak
    ubox('DeckShellTop', -16.5, 16.5, LOBBY_CEIL + 0.1, LOBBY_CEIL + 0.4, -48.5, -32, dark)


def backdrop():
    path = os.path.join(TEX, 'GiantArcadePano.png')
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    n, R, y0, y1 = 96, 140.0, -80.0, 110.0
    lo, hi = [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        lo.append(bm.verts.new(ub((R * math.cos(a), y0, R * math.sin(a)))))
        hi.append(bm.verts.new(ub((R * math.cos(a), y1, R * math.sin(a)))))
    for i in range(n):
        f = bm.faces.new((lo[i], hi[i], hi[i + 1], lo[i + 1]))
        for lp in f.loops:
            j = (lo + hi).index(lp.vert)
            k = j % (n + 1)
            lp[uvl].uv = (k / n, 0.0 if j < n + 1 else 1.0)
    me = bpy.data.meshes.new('Backdrop')
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new('PV_Backdrop')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    for nd in list(N):
        if nd.type == 'BSDF_PRINCIPLED':
            N.remove(nd)
    em = N.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 0.9
    if os.path.exists(path):
        t = N.new('ShaderNodeTexImage')
        t.image = _img(path)
        L.new(t.outputs['Color'], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = (0.18, 0.08, 0.3, 1)
    L.new(em.outputs['Emission'], N['Material Output'].inputs['Surface'])
    me.materials.append(m)
    ob = bpy.data.objects.new('Backdrop', me)
    ob.visible_shadow = False
    coll('Backdrop').objects.link(ob)


# ---------------------------------------------------------------- lights
def lamp(upos, col, intensity, rng, kind='POINT', pitch=None, yaw=0.0, spot=95.0, name='Lamp', size=0.25):
    ld = bpy.data.lights.new(name, kind)
    ld.color = col
    ld.energy = intensity * 4 * math.pi ** 2
    ld.use_custom_distance = True
    ld.cutoff_distance = rng
    ld.shadow_soft_size = size
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot)
        ld.spot_blend = 0.55
    ob = bpy.data.objects.new(name, ld)
    ob.location = ub(upos)
    if pitch is not None:
        ob.rotation_euler = udir(pitch, yaw).to_track_quat('-Z', 'Y').to_euler()
    coll('Lights').objects.link(ob)
    return ob


def area(name, upos, utarget, col, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = col
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = ub(upos)
    ob.rotation_euler = (ub(utarget) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    coll('Lights').objects.link(ob)
    return ob


# Suggested Unity lights (also used here); reported to the lead.
SUGGESTED = [
    # (pos, colour, intensity, range, kind, pitch, yaw, spot)
    ((0.0, -26.2, 34.0), (1.0, 0.62, 0.25), 14.0, 9.0, 'POINT', None, 0, 0),         # payout recess core glow
    ((0.0, -21.0, 28.5), (1.0, 0.72, 0.42), 26.0, 16.0, 'SPOT', 30, 0, 80),         # warm wash onto the PAYOUT sign (aims +Z)
    ((0.0, 13.0, 22.0), (1.0, 0.80, 0.55), 40.0, 22.0, 'SPOT', 35, 0, 70),          # key on the bonus wheel + counter
    ((0.0, 11.5, -24.0), (1.0, 0.78, 0.50), 10.0, 8.0, 'POINT', None, 0, 0),        # chute spill light
    ((0.0, 6.6, -36.5), (1.0, 0.80, 0.52), 18.0, 10.0, 'POINT', None, 0, 0),        # deck: warm fill under the light boxes
    ((0.0, 3.2, -33.2), (0.25, 0.95, 0.90), 6.0, 6.0, 'POINT', None, 0, 0),         # deck: teal bounce at the hatch
]


def lights():
    sc = bpy.context.scene
    # interior warm sun through the top (light bars), soft
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.color = (1.0, 0.86, 0.66)
    sd.energy = 1.6
    sd.angle = math.radians(6)
    so = bpy.data.objects.new('Sun', sd)
    so.rotation_euler = udir(60, -24).to_track_quat('-Z', 'Y').to_euler()
    coll('Lights').objects.link(so)
    # machine interior warm downlights (under the light bars)
    for x in (-20, 0, 20):
        for z in (-20, 0, 20):
            lamp((x, 12.6, z), (1.0, 0.80, 0.52), 30, 40, 'SPOT', 90, 0, 120, name='Downlight')
    # service deck (SceneBuilder lobby lamps, retinted for the new deck)
    bz = LOBBY_BACK
    lamp((-5.5 + 0.8, LOBBY_CEIL - 0.6, -35.8 + 2.0), (1.0, 0.84, 0.56), 46, 16, 'SPOT', 76, -18, 68)
    lamp((-10.5, LOBBY_CEIL - 0.8, bz + 6.5), (1.0, 0.72, 0.45), 34, 18, 'SPOT', 78, 20, 92)
    lamp((-5.2, LOBBY_CEIL - 0.9, bz + 4.2), (1.0, 0.82, 0.54), 26, 16)
    lamp((10.0, LOBBY_CEIL - 0.8, bz + 6.5), (0.38, 0.78, 0.92), 30, 18, 'SPOT', 78, -20, 92)
    for p, c, i, r, k, pitch, yaw, spot in SUGGESTED:
        lamp(p, c, i, r, k, pitch, yaw, spot or 95, name='Suggested')
    # outside: purple + teal arcade-hall light washing the glass
    area('OutPurple', (-75, 20, 30), (-32, -5, 10), (0.62, 0.30, 1.0), 90000, 50)
    area('OutTeal', (75, 18, -10), (32, -5, 0), (0.20, 0.85, 0.95), 70000, 50)
    area('OutFront', (0, 15, 85), (0, -8, 32), (0.75, 0.32, 0.95), 70000, 60)


def world_and_render():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.10, 0.07, 0.14, 1)
    bg.inputs['Strength'].default_value = 0.35
    sc.world = w
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = SAMPLES
    try:
        sc.eevee.use_raytracing = True
        sc.eevee.ray_tracing_options.resolution_scale = '2'
    except Exception:
        pass
    sc.eevee.use_shadows = True
    try:
        sc.eevee.shadow_pool_size = '1024'
    except Exception:
        pass
    vt = [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items]
    for cand in ('AgX', 'Filmic'):
        if cand in vt:
            sc.view_settings.view_transform = cand
            break
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.2
    _bloom(sc)


def _bloom(sc):
    try:
        if hasattr(sc, 'compositing_node_group'):
            ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
            sc.compositing_node_group = ng
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            rl = ng.nodes.new('CompositorNodeRLayers')
            gl = ng.nodes.new('CompositorNodeGlare')
            out = ng.nodes.new('NodeGroupOutput')
        else:
            sc.use_nodes = True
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
        for nm, val in (('Type', 'Bloom'), ('Quality', 'Medium'), ('Threshold', 1.1), ('Strength', 0.5), ('Size', 0.6)):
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
    cd.clip_end = 400
    ob = bpy.data.objects.new(name, cd)
    ob.location = ub(upos)
    ob.rotation_euler = (ub(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- kit lineup (isolated, far away)
def build_kit():
    kx = 600.0
    for i, n in enumerate(['CabH_SvcWall', 'CabH_SvcWallA', 'CabH_SvcWallB', 'CabH_SvcWallBreaker']):
        put('Env/' + n, (kx - 6.0 + i * 4.0, 0, 0), 0, group='Kit')
    for x in range(8):
        for z in range(3):
            put('Env/CabH_SvcFloor', (kx - 7.0 + x * 2.0, 0, 1.0 + z * 2.0), 0, group='Kit', shadows=False)
    for x in range(4):
        put('Env/CabH_SvcCeil', (kx - 6.0 + x * 4.0, LOBBY_CEIL, 2.0), 0, group='Kit')
    for i in range(4):
        put('Env/CabH_SvcRail', (kx - 7.0 + i * 2.0, 0, 6.0), 0, group='Kit')
    area('KitKey', (kx + 6, 7, 14), (kx, 3, 0), (1.0, 0.86, 0.68), 4200, 10)
    area('KitRim', (kx - 10, 6, 8), (kx, 3, 0), (0.4, 0.8, 1.0), 1200, 8)


# ---------------------------------------------------------------- views
VIEWS = {
    # name: (eye (Unity), look-at (Unity), fov, token-sea depth above each shelf floor)
    'deck':      ((0.6, 1.62, -43.6), (-0.6, 2.9, -31.0), 76, 4.2),
    'deck_side': ((12.5, 1.62, -36.0), (-8.0, 2.4, -44.5), 76, 4.2),
    'front':     ((0.0, -3.5, -8.0), (0.0, -6.5, 32.0), 76, 2.4),
    'chute':     ((6.5, 9.2, -18.5), (0.0, 9.0, -25.6), 76, 4.2),
    'wheel':     ((0.0, 2.0, 15.0), (0.0, 7.6, 31.0), 76, 2.4),
    'payout':    ((0.0, -25.4, 21.0), (0.0, -24.0, 32.0), 76, 2.4),
    'kit':       ((606.0, 3.2, 12.0), (599.5, 3.6, 1.0), 60, 0),
}


def render(view):
    pos, tgt, fov, depth = VIEWS[view]
    for o in list(coll('Pile').objects):
        bpy.data.objects.remove(o, do_unlink=True)
    gold = bpy.data.materials.get('PV_TokenSea') or gold_material()
    for l in range(6):
        z0, z1 = SHELF_Z[l], SHELF_Z[l + 1]
        d = depth if l < 5 else 0.45
        uplane(f'Sea{l}', -32, 32, z0, z1 - (0.0 if l == 5 else 0.5), level_y(l) + d, gold)
    cam = camera('Cam_' + view, pos, tgt, fov)
    bpy.context.scene.camera = cam
    os.makedirs(OUT, exist_ok=True)
    bpy.context.scene.render.filepath = os.path.join(OUT, view + '.png')
    bpy.ops.render.render(write_still=True)
    print('[preview] wrote', bpy.context.scene.render.filepath)


def main():
    C.reset()
    world_and_render()
    views = [a for a in ARGS if a in VIEWS] or ['deck', 'front', 'chute']
    build_deck()
    build_heroes()
    build_cabinet(sea_depth=4.2)
    for o in list(coll('Pile').objects):
        bpy.data.objects.remove(o, do_unlink=True)
    backdrop()
    lights()
    if 'kit' in views:
        build_kit()
    for v in views:
        render(v)


main()
