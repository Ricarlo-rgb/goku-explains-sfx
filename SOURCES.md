# Where the sounds come from, and the rules for each

Budget stage 1: £0. Buy specialist packs only when the catalogue shows a gap.

| Source | Cost | Licence in one line | Fill these categories | Folder |
|---|---|---|---|---|
| Sonniss GDC 2026 bundle (gdc.sonniss.com) | Free | Royalty-free, commercial use, no attribution. Can't share the raw files. | impacts, ambience, cinematic tension, transitions, objects, vehicles | `library/sonniss_gdc2026` |
| Freesound (freesound.org), **CC0 only** | Free | CC0 = no conditions. Skip CC-BY and anything marked NonCommercial | cartoon reactions, awkward sounds, money, odd real-world recordings | `library/freesound_cc0` |
| Kenney audio packs (kenney.nl) | Free | CC0 | UI pops, small impacts, game-style effects | `library/kenney` |
| BOOM Library free packs | Free | Commercial use OK in videos *combined with voice/visuals*. No sharing files; no AI training | one-off pro samples | `library/boom_free` |
| **Our own recordings** (phone + quiet room) | £0 | We own them outright | fabric snaps, chair creaks, page rips, mic handling, keys, coins | `library/original_recordings` |
| BOOM TOONS ($269), A Sound Effect anime packs | Paid, later | Same rules as BOOM free; ASE also bans AI training and sound-only videos | cartoon comedy and anime-specific power-ups, if the free ones fall short | `library/boom_toons` etc. |

## Rules that apply to every paid or free library

1. **Audio files never go on GitHub or any shared drive.** `library/` is in `.gitignore`. Only the catalogue (names, measurements, tags) is committed.
2. **Every video must have voice or visuals on top.** BOOM and A Sound Effect forbid videos that are mainly sound, such as SFX collages or ambience-only videos.
3. **No AI training.** BOOM and A Sound Effect ban using their files to train or build AI models. Having Claude *pick and place* sounds is fine. Uploading their files into an AI sound or music generator as reference material is not.
4. Keep each pack's licence PDF in its folder (Sonniss puts one in the download). Record the licence in the `--licence` field when ingesting.
5. Freesound: filter to **Creative Commons 0** only. Downloading original-quality files needs a free account, and their API allows 500 downloads a day.

## Signature sounds

Make the recurring-joke sounds (Goku's rage, the fourth-wall break, the money moment) from **our own recordings, or layered from several sources**. Anyone can download a single Sonniss or Freesound file, but nobody else can have our own recording or our particular stack of layers. That's what makes the audio recognisable as ours.

## Music (separate from SFX, same catalogue, category `music`)

| Source | Cost | Note |
|---|---|---|
| YouTube Audio Library (YouTube Studio → Audio library) | Free | Cleared for monetised YouTube. Some tracks need a credit line, so check the licence icon |
| Kevin MacLeod / incompetech | Free | CC BY: put the credit in the description |
| Freesound CC0 loops | Free | Good for "ridiculous elevator music" stings |
| Epidemic Sound / Artlist | Monthly fee | Only if the free beds get repetitive; covers Content ID |

Moods to tag with: `japanese_jazz`, `mischief_orchestral`, `slice_of_life`, `funk_bass`, `battle_orchestral`, `detective_suspense`, `elevator_ridiculous`.
Avoid "free" music from random uploads: Content ID claims can take a video's revenue.
