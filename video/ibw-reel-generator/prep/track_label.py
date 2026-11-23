"""Track the tier label (pill + line) in both plates so the generator can move it.

For every plate frame this stores the label's vertical extent in output px ([top, bottom], or
null when there is no label) and the frame ranges where the label slides between tier heights.
Writes analysis["label"] = {"standard": {...}, "bronze": {...}}.

    python -I prep/track_label.py
"""
import json
import os
import subprocess

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANALYSIS = os.path.join(ROOT, "assets", "analysis", "analysis.json")
PLATES = {"standard": os.path.join(ROOT, "assets", "plate.mkv"),
          "bronze": os.path.join(ROOT, "assets", "plate_bronze.mkv")}
W, H = 4608, 1536
FIRST = 226          # the label first appears (pill grows from the centre) after the lockups
GROWN = 243          # from here the pill has its full size: 138 px tall, centred 3.5 px above the line


def running_median(v, k):
    p = np.pad(v, k // 2, mode="edge")
    return np.median(np.lib.stride_tricks.sliding_window_view(p, k), axis=1)


def track(path):
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                           stdout=subprocess.PIPE, bufsize=W * H)
    out, n = [], 0
    while True:
        buf = dec.stdout.read(W * H)
        if len(buf) < W * H:
            break
        g = np.frombuffer(buf, np.uint8).reshape(H, W).astype(np.float32)
        # pill: rows in the centre columns that stand well above the smooth background
        cen = g[:, 2200:2400].max(1)
        rows = np.where(cen - running_median(cen, 301) > 35)[0]
        # line: thin bright row across the sides
        side = np.concatenate([g[:, 900:1500], g[:, 3100:3700]], 1).mean(1)
        hp = side - running_median(side, 41)
        line = int(np.argmax(hp)) if hp.max() > 4 else None
        if n < FIRST or len(rows) == 0:
            out.append(None)
            n += 1
            continue
        # runs of label rows (gaps from the dark text allowed)
        runs = np.split(rows, np.where(np.diff(rows) > 12)[0] + 1)
        if n >= GROWN and line is not None:
            # the run around the line, joined with the pill's known extent (covers the Bronze
            # crossfade, where two labels 10 px apart are visible at once)
            run = min(runs, key=lambda r: 0 if r[0] - 5 <= line <= r[-1] + 5 else min(abs(r[0] - line), abs(r[-1] - line)))
            if run[0] - 5 <= line <= run[-1] + 5 and run[-1] - run[0] < 200:
                out.append([min(line - 74, int(run[0])), max(line + 67, int(run[-1]))])
            else:
                out.append([line - 74, line + 67])
        else:
            # pill still growing: the longest run
            run = max(runs, key=len)
            out.append([int(run[0]), int(run[-1])])
        n += 1
    dec.wait()
    # fill dropouts (pill fading out at the very end) from the previous frame
    for i in range(1, len(out)):
        if out[i] is None and out[i - 1] is not None and i > GROWN:
            out[i] = out[i - 1]
    return out


def moves(box):
    """Frame ranges where the label slides to another tier height (> 40 px)."""
    c = np.array([(b[0] + b[1]) / 2 if b else np.nan for b in box])
    d = np.abs(np.diff(c))
    moving = np.where(d > 1.5)[0] + 1
    segs, start = [], None
    for i in range(len(c)):
        if i in set(moving):
            start = i - 1 if start is None else start
        elif start is not None:
            if abs(c[i - 1] - c[start]) > 40:
                segs.append([int(start), int(i - 1)])
            start = None
    return segs


def main():
    with open(ANALYSIS) as f:
        a = json.load(f)
    a["label"] = {}
    for var, path in PLATES.items():
        box = track(path)
        a["label"][var] = {"box": box, "moves": moves(box)}
        print(var, len(box), "frames, moves", a["label"][var]["moves"])
    with open(ANALYSIS, "w") as f:
        json.dump(a, f)


if __name__ == "__main__":
    main()
