#!/usr/bin/env python3
"""Render a page that exposes window.studio (see stage.html) to a finished MP4, with real motion blur and film grain.

  film.py index.html --out film.mp4 --audio sound.wav                        final
  film.py index.html --out draft.mp4 --scale 0.5 --blur 2 --grain 0          fast draft
  film.py index.html --time                                                  time it first, renders nothing

--blur N      average N moments per frame, in linear light (8 is good, 16 for very fast things, 1 = off)
--shutter D   how much of the frame time the shutter is open, in degrees (180 looks like film, 90 crisper, 0 = no blur)
--grain G     strength in 8-bit steps, midtones (0 off, 1 flat design, 2 to 3 film, over 4 is a statement)
--jobs J      browsers side by side

Grain is added after the blur, because averaging would wipe it out. It is new 24 times a second, strongest in the
midtones, nearly gone in black and white, and always the same for the same --seed. It also hides colour banding.
Needs numpy, Pillow, playwright, Chrome or Chromium, ffmpeg, and shoot.py next to this file."""
import argparse, base64, io, math, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shoot
try:
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
except ImportError as e: sys.exit(f'This Python has no {e.name}. Use one that has numpy, Pillow and playwright, or ask the user before installing them.')

LIN = np.where(np.arange(256) / 255 <= .04045, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + .055) / 1.055) ** 2.4).astype(np.float32)

class Grain:
    def __init__(s, w, h, seed, size):
        R = np.random.default_rng(seed); s.w, s.h, s.seed = w, h, seed; s.F = []
        for _ in range(4):
            x = R.normal(size=(h + 64, w + 64)).astype(np.float32)
            if size > 1:
                k = np.exp(-.5 * (np.arange(-3, 4) / (size * .45)) ** 2).astype(np.float32); k /= k.sum()
                x = sum(np.roll(x, i - 3, 0) * v for i, v in enumerate(k)); x = sum(np.roll(x, i - 3, 1) * v for i, v in enumerate(k))
            s.F.append(x / x.std())
    def add(s, img, amount, tick, frame):            # img: 0..255 sRGB float, h w 3
        L = img @ np.array([.2126, .7152, .0722], np.float32) / 255
        if amount > 0:
            R = np.random.default_rng((s.seed, tick)); f = s.F[R.integers(4)]; y, x = R.integers(64, size=2)
            g = f[y:y + s.h, x:x + s.w]
            if R.random() < .5: g = g[:, ::-1]
            if R.random() < .5: g = g[::-1]
            img = img + (g * amount * (.18 + .82 * np.sqrt(np.clip(4 * L * (1 - L), 0, 1))))[..., None]
        d = np.random.default_rng((s.seed, 7, frame)); return img + (d.random(L.shape, np.float32) + d.random(L.shape, np.float32) - 1)[..., None] * .5

def grab(cdp, size):
    im = Image.open(io.BytesIO(base64.b64decode(cdp.send('Page.captureScreenshot', {'format': 'png', 'optimizeForSpeed': True})['data']))).convert('RGB')
    return np.asarray(im if im.size == size else im.resize(size, Image.BOX if im.size[0] >= size[0] else Image.BICUBIC))

def url_of(page, root=None):
    f = Path(page).resolve(); root = Path(root).resolve() if root else f.parent
    if not f.is_file(): sys.exit(f'no such page: {f}')
    if root not in f.parents: sys.exit(f'--root {root} does not contain the page')
    return shoot.serve(root) + '/' + quote(f.relative_to(root).as_posix()) + '?shoot=1'

def moments(f, fps, n, shutter):
    if n < 2 or shutter <= 0: return [f / fps]
    w = shutter / 360 / fps; return [max(0, f / fps + ((k + .5) / n - .5) * w) for k in range(n)]

def part(s, a, lo, hi, out):
    size = tuple(round(s.studio[k] * a.scale) for k in ('width', 'height')); cdp = s.page.context.new_cdp_session(s.page); G = ff = None; t0 = last = time.time()
    for f in range(lo, hi):
        M = moments(f, s.fps, a.blur, a.shutter); acc = 0
        for t in M:
            s.page.evaluate('v => { globalThis.__late = v }', t - f / s.fps); s.seek(t); first = grab(cdp, size)   # kit.js still() reads this
            if len(M) > 1: acc = acc + LIN[first]
        if len(M) > 1:
            v = acc / len(M); img = 255 * np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055).astype(np.float32)
        else: img = first.astype(np.float32)
        if ff is None:
            h, w = img.shape[:2]; G = Grain(w, h, a.seed, a.grain_size * h / 1920 if h > w else a.grain_size * h / 1080)
            ff = subprocess.Popen(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(s.fps), '-i', '-',
                                   '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', str(out)], stdin=subprocess.PIPE)
        ff.stdin.write(np.clip(G.add(img, a.grain, int(f / s.fps * 24 + 1e-6), f) + .5, 0, 255).astype(np.uint8).tobytes())
        if lo == 0 and time.time() - last > 15:
            last = time.time(); n = f - lo + 1; print(f'  {n}/{hi - lo} in this part, about {(hi - lo - n) * (last - t0) / n:.0f} s left', flush=True)
    ff.stdin.close()
    if ff.wait(): sys.exit('ffmpeg could not write the frames')

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('page'); p.add_argument('--out', type=Path, default=Path('film.mp4')); p.add_argument('--audio'); p.add_argument('--time', action='store_true')
    p.add_argument('--blur', type=int, default=8); p.add_argument('--shutter', type=float, default=180); p.add_argument('--grain', type=float, default=2)
    p.add_argument('--grain-size', type=float, default=1.5, help='pixels in a full-size frame; under 1.3 the video codec eats it'); p.add_argument('--seed', type=int, default=1)
    p.add_argument('--jobs', type=int, default=3); p.add_argument('--scale', type=float, default=1); p.add_argument('--fps', type=float); p.add_argument('--crf', type=int, default=16)
    p.add_argument('--software', action='store_true'); p.add_argument('--channel'); p.add_argument('--headed', action='store_true'); p.add_argument('--timeout', type=int, default=300)
    p.add_argument('--root', help='folder to serve, if the page loads files from above its own folder'); p.add_argument('--part', help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.audio and not Path(a.audio).is_file(): sys.exit(f'no such sound file: {a.audio}')
    with sync_playwright() as pw:
        s = shoot.Shooter(pw, a, url_of(a.page, a.root))
        if a.part:
            lo, hi, out = a.part.split(':', 2); part(s, a, int(lo), int(hi), out); s.report(); sys.exit(1 if shoot.FAILS else 0)
        n, fps = s.n, s.fps; cdp = s.page.context.new_cdp_session(s.page); size = (s.studio['width'], s.studio['height']); s.seek(0); grab(cdp, size); t0 = time.time()
        for i in range(6): s.seek(i * s.dur / 7); grab(cdp, size)
        per = (time.time() - t0) / 6 + .02; s.report(); s.browser.close()
    est = per * n * (a.blur if a.shutter else 1) / min(a.jobs, 2.2)
    print(f'{n} frames x {a.blur} moments, {per:.2f} s each: roughly {est / 60:.1f} min', flush=True)
    if shoot.FAILS: sys.exit(1)
    if a.time: return
    a.out.parent.mkdir(parents=True, exist_ok=True); J = max(1, min(a.jobs, n // 10)); cut = [round(i * n / J) for i in range(J + 1)]; t0 = time.time()
    with tempfile.TemporaryDirectory(dir=a.out.parent, prefix='.parts-') as tmp:
        P = [f'{tmp}/{i}.mkv' for i in range(J)]; skip = {'--out', '--audio', '--jobs'}; av = sys.argv[1:]; keep = []; i = 0
        while i < len(av):
            if av[i] in skip: i += 2; continue
            keep.append(av[i]); i += 1
        run = [subprocess.Popen([sys.executable, __file__, *keep, '--part', f'{cut[i]}:{cut[i + 1]}:{P[i]}']) for i in range(J)]
        if any([r.wait() for r in run]): sys.exit('a part failed, nothing was written')
        Path(tmp, 'list').write_text(''.join(f"file '{Path(x).resolve()}'\n" for x in P))
        au = ['-i', a.audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000'] if a.audio else []
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list', *au, '-t', f'{n / fps:.6f}',
                        '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf),
                        '-tune', 'grain' if a.grain >= 1.5 else 'animation', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                        '-movflags', '+faststart', str(a.out)], check=True)
    print(f'{a.out}  {n / fps:.2f} s, {a.out.stat().st_size / 1e6:.1f} MB, took {time.time() - t0:.0f} s')

if __name__ == '__main__': main()
