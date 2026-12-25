---
name: ai-shorts
description: Plans and finishes short vertical stories made with AI image and video generators - original cast, script, consistent shot prompts, voice, and an edit cut to the voice with captions. Mixes a story engine with a visual world so each series has its own identity. Use when someone wants an AI-generated short, faceless channel video, animated story, mini-series or story ad and will generate the clips in a tool such as an image or video model. Not for films built from code (motion-studio, promo-film) and not for editing real people's footage.
---

# AI shorts

Goal: a 15 to 60 second story people finish, made of clips that look like one film.

You write the plan and the prompts. The user (or a connected generator) makes the clips. Then you cut them to the voice.

## 1. Two choices, not a template

A short is an **engine** (why people keep watching) in a **world** (what it looks like). Pick one of each, on purpose from
different corners. [references/engines.md](references/engines.md) has eight engines, [references/worlds.md](references/worlds.md)
ten worlds and how to invent more.

Offer three pairs in one line each, with a different first image, and say which you would make. If the user says "just do it", take
yours. Before you offer, look at what this user made last and avoid that pair.

Ask in the same message only for what is missing: subject, a story or an ad (and for what), length, which generators they have.

## 2. Originals only

- Invent the cast, the place and one signature object. Write them down in `bible.md` with exact words, and paste those same words
  into every prompt.
- No real people, no known characters, brands or logos, no "in the style of [artist, studio or channel]". Describe what you
  want to see instead: line, light, colour, texture, lens.
- True stories: check them in two places, change nothing that matters, and do not invent quotes or pictures of real people.
- No sexual content, no children in danger played for shock, no medical or money promises.

## 3. Script

- About 2.5 spoken words a second. 30 s is 75 words, 45 s is 110.
- The first line and first image open one question. The last 4 seconds answer that question and nothing else.
- One line of voice for one shot. Lines of 4 to 14 words, uneven lengths.
- Concrete beats clever: "eleven days", "a borrowed coat", "the third stair".
- Read it without the pictures, then look at the shot list without the words. Each should make half sense. Together, all of it.

Show title, script and shot list and wait for a yes before writing all prompts, unless told to go ahead.

## 4. Pictures that belong together

Order: **cast sheet, place plates, key frames, then movement.** Prompt patterns: [references/prompting.md](references/prompting.md).

1. Cast sheet: each character front, side, back, three expressions, plain background.
2. Place plates: each location empty, with its light.
3. One still per shot, made from sheet and plate as references. Put them all in one contact sheet and fix the odd ones **now**.
4. Only then animate each still: one action, one camera move, 3 to 6 seconds.

Vary size on purpose: never three medium shots in a row. Plan at least one extreme close-up, one wide, one shot without people.

Generate small and cheap first. Reject a clip for: changed face or clothes, melting hands, text that appears by itself, a drifting
camera nobody asked for, movement that starts only in the last second.

## 5. Voice and cut

Record the voice as one take (the `voiceover` skill does this and gives `words.json`). Then list the shots with the line each covers:

```json
{ "size": [1080, 1920], "fps": 30, "words": "vo/words.json", "tail": 1.2,
  "shots": [ {"clip": "clips/01.mp4", "line": "The lighthouse had been dark for eleven days."},
             {"clip": "clips/02.mp4", "line": "Then somebody left a loaf on the step.", "from": 0.8} ],
  "captions": {"font": "/path/to/font.ttf", "size": 74, "y": 0.72, "words": 3, "color": "#ffffff", "now": "#ffd34d"} }
```

```bash
python "${CLAUDE_SKILL_DIR}/scripts/cut.py" plan.json --out picture.mp4
python "${CLAUDE_SKILL_DIR}/scripts/mix.py" cues.json --out sound.wav
ffmpeg -nostdin -y -i picture.mp4 -i sound.wav -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart short.mp4
python "${CLAUDE_SKILL_DIR}/scripts/check.py" short.mp4 --remember
```

`cut.py` starts each shot just before its line, matches colour between clips a little, adds one shared grain over all of them, and says
which clips are too short. One grain over everything is what makes clips from different runs feel like one camera: leave grain out of
the generation prompts.

- Hard cuts. A cut lands 2 to 4 frames before the word.
- Real sounds for what we see, one bed per place, music under it. Let one moment be quiet.
- Look at the first frame of every shot. Look at every cut.

## 6. Hand over

The film, the plan, `bible.md` for the next episode, titles (three, no clickbait the film does not keep), a post text, and what
is still weak. If the platform or the law where it is posted asks for an "AI-generated" label, remind the user to set it.

For a series: keep cast, world, caption style and one ritual. Change the engine every few episodes.
