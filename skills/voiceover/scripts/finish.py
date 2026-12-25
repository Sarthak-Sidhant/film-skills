#!/usr/bin/env python3
"""Turn one take into the voice track: silence at the start, longer pauses, loudness, word times. Python 3 + ffmpeg only.
finish.py vo/take_2.mp3 --start 0.5 --pause "inside.=0.9" --pause "works.#2=0.4" --out vo/voice.wav --words vo/words.json"""
import argparse, array, json, math, os, re, subprocess, sys

SR = 48000
norm = lambda w: re.sub(r"[^\w]", '', w.lower())
db = lambda s: 20 * math.log10(math.sqrt(sum(v * v for v in s) / max(1, len(s))) / 32768 + 1e-6)

def loud(args, data=None):
    e = subprocess.run(['ffmpeg', '-nostdin'] + args + ['-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       input=data, capture_output=True).stderr.decode()
    j = json.loads(e[e.rindex('{'):e.rindex('}') + 1]); return float(j['input_i']), float(j['input_tp'])

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('take'); p.add_argument('--stt'); p.add_argument('--start', type=float, default=0); p.add_argument('--end', type=float, default=0)
    p.add_argument('--pause', action='append', default=[]); p.add_argument('--lufs', type=float)
    p.add_argument('--out', default='voice.wav'); p.add_argument('--words')
    a = p.parse_args(); W = json.load(open(a.stt or os.path.splitext(a.take)[0] + '_stt.json'))
    if os.path.abspath(a.out) == os.path.abspath(a.take): sys.exit('--out would overwrite the take.')
    x = array.array('h', subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', a.take, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                                        capture_output=True, check=True).stdout)
    talk = sorted(db(x[i:i + 960]) for i in range(0, len(x) - 960, 9600)); talk = talk[int(.7 * len(talk))]
    cuts = []
    for s in a.pause:
        m = re.fullmatch(r'(.+?)(?:#(\d+))?=([\d.]+)', s)
        if not m: sys.exit(f'Cannot read --pause "{s}". Use "word=seconds" or "word#2=seconds".')
        hit = [i for i, w in enumerate(W) if norm(w['text']) == norm(m[1])]; n = int(m[2] or 1)
        if not hit: sys.exit(f'"{m[1]}" was not heard in this take. Use the word as the transcript spells it.')
        if n > len(hit) or n < 1 or (len(hit) > 1 and not m[2]):
            print(f'"{m[1]}" was heard {len(hit)} times. Say which one:')
            for c, i in enumerate(hit, 1): print(f'  "{m[1]}#{c}={m[3]}"  {W[i]["start"]:.1f}s  ' + ' '.join(w['text'] for w in W[max(0, i - 3):i + 3]))
            sys.exit(1)
        i = hit[n - 1]
        if i + 1 == len(W): sys.exit(f'"{m[1]}" is the last word. Use --end.')
        A, B = int(W[i]['end'] * SR), int(W[i + 1]['start'] * SR); k = 1440      # quietest 30 ms between the words
        at = [(db(x[j:j + k]), j + k // 2) for j in range(A, B - k + 1, 240)]
        if not at or min(at)[0] > min(-45, talk - 25):
            sys.exit(f'No real silence after "{m[1]}" ({f"quietest {min(at)[0]:.0f} dB" if at else "words touch"}). Choose another place. Nothing was written.')
        q = min(v for v, _ in at); flat = [j for v, j in at if v <= q + 3]; j = flat[len(flat) // 2]
        cuts.append((j, float(m[3]))); print(f'after "{W[i]["text"]}" at {j / SR:.2f}s: +{m[3]}s, level there {q:.0f} dB')
    cuts.sort()
    if len({j for j, _ in cuts}) < len(cuts): sys.exit('The same pause is given twice.')
    z = lambda s: array.array('h', bytes(2 * int(s * SR))); y = z(a.start); c = 0; f = 240          # 5 ms fades at each cut
    for j, add in cuts + [(len(x), a.end)]:
        s = x[c:j]
        for n in range(min(f, len(s) // 2)):
            if c: s[n] = int(s[n] * n / f)
            s[-1 - n] = int(s[-1 - n] * n / f)
        y += s; y += z(add); c = j
    raw = ['-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-']; af = []
    if a.lufs is not None:
        g = a.lufs - loud(raw, y.tobytes())[0]
        af = ['-af', f'volume={g:.2f}dB,aresample=192000,alimiter=limit=-1.6dB:attack=3:release=60:level=0,aresample={SR}']
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + raw + af + ['-c:a', 'pcm_s24le', a.out], input=y.tobytes(), check=True)
    move = lambda t: round(a.start + t + sum(add for j, add in cuts if t * SR > j), 3)
    if a.words: json.dump([[w['text'], move(w['start']), move(w['end'])] for w in W], open(a.words, 'w'), ensure_ascii=False)
    i, tp = loud(['-i', a.out]); print(f'{a.out}: {len(y) / SR:.2f}s, {i:.1f} LUFS, true peak {tp:.1f} dB')

if __name__ == '__main__': main()
