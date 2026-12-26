# QA report: <project title>

<!-- Save as review/qa-report.md. Status values: PASS / WARN / FAIL / NOT CHECKED. -->

| Field | Value |
|---|---|
| Date | <YYYY-MM-DD> |
| Files reviewed | <out/name-16x9.mp4, out/name-9x16.mp4, out/name.srt> |
| Automated reports | <review/qa-auto-16x9.json, review/qa-auto-9x16.json> |
| Reviewer | <name / agent> |
| **Verdict** | **<READY / FIX REQUIRED>** |

## Technical (from qa_check.py)

| Check | 16:9 | 9:16 | Value / note |
|---|---|---|---|
| Resolution / fps / codec | | | |
| A/V length match | | | |
| Black frames | | | |
| Frozen frames | | | |
| Integrated loudness | | | |
| True peak | | | |
| Loudness range | | | |
| Unintended silence | | | |
| Caption format | | | |
| Caption sync drift | | | |

## Visual

| Check | Status | Note (shot id / timecode) |
|---|---|---|
| Safe area (all key text inside) | | |
| Phone readability (360 px) | | |
| Contrast >= 4.5:1 | | |
| Text on screen long enough | | |
| Continuity (palette, type, characters) | | |
| Dual-aspect parity | | |
| Rendering defects (tearing, aliasing, missing assets) | | |

## Art direction (docs/ART-DIRECTION.md)

| Check | Status | Note (shot id / timecode) |
|---|---|---|
| readcheck.py --aspect both (safe area, overlaps, blank, frozen) | | |
| Two-second no-text test (every shot) | | |
| Hook: idea on screen and spoken within 3.5 s, no title card | | |
| Type budget (1 main + 1 support per beat, no eyebrow clutter) | | |
| Builds: nothing complete at t = 0; punch highlight + 0.8-1.2 s hold | | |
| Focus or framing change every 3.5-5 s (Shorts 1-2 s) | | |
| 4-6 acts; light or mood changes at the turn | | |
| Caption band clear of focal objects; CC <= 2 lines, ~42 chars, 1-6 s cues; .srt shipped | | |

## Facts

| Time | Claim (spoken or on screen) | Ledger row | Status |
|---|---|---|---|
| 00:12 | <claim> | L04 | PASS |

## Audio and sync

| Check | Status | Note |
|---|---|---|
| Speech intelligible on phone at 30% | | |
| Pronunciation of names and terms | | |
| SFX on picture (5 spot checks) | | |
| Music licence documented | | |

## Rights and labelling

| Asset | Licence documented | Labelled if reconstruction/AI | Status |
|---|---|---|---|
| | | | |

## Fix list

| # | Timecode | Aspect | Problem | Severity | Owner skill | Fixed in render |
|---|---|---|---|---|---|---|
| 1 | 03:41 | 9:16 | Label "1.2M" under bottom UI zone | FAIL | deterministic-canvas-engine | |

## Decisions

- <date> User accepted WARN <id> because <reason>
