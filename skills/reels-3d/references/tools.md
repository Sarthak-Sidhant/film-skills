# The tools

All take `--help`. Python scripts need numpy, Pillow and playwright for pictures, numpy and ffmpeg for sound.

| Script | Does | Typical call |
|---|---|---|
| direction.py | draws a fresh direction, remembers what was used | `direction.py "subject" --count 3` |
| shoot.py | stills, contact sheet, strips, repeat and loop checks | `shoot.py index.html --stills 6` |
| motion.py | reads positions and finds jumps, slides, shakes | `motion.py out/probe.json` |
| film.py | final film: motion blur in linear light, then grain, then H.264 | `film.py index.html --audio sound.wav --out film.mp4` |
| sfx.py | makes simple effects and beds from nothing | `sfx.py paper --takes 3` |
| mix.py | voice, music, room and effects to one track, with warnings | `mix.py cues.json --out sound.wav` |
| check.py | flashing, stutter, glitches, grain, loudness, likeness | `check.py film.mp4 --remember`, add `--steps 12` for stop motion |

## kit.js

Copy it next to the page: `import * as K from './kit.js'`. Every function depends only on its input.

| Need | Use |
|---|---|
| camera or slow move through several positions, with true holds | `K.track([[0, [0, 0, 5]], [2, [1, 0, 4]], [3, [1, 0, 4]]])`, then `cam(t)` |
| an arrival with a small overshoot | `K.spring(t - start)` |
| pull back before a jump | `K.windUp(k)` |
| shake after a hit | `K.ring(t - hit)` |
| many things arriving, without the machine-gun rhythm | `K.stagger(i, n, from, to, { bias, jitter })` |
| stop motion | `const s = K.onSteps(t, 12)` for the scene, plain `t` for the camera |
| things that jump: counters, blinks, swapped pictures, typed text | `K.still(t)`, or motion blur shows two versions in one frame |
| a held camera | `K.handheld(t, { amp, calm })`, `calm: 1` while people read |
| something that waits | `K.alive(t, { amp, period, phase })`, a new phase per object |
| timing to the voice | `const B = K.beats(words); B.at('works', 2)`. It stops with an error if the word is not there |
| captions | `const c = B.caption(t, 4)` is empty between phrases, else `c.text` is `[[word, isSpokenNow], ...]`. `4` is the most words at once |
| a coloured piece of paper with a border | `K.cutout(w, h, (ctx) => { /* draw the shape */ }, { border: 7, seed })`, a canvas slightly larger than w by h |
| fibres and blotches over anything | `K.surface(w, h, { seed, blotch, tooth })`, a **see-through** canvas. Fill the colour first, then draw it on top |
| a line that draws itself | `K.pen(ctx, points, { k })` |

Smallest scene with voice, captions and paper:

```js
let B, tex; const g = canvas.getContext('2d');
async function setup() { B = K.beats(await (await fetch('vo/words.json')).json()); tex = K.surface(W, H, { seed: 4 }); }
function draw(t) {
  g.fillStyle = '#d9b26a'; g.fillRect(0, 0, W, H); g.drawImage(tex, 0, 0);
  const k = K.spring(t - B.at('library') + .08);                       // 0 before the word, 1 after, with a small overshoot
  g.fillStyle = '#7c2f1f'; g.fillRect(200, 900 - 500 * k, 400, 260);
  const c = B.caption(t, 4); let x = 80;
  if (c) for (const [word, now] of c.text) { g.fillStyle = now ? '#fff' : '#2a1f1a'; g.fillText(word, x, H - 90); x += g.measureText(word + ' ').width; }
}
```

Motion blur: `--blur 8` for most films, 16 for something that crosses the frame in under 6 frames, 1 for screen recordings.
On stepped scenes only the camera blurs, which is right. Hold the camera calm while text is on screen, or the text blurs too.
