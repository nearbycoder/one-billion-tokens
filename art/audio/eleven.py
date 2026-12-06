"""Generates every sound in One Billion Tokens with the ElevenLabs API: sound effects, the four music tracks,
the Colossus' voice lines, and the trailer's voice-over, sound design and score (see manifest.py).

Run (from the repository root):
  ELEVENLABS_API_KEY=... uv run --with numpy --with scipy --with soundfile --with pyloudnorm --with librosa \
      python art/audio/eleven.py [sfx] [music] [vo] [trailer] [--only name,name] [--fresh name,name]

Every API response is cached in art/audio/cache/ (gitignored) under a hash of its request, so running again only
re-cuts the audio. --fresh drops the cached takes of the named sounds and asks for new ones.
Outputs: game/Assets/Resources/Audio/ (the game) and art/trailer/audio/ (stems for art/trailer/edit.py).
"""
import concurrent.futures as cf
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

import numpy as np
import pyloudnorm
import soundfile as sf
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manifest as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../..'))
CACHE = os.path.join(HERE, 'cache')
GAME = os.path.join(ROOT, 'game/Assets/Resources/Audio')
TRAILER = os.path.join(ROOT, 'art/trailer/audio')
API = 'https://api.elevenlabs.io'
SR = 48000


def key():
    k = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not k and os.environ.get('ELEVENLABS_API_KEY_FILE'):
        k = open(os.environ['ELEVENLABS_API_KEY_FILE']).read().strip()
    if not k:
        sys.exit('Set ELEVENLABS_API_KEY (or ELEVENLABS_API_KEY_FILE) to generate audio.')
    return k


# ---------------------------------------------------------------------------------------------------------------
# API with an on-disk cache
# ---------------------------------------------------------------------------------------------------------------
def fetch(path, body, tag, take=0, timeout=300):
    """POSTs `body` to `path` once per (request, take) and returns the cached response file."""
    blob = json.dumps({'path': path, 'body': body, 'take': take}, sort_keys=True)
    h = hashlib.sha1(blob.encode()).hexdigest()[:12]
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, f'{tag}__{h}.audio')
    if os.path.exists(out):
        return out
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), method='POST',
                                 headers={'xi-api-key': key(), 'Content-Type': 'application/json'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                meta = {k.lower(): v for k, v in r.headers.items()}
            tmp = out + '.part'
            open(tmp, 'wb').write(data)
            os.replace(tmp, out)
            json.dump({'request': json.loads(blob), 'headers': meta}, open(out + '.json', 'w'), indent=1)
            print(f'  fetched {tag} ({len(data) // 1024} KB)', flush=True)
            return out
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:400]
            if e.code in (429, 500, 502, 503, 504) or 'concurrent' in msg:
                time.sleep(4 + attempt * 6)
                continue
            raise RuntimeError(f'{tag}: HTTP {e.code} {msg}')
        except (urllib.error.URLError, TimeoutError) as e:
            time.sleep(4 + attempt * 6)
            last = e
    raise RuntimeError(f'{tag}: gave up ({last if "last" in dir() else "retries"})')


def drop_cache(tag):
    for f in os.listdir(CACHE) if os.path.isdir(CACHE) else []:
        if f.split('__')[0] == tag:
            os.remove(os.path.join(CACHE, f))


def decode(path, sr=SR):
    """Any audio file -> float32 stereo array at `sr` (ffmpeg does the decoding)."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(sr), '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


# ---------------------------------------------------------------------------------------------------------------
# Cutting and levels
# ---------------------------------------------------------------------------------------------------------------
def db(x):
    return 20 * np.log10(max(x, 1e-12))


def punch(y, sr=SR, win=0.05):
    """Loudness as the game hears a one-shot: the loudest 50 ms RMS, in dBFS."""
    m = y.mean(1) if y.ndim == 2 else y
    w = max(1, min(len(m), int(win * sr)))
    c = np.convolve(m * m, np.ones(w) / w, 'valid')
    return 10 * np.log10(c.max() + 1e-12)


def limit(y, ceiling=0.93):
    """Soft-knee peak limiter: leaves everything under 0.7 alone, rounds off the rest under `ceiling`."""
    a = np.abs(y)
    knee = 0.7
    over = a > knee
    out = y.copy()
    span = ceiling - knee
    out[over] = np.sign(y[over]) * (knee + span * np.tanh((a[over] - knee) / span))
    return out


def trim(y, sr=SR, gate=-42, head=0.004, tail=0.06):
    """Cuts the silence before the attack (so sounds fire on the frame they are played) and after the tail."""
    m = np.abs(y).max(1)
    pk = m.max()
    if pk <= 0:
        return y
    thr = pk * 10 ** (gate / 20)
    idx = np.nonzero(m > thr)[0]
    a = max(0, idx[0] - int(head * sr))
    b = min(len(y), idx[-1] + int(tail * sr))
    return y[a:b]


def fade(y, sr, fade_in=0.002, fade_out=0.0):
    y = y.copy()
    n = min(len(y), max(1, int(fade_in * sr)))
    y[:n] *= np.linspace(0, 1, n)[:, None]
    if fade_out > 0:
        n = min(len(y), int(fade_out * sr))
        y[-n:] *= (np.cos(np.linspace(0, np.pi, n)) * 0.5 + 0.5)[:, None]
    return y


def loop_seam(y, sr, xf=0.25):
    """Makes a clip loop without a click: the last `xf` seconds are crossfaded into its start."""
    n = int(xf * sr)
    body = y[:-n].copy()
    t = np.linspace(0, np.pi / 2, n)[:, None]
    body[:n] = y[:n] * np.sin(t) + y[-n:] * np.cos(t)
    return body


def lufs(y, sr=SR):
    return pyloudnorm.Meter(sr).integrated_loudness(y)


def to_lufs(y, target, sr=SR):
    return y * 10 ** ((target - lufs(y, sr)) / 20)


def save(path, y, sr=SR, mono=False, fmt='wav', q=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if mono:
        y = y.mean(1)
    if fmt == 'wav':
        sf.write(path, y.astype(np.float32), sr, subtype='PCM_16')
    else:  # Ogg Vorbis; libsndfile's compression level runs from 0 (best) to 1 (smallest)
        # Written in small blocks: libsndfile's Vorbis encoder crashes on one big write.
        y = np.ascontiguousarray(y, dtype=np.float32)
        with sf.SoundFile(path, 'w', sr, 1 if y.ndim == 1 else y.shape[1], format='OGG', subtype='VORBIS',
                          compression_level=1.0 - (q or 6) / 10.0) as f:
            for i in range(0, len(y), 4096):
                f.write(y[i:i + 4096])


# ---------------------------------------------------------------------------------------------------------------
# Sound effects
# ---------------------------------------------------------------------------------------------------------------
def sfx_takes(name, d):
    n = d.get('n', 1)
    body = {'text': d['prompt'], 'duration_seconds': d['dur'], 'prompt_influence': d.get('infl', 0.5),
            'model_id': 'eleven_text_to_sound_v2'}
    if d.get('loop'):
        body['loop'] = True
    return [(f'{name}_{i + 1}' if n > 1 else name, fetch('/v1/sound-generation?output_format=mp3_44100_192', body,
                                                          f'sfx_{name}', take=i)) for i in range(n)]


def cut_sfx(raw, d, sr):
    y = decode(raw, sr)
    if d.get('loop'):
        y = loop_seam(y, sr, xf=min(0.35, len(y) / sr * 0.08))
    else:
        y = trim(y, sr)
        keep = int(d['keep'] * sr)
        if len(y) > keep:
            y = y[:keep]
        y = fade(y, sr, 0.002, min(d.get('fade', 0.1), len(y) / sr * 0.6))
    y *= 10 ** ((d['level'] - punch(y, sr)) / 20)
    return limit(y)


def make_sfx(table, outdir, sr, ext_loop='ogg'):
    jobs = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for name, d in table.items():
            jobs[name] = ex.submit(sfx_takes, name, d)
    for name, d in table.items():
        for out_name, raw in jobs[name].result():
            y = cut_sfx(raw, d, sr)
            mono = d.get('mono', False)
            if name == 'amb':
                save(os.path.join(outdir, out_name + '.ogg'), y, sr, fmt='ogg', q=5)
            else:
                save(os.path.join(outdir, out_name + '.wav'), y, sr, mono=mono)
            print(f'  {out_name:16s} {len(y) / sr:5.2f}s  punch {punch(y, sr):6.1f} dB  peak {db(np.abs(y).max()):5.1f} dB')


# ---------------------------------------------------------------------------------------------------------------
# Music
# ---------------------------------------------------------------------------------------------------------------
def music_body(d):
    chunks = []
    for name, ms, lines, styles in d['chunks']:
        text = '\n'.join([name] + list(lines))
        c = {'text': text, 'duration_ms': ms, 'positive_styles': styles}
        if d.get('negative'):
            c['negative_styles'] = d['negative']
        chunks.append(c)
    return {'composition_plan': {'chunks': chunks}, 'model_id': 'music_v2_5'}


def music_take(tag, d, take=0):
    return fetch('/v1/music?output_format=mp3_48000_192', music_body(d), tag, take=take, timeout=900)


def find_loop(y, sr, bpm, lo=(0.0, 0.3), hi=(0.6, 0.97), phrase=16, lenw=0.15):
    """Picks a loop [a, b) on the beat grid where what follows b sounds like what follows a, so the jump is
    inaudible. Returns sample indices."""
    import librosa
    m = y.mean(1).astype(np.float32)
    hop = 512
    _, beats = librosa.beat.beat_track(y=m, sr=sr, hop_length=hop, start_bpm=bpm, tightness=400, trim=False, units='samples')
    chroma = librosa.feature.chroma_cqt(y=m, sr=sr, hop_length=hop)
    mfcc = librosa.feature.mfcc(y=m, sr=sr, hop_length=hop, n_mfcc=20)
    rms = librosa.feature.rms(y=m, hop_length=hop)
    feat = np.vstack([chroma * 2, mfcc / 40, rms * 8])
    win = int(4.0 * sr / hop)  # compare four seconds after each candidate

    def vec(s):
        f = s // hop
        v = feat[:, f:f + win]
        if v.shape[1] < win:
            return None
        v = v - v.mean(1, keepdims=True) * 0
        return v.flatten() / (np.linalg.norm(v) + 1e-9)

    n = len(m)
    A = [i for i, s in enumerate(beats) if lo[0] * n <= s <= lo[1] * n]
    B = [i for i, s in enumerate(beats) if hi[0] * n <= s <= hi[1] * n]
    best = None
    for i in A:
        va = vec(beats[i])
        if va is None:
            continue
        for j in B:
            if (j - i) % phrase:  # whole phrases only (16 beats = four bars)
                continue
            vb = vec(beats[j])
            if vb is None:
                continue
            sim = float(va @ vb)
            score = sim + lenw * (beats[j] - beats[i]) / n
            if best is None or score > best[0]:
                best = (score, sim, beats[i], beats[j])
    if best is None:
        raise RuntimeError('no loop found')
    return best


def loop_music(y, sr, a, b, xf=0.08):
    n = int(xf * sr)
    out = y[a:b].copy()
    t = np.linspace(0, np.pi / 2, n)[:, None]
    out[:n] = y[a:a + n] * np.sin(t) + y[b:b + n] * np.cos(t)
    return out


def make_music(names, fresh):
    with cf.ThreadPoolExecutor(2) as ex:
        futs = {k: ex.submit(music_take, f'music_{k}', M.MUSIC[k]) for k in names}
    for k in names:
        d = M.MUSIC[k]
        y = decode(futs[k].result(), SR)
        score, sim, a, b = find_loop(y, SR, d['bpm'], **d.get('loopcut', {}))
        out = loop_music(y, SR, a, b)
        out = limit(to_lufs(out, -16.0))
        save(os.path.join(GAME, f'music_{k}.ogg'), out, SR, fmt='ogg', q=6)
        print(f'  music_{k:5s} source {len(y) / SR:5.1f}s  loop {a / SR:5.1f}-{b / SR:5.1f}s ({len(out) / SR:5.1f}s)  '
              f'seam match {sim:.3f}  {lufs(out):.1f} LUFS')


# ---------------------------------------------------------------------------------------------------------------
# Voices
# ---------------------------------------------------------------------------------------------------------------
def tts(tag, speaker, text, take=0):
    v = M.VOICES[speaker]
    body = {'text': text, 'model_id': 'eleven_v3', 'voice_settings': {'stability': v['stability']}}
    return fetch(f'/v1/text-to-speech/{v["id"]}?output_format=mp3_44100_192', body, tag, take=take)


def reverb_ir(sr, rt60, predelay, seed, lp=6500):
    rng = np.random.default_rng(seed)
    n = int(rt60 * sr)
    t = np.arange(n) / sr
    env = np.exp(-6.9 * t / rt60)
    ir = rng.normal(0, 1, (n, 2)) * env[:, None]
    b, a = signal.butter(2, lp / (sr / 2))
    ir = signal.lfilter(b, a, ir, axis=0)
    ir = np.vstack([np.zeros((int(predelay * sr), 2)), ir])
    return ir / np.sqrt((ir ** 2).sum(0, keepdims=True))


def voice_fx(y, sr, kind):
    """The Colossus talks through a forty-year-old PA horn in a glass cabinet; the narrator sits in a small room."""
    if kind == 'dry':
        return y
    hp = signal.butter(2, 75 / (sr / 2), 'high', output='sos')
    y = signal.sosfilt(hp, y, axis=0)
    if kind == 'machine':
        body = signal.sosfilt(signal.butter(2, 240 / (sr / 2), output='sos'), y, axis=0)
        pres = signal.sosfilt(signal.butter(2, [1700 / (sr / 2), 4200 / (sr / 2)], 'band', output='sos'), y, axis=0)
        y = y + 0.30 * body + 0.22 * pres
        y = y / (np.abs(y).max() + 1e-9) * 0.9
        y = np.tanh(1.5 * y) / np.tanh(1.5)
        wet, rt, pre = 0.13, 1.4, 0.022
    else:
        wet, rt, pre = 0.06, 0.8, 0.012
    tail = np.zeros((int(rt * sr * 0.6), 2))
    y = np.vstack([y, tail])
    r = signal.fftconvolve(y, reverb_ir(sr, rt, pre, 7), axes=0)[:len(y)]
    return y + wet * r * (np.abs(y).max() / (np.abs(r).max() + 1e-9))


def cut_vo(raw, speaker, sr):
    y = decode(raw, sr)
    y = trim(y, sr, gate=-45, head=0.03, tail=0.12)
    y = fade(y, sr, 0.005, 0.03)
    y = voice_fx(y, sr, M.VOICES[speaker]['fx'])
    y = trim(y, sr, gate=-55, head=0.0, tail=0.05)
    y = fade(y, sr, 0.0, 0.08)
    return limit(to_lufs(y, -16.0, sr))


def make_vo(table, outdir, prefix, mono, takes=1, write_subs=None):
    with cf.ThreadPoolExecutor(4) as ex:
        futs = {(k, t): ex.submit(tts, f'vo_{k}', sp, say, t)
                for k, (sp, sub, say) in table.items() for t in range(takes)}
    subs = []
    for k, (sp, sub, say) in table.items():
        for t in range(takes):
            y = cut_vo(futs[(k, t)].result(), sp, 44100)
            suffix = f'_t{t + 1}' if takes > 1 else ''
            if mono:
                save(os.path.join(outdir, f'{prefix}{k}{suffix}.ogg'), y, 44100, mono=True, fmt='ogg', q=5)
            else:
                save(os.path.join(outdir, f'{prefix}{k}{suffix}.wav'), y, 44100)
            print(f'  {prefix}{k}{suffix:4s} {len(y) / 44100:5.2f}s  {sub}')
        subs.append(f'{k}|{sp}|{sub}')
    if write_subs:
        open(write_subs, 'w').write('\n'.join(subs) + '\n')


# ---------------------------------------------------------------------------------------------------------------
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    only = fresh = None
    for i, a in enumerate(sys.argv):
        if a == '--only':
            only = set(sys.argv[i + 1].split(','))
        if a == '--fresh':
            fresh = set(sys.argv[i + 1].split(','))
    kinds = set(args) or {'sfx', 'music', 'vo', 'trailer'}
    pick = (lambda t: {k: v for k, v in t.items() if not only or k in only})

    if fresh:
        for f in fresh:
            for tag in (f'sfx_{f}', f'music_{f}', f'vo_{f}'):
                drop_cache(tag)

    if 'sfx' in kinds:
        print('Sound effects')
        make_sfx(pick(M.SFX), GAME, 44100)
    if 'vo' in kinds:
        print('Voice lines')
        t = pick(M.VO)
        make_vo(t, GAME, 'vo_', mono=True, write_subs=os.path.join(GAME, 'vo_lines.txt') if not only else None)
    if 'music' in kinds:
        print('Music')
        make_music([k for k in M.MUSIC if not only or k in only], fresh)
    if 'trailer' in kinds:
        print('Trailer')
        make_sfx(pick(M.TRAILER_SFX), TRAILER, SR)
        make_vo(pick(M.TRAILER_VO), TRAILER, 'vo_', mono=False, takes=2)
        if not only or 'score' in only:
            y = decode(music_take('music_trailer', M.TRAILER_MUSIC), SR)
            save(os.path.join(TRAILER, 'score.wav'), limit(to_lufs(y, -14.0)), SR)
            print(f'  score {len(y) / SR:.1f}s')


if __name__ == '__main__':
    main()
