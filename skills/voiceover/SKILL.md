---
name: voiceover
description: Makes a natural AI voiceover with ElevenLabs. Writes or fixes the script for speaking, records the whole script in one take several times, compares the takes with numbers, picks one, lengthens pauses without audible cuts, sets loudness and gives word times for captions. Use when the user asks for a voiceover, narration, voice track, "make the voice better", a wrongly pronounced word, or a narrated video needs its voice. Not for music, sound effects, cloning a real person's voice, or cleaning up a recording.
---

# Voiceover

Goal: a voice that sounds like a person explaining something, with no stitches, no acting and every word right.

Order: **script, takes, choose, finish, check in the mix.** Time the picture to the finished voice, not the other way round.

## Rules

- **One request for the whole script.** Never make lines separately and join them. The tone jumps at every join and people hear it.
- **No emotion tags, no style setting, no speed changes.** Interest comes from the facts and their order.
- **To fix a word, respell it and record the whole script again.** Never patch a word into a take.
- **Pauses may only get longer, and only inside silence.** Never cut a pause shorter.
- You cannot hear it. Say so, report the numbers, and ask the user to listen once.
- Choose the voice and the take yourself. Do not hand the user a list of samples or ask them to record.
- Every take costs credits. Say how many characters times how many takes before a big run.
- The key is in `~/.elevenlabs_key` or `ELEVENLABS_API_KEY`. Never print it, or copy it into a project or a skill.
- Do not clone or imitate a real person.

## 1. Script

Write `script.txt` as plain sentences you could say to a friend. Blank line between paragraphs: that gives a natural longer pause.

- About 165 to 175 words a minute with the default voice. 30 s is about 80 words, 60 s about 165, 90 s about 250. Leave room for pauses.
- One idea per sentence. Mix short and long ones.
- Cut trailer lines: one-word punchlines, "But here's the thing", "Not X. Y.", questions that only build suspense.
- Check every number and claim against its source before recording. A wrong fact means a new recording.
- Spell things the way they are said: [references/say-it-right.md](references/say-it-right.md).
- Keep a second, normal spelling for captions ("14 lakh", "example.org"). The spoken spelling never goes on screen.

## 2. Takes

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/takes.py" script.txt --takes 4 --risky laakh,jeevan
```

Needs Python 3, ffmpeg and internet access. Writes `vo/take_N.mp3`, `vo/take_N_stt.json` (heard words with times) and a report.
Run again with `--first 5` for more takes. `--report` compares takes already on disk and costs nothing.

Defaults: model `eleven_v4`, stability 0.5, similarity 0.8, speed 1, and an Indian English library voice that has worked well. It is a
starting point, not a house voice: for another accent, language or character pass `--voice` and `--lang`, and test one paragraph
first. Do not give every film the same voice unless it is a series.

## 3. Choose

Drop a take that has any of these, in this order:

1. a word missing, added or changed ("only in this take" in the report)
2. a pause in the middle of a phrase
3. a voice that gets quieter or faster from start to end
4. a pace far from the others

Between the takes left, pick the one with steadier pitch and clear pauses after full stops. The report
says when takes are too close to call, which is common: then go by the pauses and the risky words.
Four takes is enough for a clean minute. If all four fail at the same place, the script is the problem: rewrite that sentence.

**Pronunciation is the blind spot.** Transcription writes the right word even when it was said wrong ("Julie" for July
came back as "July"). `--risky` cuts each word out alone and prints what it sounds like and how long it lasts. A stretched
vowel shows as a longer word than in other takes. Short words are often misheard alone, so use this as a hint, not proof.
Tell the user which words to listen for.

## 4. Finish

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/finish.py" vo/take_2.mp3 --start 0.5 \
  --pause "inside.=0.9" --pause "library.=0.25" --out vo/voice.wav --words vo/words.json
```

- `--pause "word=seconds"` adds silence after that word, at the quietest point before the next one. Same word twice: `"works.#2=0.4"`.
- It refuses when there is no real silence there. Pick another place. Do not force it.
- `--start` is silence before the first word. `--lufs -16` sets loudness for a voice used alone.
- `words.json` holds `[word, start, end]` on the finished track. Use it for captions and to time the picture. The words are
  what the transcriber heard, so correct the spelling for the screen.

## 5. In the mix

- Voice about 6 to 10 dB above the music while speaking. Music drops under speech slowly, not word by word.
- No music with a melody or vocals under the voice.
- Whole mix near -14 LUFS, true peak at or below -1 dB.
- Transcribe the final mix and compare it with the script. A word that is lost there is masked: lower what covers it.

## 6. Hand over

Give the file, its length, which take and why, the words to listen for, what was checked, and the credits used in characters.
If the user says it sounds wrong, ask nothing first: read [references/fixes.md](references/fixes.md), fix the cause, record again.
