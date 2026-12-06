"""Offline coin-deposition simulator for the 1 Billion Tokens vault pile.

Drops big arcade tokens one at a time at random spots onto a toroidal support heightmap.
Each token comes to rest on the lowest plane (bounded tilt) that sits on top of every token
already below it, so the final heap has natural overlaps and tilts but no interpenetration.

Outputs
  game/Assets/Resources/Pile/PileCoins.bytes  per-patch token layout for the GPU pile renderer
  art/pile/preview_*.png                        shaded top-down previews for review
Run: uv run --with numpy --with scipy --with pillow python art/pile/deposit.py [--domain 64] [--seed 7]
"""
import argparse, os, struct, time
import numpy as np
from scipy.optimize import linprog

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
R = 0.22      # token radius (m)  -> 44 cm chunky arcade token
T = 0.052     # token thickness (m)
MAX_TILT = np.tan(np.radians(24.0))


def footprint(n_rings=(1, 8, 14, 20, 26), radii=(0.0, 0.34, 0.62, 0.86, 0.995)):
    pts = []
    for cnt, rr in zip(n_rings, radii):
        for k in range(cnt):
            a = 2 * np.pi * (k + 0.5 * (cnt % 2)) / max(cnt, 1)
            pts.append((rr * R * np.cos(a), rr * R * np.sin(a)))
    return np.array(pts, np.float64)


class Sim:
    def __init__(self, domain, res, seed):
        self.L = domain
        self.res = res
        self.n = int(round(domain / res))
        self.H = np.zeros((self.n, self.n), np.float32)
        self.ID = np.full((self.n, self.n), -1, np.int32)
        self.rng = np.random.default_rng(seed)
        self.fp = footprint()
        r = int(np.ceil(R / res)) + 1
        oy, ox = np.mgrid[-r:r + 1, -r:r + 1]
        self.ox, self.oy = ox.ravel(), oy.ravel()
        self.coins = []  # (cx, cy, cz, nx, ny, nz, yaw)

    def sample(self, xy):
        g = xy / self.res - 0.5
        i0 = np.floor(g).astype(np.int64)
        f = g - i0
        n = self.n
        x0, y0 = i0[:, 0] % n, i0[:, 1] % n
        x1, y1 = (x0 + 1) % n, (y0 + 1) % n
        H = self.H
        return ((H[y0, x0] * (1 - f[:, 0]) + H[y0, x1] * f[:, 0]) * (1 - f[:, 1]) +
                (H[y1, x0] * (1 - f[:, 0]) + H[y1, x1] * f[:, 0]) * f[:, 1])

    def drop(self, c):
        pts = self.fp
        hi = self.sample(c + pts)
        A = np.column_stack([-np.ones(len(pts)), -pts[:, 0], -pts[:, 1]])
        res = linprog([1.0, 0.0, 0.0], A_ub=A, b_ub=-hi,
                      bounds=[(None, None), (-MAX_TILT, MAX_TILT), (-MAX_TILT, MAX_TILT)], method='highs')
        if not res.success:
            a, b, cc = hi.max(), 0.0, 0.0
        else:
            a, b, cc = res.x
        # Small settling jitter so identical support doesn't produce perfectly flat coins
        b += self.rng.normal(0, 0.012)
        cc += self.rng.normal(0, 0.012)
        self.raster(c, a, b, cc, len(self.coins))
        nrm = np.array([-b, -cc, 1.0])
        nrm /= np.linalg.norm(nrm)
        center = np.array([c[0], c[1], a]) + nrm * (T * 0.5)
        yaw = self.rng.uniform(0, 2 * np.pi)
        self.coins.append((center[0], center[1], center[2], nrm[0], nrm[1], nrm[2], yaw))

    def raster(self, c, a, b, cc, cid):
        res, n = self.res, self.n
        gx = int(np.floor(c[0] / res)) + self.ox
        gy = int(np.floor(c[1] / res)) + self.oy
        dx = (gx + 0.5) * res - c[0]
        dy = (gy + 0.5) * res - c[1]
        slope = b * dx + cc * dy
        inside = dx * dx + dy * dy + slope * slope <= R * R
        top = a + slope + T * np.sqrt(1 + b * b + cc * cc)
        gx, gy, top = gx[inside] % n, gy[inside] % n, top[inside].astype(np.float32)
        cur = self.H[gy, gx]
        up = top > cur
        self.H[gy[up], gx[up]] = top[up]
        self.ID[gy[up], gx[up]] = cid


def shade_preview(sim, path, scale=1):
    from PIL import Image
    H = sim.H.astype(np.float64)
    gy, gx = np.gradient(H, sim.res)
    nrm = np.dstack([-gx, -gy, np.ones_like(H)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    L = np.array([0.45, 0.35, 0.82]); L /= np.linalg.norm(L)
    d = np.clip((nrm * L).sum(2), 0, 1)
    rnd = np.random.default_rng(3).uniform(0.85, 1.1, len(sim.coins) + 1)
    tint = rnd[sim.ID]
    hn = (H - H.min()) / max(1e-6, np.ptp(H))
    v = (0.25 + 0.75 * d) * (0.55 + 0.45 * hn) * tint
    img = np.dstack([v * 1.0, v * 0.78, v * 0.30])
    img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(img[::-1])
    if scale != 1:
        im = im.resize((im.width // scale, im.height // scale), Image.LANCZOS)
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--domain', type=float, default=64.0)
    ap.add_argument('--res', type=float, default=0.02)
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--layers', type=float, default=3.2, help='target mean depth in token thicknesses')
    ap.add_argument('--out', default=os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Pile', 'PileCoins.bytes'))
    ap.add_argument('--preview', default=os.path.join(ROOT, 'art', 'pile', 'preview.png'))
    ap.add_argument('--patch', type=float, default=2.0)
    ap.add_argument('--slots', type=int, default=64)
    args = ap.parse_args()

    sim = Sim(args.domain, args.res, args.seed)
    t0 = time.time()
    target = args.layers * T
    batch = int(args.domain * args.domain / (np.pi * R * R) * 0.25) + 1
    while True:
        for c in sim.rng.uniform(0, args.domain, (batch, 2)):
            sim.drop(c)
        mean = float(sim.H.mean())
        print(f'{len(sim.coins)} coins, mean depth {mean / T:.2f} T, {time.time() - t0:.0f}s', flush=True)
        if mean >= target:
            break

    coins = np.array(sim.coins, np.float64)
    vis = np.bincount(sim.ID[sim.ID >= 0].ravel(), minlength=len(coins)).astype(np.float64)
    full = np.pi * R * R / (args.res * args.res)
    vis /= full
    surface = float(np.mean(sim.H))
    print(f'surface {surface:.3f}  visible coins {(vis > 0.02).sum()} / {len(coins)}')

    # Keep the visible top layer (plus barely-covered tokens just beneath it for oblique views)
    keep = (vis > 0.02) | (coins[:, 2] > surface - 1.2 * T)
    np_ = int(round(args.domain / args.patch))
    slots = args.slots
    out = np.zeros((np_ * np_ * slots, 8), np.float32)
    out[:, 3] = -1.0
    counts = np.zeros(np_ * np_, np.int32)
    dropped = 0
    order = np.argsort(-(vis + (coins[:, 2] - surface) * 2.0))
    for i in order:
        if not keep[i]:
            continue
        cx, cy, cz, nx, ny, nz, yaw = coins[i]
        p = int(cy // args.patch) % np_ * np_ + int(cx // args.patch) % np_
        k = counts[p]
        if k >= slots:
            dropped += 1
            continue
        counts[p] += 1
        # Unity space: x = sim x - half, z = sim y - half, y up. rel height vs mean top surface.
        # rotation: tilt the +Y disk axis onto the sim normal, after a yaw spin about +Y.
        up = np.array([nx, nz, ny])  # (x, y_up, z)
        half = np.array([0, 1, 0]) + up
        half /= np.linalg.norm(half)
        axis = np.cross([0, 1, 0], half)
        qt = np.array([axis[0], axis[1], axis[2], np.dot([0, 1, 0], half)])
        qy = np.array([0, np.sin(yaw / 2), 0, np.cos(yaw / 2)])
        q = qmul(qt, qy)
        out[p * slots + k] = (cx - args.domain / 2, cz - surface, cy - args.domain / 2, vis[i],
                              q[0], q[1], q[2], q[3])
    print(f'patches {np_}x{np_}, max/patch {counts.max()}, mean {counts.mean():.1f}, dropped {dropped}')

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'wb') as f:
        f.write(struct.pack('<4i3f', 0x4E494F43, np_, slots, len(out), args.patch, R, T))
        f.write(out.tobytes())
    print('wrote', args.out, os.path.getsize(args.out) // 1024, 'KB')
    shade_preview(sim, args.preview, scale=max(1, sim.n // 2048))


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + bw * ax + ay * bz - az * by,
                     aw * by + bw * ay + az * bx - ax * bz,
                     aw * bz + bw * az + ax * by - ay * bx,
                     aw * bw - ax * bx - ay * by - az * bz])


if __name__ == '__main__':
    main()
