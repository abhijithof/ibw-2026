"""Build the clean background plate from the 2025 reference.

- removes every 2025 sponsor logo (pills, lines, bands and motion are untouched)
- turns "2025" into "2026" in both lockups (Jost Italic "6", tracked per frame)
- rescales 4608x1344 -> 4608x1536 (uniform 8/7 scale, sides trimmed)

Run once after prep/analyze.py:
    python -I prep/build_plate.py <reference_hap.mov> --mp4 <reference.mp4>
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AN = os.path.join(ROOT, "assets", "analysis")
SRC_W, SRC_H = 4608, 1344
OUT_W, OUT_H = 4608, 1536
SCALE = OUT_H / SRC_H                      # 8/7
X_SHIFT = (SRC_W * SCALE - OUT_W) / 2      # trimmed from each side
TO_OUT = np.array([[SCALE, 0, -X_SHIFT], [0, SCALE, 0]], np.float32)


def normalized_fill(img, hole, sigma=36, down=4):
    """Fill `hole` (bool) in img (HxWx3 float) from surrounding pixels."""
    keep = (~hole).astype(np.float32)
    h, w = hole.shape
    sw, sh = max(1, w // down), max(1, h // down)
    num = cv2.resize(img * keep[..., None], (sw, sh), interpolation=cv2.INTER_AREA)
    den = cv2.resize(keep, (sw, sh), interpolation=cv2.INTER_AREA)
    s = sigma / down
    num = cv2.GaussianBlur(num, (0, 0), s)
    den = cv2.GaussianBlur(den, (0, 0), s)[..., None]
    fill = num / np.maximum(den, 1e-4)
    return cv2.resize(fill, (w, h), interpolation=cv2.INTER_LINEAR)


def rowwise_fill(img, hole):
    """Fill each hole run by interpolating between its left and right borders.

    The background is made of horizontal bands, so this keeps the vertical
    colour profile exactly while staying smooth across the gap.
    """
    h, w = hole.shape
    src = cv2.blur(img, (9, 1))
    xs = np.arange(w)[None, :].repeat(h, 0)
    left = np.where(~hole, xs, -1)
    left = np.maximum.accumulate(left, axis=1)
    right = np.where(~hole, xs, w)
    right = np.minimum.accumulate(right[:, ::-1], axis=1)[:, ::-1]
    lv = np.where(left >= 0, left, right).clip(0, w - 1)
    rv = np.where(right < w, right, left).clip(0, w - 1)
    rows = np.arange(h)[:, None]
    a, b = src[rows, lv], src[rows, rv]
    span = np.maximum(rv - lv, 1)[..., None]
    t = ((xs - lv)[..., None] / span).clip(0, 1)
    fill = a * (1 - t) + b * t
    return cv2.GaussianBlur(fill, (0, 0), sigmaX=6, sigmaY=4)


def shift(img, dx, dy, size):
    M = np.array([[1, 0, dx], [0, 1, dy]], np.float32)
    return cv2.warpAffine(img, M, size, flags=cv2.INTER_LINEAR)


class YearSwap:
    def __init__(self, key, meta, held_frame):
        self.key = key
        self.m = meta
        self.track = {int(k): v for k, v in meta["track"].items()}
        self.frames = sorted(self.track)
        self.five = cv2.imread(os.path.join(AN, f"five_{key}.png"), 0) > 0
        self.six = cv2.imread(os.path.join(AN, f"six_{key}.png"), 0).astype(np.float32) / 255
        # matte of the "202" in the hold frame -> pixels that are fully text
        bx0, by0, bx1, by1 = meta["box202"]
        g = cv2.cvtColor(held_frame[by0:by1, bx0:bx1], cv2.COLOR_BGR2GRAY).astype(np.float32)
        self.solid = np.clip((g - 6) / 244, 0, 1) > 0.92

    def offset(self, n):
        if n in self.track:
            return self.track[n]
        # extrapolate linearly from the two nearest tracked frames (faint edge frames)
        fs = self.frames
        a, b = (fs[0], fs[1]) if n < fs[0] else (fs[-2], fs[-1])
        ta, tb = np.array(self.track[a]), np.array(self.track[b])
        return list(ta + (tb - ta) * (n - a) / (b - a))

    def apply(self, frame, n):
        lo, hi = self.frames[0] - 4, self.frames[-1] + 4
        if not (lo <= n <= hi):
            return
        dx, dy = self.offset(n)
        fx, fy = self.m["five_pos"]
        sx, sy = self.m["six_pos"]
        bx0, by0, bx1, by1 = self.m["box202"]
        # working window around the last digit
        X0 = int(min(fx, sx) + dx) - 120
        Y0 = int(min(fy, sy) + dy) - 120
        X1 = int(max(fx + self.five.shape[1], sx + self.six.shape[1]) + dx) + 120
        Y1 = int(max(fy + self.five.shape[0], sy + self.six.shape[0]) + dy) + 120
        X0, Y0, X1, Y1 = max(X0, 0), max(Y0, 0), min(X1, SRC_W), min(Y1, SRC_H)
        win = frame[Y0:Y1, X0:X1].astype(np.float32)
        size = (X1 - X0, Y1 - Y0)

        pad = np.zeros((self.five.shape[0] + 2, self.five.shape[1] + 2), np.float32)
        pad[1:-1, 1:-1] = self.five
        five_full = shift(pad, fx - 1 - X0 + dx, fy - 1 - Y0 + dy, size)
        hole = cv2.dilate((five_full > 0.05).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        if not hole.any():
            return
        # anything bright nearby (other digits) must not bleed into the fill
        lum = cv2.cvtColor(win.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
        bgl = cv2.GaussianBlur(lum, (0, 0), 25)
        other = cv2.dilate(((lum - bgl) > 12).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        fill = normalized_fill(win, hole | other, sigma=28, down=2)
        soft = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.5)[..., None]
        base = win * (1 - soft) + fill * soft

        # colour of fully-covered text pixels in this frame ("202"), per channel
        sol = np.zeros(frame.shape[:2], bool)
        ox, oy = int(round(bx0 + dx)), int(round(by0 + dy))
        h, w = self.solid.shape
        sol[oy:oy + h, ox:ox + w] = self.solid
        px = frame[sol]
        if len(px) < 50:
            return
        colour = np.median(px.astype(np.float32), axis=0)

        six = shift(np.pad(self.six, 1), sx - 1 - X0 + dx, sy - 1 - Y0 + dy, size)[..., None]
        out = base * (1 - six) + colour * six
        frame[Y0:Y1, X0:X1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)


def exit_offset(table, n):
    """Vertical exit drift (source px) at frame n; holds the last value afterwards."""
    if not table or n < min(table):
        return 0
    return table.get(n, table[max(k for k in table if k <= n)])


class LogoRemoval:
    def __init__(self, meta):
        self.K = meta["K"]
        self.cx, self.cy = meta["centre"]
        self.tiers = []
        for name, t in meta["tiers"].items():
            labels = cv2.imread(os.path.join(AN, f"mask_{name}.png"), 0)
            curves = np.array(t["curves"], np.float32)
            bbox = None
            exit_dy = {int(k): v for k, v in t.get("exit_dy", {}).items()}
            self.tiers.append((name, t["hold"], labels, curves, bbox, exit_dy))

    def hole(self, n):
        """Union of every original logo that is (about to be) visible at frame n."""
        hole = np.zeros((SRC_H, SRC_W), bool)
        for name, hold, labels, curves, bbox, exit_dy in self.tiers:
            # gate per slot: from 2 frames before its fade-in to 6 after its fade-out
            lo, hi = max(n - 6, 0), min(n + 3, curves.shape[1])
            active = [i + 1 for i in range(len(curves)) if curves[i, lo:hi].max() > 0]
            if not active:
                continue
            s = 1 - self.K * (n - hold)
            # cover this and the previous frame's position (motion blur during the exit drift)
            for dy in {exit_offset(exit_dy, n), exit_offset(exit_dy, n - 1)}:
                M = np.array([[s, 0, self.cx - s * self.cx], [0, s, self.cy - s * self.cy + dy]], np.float32)
                lab = cv2.warpAffine(labels, M, (SRC_W, SRC_H), flags=cv2.INTER_NEAREST)
                hole |= np.isin(lab, active)
        return hole

    def apply(self, frame, n):
        hole = self.hole(n)
        if not hole.any():
            return
        ys, xs = np.where(hole)
        x0, y0 = max(xs.min() - 120, 0), max(ys.min() - 120, 0)
        x1, y1 = min(xs.max() + 120, SRC_W), min(ys.max() + 120, SRC_H)
        hole = hole[y0:y1, x0:x1]
        win = frame[y0:y1, x0:x1].astype(np.float32)
        fill = rowwise_fill(win, hole)
        soft = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 4)[..., None]
        frame[y0:y1, x0:x1] = np.clip(win * (1 - soft) + fill * soft + 0.5, 0, 255).astype(np.uint8)


def read_frame(video, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"select=eq(n\,{n})", "-vsync", "0",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(SRC_H, SRC_W, 3).copy()


def hybrid(hap, mp4):
    """Best of both sources: HAP where there is detail (sharp edges, text),
    the H.264 master in flat gradients (HAP's DXT1 blocks show there)."""
    if mp4 is None:
        return hap
    g = cv2.cvtColor(hap, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    edge = cv2.GaussianBlur(np.sqrt(gx * gx + gy * gy), (0, 0), 2.5)
    w = np.clip((edge - 10) / 30, 0, 1)
    w = w * w * (3 - 2 * w)
    # where the two edits differ in content (the HAP edit has an extra silver
    # logo), always take HAP
    diff = cv2.GaussianBlur(np.abs(mp4.astype(np.float32) - hap.astype(np.float32)).mean(2), (0, 0), 3)
    differs = cv2.dilate((diff > 8).astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32)
    w = np.maximum(w, cv2.GaussianBlur(differs, (0, 0), 6))[..., None]
    return np.clip(mp4.astype(np.float32) * (1 - w) + hap.astype(np.float32) * w + 0.5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hap", help="HAP master of the 2025 reel (.mov)")
    ap.add_argument("--mp4", help="H.264 version of the same reel (used for smooth gradients)")
    ap.add_argument("--out", default=os.path.join(ROOT, "assets", "plate.mkv"))
    ap.add_argument("--frames", help="debug: comma-separated frame numbers -> PNGs next to --out")
    a = ap.parse_args()
    only = [int(x) for x in a.frames.split(",")] if a.frames else None
    meta = json.load(open(os.path.join(AN, "analysis.json")))

    def held(n):
        return hybrid(read_frame(a.hap, n), read_frame(a.mp4, n) if a.mp4 else None)

    years = [YearSwap(k, v, held(v["hold"])) for k, v in meta["year"].items()]
    logos = LogoRemoval(meta["logos"])

    def decoder(path):
        return subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                                stdout=subprocess.PIPE, bufsize=SRC_W * SRC_H * 3)

    dec_h = decoder(a.hap)
    dec_m = decoder(a.mp4) if a.mp4 else None
    enc = None
    if only is None:
        # lossless RGB intermediate: no generation loss before the final encode
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                                "-s", f"{OUT_W}x{OUT_H}", "-r", "25", "-i", "-",
                                "-c:v", "libx264rgb", "-qp", "0", "-preset", "medium", "-x264-params", "keyint=25",
                                a.out], stdin=subprocess.PIPE)
    n = 0
    fsize = SRC_W * SRC_H * 3
    while True:
        buf = dec_h.stdout.read(fsize)
        if len(buf) < fsize:
            break
        mbuf = dec_m.stdout.read(fsize) if dec_m else None
        if only is not None and n not in only:
            n += 1
            continue
        frame = hybrid(np.frombuffer(buf, np.uint8).reshape(SRC_H, SRC_W, 3),
                       np.frombuffer(mbuf, np.uint8).reshape(SRC_H, SRC_W, 3) if mbuf else None).copy()
        logos.apply(frame, n)
        for y in years:
            y.apply(frame, n)
        out = cv2.warpAffine(frame, TO_OUT, (OUT_W, OUT_H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        if only is not None:
            cv2.imwrite(os.path.join(os.path.dirname(a.out), f"dbg_{n:03d}.png"), out)
        else:
            enc.stdin.write(out.tobytes())
        if n % 50 == 0:
            print(f"frame {n}", flush=True)
        n += 1
    if enc:
        enc.stdin.close()
        enc.wait()
    print("done", n, "frames ->", a.out)


if __name__ == "__main__":
    main()
