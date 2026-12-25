#!/usr/bin/env python3
"""Make sound effects from nothing: free to use, seeded, and every --seed is a new variation. numpy only.

  sfx.py tick thud paper --out sfx              sfx/tick_1.wav ...
  sfx.py paper --takes 5 --out sfx              five different ones, so a repeated sound never repeats exactly
  sfx.py room --secs 12 --out sfx               beds: room, wind, rain, hum, boil, flame, engine, crickets, pour (they loop cleanly)
  sfx.py --list

These are clean, simple sounds. For something specific (a tram bell, a crowd) use a recording you have the rights to."""
import argparse, sys, wave
from pathlib import Path
import numpy as np
SR = 48000
def t(s): return np.arange(int(s * SR)) / SR
def noise(R, n, lo, hi, tilt=0):
    """noise between two frequencies with soft edges; tilt in dB per octave (-3 is pink)"""
    X = np.fft.rfft(R.normal(size=n)); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)
    X *= 1 / np.sqrt(1 + (lo / f) ** 6) / np.sqrt(1 + (f / hi) ** 6) * (f / 1000) ** (tilt / 6.02); x = np.fft.irfft(X, n); return x / (np.abs(x).max() + 1e-9)
def env(n, a, d): x = np.arange(n) / SR; return np.minimum(1, x / max(a, 1e-4)) * np.exp(-np.maximum(0, x - a) / d)
def modes(R, s, F, D, A):
    x = t(s); return sum(a * np.sin(2 * np.pi * f * R.uniform(.98, 1.02) * x + R.uniform(0, 6)) * np.exp(-x / d) for f, d, a in zip(F, D, A))
def sweep(R, s, f0, f1, q=.5):
    """noise whose pitch glides, made of short overlapping pieces"""
    n = int(s * SR); o = np.zeros(n + 4096); w = np.hanning(2048)
    for i in range(0, n, 1024): c = f0 * (f1 / f0) ** (i / n); o[i:i + 2048] += noise(R, 2048, c * (1 - q * .6), c * (1 + q)) * w
    return o[:n]
def tick(R): n = int(.09 * SR); return noise(R, n, 1800, 9000) * env(n, .0005, .006) + .6 * modes(R, .09, [2400, 3900], [.012, .008], [1, .5])
def thud(R): x = t(.5); f = R.uniform(52, 70); return np.sin(2 * np.pi * (f * x + 1.6 * (1 - np.exp(-x / .03)))) * np.exp(-x / .11) + .35 * noise(R, len(x), 80, 900) * env(len(x), .001, .03) + .2 * noise(R, len(x), 1500, 5000) * env(len(x), .0005, .006)
def pop(R): x = t(.12); f = R.uniform(320, 460); return np.sin(2 * np.pi * (f * x + 9 * x ** 1.2)) * env(len(x), .002, .022)
def paper(R):
    n = int(.42 * SR); o = noise(R, n, 900, 9000, -2) * env(n, .03, .09) * .5
    for _ in range(R.integers(14, 24)): i = int(R.beta(1.4, 3) * (n - 900)); m = R.integers(150, 800); o[i:i + m] += noise(R, m, 1500, 11000) * np.hanning(m) * R.uniform(.2, .9)
    return o
def place(R): n = int(.2 * SR); return noise(R, n, 250, 4500, -2) * env(n, .001, .022) + .5 * modes(R, .2, [140, 230], [.03, .02], [1, .6])
def whoosh(R): s = R.uniform(.45, .65); n = int(s * SR); x = np.linspace(0, 1, n); p = R.uniform(.45, .62); e = np.where(x < p, (x / p) ** 2.2, ((1 - x) / (1 - p)) ** 1.6); up, dn = sweep(R, s, 260, 1500), sweep(R, s, 1500, 380); return (up * (1 - x) + dn * x) * e
def pencil(R): n = int(.45 * SR); return noise(R, n, 1800, 7500, -1) * (.35 + .65 * np.abs(np.interp(np.arange(n), np.linspace(0, n, 16), R.uniform(0, 1, 16)))) * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / 1800)
def switch(R): a, b = tick(R), tick(R) * .55; g = int(R.uniform(.035, .055) * SR); o = np.zeros(g + len(b)); o[:len(a)] += a[:len(o)]; o[g:] += b; return o
def chime(R): f = R.choice([523.25, 587.33, 659.25, 783.99]); return modes(R, 1.8, [f, f * 2.76, f * 5.4, f * 2], [.7, .25, .1, .4], [1, .35, .15, .2]) * np.minimum(1, t(1.8) / .002)
def drip(R): x = t(.16); f = R.uniform(700, 1100); return np.sin(2 * np.pi * (f * x + 2600 * x ** 2)) * env(len(x), .003, .03)
def rise(R): s = 1.6; x = np.linspace(0, 1, int(s * SR)); return sweep(R, s, 220, 3200) * x ** 2.4 * np.minimum(1, (1 - x) / .02)
def stamp(R): a = thud(R)[:int(.3 * SR)]; b = place(R); a[:len(b)] += b * .8; return a
def whistle(R):
    s = R.uniform(1.0, 1.3); n = int(s * SR); x = np.arange(n) / SR; u = x / s; f = R.uniform(2250, 2550) * (1 - .10 * np.exp(-x / .05)) * (1 + .012 * slow(R, n, -1, 1, .03)); ph = 2 * np.pi * np.cumsum(f) / SR   # steam through a small hole
    return (.55 * np.sin(ph) * slow(R, n, .55, 1, .02) + .16 * np.sin(2 * ph + 1) + .75 * noise(R, n, 1900, 9000, -1)) * np.minimum(1, x / .05) * np.minimum(1, (1 - u) / .35) ** 1.5
def hiss(R): s = R.uniform(.7, 1.0); n = int(s * SR); x = np.arange(n) / SR; return noise(R, n, 2500, 12000, -1) * np.minimum(1, x / .03) * np.exp(-x / (s * .3))
def clink(R): f = R.uniform(1500, 1900); return modes(R, .5, [f, f * 2.32, f * 3.9, f * 5.3], [.10, .07, .04, .03], [1, .7, .5, .3]) + .3 * tick(R).mean() + .25 * np.pad(tick(R), (0, int(.5 * SR) - int(.09 * SR)))
def horn(R): n = int(R.uniform(.20, .26) * SR); x = np.arange(n) / SR; f = R.uniform(395, 415); y = sum(np.sin(2 * np.pi * f * k * m * x + k) / k ** .8 for k in range(1, 9) for m in (1, 1.26)); return np.tanh(y * .8) * np.minimum(1, x / .008) * np.minimum(1, x[::-1] / .03)   # small vehicle, two reeds
def bleat(R):
    s = R.uniform(.75, .95); n = int(s * SR); x = np.arange(n) / SR; f = R.uniform(330, 380) * (1 + .10 * np.sin(np.pi * x / s)) * (1 + .035 * np.sin(2 * np.pi * 8.5 * x)); ph = np.cumsum(f) / SR; y = 2 * (ph % 1) - 1 + .12 * R.normal(size=n)
    X = np.fft.rfft(y); g = np.fft.rfftfreq(n, 1 / SR); X *= sum(a / (1 + ((g - c) / w) ** 2) for c, w, a in ((720, 130, 1), (1750, 220, .8), (2900, 350, .4))); return np.fft.irfft(X, n) * (.55 + .45 * np.sin(2 * np.pi * 8.5 * x + 1)) * np.minimum(1, x / .04) * np.minimum(1, (s - x) / .18)
def skid(R): s = R.uniform(.6, .8); n = int(s * SR); x = np.arange(n) / SR; f = R.uniform(900, 1050) * (1 - .25 * x / s) * (1 + .03 * slow(R, n, -1, 1, .02)); return (.5 * np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * slow(R, n, .3, 1, .03) + noise(R, n, 500, 3500, -2)) * np.minimum(1, x / .05) * ((s - x) / s) ** 1.3
def clop(R): f = R.uniform(620, 820); return modes(R, .12, [f, f * 1.9, f * 3.1], [.016, .010, .006], [1, .6, .3]) + .4 * np.pad(tick(R), (0, int(.12 * SR) - int(.09 * SR)))
def bell(R): f = R.uniform(1900, 2300); return modes(R, .9, [f, f * 1.51, f * 2.7, f * 4.1], [.30, .22, .12, .06], [1, .6, .5, .3])
def slurp(R): s = R.uniform(.5, .7); n = int(s * SR); x = np.linspace(0, 1, n); return sweep(R, s, 500, 2600, .35) * np.abs(np.sin(2 * np.pi * 17 * x * s + 2 * np.sin(9 * x))) ** .6 * np.sin(np.pi * x) ** .7
def blip(R): x = t(.11); return np.sign(np.sin(2 * np.pi * 440 * x)) * np.exp(-x / .05) * np.minimum(1, x / .001)      # old game sounds: give them a note with "semi" in cues.json
def coin(R): a = t(.42); f = np.where(a < .07, 988, 1319); return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-np.maximum(0, a - .07) / .12)
def fall(R): s = .9; x = t(s); f = 1400 * (180 / 1400) ** (x / s); return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.minimum(1, (s - x) / .05) * .8
def bed(x, k=SR): r = np.linspace(0, np.pi / 2, k); y = x[:-k].copy(); y[:k] = y[:k] * np.sin(r) + x[-k:] * np.cos(r); return y
def slow(R, n, lo, hi, every): m = int(n / SR / every) + 4; return np.interp(np.arange(n), np.linspace(0, n, m), R.uniform(lo, hi, m))
def room(R, s): n = int((s + 1) * SR); return bed(noise(R, n, 40, 1400, -4.5) * slow(R, n, .8, 1, 2))
def wind(R, s): n = int((s + 1) * SR); return bed(noise(R, n, 120, 900, -3) * slow(R, n, .25, 1, 1.7) + .3 * noise(R, n, 700, 2400, -3) * slow(R, n, 0, 1, 1.1))
def rain(R, s):
    n = int((s + 1) * SR); o = noise(R, n, 900, 9000, -1.5) * .22
    for _ in range(int(s * 90)): i = R.integers(0, n - 700); m = R.integers(60, 500); o[i:i + m] += noise(R, m, 1500, 8000) * env(m, .0005, .002) * R.uniform(.05, .6) ** 2
    return bed(o)
def boil(R, s):
    n = int((s + 1) * SR); o = noise(R, n, 60, 500, -3) * slow(R, n, .3, .6, .4) * .5
    for _ in range(int(s * 26)): i = R.integers(0, n - 6000); m = R.integers(1500, 5000); x = np.arange(m) / SR; f = R.uniform(180, 520); o[i:i + m] += np.sin(2 * np.pi * (f * x + f * 3 * x ** 2)) * np.hanning(m) * R.uniform(.1, .7) ** 2
    return bed(o)
def flame(R, s): n = int((s + 1) * SR); return bed(noise(R, n, 90, 700, -3) * slow(R, n, .6, 1, .12) + .10 * noise(R, n, 1500, 5000) * slow(R, n, .3, 1, .2))
def hum(R, s): n = int((s + 1) * SR); x = np.arange(n) / SR; return bed(sum(np.sin(2 * np.pi * 50 * k * x + k) / k ** 1.3 for k in (1, 2, 3, 4, 6)) * slow(R, n, .9, 1, 1) + .05 * noise(R, n, 100, 3000, -3))
def engine(R, s):
    n = int((s + 1) * SR); o = noise(R, n, 60, 900, -3) * .12; i = 0      # a small single-cylinder engine
    while i < n - 3000: m = 2600; x = np.arange(m) / SR; o[i:i + m] += (np.sin(2 * np.pi * R.uniform(78, 90) * x) + .5 * noise(R, m, 200, 1800, -2)) * np.exp(-x / .016) * R.uniform(.7, 1); i += int(SR / R.uniform(19, 22))
    return bed(o)
def crickets(R, s):
    n = int((s + 1) * SR); x = np.arange(n) / SR; o = noise(R, n, 60, 700, -4) * .10
    for f in R.uniform(3900, 4900, 3): p = R.uniform(.55, .95); q = (x + R.uniform(0, 1)) % p; o += np.sin(2 * np.pi * f * x) * np.maximum(0, np.sin(2 * np.pi * 28 * q)) * (q < .22) * R.uniform(.2, .6)
    return bed(o)
def pour(R, s):
    n = int((s + 1) * SR); o = noise(R, n, 500, 4500, -2) * slow(R, n, .5, 1, .05) * .5
    for _ in range(int(s * 45)): i = R.integers(0, n - 3000); m = R.integers(500, 1700); x = np.arange(m) / SR; f = R.uniform(600, 1500); o[i:i + m] += np.sin(2 * np.pi * (f * x + 2500 * x ** 2)) * np.hanning(m) * R.uniform(.1, .6) ** 2
    return bed(o)
HITS = dict(tick=tick, thud=thud, pop=pop, paper=paper, place=place, whoosh=whoosh, pencil=pencil, switch=switch, chime=chime, drip=drip, rise=rise, stamp=stamp, whistle=whistle, hiss=hiss, clink=clink, horn=horn, bleat=bleat, skid=skid, clop=clop, bell=bell, slurp=slurp, blip=blip, coin=coin, fall=fall); BEDS = dict(room=room, wind=wind, rain=rain, hum=hum, boil=boil, flame=flame, engine=engine, crickets=crickets, pour=pour)
def make(name, seed=1, secs=10):
    R = np.random.default_rng([seed, sum(map(ord, name))]); x = BEDS[name](R, secs) if name in BEDS else HITS[name](R)
    if name in HITS: k = min(240, len(x) // 4); x = x.copy(); x[-k:] *= np.linspace(1, 0, k)
    return x / np.abs(x).max() * .8
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('names', nargs='*'); p.add_argument('--out', type=Path, default=Path('sfx'))
    p.add_argument('--takes', type=int, default=1); p.add_argument('--seed', type=int, default=1); p.add_argument('--secs', type=float, default=10); p.add_argument('--list', action='store_true'); a = p.parse_args()
    if a.list or not a.names: return print('hits: ' + ', '.join(HITS) + '\nbeds: ' + ', '.join(BEDS))
    bad = [n for n in a.names if n not in HITS and n not in BEDS]
    if bad: sys.exit(f'unknown: {", ".join(bad)}. See --list')
    a.out.mkdir(parents=True, exist_ok=True)
    for n in a.names:
        for k in range(a.seed, a.seed + a.takes):
            x = make(n, k, a.secs); f = a.out / f'{n}_{k}.wav'
            with wave.open(str(f), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
            print(f'{f}  {len(x) / SR:.2f} s')
if __name__ == '__main__': main()
