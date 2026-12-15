# Never Rich, part 2: animation brief (for ChatGPT / Codex)

Claude has prepared this folder. Your job (ChatGPT) is the animation and the render. Claude does the sound effects afterwards, so **render with the voiceover only: no sound effects, no music.**

## Files in this folder

| File | What it is |
|---|---|
| `voiceover.mp3` | Final voiceover, 4:23.5 (263.5 s), already levelled to -16 LUFS. Don't edit or re-time it. |
| `phrases.csv` | 90 phrases cut at the voiceover's pauses: start, end, length. Cut shots on these boundaries. |
| `SHOTS.md` | Shot-by-shot plan: 94 shots timed to the voiceover. |
| `captions.srt` | Word-synced captions (193 lines). |
| `script.txt` | Script with delivery tags. `word_timings.json` has every word's start and end. |
| `../style_refs/` | 16 stills from part 1. Match these exactly. |
| `../cues.json` | Part 1's sound plan (for reference only). |

## Style: match part 1 exactly

- **Format:** 1920x1080, 30 fps, H.264, the voiceover as the only audio track.
- **Look:** flat 2D cartoon, thick black outlines, no gradients on the characters. The characters are round white heads with simple faces. Goku has the spiky black hair and orange/blue gi. "YOU" wears a teal shirt with "YOU" on it.
- **Sets:** warm pastel living room (sofa, window, framed pictures), boss's office, a street, and a whiteboard in front of a city window for the maths. Plain cream or white backgrounds for close-ups.
- **Numbers:** a whiteboard or floating text in a bold condensed font. Money is **green**, minuses and costs are **red**, labels are dark navy. Tags like "CAR -$500" are cream cards with a black outline.
- **Captions:** bottom centre, white bold rounded font with a black outline, 3 to 6 words at a time, synced to the voice. Key numbers and punchlines are in **yellow**.
- **Pacing:** a new shot every 2 to 3 seconds. Use a punch-in close-up with orange speed lines whenever Goku gets angry or emphatic, and confetti with a yellow burst for wins.
- **Running jokes:** Dragon Ball references (Krillin's grave, the Hyperbolic Time Chamber, the Tournament of Power, villains 1,000x stronger), deadpan Goku, "YOU" sweating.

## Hand-off

1. Render to `never_rich_part2.mp4`. Don't commit the MP4 to GitHub, because the file limit is 100 MB. Give it to Ricarlo, who passes it to Claude.
2. Claude adds the sound effects from this library and joins part 1 and part 2 into the final video.
