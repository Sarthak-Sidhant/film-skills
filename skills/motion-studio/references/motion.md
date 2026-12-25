# Motion

Stills judge the picture, numbers judge the motion, a strip judges the feeling. Use all three.

## Run it

```bash
python "${CLAUDE_SKILL_DIR}/scripts/shoot.py" index.html --probe out/probe.json --repeat 1.37 --loop
python "${CLAUDE_SKILL_DIR}/scripts/motion.py" out/probe.json
python "${CLAUDE_SKILL_DIR}/scripts/shoot.py" index.html --strip 2.4 --out out/hit
```

Drop `--loop` when the film does not loop, or the seam check will fail for a good reason.
`heroSize` in `window.studio` (or `--size`) is needed for the slide limit. Use the same unit as the probe points.

What to probe: the hero's centre, everything that touches something, the camera, and the camera's look-at point.
Probe a **foot at the sole**, not at the ankle. Probe the drawn position, after every offset and shake.

## Read the numbers

| motion.py says | Usual cause | Do |
|---|---|---|
| sudden change, near a landing | it stops dead | a real hit: put the second in `hits`. Not a hit: ease into it |
| sudden change, at the start of a move | ease-out with no ease-in | wanted snap: list it. Heavy thing: ease in over 4 to 10 frames |
| sudden change, one frame, nothing planned | two clips joined, angle passing 360, a rounded index, a missing frame | plot that point for 10 frames on each side |
| motion jumps at the loop seam | same place, different speed | use whole periods: `sin(2 * PI * n * t / duration)` with whole `n` |
| ends away from where it started | it travels | fine only if another copy enters in the same place |
| contact slides | the foot is moved by the body | solve the leg from a locked foot, move the body over it |
| contact slides at the end only | the contact window is too long | end it when the heel lifts |
| shakes | noise sampled per frame | sample smooth noise in time, or lower its frequency to under a quarter of the fps |
| nothing measurable happens at a hit | the hit is too weak, or the wrong point is probed | make it bigger or take it off the sound list |

`--repeat` fails: look for `Math.random`, `Date`, `+=` inside `seek`, a physics step inside `seek`, a trail that
reads the last frame, textures that were still loading. The script tells you when `seek` called the first two.

`--loop` passes on SSIM but prints LOOK: a small bright object jumps. SSIM hides it, a viewer does not.

The checker finds jumps in speed. It cannot tell you that a smooth move is boring, too slow or has no weight.

## Weight

- Falling is not a matter of taste: `y = 4.9 * t * t` metres. 1 m takes 0.45 s, 20 cm takes 0.2 s. If a fall
  looks wrong, check the size of the scene first.
- Heavy things start late, move steadily, stop late and settle once. Light things start at once and flutter.
- Bounce height falls by the same share each time: steel on stone keeps about half, wood a fifth, a sack nothing.
- Something that hits must change something: dust, a dent, a neighbour that jumps, the camera by a few pixels.
- What hangs follows later: rope, cloth, hair, cable. Later by 2 to 6 frames, and it overshoots.
- A body leans before it walks. The weight is over the standing foot before the other one lifts.

## Timing at 60 fps

| Thing | Frames |
|---|---|
| Hit, snap, click | 1 to 3 |
| UI element arrives | 14 to 24, overshoot under 6% |
| Hand takes something | 25 to 40, with 6 to 10 of wind-up |
| Title readable | 18 per word, at least 60 |
| Camera move | the whole shot, or start and stop inside it with 30 or more frames of ease |
| Hold after the last hit | 60 to 150 |

Slow in, fast through the middle, slow out is the default for things with muscles or motors. Straight constant
speed is right for belts, trains, credits and slow cameras.

## Judge a strip

Eight frames around the hit, in a row:

1. The gaps between positions grow before the hit and are smallest just after it.
2. One frame shows the contact. If none does, move the hit onto a frame.
3. The frame after the contact is different in more than position: squash, tilt, dust, light.
4. By frame 6 to 8 something has started to settle.

Motion blur: average 8 to 16 `seek` moments spread over half a frame (180 degree shutter), then take that as the frame.
It costs that many times more. Use it for fast objects at 24 and 30 fps, skip it for UI and for 60 fps.
