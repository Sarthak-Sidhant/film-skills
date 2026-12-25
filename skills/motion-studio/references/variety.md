# Not the same film again

Without a push, every film from one skill drifts to the same look: dark blue background, one glowing object in the middle,
slow push in, cream text, a logo pop at the end. Three habits stop that.

## 1. Draw a direction before the brief

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/direction.py" "why bread rises" --count 3
python3 "${CLAUDE_SKILL_DIR}/scripts/direction.py" "why bread rises" --seed 4821 --keep
```

It picks look, opening, story shape, camera, light, joins, type, music, ending, colours and lens, and stays away from what
the last films used. Read all lines and ask: does this fight the subject? Change what does, keep at least two choices that
feel unexpected, and write one sentence on why the look suits *this* idea. If the user named a look or has brand colours,
fix those (`--look "clay"`) and let the rest vary.

## 2. Use examples as parts, never as a start

- Do not copy a finished scene and swap the words. Start from `assets/stage.html` and an empty scene.
- From an example you may take a technique (how a paper edge is torn). You may not take its layout, order of beats, camera
  move, palette or jokes.
- Design one thing that only this film can have. If it would fit any subject, it is decoration.

## 3. Compare before you deliver

```bash
python "${CLAUDE_SKILL_DIR}/scripts/check.py" film.mp4 --remember
```

It compares colours, layout over time and rhythm with every remembered film. Above 72% alike it names what to change first.
Low numbers do not prove originality: also put the first frame next to the first frames of your last three films and look.

## Same series on purpose?

A series should be recognised. Keep three things fixed (for example type, caption style, end card) and vary the rest. Write the
three down in the project so the next film keeps them.
