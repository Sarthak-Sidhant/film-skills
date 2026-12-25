#!/usr/bin/env python3
"""217 themes: a place, six colours, how to build it, and an idea. Pick one, or be surprised.

  themes.py                         three you have not used
  themes.py 42                      everything about one
  themes.py --family pixel          list a family          (--families shows them all)
  themes.py --find rain             search names, builds and ideas
  themes.py --keep 42               used it: it will not come up again, and its family rests

A theme is a start. Keep its rules, change its story: the idea in the file is public, so everybody else has it too. Python 3 only."""
import argparse, json, os, random, sys
from pathlib import Path
FILE = Path(__file__).resolve().parent.parent / 'assets/themes.txt'
HIST = Path(os.environ['FILM_HISTORY'] + '.themes') if os.environ.get('FILM_HISTORY') else Path('~/.film-skills/themes.json').expanduser()
def load():
    out, fam = [], ''
    for l in FILE.read_text(encoding='utf-8').splitlines():
        if l.startswith('## '): fam = l[3:].split('|')[0].strip(); continue
        p = [x.strip() for x in l.split('|')]
        if len(p) == 6 and p[0].isdigit(): out.append(dict(n=int(p[0]), name=p[1], family=fam, options=p[2], colours=p[3], build=p[4], idea=p[5]))
    return out
def used(): return json.loads(HIST.read_text()) if HIST.exists() else []
def fresh(T, count, R=random):
    """themes nobody used yet, each from a different family, families of the last three reels left out"""
    U = used(); byn = {t['n']: t for t in T}; rest = {byn[n]['family'] for n in U[:3] if n in byn}; P = [t for t in T if t['n'] not in U] or T; pick = []
    for strict in (True, False):
        for t in R.sample(P, len(P)):
            if len(pick) == count: return pick
            if t in pick or t['family'] in {p['family'] for p in pick} or (strict and t['family'] in rest): continue
            pick.append(t)
    return pick
def show(t): print(f"\n{t['n']}  {t['name']}   ({t['family']})\n  build  {t['build']}\n  idea   {t['idea']}\n  use    await P.theme({t['n']})     {t['options']}\n  colour " + ' '.join('#' + c for c in t['colours'].split()))
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('number', nargs='?', type=int); p.add_argument('--family'); p.add_argument('--families', action='store_true'); p.add_argument('--find'); p.add_argument('--keep', type=int); p.add_argument('--count', type=int, default=3); a = p.parse_args(); T = load()
    if a.keep is not None:
        if not any(t['n'] == a.keep for t in T): sys.exit(f'there is no theme {a.keep}')
        HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps([a.keep] + [n for n in used() if n != a.keep])); return print(f'theme {a.keep} remembered in {HIST}')
    if a.families:
        for f in dict.fromkeys(t['family'] for t in T): print(f"{sum(t['family'] == f for t in T):4}  {f}")
        return
    if a.number is not None or a.find:
        hit = [t for t in T if (t['n'] == a.number if a.number is not None else a.find.lower() in ' '.join([t['name'], t['build'], t['idea']]).lower())]
        if not hit: sys.exit('nothing found')
        for t in hit: show(t)
        return
    if a.family:
        hit = [t for t in T if a.family.lower() in t['family'].lower()]
        if not hit: sys.exit('no such family. See --families')
        for t in hit: print(f"{t['n']:4}  {t['name']}: {t['idea']}")
        return
    for t in fresh(T, a.count): show(t)
if __name__ == '__main__': main()
