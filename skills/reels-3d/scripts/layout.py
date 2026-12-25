#!/usr/bin/env python3
"""Can people read it? Looks at captions and labels through the whole reel, on the page itself.

  layout.py index.html                    needs shoot.py next to this file, and world.js overlay() in the page
  layout.py index.html --step 0.1 --root ..

Finds text that is cut off, under the app's buttons, on top of other text, on top of something marked with keep(), too small,
or gone before it can be read. The page must offer studio.boxes() with what overlay() wrote down."""
import argparse, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent)); import shoot, film

def over(a, b): return max(0, min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x'])) * max(0, min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']))

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('page'); p.add_argument('--step', type=float, default=.1); p.add_argument('--root'); p.add_argument('--scale', type=float, default=.25)
    p.add_argument('--fps', type=float); p.add_argument('--software', action='store_true'); p.add_argument('--channel'); p.add_argument('--headed', action='store_true'); p.add_argument('--timeout', type=int, default=300); a = p.parse_args(); found = {}
    def note(kind, what, t): found.setdefault((kind, what), []).append(t)
    with sync_playwright() as pw:
        s = shoot.Shooter(pw, a, film.url_of(a.page, a.root)); W, H = s.studio['width'], s.studio['height']; k = W / 1080; seen = {}; n = int(s.dur / a.step)
        if not s.page.evaluate('typeof studio.boxes === "function"'): sys.exit('the page has no studio.boxes(). Add  boxes: () => over.boxes')
        tall = H > W * 1.5
        for i in range(n):
            t = round(i * a.step, 3); B = s.page.evaluate('async t => { await studio.seek(t); return studio.boxes().map(b => ({...b})); }', t); text = [b for b in B if b['kind'] != 'keep']
            for b in text:
                q = f'{b["kind"]} "{b["text"]}"'; seen.setdefault(q, [t, t, len(b['text'].split())])[1] = t; x0, y0, x1, y1 = b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h']
                if x0 < 0 or y0 < 0 or x1 > W or y1 > H: note('FAIL', q + ' is cut off by the edge', t)
                elif x0 < 48 * k or x1 > W - 48 * k: note('LOOK', q + ' is very close to the side', t)
                if tall and y0 < H * .10: note('FAIL', q + ' is under the top bar of the app (upper 10%)', t)
                if tall and y1 > H * .80: note('FAIL', q + ' is under the post text of the app (lower 20%)', t)
                if tall and y1 > H * .52 and x1 > W * .86: note('LOOK', q + ' is under the buttons on the right', t)
                if b['size'] < 34 * k: note('FAIL', q + f' is too small ({b["size"] / k:.0f}, at least 34 at 1080 wide)', t)
            for i1, b in enumerate(text):
                for c in text[i1 + 1:]:
                    if over(b, c) > .02 * min(b['w'] * b['h'], c['w'] * c['h']): note('FAIL', f'"{b["text"]}" and "{c["text"]}" overlap', t)
                for c in B:
                    if c['kind'] == 'keep' and over(b, c) > .08 * c['w'] * c['h']: note('FAIL', f'"{b["text"]}" covers {c["text"]}', t)
        s.report(); s.browser.close()
    for q, (a0, a1, w) in seen.items():
        need = (.5 if q.startswith('label') else .25) + .2 * w
        if a1 - a0 + a.step < need: found[('LOOK', f'{q} is on screen for {a1 - a0 + a.step:.1f} s, reading takes about {need:.1f}')] = [a0]
    for (kind, what), T in sorted(found.items()): print(f'{kind}  {T[0]:6.2f} s  {what}' + (f'  ({len(T)} moments)' if len(T) > 1 else ''))
    if not found: print(f'PASS  {len(seen)} captions and labels are inside the safe area, apart from each other, large and long enough')
    sys.exit(1 if any(k == 'FAIL' for k, _ in found) or shoot.FAILS else 0)
if __name__ == '__main__': main()
