#!/usr/bin/env python3
"""A free stand-in voice for timing the picture, and a check of the script. Not for the finished reel.

  draft_voice.py script.txt --out vo            writes vo/voice.wav and vo/words.json
  draft_voice.py script.txt --check             only checks the script, needs nothing installed
  draft_voice.py script.txt --words vo/words.json   checks that a real recording says the same words

script.txt: one phrase per line, the important word in *stars*, an empty line for a longer pause. Lines with # are notes.
Uses the voice built into macOS (say), Windows (PowerShell) or Linux (espeak-ng). Needs ffmpeg."""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

def read(f):
    out = []; gap = False
    for l in Path(f).read_text().replace('|', '\n').splitlines():
        l = l.strip()
        if l.startswith('#'): continue
        if not l: gap = True; continue
        out.append((l, gap and bool(out))); gap = False
    return out
plain = lambda s: s.replace('*', ''); norm = lambda s: re.sub(r'[^\w]', '', s.lower())

def check(P):
    n = sum(len(plain(l).split()) for l, _ in P); bad = []; print(f'{n} words in {len(P)} phrases, about {n / 2.75 + .22 * len(P) * .5 + .8:.0f} s')
    if n > 85: bad.append(f'{n} words is too long for one idea. Aim for 35 to 65')
    if P and len(plain(P[0][0]).split()) > 9: bad.append('the first phrase is long: the puzzle should be clear in 9 words or fewer')
    for i, (l, _) in enumerate(P, 1):
        w = len(plain(l).split())
        if w > 6: bad.append(f'phrase {i} has {w} words, it will wrap onto a second line: "{plain(l)}"')
        if l.count('*') % 2: bad.append(f'phrase {i} has a star without a partner: "{l}"')
    hot = sum('*' in l for l, _ in P)
    if hot > .8 * len(P) and len(P) > 4: bad.append(f'{hot} of {len(P)} phrases have a marked word. If everything is important, nothing is')
    for w in ('did you know', 'imagine', "here's the thing", 'mind-blowing', 'secret', "you won't believe"):
        if w in ' '.join(plain(l) for l, _ in P).lower(): bad.append(f'"{w}" is a worn-out opener or filler')
    for b in bad: print('LOOK  ' + b)
    if not bad: print('PASS  length, first phrase, phrase size')

def say(text, wav, rate):
    if sys.platform == 'darwin': subprocess.run(['say', '-r', str(rate), '-o', wav, '--data-format=LEI16@48000', text], check=True)
    elif shutil.which('espeak-ng') or shutil.which('espeak'): subprocess.run([shutil.which('espeak-ng') or shutil.which('espeak'), '-s', str(rate - 15), '-w', wav, text], check=True)
    elif sys.platform == 'win32':
        q = lambda s: s.replace("'", "''"); subprocess.run(['powershell', '-NoProfile', '-Command', f"Add-Type -A System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile('{q(wav)}'); $s.Speak('{q(text)}')"], check=True)
    else: sys.exit('No voice on this computer. Install espeak-ng, or record the script yourself.')

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('script'); p.add_argument('--out', type=Path, default=Path('vo')); p.add_argument('--check', action='store_true'); p.add_argument('--words'); p.add_argument('--rate', type=int, default=185); a = p.parse_args()
    P = read(a.script); P or sys.exit('the script is empty'); check(P)
    if a.words:
        A = [norm(w) for l, _ in P for w in plain(l).split() if norm(w)]; B = [norm(w[0]) for w in json.loads(Path(a.words).read_text()) if norm(w[0])]
        for i, (x, y) in enumerate(zip(A, B), 1):
            if x != y: sys.exit(f'FAIL  word {i}: the script says "{x}", the recording says "{y}"')
        sys.exit(f'FAIL  the script has {len(A)} words, the recording {len(B)}') if len(A) != len(B) else print('PASS  the recording says the same words')
    if a.check or a.words: return
    import array, wave
    a.out.mkdir(parents=True, exist_ok=True); SR = 48000; track = array.array('h', [0] * int(.25 * SR)); W = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (l, gap) in enumerate(P):
            f = f'{tmp}/{i}.wav'; say(plain(l), f, a.rate); raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', f, '-af', 'silenceremove=1:0:-45dB,areverse,silenceremove=1:0:-45dB,areverse', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout
            x = array.array('h'); x.frombytes(raw); end = plain(l)[-1] in '.?!'
            if gap: track.extend([0] * int(.35 * SR))
            t = len(track) / SR; d = len(x) / SR; w = plain(l).split(); c = [len(norm(v)) + 1.5 for v in w]; s = 0
            for v, k in zip(w, c): W.append([v, round(t + d * s / sum(c), 3), round(t + d * (s + k * .92) / sum(c), 3)]); s += k
            track.extend(x); track.extend([0] * int((.26 if end else .07) * SR))
    with wave.open(str(a.out / 'voice.wav'), 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes(track.tobytes())
    (a.out / 'words.json').write_text(json.dumps(W)); print(f'{a.out}/voice.wav  {len(track) / SR:.1f} s, a DRAFT voice. Word times inside a phrase are estimates.')
if __name__ == '__main__': main()
