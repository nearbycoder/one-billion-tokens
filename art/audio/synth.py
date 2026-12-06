"""Synthesizes the complete tactile Arcade SFX & Original Retro-Arcade Synthwave-Funk OST
for One Billion Tokens (pure procedural synthesis, 100% original, MIT/CC0 clean).
Run: uv run --with numpy --with soundfile python art/audio/synth.py"""
import math, os
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '../../game/Assets/Resources/Audio'))
os.makedirs(OUT, exist_ok=True)
SR = 44100


def T(dur):
    return np.arange(int(dur * SR), dtype=np.float64) / SR


def env_exp(t, k):
    return np.exp(-t * k)


def save(name, y, ogg=False):
    y = np.asarray(y, dtype=np.float64)
    mx = np.max(np.abs(y)) + 1e-9
    if mx > 0.92:
        y = y / mx * 0.92
    ext = '.ogg' if ogg else '.wav'
    path = os.path.join(OUT, name + ext)
    if ogg:
        sf.write(path, y.astype(np.float32), SR, format='OGG', subtype='VORBIS')
    else:
        sf.write(path, y.astype(np.float32), SR, subtype='PCM_16')


def coin_ping(base_f=2450, dur=0.22, seed=0):
    rng = np.random.default_rng(seed)
    t = T(dur)
    # Real brass token modes (inharmonic circular plate ratios!)
    ratios = [1.0, 1.59, 2.13, 2.65, 3.16, 4.08]
    amps   = [1.0, 0.65, 0.48, 0.30, 0.22, 0.12]
    decs   = [18,  26,   34,   45,   58,   75]
    y = np.zeros_like(t)
    for r, a, d in zip(ratios, amps, decs):
        f = base_f * r * rng.uniform(0.985, 1.015)
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * env_exp(t, d)
    # Crisp metallic strike click
    click = rng.normal(0, 1, len(t)) * env_exp(t, 280) * 0.45
    return (y * 0.45 + click) * np.minimum(1.0, t * 400.0)


# 1. Metallic Token Clinks (5 rich variations)
for i in range(5):
    save(f'clink_{i+1}', coin_ping(2250 + i * 210, 0.20, seed=10 + i))

# 2. Token Scoop / Cascade bursts (3 variations)
for i in range(3):
    rng = np.random.default_rng(100 + i)
    dur = 0.34
    y = np.zeros(int(dur * SR))
    for k in range(11):
        off = int((k * 0.018 + rng.uniform(0, 0.012)) * SR)
        c = coin_ping(1950 + rng.uniform(-350, 950), 0.14, seed=200 + i * 20 + k)
        n = min(len(c), len(y) - off)
        if n > 0:
            y[off:off + n] += c[:n] * rng.uniform(0.5, 1.0)
    # Soft low swoosh under the clatter
    t = T(dur)
    y += np.sin(2 * np.pi * (140 + 90 * t) * t) * env_exp(t, 12) * 0.22
    save(f'scoop_{i+1}', y)

# 3. Power Scoop & Jackhammer Slam + Aftershock
t = T(0.45)
rng = np.random.default_rng(301)
ps = np.sin(2 * np.pi * (110 + 180 * env_exp(t, 14)) * t) * env_exp(t, 8) * 0.7
for k in range(14):
    off = int(k * 0.014 * SR)
    c = coin_ping(2100 + k * 110, 0.18, seed=400 + k)
    n = min(len(c), len(ps) - off)
    ps[off:off + n] += c[:n] * 0.42
save('power_scoop', ps)

t = T(0.62)
thump = np.sin(2 * np.pi * (46 + 150 * env_exp(t, 28)) * t) * env_exp(t, 7.5) * 0.95
crunch = rng.normal(0, 1, len(t)) * env_exp(t, 18) * 0.4
jh = thump + crunch
for k in range(20):
    off = int((0.02 + k * 0.016) * SR)
    c = coin_ping(1700 + rng.uniform(0, 1400), 0.20, seed=500 + k)
    n = min(len(c), len(jh) - off)
    if n > 0:
        jh[off:off + n] += c[:n] * 0.36
save('jackhammer', jh)

t = T(0.50)
aft = np.sin(2 * np.pi * (62 + 120 * env_exp(t, 20)) * t) * env_exp(t, 7.0) * 0.85
aft += np.sin(2 * np.pi * 520 * t) * env_exp(t, 12) * 0.25
save('aftershock', aft)

# 4. Deposit Counter Ticks & Bank Complete Arcade Chime
for i in range(4):
    t = T(0.11)
    f = 880 * (2 ** ((i * 2) / 12.0))
    y = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2 * t)) * env_exp(t, 32)
    y += coin_ping(2800 + i * 250, 0.11, seed=600 + i) * 0.45
    save(f'bank_tick_{i+1}', y)

t = T(0.55)
y = np.zeros_like(t)
for idx, midi in enumerate([64, 68, 71, 76]):
    off = int(idx * 0.06 * SR)
    tt = T(0.35)
    f = 440 * 2 ** ((midi - 69) / 12.0)
    note = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2 * tt) + 0.15 * np.sin(2 * np.pi * f * 3 * tt)) * env_exp(tt, 8.5)
    n = min(len(note), len(y) - off)
    y[off:off + n] += note[:n] * 0.55
save('bank_done', y)

# 5. Magnet Loop, Tesla Zap, Vortex Loop, Vortex Boom, Hopper Place, Auto-Pump
t = T(1.5)
f0 = 110.0
mag = (np.sin(2 * np.pi * f0 * t) * 0.45 + np.sin(2 * np.pi * f0 * 2 * t) * 0.28 +
       np.sin(2 * np.pi * f0 * 3 * t) * 0.14 * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * t)))
mag *= (0.8 + 0.2 * np.sin(2 * np.pi * 4 * t))
save('magnet_loop', mag)

t = T(0.42)
rng = np.random.default_rng(700)
zap = np.tanh((np.sin(2 * np.pi * (420 + 680 * env_exp(t, 14) + 180 * np.sin(2 * np.pi * 42 * t)) * t) +
               rng.normal(0, 0.65, len(t))) * 1.8) * env_exp(t, 9.5) * 0.65
save('tesla_zap', zap)

t = T(1.6)
rng = np.random.default_rng(710)
nz = rng.normal(0, 1, len(t))
# Simple moving average low-pass swoosh
k = np.ones(18) / 18.0
swoosh = np.convolve(nz, k, mode='same')
vortex = swoosh * (0.55 + 0.25 * np.sin(2 * np.pi * 2.5 * t)) + np.sin(2 * np.pi * 88 * t) * 0.35 + np.sin(2 * np.pi * 176 * t) * 0.15
save('vortex_loop', vortex)

t = T(0.65)
vb = np.sin(2 * np.pi * (190 * env_exp(t, 6) + 38) * t) * env_exp(t, 5.5) * 0.85 + rng.normal(0, 0.35, len(t)) * env_exp(t, 12)
save('vortex_boom', vb)

t = T(0.24)
hp = np.sin(2 * np.pi * (160 + 240 * env_exp(t, 30)) * t) * env_exp(t, 16) * 0.6 + np.sin(2 * np.pi * 660 * t) * env_exp(t, 28) * 0.35
save('hopper_place', hp)

t = T(0.26)
pmp = np.sin(2 * np.pi * (320 + 520 * (t / 0.26)) * t) * np.sin(np.pi * t / 0.26) * 0.55
save('pump', pmp)

# 6. Arcade Juice: Perfect Grip, Flow Up, UI Click/Hover/Open/Close/Deny/Buy/Learn/Mastery/Level/Achieve/Floor/Boost/Relic
def chime(notes, step=0.065, dur=0.38, bright=0.45):
    tot = int((len(notes) * step + dur) * SR)
    y = np.zeros(tot)
    for i, m in enumerate(notes):
        off = int(i * step * SR)
        tt = T(dur)
        f = 440 * 2 ** ((m - 69) / 12.0)
        v = (np.sin(2 * np.pi * f * tt) + bright * np.sin(2 * np.pi * f * 2 * tt) + 0.18 * np.sin(2 * np.pi * f * 3 * tt)) * env_exp(tt, 7.5)
        n = min(len(v), tot - off)
        y[off:off + n] += v[:n] * 0.5
    return y


save('perfect', chime([72, 79, 84], 0.04, 0.32, 0.6))
save('flow_up', chime([69, 76, 81], 0.045, 0.28, 0.45))
save('click', chime([74], 0.01, 0.065, 0.3))
save('hover', chime([81], 0.01, 0.045, 0.2) * 0.55)
save('open', chime([64, 71], 0.04, 0.16, 0.3))
save('close', chime([71, 64], 0.04, 0.16, 0.3))
save('deny', chime([52, 49], 0.07, 0.20, 0.5))
save('buy', chime([67, 71, 74, 79], 0.045, 0.26, 0.45))
save('learn', chime([69, 73, 76, 81], 0.05, 0.32, 0.55))
save('mastery', chime([60, 64, 67, 72, 76, 79, 84], 0.055, 0.52, 0.6))
save('levelup', chime([64, 68, 71, 76, 80], 0.06, 0.44, 0.55))
save('achieve', chime([62, 66, 69, 74, 78, 81], 0.06, 0.46, 0.5))
save('floor', chime([55, 62, 67, 71, 74, 79], 0.075, 0.55, 0.55))
save('boost', chime([67, 72, 76, 79, 84], 0.05, 0.40, 0.6))
save('relic', chime([65, 69, 72, 77, 81, 84], 0.065, 0.48, 0.55))

# 7. Warm Subterranean Arcade Vault Ambience Loop (4s seamless)
t = T(4.0)
amb = (np.sin(2 * np.pi * 55 * t) * 0.14 + np.sin(2 * np.pi * 82.5 * t) * 0.07 +
       np.sin(2 * np.pi * 110 * t) * 0.05 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.25 * t)))
save('amb', amb * 0.45, ogg=True)


# 8. Original Loopable Retro-Arcade Synthwave-Funk OST (4 tracks: menu, game, deep, end)
def make_track(name, bpm, roots, lead_pat, seed=1, energy=1.0):
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    bars = len(roots)
    dur = bars * 4 * beat
    N = int(dur * SR)
    L = np.zeros(N, dtype=np.float64)
    R = np.zeros(N, dtype=np.float64)

    def add(sig, sec, pan=0.0, gain=1.0):
        o = int(sec * SR) % N
        gl = gain * math.sqrt((1.0 - pan) * 0.5)
        gr = gain * math.sqrt((1.0 + pan) * 0.5)
        n1 = min(len(sig), N - o)
        L[o:o + n1] += sig[:n1] * gl
        R[o:o + n1] += sig[:n1] * gr
        if n1 < len(sig):
            rem = len(sig) - n1
            L[:rem] += sig[n1:n1 + rem] * gl
            R[:rem] += sig[n1:n1 + rem] * gr

    def synth_bass(midi, d):
        tt = T(d)
        f = 440.0 * 2 ** ((midi - 69) / 12.0)
        # Warm analog saw-sub blend
        w = np.sin(2 * np.pi * f * tt) * 0.65 + np.tanh(np.sin(2 * np.pi * f * tt) * 2.2) * 0.25 + np.sin(4 * np.pi * f * tt) * 0.22
        env = np.minimum(1.0, tt * 160.0) * env_exp(tt, 5.5)
        return w * env

    def synth_pad(midis, d):
        tt = T(d)
        w = np.zeros_like(tt)
        for m in midis:
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            w += (np.sin(2 * np.pi * f * tt) + 0.28 * np.sin(2 * np.pi * f * 1.003 * tt) + 0.14 * np.sin(4 * np.pi * f * tt))
        env = np.minimum(1.0, tt * 18.0) * np.exp(-tt * 1.4)
        return w * env / max(1, len(midis))

    def synth_lead(midi, d):
        tt = T(d)
        f = 440.0 * 2 ** ((midi - 69) / 12.0)
        vib = 1.0 + 0.004 * np.sin(2 * np.pi * 5.5 * tt)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        w = np.sin(ph) * 0.65 + np.sin(2 * ph) * 0.25 + np.sin(3 * ph) * 0.12
        env = np.minimum(1.0, tt * 140.0) * env_exp(tt, 4.2)
        return w * env

    def kick():
        tt = T(0.18)
        return np.sin(2 * np.pi * (44 + 105 * env_exp(tt, 32)) * tt) * env_exp(tt, 14)

    def hat(accent=1.0):
        tt = T(0.05)
        return rng.normal(0, 1, len(tt)) * env_exp(tt, 95) * 0.25 * accent

    def snare():
        tt = T(0.14)
        return (rng.normal(0, 1, len(tt)) * env_exp(tt, 26) * 0.55 + np.sin(2 * np.pi * 195 * tt) * env_exp(tt, 30) * 0.45)

    for b, (root, chord) in enumerate(roots):
        bt = b * 4 * beat
        # Groovy arcade synth-funk bassline
        for step, semi in ((0.0, 0), (0.75, 0), (1.5, 7), (2.0, 0), (2.5, 12), (3.0, 10), (3.5, 7)):
            add(synth_bass(root - 12 + semi, beat * 0.48), bt + step * beat, -0.08, 0.38)
        # Warm electric keys chord
        add(synth_pad([root + c for c in chord], beat * 3.8), bt, 0.15, 0.22)
        # Crisp arpeggio sparkle
        arp = [root + 12 + c for c in chord]
        for s in range(8):
            add(synth_lead(arp[s % len(arp)], beat * 0.34), bt + s * 0.5 * beat, -0.32 if s % 2 == 0 else 0.32, 0.12 * energy)
        # Drum groove
        if energy > 0.4:
            for k in range(4):
                add(kick(), bt + k * beat, 0.0, 0.36 * energy)
                add(hat(0.9), bt + (k + 0.5) * beat, 0.24, 0.24 * energy)
            add(snare(), bt + 1.0 * beat, -0.1, 0.28 * energy)
            add(snare(), bt + 3.0 * beat, -0.1, 0.28 * energy)

    # Catchy arcade melody hook
    for bar, step, midi, ln in lead_pat:
        add(synth_lead(midi, ln * beat), (bar * 4 + step) * beat, 0.18, 0.26)

    # Gentle stereo delay echo
    d1, d2 = int(beat * 0.75 * SR), int(beat * 1.5 * SR)
    L_out = L + np.roll(R, d1) * 0.18 + np.roll(L, d2) * 0.10
    R_out = R + np.roll(L, d1) * 0.18 + np.roll(R, d2) * 0.10
    stereo = np.stack([L_out, R_out], axis=-1)
    stereo = np.tanh(stereo / (np.max(np.abs(stereo)) + 1e-6) * 1.35) * 0.62
    save('music_' + name, stereo, ogg=True)


MIN7 = (0, 3, 7, 10)
MAJ7 = (0, 4, 7, 11)
DOM7 = (0, 4, 7, 10)

make_track('menu', 106, [
    (53, MAJ7), (55, DOM7), (57, MIN7), (57, MIN7),
    (50, MIN7), (55, DOM7), (53, MAJ7), (52, MIN7),
], [
    (0, 0.0, 72, 1.0), (0, 1.5, 76, 0.75), (0, 2.5, 79, 1.25),
    (2, 0.0, 81, 1.0), (2, 1.5, 79, 0.75), (2, 2.5, 76, 1.25),
    (4, 0.0, 74, 1.0), (4, 1.5, 76, 0.75), (4, 2.5, 79, 1.25),
    (6, 0.0, 77, 1.5), (6, 2.0, 76, 1.5),
], seed=11, energy=0.55)

make_track('game', 120, [
    (57, MIN7), (57, MIN7), (53, MAJ7), (55, DOM7),
    (57, MIN7), (50, MIN7), (53, MAJ7), (52, DOM7),
    (53, MAJ7), (55, DOM7), (60, MAJ7), (57, MIN7),
    (50, MIN7), (55, DOM7), (57, MIN7), (52, DOM7),
], [
    (0, 0.0, 76, 0.5), (0, 0.5, 79, 0.5), (0, 1.0, 81, 1.0), (0, 2.5, 79, 0.5), (0, 3.0, 76, 0.8),
    (2, 0.0, 77, 0.75), (2, 1.0, 76, 0.75), (2, 2.0, 74, 1.5),
    (4, 0.0, 76, 0.5), (4, 0.5, 79, 0.5), (4, 1.0, 84, 1.0), (4, 2.5, 81, 0.5), (4, 3.0, 79, 0.8),
    (6, 0.0, 77, 1.0), (6, 1.5, 76, 0.75), (6, 2.5, 72, 1.25),
    (8, 0.0, 81, 1.0), (8, 1.5, 79, 0.75), (8, 2.5, 76, 1.25),
    (10, 0.0, 84, 1.0), (10, 1.5, 83, 0.75), (10, 2.5, 81, 1.25),
    (12, 0.0, 77, 0.75), (12, 1.0, 79, 0.75), (12, 2.0, 81, 1.5),
    (14, 0.0, 79, 1.0), (14, 1.5, 76, 0.75), (14, 2.5, 74, 1.25),
], seed=22, energy=0.95)

make_track('deep', 126, [
    (50, MIN7), (50, MIN7), (46, MAJ7), (48, DOM7),
    (50, MIN7), (53, MAJ7), (55, MIN7), (57, DOM7),
    (46, MAJ7), (48, DOM7), (50, MIN7), (53, MAJ7),
    (55, MIN7), (57, DOM7), (50, MIN7), (57, DOM7),
], [
    (0, 0.0, 74, 0.5), (0, 0.5, 77, 0.5), (0, 1.0, 81, 1.0), (0, 2.5, 79, 0.5), (0, 3.0, 77, 0.8),
    (2, 0.0, 74, 0.75), (2, 1.0, 72, 0.75), (2, 2.0, 69, 1.5),
    (4, 0.0, 77, 0.5), (4, 0.5, 81, 0.5), (4, 1.0, 86, 1.0), (4, 2.5, 84, 0.5), (4, 3.0, 81, 0.8),
    (8, 0.0, 82, 1.0), (8, 1.5, 81, 0.75), (8, 2.5, 77, 1.25),
    (12, 0.0, 79, 0.75), (12, 1.0, 81, 0.75), (12, 2.0, 84, 1.5),
], seed=33, energy=1.05)

make_track('end', 118, [
    (60, MAJ7), (55, DOM7), (57, MIN7), (53, MAJ7),
    (60, MAJ7), (55, DOM7), (53, MAJ7), (55, DOM7),
], [
    (0, 0.0, 76, 0.75), (0, 1.0, 79, 0.75), (0, 2.0, 84, 1.5),
    (2, 0.0, 81, 0.75), (2, 1.0, 79, 0.75), (2, 2.0, 76, 1.5),
    (4, 0.0, 79, 0.75), (4, 1.0, 83, 0.75), (4, 2.0, 88, 1.5),
    (6, 0.0, 84, 1.5), (6, 2.0, 86, 1.5),
], seed=44, energy=0.85)

print('Generated all arcade SFX & 4 original music tracks in', OUT)
