#!/usr/bin/env python3
"""Extract review frames with safe-area overlays and build a contact sheet.

Frames are taken at each shot's midpoint (from storyboard/shots.json) or every --every seconds.
Each frame gets the library safe area drawn in green (16:9: x 96-1824, y 72-988; 9:16: x 72-1008,
y 140-1700), the caption band outlined in yellow (16:9: y 860-988; 9:16: y 1500-1700; nothing important
may sit there except the captions) and, for 9:16, the platform UI zones shaded red (top 0-140, bottom
1700-1920, right rail).
A small-size copy (--thumb-width, default 360 px) shows how text reads on a phone.

Example:
  python3 frame_grabs.py out/video-9x16.mp4 --shots storyboard/shots.json --out review/frames
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

SAFE = {"16:9": (96, 72, 1824, 988), "9:16": (72, 140, 1008, 1700)}
CC_BAND = {"16:9": (860, 988), "9:16": (1500, 1700)}  # burned-in caption band (y range)


def size_of(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    s = d["streams"][0]
    return int(s["width"]), int(s["height"]), float(d["format"]["duration"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--shots", type=Path)
    ap.add_argument("--every", type=float, default=5.0)
    ap.add_argument("--out", type=Path, default=Path("review/frames"))
    ap.add_argument("--thumb-width", type=int, default=360)
    ap.add_argument("--cols", type=int, default=4)
    a = ap.parse_args()
    w, h, dur = size_of(a.video)
    aspect = "9:16" if h > w else "16:9"
    sx, sy = w / (1080 if aspect == "9:16" else 1920), h / (1920 if aspect == "9:16" else 1080)
    x0, y0, x1, y1 = SAFE[aspect]
    x0, x1, y0, y1 = int(x0 * sx), int(x1 * sx), int(y0 * sy), int(y1 * sy)
    if a.shots:
        shots = json.loads(a.shots.read_text())
        shots = shots["shots"] if isinstance(shots, dict) else shots
        times = [(s.get("id", f"S{i + 1:02d}"), (float(s["start"]) + float(s["end"])) / 2) for i, s in enumerate(shots)]
    else:
        times, t = [], a.every / 2
        while t < dur:
            times.append((f"t{t:07.2f}", t))
            t += a.every
    a.out.mkdir(parents=True, exist_ok=True)
    overlay = f"drawbox=x={x0}:y={y0}:w={x1 - x0}:h={y1 - y0}:color=lime@0.9:t=4"
    # caption (CC) band: focal objects and on-screen text must stay out of it
    cb0, cb1 = CC_BAND[aspect]
    cb0, cb1 = int(cb0 * sy), int(cb1 * sy)
    overlay += f",drawbox=x={x0}:y={cb0}:w={x1 - x0}:h={cb1 - cb0}:color=yellow@0.8:t=3"
    if aspect == "9:16":
        overlay += (f",drawbox=x=0:y=0:w=iw:h={y0}:color=red@0.25:t=fill"
                    f",drawbox=x=0:y={y1}:w=iw:h=ih-{y1}:color=red@0.25:t=fill"
                    f",drawbox=x={int(w * 0.87)}:y={int(h * 0.45)}:w=iw-{int(w * 0.87)}:h={int(h * 0.4)}:color=red@0.25:t=fill")
    files = []
    for name, t in times:
        if t >= dur:
            continue
        f = a.out / f"{name}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(a.video), "-frames:v", "1",
                        "-vf", overlay, str(f)], check=True)
        small = a.out / f"{name}-phone.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", f"scale={a.thumb_width}:-2",
                        str(small)], check=True)
        files.append(f)
    if not files:
        sys.exit("no frames extracted")
    rows = (len(files) + a.cols - 1) // a.cols
    tw = 480 if aspect == "16:9" else 270
    sheet = a.out / "contact-sheet.png"
    inputs = []
    for f in files:
        inputs += ["-i", str(f)]
    n = len(files)
    th = int(tw * h / w) // 2 * 2
    total = a.cols * rows
    chain = "".join(f"[{i}:v]scale={tw}:{th},setsar=1[s{i}];" for i in range(n))
    labels = "".join(f"[s{i}]" for i in range(n))
    for k in range(total - n):  # black tiles fill the last row
        chain += f"color=black:s={tw}x{th}:d=1[q{k}];"
        labels += f"[q{k}]"
    layout = "|".join(f"{(i % a.cols) * tw}_{(i // a.cols) * th}" for i in range(total))
    chain += f"{labels}xstack=inputs={total}:layout={layout}[out]" if total > 1 else f"{labels}null[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", chain, "-map", "[out]",
                    "-frames:v", "1", str(sheet)], check=True)
    print(f"{len(files)} frames ({aspect}) -> {a.out}; contact sheet {sheet}")


if __name__ == "__main__":
    main()
