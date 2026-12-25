#!/usr/bin/env python3
"""Deal a hand of odd cards for a reel, so it does not become the obvious one.

  deal.py                                 three hands, nothing saved
  deal.py --kind gag --family pixel       fix what you already know
  deal.py --about "pressure cookers"      put a subject in it
  deal.py --keep 4182                     take that hand from the last deal: its cards rest for a while

History: ~/.film-skills/reels.json, or $FILM_HISTORY + ".reels". A hand is a push, not an order. Throw out one card at most. Python 3 only."""
import argparse, json, os, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import themes
HIST = Path(os.environ['FILM_HISTORY'] + '.reels') if os.environ.get('FILM_HISTORY') else Path('~/.film-skills/reels.json').expanduser()
CARDS = {
 'kind': ['gag', 'gag', 'gag', 'tiny story', 'tiny story', 'explainer', 'loop you can stare at', 'pretend game', 'pretend nature film', 'one long camera move'],
 'place': ['hill road', 'roof with water tanks', 'night train corridor', 'barber shop', 'government office at 4:55 pm', 'wedding tent, back entrance', 'cricket pitch on a slope', 'ration shop queue',
           'lift that is slightly too small', 'fish market at 5 am', 'school corridor during class', 'petrol pump at noon', 'terrace on kite day', 'one shelf of a fridge', 'inside a tiffin box', 'under a ceiling fan',
           'cable-tangled street corner', 'temple shoe stand', 'mango orchard', 'river ferry', 'hostel laundry line', 'tea stall at night', 'bank locker room', 'puddle after rain', 'moon, but with a queue'],
 'who': ['a goat who is never wrong', 'an uncle with a plan', 'a crow', 'a very small bulldozer', 'two pigeons and one wire', 'a bored security guard', 'a ceiling lizard', 'a grandmother who has seen worse', 'a stray dog on duty',
         'an autorickshaw', 'a loose tomato', 'a cat who works here', 'a kid with one shoe', 'a broom', 'somebody carrying a mattress', 'a pressure cooker', 'a buffalo in no hurry', 'a tailor', 'a robot built for one job', 'nobody: only things move'],
 'turn': ['it keeps going, far too far', 'the small one wins', 'everyone agrees, except one', 'the fix is worse', 'they were helping all along', 'the camera is part of it', 'it was a much bigger thing', 'the rule is followed exactly', 'nobody notices the huge thing',
          'the thing they feared wants a lift', 'it works, for the wrong reason', 'a chain, and the last link is the first', 'somebody else already did it, better', 'it goes perfectly and that is the problem'],
 'must': ['no words at all', 'no words at all', 'one shot, no cuts', 'a background character with their own tiny story', 'the hero never moves', 'something leaves the frame and comes back changed', 'only two colours until the turn', 'the joke is behind the hero', 'one sound is the punchline',
          'seen from 10 cm off the ground', 'a reaction shot held one second too long', 'a sign with one plain word on it', 'weather gets involved', 'the last frame makes the first one funnier'],
 'never': ['a person explaining', 'a slow push in', 'sunset colours', 'anything floating for no reason', 'a glowing particle', 'a moral at the end', 'a crowd cheering', 'text on screen', 'music', 'a centred hero on an empty background', 'night with neon', 'a close-up of an eye'],
}
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--about'); p.add_argument('--count', type=int, default=3); p.add_argument('--keep', type=int)
    p.add_argument('--family', help='theme family, see themes.py --families')
    for k in CARDS: p.add_argument('--' + k)
    a = p.parse_args(); S = json.loads(HIST.read_text()) if HIST.exists() else {'kept': [], 'last': []}; HIST.parent.mkdir(parents=True, exist_ok=True)
    if a.keep is not None:
        H = next((h for h in S['last'] if h['hand'] == a.keep), None)
        if not H: p.error(f'hand {a.keep} is not in the last deal')
        S['kept'] = [H] + S['kept'][:60]; HIST.write_text(json.dumps(S)); U = [H['theme']] + [n for n in themes.used() if n != H['theme']]; themes.HIST.write_text(json.dumps(U)); return print(f'remembered in {HIST}')
    first = random.SystemRandom().randrange(1000, 9000); dealt = []; T = themes.load(); T = [t for t in T if not a.family or a.family.lower() in t['family'].lower()] or p.error('no such family'); worlds = themes.fresh(T, a.count); worlds += random.sample([t for t in T if t not in worlds] or T, max(0, min(a.count, len(T)) - len(worlds)))
    for i in range(a.count):
        R = random.Random(first + i); H = {}
        for k, c in CARDS.items():
            rest = [h.get(k) for h in dealt + S['kept'][:max(1, len(set(c)) // 3)]]
            pick = [x for x in c if x not in rest] or c; H[k] = getattr(a, k) or R.choice(pick)
        H.update(hand=first + i, about=a.about, date=time.strftime('%Y-%m-%d')); dealt.append(H); print(f"\nhand {first + i}" + (f'   about {a.about}' if a.about else '')); w = worlds[i % len(worlds)]; H['theme'] = w['n']; [print(f'  {k:<6} {H[k]}') for k in CARDS]; print(f"  world  {w['n']} {w['name']}. {w['build']}")
    S['last'] = dealt; HIST.write_text(json.dumps(S)); print('\nThe world shows how it looks and is built. Place and hero may come from the cards or from the world.\nWrite one sentence for each hand: who wants what, what goes wrong, the last picture. Keep the one that made you smile.')
if __name__ == '__main__': main()
