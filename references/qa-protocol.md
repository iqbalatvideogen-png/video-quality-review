# QA protocol (detail)

## 1. Order of work and time budget (10-minute video)

| Step | Time | Tool |
|---|---|---|
| Readcheck of scene sources (code-rendered) | 1-2 min per scene | `deterministic-canvas-engine/scripts/readcheck.py --aspect both` |
| Automated probes (both aspects) | 2-4 min machine time | `qa_check.py` |
| Art-direction gate | 10 min | frame grabs (yellow caption band) + one watch per act |
| Frame grabs + contact sheet | 1 min | `frame_grabs.py` |
| Fact pass | 15-25 min | ledger + script + frames |
| Caption pass | 10 min | srt + final audio |
| Watch-through + phone pass | 15 min | player |
| Continuity + rights | 10 min | contact sheet + credits |
| Report | 10 min | template |

Do the cheap automated checks first: a black-frame or loudness FAIL usually means a re-render, which invalidates manual notes on timing.

## 2. Fact pass procedure

1. Extract every factual unit from the final narration: numbers, dates, names, quotes, causal claims ("X caused Y"), superlatives ("largest", "first").
2. Extract every on-screen fact from the frame grabs and scene sources: chart values, labels, map names, dates, units.
3. For each unit, find the ledger row. Required: status `verified`, source URL, and the same number/unit/rounding. "About 40%" on screen when the ledger says 38.6% is fine if the narration says "about"; "40%" alone is a WARN.
4. Check context drift: a true number used for a different year, region or population is a FAIL.
5. Quotes: exact wording and attribution; paraphrases must not be shown in quotation marks.
6. Reconstructions, simulations and AI-generated visuals of real events carry an on-screen label ("Illustration", "Reconstruction") at least the first time they appear.
7. Charts: axis starts at zero for bar charts unless clearly marked; units shown; source line on screen or in the description.

Record each unit in the report's fact table: time, claim, ledger row, status.

## 3. Caption pass procedure

- Source of truth is the final audio. If the audio was re-recorded after the script was approved, the script is no longer the reference.
- Check: every spoken word present, no extra words, numbers formatted consistently (pick digits or words and keep it), names spelled per the ledger, no caption shown before its words are spoken (max 0.2 s lead) or held more than 0.5 s after.
- Break lines at phrase boundaries ("the car behind / brakes harder", not "the car / behind brakes harder").
- Burned captions: check they sit inside the safe area and do not cover on-screen data.
- Soft captions (uploaded .srt): check the file is UTF-8, has sequential numbering, and no cue overlaps.

## 4. Sync checks beyond captions

- Lip or mouth sync (avatar/host styles): mouth shapes within 2 frames of the phonemes on 5 spot checks.
- SFX on picture: 5 random events within 1 frame of the visual hit.
- Visual reveals vs narration: the visual for a reveal must not appear before the word (spoiler) unless intentional; check every must-land line.

## 5. Continuity checklist

- Palette: same hex values for the same meaning across shots (e.g. "risk" is always the same red).
- Typography: same font families and weights per role (title, label, caption).
- Characters: same proportions, colours and accessories; no drift between AI-generated shots.
- Units and number formats: consistent (km vs miles, 1,000 vs 1.000).
- Persistent elements (logo bug, chapter rail): same position in every shot of an aspect.
- Dual aspect: the 9:16 version contains the same claims; nothing important was cropped.

## 6. Phone pass

- Hold a phone at arm's length (or a 360 px wide browser window). Watch the first 30 s, a mid-video 30 s and the last 30 s at 30% volume.
- Any text you cannot read in 1 second is a FAIL for key text, WARN for decorative text.
- Any word you cannot understand over the music is a FAIL for `sound-design-mix`.

## 7. Report statuses

- **PASS**: checked, meets the threshold.
- **WARN**: checked, outside the ideal but acceptable with user sign-off.
- **FAIL**: checked, blocks publishing.
- **NOT CHECKED**: could not be checked (missing input or tool). Never silently converted to PASS.

## 8. Limits of automated checks

- `freezedetect` cannot tell a deliberate hold from a stalled render; `blackdetect` cannot tell a dark scene from a bug (dark noir styles may need `--max-black` raised and a manual look).
- `ebur128` measures the whole file; a 10-second section that is far too loud can hide inside a correct average. Listen to the loudest act.
- Caption sync only checks cue starts against the first word; a cue that ends too early still needs the manual pass.
- No automated tool checks truth. The fact pass is always manual against the ledger.
