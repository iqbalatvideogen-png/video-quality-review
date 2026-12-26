---
name: video-quality-review
description: "Runs the final quality gate on a rendered video before publishing: fact check of every on-screen and spoken claim against the research ledger, caption accuracy and sync drift, safe areas and text readability on a phone, the art-direction gate (two-second no-text test, hook within 3.5 s, type budget, caption band), readcheck of code-rendered scenes, frozen or black frames (ffmpeg freezedetect/blackdetect), loudness (ebur128, -14 LUFS / true peak), resolution/codec/frame rate, A/V length, continuity across shots, licences and credits. Produces review/qa-report.md with pass/fail per check and a fix list. Use when the user says \"QA\", \"quality check\", \"review my video\", \"is it ready to upload\", \"check before publishing\", \"final check\", \"loudness check\", \"captions out of sync\", \"black frames\", \"frozen frames\", or \"safe area\"."
---

# Video Quality Review

The last gate before upload. It combines automated probes (one script, JSON output) with a short, structured human review, so nothing ships with a wrong number, a caption half a second late, text under the Shorts UI, a black flash, or a mix that is 6 dB too quiet. Every finding becomes a fix ticket routed to the skill that owns it.

## When to use

- A final or near-final render exists in `out/` (16:9 and/or 9:16).
- Before `youtube-publishing-kit` uploads or schedules anything.
- After any re-render, to confirm the fix and catch regressions.
- Spot checks during production (first full scene, sample clips).

## When not to use

- Verifying research claims from scratch: `source-verification` (this skill only checks the video against the existing ledger).
- Fixing the problems: route to the owning skill (table in Method).
- Mixing or mastering audio: `sound-design-mix`.
- Style-level visual critique of a scene before production: the relevant style skill's own checklist.

## Inputs

| Input | Path | Needed for |
|---|---|---|
| Render(s) | `out/<name>-16x9.mp4`, `out/<name>-9x16.mp4` | all automated checks |
| Captions | `out/<name>.srt` (or .vtt) | caption checks |
| Word timings | `voice/words.json` | sync drift |
| Script | `script/script.md` | caption accuracy, wording drift |
| Ledger | `research/ledger.md` | fact check |
| Shot list | `storyboard/shots.json` | frame grabs, continuity |
| Credits | `review/credits.md` | licences |
| Scene sources | `scenes/*.html` (code-rendered styles) | readcheck before render |
| Silent demo inputs | `examples/demo/cc.srt`, `readcheck.json` (style-skill demos built by `tools/make_demo.py`) | CC and liveness |

If something is missing, run the checks that are possible and mark the others `NOT CHECKED` (never `PASS`).

## Workflow

0. **Readcheck the sources (code-rendered scenes).** Before any render is shown, run
   `python3 ../deterministic-canvas-engine/scripts/readcheck.py scenes/<scene>.html --aspect both --samples 16 --shots review/readcheck`
   for every scene. It must pass: no text box outside the safe area, no label overlap over 30-32 %, **no blank frames** (grey std < 4), **no frozen stretches** (a scene whose samples barely change is a slideshow), no page errors. A missing `window.__scene.texts(t)` is a WARN: the text checks did not run. Fix and re-run, at most 3 loops, then escalate to the style skill.
1. **Automated probes.** For each render:
   `python3 scripts/qa_check.py out/<name>-16x9.mp4 --srt out/<name>.srt --words voice/words.json > review/qa-auto-16x9.json`
   Checks format, A/V length, black frames, frozen frames, loudness, true peak, LRA, silences, caption format (lines, characters per line, reading speed, cue length 1-6 s, overlaps) and caption sync drift. For a silent demo (no narration), run without `--words`; the loudness target applies to the music and SFX bed, and long silence is a FAIL unless planned.
2. **Frame grabs.** `python3 scripts/frame_grabs.py out/<name>-9x16.mp4 --shots storyboard/shots.json --out review/frames-9x16`. Writes one frame per shot with the safe area (green), the caption band (yellow), 9:16 UI zones (red), phone-size copies and a contact sheet. Look at every frame (Read the PNGs). Also grab 3 stills per act (start, middle, end) for the art-direction pass.
3. **Art-direction pass** (docs/ART-DIRECTION.md; Method, "Art-direction gate"). On the frame grabs: two-second no-text test per shot, hook readable by 3.5 s, type budget, caption band clear, light or mood changing between acts, focus changing every 3.5-5 s. Each failing shot becomes a fix ticket for `storyboard-shot-planning` or the style skill.
4. **Fact pass.** List every claim in the narration and every number/date/name on screen. Match each to a ledger row with status `verified`. Anything else is a FAIL.
5. **Caption pass.** Compare caption text to the final narration (not the script draft): no missing, extra or changed words; names spelled per the ledger; line breaks at phrase boundaries. Check placement on the grabs: captions sit in their band, at most 2 lines, never over the focal object, and the `.srt` ships next to the render.
6. **Watch-through.** One full viewing at 1x with sound on headphones, then the first 30 s and last 30 s again on a phone (or 360 px wide window) at 30% volume. Log timecoded notes.
7. **Continuity pass.** Using the contact sheet: palette, character design, type styles, logo/bug placement and units consistent shot to shot; aspect versions show the same content.
8. **Rights pass.** Every third-party asset (music, footage, images, fonts) has a row in `review/credits.md` with licence. AI-generated or reconstructed visuals are labelled where a viewer could mistake them for real footage.
9. **Report.** Fill `review/qa-report.md` from `templates/qa-report.md`: overall verdict, every check with PASS / WARN / FAIL / NOT CHECKED, a fix list with owner skill and timecode.
10. **Gate.** Show the verdict and the fix list. Ask: "Fix these before upload?" A FAIL blocks publishing. WARNs need an explicit "accept" from the user, recorded in `brief.md` under `## Decisions`.
11. **Re-check.** After fixes, re-run steps 0-3 on the new render and re-verify only the failed items plus a 30 s regression spot check around each fix.

## Method

### Pass/fail thresholds

| Area | PASS | WARN | FAIL |
|---|---|---|---|
| Resolution | 1920x1080 or 1080x1920 | correct ratio, other size | wrong ratio |
| Frame rate | 24-60 fps, constant | - | outside range |
| Integrated loudness | -14 +/- 1 LUFS | +/- 2 LUFS | beyond |
| True peak (after encode) | <= -1.0 dBTP | - | above |
| Loudness range | <= 12 LU | above | - |
| Black frames | none > 0.5 s mid-video | - | any |
| Frozen frames | none > 3 s | 3-6 s (must be intentional holds) | > 6 s |
| Unintended silence | none > 3 s | any | - |
| A/V length difference | <= 0.10 s | <= 0.5 s | more |
| Caption sync drift | <= 0.20 s worst cue | - | more |
| Caption reading speed | <= 20 chars/s, <= 42 chars/line, <= 2 lines, cue 1-6 s | a few cues over | > 3 cues over |
| Caption placement | in the band (16:9 y 860-988; 9:16 y 1500-1700), never over the focal object | covers a minor element | covers the focal object or key text |
| Readcheck (code scenes) | passed, both aspects | `texts(t)` missing | any safe-area, overlap, blank, frozen or page-error issue |
| Two-second no-text test | every shot passes | 1-2 shots per act rely on text | a whole act is text cards |
| Hook | idea on screen and in words within 3.5 s | 3.5-6 s | title card, logo or greeting first |
| Focus changes | every 3.5-5 s (Shorts 1-2 s), planned holds excepted | a few 5-8 s stretches | static stretches > 8 s not in shots.json |
| Text in safe area | 100% of text boxes | decorative text outside | any key text outside |
| Phone readability | text readable at 360 px wide | - | key text unreadable |
| Facts | 100% claims map to verified ledger rows | - | any unsupported claim |
| Licences | every asset documented | - | any undocumented asset |

Why -1.5 dBTP in the mix but -1.0 here: AAC encoding typically raises true peak by 0.2-0.5 dB, so a -1.5 master lands under -1.0 after encode.

### Readability rules (check on the frame grabs)

- Minimum text height: 16:9 body text >= 42 px cap-height-equivalent at 1080p (about 3.9% of frame height); 9:16 >= 48 px.
- Contrast: text vs background luminance contrast ratio >= 4.5:1 (use a stroke or plate if the background is busy).
- On-screen time: at least 0.3 s per word of on-screen text plus 0.5 s, minimum 1.2 s.
- 9:16: nothing important in the top 140 px, bottom 220 px, or the right-hand action rail.

### Art-direction gate

Run on the frame grabs and one watch of each act. Each check is PASS/WARN/FAIL with a timecode.

1. **Two-second no-text test.** Cover or blur the text layer (or imagine it gone) on each shot grab. The idea must still read from scale, light and motion. Only labelled rectangles left = FAIL for that shot.
2. **Hook.** Scrub 0-3.5 s: the opener (paradox, divergence, myth redaction, scale shock, chokepoint zoom, cold open) is visible and the first spoken line names it. A title card, logo sting or "welcome" first = FAIL.
3. **Type budget.** Per beat: one main phrase or number plus at most one short supporting line. Decorative eyebrow tags ("01 / MODULE") or chip clutter = WARN, unless the style depicts a UI, terminal or broadcast feed.
4. **Builds.** Nothing fully drawn at the first frame of a shot; the punch word gets a highlight and a 0.8-1.2 s hold.
5. **Acts and light.** 4-6 acts are recognisable (camera position or move changes); light or mood changes at least once, at the turn. One unchanging dark-navy-and-neon look for the whole film = WARN.
6. **Caption band.** Yellow band on the grabs: captions inside it; no focal object or on-screen text inside it.

### Fix routing

| Finding | Owner skill |
|---|---|
| Wrong or unsupported claim | `source-verification`, then `retention-scriptwriting` |
| Mispronunciation, voice glitch, bad join | `voiceover-direction` |
| Loudness, ducking, SFX timing | `sound-design-mix` |
| Caption errors or drift, encode settings, A/V length | `video-assembly-render` |
| Text overflow, safe area, readability in a code-rendered scene | `deterministic-canvas-engine` or the style skill |
| Shot does not match narration | `storyboard-shot-planning` |
| Fails the no-text test, hook too slow, type budget, focus clock | `storyboard-shot-planning`, then the style skill |
| Readcheck: blank or frozen frames, overlaps | `deterministic-canvas-engine` or the style skill |
| Caption band covers the focal object | the style skill (move the object) or `video-assembly-render` (caption margin) |
| Character or style drift | `character-design-consistency` or the style skill |
| Title/thumbnail promise not met by the video | `youtube-publishing-kit` |

Detailed protocol and edge cases: `references/qa-protocol.md`.

## Quality checklist

- [ ] `qa_check.py` run on every delivered aspect; JSON saved in `review/`.
- [ ] Every frame grab viewed; phone-size copies checked for readability.
- [ ] `readcheck.py --aspect both` passed for every code-rendered scene (no clipped text, overlaps, blank or frozen frames).
- [ ] Art-direction gate done: no-text test, hook within 3.5 s, type budget, builds and holds, acts and light, caption band.
- [ ] Captions: <= 2 lines, about 42 characters per line, cues 1-6 s, in their band, `.srt` delivered.
- [ ] Every claim and on-screen number mapped to a verified ledger row.
- [ ] Captions match the final narration word for word; sync drift <= 0.2 s.
- [ ] Full watch-through done; notes are timecoded.
- [ ] Credits complete; AI or reconstructed visuals labelled.
- [ ] Report lists every check with a status; nothing marked PASS that was not checked.
- [ ] No FAIL open; WARNs accepted by the user in writing.

## Common mistakes

- Marking a check PASS because the tool did not complain, when the tool never ran (missing file).
- Checking captions against the script draft instead of the final audio.
- Reviewing only on a large monitor; Shorts are watched on phones.
- Treating a held frame as an error, or an error as a held frame. Ask: was the hold planned in shots.json?
- Re-rendering everything for one fix, then not re-checking the rest.

## Troubleshooting

| Problem | Fix |
|---|---|
| `freezedetect` flags a deliberate hold | Confirm in shots.json (a static shot); mark WARN accepted, note the shot id. |
| `blackdetect` flags a fade-to-black transition | Allowed within the first/last second (`--edge`); mid-video dips under 0.5 s pass. Longer ones are bugs or need approval. |
| Loudness OK on the WAV but WARN on the MP4 | Encoder or a resample changed levels; re-mux with the mastered WAV and `-c:a aac -b:a 320k`, then re-check. |
| Caption sync drifts more over time | Captions built at a different frame rate or from an unedited script; rebuild captions from final `voice/words.json`. |
| Caption sync check matched few cues | Caption text differs from words.json spelling (numbers vs words); normalise both or rebuild captions. |
| Readcheck `frozen` on a scene with a planned hold | The hold is longer than the sampling gap; add a slow drift or a highlight (0.5-1 %) or confirm the hold in shots.json and accept as WARN. A whole scene frozen is never acceptable. |
| Readcheck `blank` at the start | The scene starts on an empty background; draw the container by 0.3 s or start the shot later. |
| Safe area fail only in 9:16 | The scene was letterboxed from 16:9; it must be laid out natively for 9:16. |

## Works with

- Receives from: `video-assembly-render` (renders, captions), `sound-design-mix` (mix report), `voiceover-direction` (words.json), `source-verification` (ledger), `storyboard-shot-planning` (shots.json).
- Hands to: `youtube-publishing-kit` (on PASS), or back to the owning skill for each FAIL.
- Orchestrated by: `video-explainer` as the final production gate.
