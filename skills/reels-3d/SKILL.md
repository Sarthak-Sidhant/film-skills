---
name: reels-3d
description: Makes short vertical animated reels from code - wordless gags, tiny stories, loops and "why does it do that" explainers - as flat 2D drawings, 2.5D layers or small 3D worlds. Has 217 themes with ideas, from pixel art, crayon, woodcut and matchbox labels to old-console and low-poly. Deals odd idea cards, bans stock AI habits, cuts things open, computes real numbers, makes sound, checks captions and renders an MP4. Use when someone wants a fun or strange reel, a flat 2D cartoon, a low-poly or pixel-art short, an animated joke, a satisfying loop, or a painted 3D explainer for Reels, Shorts or TikTok. Not for promos (promo-film), realistic cinematic shots (motion-studio) or AI-generated clips (ai-shorts).
---

# Reels: flat, 2.5D and small 3D worlds

Goal: 8 to 25 seconds that a person sends to a friend. Everything is drawn by code, so it costs no clip credits and any frame can be fixed.

It does not have to teach anything. A goat blocking an autorickshaw is a complete reel.

## 1. Get an idea that is not the first one

The first idea is the one every other model also has. So:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/deal.py" --about "tea stall"      # three hands of cards. --about is optional
```

Each hand also comes with a **world**: one of 217 themes. Look at a few yourself with `scripts/themes.py` (`--family pixel`, `--find rain`, `42`).

For each hand write **one sentence: who wants what, what goes wrong, what the last picture is.** Then:

- Throw out any sentence that would work with a different place and a different hero. It has no idea in it.
- Tell the user the three sentences and which one you would make. If they said "just do it", make that one.
- Remember the choice: `deal.py --keep 4123`. Its cards rest for a while.

Kinds of idea, how a wordless gag is built, and explainer topics worth making: [references/ideas.md](references/ideas.md).

## 2. No slop

Read [references/no-slop.md](references/no-slop.md) before you write or draw. The short version:

- **One specific thing nobody would invent.** A price on the sign, the moustache, the goat's bell, a crow that hops when it is passed.
- **No voice unless it is needed.** Can it work on mute with no captions? Then leave both out.
- **Somebody in the background has a life of their own.**
- **The end is a picture**, not a lesson. Stop one beat after the turn.
- If there are words, check them: `python3 "${CLAUDE_SKILL_DIR}/scripts/slop.py" script.txt index.html`.

## 3. Pick the world, then build for it

**Start from a theme.** `themes.py 42` prints its colours, its rule for building and an idea. The rule and colours are the theme: keep them.
The idea is public, so everybody has it: change the hero, the place or the ending. `themes.py --keep 42` makes sure it does not come back.

**Do not reach for 3D by habit.** More than half of the themes are flat drawings (`flat=` in their settings) made with `flat.js`. Choose flat for
cartoons, comics, maps, posters, stitching and side-view games. Choose 3D when something has to turn, be cut open, or be walked through.

| 3D look | Good for | Build it like this |
|---|---|---|
| `lowpoly` | animals, vehicles, landscapes, slapstick | few big facets, `facet()`, strong sun, a sky with three colours |
| `pixel` | night, cities, long vertical trips, game jokes | big simple shapes, 12 to 18 colours in `palette`, scene on 15 steps a second |
| `console` | dreams, corridors, slightly wrong places | boxes with few corners, fog, wobbling edges, plain daylight |
| `gouache`, `poster` | objects cut open, how things work | round `turned()` objects, thick walls, warm light |
| `crayon`, `toy`, `dusk` | children's stories, miniature shops, evenings | rounded `block()`, thick handles, visible strokes |

**Changing only the look changes almost nothing.** We tried one scene in seven looks and the painted ones were twins. Shapes, colours, camera
and movement have to belong to the world. How to build in each, and every function in `world.js`: [references/worlds.md](references/worlds.md).

Do not use the look, place or hero of the user's last reel. `check.py --remember` keeps the history.

## 4. Set up

Copy `assets/` (`world.js`, `flat.js`, `kit.js`, `themes.txt`, `lib/`) next to your `index.html`. Needs Python with numpy, Pillow and playwright, plus Chrome and
ffmpeg. If something is missing, ask before you install it. The smallest page is in [references/worlds.md](references/worlds.md).

The page exposes one contract, and every frame depends only on `t`:

```js
window.studio = { width: 1080, height: 1920, fps: 30, duration: 12, ready, seek(t) {}, cuts: view.cuts, hits: [7.15], boxes: () => over.boxes };
```

## 5. Block it out in time, not in detail

1. Write the story times as constants at the top: `STOP = 1.7, HONK = 2.35, HOP = 7.15`. Everything else refers to them.
2. Grey shapes, final camera. Draw 8 to 12 stills:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/shoot.py" index.html --at 0,1,2.5,4 --scale .5 --out out/a`
3. Open the sheet. Could somebody retell it from the sheet alone? If not, fix the staging, not the shading.
4. Only then colours, light, small things. Then look at two frames at full size.

Frame 0 must already show the odd situation. No logo, no fade, no empty road.

Funny is mostly timing: something calm, a hold that is a little too long, then a fast change with no wind-up, then a reaction. Details in
[references/ideas.md](references/ideas.md).

## 6. If it explains something

- One question, one mechanism, 35 to 55 words, and the picture does the explaining. Check the fact in two sources **before** you build.
- Do not animate a guess. Put the real relation in code (pressure to boiling point, length to pitch), let the picture read from it, and
  expose it as `studio.truth(t)`.
- Write `script.txt`: one phrase per line, the important word in `*stars*`. Time it with a free computer voice, then record a real one
  (the voiceover skill, or the user):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/draft_voice.py" script.txt --out vo
python3 "${CLAUDE_SKILL_DIR}/scripts/draft_voice.py" script.txt --words vo/words.json     # after the real recording
python3 "${CLAUDE_SKILL_DIR}/scripts/layout.py" index.html                                # captions cut off, covered, too small, too fast
```

Never publish the draft voice.

## 7. Sound

Wordless reels live on sound. `sfx.py --list` shows what can be made from nothing: horn, bleat, skid, clop, slurp, blip, coin, engine,
crickets, pour and more. Write `cues.json` from the same constants as the picture, then
`python3 "${CLAUDE_SKILL_DIR}/scripts/mix.py" cues.json --out sound.wav`. Leave silence before the punchline. Blur and grain rules:
[references/noise.md](references/noise.md).

## 8. Render and check

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/film.py" index.html --audio sound.wav --out reel.mp4 --blur 6 --grain 1.5
python3 "${CLAUDE_SKILL_DIR}/scripts/check.py" reel.mp4 --remember --cuts 2.9,4.07        # the cuts you planned
```

- `pixel` and `console`: `--blur 1 --grain 0`. Blur and grain destroy clean pixels. For a pixel scene on 15 steps add `check.py --steps 15`.
- 4K: `--scale 2`. Time it first with `--time`.
- Then watch the sheet of the finished file once more and ask the five questions at the end of [references/no-slop.md](references/no-slop.md).

## 9. Hand over

Give the file, the length, and the idea in one sentence. Say what you checked, what you could not (you cannot hear the sound), and what is
still weak. If a face, place or voice could be taken for real, remind the user to switch on the platform's AI label.

## Do not

- Copy a creator's character, caption style, catchphrase or episode. Take a subject from life, not from a feed.
- Use real logos, brands, famous characters or real people.
- Make the joke about someone's caste, religion, body, accent or poverty. The joke is the situation.
- Reuse the examples in this repository as a starting file. They show technique.

All tools: [references/tools.md](references/tools.md).
