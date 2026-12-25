#!/usr/bin/env python3
"""Record a whole script several times with ElevenLabs and compare the takes. Python 3 + ffmpeg only.
takes.py script.txt [--takes 4] [--first 1] [--risky a,b] [--out vo]     records (costs credits)
takes.py script.txt --report [--out vo]                                   compares takes on disk (free)"""
import argparse, array, base64, difflib, glob, json, math, os, re, statistics as st, subprocess, sys, tempfile
import urllib.error, urllib.request, uuid
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

API = 'https://api.elevenlabs.io/v1/'

def key():
    k = os.environ.get('ELEVENLABS_API_KEY')
    p = os.path.expanduser('~/.elevenlabs_key')
    if not k and os.path.exists(p): k = open(p).read().strip()
    if not k: sys.exit('No ElevenLabs key. Put it in ~/.elevenlabs_key or ELEVENLABS_API_KEY.')
    return k

def call(url, data, ctype):
    r = urllib.request.Request(API + url, data=data, headers={'xi-api-key': key(), 'Content-Type': ctype})
    try: return json.load(urllib.request.urlopen(r, timeout=300))
    except urllib.error.HTTPError as e: raise RuntimeError(f'{e.code} ' + e.read().decode()[:300])
    except urllib.error.URLError as e: raise RuntimeError(f'no connection: {e.reason}')

def speak(text, a, seed, out):
    body = {'text': text, 'model_id': a.model, 'seed': seed,
            'voice_settings': {'stability': a.stability, 'similarity_boost': .8, 'speed': 1}}
    d = call(f'text-to-speech/{a.voice}/with-timestamps?output_format={a.format}', json.dumps(body).encode(), 'application/json')
    open(out, 'wb').write(base64.b64decode(d['audio_base64'])); open(out[:-4] + '.txt', 'w').write(text)

def hear(path, lang):
    b = uuid.uuid4().hex; p = b''
    for k, v in (('model_id', 'scribe_v1'), ('language_code', lang)):
        p += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    p += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()
    p += open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    return call('speech-to-text', p, f'multipart/form-data; boundary={b}')

norm = lambda w: re.sub(r"[^\w]", '', w.lower())

def compare(script, W):
    """differences between script and heard words, and pauses with no punctuation in the script"""
    S = script.split(); a = [norm(w) for w in S]; b = [norm(w['text']) for w in W]
    keep = [i for i, w in enumerate(a) if w]; S = [S[i] for i in keep]; a = [a[i] for i in keep]
    diff = []; at = {}
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal':
            for n in range(j - i): at[k + n] = i + n
        elif ''.join(a[i:j]) != ''.join(b[k:l]):
            diff.append((' '.join(S[i:j]) or '(nothing)', ' '.join(w['text'] for w in W[k:l]) or '(nothing)'))
    odd = []
    for n in range(len(W) - 1):
        g = W[n + 1]['start'] - W[n]['end']; i = at.get(n)
        if g > .3 and i is not None and S[i][-1].isalnum(): odd.append((S[i], round(g, 2)))
    return diff, odd

def sound(path):
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    x = array.array('h', raw); n = 320; F = []; E = []
    for c, i in enumerate(range(0, len(x) - n - 130, 160)):
        s = x[i:i + n]; e = math.sqrt(sum(v * v for v in s) / n); E.append(20 * math.log10(e + 1))
        if e < 300 or c % 5: continue
        s = s[::2]; best = lag0 = 0; ex = sum(v * v for v in s)
        for lag in range(22, 115):                       # 70 to 360 Hz
            y = x[i + lag:i + lag + n:2]
            r = sum(p * q for p, q in zip(s, y)) / math.sqrt(ex * sum(v * v for v in y) + 1)
            if r > best + .02: best, lag0 = r, lag
        if best > .6: F.append(12 * math.log2(8000 / lag0 / 100))
    h = len(E) // 2; lv = lambda v: st.median([e for e in v if e > 50] or [0])
    return {'secs': len(x) / 8000, 'pitch_sd': st.pstdev(F) if len(F) > 1 else 0, 'fade': lv(E[h:]) - lv(E[:h])}

def alone(path, W, words, lang):
    out = []
    for w in words:
        hit = [x for x in W if norm(x['text']).startswith(norm(w)) or norm(x['text']) == norm(w).replace('aa', 'a')]
        if not hit: out.append(f'{w}: not found in the transcript'); continue
        x = hit[0]; f = tempfile.mktemp(suffix='.mp3')
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', str(max(0, x['start'] - .05)),
                        '-t', str(x['end'] - x['start'] + .12), '-i', path, f], check=True)
        try: t = hear(f, lang)['text']
        except RuntimeError as e: t = f'(failed: {e})'
        os.remove(f); out.append(f"{w}: at {x['start']:.1f}s, {x['end'] - x['start']:.2f}s long, alone sounds like \"{t}\"")
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('script'); p.add_argument('--out', default='vo'); p.add_argument('--takes', type=int, default=4)
    p.add_argument('--first', type=int, default=1); p.add_argument('--risky', default=''); p.add_argument('--report', action='store_true')
    p.add_argument('--voice', default='MTqBov4zzTaS7e2ZO6wS'); p.add_argument('--model', default='eleven_v4')
    p.add_argument('--stability', type=float, default=.5); p.add_argument('--lang', default='eng'); p.add_argument('--format', default='mp3_44100_192')
    a = p.parse_args(); text = open(a.script).read().strip(); os.makedirs(a.out, exist_ok=True)
    risky = [w for w in a.risky.split(',') if w]; T = lambda n: f'{a.out}/take_{n}.mp3'

    if not a.report:
        N = range(a.first, a.first + a.takes)
        for n in N:
            if os.path.exists(T(n)): sys.exit(f'{T(n)} exists. Use --first to add takes; nothing was recorded.')
        print(f'{len(text)} characters x {a.takes} takes = {len(text) * a.takes} characters', flush=True)
        def go(n):
            try:
                speak(text, a, 100 + n, T(n)); d = hear(T(n), a.lang)
                json.dump([w for w in d['words'] if w['type'] == 'word'], open(T(n)[:-4] + '_stt.json', 'w'))
            except RuntimeError as e: return f'take {n} failed: {e}'
        with ThreadPoolExecutor(3) as ex:
            for r in ex.map(go, N):
                if r: print(r)

    R = []; old = []; S = {}
    for f in sorted(glob.glob(a.out + '/take_*_stt.json'), key=lambda f: int(re.search(r'take_(\d+)_stt', f)[1])):
        mp3 = f.replace('_stt.json', '.mp3'); said = f.replace('_stt.json', '.txt')
        if not os.path.exists(mp3): continue
        W = json.load(open(f)); same = difflib.SequenceMatcher(None, [norm(w) for w in text.split()], [norm(w['text']) for w in W], autojunk=False).ratio()
        if (os.path.exists(said) and open(said).read() != text) or same < .85: old.append(mp3); continue
        S[mp3] = W
    if old: print('Skipped, recorded from a different script: ' + ', '.join(old))
    with ProcessPoolExecutor(4) as ex: M = dict(zip(S, ex.map(sound, S)))
    for mp3, W in S.items():
        d, odd = compare(text, W); m = M[mp3]; h = len(W) // 2
        pace = lambda V: sum(len(norm(w['text'])) for w in V) / sum(w['end'] - w['start'] for w in V)   # letters per second of speech
        big = sorted(((round(y['start'] - x['end'], 2), x['text']) for x, y in zip(W, W[1:])), reverse=True)[:5]
        R.append(dict(m, f=mp3, W=W, diff=d, odd=odd, wpm=len(text.split()) / m['secs'] * 60, rush=pace(W[h:]) / pace(W[:h]) * 100 - 100, big=big))
    if not R: sys.exit('No takes to compare.')
    every = [d for d in R[0]['diff'] if all(d in r['diff'] for r in R)] if len(R) > 1 else []
    mid = st.median(r['wpm'] for r in R)
    if every:
        print('\nDifferent from the script in every take (usually only spelling, but check each one):')
        for s, h in every: print(f'  script "{s}"  heard "{h}"')
    for r in R:
        r['only'] = [d for d in r['diff'] if d not in every]
        r['score'] = sum(1 if re.search(r'\d', h) else 10 for _, h in r['only']) + 4 * len(r['odd']) + max(0, abs(r['fade']) - 1.5) * 2 + abs(r['wpm'] - mid) / 5 + r['pitch_sd'] / 2
    for r in sorted(R, key=lambda r: r['score']):
        print(f"\n{r['f']}  {r['secs']:.1f}s  {r['wpm']:.0f} words/min  pitch spread {r['pitch_sd']:.1f}  " +
              (f"second half {r['fade']:+.1f} dB, {r['rush']:+.0f}% pace" if len(r['W']) >= 40 else ''))
        print('  longest pauses: ' + ', '.join(f'{g:.2f}s after "{w}"' for g, w in r['big']))
        for s, h in r['only']: print(f'  only in this take: script "{s}"  heard "{h}"')
        for w, g in r['odd']: print(f'  pause inside a phrase: {g}s after "{w}"')
        if not a.report:
            for l in alone(r['f'], r['W'], risky, a.lang): print('  ' + l)
    R.sort(key=lambda r: r['score']); near = [r['f'] for r in R if r['score'] < R[0]['score'] + 2]
    if len(near) > 1: print('\nToo close to call by numbers: ' + ', '.join(near) + '. Pick on pauses and the risky words.')
    else: print(f'\nSuggested: {near[0]}')
    if risky and a.report: print('--risky needs transcription, which costs credits, so --report skips it.')

if __name__ == '__main__': main()
