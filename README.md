# Film skills

Five skills that let Claude make short films: cinematic shots, promos, odd little animated reels, AI-video shorts and voiceovers.
Films are made fresh each time. There are no templates in here to fill in.

| One idea, "a kettle boils" | in three directions | |
|:-:|:-:|:-:|
| ![Cut paper kettle and a cat](docs/kettle-paper.webp) | ![Technical drawing of a kettle](docs/kettle-drawing.webp) | ![Clay kettle](docs/kettle-clay.webp) |
| cut paper | technical drawing | clay |

| Reels in small worlds | from `reels-3d` | |
|:-:|:-:|:-:|
| ![A goat does not move for an autorickshaw](docs/reel-goat.webp) | ![A chai seller pours from very high up](docs/reel-chai.webp) | ![A pressure cooker cut open](docs/reel-cooker.webp) |
| low-poly, no words | pixel art, no words | painted, explains one thing |

## 217 themes

[![Twelve of the 217 themes](docs/themes-banner.webp)](THEMES.md)

Each theme has colours, a rule for building it and an idea nobody asked for. 129 are flat drawings, the others are 2.5D or small 3D worlds.
The pictures are quick automatic swatches, not finished reels. [See all 217](THEMES.md).

## The skills

| Skill | Ask for | You get |
|---|---|---|
| [motion-studio](skills/motion-studio/SKILL.md) | "a 10 second film of a paper boat in a gutter" | a film from code: 3D, HTML motion, physics, sound. Has 18 ready briefs |
| [promo-film](skills/promo-film/SKILL.md) | "a 30 second promo for my site" | a promo with voice, captions and sound, in one of eight looks |
| [reels-3d](skills/reels-3d/SKILL.md) | "a fun low-poly reel about a goat" | a wordless gag, tiny story, loop or explainer as a flat drawing, in 2.5D or in a small 3D world, with sound. Has 217 themes |
| [ai-shorts](skills/ai-shorts/SKILL.md) | "a short story video, I use an image and a video model" | script, original cast, prompts, and the clips cut to the voice |
| [voiceover](skills/voiceover/SKILL.md) | "make a voiceover for this script" | one natural take with word times (needs an ElevenLabs key) |

## Install

```bash
./install.sh
```

This copies the skills to `~/.claude/skills`. A skill you already have under the same name is kept; add `--replace` to swap it (the old one is
moved to a backup folder). To install only some: `./install.sh voiceover`. On claude.ai, zip one folder from `skills/` and upload it.

You also need Python 3.9 or newer, [ffmpeg](https://ffmpeg.org), and for films made from code Chrome plus:

```bash
pip install numpy pillow playwright
```

## Why the films do not all look the same

- `direction.py` draws look, opening, story shape, camera, light, joins, type, music, ending and colours, and avoids what your last films used.
- The look sheets describe materials and mistakes, never a layout, a story or a palette.
- `check.py` measures how alike a new film is to your earlier ones and says what to change. The history stays on your computer, in `~/.film-skills`.

- `deal.py` in reels-3d deals idea cards (place, hero, turn, one thing you must do and one you may not) and rests the cards you used.
- `themes.py` deals themes. A theme you used does not come back, and its family rests for three reels.
- `slop.py` finds the usual machine habits in a script or page. It cannot find a dull idea; five questions in [no-slop.md](skills/reels-3d/references/no-slop.md) are for that.

## How noise, motion and sound are handled

- **Motion blur** mixes several moments of each frame in linear light. Things that jump, like counters and stop-motion steps, stay clean.
- **Grain** goes on last, 24 new patterns a second, strongest in the midtones. Texture stays on the object, camera sway uses smooth noise.
  The rules are in [noise.md](skills/motion-studio/references/noise.md).
- **Movement** comes from [kit.js](shared/kit.js): springs, camera paths that never overshoot a hold, uneven staggering, timing by spoken word.
- **Sound** effects are made from nothing, repeats differ, music gives way to the voice, loudness is set for phones.
- **Checks** look for flashing, stutter, one-frame glitches, frozen grain, clipping and holes in the sound.

Same moment in, same picture out: every frame can be drawn again exactly.

## Change things

Edit the shared tools in `shared/` only. Each skill carries its own copy, so that it works alone:

```bash
python3 tools/sync.py
```

Before you push, look for keys, personal paths and broken links:

```bash
python3 tools/scan.py
```

To see an example move, start a server in this folder and open for example `examples/kettle-paper/` or `examples/goat-lowpoly/`:

```bash
python3 -m http.server 8000
```

The examples show technique. Please do not use them as a starting point for your own film; that is how everything ends up looking the same.

## Limits

- Claude sees frames but cannot hear. Listen once before you post.
- A 30 second film takes minutes to render, more with heavy 3D.
- `voiceover` sends your script to ElevenLabs and uses your credits. The other skills run on your computer.
- The likeness check compares colour, layout and rhythm. It cannot tell you if an idea is original.

## Licence

[MIT](LICENSE). `reels-3d` includes three.js, also MIT.
