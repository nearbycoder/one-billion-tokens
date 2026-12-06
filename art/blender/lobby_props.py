"""Premium stylized 1980s arcade lobby props for One Billion Tokens.
Concepts: art/concepts/v2_props_lobby.png, art/concepts/v2_env_lobby.png

Exports to game/Assets/Art/Models/Machines/:
  ArcadeCabRed.fbx   - cherry "STAR BLASTER" upright (1P stick + 6 buttons, brass trim)
  ArcadeCabPink.fbx  - hot-pink "NEON NIBBLER" upright (2P panel, teal trim, tall marquee)
  PinballMachine.fbx - "JACKPOT JUNCTION" table w/ lit backglass, playfield under glass
  SodaMachine.fbx    - "FIZZ-O COLA" machine w/ lit front panel & selection column
  ArcadeStool.fbx    - tufted vinyl star stool on brass legs
  TrophyCase.fbx     - octagonal brass & glass trophy tower

Pivot: floor centre, front faces Blender -Y. Materials: pal_lobby.py (+ shared Glass/Rubber_Dark).
Run: blender -b --factory-startup -P art/blender/lobby_props.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import kit_lobby as K


# =====================================================================================
# 1. UPRIGHT ARCADE CABINETS
# =====================================================================================
CAB_STYLES = {
    'red': dict(
        body='Lobby_CabRed', front='Lobby_CabRedDk', trim='Lobby_Brass', stripe1='Lobby_Cream', stripe2='Lobby_Teal',
        crt='Lobby_CRT_StarBlaster', marquee='Lobby_Marquee_StarBlaster', mq_h=0.30, mq_uv=(0.0, 0.752, 1.0, 0.988), art_uv=(0.0, 1.0, 0.0, 1.0),
        plate='Lobby_BlackGloss', coin='Lobby_LitRed', layout='1p',
        stick='Lobby_BtnRed', btns=['Lobby_BtnCream', 'Lobby_BtnCream', 'Lobby_BtnCream', 'Lobby_BtnYellow'],
    ),
    'pink': dict(
        body='Lobby_CabPink', front='Lobby_Plum', trim='Lobby_BtnTeal', stripe1='Lobby_Cream', stripe2='Lobby_TealDk',
        crt='Lobby_CRT_NeonNibbler', marquee='Lobby_Marquee_NeonNibbler', mq_h=0.36, mq_uv=(0.0, 0.672, 1.0, 0.985), art_uv=(0.10, 1.0, 0.16, 1.0),
        plate='Lobby_Teal', coin='Lobby_LitAmber', layout='2p',
        stick='Lobby_BtnYellow', btns=['Lobby_BtnPink', 'Lobby_BtnCream', 'Lobby_BtnYellow'],
    ),
}

XO, XI = 0.56, 0.51            # side panel outer / inner x
BASE_Z = 0.07                  # top of brass plinth


def cab_profile(mq_h):
    top = 1.90 + mq_h
    corners = [
        ((-0.40, BASE_Z), 0.0),
        ((-0.40, 0.84), 0.035),
        ((-0.625, 0.945), 0.03),
        ((-0.625, 1.06), 0.025),
        ((-0.43, 1.115), 0.06),
        ((-0.345, 1.42), 0.30),
        ((-0.27, 1.72), 0.10),
        ((-0.50, 1.885), 0.05),
        ((-0.50, top), 0.04),
        ((0.385, top), 0.04),
        ((0.42, BASE_Z), 0.0),
    ]
    return K.fillet([p for p, _ in corners], [r for _, r in corners], seg=5), top


def build_arcade_cab(style):
    S = CAB_STYLES[style]
    prof, top = cab_profile(S['mq_h'])
    parts = []
    add = parts.append

    # ---- Side panels (S-curve) + T-molding + side vinyl decal & racing stripes ----
    y0, span = -0.625, 1.045
    au0, au1, av0, av1 = S['art_uv']
    H = span * ((av1 - av0) * 1024.0) / ((au1 - au0) * 768.0)   # keep CabinetArt pixel aspect
    inset = K.offset(prof, 0.032)
    z_top_art = max(p[1] for p in inset)
    z0 = z_top_art - H
    cut_a, cut_b = (-0.8, 0.84), (0.6, 1.18)

    def shifted(a, b, dz):
        return (a[0], a[1] + dz), (b[0], b[1] + dz)

    art = K.clip(inset, cut_a, cut_b)
    s1a, s1b = shifted(cut_a, cut_b, -0.035)
    s1c, s1d = shifted(cut_a, cut_b, -0.115)
    stripe1 = K.clip(K.clip(inset, s1b, s1a), s1c, s1d)
    s2a, s2b = shifted(cut_a, cut_b, -0.145)
    s2c, s2d = shifted(cut_a, cut_b, -0.175)
    stripe2 = K.clip(K.clip(inset, s2b, s2a), s2c, s2d)

    for sx, nm in ((-1, 'L'), (1, 'R')):
        a_in, a_out = sx * XI, sx * XO
        add(K.prism(f'Side{nm}', prof, 'x', min(a_in, a_out), max(a_in, a_out), S['body']))
        add(K.tube_poly(f'TMold{nm}', prof, 'x', sx * (XO + XI) / 2, 0.024, S['trim'], n=8, push=0.010))
        xd = sx * (XO + 0.0025)
        add(K.decal(f'Vinyl{nm}', art, 'x', xd, 'Lobby_SideArt', sx,
                    uv=lambda u, v: (au0 + (u - y0) / span * (au1 - au0), av0 + (v - z0) / H * (av1 - av0))))
        add(K.decal(f'Stripe1{nm}', stripe1, 'x', xd, S['stripe1'], sx))
        add(K.decal(f'Stripe2{nm}', stripe2, 'x', xd, S['stripe2'], sx))
        for k, yy in enumerate((-0.28, 0.02, 0.32)):
            add(K.stud(f'SideScrew{nm}{k}', 0.011, 'Lobby_Brass', loc=(sx * (XO + 0.001), yy, 0.16), rot=(0, sx * 90, 0)))

    # ---- Brass plinth, core body, back ----
    add(C.box('Plinth', (1.15, 0.86, BASE_Z), 'Lobby_Brass', (0, 0.01, BASE_Z / 2), bv=0.014, seg=2))
    add(C.box('Core', (2 * XI, 0.57, top - BASE_Z - 0.03), S['front'], (0, 0.10, BASE_Z + (top - BASE_Z - 0.03) / 2), bv=0))

    # ---- Lower front panel, coin door, kick vents ----
    add(K.prism('LowerFront', [(-0.392, BASE_Z), (-0.392, 0.83), (-0.18, 0.83), (-0.18, BASE_Z)], 'x', -XI, XI, S['front'], bv=0.006))
    cz = 0.53
    add(K.frame('CoinFrame', K.rrect(0.40, 0.44, 0.035, 3), K.rrect(0.34, 0.38, 0.022, 3), S['trim'], 0.024,
                inner_depth=0.014, loc=(0, -0.414, cz)))
    add(K.panel('CoinPlate', 0.35, 0.39, 0.012, 0.022, 'Lobby_Steel', loc=(0, -0.398, cz), bv=0.003, seg=1))
    for k, sx in enumerate((-0.075, 0.075)):
        add(K.panel(f'MechHousing{k}', 0.078, 0.12, 0.02, 0.012, 'Lobby_BlackGloss', loc=(sx, -0.408, cz + 0.07), bv=0.004))
        add(K.panel(f'CoinLamp{k}', 0.050, 0.082, 0.012, 0.008, S['coin'], loc=(sx, -0.420, cz + 0.07), bv=0.003))
        add(C.box(f'CoinSlot{k}', (0.008, 0.008, 0.052), 'Lobby_BlackMatte', (sx, -0.426, cz + 0.07), bv=0.002, seg=1))
        add(K.lathe(f'Reject{k}', [(0, 0.012), (0.009, 0.011), (0.013, 0.006), (0.014, 0.0), (0, 0)], 'Lobby_Steel',
                    loc=(sx, -0.404, cz - 0.035), rot=(90, 0, 0), n=12))
    add(K.lathe('Lock', [(0, 0.014), (0.012, 0.013), (0.016, 0.008), (0.017, 0.0), (0, 0)], 'Lobby_Brass',
                loc=(0.115, -0.404, cz - 0.13), rot=(90, 0, 0), n=12))
    add(C.box('KeyWay', (0.004, 0.006, 0.014), 'Lobby_BlackMatte', (0.115, -0.419, cz - 0.13), bv=0, seg=1))
    add(K.frame('ReturnCup', K.rrect(0.10, 0.06, 0.015, 2), K.rrect(0.07, 0.035, 0.01, 2), 'Lobby_Steel', 0.02,
                inner_depth=0.03, loc=(-0.07, -0.41, cz - 0.13)))
    for k, (sx, sz) in enumerate(((-0.17, 0.19), (0.17, 0.19), (-0.17, -0.19), (0.17, -0.19))):
        add(K.stud(f'DoorScrew{k}', 0.008, 'Lobby_Steel', loc=(sx, -0.415, cz + sz), rot=(90, 0, 0), n=6))
    # kick vent: dark recess with chunky brass slats
    add(K.panel('VentRecess', 0.50, 0.17, 0.012, 0.02, 'Lobby_BlackMatte', loc=(0, -0.396, 0.205), bv=0.003, seg=1))
    for k in range(4):
        add(C.cyl(f'VentSlat{k}', 0.011, 0.47, S['trim'], (0, -0.404, 0.145 + k * 0.04), rot=(0, 90, 0), bv=0.003, seg=1, n=10))
    add(K.panel('KickPlate', 2 * XI - 0.02, 0.045, 0.008, 0.008, 'Lobby_Steel', loc=(0, -0.397, BASE_Z + 0.03), bv=0.002, seg=1))

    # ---- Control panel ----
    cp = [(-0.392, 0.79), (-0.612, 0.94), (-0.612, 1.055), (-0.42, 1.107), (-0.33, 1.10), (-0.33, 0.79)]
    add(K.prism('CtrlPanel', K.fillet(cp, [0, 0.02, 0.02, 0.015, 0, 0], 3), 'x', -XI, XI, S['body'], bv=0.004))
    p0, p1 = (-0.612, 1.055), (-0.42, 1.107)
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    org = (0, (p0[0] + p1[0]) / 2 + 0.006, (p0[1] + p1[1]) / 2 - 0.002)
    add(K.slab('CtrlPlate', 2 * XI - 0.03, 0.172, 0.008, 0.02, S['plate'], loc=org, rot=(ang, 0, 0), bv=0.003, seg=1))
    add(C.cyl('CtrlEdge', 0.014, 2 * XI, S['trim'], (0, -0.618, 1.052), rot=(0, 90, 0), bv=0.003, seg=1, n=12))
    PH = 0.008  # plate thickness

    def at(x, v, h=0.0):
        return K.on_plane(org, ang, (x, v, PH + h))

    def joystick(tag, x, v, ball_m):
        add(K.lathe(f'Washer{tag}', [(0, 0.007), (0.036, 0.006), (0.043, 0.0), (0, 0)], 'Lobby_BlackGloss', loc=at(x, v), rot=(ang, 0, 0), n=16))
        add(C.cyl(f'Shaft{tag}', 0.0085, 0.08, 'Lobby_BlackGloss', loc=at(x, v, 0.042), rot=(ang, 0, 0), bv=0, n=10))
        add(C.sphere(f'Ball{tag}', 0.044, ball_m, loc=at(x, v, 0.098), rot=(ang, 0, 0), u=18, v=12))

    def btn(tag, x, v, m, r=0.025):
        parts.extend(K.button(f'Btn{tag}', r, m, 'Lobby_BlackGloss', loc=at(x, v), rot=(ang, 0, 0), n=16))

    if S['layout'] == '1p':
        joystick('P1', -0.27, 0.0, S['stick'])
        for k, (bx, bv_) in enumerate(((-0.09, -0.004), (0.02, 0.008), (0.13, 0.008), (0.24, -0.004))):
            btn(k, bx, bv_, S['btns'][k], r=0.031)
        btn('S1', 0.39, 0.03, 'Lobby_BtnRed', r=0.015)
        btn('S2', 0.45, 0.03, 'Lobby_BtnRed', r=0.015)
    else:
        for pi, base in enumerate((-0.41, 0.09)):
            joystick(f'P{pi}', base, 0.0, S['stick'])
            for k, (bx, bv_) in enumerate(((0.12, -0.008), (0.21, 0.016), (0.30, -0.008))):
                btn(f'{pi}{k}', base + bx, bv_, S['btns'][k], r=0.028)
        btn('S1', -0.015, 0.035, 'Lobby_BtnCream', r=0.012)
        btn('S2', -0.015, -0.035, 'Lobby_BtnCream', r=0.012)

    # ---- Monitor: bezel + recessed bulged CRT ----
    b0, b1 = (-0.398, 1.112), (-0.252, 1.722)
    mang = -math.degrees(math.atan2(b1[0] - b0[0], b1[1] - b0[1]))
    mlen = math.hypot(b1[0] - b0[0], b1[1] - b0[1])
    mc = (0, (b0[0] + b1[0]) / 2, (b0[1] + b1[1]) / 2)
    add(K.frame('Bezel', K.rrect(2 * XI, mlen, 0.015, 3), K.rrect(0.70, 0.525, 0.05, 3), 'Lobby_BlackGloss', 0.05,
                inner_depth=0.075, loc=mc, rot=(mang, 0, 0)))
    add(K.uv_plane('CRT', 0.74, 0.56, S['crt'], loc=K.on_plane(mc, mang, (0, 0.072, 0)), rot=(mang, 0, 0), nx=10, ny=8, bulge=0.03))
    # ---- Speaker panel + grilles ----
    sp = [(-0.252, 1.722), (-0.49, 1.885), (-0.47, 1.905), (-0.20, 1.74)]
    add(K.prism('Speaker', sp, 'x', -XI, XI, 'Lobby_BlackMatte'))
    s0, s1 = sp[0], sp[1]
    d = (s1[0] - s0[0], s1[1] - s0[1])
    # normal of the speaker face points down/forward: (-dy, dx) normalised in (y,z)
    ny_, nz_ = -d[1], d[0]
    nl = math.hypot(ny_, nz_)
    ny_, nz_ = ny_ / nl, nz_ / nl
    rotx = math.degrees(math.atan2(-ny_, nz_))
    smid = ((s0[0] + s1[0]) / 2 + ny_ * 0.002, (s0[1] + s1[1]) / 2 + nz_ * 0.002)
    for k, sx in enumerate((-0.30, 0.30)):
        add(K.lathe(f'Grille{k}', [(0, 0.004), (0.035, 0.004), (0.040, 0.008), (0.062, 0.006), (0.066, 0.0), (0, 0)],
                    'Lobby_BlackGloss', loc=(sx, smid[0], smid[1]), rot=(rotx, 0, 0), n=20))
        add(K.lathe(f'GrilleRing{k}', [(0.066, 0.0), (0.072, 0.0), (0.072, 0.006), (0.066, 0.008)], S['trim'],
                    loc=(sx, smid[0], smid[1]), rot=(rotx, 0, 0), n=20, closed=True))

    # ---- Marquee: housing, lit art, retainer frame ----
    mz0, mz1 = 1.885, top - 0.01
    add(K.prism('MarqBox', [(-0.488, mz0), (-0.488, mz1), (-0.17, mz1), (-0.17, mz0)], 'x', -XI, XI, S['front']))
    mh = mz1 - mz0
    add(K.frame('MarqFrame', K.rrect(2 * XI, mh, 0.012, 2), K.rrect(0.96, mh - 0.05, 0.008, 2), 'Lobby_BlackGloss', 0.02,
                loc=(0, -0.506, (mz0 + mz1) / 2)))
    add(K.uv_plane('MarqArt', 0.97, mh - 0.04, S['marquee'], uvr=S['mq_uv'], loc=(0, -0.494, (mz0 + mz1) / 2)))
    for k, zz in enumerate((mz0 + 0.008, mz1 - 0.008)):
        add(C.cyl(f'MarqRail{k}', 0.009, 2 * XI, S['trim'], (0, -0.512, zz), rot=(0, 90, 0), bv=0.002, seg=1, n=10))
    add(C.box('TopCap', (2 * XI, 0.875, 0.02), S['body'], (0, -0.0525, top - 0.01), bv=0.005, seg=1))

    return parts


# =====================================================================================
# 2. PINBALL MACHINE  "JACKPOT JUNCTION"
# =====================================================================================
PB_HX, PB_WALL = 0.37, 0.035          # cabinet half width, wall thickness
PB_Y0, PB_Y1 = -0.68, 0.68            # cabinet front / back
PB_SLOPE = math.radians(6.5)
PB_ZF = 0.98                          # rail top at the front


def pb_top(y):
    return PB_ZF + (y - PB_Y0) * math.tan(PB_SLOPE)


def build_pinball():
    parts = []
    add = parts.append
    body, accent, trim = 'Lobby_Teal', 'Lobby_Burgundy', 'Lobby_Brass'
    H = 0.30
    zt0, zt1 = pb_top(PB_Y0), pb_top(PB_Y1)
    side = [(PB_Y0, zt0 - H), (PB_Y1, zt1 - H), (PB_Y1, zt1), (PB_Y0, zt0)]
    side_f = K.fillet(side, 0.02, 3)
    xi = PB_HX - PB_WALL
    pf_drop = 0.085                    # playfield below rail top
    # ---- tub: side walls, front & back walls, inner playfield block ----
    for sx, nm in ((-1, 'L'), (1, 'R')):
        add(K.prism(f'Wall{nm}', side_f, 'x', min(sx * xi, sx * PB_HX), max(sx * xi, sx * PB_HX), body, bv=0.006))
        # side swoosh stripes
        ins = K.offset(side, 0.03)
        a, b = (-0.40, zt0 - H - 0.2), (0.30, zt1 + 0.2)
        def band(o0, o1):
            return K.clip(K.clip(ins, (b[0] + o0, b[1]), (a[0] + o0, a[1])), (a[0] + o1, a[1]), (b[0] + o1, b[1]))
        xd = sx * (PB_HX + 0.0025)
        add(K.decal(f'PStripeA{nm}', band(0.0, 0.11), 'x', xd, 'Lobby_Cream', sx))
        add(K.decal(f'PStripeB{nm}', band(0.14, 0.22), 'x', xd, accent, sx))
        add(K.decal(f'PStripeC{nm}', band(0.25, 0.28), 'x', xd, 'Lobby_Cream', sx))
    add(K.prism('FrontWall', [(PB_Y0, zt0 - H), (PB_Y0 + PB_WALL, zt0 - H), (PB_Y0 + PB_WALL, zt0 - 0.01), (PB_Y0, zt0 - 0.01)], 'x', -xi, xi, accent, bv=0.004))
    add(K.prism('BackWall', [(PB_Y1 - PB_WALL, zt1 - H), (PB_Y1, zt1 - H), (PB_Y1, zt1 - 0.01), (PB_Y1 - PB_WALL, zt1 - 0.01)], 'x', -xi, xi, body, bv=0.004))
    yb0, yb1 = PB_Y0 + PB_WALL, PB_Y1 - PB_WALL
    add(K.prism('PlayBlock', [(yb0, pb_top(yb0) - H + 0.02), (yb1, pb_top(yb1) - H + 0.02), (yb1, pb_top(yb1) - pf_drop), (yb0, pb_top(yb0) - pf_drop)],
                'x', -xi, xi, 'Lobby_Playfield'))
    # ---- side rails & lockdown bar ----
    for sx, nm in ((-1, 'L'), (1, 'R')):
        add(C.box(f'SideRail{nm}', (0.05, PB_Y1 - PB_Y0 - 0.02, 0.026), trim, (sx * (PB_HX - 0.018), 0, pb_top(0) + 0.006),
                  rot=(math.degrees(PB_SLOPE), 0, 0), bv=0.01, seg=2))
    add(K.prism('LockBar', K.fillet([(PB_Y0 - 0.012, zt0 - 0.03), (PB_Y0 + 0.085, zt0 - 0.03 + 0.085 * math.tan(PB_SLOPE)),
                                     (PB_Y0 + 0.085, zt0 + 0.018 + 0.085 * math.tan(PB_SLOPE)), (PB_Y0 - 0.012, zt0 + 0.018)], 0.012, 3),
                'x', -PB_HX - 0.008, PB_HX + 0.008, trim, bv=0.004))
    # ---- playfield (local frame tilted by the slope) ----
    ang = math.degrees(PB_SLOPE)
    pc = (0, 0, pb_top(0) - pf_drop)

    def P(x, v, h=0.0):
        return K.on_plane(pc, ang, (x, v, h))

    def flat(name, pts, m, h=0.0015):
        o = K.decal(name, pts, 'z', h, m, 1)
        C.xform(o, pc, (ang, 0, 0))
        return o

    def raised(name, pts, m, h0, h1, bv=0.0):
        o = K.prism(name, pts, 'z', h0, h1, m, bv=bv)
        C.xform(o, pc, (ang, 0, 0))
        return o

    # centre star medallion + insert lights
    add(flat('StarRing', K.circle(0.150, 32, 0, -0.02), 'Lobby_Navy', 0.0008))
    add(raised('StarInlay', K.star(0.125, 0.052, 5, 90, 0, -0.02), 'Lobby_BtnYellow', 0.0, 0.004, bv=0.0015))
    for k in range(10):
        a = math.radians(90 + 36 * k)
        add(flat(f'RingLamp{k}', K.circle(0.012, 10, 0.15 * math.cos(a), -0.02 + 0.15 * math.sin(a)), 'Lobby_LitAmber' if k % 2 else 'Lobby_LitRed'))
    for k, xx in enumerate((-0.11, 0.0, 0.11)):
        tri = [(xx - 0.025, 0.145), (xx + 0.025, 0.145), (xx, 0.20)]
        add(flat(f'ArrowLamp{k}', tri, ('Lobby_LitRed', 'Lobby_LitCream', 'Lobby_LitRed')[k]))
    for sx in (-1, 1):
        add(flat(f'FlipArrow{sx}', [(sx * 0.07, -0.30), (sx * 0.11, -0.25), (sx * 0.03, -0.25)][::sx], 'Lobby_NeonTeal'))
    # pop bumpers
    for k, (bx, bvv) in enumerate(((-0.11, 0.29), (0.11, 0.29), (0.0, 0.39))):
        add(K.lathe(f'BumpSkirt{k}', [(0, 0.004), (0.058, 0.004), (0.06, 0.0), (0, 0)], 'Lobby_Chrome', loc=P(bx, bvv), rot=(ang, 0, 0), n=18))
        add(K.lathe(f'BumpBody{k}', [(0, 0.045), (0.040, 0.045), (0.040, 0.004), (0, 0.004)], 'Lobby_LitAmber', loc=P(bx, bvv), rot=(ang, 0, 0), n=18))
        add(K.lathe(f'BumpCap{k}', [(0, 0.070), (0.030, 0.068), (0.050, 0.060), (0.056, 0.050), (0.054, 0.045), (0, 0.045)],
                    'Lobby_BtnRed', loc=P(bx, bvv), rot=(ang, 0, 0), n=18))
        o = K.prism(f'BumpStar{k}', K.star(0.024, 0.010), 'z', 0.0685, 0.0715, 'Lobby_BtnCream')
        C.xform(o, P(bx, bvv), (ang, 0, 0))
        add(o)
    # slingshots + rubbers
    for sx, nm in ((-1, 'L'), (1, 'R')):
        tri = [(sx * 0.255, -0.18), (sx * 0.255, -0.36), (sx * 0.155, -0.40)]
        add(raised(f'Sling{nm}', K.fillet(tri, 0.012, 2), 'Lobby_BtnCream', 0.0, 0.035, bv=0.004))
        e0, e1 = (sx * 0.247, -0.20), (sx * 0.17, -0.385)
        rub = C.tube(f'SlingRub{nm}', [P(e0[0], e0[1], 0.018), P(e1[0], e1[1], 0.018)], 0.007, 'Lobby_BtnRed', n=8)
        add(rub)
        # inlane / outlane wire guides
        g = [(sx * 0.30, -0.12), (sx * 0.30, -0.40), (sx * 0.20, -0.47), (sx * 0.12, -0.50)]
        add(C.tube(f'Guide{nm}', [P(u, v, 0.02) for u, v in g], 0.005, 'Lobby_Chrome', n=6))
    # flippers
    for sx, nm in ((-1, 'L'), (1, 'R')):
        pv = (sx * 0.115, -0.52)
        L, r0, r1 = 0.105, 0.019, 0.010
        a = math.radians(-90 - sx * 62)   # pointing down & inward
        tip = (pv[0] + L * math.cos(a), pv[1] + L * math.sin(a))
        hull = [(pv[0] + r0 * math.cos(a + math.pi / 2 + math.pi * i / 6), pv[1] + r0 * math.sin(a + math.pi / 2 + math.pi * i / 6)) for i in range(7)] + \
               [(tip[0] + r1 * math.cos(a - math.pi / 2 + math.pi * i / 6), tip[1] + r1 * math.sin(a - math.pi / 2 + math.pi * i / 6)) for i in range(7)]
        add(raised(f'Flipper{nm}', hull, 'Lobby_BtnCream', 0.003, 0.028, bv=0.003))
        add(K.lathe(f'FlipCap{nm}', [(0, 0.031), (0.010, 0.031), (0.011, 0.0), (0, 0.0)], 'Lobby_BtnRed', loc=P(*pv), rot=(ang, 0, 0), n=10))
    # top arch, plunger lane, lane posts, apron, drop targets, balls
    arch = []
    for k in range(17):
        t = math.pi * k / 16
        arch.append((0.315 * math.cos(t), 0.36 + 0.21 * math.sin(t)))
    inner = [(0.30 * math.cos(math.pi * k / 16), 0.36 + 0.195 * math.sin(math.pi * k / 16)) for k in range(16, -1, -1)]
    add(raised('TopArch', arch + inner, 'Lobby_BtnCream', 0.0, 0.04, bv=0.003))
    add(raised('LaneWall', K.rrect(0.012, 0.95, 0.005, 1, 0.268, -0.135), 'Lobby_BtnCream', 0.0, 0.035, bv=0.002))
    for k, xx in enumerate((-0.105, -0.035, 0.035, 0.105)):
        add(C.cyl(f'LanePost{k}', 0.008, 0.04, 'Lobby_Chrome', P(xx, 0.50, 0.02), rot=(ang, 0, 0), bv=0.002, seg=1, n=8))
    for k, xx in enumerate((-0.07, 0.0, 0.07)):
        add(flat(f'LaneLamp{k}', K.circle(0.014, 12, xx, 0.49), 'Lobby_LitCream'))
    for k in range(3):
        add(raised(f'DropTgt{k}', K.rrect(0.012, 0.045, 0.003, 1, -0.285, 0.02 + k * 0.055), ('Lobby_BtnYellow', 'Lobby_BtnPink', 'Lobby_BtnYellow')[k], 0.0, 0.04, bv=0.002))
    add(raised('Apron', K.fillet([(-xi, -0.655), (xi, -0.655), (xi, -0.57), (0.08, -0.57), (0.0, -0.555), (-0.08, -0.57), (-xi, -0.57)], [0, 0, 0, 0.02, 0.02, 0.02, 0], 2),
               'Lobby_BtnCream', 0.0, 0.02, bv=0.003))
    add(C.sphere('Ball0', 0.0135, 'Lobby_Chrome', P(0.29, -0.50, 0.0135), u=14, v=10))
    add(C.sphere('Ball1', 0.0135, 'Lobby_Chrome', P(0.03, -0.22, 0.0135), u=14, v=10))
    # playfield glass
    add(K.decal('PlayGlass', K.rrect(2 * xi, PB_Y1 - PB_Y0 - 0.08, 0.004, 1), 'z', pf_drop - 0.018, 'Glass', 1, loc=pc, rot=(ang, 0, 0)))

    # ---- front: coin door, start button, plunger; side flipper buttons ----
    fz = (zt0 - H + zt0) / 2 - 0.01
    add(K.frame('PCoinFrame', K.rrect(0.32, 0.20, 0.025, 3), K.rrect(0.27, 0.155, 0.015, 3), trim, 0.02, inner_depth=0.012, loc=(0, PB_Y0 - 0.018, fz)))
    add(K.panel('PCoinPlate', 0.28, 0.165, 0.01, 0.016, 'Lobby_Steel', loc=(0, PB_Y0 - 0.005, fz), bv=0.002, seg=1))
    for k, sx in enumerate((-0.055, 0.055)):
        add(K.panel(f'PMech{k}', 0.06, 0.09, 0.016, 0.01, 'Lobby_BlackGloss', loc=(sx, PB_Y0 - 0.014, fz + 0.012), bv=0.003))
        add(K.panel(f'PCoinLamp{k}', 0.038, 0.06, 0.01, 0.006, 'Lobby_LitRed', loc=(sx, PB_Y0 - 0.024, fz + 0.012), bv=0.002))
        add(C.box(f'PCoinSlot{k}', (0.006, 0.006, 0.04), 'Lobby_BlackMatte', (sx, PB_Y0 - 0.029, fz + 0.012), bv=0.0015, seg=1))
    add(K.lathe('PLock', [(0, 0.012), (0.011, 0.011), (0.014, 0.0), (0, 0)], trim, loc=(0.105, PB_Y0 - 0.008, fz - 0.05), rot=(90, 0, 0), n=10))
    parts.extend(K.button('Start', 0.016, 'Lobby_BtnCream', 'Lobby_Chrome', loc=(-0.25, PB_Y0, zt0 - 0.07), rot=(90, 0, 0), n=14))
    pz = zt0 - 0.075
    add(K.lathe('PlungerRing', [(0.018, 0.0), (0.030, 0.0), (0.030, 0.008), (0.018, 0.012)], 'Lobby_Chrome', loc=(0.27, PB_Y0, pz), rot=(90, 0, 0), n=14, closed=True))
    add(C.cyl('PlungerRod', 0.006, 0.09, 'Lobby_Chrome', (0.27, PB_Y0 - 0.045, pz), rot=(90, 0, 0), bv=0, n=8))
    add(K.lathe('PlungerKnob', [(0, 0.0), (0.012, 0.0), (0.020, 0.012), (0.022, 0.035), (0.018, 0.048), (0, 0.05)], 'Lobby_BtnRed',
                loc=(0.27, PB_Y0 - 0.085, pz), rot=(90, 0, 0), n=14))
    for sx in (-1, 1):
        parts.extend(K.button(f'FlipBtn{sx}', 0.017, 'Lobby_BtnRed', 'Lobby_Chrome', loc=(sx * PB_HX, PB_Y0 + 0.09, zt0 - 0.07), rot=(0, sx * 90, 0), n=14))

    # ---- legs: brass, tapered, splayed, with brackets & levelers ----
    for sx in (-1, 1):
        for sy in (-1, 1):
            yy = sy * (abs(PB_Y0) - 0.05)
            ztop = pb_top(yy) - H
            lx, ly = sx * (PB_HX - 0.05), yy
            add(C.box(f'LegBracket{sx}{sy}', (0.10, 0.10, 0.10), trim, (sx * (PB_HX - 0.045), yy, ztop + 0.03), bv=0.012, seg=2))
            for bz in (0.055, 0.005):
                add(K.stud(f'LegBolt{sx}{sy}{bz}', 0.011, 'Lobby_Steel', loc=(sx * (PB_HX + 0.006), yy, ztop + bz + 0.01), rot=(0, sx * 90, 0), n=6))
            sp = math.radians(4.0)
            Lh = (ztop + 0.02 - 0.06) / math.cos(sp)
            leg = K.lathe(f'Leg{sx}{sy}', [(0, 0.0), (0.042, 0.0), (0.028, -Lh), (0, -Lh)], trim, n=4, a0=math.radians(45), angle=30)
            C.bevel(leg, 0.006, 1, 30)
            C.smooth(leg, 30)
            C.xform(leg, (lx, ly, ztop + 0.02), (sy * 4.0, -sx * 4.0, 0))
            add(leg)
            fx, fy_ = lx + sx * Lh * math.sin(sp), ly + sy * Lh * math.sin(sp)
            add(C.cyl(f'LevelRod{sx}{sy}', 0.008, 0.05, 'Lobby_Steel', (fx, fy_, 0.045), bv=0, n=8))
            add(K.lathe(f'LevelFoot{sx}{sy}', [(0, 0.028), (0.022, 0.028), (0.032, 0.012), (0.032, 0.0), (0, 0.0)], 'Rubber_Dark', loc=(fx, fy_, 0), n=14))

    # ---- backbox ----
    bw, bd, bh = 0.80, 0.22, 0.80
    by = 0.60 + bd / 2
    bz0 = zt1 + 0.035
    add(C.box('Neck', (0.62, 0.18, 0.08), 'Lobby_BlackMatte', (0, by + 0.01, zt1 - 0.005), bv=0.01, seg=1))
    add(C.box('Backbox', (bw, bd, bh), body, (0, by, bz0 + bh / 2), bv=0.022, seg=3))
    fy = by - bd / 2
    gz = bz0 + 0.43
    add(K.frame('GlassFrame', K.rrect(0.76, 0.60, 0.03, 3), K.rrect(0.70, 0.525, 0.015, 3), trim, 0.022, inner_depth=0.016, loc=(0, fy - 0.02, gz)))
    add(K.uv_plane('Backglass', 0.705, 0.53, 'Lobby_Backglass', loc=(0, fy - 0.004, gz)))
    add(K.panel('SpeakerPanel', 0.74, 0.10, 0.012, 0.02, 'Lobby_BlackMatte', loc=(0, fy - 0.006, bz0 + 0.07), bv=0.003, seg=1))
    for k, sx in enumerate((-0.24, 0.24)):
        add(K.lathe(f'PSpk{k}', [(0, 0.006), (0.03, 0.006), (0.036, 0.0), (0, 0.0)], 'Lobby_BlackGloss', loc=(sx, fy - 0.012, bz0 + 0.07), rot=(90, 0, 0), n=16))
    add(K.panel('ScoreLamp', 0.24, 0.045, 0.012, 0.01, 'Lobby_LitAmber', loc=(0, fy - 0.014, bz0 + 0.07), bv=0.003, seg=1))
    for sx in (-1, 1):
        # backbox side stripe + top beacons
        add(K.decal(f'BBStripe{sx}', K.rrect(bd - 0.06, 0.06, 0.01, 1, by, bz0 + 0.62), 'x', sx * (bw / 2 + 0.0025), accent, sx))
        add(K.decal(f'BBStripe2{sx}', K.rrect(bd - 0.06, 0.02, 0.006, 1, by, bz0 + 0.57), 'x', sx * (bw / 2 + 0.0025), 'Lobby_Cream', sx))
        add(K.lathe(f'BeaconBase{sx}', [(0, 0.022), (0.04, 0.022), (0.046, 0.0), (0, 0.0)], trim, loc=(sx * 0.31, by - 0.03, bz0 + bh), n=14))
        add(K.lathe(f'Beacon{sx}', [(0, 0.085), (0.02, 0.082), (0.034, 0.066), (0.038, 0.04), (0.036, 0.022), (0, 0.022)], 'Lobby_LitRed',
                    loc=(sx * 0.31, by - 0.03, bz0 + bh), n=14))
    add(C.box('BBCrown', (bw + 0.02, bd + 0.02, 0.03), trim, (0, by, bz0 + bh - 0.005), bv=0.01, seg=2))
    return parts


# =====================================================================================
# 3. SODA MACHINE  "FIZZ-O COLA"
# =====================================================================================
def build_soda():
    parts = []
    add = parts.append
    body, crown, accent, trim = 'Lobby_Teal', 'Lobby_Cream', 'Lobby_Burgundy', 'Lobby_Brass'
    W, D, Ht = 1.04, 0.82, 2.12
    y0, y1 = -D / 2, D / 2
    zb = 0.05
    prof = K.fillet([(y0, zb), (y1, zb), (y1, Ht), (y0 + 0.05, Ht), (y0, Ht - 0.22)], [0.02, 0.02, 0.04, 0.16, 0.10], 6)
    add(K.prism('SodaBody', prof, 'x', -W / 2, W / 2, body, bv=0.03, seg=3))
    # cream crown shell (top part of the profile, slightly proud)
    cz = 1.84
    crown_poly = K.clip(K.offset(prof, -0.008), (-1.0, cz), (1.0, cz))
    add(K.prism('Crown', crown_poly, 'x', -W / 2 - 0.008, W / 2 + 0.008, crown, bv=0.03, seg=3))
    add(K.prism('CrownBand', K.clip(K.clip(K.offset(prof, -0.014), (-1.0, cz - 0.045), (1.0, cz - 0.045)), (1.0, cz + 0.005), (-1.0, cz + 0.005)),
                'x', -W / 2 - 0.014, W / 2 + 0.014, trim, bv=0.006, seg=2))
    # crown "ICE COLD" neon pill in a brass bezel
    add(K.panel('ColdPill', 0.34, 0.07, 0.016, 0.035, 'Lobby_NeonTeal', loc=(0, y0 - 0.01, 1.935), bv=0.004))
    add(K.frame('ColdFrame', K.rrect(0.38, 0.11, 0.055, 4), K.rrect(0.34, 0.07, 0.035, 4), trim, 0.02, inner_depth=0.012, loc=(0, y0 - 0.02, 1.935)))
    # ---- feet ----
    for sx in (-1, 1):
        for sy in (-1, 1):
            add(K.lathe(f'Foot{sx}{sy}', [(0, zb + 0.01), (0.03, zb + 0.01), (0.04, 0.03), (0.036, 0.0), (0, 0.0)], 'Lobby_BrassDk', loc=(sx * 0.44, sy * 0.32, 0), n=12))
    # ---- front door slab (everything else mounts on it) ----
    add(K.panel('Door', W - 0.06, 1.70, 0.016, 0.03, body, loc=(0, y0 - 0.006, 0.94), bv=0.006))
    fy = y0 - 0.014
    # ---- lit FIZZ-O panel (full SodaFront art) in a brass frame ----
    ph = 1.30
    pw = ph * 0.5
    pcx, pcz = -0.15, 1.10
    add(K.uv_plane('FrontArt', pw, ph, 'Lobby_SodaFront', loc=(pcx, fy - 0.004, pcz)))
    add(K.frame('ArtFrame', K.rrect(pw + 0.07, ph + 0.07, 0.04, 4), K.rrect(pw, ph, 0.02, 4), trim, 0.03, inner_depth=0.02, loc=(pcx, fy - 0.03, pcz)))
    # real selector strip + 8 chunky lit buttons laid exactly over the printed ones in the art
    def art_xz(u, v):
        return pcx + (u - 0.5) * pw, pcz + (v - 0.5) * ph
    sx_, sz_ = art_xz(477 / 512, 1 - 494 / 1024)
    add(K.panel('SelStrip', 58 / 512 * pw, 490 / 1024 * ph, 0.012, 0.012, 'Lobby_Steel', loc=(sx_, fy - 0.012, sz_), bv=0.003, seg=1))
    for k, py in enumerate((310, 363, 416, 470, 524, 577, 631, 685)):
        bx, bz = art_xz(477 / 512, 1 - py / 1024)
        add(K.panel(f'SelBezel{k}', 0.040, 0.050, 0.010, 0.010, 'Lobby_BlackGloss', loc=(bx, fy - 0.020, bz), bv=0.003, seg=1))
        add(K.panel(f'SelBtn{k}', 0.030, 0.036, 0.014, 0.008, 'Lobby_LitAmber' if k == 0 else 'Lobby_LitCream', loc=(bx, fy - 0.026, bz), bv=0.004, seg=2))
    # ---- coin column ----
    colx = 0.36
    add(K.panel('CoinColumn', 0.21, 1.30, 0.016, 0.03, 'Lobby_Steel', loc=(colx, fy - 0.006, pcz), bv=0.004))
    add(K.panel('InsertLamp', 0.15, 0.06, 0.014, 0.03, 'Lobby_LitAmber', loc=(colx, fy - 0.018, 1.62), bv=0.004))
    add(K.panel('CoinMech', 0.15, 0.22, 0.016, 0.02, 'Lobby_BlackGloss', loc=(colx, fy - 0.02, 1.38), bv=0.004))
    add(K.panel('CoinLampS', 0.05, 0.10, 0.012, 0.01, 'Lobby_LitRed', loc=(colx - 0.03, fy - 0.031, 1.40), bv=0.003))
    add(C.box('CoinSlotS', (0.007, 0.007, 0.064), 'Lobby_BlackMatte', (colx - 0.03, fy - 0.037, 1.40), bv=0.002, seg=1))
    parts.extend(K.button('RejectS', 0.016, 'Lobby_Steel', 'Lobby_BrassDk', loc=(colx + 0.04, fy - 0.028, 1.40), rot=(90, 0, 0), n=12))
    add(K.panel('ChangeLamp', 0.12, 0.03, 0.012, 0.012, 'Lobby_LitRed', loc=(colx, fy - 0.02, 1.20), bv=0.003, seg=1))
    add(K.frame('ReturnCupS', K.rrect(0.14, 0.10, 0.025, 3), K.rrect(0.10, 0.06, 0.015, 3), 'Lobby_BlackGloss', 0.03, inner_depth=0.05, loc=(colx, fy - 0.03, 0.98)))
    add(K.lathe('LockS', [(0, 0.016), (0.013, 0.015), (0.019, 0.0), (0, 0)], trim, loc=(colx, fy - 0.014, 0.78), rot=(90, 0, 0), n=12))
    add(C.box('KeyWayS', (0.004, 0.006, 0.016), 'Lobby_BlackMatte', (colx, fy - 0.031, 0.78), bv=0, seg=1))
    add(K.prism('ColStar', K.star(0.06, 0.026), 'y', fy - 0.02, fy - 0.006, trim, bv=0.003, loc=(colx, 0, 0.58)))
    # ---- delivery bin ----
    add(K.frame('BinFrame', K.rrect(0.62, 0.22, 0.04, 4), K.rrect(0.54, 0.15, 0.025, 4), trim, 0.03, inner_depth=0.045, loc=(pcx, fy - 0.03, 0.27)))
    add(K.panel('BinBack', 0.56, 0.17, 0.008, 0.02, 'Lobby_BlackMatte', loc=(pcx, fy + 0.012, 0.27), bv=0.002, seg=1))
    add(K.panel('BinFlap', 0.53, 0.13, 0.008, 0.02, 'Lobby_BlackGloss', loc=(pcx, fy + 0.0, 0.285), rot=(-14, 0, 0), bv=0.002, seg=1))
    # kick vents
    for k in range(4):
        add(C.cyl(f'SVent{k}', 0.009, 0.19, trim, (colx, fy - 0.008, 0.20 + k * 0.032), rot=(0, 90, 0), bv=0.002, seg=1, n=8))
    add(K.panel('SVentRec', 0.21, 0.15, 0.008, 0.015, 'Lobby_BlackMatte', loc=(colx, fy - 0.002, 0.248), bv=0.002, seg=1))
    # ---- side swooshes ----
    for sx in (-1, 1):
        xd = sx * (W / 2 + 0.0025)
        ins = K.clip(K.offset(prof, 0.05), (1.0, cz - 0.10), (-1.0, cz - 0.10))
        a, b = (-0.6, 0.20), (0.6, 0.62)
        def band(o0, o1):
            return K.clip(K.clip(ins, (a[0], a[1] + o0), (b[0], b[1] + o0)), (b[0], b[1] + o1), (a[0], a[1] + o1))
        add(K.decal(f'SStripeA{sx}', band(0.0, 0.16), 'x', xd, accent, sx))
        add(K.decal(f'SStripeB{sx}', band(0.20, 0.25), 'x', xd, 'Lobby_Cream', sx))
        add(K.decal(f'SStripeC{sx}', band(0.29, 0.31), 'x', xd, accent, sx))
    return parts


# =====================================================================================
# 4. ARCADE STOOL
# =====================================================================================
def build_stool():
    parts = []
    add = parts.append
    seat_top = 0.78
    add(K.lathe('Cushion', [(0, seat_top), (0.09, seat_top - 0.003), (0.16, seat_top - 0.012), (0.196, seat_top - 0.026),
                            (0.212, seat_top - 0.045), (0.215, seat_top - 0.062), (0.21, seat_top - 0.072), (0, seat_top - 0.072)],
                'Lobby_Vinyl', n=32, angle=60))
    # star on top
    add(K.prism('SeatStar', K.star(0.082, 0.035, 5, 90), 'z', seat_top - 0.004, seat_top + 0.0025, 'Lobby_Cream', bv=0.0015))
    band_z0, band_z1 = seat_top - 0.112, seat_top - 0.068
    add(K.lathe('Band', [(0.205, band_z0), (0.222, band_z0 + 0.004), (0.226, (band_z0 + band_z1) / 2), (0.222, band_z1 - 0.004), (0.205, band_z1)],
                'Lobby_Teal', n=32, closed=True, angle=50))
    for k in range(16):
        a = 2 * math.pi * k / 16
        add(K.stud(f'BandStud{k}', 0.0075, 'Lobby_Brass', loc=(0.2245 * math.cos(a), 0.2245 * math.sin(a), (band_z0 + band_z1) / 2),
                   rot=(0, 90, math.degrees(a)), n=6))
    add(K.lathe('Pan', [(0.0, band_z0), (0.205, band_z0), (0.19, band_z0 - 0.02), (0.11, band_z0 - 0.045), (0.0, band_z0 - 0.045)], 'Lobby_Brass', n=24))
    add(C.cyl('Swivel', 0.05, 0.05, 'Lobby_BrassDk', (0, 0, band_z0 - 0.065), bv=0.008, n=16))
    top_ring_z = band_z0 - 0.095
    add(K.lathe('LegHub', [(0, top_ring_z + 0.022), (0.13, top_ring_z + 0.022), (0.14, top_ring_z + 0.01), (0.13, top_ring_z), (0, top_ring_z)], 'Lobby_Brass', n=24))
    r_top, r_bot = 0.115, 0.215
    ring_z = 0.25
    for k in range(4):
        a = math.radians(45 + 90 * k)
        ca, sa = math.cos(a), math.sin(a)
        add(C.tube(f'Leg{k}', [(r_top * ca, r_top * sa, top_ring_z + 0.005), (r_bot * ca, r_bot * sa, 0.03)], 0.015, 'Lobby_Brass', n=10))
        add(K.lathe(f'Foot{k}', [(0, 0.035), (0.018, 0.035), (0.022, 0.03), (0.022, 0.0), (0, 0.0)], 'Rubber_Dark', loc=(r_bot * ca, r_bot * sa, 0), n=10))
        rr = r_top + (r_bot - r_top) * (top_ring_z - ring_z) / (top_ring_z - 0.03)
        add(C.box(f'RingClamp{k}', (0.03, 0.022, 0.03), 'Lobby_BrassDk', (rr * ca, rr * sa, ring_z), rot=(0, 0, math.degrees(a)), bv=0.006, seg=1))
    rr = r_top + (r_bot - r_top) * (top_ring_z - ring_z) / (top_ring_z - 0.03)
    add(C.torus('FootRing', rr, 0.012, 'Lobby_Brass', (0, 0, ring_z), n=32, k=8))
    return parts


# =====================================================================================
# 5. TROPHY CASE
# =====================================================================================
def trophy(tag, s, loc, n=12):
    """Gold cup on a black stepped plinth with an embossed star, scale s (1 = 0.30 m)."""
    x, y, z = loc
    out = [
        K.lathe(f'TBase{tag}', [(0, 0), (0.062, 0), (0.062, 0.03), (0.05, 0.036), (0.05, 0.058), (0, 0.058)], 'Lobby_BlackGloss',
                loc=loc, scale=(s, s, s), n=8, a0=math.radians(22.5), angle=30),
        K.lathe(f'TCup{tag}', [(0, 0.058), (0.036, 0.058), (0.013, 0.082), (0.011, 0.108), (0.025, 0.118), (0.013, 0.13),
                               (0.022, 0.145), (0.066, 0.168), (0.082, 0.22), (0.084, 0.262), (0.074, 0.266), (0, 0.226)],
                'Lobby_Gold', loc=loc, scale=(s, s, s), n=n, angle=50),
    ]
    for sx in (-1, 1):
        pts = []
        for k in range(6):
            a = math.radians(-70 + 140 * k / 5)
            pts.append((x + sx * s * (0.078 + 0.036 * math.cos(a)), y, z + s * (0.215 + 0.04 * math.sin(a))))
        out.append(C.tube(f'THandle{tag}{sx}', pts, 0.008 * s, 'Lobby_Gold', n=5))
    st = K.prism(f'TStar{tag}', K.star(0.032, 0.014), 'y', -0.006, 0.0, 'Lobby_Cream')
    C.xform(st, (x, y - 0.081 * s, z + 0.215 * s), (0, 0, 0), (s, s, s))
    out.append(st)
    return out


def build_trophy_case():
    parts = []
    add = parts.append
    body, accent, trim = 'Lobby_Teal', 'Lobby_Burgundy', 'Lobby_Brass'
    hw, hd, ch = 0.70, 0.40, 0.20
    foot = [(-hw + ch, -hd), (hw - ch, -hd), (hw, -hd + ch), (hw, hd - ch), (hw - ch, hd), (-hw + ch, hd), (-hw, hd - ch), (-hw, -hd + ch)]
    z_base, z_disp, z_crown, z_top = 0.08, 0.84, 2.06, 2.30
    add(K.prism('Plinth', K.offset(foot, -0.03), 'z', 0.0, z_base, trim, bv=0.012))
    add(K.prism('Base', foot, 'z', z_base, z_disp - 0.05, body, bv=0.008))
    add(K.prism('BaseBand', K.offset(foot, -0.022), 'z', z_disp - 0.05, z_disp, trim, bv=0.01))
    # front deco: burgundy panel, cream chevrons, brass slat grille
    fy = -hd
    add(K.panel('DecoPanel', 0.92, 0.56, 0.014, 0.03, accent, loc=(0, fy - 0.006, 0.44), bv=0.004))
    for sx in (-1, 1):
        chev = [(sx * 0.10, 0.20), (sx * 0.42, 0.66), (sx * 0.42, 0.60), (sx * 0.14, 0.20)]
        add(K.decal(f'Chevron{sx}', chev, 'y', fy - 0.0145, 'Lobby_Cream', -1))
        chev2 = [(sx * 0.18, 0.20), (sx * 0.42, 0.545), (sx * 0.42, 0.515), (sx * 0.20, 0.20)]
        add(K.decal(f'ChevronB{sx}', chev2, 'y', fy - 0.0145, 'Lobby_Cream', -1))
    add(K.frame('GrilleFrame', K.rrect(0.20, 0.42, 0.03, 3), K.rrect(0.16, 0.38, 0.018, 3), trim, 0.02, inner_depth=0.012, loc=(0, fy - 0.03, 0.44)))
    for k in range(5):
        add(C.cyl(f'Slat{k}', 0.009, 0.37, trim, (-0.064 + k * 0.032, fy - 0.022, 0.44), bv=0, n=8))
    # chamfer panels on base (burgundy inserts)
    for sx in (-1, 1):
        a = (sx * (hw - ch), -hd)
        b = (sx * hw, -hd + ch)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        nx_, ny_ = sx * 0.7071, -0.7071
        o = K.panel(f'ChamferPanel{sx}', 0.17, 0.52, 0.012, 0.02, accent, bv=0.003)
        C.xform(o, (mx + nx_ * 0.004, my + ny_ * 0.004, 0.44), (0, 0, math.degrees(math.atan2(nx_, -ny_))))
        add(o)
    # display: posts, glass, velvet back, floor, shelves
    gin = K.offset(foot, 0.012)
    for i, (px, py) in enumerate(foot):
        add(C.cyl(f'Post{i}', 0.02, z_crown - z_disp, trim, (px, py, (z_disp + z_crown) / 2), bv=0, n=8))
    add(K.prism('DispFloor', K.offset(foot, 0.02), 'z', z_disp, z_disp + 0.012, 'Lobby_Velvet'))
    n = len(gin)
    for i in range(n):
        a, b = gin[i], gin[(i + 1) % n]
        if abs(a[1] - hd + 0.012) < 1e-3 and abs(b[1] - hd + 0.012) < 1e-3:
            # back panel: solid velvet
            add(C.box('BackVelvet', (abs(b[0] - a[0]), 0.02, z_crown - z_disp), 'Lobby_Velvet', (0, hd - 0.03, (z_disp + z_crown) / 2), bv=0))
            continue
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        o = K.uv_plane(f'Glass{i}', L, z_crown - z_disp - 0.01, 'Glass')
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        C.xform(o, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (z_disp + z_crown) / 2), (0, 0, ang))
        add(o)
    shelves = (1.25, 1.64)
    for k, sz in enumerate(shelves):
        add(K.prism(f'Shelf{k}', K.offset(foot, 0.035), 'z', sz - 0.012, sz, 'Glass'))
        add(C.box(f'ShelfLip{k}', (2 * (hw - ch) + 0.02, 0.014, 0.016), trim, (0, -hd + 0.04, sz - 0.006), bv=0.004, seg=1))
    # crown
    add(K.prism('CrownBand0', K.offset(foot, -0.025), 'z', z_crown, z_crown + 0.035, trim, bv=0.01))
    add(K.prism('Crown', K.offset(foot, -0.012), 'z', z_crown + 0.035, z_top - 0.035, accent, bv=0.008))
    add(K.prism('CrownBand1', K.offset(foot, -0.025), 'z', z_top - 0.035, z_top, trim, bv=0.01))
    add(K.decal('Downlight', K.circle(0.16, 24), 'z', z_crown - 0.002, 'Lobby_LitCream', -1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = (sx * (hw - ch), sy * hd)
            b = (sx * hw, sy * (hd - ch))
            mx, my = (a[0] + b[0]) / 2 * 1.035, (a[1] + b[1]) / 2 * 1.035
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            add(C.box(f'Neon{sx}{sy}', (0.20, 0.02, 0.05), 'Lobby_NeonTeal', (mx, my, (z_crown + z_top) / 2), rot=(0, 0, ang), bv=0.008, seg=1))
    add(K.prism('CrownStar', K.star(0.07, 0.03), 'y', -hd - 0.030, -hd - 0.008, trim, bv=0.003, loc=(0, 0, (z_crown + z_top) / 2)))
    # trophies
    parts.extend(trophy('Top', 1.42, (0, 0.02, shelves[1]), n=14))
    for k, xx in enumerate((-0.27, 0.27)):
        parts.extend(trophy(f'Mid{k}', 1.18, (xx, 0.0, shelves[0]), n=12))
    for k, xx in enumerate((-0.40, 0.0, 0.40)):
        parts.extend(trophy(f'Low{k}', 1.06 if k != 1 else 1.22, (xx, 0.0, z_disp + 0.012), n=10))
    return parts


# =====================================================================================
# Registry & export
# =====================================================================================
BUILDERS = {
    'ArcadeCabRed':   (lambda: build_arcade_cab('red'),  'Machines/ArcadeCabRed.fbx',   0.5),
    'ArcadeCabPink':  (lambda: build_arcade_cab('pink'), 'Machines/ArcadeCabPink.fbx',  0.5),
    'PinballMachine': (build_pinball,                    'Machines/PinballMachine.fbx', 0.45),
    'SodaMachine':    (build_soda,                       'Machines/SodaMachine.fbx',    0.5),
    'ArcadeStool':    (build_stool,                      'Machines/ArcadeStool.fbx',    0.3),
    'TrophyCase':     (build_trophy_case,                'Machines/TrophyCase.fbx',     0.4),
}


def make(name):
    fn, rel, ao = BUILDERS[name]
    parts = fn()
    return K.assemble(parts, name, ao_dist=ao, ground=0.0), rel


if __name__ == '__main__':
    only = os.environ.get('LOBBY_ONLY')
    report = []
    for name in BUILDERS:
        if only and name not in only.split(','):
            continue
        C.reset()
        o, rel = make(name)
        K.export_fbx(o, rel)
        report.append((name, K.tri_count(o)))
    C.write_palette()
    for n, t in report:
        print(f'LOBBY {n}: {t} tris')
