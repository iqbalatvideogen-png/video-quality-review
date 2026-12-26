# Video Quality Review

> Final QA: facts, sync, readability, safe areas, continuity, audio loudness, rendering defects.

Part of the **[AI Video Production Skills](https://github.com/iqbalatvideogen-png/AI-Video-Production-Skills)** library (Delivery). Version 1.3.1.

Runs the final quality gate on a rendered video before publishing: fact check of every on-screen and spoken claim against the research ledger, caption accuracy and sync drift, safe areas and text readability on a phone, the art-direction gate (two-second no-text test, hook within 3.5 s, type budget, caption band), readcheck of code-rendered scenes, frozen or black frames (ffmpeg freezedetect/blackdetect), loudness (ebur128, -14 LUFS / true peak), resolution/codec/frame rate, A/V length, continuity across shots, licences and credits. Produces review/qa-report.md with pass/fail per check and a fix list. Use when the user says "QA", "quality check", "review my video", "is it ready to upload", "check before publishing", "final check", "loudness check", "captions out of sync", "black frames", "frozen frames", or "safe area".

## Install

Claude Code (personal skills folder):

```bash
git clone https://github.com/iqbalatvideogen-png/video-quality-review.git ~/.claude/skills/video-quality-review
```

Project-only install: clone into `<your-project>/.claude/skills/video-quality-review` instead.

Claude.ai / Claude Desktop: download this repo as a ZIP and upload it under Settings → Capabilities → Skills.

Check: start Claude Code and ask *"What skills do you have for video?"*. `video-quality-review` should be listed.

## Use

Just describe what you want; Claude loads the skill when the request matches. You can also name it:

```text
Use the video-quality-review skill to ...
```

For the full idea-to-video pipeline, also install `video-explainer`, which routes between all skills in the library.

## What's inside

```text
SKILL.md
VERSION
examples/
  pre-upload-review.md
references/
  qa-protocol.md
scripts/
  frame_grabs.py
  qa_check.py
templates/
  qa-report.md
```

## Requirements

See the *Inputs* and *Workflow* sections of [SKILL.md](SKILL.md). Typical tools: Python 3.10+, Node 18+, FFmpeg, Playwright (Chromium) for code-rendered styles. Narration uses your own recorded voice or ElevenLabs (API key in the `ELEVENLABS_API_KEY` environment variable, never in chat).

## Credits

Original skill. Technique research drew on the MIT-licensed [DoorlessAI explainer-video](https://github.com/doorlessai/explainer-video) and [stickman-video-director](https://github.com/doorlessai/stickman-video-director) projects; no code or text was copied from them.

## License

MIT. See [LICENSE](LICENSE).
