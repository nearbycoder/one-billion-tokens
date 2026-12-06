"""Shared Blender 5.3 toolkit for One Billion Tokens: beveled hard-surface helpers,
vertex AO/wear baking, Dingy 1980s Basement Arcade matte/grimy palette (so ONLY the coins shine!),
and Unity FBX export. Units: metres, Z up, -Y front."""
import bpy, bmesh, json, math, os, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODELS = os.path.join(ROOT, 'game', 'Assets', 'Art', 'Models')
PALETTE_JSON = os.path.join(ROOT, 'game', 'Assets', 'Art', 'palette.json')


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


# name: (hex, metallic, smoothness, emission_strength, bump_kind)
# DINGY DIRTY ARCADE RULE: keep smoothness low (0.08..0.34) & emission modest (1.2..2.2)
# across EVERY room/machine surface so ONLY the gleaming metallic tokens shine like treasure!
PALETTE = {
    # Dingy Basement Arcade walls, cinderblock, stained wood paneling & scuffed carpet
    'Palace_Indigo':  ('#c4c8d0', 0.00, 0.12, 0.0, 'brick'),     # triplanar WallBrick.png dark painted cinderblock!
    'Palace_Navy':    ('#686a70', 0.04, 0.16, 0.0, 'concrete'),  # triplanar ConcreteFloor.png dark oil-stained concrete
    'Palace_Teal':    ('#1f363c', 0.00, 0.18, 0.0, 'concrete'),  # faded scuffed 80s arcade teal drywall
    'Palace_Emerald': ('#243630', 0.00, 0.20, 0.0, 'concrete'),  # dingy backroom green-gray paint
    'Palace_Burgundy':('#3b1f26', 0.00, 0.14, 0.0, 'concrete'),  # faded smoke-stained burgundy paneling
    'Palace_Velvet':  ('#2a1c28', 0.00, 0.12, 0.0, 'concrete'),  # dusty dark plum carpet/sump wall
    'Palace_Violet':  ('#22202e', 0.02, 0.18, 0.0, 'concrete'),  # scuffed dark pinball-pit slate
    'Palace_Sapphire':('#1c2633', 0.08, 0.24, 0.0, 'metal'),     # grimy boiler-room steel wall
    'Palace_Cream':   ('#948a78', 0.00, 0.16, 0.0, 'concrete'),  # yellowed nicotine-stained beige plaster
    'Palace_Terrazzo':('#6b6355', 0.00, 0.18, 0.0, 'concrete'),  # dirty scuffed tile
    'Palace_Marble':  ('#808288', 0.04, 0.18, 0.0, 'concrete'),  # triplanar ConcreteFloor.png basement slab
    'Dome_Night':     ('#14161b', 0.06, 0.16, 0.0, 'metal'),     # soot-stained corrugated roof deck
    'Wood_Panel':     ('#c8bca8', 0.00, 0.18, 0.0, 'concrete'),  # triplanar WoodPanel.png 1980s dark walnut wainscoting!
    'Duct_Galv':      ('#4e545c', 0.42, 0.28, 0.0, 'metal'),     # dusty galvanized HVAC ductwork
    'Rust_Iron':      ('#4d3528', 0.35, 0.20, 0.0, 'concrete'),  # weathered rusty structural iron
    'Leather_Worn':   ('#4a3122', 0.00, 0.24, 0.0, 'concrete'),  # scuffed fingerless mechanic leather
    'Leather_Dark':   ('#221c18', 0.00, 0.22, 0.0, 'concrete'),  # dark matte espresso-black work glove leather
    'Flannel_Sleeve': ('#2b2326', 0.00, 0.10, 0.0, 'concrete'),  # matte dark work-jacket rolled cuff
    'Skin_Worn':      ('#b88b6e', 0.00, 0.18, 0.0, 'none'),      # natural skin knuckles/fingertips
    'Iron_Dark':      ('#1d2026', 0.56, 0.28, 0.0, 'metal'),     # hammered dark gunmetal knuckle plates & trim
    'Ceramic_White':  ('#c4bfb2', 0.00, 0.42, 0.0, 'none'),      # ribbed porcelain magnet insulators
    'Gauge_Face':     ('#cfc7b2', 0.00, 0.38, 0.0, 'none'),      # vintage analog pressure dial face
    'Poster_Art':     ('#ffffff', 0.00, 0.16, 0.0, 'none'),      # UV-mapped vintage 1984 arcade poster A
    'Poster_Space':   ('#ffffff', 0.00, 0.16, 0.0, 'none'),      # UV-mapped vintage 1984 Star Blaster poster B
    'Marquee_Exchange':('#ffffff',0.00, 0.32, 0.72,'none'),      # UV-mapped backlit TOKEN EXCHANGE marquee!
    'Carpet_80s':     ('#d6d4cf', 0.00, 0.08, 0.0, 'concrete'),  # UV-mapped dingy 80s geometric arcade carpet!
    'CRT_Game':       ('#ffffff', 0.00, 0.46, 0.68, 'none'),     # UV-mapped 16-bit CRT maze arcade screen
    'CRT_Shooter':    ('#ffffff', 0.00, 0.46, 0.72, 'none'),     # UV-mapped 16-bit CRT Galaga space-shooter screen
    'Cab_SideArt':    ('#d8d4cc', 0.00, 0.22, 0.0, 'concrete'),  # UV-mapped 1984 cabinet side vinyl decal!

    # Legacy aliases (all gritty & matte)
    'Vault_Concrete': ('#3a3a38', 0.00, 0.16, 0.0, 'concrete'),
    'Vault_Brick':    ('#343235', 0.00, 0.14, 0.0, 'brick'),
    'Vault_Slate':    ('#292d34', 0.06, 0.20, 0.0, 'concrete'),
    'Vault_Dark':     ('#181a20', 0.10, 0.22, 0.0, 'concrete'),
    'Vault_Plinth':   ('#2e3036', 0.04, 0.18, 0.0, 'concrete'),

    # Weathered Tarnished Metals (NO mirror chrome anywhere in the room!)
    'Steel_Tread':    ('#24272d', 0.35, 0.26, 0.0, 'grip'),
    'Steel_Beam':     ('#353a42', 0.48, 0.28, 0.0, 'metal'),
    'Steel_Bright':   ('#7a808a', 0.58, 0.38, 0.0, 'metal'),
    'Chrome':         ('#9aa0aa', 0.72, 0.52, 0.0, 'metal'),     # scuffed satin steel (tools/trim)
    'Brass':          ('#947338', 0.62, 0.36, 0.0, 'metal'),     # tarnished aged brass
    'Brass_Dark':     ('#5c4420', 0.54, 0.28, 0.0, 'metal'),
    'Copper':         ('#8a4e32', 0.58, 0.34, 0.0, 'metal'),     # oxidized basement copper pipe
    'Gold':           ('#a8843a', 0.66, 0.40, 0.0, 'metal'),     # dull tarnished antique brass-gold
    'Cobalt_Metal':   ('#2d4a6e', 0.45, 0.32, 0.0, 'metal'),
    'Prismatic_Trim': ('#6e4b7d', 0.36, 0.30, 0.0, 'metal'),

    # Scuffed 1980s Arcade Cabinet Vinyl & Matte Enamels
    'Enamel_Teal':    ('#1e5761', 0.00, 0.30, 0.0, 'concrete'),
    'Enamel_TealDk':  ('#13333b', 0.02, 0.26, 0.0, 'concrete'),
    'Enamel_Cream':   ('#b8aa8f', 0.00, 0.24, 0.0, 'concrete'),  # yellowed off-white vintage plastic
    'Enamel_Coral':   ('#9e3c35', 0.00, 0.30, 0.0, 'concrete'),  # faded vintage arcade red-orange
    'Enamel_Red':     ('#8c282e', 0.02, 0.32, 0.0, 'concrete'),  # scuffed cherry arcade vinyl
    'Enamel_Blue':    ('#265285', 0.02, 0.32, 0.0, 'concrete'),  # faded cobalt arcade laminate
    'Enamel_Amber':   ('#a87625', 0.00, 0.28, 0.0, 'concrete'),  # aged mustard-yellow paint
    'Enamel_Navy':    ('#1a2030', 0.04, 0.26, 0.0, 'concrete'),
    'Enamel_Plum':    ('#3a2247', 0.02, 0.28, 0.0, 'concrete'),
    'Enamel_Mint':    ('#256e57', 0.00, 0.28, 0.0, 'concrete'),
    'Enamel_Pink':    ('#8c325e', 0.02, 0.30, 0.0, 'concrete'),
    'Rubber_Dark':    ('#16171c', 0.00, 0.14, 0.0, 'concrete'),
    'Glove_Arcade':   ('#272b38', 0.00, 0.22, 0.0, 'concrete'),
    'Glove_Trim':     ('#b87d28', 0.00, 0.26, 0.0, 'concrete'),
    'Wood_Handle':    ('#6e4829', 0.00, 0.22, 0.0, 'concrete'),
    'Screen_Dark':    ('#0a0e14', 0.04, 0.52, 0.0, 'none'),
    'Glass':          ('#6c828c', 0.00, 0.62, 0.0, 'none'),

    # Modest, Gritty Dusty Fluorescent & Tired Basement Neon Tubes (NO blinding bloom!)
    'Neon_Amber':     ('#e8a33a', 0.0, 0.3, 1.55, 'none'),
    'Neon_Warm':      ('#e6c98c', 0.0, 0.3, 1.65, 'none'),       # dusty yellowed tungsten / fluorescent
    'Neon_Cyan':      ('#2ec2d6', 0.0, 0.3, 1.85, 'none'),
    'Neon_Magenta':   ('#d93898', 0.0, 0.3, 1.85, 'none'),
    'Neon_Lime':      ('#3ec465', 0.0, 0.3, 1.70, 'none'),
    'Neon_Coral':     ('#d95238', 0.0, 0.3, 1.75, 'none'),
    'Neon_Gold':      ('#e0b340', 0.0, 0.3, 1.80, 'none'),
    'Neon_Sky':       ('#9bb4bf', 0.0, 0.3, 1.25, 'none'),
    'Backlit_Sunset': ('#b86335', 0.0, 0.3, 1.05, 'none'),
    'Backlit_Teal':   ('#207885', 0.0, 0.3, 0.95, 'none'),
    'Backlit_Violet': ('#69389e', 0.0, 0.3, 1.05, 'none'),

    # 6 Dingy Basement Arcade Strata Floors (triplanar ConcreteFloor.png tints — ZERO grid lines!)
    'Floor0_Tile':    ('#d6d4cf', 0.00, 0.08, 0.0, 'concrete'),  # B0 Scuffed dark-indigo 80s carpet
    'Floor1_Tile':    ('#a8a290', 0.00, 0.18, 0.0, 'concrete'),  # B1 Stained warm backroom concrete
    'Floor2_Tile':    ('#868a96', 0.04, 0.16, 0.0, 'concrete'),  # B2 Oil-stained pinball pit concrete
    'Floor3_Tile':    ('#9e747c', 0.00, 0.14, 0.0, 'concrete'),  # B3 Faded burgundy lounge floor
    'Floor4_Tile':    ('#768290', 0.30, 0.24, 0.0, 'grip'),      # B4 Grimy boiler-room steel treadplate
    'Floor5_Tile':    ('#828678', 0.04, 0.15, 0.0, 'concrete'),  # B5 Damp mossy token-sump concrete
    'Lobby_Tile':     ('#d6d4cf', 0.00, 0.08, 0.0, 'concrete'),  # Mezzanine seamless 80s arcade carpet
}


def _load_palette_extensions():
    """Merges every art/blender/pal_*.py module's PALETTE dict into the shared palette.
    Entry format: (hex, metallic, smoothness, emission, bump[, {'tex': 'File.png', 'mode': 1|2, 'tile': 0.3, 'crisp': bool}])
    mode 1 = UV-mapped albedo (decals, screens, painted parts), mode 2 = world triplanar (tile = repeats per metre)."""
    import glob, importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    for path in sorted(glob.glob(os.path.join(here, 'pal_*.py'))):
        spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        PALETTE.update(getattr(mod, 'PALETTE', {}))


_load_palette_extensions()


def write_palette():
    os.makedirs(os.path.dirname(PALETTE_JSON), exist_ok=True)
    out = {}
    for k, v in PALETTE.items():
        d = dict(hex=v[0], metallic=v[1], smooth=v[2], emission=v[3], bump=v[4])
        if len(v) > 5 and v[5]:
            x = v[5]
            d.update(tex=x.get('tex', ''), texMode=int(x.get('mode', 1)), texTile=float(x.get('tile', 0.3)), crisp=bool(x.get('crisp', False)))
        out[k] = d
    with open(PALETTE_JSON, 'w') as f:
        json.dump(out, f, indent=2)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    entry = PALETTE[name]
    hx, metal, smooth, em = entry[0], entry[1], entry[2], entry[3]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    c = srgb(hx)
    b.inputs['Base Color'].default_value = c
    m.diffuse_color = c
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = 1.0 - smooth
    if em:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = em
    # Preview-only: show UV-mapped textures in Blender renders (Unity binds them from palette.json)
    extra = entry[5] if len(entry) > 5 and entry[5] else None
    if extra and extra.get('tex') and int(extra.get('mode', 1)) == 1:
        tp = os.path.join(ROOT, 'game', 'Assets', 'Art', 'Textures', extra['tex'])
        if os.path.exists(tp):
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = bpy.data.images.load(tp, check_existing=True)
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            mix.inputs[6].default_value = c
            nt.links.new(tn.outputs['Color'], mix.inputs[7])
            nt.links.new(mix.outputs[2], b.inputs['Base Color'])
            if em:
                nt.links.new(mix.outputs[2], b.inputs['Emission Color'])
    return m


def link(me, name, m=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if m:
        o.data.materials.append(mat(m))
    return o


def active(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply_mods(o):
    active(o)
    for md in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)
    return o


def bevel(o, w, seg=2, angle=35):
    b = o.modifiers.new('b', 'BEVEL')
    b.width = w
    b.segments = seg
    b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(angle)
    b.harden_normals = False
    return apply_mods(o)


def smooth(o, angle=42):
    active(o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return o


def xform(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    o.data.transform(M)
    o.data.update()
    return o


def box(name, size, m, loc=(0, 0, 0), rot=(0, 0, 0), bv=0.012, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    if bv:
        bevel(o, min(bv, min(size) * 0.45), seg)
    xform(o, loc, rot)
    return smooth(o)


def gear(name, r_outer, teeth, thick, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Builds a real 3D mechanical toothed cogwheel (facing +-Z before rot) for hero coin machines!"""
    bm = bmesh.new()
    r_root = r_outer * 0.80
    hz = thick * 0.5
    pts = []
    for i in range(teeth):
        a0 = 2.0 * math.pi * (i + 0.00) / teeth
        a1 = 2.0 * math.pi * (i + 0.20) / teeth
        a2 = 2.0 * math.pi * (i + 0.50) / teeth
        a3 = 2.0 * math.pi * (i + 0.70) / teeth
        pts += [
            (r_root * math.cos(a0), r_root * math.sin(a0)),
            (r_outer * math.cos(a1), r_outer * math.sin(a1)),
            (r_outer * math.cos(a2), r_outer * math.sin(a2)),
            (r_root * math.cos(a3), r_root * math.sin(a3)),
        ]
    vB = [bm.verts.new((x, y, -hz)) for (x, y) in pts]
    vT = [bm.verts.new((x, y,  hz)) for (x, y) in pts]
    bm.faces.new(list(reversed(vB)))
    bm.faces.new(vT)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vB[i], vB[j], vT[j], vT[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    bevel(o, min(0.004, thick * 0.18), 1, 45)
    xform(o, loc, rot)
    return smooth(o, 38)


def uv_quad_front(name, w, h, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Flat quad facing -Y (front) with clean 0..1 UVs for wall posters & CRT monitors."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    v0 = bm.verts.new((-w * 0.5, 0, -h * 0.5))
    v1 = bm.verts.new(( w * 0.5, 0, -h * 0.5))
    v2 = bm.verts.new(( w * 0.5, 0,  h * 0.5))
    v3 = bm.verts.new((-w * 0.5, 0,  h * 0.5))
    f = bm.faces.new((v0, v1, v2, v3))
    for lp, tc in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv].uv = tc
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    xform(o, loc, rot)
    return o


def uv_slab_top(name, size, m, loc=(0, 0, 0), uv_scale=1.0):
    """Beveled floor slab with clean planar top-down UVs for tiled 1980s arcade carpet."""
    o = box(name, size, m, loc, bv=0.004)
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = ((co.x / size[0] + 0.5) * uv_scale, (co.y / size[1] + 0.5) * uv_scale)
    bm.to_mesh(me)
    bm.free()
    return o


def extrude_side_panel(name, pts_yz, thickness, m, x_center, uv_bounds=None):
    """Extrudes a 2D (y, z) silhouette along X with clean side-planar UVs (for S-curved arcade cabinets!)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    hx = thickness * 0.5
    vL = [bm.verts.new((x_center - hx, y, z)) for (y, z) in pts_yz]
    vR = [bm.verts.new((x_center + hx, y, z)) for (y, z) in pts_yz]
    fL = bm.faces.new(list(reversed(vL)))
    fR = bm.faces.new(vR)
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vL[i], vL[j], vR[j], vR[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if uv_bounds is None:
        ys = [p[0] for p in pts_yz]
        zs = [p[1] for p in pts_yz]
        uv_bounds = (min(ys), max(ys), min(zs), max(zs))
    y0, y1, z0, z1 = uv_bounds
    dy = max(1e-4, y1 - y0)
    dz = max(1e-4, z1 - z0)
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = ((co.y - y0) / dy, (co.z - z0) / dz)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    return smooth(o, 38)


def cyl(name, r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), bv=0.005, seg=2, n=28, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    if bv:
        bevel(o, min(bv, min(r, h) * 0.4), seg, 50)
    xform(o, loc, rot)
    return smooth(o)


def gear(name, r_outer, teeth, thick, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Builds a real 3D mechanical toothed cogwheel (facing +-Z before rot) for hero coin machines!"""
    bm = bmesh.new()
    r_root = r_outer * 0.80
    hz = thick * 0.5
    pts = []
    for i in range(teeth):
        a0 = 2.0 * math.pi * (i + 0.00) / teeth
        a1 = 2.0 * math.pi * (i + 0.20) / teeth
        a2 = 2.0 * math.pi * (i + 0.50) / teeth
        a3 = 2.0 * math.pi * (i + 0.70) / teeth
        pts += [
            (r_root * math.cos(a0), r_root * math.sin(a0)),
            (r_outer * math.cos(a1), r_outer * math.sin(a1)),
            (r_outer * math.cos(a2), r_outer * math.sin(a2)),
            (r_root * math.cos(a3), r_root * math.sin(a3)),
        ]
    vB = [bm.verts.new((x, y, -hz)) for (x, y) in pts]
    vT = [bm.verts.new((x, y,  hz)) for (x, y) in pts]
    bm.faces.new(list(reversed(vB)))
    bm.faces.new(vT)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vB[i], vB[j], vT[j], vT[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    bevel(o, min(0.004, thick * 0.18), 1, 45)
    xform(o, loc, rot)
    return smooth(o, 38)


def sphere(name, r, m, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), u=24, v=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    xform(o, loc, rot, scale)
    return smooth(o, 180)


def torus(name, R, r, m, loc=(0, 0, 0), rot=(0, 0, 0), n=36, k=12, arc=1.0, scale=(1, 1, 1)):
    bm = bmesh.new()
    vs = []
    steps = n if arc >= 0.999 else n + 1
    for i in range(steps):
        a = 2.0 * math.pi * arc * i / n
        ring = []
        for j in range(k):
            b = 2.0 * math.pi * j / k
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
        vs.append(ring)
    limit = n if arc >= 0.999 else n
    for i in range(limit):
        ni = (i + 1) % steps
        for j in range(k):
            nj = (j + 1) % k
            bm.faces.new((vs[i][j], vs[ni][j], vs[ni][nj], vs[i][nj]))
    if arc < 0.999:
        bm.faces.new(vs[0][::-1])
        bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    xform(o, loc, rot, scale)
    return smooth(o, 180)


def lathe(name, profile, m, loc=(0, 0, 0), rot=(0, 0, 0), n=36, scale=(1, 1, 1), angle=42):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(me, name, m)
    xform(o, loc, rot, scale)
    return smooth(o, angle)


def tube(name, pts, r, m, n=12, closed=False, radii=None):
    P = [Vector(p) for p in pts]
    bm = bmesh.new()
    rings = []
    up = Vector((0, 0, 1))
    prev = None
    for i, p in enumerate(P):
        a = P[(i - 1) % len(P)] if closed or i > 0 else p
        b = P[(i + 1) % len(P)] if closed or i < len(P) - 1 else p
        t = (b - a).normalized()
        if prev is None:
            ref = up if abs(t.z) < 0.95 else Vector((1, 0, 0))
            x = t.cross(ref).normalized()
        else:
            x = (prev - t * prev.dot(t)).normalized()
        prev = x
        y = t.cross(x)
        rr = radii[i] if radii else r
        rings.append([bm.verts.new(p + (x * math.cos(2 * math.pi * k / n) + y * math.sin(2 * math.pi * k / n)) * rr) for k in range(n)])
    L = len(rings)
    for i in range(L if closed else L - 1):
        for k in range(n):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[(i + 1) % L][(k + 1) % n], rings[(i + 1) % L][k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return smooth(link(me, name, m), 55)


def join(objs, name):
    objs = [o for o in objs if o]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    active(o)
    bpy.ops.object.material_slot_remove_unused()
    return o


def bake_ao(objs, dist=0.45, rays=28, strength=1.1, ground=None):
    """Vertex color: R = Ambient Occlusion (gritty dark crevices!), G = Scuffed Edge Wear, B = Per-part variation."""
    random.seed(17)
    allv, allf = [], []
    for o in objs:
        base = len(allv)
        M = o.matrix_world
        allv += [M @ v.co for v in o.data.vertices]
        allf += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
    if ground is not None:
        b = len(allv)
        allv += [Vector((-12, -12, ground)), Vector((12, -12, ground)), Vector((12, 12, ground)), Vector((-12, 12, ground))]
        allf.append((b, b + 1, b + 2, b + 3))
    tree = BVHTree.FromPolygons(allv, allf, epsilon=0)
    dirs = []
    for i in range(rays):
        z = (i + 0.5) / rays
        a = i * 2.399963
        rr = math.sqrt(max(0.0, 1.0 - z * z))
        dirs.append(Vector((rr * math.cos(a), rr * math.sin(a), z)))

    for o in objs:
        me = o.data
        M = o.matrix_world
        N = M.to_3x3()
        while me.color_attributes:
            me.color_attributes.remove(me.color_attributes[0])
        att = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        conv = [0.0] * len(me.vertices)
        cnt = [0] * len(me.vertices)
        for e in me.edges:
            va, vb = me.vertices[e.vertices[0]], me.vertices[e.vertices[1]]
            d = vb.co - va.co
            if d.length < 1e-7:
                continue
            d.normalize()
            conv[va.index] -= va.normal.dot(d)
            conv[vb.index] += vb.normal.dot(d)
            cnt[va.index] += 1
            cnt[vb.index] += 1
        part_var = random.uniform(0.14, 0.86)
        vals = []
        for v in me.vertices:
            n = (N @ v.normal).normalized()
            p = M @ v.co + n * 0.002
            q = n.to_track_quat('Z', 'Y')
            hit = 0.0
            for d in dirs:
                wd = q @ d
                loc, _, _, dhit = tree.ray_cast(p, wd, dist)
                if loc is not None:
                    hit += 1.0 - dhit / dist
            ao = max(0.18, 1.0 - (hit / rays) * strength * 1.55)
            wear = min(1.0, max(0.0, (conv[v.index] / max(1, cnt[v.index])) * 1.9))
            vals.append((ao, wear, part_var, 1.0))
        for p in me.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                att.data[li].color = vals[vi]


def export(objs, rel_path, do_bake=True, ao_dist=0.45, ground=None):
    if not isinstance(objs, (list, tuple)):
        objs = [objs]
    if do_bake:
        bake_ao(objs, dist=ao_dist, ground=ground)
    else:
        for o in objs:
            me = o.data
            while me.color_attributes:
                me.color_attributes.remove(me.color_attributes[0])
            att = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
            for p in me.polygons:
                for li in p.loop_indices:
                    att.data[li].color = (0.85, 0.14, 0.5, 1.0)
    out = os.path.join(MODELS, rel_path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=out,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        colors_type='LINEAR',
        bake_anim=False,
    )
    print(f'Exported {rel_path} ({len(objs)} obj)')
