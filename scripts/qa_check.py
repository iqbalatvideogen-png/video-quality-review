#!/usr/bin/env python3
"""Automated technical QA for a rendered video. Prints a pass/warn/fail JSON report.

Checks (ffmpeg/ffprobe):
  format       resolution matches 16:9 (1920x1080) or 9:16 (1080x1920), codec, pixel format, fps, audio present
  duration     audio vs video stream length mismatch; optional --expect-duration
  black        blackdetect segments (ignores fades within the first/last --edge seconds)
  freeze       freezedetect segments longer than --max-freeze seconds
  loudness     ebur128 integrated LUFS, true peak, LRA vs targets (-14 LUFS, <= -1.0 dBTP)
  silence      silencedetect gaps longer than --max-silence seconds
Optional:
  --srt        caption file: overlaps, reading speed (chars/s), line length, cues beyond video end
  --words      voice/words.json with --srt: caption sync drift (cue start vs first word start)

Exit code 0 when no FAIL, 1 otherwise.

Example:
  python3 qa_check.py out/video-16x9.mp4 --srt out/video.srt --words voice/words.json > review/qa-auto.json
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    if r.returncode:
        sys.exit(f"ffprobe failed: {r.stderr}")
    return json.loads(r.stdout)


def fps_of(s):
    try:
        n, d = s.split("/")
        return float(n) / float(d) if float(d) else 0.0
    except (ValueError, AttributeError):
        return 0.0


def detect(path, vf=None, af=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path)]
    if vf:
        cmd += ["-vf", vf]
    if af:
        cmd += ["-af", af]
    if vf and not af:
        cmd += ["-an"]
    if af and not vf:
        cmd += ["-vn"]
    cmd += ["-f", "null", "-"]
    return run(cmd).stderr


def srt_time(s):
    h, m, rest = s.strip().split(":")
    sec, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def parse_srt(path):
    cues = []
    blocks = re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").strip())
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        tl = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if tl is None:
            continue
        a, z = lines[tl].split("-->")
        cues.append({"start": srt_time(a), "end": srt_time(z.split()[0]), "lines": lines[tl + 1:]})
    return cues


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--aspect", choices=["auto", "16:9", "9:16"], default="auto")
    ap.add_argument("--expect-duration", type=float)
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--lufs-tol", type=float, default=1.0)
    ap.add_argument("--max-true-peak", type=float, default=-1.0)
    ap.add_argument("--max-freeze", type=float, default=3.0, help="longest acceptable frozen stretch (s)")
    ap.add_argument("--max-black", type=float, default=0.5, help="longest acceptable black stretch mid-video (s)")
    ap.add_argument("--max-silence", type=float, default=3.0)
    ap.add_argument("--edge", type=float, default=1.0, help="ignore black/silence within this many s of start/end")
    ap.add_argument("--srt", type=Path)
    ap.add_argument("--words", type=Path)
    ap.add_argument("--max-cps", type=float, default=20.0, help="caption reading speed limit (chars/s)")
    ap.add_argument("--max-line", type=int, default=42, help="caption characters per line")
    ap.add_argument("--min-cue", type=float, default=1.0, help="shortest caption cue (s)")
    ap.add_argument("--max-cue", type=float, default=6.0, help="longest caption cue (s)")
    ap.add_argument("--max-drift", type=float, default=0.2, help="caption-to-speech drift limit (s)")
    a = ap.parse_args()

    checks = []

    def add(name, status, value, expect, note=""):
        checks.append({"check": name, "status": status, "value": value, "expect": expect, "note": note})

    info = probe(a.video)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"].get("duration", 0))
    if not v:
        sys.exit("no video stream")
    w, h = int(v["width"]), int(v["height"])
    aspect = a.aspect if a.aspect != "auto" else ("9:16" if h > w else "16:9")
    want = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    add("resolution", "PASS" if (w, h) == want else ("WARN" if w * want[1] == h * want[0] else "FAIL"),
        f"{w}x{h}", f"{want[0]}x{want[1]} ({aspect})")
    codec = v.get("codec_name")
    add("video_codec", "PASS" if codec in ("h264", "hevc", "av1", "vp9", "prores") else "WARN", codec, "h264/hevc/av1")
    pix = v.get("pix_fmt")
    add("pixel_format", "PASS" if pix in ("yuv420p", "yuv420p10le") else "WARN", pix, "yuv420p",
        "other formats may not play everywhere" if pix not in ("yuv420p", "yuv420p10le") else "")
    fps = fps_of(v.get("avg_frame_rate") or v.get("r_frame_rate"))
    add("frame_rate", "PASS" if 23.9 <= fps <= 60.1 else "FAIL", round(fps, 3), "24-60 fps")
    if au:
        add("audio_stream", "PASS" if au.get("codec_name") in ("aac", "opus", "mp3", "pcm_s16le", "pcm_s24le", "flac")
            else "WARN", f"{au.get('codec_name')} {au.get('sample_rate')} Hz {au.get('channels')} ch", "aac 48000 Hz 2 ch")
        if int(au.get("channels", 0)) != 2:
            add("audio_channels", "WARN", au.get("channels"), "2 (stereo)", "mono plays fine but stereo is the delivery norm")
        if int(au.get("sample_rate", 0)) not in (44100, 48000):
            add("audio_rate", "WARN", au.get("sample_rate"), "48000")
        vd = float(v.get("duration", dur) or dur)
        ad = float(au.get("duration", dur) or dur)
        diff = abs(vd - ad)
        add("av_length_match", "PASS" if diff <= 0.1 else ("WARN" if diff <= 0.5 else "FAIL"), round(diff, 3),
            "<= 0.10 s difference", f"video {vd:.2f}s audio {ad:.2f}s")
    else:
        add("audio_stream", "FAIL", "none", "narrated video needs audio")
    if a.expect_duration:
        d = abs(dur - a.expect_duration)
        add("duration", "PASS" if d <= 0.5 else "WARN", round(dur, 2), f"{a.expect_duration} +/- 0.5 s")

    # black frames
    err = detect(a.video, vf="blackdetect=d=0.1:pix_th=0.10:pic_th=0.98")
    blacks = [(float(x), float(y)) for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]
    mid = [(s, e) for s, e in blacks if not (e <= a.edge or s >= dur - a.edge) and e - s > a.max_black]
    add("black_frames", "FAIL" if mid else "PASS", [[round(s, 2), round(e, 2)] for s, e in blacks],
        f"no black stretch > {a.max_black}s away from start/end")

    # frozen frames
    err = detect(a.video, vf="freezedetect=n=-60dB:d=1.0")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)]
    while len(ends) < len(starts):
        ends.append(dur)
    frozen = [(s, e) for s, e in zip(starts, ends)]
    long_ = [(s, e) for s, e in frozen if e - s > a.max_freeze]
    add("frozen_frames", "FAIL" if any(e - s > 2 * a.max_freeze for s, e in long_) else ("WARN" if long_ else "PASS"),
        [[round(s, 2), round(e, 2)] for s, e in frozen], f"no still stretch > {a.max_freeze}s",
        "holds are fine if intentional; every frozen stretch needs a reason")

    if au:
        err = detect(a.video, af="ebur128=peak=true")
        tail = err[err.rfind("Summary:"):] if "Summary:" in err else err
        gi = re.search(r"I:\s*(-?[\d.]+) LUFS", tail)
        gl = re.search(r"LRA:\s*(-?[\d.]+) LU", tail)
        gp = re.search(r"Peak:\s*(-?[\d.]+) dBFS", tail)
        I = float(gi.group(1)) if gi else None
        tp = float(gp.group(1)) if gp else None
        if I is None:
            add("loudness", "FAIL", None, f"{a.target_lufs} LUFS", "could not measure")
        else:
            off = abs(I - a.target_lufs)
            add("loudness_integrated", "PASS" if off <= a.lufs_tol else ("WARN" if off <= 2 * a.lufs_tol else "FAIL"),
                I, f"{a.target_lufs} +/- {a.lufs_tol} LUFS")
        if tp is not None:
            add("true_peak", "PASS" if tp <= a.max_true_peak else "FAIL", tp, f"<= {a.max_true_peak} dBTP")
        if gl:
            lra = float(gl.group(1))
            add("loudness_range", "PASS" if lra <= 12 else "WARN", lra, "<= 12 LU for speech-led video")
        err = detect(a.video, af=f"silencedetect=noise=-50dB:d={a.max_silence}")
        ss = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
        se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
        while len(se) < len(ss):
            se.append(dur)
        gaps = [(s, e) for s, e in zip(ss, se) if not (e <= a.edge or s >= dur - a.edge)]
        add("silence", "WARN" if gaps else "PASS", [[round(s, 2), round(e, 2)] for s, e in gaps],
            f"no unintended silence > {a.max_silence}s")

    if a.srt:
        cues = parse_srt(a.srt)
        problems = []
        for i, c in enumerate(cues):
            text = " ".join(c["lines"])
            d = c["end"] - c["start"]
            if d <= 0:
                problems.append(f"cue {i + 1}: zero/negative duration")
                continue
            if d < a.min_cue - 0.001 or d > a.max_cue + 0.001:
                problems.append(f"cue {i + 1}: {d:.2f}s (keep {a.min_cue:g}-{a.max_cue:g}s)")
            cps = len(text) / d
            if cps > a.max_cps:
                problems.append(f"cue {i + 1}: {cps:.0f} chars/s")
            if any(len(l) > a.max_line for l in c["lines"]):
                problems.append(f"cue {i + 1}: line over {a.max_line} chars")
            if len(c["lines"]) > 2:
                problems.append(f"cue {i + 1}: {len(c['lines'])} lines")
            if i and c["start"] < cues[i - 1]["end"] - 0.001:
                problems.append(f"cue {i + 1}: overlaps previous")
            if c["end"] > dur + 0.1:
                problems.append(f"cue {i + 1}: ends after video")
        add("captions_format", "PASS" if not problems else ("FAIL" if len(problems) > 3 else "WARN"),
            len(cues), "cues readable, no overlaps", "; ".join(problems[:12]))
        if a.words:
            words = json.loads(a.words.read_text())
            wn = [norm(w["w"]) for w in words]
            drifts, j = [], 0
            for c in cues:
                toks = [norm(t) for t in " ".join(c["lines"]).split() if norm(t)]
                if not toks:
                    continue
                # search forward for the cue's first word near the cue start
                best = None
                for k in range(j, len(words)):
                    if wn[k] == toks[0] and abs(words[k]["s"] - c["start"]) < 3.0:
                        best = k
                        break
                    if words[k]["s"] > c["start"] + 3.0:
                        break
                if best is not None:
                    drifts.append(c["start"] - words[best]["s"])
                    j = best + 1
            if drifts:
                worst = max(drifts, key=abs)
                mean = sum(drifts) / len(drifts)
                add("caption_sync", "PASS" if abs(worst) <= a.max_drift else "FAIL",
                    {"mean_s": round(mean, 3), "worst_s": round(worst, 3), "matched": len(drifts), "cues": len(cues)},
                    f"|drift| <= {a.max_drift}s")
            else:
                add("caption_sync", "WARN", None, "cue words found in words.json", "no cue could be matched")

    status = "FAIL" if any(c["status"] == "FAIL" for c in checks) else (
        "WARN" if any(c["status"] == "WARN" for c in checks) else "PASS")
    print(json.dumps({"file": str(a.video), "duration_s": round(dur, 3), "aspect": aspect,
                      "result": status, "checks": checks}, indent=2))
    sys.exit(1 if status == "FAIL" else 0)


if __name__ == "__main__":
    main()
