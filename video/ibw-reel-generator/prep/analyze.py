"""One-time analysis of the 2025 reference video.

Produces assets/analysis/*: per-slot logo opacity curves, logo-removal masks,
year-text tracking and the Jost "6" glyph used to turn 2025 into 2026.

Run from the repo root:  python -I prep/analyze.py <reference_hap.mov>
(slot positions below are for the final HAP edit: 18 silver logos)
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "analysis")
FONTS = os.path.join(ROOT, "assets", "fonts")
os.makedirs(OUT, exist_ok=True)

SRC_W, SRC_H, NFRAMES = 4608, 1344, 631
CX, CY = 2304, 672           # the sponsor layer scales about the frame centre
K = 0.00019                  # sponsor layer shrinks this much per frame (measured)

# Logo slots of the reference, in source pixels: (row y-range, [x-ranges]).
TIERS = {
    "title": {"hold": 262, "win": (222, 300), "full": (255, 275),
              "rows": [((710, 846), [(1698, 2189), (2267, 2937)])]},
    "platinum": {"hold": 325, "win": (280, 372), "full": (305, 350),
                 "rows": [((729, 836), [(888, 1415), (1505, 2029), (2124, 2622), (2730, 3287), (3423, 3714)])]},
    "gold": {"hold": 425, "win": (355, 470), "full": (395, 448),
             "rows": [((592, 725), [(918, 1306), (1442, 1980), (2151, 2723), (2884, 3087), (3280, 3677)]),
                      ((808, 918), [(1572, 1902), (2120, 2470), (2651, 3191)])]},
    "silver": {"hold": 600, "win": (462, 631), "full": (515, 600),
               "rows": [((381, 528), [(975, 1412), (1586, 1873), (2043, 2493), (2610, 3000), (3164, 3525)]),
                        ((576, 764), [(950, 1404), (1534, 1954), (2184, 2364), (2626, 3020), (3176, 3565)]),
                        ((782, 960), [(952, 1396), (1496, 1944), (2055, 2467), (2614, 3013), (3292, 3479)]),
                        ((1020, 1171), [(1587, 2039), (2161, 2434), (2572, 2871)])]},
}

# Upward drift (source px) of the logos while a tier fades out, measured by
# registration against the hold frame. Title just fades; silver crossfades out.
EXIT_DY = {
    "platinum": {353: -2, 354: -2, 355: -4, 356: -6, 357: -10, 358: -12, 359: -16, 360: -22},
    "gold": {452: -2, 453: -4, 454: -8, 455: -12, 456: -20, 457: -30, 458: -46, 459: -64},
}

# "2025" in the two lockups: hold frame, box of "202", x where the "5" starts,
# fitted Jost Italic weight / size (see README), and frames where it is on screen.
YEAR = {
    "l1": {"hold": 100, "box202": (2510, 902, 2734, 1008), "five": (2734, 895, 2830, 1015),
           "weight": 285, "size": 136.62, "frames": (38, 131)},
    "l2": {"hold": 180, "box202": (2520, 478, 2905, 665), "five": (2905, 470, 3060, 670),
           "weight": 250, "size": 249.30, "frames": (128, 228)},
}


def decode(video, vf, pix="gray", select=None):
    filt = (f"select={select}," if select else "") + vf
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", filt]
    if select:
        cmd += ["-vsync", "0"]
    cmd += ["-f", "rawvideo", "-pix_fmt", pix, "-"]
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def frame_full(video, n):
    raw = decode(video, "null", "bgr24", select=f"eq(n\\,{n})")
    return np.frombuffer(raw, np.uint8).reshape(SRC_H, SRC_W, 3)


def warp_about_centre(img, s, cx, cy, interp=cv2.INTER_LINEAR):
    M = np.array([[s, 0, cx - s * cx], [0, s, cy - s * cy]], np.float32)
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=interp)


def clean_curve(c, full):
    c = np.clip(c / max(np.median(c[full[0]:full[1]]), 1e-6), 0, 1.0)
    above = np.where(c > 0.5)[0]
    first, last = above[0], above[-1]
    on = first
    while on > 0 and 0.01 < c[on - 1] <= c[on]:
        on -= 1
    off = last
    while off < len(c) - 1 and 0.01 < c[off + 1] <= c[off]:
        off += 1
    out = np.zeros_like(c)
    out[on:off + 1] = c[on:off + 1]
    peak = int(np.argmax(out > 0.97)) if (out > 0.97).any() else first
    out[on:peak + 1] = np.maximum.accumulate(out[on:peak + 1])
    tail_start = int(np.where(out > 0.97)[0][-1]) if (out > 0.97).any() else last
    out[peak:tail_start + 1] = 1.0
    out[tail_start:off + 1] = np.minimum.accumulate(out[tail_start:off + 1])
    return out


def analyse_logos(video):
    small = np.frombuffer(decode(video, "scale=2304:672:flags=area"), np.uint8)
    small = small.reshape(-1, 672, 2304).astype(np.float32)
    meta = {"K": K, "centre": [CX, CY], "tiers": {}}
    for name, t in TIERS.items():
        hf = t["hold"]
        held = small[hf]
        bg = cv2.resize(cv2.medianBlur(cv2.resize(held, (576, 168), interpolation=cv2.INTER_AREA)
                                       .astype(np.uint8), 9), (2304, 672)).astype(np.float32)
        D = held - bg
        boxes = [(x0, y0, x1, y1) for (y0, y1), xs in t["rows"] for (x0, x1) in xs]
        raw = np.zeros((len(boxes), NFRAMES), np.float32)
        t0, t1 = t["win"]
        for f in range(t0, min(t1, NFRAMES)):
            W = warp_about_centre(D, 1 - K * (f - hf), CX / 2, CY / 2)
            for i, (x0, y0, x1, y1) in enumerate(boxes):
                X0, Y0, X1, Y1 = x0 // 2 - 8, y0 // 2 - 8, x1 // 2 + 8, y1 // 2 + 8
                w = W[Y0:Y1, X0:X1]
                F = small[f, Y0:Y1, X0:X1]
                m, ring = w > 25, w < 3
                b = np.median(F[ring])
                raw[i, f] = ((F[m] - b) * w[m]).sum() / (w[m] ** 2).sum()
        curves = [clean_curve(c, t["full"]) for c in raw]

        # Full-res removal mask, one label per slot so it can be time-gated.
        full = cv2.cvtColor(frame_full(video, hf), cv2.COLOR_BGR2GRAY).astype(np.float32)
        # dark-level background (erode ignores solid white logos), smoothed
        q = cv2.resize(full, (1152, 336), interpolation=cv2.INTER_AREA)
        q = cv2.GaussianBlur(cv2.erode(q, np.ones((61, 61), np.uint8)), (0, 0), 12)
        fbg = cv2.resize(q, (SRC_W, SRC_H)).astype(np.float32)
        ink = (full - fbg) > 10
        labels = np.zeros((SRC_H, SRC_W), np.uint8)
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            # filled rectangle around the logo ink: also covers dark logo plates
            pad = 14
            ys, xs = np.where(ink[y0 - pad:y1 + pad, x0 - pad:x1 + pad])
            rx0, ry0 = x0 - pad + xs.min() - 32, y0 - pad + ys.min() - 32
            rx1, ry1 = x0 - pad + xs.max() + 33, y0 - pad + ys.max() + 33
            labels[ry0:ry1, rx0:rx1] = i + 1
        cv2.imwrite(os.path.join(OUT, f"mask_{name}.png"), labels)
        meta["tiers"][name] = {
            "hold": hf,
            "boxes": boxes,
            "rows": [[list(r[0]), [list(x) for x in r[1]]] for r in t["rows"]],
            "curves": [[round(float(v), 4) for v in c] for c in curves],
            "exit_dy": {str(k): v for k, v in EXIT_DY.get(name, {}).items()},
        }
        on = [int(np.argmax(c > 0)) for c in curves]
        print(f"{name}: {len(boxes)} slots, fade-in starts {on}")
    return meta


def render_glyphs(text, weight, size, ss=4, pad=60):
    """Render each glyph of `text` separately at its pen position (Jost Italic)."""
    font = ImageFont.truetype(os.path.join(FONTS, "JostItalic.ttf"), int(round(size * ss)))
    font.set_variation_by_axes([weight])
    asc, desc = font.getmetrics()
    W = int(font.getlength(text)) + 2 * pad * ss
    H = asc + desc + 2 * pad * ss
    layers = []
    pen = pad * ss
    for ch in text:
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).text((pen, pad * ss), ch, font=font, fill=255)
        a = np.asarray(im, np.float32) / 255
        layers.append(cv2.resize(a, (W // ss, H // ss), interpolation=cv2.INTER_AREA))
        pen += font.getlength(ch)
    return layers


def analyse_year(video):
    X0, Y0, X1, Y1 = 1500, 380, 3500, 1100
    raw = decode(video, f"crop={X1 - X0}:{Y1 - Y0}:{X0}:{Y0}", select="between(n\\,25\\,235)")
    fr = np.frombuffer(raw, np.uint8).reshape(-1, Y1 - Y0, X1 - X0)
    off = 25
    meta = {}
    for key, y in YEAR.items():
        hf = y["hold"]
        held = fr[hf - off].astype(np.float32)
        bx0, by0, bx1, by1 = y["box202"]
        tpl = held[by0 - Y0:by1 - Y0, bx0 - X0:bx1 - X0]
        track = {}
        for n in range(y["frames"][0], y["frames"][1]):
            F = fr[n - off].astype(np.float32)
            r = cv2.matchTemplate(F, tpl, cv2.TM_CCOEFF_NORMED)
            _, mv, _, (mx, my) = cv2.minMaxLoc(r)
            if mv < 0.8:
                continue
            # sub-pixel refinement (parabola through neighbours)
            dx = dy = 0.0
            if 0 < mx < r.shape[1] - 1:
                a, b, c = r[my, mx - 1], r[my, mx], r[my, mx + 1]
                dx = 0.5 * (a - c) / (a - 2 * b + c + 1e-9)
            if 0 < my < r.shape[0] - 1:
                a, b, c = r[my - 1, mx], r[my, mx], r[my + 1, mx]
                dy = 0.5 * (a - c) / (a - 2 * b + c + 1e-9)
            track[n] = [round(float(mx + X0 + dx - bx0), 3), round(float(my + Y0 + dy - by0), 3)]

        # Matte of the reference "5" (hold frame) and Jost "5"/"6" aligned to it.
        fx0, fy0, fx1, fy1 = y["five"]
        five = np.clip((held[fy0 - Y0:fy1 - Y0, fx0 - X0:fx1 - X0] - 6) / 244, 0, 1)
        g5, g6 = render_glyphs("2025", y["weight"], y["size"])[3], render_glyphs("2026", y["weight"], y["size"])[3]
        ys, xs = np.where(g5 > 0.02)
        gy0, gx0 = ys.min() - 20, xs.min() - 20
        g5c = g5[gy0:ys.max() + 20, gx0:xs.max() + 20]
        r = cv2.matchTemplate(np.pad(five, 40), g5c, cv2.TM_CCORR_NORMED)
        _, mv, _, (mx, my) = cv2.minMaxLoc(r)
        # position of Jost glyph layer origin in source pixels
        ox, oy = fx0 - 40 + mx - gx0, fy0 - 40 + my - gy0
        ys6, xs6 = np.where(g6 > 0.002)
        sx0, sy0, sx1, sy1 = xs6.min() - 4, ys6.min() - 4, xs6.max() + 5, ys6.max() + 5
        six = g6[sy0:sy1, sx0:sx1]
        cv2.imwrite(os.path.join(OUT, f"six_{key}.png"), np.round(six * 255).astype(np.uint8))
        five_m = (five > 0.02).astype(np.uint8)
        cv2.imwrite(os.path.join(OUT, f"five_{key}.png"), five_m * 255)
        meta[key] = {
            "hold": hf,
            "track": track,
            "six_pos": [int(ox + sx0), int(oy + sy0)],
            "five_pos": [fx0, fy0],
            "box202": list(y["box202"]),
            "match": round(float(mv), 4),
        }
        print(f"year {key}: tracked {len(track)} frames, glyph match {mv:.3f}, 6 at {meta[key]['six_pos']}")
    return meta


def main():
    video = sys.argv[1]
    meta = {"source": os.path.basename(video), "fps": 25, "frames": NFRAMES,
            "src_size": [SRC_W, SRC_H]}
    meta["logos"] = analyse_logos(video)
    meta["year"] = analyse_year(video)
    with open(os.path.join(OUT, "analysis.json"), "w") as f:
        json.dump(meta, f)
    print("wrote", os.path.join(OUT, "analysis.json"))


if __name__ == "__main__":
    main()
