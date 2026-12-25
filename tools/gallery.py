#!/usr/bin/env python3
"""Draw a small swatch of every theme into docs/themes/ and write THEMES.md.   python3 tools/gallery.py [first last]   (--text: only the list)
Needs numpy, Pillow, playwright and Chrome."""
import base64, functools, http.server, io, json, subprocess, sys, tempfile, threading
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'skills/reels-3d/scripts')); sys.dont_write_bytecode = True; import themes
TW, TH, COLS = 297, 528, 5
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def part(ns, out):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(R))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = None
        for ch in ('chrome', 'chromium', None):
            try: b = pw.chromium.launch(args=['--use-angle=metal', '--ignore-gpu-blocklist'] if sys.platform == 'darwin' else [], **({'channel': ch} if ch else {})); break
            except Exception as e: why = str(e)
        if not b: sys.exit(why[:300])
        p = b.new_page(); log = []; p.on('console', lambda m: m.type == 'error' and log.append(m.text)); p.on('pageerror', lambda e: log.append(str(e)))
        p.goto(f'http://127.0.0.1:{s.server_port}/tools/gallery.html'); p.wait_for_function('window.ready === true')
        for n in ns:
            log.clear()
            try: r = p.evaluate('n => swatch(n)', n)
            except Exception as e: print(f'FAIL {n}: {str(e)[:200]}'); continue
            im = Image.open(io.BytesIO(base64.b64decode(r['u'].split(',')[1]))).convert('RGB'); im.save(out / f'{n}.png'); g = im.convert('L'); sd = ImageStat.Stat(g).stddev[0]; ed = ImageStat.Stat(g.resize((108, 192)).filter(ImageFilter.FIND_EDGES).crop((3, 3, 105, 189))).mean[0]; dark = ImageStat.Stat(g).mean[0]
            if log or r['e'] or sd < 5 or ed < 3 or dark < 20: print(f"FAIL {n} {r['name']}: contrast {sd:.0f}, edges {ed:.1f}, brightness {dark:.0f} {r['e'] or ''} {log[0][:300] if log else ''}")
        b.close()
def main():
    T = themes.load()
    if len(sys.argv) > 2 and sys.argv[1] == '--part': return part(json.loads(sys.argv[2]), Path(sys.argv[3]))
    text = '--text' in sys.argv; only = [t for t in T if len(sys.argv) < 3 or int(sys.argv[1]) <= t['n'] <= int(sys.argv[2])]; tmp = Path(tempfile.mkdtemp()); ns = [t['n'] for t in only]
    P = [] if text else [subprocess.Popen([sys.executable, __file__, '--part', json.dumps(ns[i::3]), str(tmp)]) for i in range(3)]; 
    if any([q.wait() for q in P]): sys.exit('stopped: a browser part failed')
    (R / 'docs/themes').mkdir(parents=True, exist_ok=True)
    try: F = ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc', 16)
    except OSError: F = ImageFont.load_default()
    md = ['# 217 themes', '', 'Each has a place, six colours, a rule for how to build it and an idea to start from. The pictures are quick automatic swatches that show colour, light and', 'material with a few standard shapes. They are not designs: a real reel is built from the text, with its own drawings. No theme has been turned into a finished reel yet.', '', f"{sum('flat=' in t['options'] for t in T)} are flat drawings with no 3D at all. The rest are small 3D worlds or seen from above at a slant.", '', 'Pick one: `python3 skills/reels-3d/scripts/themes.py`. In a page: `const T = await P.theme(42)`.', '']
    for f in dict.fromkeys(t['family'] for t in only):
        L = [t for t in only if t['family'] == f]; rows = -(-len(L) // COLS); sh = Image.new('RGB', (COLS * (TW + 8) + 8, rows * (TH + 34) + 8), '#1b1a1f'); d = ImageDraw.Draw(sh); slug = ''.join(ch if ch.isalnum() else '-' for ch in f.lower().split(':')[0].split(' and ')[0].replace('2.5d', '2-5d')).replace('plans--maps', 'plans').strip('-')
        for i, t in enumerate(L):
            x, y = 8 + (i % COLS) * (TW + 8), 8 + (i // COLS) * (TH + 34); q = tmp / f"{t['n']}.png"
            if q.exists(): sh.paste(Image.open(q).resize((TW, TH), Image.LANCZOS), (x, y))
            name = f"{t['n']} {t['name']}"
            while d.textlength(name, F) > TW: name = name[:-2]
            d.text((x, y + TH + 6), name, '#d8d4cc', F)
        if not text: sh.save(R / f'docs/themes/{slug}.webp', quality=80, method=5)
        md += [f'## {f} ({len(L)})', '', f'![{f}](docs/themes/{slug}.webp)', '', '| | Theme | How it is built | Idea |', '|---|---|---|---|'] + [f"| {t['n']} | **{t['name']}** | {t['build']} | {t['idea']} |" for t in L] + ['']
    if len(only) == len(T) and not text:      # the picture for the README: twelve very different ones
        pick = [97, 131, 45, 54, 178, 172, 148, 15, 129, 141, 119, 42]; b = Image.new('RGB', (6 * 212 + 12, 2 * 368 + 12), '#1b1a1f')
        for i, n in enumerate(pick): b.paste(Image.open(tmp / f'{n}.png').resize((200, 356), Image.LANCZOS), (12 + (i % 6) * 212, 12 + (i // 6) * 368))
        b.save(R / 'docs/themes-banner.webp', quality=84, method=5)
    if len(only) == len(T): (R / 'THEMES.md').write_text('\n'.join(md))
    print(f'{len(only)} themes, sheets in docs/themes')
if __name__ == '__main__': main()
