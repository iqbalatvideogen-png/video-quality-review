# Worked example: pre-upload review of a dual-aspect explainer

## User request

> "Both versions rendered. Can you check everything before I upload tomorrow?"

## 1. Automated probes

```
python3 scripts/qa_check.py out/jam-16x9.mp4 --srt out/jam.srt --words voice/words.json > review/qa-auto-16x9.json
python3 scripts/qa_check.py out/jam-9x16.mp4 --srt out/jam.srt --words voice/words.json > review/qa-auto-9x16.json
python3 scripts/frame_grabs.py out/jam-9x16.mp4 --shots storyboard/shots.json --out review/frames-9x16
```

What the outputs looked like when this pipeline was tested on generated media (a clean test render and a deliberately broken one):

Clean render (16:9, 19 s, mastered mix):

```
PASS  resolution 1920x1080 | frame_rate 30.0 | av_length_match 0.016 s | black_frames [] | frozen_frames []
PASS  loudness_integrated -14.5 | true_peak -1.4 | loudness_range 2.5 | captions_format 8 cues | caption_sync worst 0.0 s
```

Broken render (1280x720, black 4.0-6.0 s, frame frozen 8-13 s, audio muted 10-15 s, unmastered):

```
WARN resolution 1280x720         FAIL black_frames [[4.0, 6.03]]
WARN frozen_frames [8.0, 13.03]  FAIL loudness_integrated -22.8
WARN silence [[10.01, 15.02]]    WARN audio_channels 1
```

The same captions shifted by +0.4 s produced `caption_sync FAIL (worst 0.4 s)`.

## 2. Manual passes (hypothetical findings for this example)

- Fact pass: 14 claims; 13 map to verified ledger rows; 1 on-screen label shows a rounded figure while narration gives a range -> WARN, fix the label to match the narration.
- Caption pass: "brakes" captioned as "breaks" at 00:07 -> FAIL (owner: `video-assembly-render`, rebuild from words.json).
- Phone pass (9:16): the label in shot S05 sits at y = 1760, inside the bottom UI zone -> FAIL (owner: `deterministic-canvas-engine`).

## 3. Report and gate

`review/qa-report.md` verdict: **FIX REQUIRED** (2 FAIL, 1 WARN). Message to the user:

> Two blockers: a caption typo at 00:07 and a label hidden under the Shorts UI in S05. One warning: the S03 label rounds a figure the narration gives as a range. Fix all three before upload?

After fixes: re-run both probes, check S05 frame and the 00:00-00:30 caption window, update the report to READY, hand to `youtube-publishing-kit`.
