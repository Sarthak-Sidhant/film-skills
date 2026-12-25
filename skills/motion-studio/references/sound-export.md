# Sound and export

You cannot hear it. So plan it on paper, place it by numbers, measure it, and ask the user to listen once.

## Plan

Copy the hit list into a table and fill it before you make any sound.

| Second | What we see | Sound | Level |
|---|---|---|---|
| whole film | room | air, very low | -40 dB |
| 0.47 | ball lands | thud plus a short high tick | -6 dB |
| 0.99 | second, weaker landing | the same, quieter and a little higher | -12 dB |

- 3 to 6 different sounds are plenty for 10 seconds. Leave holes: silence before a hit makes it bigger.
- Every hit has two parts, a body (low, 60 to 200 Hz, 80 to 300 ms) and a contact (high, 2 to 6 kHz, 5 to 20 ms).
- A repeated sound changes each time: pitch by 3%, level by 2 dB, with a seeded random.
- The sound may be up to 2 frames late. Early feels broken.
- Far things are quieter, duller and wetter, not just quieter.

## Where sounds come from

1. Made in code (below): clean licence, always in sync. Good for thuds, ticks, wind, hum, water beds.
2. Tone.js when it is music. Render offline to a WAV.
3. Recordings. Ask first, note the licence of each file, no "free download" sites without one.

Voices, birds and crowds made from oscillators sound fake. Use a recording or leave them out.

## A small mixer in Python

Needs numpy. Ask before you install it. It reads hits and length from `out/probe.json`.

```python
import json, wave
import numpy as np

SR = 48000
film = json.load(open("out/probe.json"))
N = round(film["duration"] * SR)
rnd = np.random.default_rng(7)
mix = np.zeros((N, 2))
db = lambda x: 10 ** (x / 20)

def band(x, lo, hi):
    """Keep only lo to hi Hz, with soft edges."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    keep = 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * keep, len(x))

def unit(x):
    return x / (np.abs(x).max() + 1e-9)

def put(x, t, level, pan=0.0):
    """Add a mono sound at t seconds. pan: -1 left, 1 right."""
    i = round(t * SR)
    x = x[: max(0, N - i)] * db(level)
    a = (pan + 1) * np.pi / 4
    mix[i : i + len(x), 0] += x * np.cos(a) * 2 ** .5
    mix[i : i + len(x), 1] += x * np.sin(a) * 2 ** .5

def thud(pitch=1.0, seconds=.35):
    t = np.arange(int(seconds * SR)) / SR
    f = 75 * pitch * (1 + 1.2 * np.exp(-t * 45))                    # the pitch drops as it lands
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)
    tick = unit(band(rnd.standard_normal(len(t)), 1800, 6000)) * np.exp(-t * 260)
    return unit(body + .35 * tick)

# the room: slow, different left and right, never a loop you can hear
for side in (-1, 1):
    air = unit(band(rnd.standard_normal(N), 90, 700))
    swell = 1 + .3 * np.sin(2 * np.pi * np.arange(N) / N * 2 + side)
    put(air * swell, 0, -40, side)

for i, t in enumerate(film["hits"]):
    put(thud(rnd.uniform(.97, 1.03) * (1 + .06 * i)), t, -6 - 6 * i, rnd.uniform(-.2, .2))

n = int(.01 * SR)                                                   # no click at the start and end
mix[:n] *= np.linspace(0, 1, n)[:, None]
mix[-n:] *= np.linspace(1, 0, n)[:, None]
peak = np.abs(mix).max()
if peak > .9:
    mix *= .9 / peak
with wave.open("mix.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("mix.wav", N / SR, "s, peak %.1f dB" % (20 * np.log10(np.abs(mix).max())))
```

Other sounds from the same parts: wind is `band(noise, 200, 900)` with a slow swell. Hum is 50 Hz plus 100 and 150 Hz,
quieter each. Metal is 4 to 7 sines at uneven ratios (1, 2.76, 5.40, 8.93) with long decays. A creak is a row of ticks
whose spacing changes. A drop is a sine that rises from 600 to 1400 Hz in 40 ms.

## Level

Measure, then change the gain once. The limiter runs at four times the rate so it also catches peaks between samples.

```bash
ffmpeg -nostdin -hide_banner -i mix.wav -af ebur128=peak=true -f null - 2>&1 | tail -14
ffmpeg -nostdin -y -i mix.wav -af "volume=6dB,aresample=192000,alimiter=limit=0.84:level=false,aresample=48000" sound.wav
```

Set `volume` to **-14 minus the measured I**. Measure `sound.wav` again: I near -14, true peak at or below -1.

- A film that is mostly quiet with three hits cannot reach -14 without crushing the hits. Stop at -18 or -20 and say so.
- If the limiter takes more than about 4 dB off, the hits are too loud against the rest. Fix the mix.
- Voice: around -16 LUFS alone, everything else 12 dB or more below it while it speaks.

## Check it without ears

```bash
ffmpeg -nostdin -y -i sound.wav -lavfi "showwavespic=s=1800x300:split_channels=1" -frames:v 1 out/wave.png
```

1. Open the waveform. Do the peaks sit at the seconds in the hit list?
2. The length equals the film length to a hundredth of a second.
3. It does not start or end on a loud sample, and a looped film has a bed that loops too.
4. Then ask the user to listen, once on a phone speaker. Low thuds disappear there: the contact tick has to carry the hit.

## Export

`film.py` does this for you. By hand, from a folder of frames (set `-framerate` and `-t` to your fps and length):

```bash
ffmpeg -nostdin -y -framerate 60 -i out/frames/f_%05d.png -i sound.wav \
  -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset slow -crf 16 -profile:v high \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a aac -b:a 192k -ar 48000 -t 8 -movflags +faststart film.mp4
```

The parts that people get wrong:

| Option | Why |
|---|---|
| `-framerate` before `-i` | after it, frames are dropped or doubled |
| `out_color_matrix=bt709` and the four colour tags | without them colours shift between players |
| `format=yuv420p` | anything else is black or refused on many phones |
| even width and height | H.264 with yuv420p needs it |
| `-crf 16` | grain and dark gradients need it. 18 to 20 is fine for flat design |
| `-t` | cuts a sound that is a few milliseconds too long |
| `+faststart` | starts playing before it is fully loaded |

Fast draft: `shoot.py index.html --frames --scale 0.5 --fps 30 --out out/draft`, then the same command with
`-framerate 30 -preset veryfast -crf 23`.

Check the finished file, not the frames:

```bash
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,duration,pix_fmt,color_space -of default=nw=1 film.mp4
ffmpeg -nostdin -y -sseof -0.1 -i film.mp4 -update 1 -frames:v 1 out/last.png
```

- Loops: the last frame is `duration - 1/fps`, not `duration`, or one picture shows twice.
- Too big to send: raise `-crf` by 2 at a time and look at the darkest frame. Do not lower the size first.
- Flashes: no more than 3 in any second over a large part of the picture. It can cause seizures.
- GIF: only for a few seconds of flat design. Use `palettegen` and `paletteuse`, 15 to 25 fps.
