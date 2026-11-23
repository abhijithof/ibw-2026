"""Spider-Verse graphic toolkit: halftone, ink panels, CMY misregistration, glitch, on-twos pops.

Everything works on premultiplied float32 RGBA numpy arrays (H, W, 4) in 0..1.
A Card is a canvas of Layers; each layer pops in on its own beat offset (animated on twos),
and the whole card gets misregistration + glitch, then it is handed to the compositor which
corner-pins it onto a tracked surface.
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
UF = Path.home() / "AppData/Local/Microsoft/Windows/Fonts"
FONTS = {
    "anton": ROOT / "work/fonts/Anton-Regular.ttf",
    "bangers": ROOT / "work/fonts/Bangers-Regular.ttf",
    "marker": UF / "PermanentMarker.ttf",
    "mono": UF / "SpaceMono-Bold.ttf",
    "monor": UF / "SpaceMono-Regular.ttf",
    "akira": UF / "Akira Expanded Demo.otf",
    "tag": UF / "FatWandals_PERSONAL.ttf",
}
LOGOS = Path.home() / "ibw-reel-generator/logos"

INK = (16, 10, 28)
PAPER = (255, 247, 230)
MAGENTA = (255, 44, 140)
CYAN = (0, 212, 255)
YELLOW = (255, 228, 54)
RED = (244, 42, 64)
VIOLET = (118, 64, 255)
BNB = (240, 185, 11)


def c01(c, a=1.0):
    return np.array([c[0] / 255 * a, c[1] / 255 * a, c[2] / 255 * a, a], np.float32)


_fc = {}


def font(name, size):
    k = (name, int(size))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(str(FONTS[name]), int(size))
    return _fc[k]


# ---------------------------------------------------------------- layer primitives

def blank(w, h):
    return np.zeros((h, w, 4), np.float32)


def over(dst, src, x=0, y=0):
    """Composite premultiplied src over dst in place, src placed at (x, y) (may clip)."""
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    d *= (1 - s[..., 3:4])
    d += s
    return dst


def pil_rgba(img: Image.Image):
    a = np.asarray(img.convert("RGBA"), np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return a


def fill_mask(mask, color):
    """mask (H,W) 0..1 -> premultiplied layer of a flat colour."""
    out = np.empty(mask.shape + (4,), np.float32)
    col = c01(color)
    out[..., :] = col
    out *= mask[..., None]
    return out


def poly_mask(w, h, pts, ss=3):
    im = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(im).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def stroke_mask(mask, width):
    """Outline band around a mask (outside), like a thick ink line."""
    k = int(width * 2 + 1)
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    return np.clip(cv2.dilate(mask, se) - mask * 0, 0, 1)


def text_mask(w, h, xy, text, fnt, anchor="la", ss=2, spacing=0, skew=0.0):
    """Antialiased text coverage mask; optional italic skew (shear)."""
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(fnt.path, fnt.size * ss)
    if spacing:
        x, y = xy[0] * ss, xy[1] * ss
        if anchor[0] in "mr":
            total = sum(f.getlength(ch) for ch in text) + spacing * ss * (len(text) - 1)
            x -= total / 2 if anchor[0] == "m" else total
        for ch in text:
            d.text((x, y), ch, font=f, fill=255, anchor="l" + anchor[1])
            x += f.getlength(ch) + spacing * ss
    else:
        d.text((xy[0] * ss, xy[1] * ss), text, font=f, fill=255, anchor=anchor)
    m = np.asarray(im, np.float32) / 255
    if skew:
        M = np.float32([[1, -skew, skew * xy[1] * ss], [0, 1, 0]])
        m = cv2.warpAffine(m, M, (w * ss, h * ss), flags=cv2.INTER_LINEAR)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)


def text_size(text, fnt):
    l, t, r, b = fnt.getbbox(text)
    return r - l, b - t


def halftone(w, h, density, cell=12.0, angle=0.38, ox=0.0, oy=0.0):
    """Round-dot halftone screen. density: scalar or (H,W) array in 0..1."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    c, s = math.cos(angle), math.sin(angle)
    u = ((x + ox) * c + (y + oy) * s) / cell
    v = (-(x + ox) * s + (y + oy) * c) / cell
    du, dv = u - np.round(u), v - np.round(v)
    d = np.sqrt(du * du + dv * dv)
    r = np.sqrt(np.clip(density, 0, 1)) * 0.64
    return np.clip((r - d) * cell * 0.9 + 0.5, 0, 1)


def lin_grad(w, h, angle, a=0.0, b=1.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    c, s = math.cos(angle), math.sin(angle)
    p = x * c + y * s
    p = (p - p.min()) / max(1e-6, p.max() - p.min())
    return a + (b - a) * p


def shift(layer, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(layer, M, (layer.shape[1], layer.shape[0]), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT)


def tint(layer, color, a=1.0):
    """Recolour a layer to a flat colour using its alpha."""
    return fill_mask(layer[..., 3] * a, color)


def logo(name, height, white=True):
    import json
    man = json.loads((LOGOS / "manifest.json").read_text())
    for tier in man["tiers"].values():
        for e in tier:
            if e["name"].lower() == name.lower():
                f = e.get("file_white") if white and e.get("file_white") else e["file"]
                im = Image.open(LOGOS / f).convert("RGBA")
                bb = im.getbbox()
                im = im.crop(bb)
                hh = int(height * e.get("scale", 1.0))
                im = im.resize((max(1, int(im.width * hh / im.height)), hh), Image.LANCZOS)
                return pil_rgba(im)
    raise KeyError(name)


# ---------------------------------------------------------------- building blocks

def ink_text(w, h, xy, text, fnt, fill=PAPER, stroke=8, stroke_col=INK, anchor="la", skew=0.0,
             spacing=0, fill_layer=None, shadow=None):
    """Comic display text: fill (flat or a supplied layer clipped to the glyphs), thick ink
    outline, optional hard offset shadow (dx, dy, colour)."""
    m = text_mask(w, h, xy, text, fnt, anchor, skew=skew, spacing=spacing)
    out = blank(w, h)
    st = stroke_mask(m, stroke) if stroke else m
    if shadow:
        dx, dy, col = shadow
        over(out, shift(fill_mask(st, col), dx, dy))
    if stroke:
        over(out, fill_mask(st, stroke_col))
    if fill_layer is not None:
        over(out, fill_layer * m[..., None])
    else:
        over(out, fill_mask(m, fill))
    return out


def panel(w, h, pts, fill=INK, border=PAPER, bw=7, shadow=(14, 14, MAGENTA), dots=None):
    """Skewed comic panel. dots = (colour, cell, angle, density-gradient-angle, lo, hi)."""
    m = poly_mask(w, h, pts)
    out = blank(w, h)
    st = stroke_mask(m, bw)
    if shadow:
        dx, dy, col = shadow
        over(out, shift(fill_mask(st, col), dx, dy))
    over(out, fill_mask(st, border))
    over(out, fill_mask(m, fill))
    if dots:
        col, cell, ang, gang, lo, hi = dots
        ht = halftone(w, h, lin_grad(w, h, gang, lo, hi), cell, ang)
        over(out, fill_mask(ht * m, col))
    return out


def caption(w, h, x, y, text, fnt, bg=YELLOW, fg=INK, pad=(22, 12), bw=5, skew=0.0, shadow=(8, 8, INK)):
    tw, th = text_size(text, fnt)
    bx0, by0 = x, y
    bx1, by1 = x + tw + pad[0] * 2, y + th + pad[1] * 2 + fnt.size * 0.18
    sk = skew * (by1 - by0)
    pts = [(bx0 + sk, by0), (bx1 + sk, by0), (bx1, by1), (bx0, by1)]
    out = panel(w, h, pts, fill=bg, border=INK, bw=bw, shadow=shadow)
    over(out, fill_mask(text_mask(w, h, (bx0 + pad[0] + sk * 0.5, by0 + pad[1]), text, fnt, "la"), fg))
    return out, (bx0, by0, bx1, by1)


def marker_line(w, h, pts, color, width=6, seed=0):
    """Hand-drawn wobbly polyline (marker pen)."""
    rng = np.random.default_rng(seed)
    pts = np.array(pts, np.float32)
    dense = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(2, int(np.linalg.norm(b - a) / 6))
        for k in range(n):
            dense.append(a + (b - a) * k / n)
    dense.append(pts[-1])
    dense = np.array(dense)
    dense += rng.normal(0, 0.9, dense.shape)
    ss = 3
    im = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(im).line([(float(x) * ss, float(y) * ss) for x, y in dense], fill=255, width=width * ss, joint="curve")
    m = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    return fill_mask(m, color)


def arrow(w, h, p0, p1, color, width=6, head=22, bend=0.25, seed=0):
    p0, p1 = np.array(p0, np.float32), np.array(p1, np.float32)
    mid = (p0 + p1) / 2
    nrm = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) * bend
    ctrl = mid + nrm
    ts = np.linspace(0, 1, 24)
    curve = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * ctrl + t * t * p1 for t in ts]
    out = marker_line(w, h, curve, color, width, seed)
    d = curve[-1] - curve[-4]
    d /= np.linalg.norm(d) + 1e-6
    n = np.array([-d[1], d[0]])
    over(out, marker_line(w, h, [p1 - d * head + n * head * 0.6, p1, p1 - d * head - n * head * 0.6], color, width, seed + 1))
    return out


def star_burst(w, h, cx, cy, r0, r1, n=14, color=YELLOW, seed=0, border=INK, bw=5):
    rng = np.random.default_rng(seed)
    pts = []
    for k in range(n * 2):
        a = k / (n * 2) * 2 * math.pi
        r = (r1 if k % 2 == 0 else r0) * (1 + rng.uniform(-0.08, 0.08))
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return panel(w, h, pts, fill=color, border=border, bw=bw, shadow=(8, 8, INK))


# ---------------------------------------------------------------- animation

def twos(t):
    """Quantise a frame index to 'on twos' animation."""
    return int(t) // 2 * 2


POP_SCALE = {0: 0.55, 2: 1.14, 4: 0.96, 6: 1.01}


def bbox(layer):
    a = layer[..., 3] > 0.01
    ys, xs = np.where(a)
    if len(xs) == 0:
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def scale_about(layer, s, cx, cy, sy=None):
    sy = s if sy is None else sy
    M = np.float32([[s, 0, cx - s * cx], [0, sy, cy - sy * cy]])
    return cv2.warpAffine(layer, M, (layer.shape[1], layer.shape[0]), flags=cv2.INTER_LINEAR)


def misreg(card, amt, t, seed=0):
    """Offset-print look: cyan + magenta ghosts of the card's silhouette under it."""
    if amt <= 0.05:
        return card
    rng = np.random.default_rng(seed * 1000 + twos(t))
    j = rng.uniform(-0.35, 0.35, 4)
    out = blank(card.shape[1], card.shape[0])
    over(out, shift(tint(card, CYAN, 0.85), -amt * (1 + j[0]), amt * 0.4 * (1 + j[1])))
    over(out, shift(tint(card, MAGENTA, 0.85), amt * (1 + j[2]), -amt * 0.4 * (1 + j[3])))
    over(out, card)
    return out


def glitch(card, amt, t, seed=0, blocks=True):
    """Spider-Verse 'dimension glitch': sliced bands displaced sideways with RGB split,
    plus flat blocks of palette colour. amt 0..1."""
    if amt <= 0.01:
        return card
    h, w = card.shape[:2]
    rng = np.random.default_rng(seed * 7919 + twos(t))
    out = card.copy()
    nb = int(3 + amt * 9)
    for _ in range(nb):
        y0 = int(rng.uniform(0, h))
        bh = int(rng.uniform(0.02, 0.12) * h * (0.5 + amt))
        y1 = min(h, y0 + bh)
        dx = int(rng.normal(0, 0.08 * w * amt))
        band = np.roll(card[y0:y1], dx, axis=1)
        if rng.random() < 0.5:  # RGB split inside the band
            sp = int(6 + 18 * amt)
            band = band.copy()
            band[..., 0] = np.roll(band[..., 0], sp, axis=1)
            band[..., 2] = np.roll(band[..., 2], -sp, axis=1)
            band[..., 3] = np.maximum(band[..., 3], np.maximum(band[..., 0], band[..., 2]))
        out[y0:y1] = band
    if blocks:
        bb = bbox(card)
        if bb:
            x0, y0, x1, y1 = bb
            for _ in range(int(2 + amt * 10)):
                bw_ = int(rng.uniform(0.02, 0.14) * (x1 - x0))
                bh_ = int(rng.uniform(0.01, 0.06) * (y1 - y0) + 3)
                bx = int(rng.uniform(x0 - 0.1 * (x1 - x0), x1))
                by = int(rng.uniform(y0, y1))
                col = [CYAN, MAGENTA, YELLOW, PAPER, INK][rng.integers(0, 5)]
                blk = fill_mask(np.ones((bh_, bw_), np.float32), col)
                if rng.random() < 0.5:
                    blk = fill_mask(halftone(bw_, bh_, 0.5, 6), col)
                over(out, blk, bx, by)
    return out


class Layer:
    def __init__(self, img, offset=0, pop=True, anchor=None):
        self.img = img
        self.offset = offset
        self.pop = pop
        bb = bbox(img)
        if anchor is None and bb:
            anchor = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
        self.anchor = anchor or (img.shape[1] / 2, img.shape[0] / 2)


class Card:
    """A set of layers on one canvas. render(t, life) -> premultiplied RGBA for local frame t
    of a card that lives `life` frames (pop in at 0, glitch out at the end)."""

    def __init__(self, w, h, seed=0, out_len=8, hold_glitch_every=0, misreg_hold=3.0):
        self.w, self.h = w, h
        self.layers: list[Layer] = []
        self.seed = seed
        self.out_len = out_len
        self.hold_glitch_every = hold_glitch_every
        self.misreg_hold = misreg_hold
        self.dynamic = []  # callables (t) -> layer, drawn on top (tickers, counters...)

    def add(self, img, offset=0, pop=True, anchor=None):
        self.layers.append(Layer(img, offset, pop, anchor))
        return self

    def render(self, t, life):
        out = blank(self.w, self.h)
        to_end = life - 1 - t
        for L in self.layers:
            tl = t - L.offset
            if tl < 0:
                continue
            tq = twos(tl)
            img = L.img
            if L.pop and tq < 8:
                s = POP_SCALE.get(tq, 1.0)
                img = scale_about(img, s, *L.anchor)
                if tq == 0:  # flash frame: solid silhouette
                    img = tint(img, PAPER if (self.seed + L.offset) % 2 else YELLOW)
            over(out, img)
        for fn in self.dynamic:
            over(out, fn(t))
        # exit: squash to a line with heavy glitch
        g = 0.0
        if to_end < self.out_len:
            k = 1 - to_end / self.out_len
            g = 0.25 + 0.75 * k
            if to_end < 3:
                cx, cy = self.w / 2, self.h / 2
                bb = bbox(out)
                if bb:
                    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
                out = scale_about(out, 1.0 + 0.25 * (3 - to_end), cx, cy, sy=max(0.04, to_end / 3 * 0.6))
        if t < 6:
            g = max(g, 0.6 * (1 - t / 6))
        if self.hold_glitch_every and t > 12 and to_end > self.out_len:
            ph = (t + self.seed * 5) % self.hold_glitch_every
            if ph < 3:
                g = max(g, 0.35)
        out = glitch(out, g, t, self.seed)
        mr = self.misreg_hold + (14 if t < 6 else 0) + 16 * (g if to_end < self.out_len else 0)
        return misreg(out, mr, t, self.seed)
