#!/usr/bin/env python3
"""Check a finished film with numbers: what eyes miss in stills and what players and people complain about.

  check.py film.mp4                      picture, motion, grain and sound checks
  check.py film.mp4 --against old.mp4    how alike are they? (one or more films)
  check.py film.mp4 --remember           compare with every remembered film, then remember this one
  check.py film.mp4 --steps 12           the scene moves on 12 steps a second (stop motion, cut paper, clay)

FAIL must be fixed. LOOK means open that second and decide: a planned cut is fine, a glitch is not.
Exit code 1 if anything failed. Needs numpy and ffmpeg."""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
np.seterr(all='ignore')
HIST = Path(os.environ.get('FILM_HISTORY', '~/.film-skills/history.json')).expanduser(); BAD = []
def say(kind, text):
    print(f'{kind:<5} {text}'); BAD.append(text) if kind == 'FAIL' else None
def raw(f, *args): return subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(f), *args, '-'], capture_output=True, check=True).stdout
def info(f):
    if not Path(f).is_file(): sys.exit(f'no such film: {f}')
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(f)], capture_output=True, text=True, check=True).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video'); a, b = map(int, v['avg_frame_rate'].split('/'))
    return v['width'], v['height'], a / b, float(j['format']['duration']), any(s['codec_type'] == 'audio' for s in j['streams'])
def small(f, w=48, h=48):
    return np.frombuffer(raw(f, '-vf', f'scale={w}:{h}:flags=area', '-pix_fmt', 'rgb24', '-f', 'rawvideo'), 'u1').reshape(-1, h, w, 3) / 255.
def luma(x): return x @ np.array([.2126, .7152, .0722])
def when(I, fps, gap=.25):
    out = []
    for i in I:
        if not out or i / fps - out[-1] > gap: out.append(i / fps)
    return ', '.join(f'{t:.2f}' for t in out[:12]) + (' ...' if len(out) > 12 else '')

def flashes(x, fps):
    """Largest share of the frame with more than three flashes (six swings of 10% brightness) in any second."""
    L = luma(np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)).reshape(len(x), -1); lo, hi = L[0].copy(), L[0].copy(); d = np.zeros(L.shape[1], int); n = np.zeros(L.shape, bool)
    for i in range(1, len(L)):
        v = L[i]; lo = np.minimum(lo, v); hi = np.maximum(hi, v); up = (d <= 0) & (v - lo >= .1) & (lo < .8); dn = (d >= 0) & (hi - v >= .1) & (v < .8) & ~up
        d[up] = 1; hi[up] = v[up]; d[dn] = -1; lo[dn] = v[dn]; n[i] = up | dn
    c = np.cumsum(n, 0, dtype=int); k = int(round(fps)); s = np.array([(c[min(i + k, len(L) - 1)] - c[i] > 6).mean() for i in range(len(L) - 1)] or [0]); return s.max(), s.argmax() / fps

def jumps(d):
    sm = np.array([np.median(d[max(0, i - 4):i + 5]) for i in range(len(d))]); return (d > 6 * sm + .8) & (d > 1.5)

def picture(x, fps, dur, steps=0, cuts=()):
    L = luma(x); sd = L.reshape(len(L), -1).std(1); m = L.reshape(len(L), -1).mean(1); empty = np.where(sd < .008)[0]
    if len(empty) and empty[0] == 0: say('FAIL', 'the first frame is empty. It is the thumbnail: start on a picture.')
    elif len(empty): say('LOOK', f'frames of one flat colour at {when(empty, fps)} s')
    else: say('PASS', f'no empty frames, first frame contrast {sd[0] * 255:.0f}')
    d = np.abs(np.diff(x, axis=0)).reshape(len(x) - 1, -1).mean(1) * 255; bad = np.zeros(len(d), bool); f = np.arange(1, len(x))
    on = np.floor(f / fps * steps + 1e-6) != np.floor((f - 1) / fps * steps + 1e-6) if steps else np.ones(len(d), bool)      # frames where a step may change
    for g in (on, ~on):
        if g.any(): bad[g] = jumps(d[g])
    jump = np.where(bad)[0] + 1; flow = np.where(bad, 0, d)                   # movement without the cuts
    if len(jump) and cuts: jump = np.array([j for j in jump if min(abs(j / fps - c) for c in cuts) > 1.6 / fps], int)
    say('LOOK' if len(jump) else 'PASS', f'sudden changes at {when(jump, fps, 0)} s: planned cuts or glitches?' + ('' if steps else ' (stop motion: say --steps 12)') if len(jump) else 'no sudden one-frame changes')
    F = np.abs(np.diff(x, axis=0)).reshape(len(x) - 1, -1).max(1) * 255; still = F < .9; run = best = at = 0
    for i, v in enumerate(still):
        run = run + 1 if v else 0
        if run > best: best, at = run, i - run + 1
    dup = [i + 1 for i in range(3, len(d) - 3) if d[i] < .12 * max(flow[i - 3:i + 4]) and max(flow[i - 3:i]) > .3 and max(flow[i + 1:i + 4]) > .3]
    if steps: say('PASS', f'judged as {steps:g} steps a second, repeated frames are meant')
    elif len(dup) > max(2, .02 * len(d)): say('LOOK', f'{len(dup)} frames repeat while things move (at {when(dup, fps)} s). Fine for stop motion (say --steps 12), otherwise it stutters.')
    else: say('PASS', 'no stutter')
    say('LOOK' if best / fps > 1.2 else 'PASS', f'nothing at all moves for {best / fps:.1f} s from {at / fps:.2f} s' + ('' if best / fps <= 1.2 else ' (fine only as an end card)'))
    w, t = flashes(x, fps); say('FAIL' if w > .25 else 'PASS', f'flashing: at most {w * 100:.0f}% of the picture flashes more than 3 times in a second (limit 25%){f", at {t:.1f} s" if w > .25 else ""}')
    return d

def grain(f, w, h, fps, dur):
    """noise in the calmest parts of four frames, and whether it changes from frame to frame"""
    amp, corr = [], []
    for k in (.2, .4, .6, .8):
        n = 1 + max(1, round(fps / 12)); b = raw_at(f, k * dur, n, w, h)
        if len(b) < n: continue
        H = [v[1:-1, 1:-1] - (v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:]) / 4 for v in (b[0], b[-1])]; c = 32; Y, X = H[0].shape[0] // c, H[0].shape[1] // c
        T = [v[:Y * c, :X * c].reshape(Y, c, X, c).swapaxes(1, 2).reshape(-1, c * c) for v in H]; M = b[0][1:-1, 1:-1][:Y * c, :X * c].reshape(Y, c, X, c).swapaxes(1, 2).reshape(-1, c * c).mean(1)
        s = T[0].std(1); ok = np.where((M > 50) & (M < 205))[0]
        if len(ok) < 8: continue
        q = ok[np.argsort(s[ok])[:max(4, len(ok) // 10)]]; amp.append(np.median(s[q])); a, z = T[0][q], T[1][q]
        if amp[-1] > .4: corr.append(np.median([(np.corrcoef(p, r)[0, 1] if p.std() > 0 and r.std() > 0 else 1) for p, r in zip(a, z)]))
    if not amp: return say('LOOK', 'grain could not be measured: hardly any midtones')
    g = float(np.median(amp)); st = float(np.median(corr)) if corr else 0
    if g < .25: say('LOOK', f'no grain ({g:.1f}). Smooth gradients may show bands: use --grain 1 or more')
    elif g > 6: say('LOOK', f'grain is heavy ({g:.1f}). It will turn to mush when a phone app compresses it')
    else: say('PASS', f'grain level {g:.1f}')
    if st > .5: say('LOOK', f'the grain stands still ({st:.0%} the same two ticks later): it looks like a dirty window. Fine if it is paper or paint on a still surface.')

def raw_at(f, t, n, w, h):
    b = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{t:.3f}', '-i', str(f), '-frames:v', str(n), '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(b[:len(b) // (w * h) * w * h], 'u1').reshape(-1, h, w).astype(np.float32)

def sound(f, dur):
    e = subprocess.run(['ffmpeg', '-nostdin', '-i', str(f), '-af', 'loudnorm=print_format=json', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr; j = json.loads(e[e.rindex('{'):e.rindex('}') + 1]); I, tp = float(j['input_i']), float(j['input_tp'])
    say('PASS' if -16.5 <= I <= -12.5 else 'LOOK', f'loudness {I:.1f} LUFS (phones and web: about -14)'); say('PASS' if tp <= -.9 else 'FAIL', f'true peak {tp:.1f} dB (limit -1)')
    x = np.frombuffer(raw(f, '-vn', '-ac', '1', '-ar', '48000', '-f', 'f32le'), 'f4'); k = 4800; r = np.array([np.sqrt((x[i:i + k] ** 2).mean()) for i in range(0, len(x) - k, k)]); q = r < 10 ** (-70 / 20)
    say('LOOK' if q[3:-3].any() else 'PASS', f'dead silence at {when(np.where(q)[0], 10)} s: put a quiet room under it' if q[3:-3].any() else 'no holes in the sound')
    e = np.abs(x[-240:]).max() if len(x) else 0; s = np.abs(x[:48]).max() if len(x) else 0; say('LOOK' if max(e, s) > .03 else 'PASS', 'the sound starts or ends abruptly: fade it' if max(e, s) > .03 else 'clean start and end')
    if abs(len(x) / 48000 - dur) > .15: say('LOOK', f'sound is {len(x) / 48000:.2f} s, picture {dur:.2f} s')

def fingerprint(f, x, d):
    """colours, layout over time and rhythm, small enough to store"""
    q = np.clip((x * 5.999).astype(int), 0, 5); h = np.bincount((q[..., 0] * 36 + q[..., 1] * 6 + q[..., 2]).ravel(), minlength=216) / q[..., 0].size
    L = luma(x); T = np.stack([L[int(k * (len(L) - 1) / 7)].reshape(8, 6, 8, 6).mean((1, 3)) for k in range(8)]); R = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(d)), np.convolve(d, np.ones(9) / 9, 'same'))
    return {'name': Path(f).name, 'color': np.round(h, 4).tolist(), 'layout': np.round(T, 3).tolist(), 'rhythm': np.round(R, 2).tolist()}
def alike(a, b):
    c = lambda p, q: float(np.nan_to_num(np.corrcoef(np.ravel(p), np.ravel(q))[0, 1])); s = np.sqrt(np.array(a['color']) * np.array(b['color'])).sum()
    lay = np.mean([c(p, q) for p, q in zip(np.array(a['layout']), np.array(b['layout']))]); return s, max(0, lay), max(0, c(a['rhythm'], b['rhythm']))
def compare(me, other):
    s, l, r = alike(me, other); t = .4 * s + .4 * l + .2 * r
    say('LOOK' if t > .72 else 'PASS', f"{'too much like' if t > .72 else 'different from'} {other['name']}: {t:.0%} alike (colour {s:.0%}, layout {l:.0%}, rhythm {r:.0%})"
        + (f". Change the {('colours', 'framing', 'timing')[int(np.argmax([s, l, r]))]} first" if t > .72 else ''))

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('film'); p.add_argument('--against', nargs='+', default=[]); p.add_argument('--remember', action='store_true'); p.add_argument('--cuts', default='', help='planned cuts in seconds, 2.9,4.07: they are not reported'); p.add_argument('--steps', type=float, default=0, help='the scene moves on this many steps a second'); a = p.parse_args()
    w, h, fps, dur, au = info(a.film); print(f'{a.film}: {w}x{h}, {fps:g} fps, {dur:.2f} s'); x = small(a.film); d = picture(x, fps, dur, a.steps, [float(c) for c in a.cuts.split(',') if c]); grain(a.film, w, h, fps, dur)
    sound(a.film, dur) if au else say('LOOK', 'no sound')
    me = fingerprint(a.film, x, d)
    for o in a.against: y = small(o); compare(me, fingerprint(o, y, np.abs(np.diff(y, axis=0)).reshape(len(y) - 1, -1).mean(1) * 255))
    if a.remember:
        H = json.loads(HIST.read_text()) if HIST.exists() else {'directions': [], 'films': []}
        for o in H['films']:
            if o['name'] != me['name']: compare(me, o)
        H['films'] = [me] + [o for o in H['films'] if o['name'] != me['name']][:39]; HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps(H)); print(f'remembered in {HIST}')
    sys.exit(1 if BAD else 0)

if __name__ == '__main__': main()
