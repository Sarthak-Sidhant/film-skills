#!/usr/bin/env python3
"""Mix voice, music, room and effects into sound.wav, at the right loudness, without clicks or clutter.

  mix.py cues.json --out sound.wav

cues.json:
{ "duration": 24.0,
  "voice": "vo/voice.wav",                    all of these are optional
  "music": {"file": "music.mp3", "start": 0, "db": 0},
  "room":  {"sound": "room"},                 a file, or any bed made by sfx.py (sfx.py --list)
  "cues": [ {"t": 1.20, "sound": "paper", "db": -14, "pan": -0.3},
            {"t": 4.05, "file": "sfx/bell.wav", "db": -10, "align": "peak", "secs": 1.2},
            {"t": 2, "sound": "engine", "db": -22, "secs": 4, "in": 0.5, "fade": 1, "rate": 1.3} ] }

t is the frame where something is seen. "align": "start" (default) puts the start of the sound there, "peak" its loudest
moment (whooshes, rises). A sound used more than once gets a new take or a small change in pitch and level each time.
Needs numpy and ffmpeg, and sfx.py next to this file."""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import sfx
SR = 48000; dB = lambda v: 10 ** (v / 20); lev = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
def load(f):
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(f), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode or not r.stdout: sys.exit(f'cannot read {f}')
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
def rms(x, w): k = int(w * SR); m = (x ** 2).mean(1); return np.sqrt(np.convolve(m, np.ones(k) / k, 'same'))
def fit(x, n): x = x[:n]; return np.pad(x, ((0, n - len(x)), (0, 0)))
def edges(x, a, b):
    x = x.copy(); a, b = min(len(x), int(a * SR)), min(len(x), int(b * SR)); x[:a] *= np.linspace(0, 1, a)[:, None] if a else 1
    if b: x[-b:] *= np.linspace(1, 0, b)[:, None]
    return x
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cues'); p.add_argument('--out', default='sound.wav'); p.add_argument('--lufs', type=float, default=-14.5); p.add_argument('--seed', type=int, default=1)
    a = p.parse_args(); base = Path(a.cues).resolve().parent; C = json.loads(Path(a.cues).read_text()); dur = C['duration']; N = round(dur * SR); R = np.random.default_rng(a.seed); Z = lambda: np.zeros((N, 2)); V, M, S, B = Z(), Z(), Z(), Z(); talk = np.zeros(N, bool); used = {}; late = []
    if C.get('voice'):
        V = fit(load(base / C['voice']), N); r = rms(V, .03); talk = r > max(r.max() * .06, 1e-4); V *= dB(-19) / np.sqrt((V[talk] ** 2).mean())
    for i, c in enumerate(C.get('cues', [])):
        k = c.get('sound') or c['file']; n = used[k] = used.get(k, 0) + 1
        x = np.repeat(sfx.make(c['sound'], n + a.seed * 100)[:, None], 2, 1) if c.get('sound') else load(base / c['file'])
        rate = c.get('rate', 1) * (1 if n == 1 or c.get('sound') else 2 ** (R.uniform(-1.2, 1.2) / 12)); g = c.get('db', -14) + (0 if n == 1 else R.uniform(-1.5, 1.0))
        if rate != 1: j = np.arange(0, len(x) - 1, rate); x = np.stack([np.interp(j, np.arange(len(x)), x[:, q]) for q in (0, 1)], 1)
        m = np.abs(x).max(1); x = x[max(0, np.argmax(m > m.max() * .08) - 96):] / m.max()
        if c.get('secs'): x = x[:int(c['secs'] * SR)]
        x = edges(x, c.get('in', .002), c.get('fade', .04)); at = c['t'] - (np.argmax(rms(x, .015)) / SR if c.get('align') == 'peak' else 0); o = max(0, round(at * SR))
        if o >= N: late.append(f'{k} at {c["t"]}'); continue
        pan = c.get('pan', 0); e = min(N, o + len(x)); S[o:e] += x[:e - o] * dB(g) * np.array([1 - max(0, pan) * .6, 1 + min(0, pan) * .6])
    if C.get('room'):
        q = C['room']; x = load(base / q['file']) if q.get('file') else np.stack([sfx.make(q.get('sound', 'room'), s, min(dur, 20) + 1) for s in (1, 2)], 1)
        x = np.tile(x, (int(N / len(x)) + 1, 1))[:N]; B = x / np.sqrt((x ** 2).mean()) * dB(q.get('db', -48))
    if C.get('music'):
        q = C['music']; x = load(base / q['file'])[int(q.get('start', 0) * SR):]
        if len(x) < N: print(f'LOOK  the music ends at {len(x) / SR:.1f} s, the film at {dur:.1f} s')
        M = fit(x, N); on = np.abs(M).max(1) > 1e-4; M = M / np.sqrt((M[on] ** 2).mean()) * dB((-24 if talk.any() else -17) + q.get('db', 0)); hop = 480; o = talk[::hop].astype(float); d = np.zeros_like(o); v = 0
        for i in range(len(o)): w = o[i:i + 13].max(); v += (w - v) * (.09 if w > v else .016); d[i] = v          # steps back just before a word, returns slowly
        M *= dB(-7 * np.interp(np.arange(N), np.arange(len(d)) * hop, d))[:, None]
    x = edges(V + M + S + B, .02, min(.8, dur * .1)); wav = lambda y: (['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-'], y.astype(np.float32).tobytes())
    def loud(inp, data=None): e = subprocess.run(['ffmpeg'] + inp + ['-af', 'loudnorm=print_format=json', '-f', 'null', '-'], input=data, capture_output=True).stderr.decode(); j = json.loads(e[e.rindex('{'):e.rindex('}') + 1]); return float(j['input_i']), float(j['input_tp'])
    i, d = wav(x); L = loud(i, d)[0]; gain = a.lufs - L if np.isfinite(L) else 0
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *i, '-af', f'volume={gain:.2f}dB,aresample=192000,alimiter=limit=-1.6dB:attack=3:release=60:level=0,aresample={SR}', '-t', str(dur), '-c:a', 'pcm_s24le', a.out], input=d, check=True)
    I, tp = loud(['-i', a.out]); print(f'{a.out}: {dur:.2f} s, {I:.1f} LUFS, true peak {tp:.1f} dB, {sum(used.values()) - len(late)} effects')
    peak = x.__abs__().max() * dB(gain); squash = 20 * np.log10(peak / dB(-1.6)) if peak > 0 else 0
    if squash > 5: print(f'LOOK  the loudest hit is pushed down {squash:.0f} dB. Lower the hits or accept a quieter film (--lufs -18)')
    if talk.any():
        print(f'while speaking: voice {lev(V[talk]):.0f} dB, music {lev(M[talk]):.0f}, effects {lev(S[talk]):.0f}')
        for c in C.get('cues', []):
            o = int(c['t'] * SR); w = slice(o, o + int(.25 * SR))
            if talk[w].any() and lev(S[w]) > lev(V[w][talk[w]]) - 3: print(f"LOOK  {c.get('sound') or c['file']} at {c['t']} s is nearly as loud as the word under it")
    T = sorted(c['t'] for c in C.get('cues', [])); busy = [q for q in T if sum(q <= u < q + 1 for u in T) > 6]
    if busy: print(f'LOOK  more than 6 effects in the second from {busy[0]:.2f} s: keep the ones that matter')
    for l in late: print(f'LOOK  {l} s is after the end, left out')
if __name__ == '__main__': main()
