#!/usr/bin/env python3
"""Cut clips to a finished voice: shot starts from the words, captions, matched colour, one shared grain.

  cut.py plan.json --out picture.mp4            (plan format: SKILL.md, section 5)
  cut.py plan.json --list                       only show the timing and what is missing

Picture only. Add the sound with mix.py and ffmpeg. Needs numpy, Pillow and ffmpeg."""
import argparse, difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
norm = lambda w: re.sub(r'[^\w]', '', w.lower())

def place(shots, words, tail, fps):
    """first and last spoken word of every line, in order"""
    said = [norm(w[0]) for w in words]; lines = [[x for x in map(norm, s['line'].split()) if x] for s in shots]; flat = [(i, w) for i, l in enumerate(lines) for w in l]
    at = {}
    for a, b, n in difflib.SequenceMatcher(None, [w for _, w in flat], said, autojunk=False).get_matching_blocks():
        for k in range(n): at.setdefault(flat[a + k][0], []).append(b + k)
    for i, s in enumerate(shots):
        if len(at.get(i, [])) < max(1, len(lines[i]) * .4): sys.exit(f'shot {i + 1}: the voice does not say "{s["line"]}". Copy the line from the script.')
    start = [0.] + [round(max(0, words[min(at[i])][1] - .1) * fps) / fps for i in range(1, len(shots))]; end = start[1:] + [round((words[-1][2] + tail) * fps) / fps]
    for i in range(len(shots)):
        if end[i] - start[i] < .2: sys.exit(f'shot {i + 1} would be shorter than 0.2 s. Check the order of the lines.')
    return start, end

def length(f):
    if not Path(f).is_file(): return None
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout or 0)

def frames(f, start, need, have, W, H, fps):   # stops ffmpeg after the frames we need
    slow = min(1.3, max(1, need / max(.1, have - start)))
    vf = f'setpts={slow:.5f}*(PTS-STARTPTS),fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},format=rgb24'
    p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(start), '-i', str(f), '-vf', vf, '-frames:v', str(round(need * fps)), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE); n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, 'u1').reshape(H, W, 3)
    p.stdout.close(); p.wait()

def tone(f, start):
    b = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(start), '-i', str(f), '-vf', 'fps=2,scale=32:32', '-frames:v', '6', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(b, 'u1').reshape(-1, 3).astype(float).mean(0) if b else np.array([128.] * 3)

def groups(words, n):
    G, g = [], []
    for i, w in enumerate(words):
        g.append(w); last = i + 1 == len(words)
        if last or len(g) >= n or w[0][-1] in '.,?!;:' or words[i + 1][1] - w[2] > .35: G.append(g); g = []
    return G

def caption(g, now, c, font, W, H):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); T = [w[0] for w in g]; sp = d.textlength(' ', font); L, line, x = [], [], 0
    for i, t in enumerate(T):
        w = d.textlength(t, font)
        if line and x + w > W * .84: L.append((line, x - sp)); line, x = [], 0
        line.append((i, t, x)); x += w + sp
    L.append((line, x - sp)); h = c['size'] * 1.22; y = H * c['y'] - h * len(L) / 2
    for line, w in L:
        for i, t, x in line: d.text(((W - w) / 2 + x, y), t, font=font, fill=c['now'] if i == now else c['color'], stroke_width=max(2, c['size'] // 13), stroke_fill=c['edge'])
        y += h
    a = np.asarray(im).astype(np.float32); box = im.getbbox(); return (a[box[1]:box[3], box[0]:box[2]], box) if box else None

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('plan', type=Path); p.add_argument('--out', default='picture.mp4'); p.add_argument('--list', action='store_true')
    p.add_argument('--grain', type=float, default=2.2); p.add_argument('--match', type=float, default=.35, help='how far to pull clips toward a common colour, 0 to 1'); p.add_argument('--seed', type=int, default=1); a = p.parse_args()
    P = json.loads(a.plan.read_text()); base = a.plan.resolve().parent; W, H = P.get('size', [1080, 1920]); fps = P.get('fps', 30); words = json.loads((base / P['words']).read_text()); S = P['shots']; start, end = place(S, words, P.get('tail', 1.2), fps); bad = False
    for i, s in enumerate(S):
        s['f'] = base / s['clip']; s['have'] = length(s['f']); need = end[i] - start[i]; left = (s['have'] or 0) - s.get('from', 0)
        note = 'MISSING' if s['have'] is None else f'TOO SHORT by {need - left * 1.3:.1f} s: make it longer or split the line' if left * 1.3 < need - .04 else f'slowed to {left / need:.0%}' if left < need - .04 else ''
        bad |= note.isupper() or note.startswith('TOO'); print(f'{i + 1:>2}  {start[i]:6.2f} to {end[i]:6.2f}  ({need:.2f} s)  {s["clip"]}  {note}')
    if a.list or bad: sys.exit(1 if bad else 0)
    c = P.get('captions'); G = groups(words, c.get('words', 3)) if c else []
    if c:
        c = {'size': 74, 'y': .72, 'color': '#ffffff', 'now': '#ffd34d', 'edge': '#101014', **c}
        try: font = ImageFont.truetype(c['font'], c['size']) if c.get('font') else ImageFont.load_default(c['size'])
        except OSError: sys.exit(f'cannot open the font {c["font"]}')
    tones = [tone(s['f'], s.get('from', 0)) for s in S]; aim = np.mean(tones, 0); R = np.random.default_rng(a.seed); noise = [R.normal(size=(H + 64, W + 64)).astype(np.float32) for _ in range(4)]
    for i, n in enumerate(noise): n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1) + np.roll(n, (1, 1), (0, 1))); noise[i] = n / n.std()
    ff = subprocess.Popen(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE); f = 0; cache = {}
    for i, s in enumerate(S):
        gain = np.clip((aim + 12) / (tones[i] + 12), .7, 1.4) ** (s.get('match', a.match)); n = round(end[i] * fps) - f; it = frames(s['f'], s.get('from', 0), end[i] - start[i], s['have'], W, H, fps); x = None
        for _ in range(n):
            x = next(it, x)
            if x is None: sys.exit(f'{s["clip"]} has no picture at {s.get("from", 0)} s')
            t = f / fps; y = x.astype(np.float32) * gain.astype(np.float32); r = np.random.default_rng((a.seed, int(t * 24 + 1e-6))); u, v = r.integers(64, size=2); L = y.mean(2) / 255
            y += (noise[r.integers(4)][u:u + H, v:v + W] * a.grain * (.18 + .82 * np.sqrt(np.clip(4 * L * (1 - L), 0, 1))))[..., None]
            for j, g in enumerate(G):
                stop = min(g[-1][2] + .4, G[j + 1][0][1] - .04 if j + 1 < len(G) else 1e9)
                if g[0][1] - .04 <= t < stop:
                    now = max([k for k, w in enumerate(g) if t >= w[1] - .03] or [0]); key = (j, now)
                    if key not in cache: cache = {key: caption(g, now, c, font, W, H)}
                    m, b = cache[key]; q = y[b[1]:b[3], b[0]:b[2]]; al = m[..., 3:] / 255; q *= 1 - al; q += m[..., :3] * al; break
            ff.stdin.write(np.clip(y + .5, 0, 255).astype('u1').tobytes()); f += 1
        it.close()
    ff.stdin.close(); ff.wait(); print(f'{a.out}: {f / fps:.2f} s, {len(S)} shots' + (', captions' if c else ''))
if __name__ == '__main__': main()
