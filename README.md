# Goku Explains sound library

A permanent, searchable library of real recordings, plus a tool that picks, varies, layers and places them for each video. It also remembers what was used so videos don't repeat.

Needs Python 3 with `numpy`, and `ffmpeg` on the PATH.

## For AI assistants (ChatGPT, Claude, Codex)

This repo is the Goku Explains sound library. To pick sounds for a video:

1. Read `catalogue.csv`. One row per sound: `id`, `file` (path in this repo), `category`, `duration_s`, `lufs` (loudness), `intensity` (1 subtle to 5 huge), `emotion`, `movements`, `tags`, `notes` (original title and source URL).
2. Use the 10 categories: anime_impacts_powerups, cartoon_movements, comedic_reactions, money_transactions, footsteps_clothing, ambience, cinematic_tension, transitions, object_interactions, awkward_unexpected.
3. Reuse the layered recipes in `scene_recipes.json` for recurring moments (Goku pointing, Krillin gravestone, salary rise, BMW reveal, training montage, fourth-wall breaks).
4. Write a cue sheet (format below) and run `python sfxlib.py render cues.json` to build the SFX and music stems. The rules (no repeats, cool-down, pitch variation, protected signature sounds) are applied automatically.
5. Every file in `library/freesound_cc0/` is CC0 (public domain, no credit needed). `library/freesound_cc0/SOURCES.csv` links each one to its Freesound page.

## Folder layout

```
goku-sfx/
  sfxlib.py            the tool
  catalogue.csv        every sound: category, length, loudness, intensity 1-5, emotion, tags, licence, usage
  usage.csv            which sound went into which video, and when
  signatures.json      sounds reserved for recurring jokes
  scene_recipes.json   layered recipes for recurring moments (pointing, gravestone, BMW reveal...)
  SOURCES.md           where each pack comes from and its licence rules
  library/             the actual audio (NOT committed to GitHub)
  renders/             the stems the tool builds for each video
```

## Everyday use

```bash
# 1. add a downloaded pack (splits multi-take files into separate sounds first)
python sfxlib.py ingest library/sonniss_gdc2026 --source sonniss_gdc2026 --licence sonniss-royalty-free --split-takes
python sfxlib.py ingest library/freesound_cc0   --source freesound --licence CC0
python sfxlib.py stats                                    # progress against the 1,300 target

# 2. find sounds
python sfxlib.py search --category money_transactions --intensity 3-5 --max-dur 2
python sfxlib.py search --tags crow
python sfxlib.py pick   --category comedic_reactions      # one pick, following the anti-repetition rules

# 3. reserve signature sounds for a recurring joke
python sfxlib.py sign goku_rage a1b2c3d4 e5f6a7b8

# 4. build a video's SFX + music stems from a cue sheet, then drop them into CapCut
python sfxlib.py render ep08_cues.json                    # writes renders/ep08_sfx.wav and ep08_music.wav
```

## Cue sheet (`ep08_cues.json`)

```json
{
  "video": "ep08",
  "duration": 62,
  "cues": [
    {"t": 0.0,  "music": {"tags": ["jazz"]}, "until": 14.2, "stop": "hard", "gain_db": -18},
    {"t": 3.1,  "layers": [{"tags": ["fabric"]}, {"tags": ["glove"]}, {"category": "cartoon_movements", "max_dur": 0.7}]},
    {"t": 14.2, "signature": "goku_rage"},
    {"t": 20.5, "query": {"category": "money_transactions", "tags": ["register"]}, "gain_db": -6}
  ]
}
```

Cue options: `id` (exact sound), `query` (category / tags / intensity "2-4" / max_dur / emotion), `layers` (number, or a list of queries to stack), `signature`, `gain_db`, `pan` (-1 left … 1 right), `vary` (random pitch and speed in semitones, default ±1.5, 0 = off), `max_len`.
Music: `music` (query or id), `until`, `stop` (`hard` = dead stop for a joke, `fade`), `fade_in`.

## Built-in rules

- **No repeats in a video.** A sound is used at most once per video, unless it's a signature.
- **Cool-down.** Sounds used in the last 3 videos are skipped (`--cooldown N` to change). The rule relaxes only when nothing else matches.
- **Least-used first.** Picks lean towards sounds used less often.
- **Variation.** Each placement gets a small random pitch and speed shift, so a reused sound never sounds identical.
- **Layering.** One moment can stack several complementary recordings.
- **Signatures are protected.** Reserved sounds never come up in random picks, and they always play unvaried, so the joke sounds the same every time.
- **Repeatable.** The same cue sheet gives the same result (seeded by the video name), so a re-render doesn't reshuffle the edit.
- Output stems keep 1 dB of headroom and never clip.

## Notes

- Categories are guessed from the UCS filename codes used by Sonniss and BOOM (`WHSH…`, `FEET…`, `AMB…`) plus keywords. Fix any mistakes directly in `catalogue.csv`. Use the `notes` column for extra search words, such as "perfect for Vegeta smugness".
- Intensity (1-5) is measured from loudness and attack, so treat it as a starting point.
- On Windows, run the commands with `py sfxlib.py …` from this folder.
