"""Service Deck wall art (ArcadeWall.png): a black-light arcade mural, tiled in world space.

One tile covers 8 x 8 m of wall (the CabH_ArcadeWall material samples it world-triplanar at 0.125 repeats per
metre), so image rows sit at fixed heights above the deck floor and line up with the deck wall kit:
kick 0-0.35 m, chrome rail 2.5-2.8 m, cable tray 6.2-6.6 m, crown from 7.86 m.
  0.35-2.5 m  padded plum wainscot (0.5 m tuck-and-roll panels, seams on the 4 m module joints) under three
              retro racing stripes
  2.8-7.9 m   deep indigo field with soft neon washes and black-light confetti (rings, bolts, squiggles,
              sparkles, planets, arcade tokens), each with a faint glow
The image wraps horizontally. It carries no text or handed shapes, because the right and back walls see it
mirrored. Features stay >= ~2.5 cm so nothing turns into sub-pixel sparkle at the far end of the deck.

Run: uv run --with pillow --with numpy --with resvg-py python art/textures/arcade_wall.py"""
import io, math, os, random
from PIL import Image
import resvg_py

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '../../game/Assets/Art/Textures/ArcadeWall.png'))
PX = 4096
M = PX / 8.0                      # pixels per metre


def Y(m):
    """Height above the deck floor (m) -> image row (top of the image = 8 m)."""
    return (8.0 - m) * M


NEON = ['#2ee6ff', '#ff3fb8', '#ffd83a', '#8cff4a', '#ff8a2e', '#b07bff']
GOLD, GOLD_DK, GOLD_LT = '#f5b833', '#b97a12', '#fff0b0'
rnd = random.Random(1_000_000_000)


def star_pts(cx, cy, ro, ri, n, rot):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot) + math.pi * k / n - math.pi / 2
        r = ro if k % 2 == 0 else ri
        pts.append(f'{cx + math.cos(a) * r:.1f},{cy + math.sin(a) * r:.1f}')
    return ' '.join(pts)


def shape(kind, cx, cy, s, rot, col, sw):
    """One confetti piece centred on (cx, cy), roughly s px across."""
    t = f'transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})"'
    st = f'fill="none" stroke="{col}" stroke-width="{sw:.1f}" stroke-linecap="round" stroke-linejoin="round"'
    if kind == 'ring':
        return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{s * 0.42:.1f}" {st}/>'
    if kind == 'tri':
        pts = ' '.join(f'{cx + math.cos(math.radians(rot + 90 + 120 * k)) * s * 0.5:.1f},'
                       f'{cy + math.sin(math.radians(rot + 90 + 120 * k)) * s * 0.5:.1f}' for k in range(3))
        return f'<polygon points="{pts}" {st}/>'
    if kind == 'squiggle':
        L, A = s * 1.5, s * 0.2
        d = 'M' + ' L'.join(f'{cx - L / 2 + L * i / 40:.1f},{cy + A * math.sin(i / 40 * 4 * math.pi):.1f}' for i in range(41))
        return f'<path d="{d}" {st} {t}/>'
    if kind == 'bolt':
        L, A = s * 1.3, s * 0.24
        pts = ' '.join(f'{cx - L / 2 + L * i / 4:.1f},{cy + (A if i % 2 else -A):.1f}' for i in range(5))
        return f'<polyline points="{pts}" {st} {t}/>'
    if kind == 'sparkle':
        return f'<polygon points="{star_pts(cx, cy, s * 0.5, s * 0.13, 4, rot)}" fill="{col}"/>'
    if kind == 'plus':
        h = s * 0.36
        return f'<path d="M{cx - h:.1f},{cy:.1f} L{cx + h:.1f},{cy:.1f} M{cx:.1f},{cy - h:.1f} L{cx:.1f},{cy + h:.1f}" {st} {t}/>'
    if kind == 'dots':
        r = sw * 0.95
        return ''.join(f'<circle cx="{cx + math.cos(math.radians(rot + 120 * k)) * s * 0.26:.1f}" '
                       f'cy="{cy + math.sin(math.radians(rot + 120 * k)) * s * 0.26:.1f}" r="{r:.1f}" fill="{col}"/>' for k in range(3))
    if kind == 'arc':
        r = s * 0.45
        return f'<path d="M{cx - r:.1f},{cy:.1f} A{r:.1f},{r:.1f} 0 0 1 {cx + r:.1f},{cy:.1f}" {st} {t}/>'
    if kind == 'planet':
        r = s * 0.3
        st2 = st.replace(f'stroke-width="{sw:.1f}"', f'stroke-width="{sw * 0.8:.1f}"')
        return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}"/>'
                f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{s * 0.62:.1f}" ry="{s * 0.17:.1f}" {st2} transform="rotate({rot % 50 - 25:.1f} {cx:.1f} {cy:.1f})"/>')
    if kind == 'token':
        r = s * 0.5
        return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{GOLD}" stroke="{GOLD_DK}" stroke-width="{r * 0.12:.1f}"/>'
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 0.72:.1f}" fill="none" stroke="{GOLD_DK}" stroke-width="{r * 0.06:.1f}"/>'
                f'<polygon points="{star_pts(cx, cy, r * 0.52, r * 0.22, 5, rot * 0.15)}" fill="{GOLD_LT}"/>')
    raise ValueError(kind)


KINDS = ['ring'] * 5 + ['tri'] * 5 + ['squiggle'] * 4 + ['bolt'] * 3 + ['sparkle'] * 4 + ['plus'] * 2 + \
        ['dots'] * 2 + ['arc'] * 2 + ['planet'] * 2 + ['token'] * 1


def scatter(y0, y1, gap):
    """Dart-throwing Poisson disc over [0, 8 m) x [y0, y1] (m), wrapping horizontally."""
    pts = []
    for _ in range(40000):
        x, y = rnd.uniform(0, 8), rnd.uniform(y0, y1)
        ok = True
        for px, py in pts:
            dx = abs(x - px)
            dx = min(dx, 8 - dx)
            if dx * dx + (y - py) ** 2 < gap * gap:
                ok = False
                break
        if ok:
            pts.append((x, y))
    return pts


def wrapped(fn, cx, margin):
    """Draw at cx and at its horizontal wrap copies when it reaches over an edge."""
    out = fn(cx)
    if cx < margin:
        out += fn(cx + PX)
    if cx > PX - margin:
        out += fn(cx - PX)
    return out


def build():
    W = PX
    defs = [
        f'<linearGradient id="field" x1="0" y1="{Y(8.0):.0f}" x2="0" y2="{Y(2.5):.0f}" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#150a2e"/><stop offset="0.45" stop-color="#1e0d40"/><stop offset="1" stop-color="#170a33"/></linearGradient>',
        # tuck-and-roll panel: dark seam, padded lighter middle
        f'<linearGradient id="pad" x1="0" y1="0" x2="{M * 0.5:.0f}" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#14061e"/><stop offset="0.06" stop-color="#25092f"/><stop offset="0.5" stop-color="#3d1149"/>'
        '<stop offset="0.94" stop-color="#25092f"/><stop offset="1" stop-color="#14061e"/></linearGradient>',
        f'<pattern id="pads" x="0" y="0" width="{M * 0.5:.0f}" height="{PX}" patternUnits="userSpaceOnUse">'
        f'<rect width="{M * 0.5:.0f}" height="{PX}" fill="url(#pad)"/></pattern>',
        '<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="11"/></filter>',
    ]
    body = [f'<rect width="{W}" height="{PX}" fill="url(#field)"/>']

    # Soft neon washes so the field isn't one flat colour across the 8 m tile
    for col, op, x, y, r in (('#ff3fb8', 0.13, 1.1, 5.6, 2.1), ('#2ee6ff', 0.10, 3.7, 4.0, 1.9), ('#b07bff', 0.14, 5.9, 6.4, 2.3),
                             ('#ff8a2e', 0.07, 7.2, 3.6, 1.5), ('#2ee6ff', 0.08, 2.6, 7.2, 1.6)):
        gid = f'wash{len(defs)}'
        defs.append(f'<radialGradient id="{gid}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
                    f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        body.append(wrapped(lambda cx: f'<circle cx="{cx:.0f}" cy="{Y(y):.0f}" r="{r * M:.0f}" fill="url(#{gid})"/>', x * M, r * M))

    # Confetti over the upper field (2.8-7.9 m)
    glow, crisp = [], []
    last = None
    for x, y in scatter(2.95, 7.75, 0.5):
        kind = rnd.choice(KINDS)
        s = (rnd.uniform(0.26, 0.34) if kind == 'token' else rnd.uniform(0.24, 0.32) if kind == 'planet' else rnd.uniform(0.13, 0.3)) * M
        col = rnd.choice([c for c in NEON if c != last])
        last = col
        rot = rnd.uniform(0, 360)
        sw = rnd.uniform(0.024, 0.032) * M
        crisp.append(wrapped(lambda cx: shape(kind, cx, Y(y), s, rot, col, sw), x * M, s))
        gcol = '#ffb020' if kind == 'token' else col
        glow.append(wrapped(lambda cx: shape(kind, cx, Y(y), s * 1.04, rot, gcol, sw * 2.2), x * M, s * 1.2))
    body.append(f'<g filter="url(#glow)" opacity="0.55">{"".join(glow)}</g>')
    body.append(''.join(crisp))

    # Wainscot: padded panels, a slim teal line over the kick plate, three racing stripes under the rail
    body.append(f'<rect x="0" y="{Y(2.5):.0f}" width="{W}" height="{Y(0.0) - Y(2.5):.0f}" fill="url(#pads)"/>')
    body.append(f'<rect x="0" y="{Y(2.5):.0f}" width="{W}" height="{Y(1.9) - Y(2.5):.0f}" fill="#1a0726"/>')
    for col, a, b in (('#ff3fb8', 1.98, 2.10), ('#ff8a2e', 2.14, 2.26), ('#ffd23a', 2.30, 2.42)):
        body.append(f'<rect x="0" y="{Y(b):.0f}" width="{W}" height="{Y(a) - Y(b):.0f}" fill="{col}"/>')
    body.append(f'<rect x="0" y="{Y(0.47):.0f}" width="{W}" height="{Y(0.43) - Y(0.47):.0f}" fill="#2ee6ff" opacity="0.8"/>')
    # Field / wainscot shadow line under the rail
    body.append(f'<rect x="0" y="{Y(2.5):.0f}" width="{W}" height="{0.05 * M:.0f}" fill="#000000" opacity="0.35"/>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{PX}" viewBox="0 0 {W} {PX}">'
           f'<defs>{"".join(defs)}</defs>{"".join(body)}</svg>')
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg))
    Image.open(io.BytesIO(png)).convert('RGB').save(OUT, optimize=True)
    print('wrote', OUT)


if __name__ == '__main__':
    build()
