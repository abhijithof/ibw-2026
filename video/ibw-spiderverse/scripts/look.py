"""Global Spider-Verse look on the footage: grade, ink lines, halftone shading, print texture,
chromatic aberration. All float32 RGB 0..1 at output resolution."""
import math

import cv2
import numpy as np

from gfx import halftone, twos

_cache = {}


def _static(h, w):
    if (h, w) not in _cache:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        nx, ny = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2)
        r2 = nx * nx + ny * ny
        vig = 1 - 0.22 * np.clip(r2 - 0.25, 0, None)
        dots = [halftone(w, h, 1.0, 7.0, 0.35, k * 2.3, k * 1.7) for k in range(2)]
        _cache[(h, w)] = dict(x=x, y=y, nx=nx, ny=ny, r2=r2, vig=vig.astype(np.float32))
    return _cache[(h, w)]


def grade(img):
    # contrast S-curve, shadows to violet-blue, highlights warm, saturation up
    L = img.mean(axis=2, keepdims=True)
    img = img + (img - L) * 0.28
    s = np.clip(img, 0, 1)
    s = s * s * (3 - 2 * s) * 0.35 + s * 0.65
    sh = np.clip(1 - L * 2.2, 0, 1)
    s = s + sh * np.array([0.018, -0.004, 0.05], np.float32)
    hi = np.clip(L * 2 - 1, 0, 1)
    s = s + hi * np.array([0.03, 0.012, -0.02], np.float32)
    return np.clip(s, 0, 1)


def ink_lines(img, strength=0.38):
    g = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    g = cv2.bilateralFilter(g, 7, 40, 5)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy) / 255.0
    e = np.clip((mag - 0.55) / 0.6, 0, 1)
    e = cv2.GaussianBlur(e, (0, 0), 0.7)
    return img * (1 - strength * e[..., None])


def halftone_shading(img, t, strength=0.36):
    h, w = img.shape[:2]
    L = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    Ls = cv2.GaussianBlur(L, (0, 0), 2.0)
    dens = np.clip((0.36 - Ls) / 0.36, 0, 1) * 0.75
    ht = halftone(w, h, dens, 6.5, 0.38)
    tintc = np.array([0.10, 0.04, 0.24], np.float32)
    k = (ht * strength)[..., None]
    return img * (1 - k) + img * k * tintc * 2.2


def chroma(img, amt=2.2):
    h, w = img.shape[:2]
    st = _static(h, w)
    out = img.copy()
    for ch, s in ((0, amt), (2, -amt)):
        mx = (st["x"] + st["nx"] * s * np.abs(st["nx"])).astype(np.float32)
        my = (st["y"] + st["ny"] * s * 0.6 * np.abs(st["ny"])).astype(np.float32)
        out[..., ch] = cv2.remap(img[..., ch], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return out


def grain(img, t, amt=0.022):
    h, w = img.shape[:2]
    rng = np.random.default_rng(twos(t))
    n = rng.normal(0, 1, (h // 2, w // 2)).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
    return img + n[..., None] * amt * (0.4 + 0.6 * (1 - img))


def style_footage(img, t):
    img = grade(img)
    img = ink_lines(img)
    img = halftone_shading(img, t)
    return img


def lens(img, t, chroma_amt=2.2):
    h, w = img.shape[:2]
    st = _static(h, w)
    img = chroma(img, chroma_amt)
    img = img * st["vig"][..., None]
    img = grain(img, t)
    return np.clip(img, 0, 1)


def frame_glitch(img, amt, t, seed=0):
    """Full-frame dimension glitch burst (used on hits/transitions)."""
    if amt <= 0.01:
        return img
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed * 101 + twos(t))
    out = img.copy()
    sp = int(4 + 18 * amt)
    out[..., 0] = np.roll(img[..., 0], sp, axis=1)
    out[..., 2] = np.roll(img[..., 2], -sp, axis=1)
    for _ in range(int(3 + 10 * amt)):
        y0 = int(rng.uniform(0, h))
        bh = int(rng.uniform(0.01, 0.07) * h)
        dx = int(rng.normal(0, 0.06 * w * amt))
        out[y0:y0 + bh] = np.roll(out[y0:y0 + bh], dx, axis=1)
    from gfx import CYAN, MAGENTA, PAPER, YELLOW
    for _ in range(int(2 + 8 * amt)):
        bw, bh = int(rng.uniform(0.03, 0.2) * w), int(rng.uniform(0.008, 0.04) * h)
        bx, by = int(rng.uniform(0, w - bw)), int(rng.uniform(0, h - bh))
        c = np.array([CYAN, MAGENTA, YELLOW, PAPER][rng.integers(0, 4)], np.float32) / 255
        out[by:by + bh, bx:bx + bw] = c
    return out
