# Noise: five kinds, five places

"Add some noise" ruins as many films as it saves. Each kind has one job and one place in the pipeline.

| Kind | Job | Where it is added | How often it changes |
|---|---|---|---|
| Surface texture (paper tooth, plaster, brushed metal) | says what a thing is made of | baked into the object while loading: `K.surface`, `K.cutout`, or a shader in the object's own space | never. It sticks to the object and moves with it |
| Hand-made boil (clay, chalk, cut paper) | says a hand touched it | geometry or texture seed | 6 to 12 times a second, on the same steps as the scene |
| Film grain | binds the layers together, hides colour bands | the very last step, after motion blur: `film.py --grain` | 24 times a second, whole frame, not attached to anything |
| Movement noise (sway, wind, a hand holding a camera) | stops things looking parked | `K.noise1`, `K.fbm1`, `K.handheld` with time as input | smoothly. Never a new random number per frame |
| Sound bed (room, wind, rain) | stops silence between effects | under the whole mix, about -48 dB: `"room"` in cues.json | loops with a cross-fade |

## Mistakes and what they look like

| You see or hear | Cause | Fix |
|---|---|---|
| dirt on the lens that stays put while the camera moves | grain drawn once, or texture in screen space | grain in `film.py`; texture in object space |
| the texture swims over a moving object | noise uses screen or world position | use the object's own coordinates |
| everything trembles | a random number per frame drives a position | smooth noise, under 3 Hz for things, under 1 Hz for cameras |
| grain gone after export | added before motion blur, or finer than 1.3 px, or bitrate too low | let `film.py` add it; keep `--grain-size 1.5`; do not raise `--crf` above 18 |
| grey, foggy blacks | grain equally strong everywhere | `film.py` already fades it out in black and white |
| rings in a soft gradient | no grain and no dither | `--grain 1` is enough |
| shimmering edges and fine lines | detail smaller than a pixel | draw it larger, or blur textures with distance |
| hiss that starts and stops | each effect carries its own noise | one room bed under everything, effects cut tight |
| the same rustle again and again | one file reused | `mix.py` makes a new take each time; for your own files add 2 or 3 takes |

How much grain: flat design 1 to 1.5, most films 2 to 3, a deliberate old-film look 3.5 to 4.5. Check at 100% on a phone:
you should notice it only when you look for it. `check.py` reads the level and tells you if it stands still.
