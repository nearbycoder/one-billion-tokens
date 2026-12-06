"""Cuts the story trailer from the captured footage and the ElevenLabs audio.

    uv run -q --with numpy --with scipy --with pillow --with pyloudnorm python art/trailer/edit.py [--draft]

Inputs:
    art/trailer/footage/<shot>.mp4 + <shot>.sfx.txt   game captures (Dev/Film.cs, see shots_*.json)
    art/trailer/audio/                                score, voice takes and trailer hits (art/audio/eleven.py trailer)
    game/Assets/Resources/Audio/                      the game's own sounds, replayed from the capture logs
Outputs (art/trailer/out/):
    trailer.mp4 (1080p60), poster.jpg, trailer.vtt

The cut follows the score: a music-box intro (0-16 s), a build (16-32), a hard stop and the drop at 33,
a montage cut on the beat (120 BPM) to a stop at 64.1, the climax to 82.1, then the logo on the final hit.
"""
import json, math, os, random, subprocess, sys
import numpy as np
import pyloudnorm as pyln
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import minimum_filter1d, uniform_filter1d

R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FOOT = os.path.join(R, 'art/trailer/footage')
TAUD = os.path.join(R, 'art/trailer/audio')
GAUD = os.path.join(R, 'game/Assets/Resources/Audio')
FONTS = os.path.join(R, 'game/Assets/Resources/Fonts')
OUT = os.path.join(R, 'art/trailer/out')
TMP = os.path.join(OUT, 'tmp')
W, H, FPS, SR = 1920, 1080, 60, 48000
DRAFT = '--draft' in sys.argv
random.seed(7)

sys.path.insert(0, os.path.join(R, 'art/audio'))
from manifest import TRAILER_VO  # noqa: E402

def fr(t):  # snap to a frame
    return round(t * FPS) / FPS

def beat(k):  # the drop lands on beat 0; 120 BPM
    return fr(33.04 + 0.5 * k)

# ---------------------------------------------------------------- the cut
# (start, end, shot, source in, extras) - shot 'black' is an empty frame, 'end' the logo card
CUT = []
def cut(t0, t1, shot, src=0.0, **kw):
    CUT.append(dict(t0=fr(t0), t1=fr(t1), shot=shot, src=src, **kw))

# ACT 1 - the legend (music box)
cut(0.0, 2.6, 'black')
cut(2.6, 8.9, 'e_title', 0.0, fade_in=0.9)
cut(8.9, 10.2, 'f_dive', 0.0)                    # "Six shelves."
cut(10.2, 12.3, 'f_payout', 0.0)                 # "One payout slot."
cut(12.3, beat(-34), 'e_counter', 0.0)           # "...one billion tokens."
# ACT 2 - the Colossus, and a very small customer (build)
cut(beat(-34), beat(-28), 'e_wheel', 0.0)        # the laugh
cut(beat(-28), 21.84, 'e_overlook', 0.6)         # "Forty years, and nobody has ever cleared me."
cut(21.84, beat(-20), 'f_pusher', 0.4)           # "NOBODY!"
cut(beat(-20), beat(-14), 'e_deck', 0.6)         # "Until tonight."
cut(beat(-14), beat(-8), 'e_chute', 0.3)         # "Oh look, a customer!"
cut(beat(-8), 32.0, 'e_hands', 0.3)              # "I'm gonna need a bigger shovel."
cut(32.0, beat(0), 'black')
# ACT 3 - the heist (drop; cut on the bar)
cut(beat(0), beat(8), 'f_shovel', 0.3)
cut(beat(8), beat(12), 'f_jackhammer', 0.2)      # "Hey! Those are MY coins!"
cut(beat(12), beat(18), 'f_magnet', 0.6)
cut(beat(18), beat(22), 'f_hopper', 0.25)
cut(beat(22), beat(26), 'f_tesla', 0.1)
cut(beat(26), beat(30), 'f_shop', 0.35)
cut(beat(30), beat(34), 'f_tree', 0.35)
cut(beat(34), beat(42), 'f_vortex', 0.42)        # "Is that a TORNADO CANNON?!"
cut(beat(42), beat(50), 'f_dive', 1.5)
cut(beat(50), beat(58), 'f_hud_dig', 0.5)        # "Okay, okay! What if we call it a draw?"
cut(beat(58), 64.1, 'f_ledge', 2.0)
cut(64.1, 64.5, 'black')
# ACT 4 - the payout (climax)
cut(64.5, beat(71), 'f_holo', 0.4)               # "One billion tokens."
cut(beat(71), beat(79), 'f_dive', 6.0)           # "One way out."
cut(beat(79), beat(81), 'f_vortex', 3.95)
cut(beat(81), beat(83), 'f_shovel', 2.0)
cut(beat(83), beat(85), 'f_tesla', 0.2)
cut(beat(85), beat(87), 'f_jackhammer', 0.3)
cut(beat(87), beat(89), 'f_magnet', 3.4)
cut(beat(89), beat(90), 'e_wheel', 2.2)
cut(beat(90), 82.1, 'f_payout', 2.9)             # "Don't you DARE-"
cut(82.1, 83.1, 'black')
cut(83.1, 90.6, 'end')
END = CUT[-1]['t1']

# Voice: (time, line, take)
VO = [(0.8, 'n1', 2), (4.0, 'n2', 2), (8.95, 'n3', 2),
      (16.1, 'c1', 2), (fr(beat(-20) + 0.3), 'n4', 2), (25.3, 'c2', 1), (30.45, 'p1', 1),
      (beat(9) + 0.05, 'c3', 2), (beat(35) - 0.1, 'c4', 1), (beat(51) - 0.2, 'c5', 1),
      (65.0, 'n5', 2), (beat(72) - 0.05, 'n6', 2), (beat(91) + 0.1, 'c6', 2), (85.4, 'c7', 2)]

# Trailer hits: (time, file, gain dB)
FX = [(0.2, 'coin_drop', -4), (2.55, 'whoosh_3', -12),
      (beat(-34), 'whoosh_1', -14), (21.80, 'impact_2', -10), (beat(-20) - 0.05, 'braam', -6),
      (25.3 + 2.5, 'shrink', -8), (beat(0) - 5.62, 'riser', -9), (beat(0) - 0.45, 'whoosh_3', -8),
      (beat(0), 'impact_1', -2), (beat(42) - 0.25, 'whoosh_1', -10), (64.5, 'impact_2', -4),
      (beat(71) - 0.2, 'whoosh_3', -10), (81.55, 'power_down', -4), (83.1, 'logo_slam', -1)]

# Word cards over the montage: (start, end, text)
CARDS = [(beat(0) + 0.05, beat(3), 'DIG'), (beat(18) + 0.05, beat(21), 'BANK'),
         (beat(26) + 0.05, beat(29), 'UPGRADE'), (beat(42) + 0.05, beat(45), 'GO DEEPER')]
FLASH = [beat(0), 64.5]
LETTERBOX_UNTIL = beat(0)

# ---------------------------------------------------------------- helpers
def run(cmd, **kw):
    r = subprocess.run(cmd, **kw)
    if r.returncode:
        sys.exit(f'failed: {" ".join(cmd[:6])} ...')
    return r

def decode(path):
    raw = run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
              capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

_cache = {}
def clip(path):
    if path not in _cache:
        _cache[path] = decode(path)
    return _cache[path]

def place(bus, y, t, gain=1.0):
    i = int(round(t * SR))
    if i < 0:
        y, i = y[-i:], 0
    n = min(len(y), len(bus) - i)
    if n > 0:
        bus[i:i + n] += y[:n] * gain

def repitch(y, p):
    if abs(p - 1) < 1e-3:
        return y
    pos = np.arange(0, len(y) - 1, p)
    i = pos.astype(int); f = (pos - i)[:, None]
    return y[i] * (1 - f) + y[i + 1] * f

def db(x):
    return 10 ** (x / 20)

def game_sound(name):
    p = os.path.join(GAUD, name + '.wav')
    if os.path.exists(p):
        return p
    alts = [os.path.join(GAUD, f'{name}_{k}.wav') for k in range(1, 9)]
    alts = [a for a in alts if os.path.exists(a)]
    return random.choice(alts) if alts else None

# ---------------------------------------------------------------- audio
def mix():
    n = int((END + 0.5) * SR)
    score = np.zeros((n, 2), np.float32); place(score, clip(os.path.join(TAUD, 'score.wav')), 0.0)
    voice = np.zeros_like(score); hits = np.zeros_like(score); game = np.zeros_like(score)
    for t, line, take in VO:
        place(voice, clip(os.path.join(TAUD, f'vo_{line}_t{take}.wav')), t, db(1.5 if line[0] == 'c' else 0))
    for t, name, g in FX:
        place(hits, clip(os.path.join(TAUD, name + '.wav')), t, db(g))

    # The game's own sounds, replayed from what each capture logged
    for c in CUT:
        log = os.path.join(FOOT, c['shot'] + '.sfx.txt')
        if c['shot'] in ('black', 'end') or not os.path.exists(log):
            continue
        a, b = c['src'], c['src'] + (c['t1'] - c['t0'])
        loops = {}
        for row in open(log):
            p = row.split()
            if len(p) < 4:
                continue
            t = float(p[0])
            if not (a <= t < b):
                continue
            if p[1] == 'loop':
                loops.setdefault(p[2], []).append((t, float(p[3]), float(p[4])))
                continue
            path = game_sound(p[1])
            if path:
                pitch = float(p[3]) * (1 + random.uniform(-0.05, 0.05))
                place(game, repitch(clip(path), pitch), c['t0'] + t - a, float(p[2]))
        for name, pts in loops.items():
            path = game_sound(name)
            if not path:
                continue
            src = clip(path)
            seg = int((b - a) * SR)
            # the log only has frames where the loop was audible; every other frame is silence
            nf = int(round((b - a) * FPS)) + 1
            vg, pg = np.zeros(nf), np.ones(nf)
            for t, v, p in pts:
                j = int(round((t - a) * FPS))
                if 0 <= j < nf:
                    vg[j], pg[j] = v, p
            tt, tf = np.arange(seg) / SR, np.arange(nf) / FPS
            vol = uniform_filter1d(np.interp(tt, tf, vg), int(0.03 * SR))
            rate = np.interp(tt, tf, pg)
            phase = np.cumsum(rate) % (len(src) - 1)
            i = phase.astype(int); f = (phase - i)[:, None]
            y = (src[i] * (1 - f) + src[i + 1] * f) * vol[:, None]
            place(game, y.astype(np.float32), c['t0'])

    # Level each bus, then duck music and game sound under the voice
    meter = pyln.Meter(SR)
    def loud(x):
        act = np.abs(x).max(1) > 1e-4
        return meter.integrated_loudness(x[act]) if act.sum() > SR else -70
    score *= db(-15 - loud(score))
    voice *= db(-13 - loud(voice))
    game *= db(-21 - loud(game))
    hits *= db(-3)
    env = uniform_filter1d(np.abs(voice).max(1), int(0.05 * SR))
    env = (env > 0.004).astype(np.float32)
    k = 48  # control rate 1 kHz: fast attack, slow release
    e = env[::k].copy(); s = 0.0
    for j in range(len(e)):
        s += (e[j] - s) * (0.25 if e[j] > s else 0.012)
        e[j] = s
    duck = np.repeat(e, k)[:n][:, None]
    mixd = score * (1 - (1 - db(-7)) * duck) + game * (1 - (1 - db(-6)) * duck) + voice + hits

    # Master: loudness for the web (-14 LUFS), a clean peak ceiling, a short fade at the end
    mixd *= db(-14 - meter.integrated_loudness(mixd))
    for _ in range(2):
        mixd = limit(mixd, db(-1.2))
        mixd *= db(-14 - meter.integrated_loudness(mixd))
    mixd = limit(mixd, db(-1.2))
    f = int(0.6 * SR); mixd[-f:] *= np.linspace(1, 0, f)[:, None]
    print(f'mix: {meter.integrated_loudness(mixd):.1f} LUFS, peak {20 * np.log10(np.abs(mixd).max()):.1f} dBFS')
    path = os.path.join(TMP, 'mix.f32')
    mixd.astype(np.float32).tofile(path)
    return path

def limit(x, ceil):
    need = np.minimum(1.0, ceil / np.maximum(np.abs(x).max(1), 1e-9))
    w = int(0.008 * SR)
    g = uniform_filter1d(minimum_filter1d(need, 2 * w + 1), w)
    return (x * np.minimum(g, need)[:, None]).astype(np.float32)

# ---------------------------------------------------------------- graphics
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

def word_card(text, path):
    """A chunky arcade word: gold with a dark outline and a hot-pink offset shadow, tipped a few degrees."""
    f = font('LilitaOne.ttf', 210)
    pad = 60
    box = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), text, font=f, stroke_width=14)
    w, h = box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2
    im = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(im)
    o = (pad - box[0], pad - box[1])
    d.text((o[0] + 12, o[1] + 12), text, font=f, fill=(255, 63, 184, 255), stroke_width=14, stroke_fill=(255, 63, 184, 255))
    d.text(o, text, font=f, fill=(0, 0, 0, 0), stroke_width=14, stroke_fill=(26, 11, 51, 255))
    # gold gradient fill
    mask = Image.new('L', (w, h)); ImageDraw.Draw(mask).text(o, text, font=f, fill=255)
    grad = Image.new('RGBA', (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        k = min(1, max(0, (y - pad) / max(1, h - 2 * pad)))
        gd.line([(0, y), (w, y)], fill=(255, int(244 - 60 * k), int(170 - 150 * k), 255))
    im.paste(grad, (0, 0), mask)
    im = im.rotate(4, resample=Image.BICUBIC, expand=True)
    glow = im.split()[3].filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.55))
    out = Image.new('RGBA', im.size, (12, 8, 30, 0)); out.putalpha(glow)
    out.alpha_composite(im)
    out.save(path)

def frame_at(shot, t):
    raw = run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', os.path.join(FOOT, shot + '.mp4'), '-frames:v', '1',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (W, H), raw)

def end_card(path):
    """The logo slams in on the final hit over a blurred PAYOUT sign, then the call to action."""
    dur = END - 83.1
    bg = frame_at('f_payout', 6.9).filter(ImageFilter.GaussianBlur(22))
    bg = Image.blend(bg, Image.new('RGB', (W, H), (11, 10, 26)), 0.62)
    vig = Image.radial_gradient('L').resize((W, H)).point(lambda v: int(v * 0.75))
    bg = Image.composite(Image.new('RGB', (W, H), (6, 4, 14)), bg, vig)
    logo = Image.open(os.path.join(R, 'art/logo/logo.png')).convert('RGBA')
    lw = 1060
    lh = round(logo.height * lw / logo.width)
    sp = 90  # the blur needs room around the logo or it is clipped into a visible box
    shadow = Image.new('L', (lw + 2 * sp, lh + 2 * sp))
    shadow.paste(logo.split()[3].resize((lw, lh)), (sp, sp))
    shadow = shadow.filter(ImageFilter.GaussianBlur(30))
    f1, f2 = font('LilitaOne.ttf', 66), font('Nunito-Bold.ttf', 40)
    t1, t2 = 'PLAY FREE IN YOUR BROWSER', 'nearbycoder.github.io/one-billion-tokens'
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12',
                           '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    rng = random.Random(3)
    for i in range(round(dur * FPS)):
        t = i / FPS
        z = 1.08 - 0.08 * min(1, t / dur)
        bw, bh = round(W * z), round(H * z)
        im = bg.resize((bw, bh), Image.BILINEAR).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
        im = Image.blend(Image.new('RGB', (W, H)), im, min(1, t / 0.25))
        if t < 0.16:
            s = 1 + 0.9 * (1 - t / 0.16) ** 3
        elif t < 0.45:
            s = 1 + 0.035 * math.sin((t - 0.16) / 0.29 * math.pi)
        else:
            s = 1 + 0.035 * (t - 0.45) / dur
        shake = max(0, 1 - (t - 0.12) / 0.4) if t > 0.12 else 0
        dx, dy = rng.uniform(-14, 14) * shake, rng.uniform(-10, 10) * shake
        sw, sh = round(lw * s), round(lh * s)
        cx, cy = W // 2 + dx, 430 + dy
        im = im.convert('RGBA')
        ps = round(sp * s)
        sl = Image.new('RGBA', (sw + 2 * ps, sh + 2 * ps), (0, 0, 0, 0))
        sl.putalpha(shadow.resize(sl.size).point(lambda v: int(v * 0.7)))
        im.alpha_composite(sl, (round(cx - sw / 2 - ps + 8), round(cy - sh / 2 - ps + 16)))
        im.alpha_composite(logo.resize((sw, sh), Image.BICUBIC), (round(cx - sw / 2), round(cy - sh / 2)))
        d = ImageDraw.Draw(im)
        for txt, fnt, y, t0, col in ((t1, f1, 790, 2.7, (46, 230, 255)), (t2, f2, 878, 3.1, (244, 239, 226))):
            a = min(1, max(0, (t - t0) / 0.35))
            if a <= 0:
                continue
            lay = Image.new('RGBA', (W, H))
            ld = ImageDraw.Draw(lay)
            tw = ld.textlength(txt, font=fnt)
            ld.text((W / 2 - tw / 2, y + 18 * (1 - a) ** 2), txt, font=fnt, fill=col + (255,),
                    stroke_width=5 if fnt is f1 else 3, stroke_fill=(11, 10, 26, 255))
            lay.putalpha(lay.split()[3].point(lambda v: int(v * a)))
            im.alpha_composite(lay)
        if 0.1 < t < 0.5:  # flash on the hit
            im = Image.blend(im, Image.new('RGBA', (W, H), (255, 255, 255, 255)), 0.85 * (1 - (t - 0.1) / 0.4) ** 2)
        if t > dur - 0.8:
            im = Image.blend(im, Image.new('RGBA', (W, H), (0, 0, 0, 255)), (t - (dur - 0.8)) / 0.8)
        if abs(t - 4.2) < 0.5 / FPS:
            im.convert('RGB').save(os.path.join(OUT, 'poster.jpg'), quality=90)
        ff.stdin.write(im.convert('RGB').tobytes())
    ff.stdin.close(); ff.wait()

def captions(path):
    def ts(t):
        return f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}'
    who = {'narrator': 'NARRATOR', 'colossus': 'THE COLOSSUS', 'tech': 'YOU'}
    rows = ['WEBVTT', '']
    for i, (t, line, take) in enumerate(VO):
        y = np.abs(clip(os.path.join(TAUD, f'vo_{line}_t{take}.wav'))).max(1)
        spoke = np.nonzero(y > y.max() * 0.05)[0][-1] / SR  # the takes carry a tail of room tone
        stop = min(END, t + spoke + 0.35, VO[i + 1][0] - 0.05 if i + 1 < len(VO) else END)
        sp, text, _ = TRAILER_VO[line]
        rows += [f'{ts(t)} --> {ts(stop)}', f'<v {who[sp]}>{text}', '']
    open(path, 'w').write('\n'.join(rows))

# ---------------------------------------------------------------- video
def assemble(mix_path):
    args, fil, labels = ['ffmpeg', '-v', 'error', '-y'], [], []
    k = 0
    for c in CUT:
        d = c['t1'] - c['t0']
        if c['shot'] == 'black':
            args += ['-f', 'lavfi', '-i', f'color=c=black:s={W}x{H}:r={FPS}:d={d:.4f}']
            fil.append(f'[{k}:v]setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{k}]')
        else:
            src = os.path.join(TMP, 'endcard.mp4') if c['shot'] == 'end' else os.path.join(FOOT, c['shot'] + '.mp4')
            args += ['-i', src]
            chain = f'[{k}:v]trim=start={c["src"]:.4f}:duration={d:.4f},setpts=PTS-STARTPTS,fps={FPS},setsar=1,format=yuv420p'
            if c.get('fade_in'):
                chain += f',fade=t=in:st=0:d={c["fade_in"]}'
            fil.append(chain + f'[v{k}]')
        labels.append(f'[v{k}]'); k += 1
    fil.append(''.join(labels) + f'concat=n={len(labels)}:v=1:a=0[base]')
    bar = 138
    fil.append(f"[base]drawbox=x=0:y=0:w=iw:h={bar}:color=black:t=fill:enable='lt(t,{LETTERBOX_UNTIL:.3f})',"
               f"drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black:t=fill:enable='lt(t,{LETTERBOX_UNTIL:.3f})'[s0]")
    cur = 's0'
    for i, (t0, t1, text) in enumerate(CARDS):
        png = os.path.join(TMP, f'card_{i}.png')
        word_card(text, png)
        d = t1 - t0
        args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{d:.4f}', '-i', png]
        # pops in big, settles, fades out
        fil.append(f"[{k}:v]format=rgba,scale=w='trunc(iw*(1+0.45*pow(max(0,1-t/0.14),2))/2)*2':h=-2:eval=frame,"
                   f"fade=t=out:st={d - 0.18:.3f}:d=0.18:alpha=1,setpts=PTS-STARTPTS+{t0:.4f}/TB[c{i}]")
        fil.append(f"[{cur}][c{i}]overlay=x='(W-w)/2':y='H*0.62-h/2':eval=frame:eof_action=pass[s{i + 1}]")
        cur = f's{i + 1}'; k += 1
    for j, t0 in enumerate(FLASH):
        args += ['-f', 'lavfi', '-i', f'color=c=white:s={W}x{H}:r={FPS}:d=0.35']
        fil.append(f'[{k}:v]format=rgba,fade=t=out:st=0:d=0.35:alpha=1,setpts=PTS-STARTPTS+{t0:.4f}/TB[f{j}]')
        fil.append(f'[{cur}][f{j}]overlay=eof_action=pass[x{j}]')
        cur = f'x{j}'; k += 1
    fil.append(f'[{cur}]format=yuv420p[vout]')
    args += ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', mix_path]
    graph = os.path.join(TMP, 'graph.txt')
    open(graph, 'w').write(';\n'.join(fil))
    out = os.path.join(OUT, 'trailer.mp4')
    enc = ['-c:v', 'libx264', '-preset', 'veryfast' if DRAFT else 'slow', '-crf', '23' if DRAFT else '20',
           '-maxrate', '6M', '-bufsize', '12M', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', f'{END:.3f}']
    run(args + ['-/filter_complex', graph, '-map', '[vout]', '-map', f'{k}:a'] + enc + [out])
    return out

def main():
    os.makedirs(TMP, exist_ok=True)
    for c in CUT:
        if c['shot'] not in ('black', 'end'):
            f = os.path.join(FOOT, c['shot'] + '.mp4')
            assert os.path.exists(f), c['shot']
            have = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f],
                             capture_output=True, text=True).stdout)
            assert c['src'] + c['t1'] - c['t0'] <= have + 1e-3, f"{c['shot']} needs {c['src'] + c['t1'] - c['t0']:.2f} s, has {have:.2f}"
    t = 0.0
    for c in CUT:
        assert abs(c['t0'] - t) < 1e-6, f'gap before {c}'
        t = c['t1']
    print(f'{len(CUT)} cuts, {END:.2f} s')
    mix_path = mix()
    end_card(os.path.join(TMP, 'endcard.mp4'))
    captions(os.path.join(OUT, 'trailer.vtt'))
    out = assemble(mix_path)
    print(out, f'{os.path.getsize(out) / 1e6:.1f} MB')

if __name__ == '__main__':
    main()
