---
name: promo-film
description: Makes a finished 15 to 60 second promo or explainer film for a website, app, dataset, service or cause, with voice, captions, music and effects, built from code. Eight looks (cut paper, technical drawing, clay, one unbroken 3D shot, paper atlas map, broadcast studio, ink figures in a lit world, see-through model) and a direction step so no two films look alike. Use when someone asks for a promo, reel, short, launch or explainer video about a real product or its numbers. Not for editing existing footage or for AI video generators.
---

# Promo film

Goal: someone who has never heard of it understands one useful thing about it, and remembers the name.

You build one page that draws any moment `t`, then film it. No template to fill in: each film gets its own scene.

## 1. Find the one thing

Open the real product (site, app, data) and use it like a visitor. Write `facts.md`: each claim, where it is shown, and the date.

- **Only claim what you can point to.** No invented numbers, users, reviews, awards or partners. Numbers that change: round
  them down and say "more than".
- Do not single out a real person, school, hospital or company in a bad light, even when the data does. Use a made-up,
  clearly marked example.
- Official emblems and other people's logos stay out. Names in plain text are fine.
- Pick **one** thing it does that changes what a person does next. Everything else is for another film.

Ask only for what you cannot find: which product, language, where it will be posted, brand files. One message.

## 2. Direction, then story

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/direction.py" "what the product does, in five words" --count 3
```

Choose with the table, then fix the look and let the rest vary: `--look "clay" --seed N --keep`.

| Look | Strong for | Weak for |
|---|---|---|
| [cut paper](looks/cut-paper.md) | families, everyday choices, warmth | urgency, big data |
| [technical drawing](looks/technical-drawing.md) | how something is measured or built | emotion |
| [clay](looks/clay.md) | friendly tours of features, objects | small text, exact numbers |
| [one unbroken 3D shot](looks/one-shot.md) | scale, many becoming one | step by step instructions |
| [paper atlas map](looks/atlas-map.md) | places, coverage, comparisons | anything without geography |
| [broadcast studio](looks/broadcast.md) | fresh data, playful urgency | quiet or sad subjects |
| [ink figures in a lit world](looks/ink-figures.md) | a person with a problem, jokes | long lists of facts |
| [see-through model](looks/see-through.md) | what is inside a building or machine | abstract services |

Other looks from the direction card are welcome: write your own look sheet first, with the same headings.
Read **only** the look you use. It gives materials and mistakes. It does not give you a story, a layout or a palette.

Story shapes, script rules and the numbers for length: [references/story.md](references/story.md).
Show the script to the user before you spend anything on a voice.

## 3. Voice first

Record the voice before you time the picture. Use the `voiceover` skill if it is installed. You need a WAV and
`words.json`: `[["word", start, end], ...]`. No voice? Make words.json by hand from the beat times.

## 4. Build the scene

Copy `assets/stage.html` as `index.html` and `assets/kit.js` next to it. Set size, fps and `duration` (last word + 2 to 3 s).

```js
import * as K from './kit.js';
const B = K.beats(await (await fetch('vo/words.json')).json());
const show = K.spring(t - B.at('toilets') + .08);     // lands on the word, and stops with an error if the word is gone
```

- **Every beat hangs on a word**, never on a typed second. A new voice take then re-times the whole film.
- `seek(t)` depends on `t` only: seeded chance, no clocks, no memory of the last frame.
- Build textures once while loading. Aim for under 0.25 s per frame.
- Something always moves, but only one thing asks to be looked at.
- Real screens of the product: record or capture them yourself, show them large enough to read, and hold 1.5 s or longer.
- Text zone on 1080x1920: x 60 to 1020, y 220 to 1600. Captions never cover a face or the number being talked about.

## 5. Look, fix, repeat

```bash
python "${CLAUDE_SKILL_DIR}/scripts/shoot.py" index.html --stills 8 --out out/look1
python "${CLAUDE_SKILL_DIR}/scripts/shoot.py" index.html --strip 4.2 --out out/hit
```

Three rounds at least. Open the sheet, then two frames at full size. Name the three weakest things, fix the worst, look again.
Check: frame 0 works as a poster, nothing clipped, nothing overlapping, every number equal to `facts.md`, spelling.

## 6. Sound, film, check

List the hits in `cues.json` (format: `mix.py --help`). Few and exact beats many.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/mix.py" cues.json --out sound.wav
python "${CLAUDE_SKILL_DIR}/scripts/film.py" index.html --audio sound.wav --out film.mp4 --grain 2
python "${CLAUDE_SKILL_DIR}/scripts/check.py" film.mp4 --remember
```

`film.py` adds motion blur and then grain. Do not draw grain or blur in the page as well. How to keep noise, texture and shake
apart: [references/noise.md](references/noise.md). Fix every FAIL. If `check.py` says the film is too much like an earlier one,
change what it names.

## 7. Hand over

The file, length and size, where each claim comes from, what is made up for the film, what you checked, the weakest spot, and one
line asking the user to listen once, because you cannot hear.
