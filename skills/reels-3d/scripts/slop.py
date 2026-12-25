#!/usr/bin/env python3
"""Reads the words and the page of a reel and points at habits that make it feel machine-made.

  slop.py script.txt index.html           either one, or both
  slop.py --text "one line to test"

It can only see habits. It cannot see if an idea is any good: answer the five questions in references/no-slop.md for that. Python 3 only."""
import argparse, re, sys
from pathlib import Path
WORDS = [
 (r"\b(is|are|was|were)(n'?t| not)\b[^.?!]{2,60}[.,;:—-]+\s*(it|they|that|this)('s|'re| is| are| was)\b", 'the "not X, it is Y" turn. Say Y'),
 (r"\bnot (just|only|merely)\b", '"not just". Say what it is'),
 (r"\b(here'?s the (thing|twist|catch|kicker|part)|but wait|plot twist|the best part|the crazy part|wait for it|spoiler)\b", 'announces a surprise. Show the surprise'),
 (r"\b(ever wondered|have you ever|did you know|imagine (a|if|this)|picture this|what if i told you|you won'?t believe|nobody (talks|tells you)|most people don'?t)\b", 'stock opening. Start with the thing itself'),
 (r"\b(in a world|where every|meets its match|and that changes everything|changed everything|forever changed|the rest is history|little did)\b", 'trailer voice'),
 (r"\b(magic(al)?|secret|hidden|mind-?blowing|fascinating|incredible|amazing|ultimate|unleash|unlock|elevate|seamless|game-?changer|journey|tapestry|testament|masterpiece|genius)\b", 'a word that praises instead of describing'),
 (r"\b(so,? next time|follow for more|like and subscribe|let that sink in|think about (it|that)|and that'?s (why|how|it)|the takeaway|the lesson)\b", 'stock ending. Stop one line earlier'),
 (r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", 'an emoji doing the acting'), (r"—", 'a long dash. People say full stops'),
]
PAGE = [
 (r"\bInter\b|\bRoboto\b|Poppins|Montserrat", 'the default typeface of the internet'), (r"linear-gradient\([^)]*(#6366f1|#8b5cf6|#a855f7|#7c3aed|purple|violet)", 'the purple gradient'),
 (r"backdrop-filter|border-radius:\s*(2\d|3\d)px", 'website cards inside a film'), (r"OrbitControls|autoRotate", 'a camera that circles because it can'),
 (r"UnrealBloom|bloomPass", 'glow over everything'), (r"BoxGeometry\(1,\s*1,\s*1\)", 'a one by one by one cube: give things their real size'),
]
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('files', nargs='*', type=Path); p.add_argument('--text'); a = p.parse_args(); n = 0
    if not a.files and not a.text: p.error('give a script, a page or --text')
    for name, s in [(f.name, f.read_text()) for f in a.files] + ([('text', a.text)] if a.text else []):
        page = name.endswith(('.html', '.js')); s = s if page else '\n'.join(l for l in s.splitlines() if not l.startswith('#')).replace('*', '').replace('’', "'"); flat = s if page else re.sub(r'\s*\n\s*', ' ', s)
        for rx, why in PAGE if page else WORDS:
            for m in re.finditer(rx, flat, re.I): n += 1; print(f'LOOK  {name}: "{m.group(0)[:70].strip()}"  {why}')
        if page: continue
        L = [x.strip() for x in re.split(r'(?<=[.?!])\s+', flat) if x.strip()]; c = [len(x.split()) for x in L]
        for i in range(len(c) - 2):
            if max(c[i:i + 3]) <= 3: n += 1; print(f'LOOK  {name}: "{" ".join(L[i:i + 3])}"  three tiny sentences in a row, the drumroll'); break
        for i in range(len(L) - 2):
            f = [x.split()[0].lower() for x in L[i:i + 3]]
            if len(set(f)) == 1: n += 1; print(f'LOOK  {name}: three sentences in a row start with "{f[0]}"'); break
        if len(c) >= 6 and max(c) - min(c) <= 3: n += 1; print(f'LOOK  {name}: all sentences are {min(c)} to {max(c)} words long. People are not that even')
        if sum('?' in x for x in L) > 1: n += 1; print(f'LOOK  {name}: more than one question')
    print(f'{n} habit{"s" if n != 1 else ""} found' if n else 'PASS  no habits found. The idea still needs your own judgement'); sys.exit(1 if n else 0)
if __name__ == '__main__': main()
