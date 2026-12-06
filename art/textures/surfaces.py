"""Generates high-resolution procedural textures and normal maps for One Billion Tokens:
- TokenFace.png & TokenNormal.png (embossed 5-point arcade star, beaded ring, raised rim, milled edges)
- Grunge.png (tileable 4-channel micro variation for OBT/Prop)
- ConcreteBump.png, MetalBump.png, BrickBump.png, GripBump.png (tileable detail normal maps)
Run: uv run --with pillow --with numpy python art/textures/surfaces.py"""
import math, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '../../game/Assets/Art/Textures'))
os.makedirs(OUT, exist_ok=True)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def height_to_normal(h, strength=3.0):
    gx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    gy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([(nx / ln) * 0.5 + 0.5, (ny / ln) * 0.5 + 0.5, (nz / ln) * 0.5 + 0.5], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def tile_noise(n, freq, seed=0):
    rng = np.random.default_rng(seed)
    g = rng.random((freq, freq)).astype(np.float32)
    y = np.linspace(0, freq, n, endpoint=False)
    x = np.linspace(0, freq, n, endpoint=False)
    yi = np.floor(y).astype(int)
    xi = np.floor(x).astype(int)
    yf = y - yi
    xf = x - xi
    yf = yf * yf * (3 - 2 * yf)
    xf = xf * xf * (3 - 2 * xf)
    y0, y1 = yi[:, None] % freq, (yi[:, None] + 1) % freq
    x0, x1 = xi[None, :] % freq, (xi[None, :] + 1) % freq
    a = g[y0, x0] * (1 - xf[None, :]) + g[y0, x1] * xf[None, :]
    b = g[y1, x0] * (1 - xf[None, :]) + g[y1, x1] * xf[None, :]
    return a * (1 - yf[:, None]) + b * yf[:, None]


def fbm(n, freqs, weights, seed=0):
    out = np.zeros((n, n), dtype=np.float32)
    tot = 0.0
    for i, (f, w) in enumerate(zip(freqs, weights)):
        out += tile_noise(n, f, seed + i * 31) * w
        tot += w
    return out / tot


# 1. Token Relief & Normal Map (1024x1024)
N = 1024
Y, X = np.mgrid[-1:1:complex(0, N), -1:1:complex(0, N)]
R = np.sqrt(X * X + Y * Y)
A = np.arctan2(Y, X)

# Raised chunky outer lip (r = 0.78..0.98)
rim = smoothstep(0.76, 0.82, R) * (1.0 - smoothstep(0.96, 1.0, R))
# Inner beaded/dashed ring (36 crisp arcade dots around r = 0.67)
bead_ang = ((A + math.pi) / (2 * math.pi) * 36.0) % 1.0 - 0.5
bead_d = np.sqrt(((R - 0.68) * 14.0) ** 2 + (bead_ang * 2.2) ** 2)
beads = 1.0 - smoothstep(0.35, 0.65, bead_d)

# 5-point bold arcade star in center using polar polygon SDF
k = 5
seg = (A - math.pi / 2.0) % (2 * math.pi / k) - math.pi / k
r_star = 0.24 / np.maximum(0.25, np.cos(seg) * 0.52 + np.abs(np.sin(seg)) * 0.85)
# Sharper classic 5-point star interpolation
ang_u = np.abs(seg) / (math.pi / k)  # 0 at tip, 1 at valley
star_rad = 0.50 * (1.0 - ang_u) + 0.21 * ang_u
star = 1.0 - smoothstep(star_rad - 0.035, star_rad + 0.012, R)
star_bevel = np.clip((star_rad - R) / 0.09, 0.0, 1.0)
star_h = star * (0.55 + 0.45 * np.sqrt(star_bevel))

# Inner recessed circle line around star
ring_inner = np.exp(-((R - 0.57) / 0.022) ** 2) * 0.55

# Subtle radial brushed metallic grain + micro pits
grain = fbm(N, [16, 48, 128], [0.5, 0.3, 0.2], seed=42) * 0.06
radial_brush = np.sin(R * 220.0 + grain * 20.0) * 0.015

# Combined heightfield
height = np.clip(0.22 + rim * 0.68 + beads * 0.32 + star_h * 0.55 + ring_inner * 0.25 + grain + radial_brush, 0.0, 1.0)
# Ambient occlusion in creases right beside rim & star
ao = np.clip(1.0 - 0.38 * np.exp(-((R - 0.75) / 0.035) ** 2) - 0.25 * np.exp(-((R - star_rad) / 0.03) ** 2) * (R > star_rad * 0.92), 0.45, 1.0)
rim_mask = np.clip(rim + star_h * 0.65 + beads * 0.4, 0.0, 1.0)
reeding = 0.5 + 0.5 * np.cos(A * 72.0)

face_rgba = np.stack([
    (height * 255).astype(np.uint8),
    (rim_mask * 255).astype(np.uint8),
    (ao * 255).astype(np.uint8),
    (reeding * 255).astype(np.uint8),
], axis=-1)
Image.fromarray(face_rgba, 'RGBA').save(os.path.join(OUT, 'TokenFace.png'))
Image.fromarray(height_to_normal(height, 14.0), 'RGB').save(os.path.join(OUT, 'TokenNormal.png'))

# 2. Grunge.png (512x512 RGBA)
G = 512
g_r = fbm(G, [4, 12, 32, 64], [0.45, 0.3, 0.15, 0.1], seed=1)
g_g = fbm(G, [8, 24, 64], [0.5, 0.3, 0.2], seed=7)
g_b = fbm(G, [16, 48, 96], [0.5, 0.3, 0.2], seed=13)
g_a = np.clip(0.75 + 0.25 * fbm(G, [6, 18, 48], [0.5, 0.3, 0.2], seed=29), 0.0, 1.0)
grunge = np.stack([(x * 255).astype(np.uint8) for x in (g_r, g_g, g_b, g_a)], axis=-1)
Image.fromarray(grunge, 'RGBA').save(os.path.join(OUT, 'Grunge.png'))

# 3. Detail Normal Maps (Concrete, Brushed Metal, Bunker Brick, Catwalk Steel Grip)
conc_h = fbm(G, [8, 24, 64, 128], [0.35, 0.3, 0.2, 0.15], seed=101)
Image.fromarray(height_to_normal(conc_h, 5.5), 'RGB').save(os.path.join(OUT, 'ConcreteBump.png'))

# Brushed metal (anisotropic horizontal streaks)
yy, xx = np.mgrid[0:G, 0:G]
metal_h = fbm(G, [4, 16, 64], [0.3, 0.3, 0.4], seed=202) * 0.4 + np.sin(yy * 0.7 + tile_noise(G, 8, 203) * 4.0) * 0.15
Image.fromarray(height_to_normal(metal_h, 4.0), 'RGB').save(os.path.join(OUT, 'MetalBump.png'))

# Vault industrial tile/brick
bx = (xx / G * 4.0)
by = (yy / G * 8.0)
row = np.floor(by).astype(int)
bx_off = (bx + (row % 2) * 0.5) % 1.0
by_off = by % 1.0
mortar = (smoothstep(0.0, 0.045, bx_off) * smoothstep(0.0, 0.045, 1.0 - bx_off) *
          smoothstep(0.0, 0.075, by_off) * smoothstep(0.0, 0.075, 1.0 - by_off))
brick_h = mortar * (0.85 + 0.15 * fbm(G, [16, 48], [0.6, 0.4], seed=303))
Image.fromarray(height_to_normal(brick_h, 8.5), 'RGB').save(os.path.join(OUT, 'BrickBump.png'))

# Diamond-plate steel catwalk grip tread
ux = (xx / G * 12.0) % 1.0 - 0.5
uy = (yy / G * 12.0) % 1.0 - 0.5
d1 = np.abs(ux + uy) * 1.4 + np.abs(ux - uy) * 0.45
d2 = np.abs(ux - uy) * 1.4 + np.abs(ux + uy) * 0.45
grip_h = np.maximum(1.0 - smoothstep(0.18, 0.28, d1), 1.0 - smoothstep(0.18, 0.28, d2)) * 0.65 + conc_h * 0.15
Image.fromarray(height_to_normal(grip_h, 7.0), 'RGB').save(os.path.join(OUT, 'GripBump.png'))

print('Generated all procedural textures & normal maps in', OUT)
