#!/usr/bin/env python3
"""Draw a fresh direction for a film, so films from the same skill do not look alike.

  direction.py "why bread rises"                 one direction card + direction.json
  direction.py "why bread rises" --count 3       three to compare, nothing saved
  direction.py "..." --look "clay" --keep        fix what you already know, remember the result
  direction.py --used                            what earlier films used

It avoids what the last films used (history: ~/.film-skills/history.json, or $FILM_HISTORY).
The card is a start, not a law: change any line that fights the subject, and say why. Python 3 only."""
import argparse, json, math, os, random, sys, time
from pathlib import Path

HIST = Path(os.environ.get('FILM_HISTORY', '~/.film-skills/history.json')).expanduser()
AXES = {
 'look': ['cut paper', 'technical drawing', 'clay', 'one unbroken 3D shot', 'paper atlas map', 'broadcast studio', 'ink figures in a lit world',
          'see-through 3D model', 'miniature on a desk', 'flat shapes and big type', 'printed poster, two inks', 'shadow theatre', 'chalk and blackboard', 'stitched fabric'],
 'opening': ['the end result first, then how it got there', 'one object doing something wrong', 'a close-up you cannot name yet', 'a hand-sized action already half done',
             'a number that is visibly too big for the frame', 'the hero, perfectly still, while everything else moves', 'a question written on something real', 'a quiet place just before it changes'],
 'shape': ['before and after', 'a chain: each thing causes the next', 'zoom out: small thing, bigger, biggest', 'zoom in: big thing down to one detail', 'a day from morning to night',
           'build it piece by piece', 'take it apart', 'two paths side by side', 'there and back again', 'a wrong answer, then the right one'],
 'camera': ['one slow push in', 'one slow pull back that keeps revealing', 'sideways track past layers', 'locked off, only the world moves', 'top down, then tilts to level',
            'follows one object through the whole film', 'slow quarter orbit', 'rises from the ground to above', 'handheld, close, curious'],
 'light': ['low sun from the left', 'low sun from behind', 'one lamp in a dark room', 'overcast window from the right', 'hard noon light, short shadows', 'cool morning, warm lamp inside',
           'light from below or inside the hero', 'moving patch of sun', 'two-colour stage light'],
 'join': ['one shape turns into the next', 'something passes close to the lens', 'the camera travels, no joins', 'hard cuts on the beat', 'a sheet, door or curtain moves', 'match the movement across the cut', 'the light changes, the place stays'],
 'type': ['one heavy condensed face', 'a quiet book serif', 'wide grotesque, few words', 'typewriter or monospace', 'hand lettering', 'words printed on objects only', 'rounded, friendly, large', 'high-contrast serif, very large'],
 'music': ['felt piano, few notes', 'plucked strings, dry', 'soft marimba and shaker', 'warm analogue pulse', 'upright bass and brushes', 'music box', 'low strings, one chord', 'hand claps and wood', 'no music, only the place'],
 'end': ['holds on the hero, changed', 'back to the first frame, one thing different', 'the name lands on something real', 'everything leaves but one object', 'a last small joke', 'pulls back to show how small it was'],
}
SCHEMES = {'one colour and its opposite': [0, 180], 'neighbours': [0, 35, -30], 'three apart': [0, 120, 240], 'split': [0, 150, 210], 'one colour, one spark': [0, 8, 160]}

def oklch(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l, m, s = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3
    return [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s]
def color(L, C, h):
    while C > .002 and not all(-.0005 <= v <= 1.0005 for v in oklch(L, C, h)): C *= .96
    enc = lambda v: 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
    return '#' + ''.join('%02x' % round(255 * enc(min(1, max(0, v)))) for v in oklch(L, C, h))
def lum(x):
    f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(int(x[i:i + 2], 16) / 255) for i in (1, 3, 5)); return .2126 * r + .7152 * g + .0722 * b
def contrast(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True); return (a + .05) / (b + .05)

def palette(R, past):
    """ground, ink, two working colours and one accent. Ink on ground is at least 7:1, accent on ground at least 3:1."""
    for _ in range(400):
        h = R.uniform(0, 360); name = R.choice(list(SCHEMES)); H = [(h + d) % 360 for d in SCHEMES[name]]; dark = R.random() < .4; soft = R.uniform(.5, 1)
        g = (R.uniform(.16, .26), R.uniform(.02, .06)) if dark else (R.uniform(.88, .96), R.uniform(.01, .05))
        P = {'ground': color(*g, H[0]), 'ink': color(.95 if dark else .22, .02, H[0]), 'main': color(R.uniform(.5, .68), .15 * soft, H[0]),
             'second': color(R.uniform(.42, .8), .11 * soft, H[1]), 'accent': color(.74 if dark else R.uniform(.52, .6), .2, H[-1])}
        near = any(abs((h - p['hue'] + 180) % 360 - 180) < 40 and p['dark'] == dark for p in past)
        if not near and contrast(P['ink'], P['ground']) >= 7 and contrast(P['accent'], P['ground']) >= 3: break
    return dict(P, scheme=name, hue=round(h), dark=dark)

def draw(subject, fixed, seed, past):
    R = random.Random(f'{subject}|{seed}'); D = {'subject': subject, 'seed': seed}
    for k, opts in AXES.items():
        if fixed.get(k): D[k] = fixed[k]; continue
        used = [p.get(k) for p in past[:max(1, len(opts) // 2)]]; D[k] = R.choice([o for o in opts if o not in used] or opts)
    D['palette'] = palette(R, [p['palette'] for p in past[:4] if p.get('palette')])
    D['lens_mm'] = R.choice([24, 28, 35, 50, 65, 85, 100]); D['bpm'] = R.choice([68, 76, 84, 92, 100, 108, 116, 124])
    D['scene_steps_per_second'] = {'clay': 12, 'cut paper': 12, 'shadow theatre': 12, 'stitched fabric': 8, 'chalk and blackboard': 12}.get(D['look'], 0)
    D['grain'] = round(R.uniform(1.2, 1.8) if D['look'] in ('flat shapes and big type', 'technical drawing', 'broadcast studio') else R.uniform(1.8, 3.2), 1)
    return D

def card(D):
    P = D['palette']; L = [f"\n{D['subject']}   (seed {D['seed']})"]
    L += [f'  {k:<8} {D[k]}' for k in AXES]
    L.append(f"  {'colour':<8} {P['scheme']}: " + '  '.join(f'{k} {P[k]}' for k in ('ground', 'ink', 'main', 'second', 'accent')))
    L.append(f"  {'numbers':<8} {D['lens_mm']} mm, {D['bpm']} BPM, grain {D['grain']}" + (f", scene on {D['scene_steps_per_second']} steps a second" if D['scene_steps_per_second'] else ''))
    return '\n'.join(L)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('subject', nargs='?'); p.add_argument('--seed', type=int); p.add_argument('--count', type=int, default=1)
    p.add_argument('--out', type=Path, default=Path('direction.json')); p.add_argument('--keep', action='store_true', help='remember it, so later films avoid it')
    p.add_argument('--used', action='store_true'); p.add_argument('--fresh', action='store_true', help='ignore the history')
    for k, o in AXES.items(): p.add_argument('--' + k, help='for example: ' + '; '.join(o[:3]))
    a = p.parse_args(); past = [] if a.fresh or not HIST.exists() else json.loads(HIST.read_text())['directions']
    if a.used:
        for d in past: print(f"{d.get('date', '')}  {d['subject']}: {d['look']}, {d['shape']}, {d['camera']}")
        return print('No films remembered yet.') if not past else None
    if not a.subject: p.error('give the subject of the film')
    fixed = {k: getattr(a, k) for k in AXES}; seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10000); drawn = []
    for i in range(a.count):
        D = draw(a.subject, fixed, seed + i, drawn + past); drawn.insert(0, D); print(card(D))
    if a.count > 1: return print('\nPick one: run again with --seed N --keep')
    a.out.write_text(json.dumps(D, indent=1)); print(f'\nsaved {a.out}')
    if a.keep:
        HIST.parent.mkdir(parents=True, exist_ok=True); H = json.loads(HIST.read_text()) if HIST.exists() else {'directions': [], 'films': []}
        H['directions'].insert(0, dict(D, date=time.strftime('%Y-%m-%d'))); HIST.write_text(json.dumps(H)); print(f'remembered in {HIST}')

if __name__ == '__main__': main()
