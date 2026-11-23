"""Build the Bronze variant of the plate (adds a Bronze Sponsor tier after Silver).

Timeline (output frames, 25 fps), derived from the reference's own transitions:
  0-569    the 2026 plate as is (silver tier)
  570-578  silver logos exit (engine; same curve and drift as the gold exit)
  570-590  pill morph silver -> bronze: label slides up and out, diagonal colour
           sweep, pill widens for the longer label, new label slides up in
  580-     bronze logos fade in with the silver stagger (engine)
  578-738  background = plate frames 470-630 (the silver hold and the original
           end crossfade), with the pill recoloured to bronze per frame (the
           moving sheen of the silver pill is kept)

    python -I prep/build_bronze.py            (needs assets/plate.mkv)
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "prep"))
from build_plate import rowwise_fill  # noqa: E402

AN = os.path.join(ROOT, "assets", "analysis")
PLATE = os.path.join(ROOT, "assets", "plate.mkv")
OUT = os.path.join(ROOT, "assets", "plate_bronze.mkv")
W, H = 4608, 1536
NSRC = 631

# --- timeline -------------------------------------------------------------
EXIT = 570            # silver logos start leaving (= gold exit 451 + 119)
CUT = 578             # background switches to the second silver-hold pass
OFFSET = 108          # output frame n >= CUT shows plate frame n - OFFSET
BG_X = (574, 584)     # background crossfade between the two passes
LOGO_SHIFT = 113      # bronze logo fade-ins = silver fade-ins + 113 (start 580)
NOUT = NSRC + OFFSET  # 739
XFADE_SRC = 612       # plate frames >= this crossfade back into the intro

# --- silver pill at plate frame 600 (zoom factor 1), output px --------------
K = 0.00019
C = (2304.0, 768.0)
PILL = {"cx": 2295.0, "cy": 269.0, "w": 581.0, "h": 131.0}
LINE_Y = 272.7
LABEL = {"cx": 2296.0, "cy": 270.5, "weight": 550, "size": 51.35, "track": 0.09}
WIDEN = 36.0          # "BRONZE" sets 36 px wider than "SILVER"
SLIDE = 78.0          # label slide distance

# silver pill luminance -> bronze colour ramp (RGB)
RAMP_T = np.array([0.0, 0.45, 0.65, 0.80, 1.0], np.float32)
RAMP_C = np.array([(70, 36, 16), (150, 86, 44), (198, 126, 74), (224, 158, 106), (255, 224, 192)], np.float32)
LABEL_RGB = np.array([28, 14, 6], np.float32)
COPPER = np.array([1.18, 0.78, 0.52], np.float32)


def smooth(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def zoom(f):
    return 1 - K * (f - 600)


def at(f, x, y):
    s = zoom(f)
    return C[0] + s * (x - C[0]), C[1] + s * (y - C[1])


def capsule(shape, x0, y0, cx, cy, w, h, ss=4):
    """Anti-aliased capsule alpha in a window whose top-left is (x0, y0)."""
    hh, ww = shape
    img = Image.new("L", (ww * ss, hh * ss), 0)
    r = h / 2
    box = [((cx - w / 2) - x0) * ss, ((cy - h / 2) - y0) * ss, ((cx + w / 2) - x0) * ss, ((cy + h / 2) - y0) * ss]
    ImageDraw.Draw(img).rounded_rectangle(box, radius=r * ss, fill=255)
    return cv2.resize(np.asarray(img, np.float32) / 255, (ww, hh), interpolation=cv2.INTER_AREA)


_label_cache = {}


def label_matte(text, scale):
    key = (text, round(scale, 4))
    if key not in _label_cache:
        ss = 4
        size = LABEL["size"] * scale
        font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Jost.ttf"), int(round(size * ss)))
        font.set_variation_by_axes([LABEL["weight"]])
        Wd = int(font.getlength(text) + len(text) * LABEL["track"] * size * ss + 80 * ss)
        Hd = int(size * ss * 1.8)
        im = Image.new("L", (Wd, Hd), 0)
        d = ImageDraw.Draw(im)
        x = 20 * ss
        for ch in text:
            d.text((x, int(size * ss * 0.2)), ch, font=font, fill=255)
            x += font.getlength(ch) + LABEL["track"] * size * ss
        a = cv2.resize(np.asarray(im, np.float32) / 255, (Wd // ss, Hd // ss), interpolation=cv2.INTER_AREA)
        ys, xs = np.where(a > 0.02)
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        # cap-height box centre (all caps: the ink box is the cap box)
        _label_cache[key] = a
    return _label_cache[key]


def paste(canvas, matte, cx, cy):
    """Add matte centred at (cx, cy) (sub-pixel) into canvas (max-combine)."""
    h, w = matte.shape
    M = np.array([[1, 0, cx - w / 2], [0, 1, cy - h / 2]], np.float32)
    layer = cv2.warpAffine(matte, M, (canvas.shape[1], canvas.shape[0]), flags=cv2.INTER_LINEAR)
    np.maximum(canvas, layer, out=canvas)


def window(f, extra=0.0):
    cx, cy = at(f, PILL["cx"], PILL["cy"])
    s = zoom(f)
    half_w = (PILL["w"] + WIDEN) * s / 2 + 40
    half_h = PILL["h"] * s / 2 + 40
    return int(cx - half_w), int(cy - half_h), int(np.ceil(cx + half_w)), int(np.ceil(cy + half_h))


def erase_pill(frame, f, win):
    """Remove the silver pill from a frame (background + line continue through)."""
    x0, y0, x1, y1 = win
    cx, cy = at(f, PILL["cx"], PILL["cy"])
    s = zoom(f)
    a = capsule((y1 - y0, x1 - x0), x0, y0, cx, cy, PILL["w"] * s + 6, PILL["h"] * s + 6)
    hole = a > 0.01
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    fill = rowwise_fill(reg, hole)
    soft = np.clip(a * 1.5, 0, 1)[..., None]
    out = frame.astype(np.float32)
    out[y0:y1, x0:x1] = reg * (1 - soft) + fill * soft
    return out


def blank_pill(frame, f, win):
    """Silver pill without its label, as float RGB in the window + its alpha."""
    x0, y0, x1, y1 = win
    s = zoom(f)
    cx, cy = at(f, PILL["cx"], PILL["cy"])
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    alpha = capsule(reg.shape[:2], x0, y0, cx, cy, PILL["w"] * s, PILL["h"] * s)
    # dark label strokes = darker than the pill body around them
    lum = cv2.cvtColor(np.clip(reg, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    body = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, np.ones((1, 61), np.uint8))
    inner = cv2.erode((alpha > 0.99).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    hole = ((body - lum) > 8) & inner
    hole = cv2.dilate(hole.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    hole &= cv2.erode((alpha > 0.99).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    # pill surface under the letters: per-channel closing removes the dark
    # strokes but keeps the sheen gradient
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 9))
    surface = cv2.morphologyEx(reg, cv2.MORPH_CLOSE, kern)
    surface = cv2.GaussianBlur(surface, (0, 0), 3)
    # use the rebuilt surface across the label band (whole inner pill around
    # the letters) so no anti-aliased letter edges survive
    band = cv2.dilate(hole.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 21))) > 0
    band &= inner
    soft = cv2.GaussianBlur(band.astype(np.float32), (0, 0), 4)[..., None]
    blank = reg * (1 - soft) + surface * soft
    return blank, alpha, (cx - x0, cy - y0), s


def widen(img, cx, extra):
    """Stretch the middle of the pill horizontally by `extra` px."""
    if extra <= 0.01:
        return img
    h, w = img.shape[:2]
    xs = np.arange(w, dtype=np.float32)
    core = 24.0
    mx = np.where(xs < cx - extra / 2 - core, xs + extra / 2,
                  np.where(xs > cx + extra / 2 + core, xs - extra / 2,
                           cx - core + (xs - (cx - extra / 2 - core)) * (2 * core) / (2 * core + extra)))
    mapx = np.repeat(mx[None, :], h, 0).astype(np.float32)
    mapy = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1)
    return cv2.remap(img, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def bronze(rgb):
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    t = np.clip((lum - 90) / 165, 0, 1)
    out = np.empty_like(rgb)
    for c in range(3):
        out[..., c] = np.interp(t, RAMP_T, RAMP_C[:, c])
    return out


def tint_line(frame, f, weight):
    if weight <= 0:
        return
    s = zoom(f)
    _, ly = at(f, 0, LINE_Y)
    y0, y1 = int(ly - 4 * s), int(np.ceil(ly + 4 * s)) + 1
    above = frame[y0 - 4].astype(np.float32)
    below = frame[y1 + 3].astype(np.float32)
    for y in range(y0, y1):
        t = (y - (y0 - 4)) / ((y1 + 3) - (y0 - 4))
        base = above * (1 - t) + below * t
        row = frame[y].astype(np.float32)
        exc = np.clip(row - base, 0, None)
        lum = exc @ np.array([0.299, 0.587, 0.114], np.float32)
        tinted = base + lum[:, None] * COPPER
        frame[y] = np.clip(row * (1 - weight) + tinted * weight, 0, 255)


def compose(frame, f, n_eff, win=None):
    """Silver->bronze state for output frame n_eff from plate frame f.

    Returns (background with the silver pill erased and the line tinted,
    bronze pill colour, pill alpha, window)."""
    win = win or window(f)
    x0, y0, x1, y1 = win
    bg = erase_pill(frame, f, win)
    tint_line(bg, f, smooth((n_eff - 574) / 12))
    blank, alpha, (pcx, pcy), s = blank_pill(frame, f, win)

    mix_t = smooth((n_eff - 574) / 12)
    extra = WIDEN * s * smooth((n_eff - 576) / 10)
    blank_w = widen(blank, pcx, extra)
    alpha_w = capsule(blank.shape[:2], 0, 0, pcx, pcy, PILL["w"] * s + extra, PILL["h"] * s)

    # diagonal colour sweep left -> right
    hh, ww = blank.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    span = ww + 0.6 * hh
    sweep = np.clip((mix_t * (span + 220) - (xx + 0.6 * yy)) / 220, 0, 1)[..., None]
    body = blank_w * (1 - sweep) + bronze(blank_w) * sweep

    # labels: silver slides up and out, bronze slides up in (clipped by the pill)
    text = np.zeros((hh, ww), np.float32)
    text_b = np.zeros((hh, ww), np.float32)
    lx, ly = at(f, LABEL["cx"], LABEL["cy"])
    lx, ly = lx - x0, ly - y0
    if n_eff < 576:
        u = np.clip((n_eff - 570) / 6, 0, 1)
        paste(text, label_matte("SILVER SPONSOR", s), lx, ly - SLIDE * s * u ** 2)
    if n_eff >= 580:
        u = np.clip((n_eff - 580) / 6, 0, 1)
        paste(text_b, label_matte("BRONZE SPONSOR", s), lx, ly + SLIDE * s * (1 - u) ** 2)
    inner = cv2.erode(alpha_w, np.ones((9, 9), np.uint8))
    silver_label = np.array([10, 9, 10], np.float32)
    body = body * (1 - (text * inner)[..., None]) + silver_label * (text * inner)[..., None]
    body = body * (1 - (text_b * inner)[..., None]) + LABEL_RGB * (text_b * inner)[..., None]
    return bg, body, alpha_w, win


def put(bg, body, alpha, win, opacity=1.0):
    x0, y0, x1, y1 = win
    a = alpha[..., None] * opacity
    bg[y0:y1, x0:x1] = bg[y0:y1, x0:x1] * (1 - a) + body * a
    return bg


def decoder(start):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-i", PLATE, "-vf", f"select=gte(n\\,{start})", "-vsync", "0",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3)


def main():
    only = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else None
    meta = json.load(open(os.path.join(AN, "analysis.json")))
    size = W * H * 3

    def read(dec):
        buf = dec.stdout.read(size)
        return np.frombuffer(buf, np.uint8).reshape(H, W, 3) if len(buf) == size else None

    dec_a = decoder(0)
    dec_b = decoder(BG_X[0] - OFFSET)
    enc = None
    if only is None:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{W}x{H}", "-r", "25", "-i", "-",
                                "-c:v", "libx264rgb", "-qp", "0", "-preset", "medium", "-x264-params", "keyint=25",
                                OUT], stdin=subprocess.PIPE)
    fa = fb = None
    ia, ib = -1, BG_X[0] - OFFSET - 1
    ref = None
    for n in range(NOUT):
        if n < BG_X[1]:
            fa = read(dec_a); ia += 1
        if n >= BG_X[0]:
            fb = read(dec_b); ib += 1
        if only is not None and n not in only and n != XFADE_SRC - 1 + OFFSET:
            continue
        if n < EXIT:
            out = fa
        elif n < BG_X[0]:
            out = put(*compose(fa, ia, n))
        elif n < BG_X[1]:
            # both background passes crossfaded; the pill comes from one pass
            w = float(smooth((n - BG_X[0]) / (BG_X[1] - BG_X[0])))
            if n < CUT:
                bg_a, body, alpha, win = compose(fa, ia, n)
                bg_b = erase_pill(fb, ib, window(ib))
                tint_line(bg_b, ib, smooth((n - 574) / 12))
            else:
                bg_b, body, alpha, win = compose(fb, ib, n)
                bg_a = erase_pill(fa, ia, window(ia))
                tint_line(bg_a, ia, smooth((n - 574) / 12))
            out = put(bg_a * (1 - w) + bg_b * w, body, alpha, win)
        elif ib < XFADE_SRC:
            layers = compose(fb, ib, n)
            out = put(layers[0].copy(), *layers[1:])
            if ib == XFADE_SRC - 1:
                ref = (fb.astype(np.float32), layers)
        else:
            # ending: the bands swell while the foreground fades. Measure how
            # visible the silver pill still is and fade the bronze one the same.
            ref_frame, (ref_bg, body, alpha, win) = ref
            x0, y0, x1, y1 = win
            bg = erase_pill(fb, ib, win)
            tint_line(bg, ib, 1.0)
            core = alpha > 0.99
            sil = ref_frame[y0:y1, x0:x1][core] - ref_bg[y0:y1, x0:x1][core]
            now = fb[y0:y1, x0:x1].astype(np.float32)[core] - bg[y0:y1, x0:x1][core]
            vis = float(np.clip((now * sil).sum() / max((sil * sil).sum(), 1e-6), 0, 1))
            out = put(bg, body, alpha, win, vis)
        out = np.clip(np.asarray(out, np.float32) + 0.5 if out.dtype != np.uint8 else out, 0, 255).astype(np.uint8)
        if only is not None:
            if n in only:
                cv2.imwrite(os.path.join(ROOT, "work", "dbg", f"bz_{n:03d}.png"), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
        else:
            enc.stdin.write(out.tobytes())
        if n % 50 == 0:
            print("frame", n, flush=True)
    if enc:
        enc.stdin.close()
        enc.wait()
    timeline = {"frames": NOUT, "exit": EXIT, "offset": OFFSET, "logo_shift": LOGO_SHIFT,
                "xfade_src": XFADE_SRC, "gold_exit_shift": EXIT - 451}
    meta["bronze"] = timeline
    with open(os.path.join(AN, "analysis.json"), "w") as f:
        json.dump(meta, f)
    print("done", NOUT, "frames ->", OUT)


if __name__ == "__main__":
    main()
