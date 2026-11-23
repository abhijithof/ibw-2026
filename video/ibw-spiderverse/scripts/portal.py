"""Spider-Verse portal: jagged multicolour energy ring + 'other dimension' void.

render_portal(world, cx, cy, R, t, seed) -> (inside, ring)
    inside : (H,W) 0..1, 1 inside the ring aperture
    ring   : premultiplied RGBA of the ring energy, glitch shards and glow
void(world, t) -> RGB of the alternate universe (duotone comic version of the scene)
"""
import math

import cv2
import numpy as np

from gfx import CYAN, INK, MAGENTA, PAPER, VIOLET, YELLOW, halftone, twos

_grid = {}


def grid(h, w):
    if (h, w) not in _grid:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        _grid[(h, w)] = (x, y)
    return _grid[(h, w)]


def col(c):
    return np.array(c, np.float32) / 255


def render_portal(shape, cx, cy, R, t, seed=0, aspect=1.25, energy=1.0):
    h, w = shape
    x, y = grid(h, w)
    tq = twos(t)
    dx, dy = x - cx, (y - cy) / aspect
    d = np.sqrt(dx * dx + dy * dy)
    th = np.arctan2(dy, dx)
    rng = np.random.default_rng(seed * 31 + tq)
    ph = rng.uniform(0, 2 * math.pi, 6)
    jag = (0.045 * np.sin(5 * th + ph[0]) + 0.03 * np.sin(11 * th + ph[1]) + 0.018 * np.sin(23 * th + ph[2])
           + 0.012 * np.sin(41 * th + ph[3]))
    e = d - R * (1 + jag)
    sc = max(1.0, R / 260) ** 0.5  # ring thickness grows a little with size
    inside = np.clip(0.5 - e / (2.0 * sc), 0, 1)

    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)

    def band(center, width, color, mask=None, alpha=1.0):
        nonlocal rgb, a
        m = np.exp(-((e - center * sc) / (width * sc)) ** 2) * alpha * energy
        if mask is not None:
            m = m * mask
        rgb[:] = rgb * (1 - m[..., None]) + col(color) * m[..., None]
        a[:] = a + m * (1 - a)

    rot = tq * 0.05
    dash1 = (np.sin(18 * th + rot * 3 + ph[4]) > -0.2).astype(np.float32)
    dash2 = (np.sin(9 * th - rot * 5 + ph[5]) > 0.3).astype(np.float32)
    dash3 = (np.sin(31 * th + rot * 7) > 0.55).astype(np.float32)
    # outer glow (magenta haze with halftone)
    glow = np.exp(-np.clip(e, 0, None) / (60 * sc)) * (e > 0) * 0.55 * energy
    ht = halftone(w, h, glow * 1.2, 9, 0.5)
    rgb[:] = rgb * (1 - (ht * 0.8)[..., None]) + col(MAGENTA) * (ht * 0.8)[..., None]
    a[:] = np.maximum(a, ht * 0.8)
    band(34, 5, YELLOW, dash3)
    band(22, 6, CYAN, dash2)
    band(12, 7, MAGENTA)
    band(5, 4.5, VIOLET, dash1)
    band(0, 3.2, PAPER)
    band(-6, 3, CYAN, dash1, 0.8)
    ring = np.dstack([rgb * a[..., None], a]).astype(np.float32)

    # glitch shards hugging the ring
    n = int(14 + 10 * energy)
    for k in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        rr = R * (1 + rng.uniform(-0.04, 0.14))
        px = int(cx + math.cos(ang) * rr)
        py = int(cy + math.sin(ang) * rr * aspect)
        bw = int(rng.uniform(10, 46) * sc)
        bh = int(rng.uniform(4, 16) * sc)
        c = col([CYAN, MAGENTA, YELLOW, PAPER, VIOLET][rng.integers(0, 5)])
        x0, y0, x1, y1 = max(0, px - bw // 2), max(0, py - bh // 2), min(w, px + bw // 2), min(h, py + bh // 2)
        if x1 > x0 and y1 > y0:
            ring[y0:y1, x0:x1, :3] = c
            ring[y0:y1, x0:x1, 3] = 1
    return inside, ring


def void(world, t, seed=0, zoom=1.22, spin=0.0):
    """Alternate-universe version of the frame: rotated/zoomed duotone comic with halftone and
    radial speed lines."""
    h, w = world.shape[:2]
    tq = twos(t)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), spin + tq * 0.15, zoom + tq * 0.002)
    v = cv2.warpAffine(world, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    L = cv2.cvtColor(v, cv2.COLOR_RGB2GRAY)
    L = cv2.GaussianBlur(L, (0, 0), 1.5)
    q = np.clip(np.floor(L * 4.0) / 3.0, 0, 1)
    pal = [col(INK), col(VIOLET) * 0.8, col(MAGENTA), col(YELLOW)]
    out = np.zeros_like(v)
    for k, c in enumerate(pal):
        m = (np.abs(q - k / 3.0) < 1e-3).astype(np.float32)
        out += m[..., None] * c
    ht = halftone(w, h, np.clip(L * 1.4, 0, 1) * 0.6, 8, 0.4, tq * 1.5, 0)
    out = out * (1 - ht[..., None] * 0.35) + col(CYAN) * ht[..., None] * 0.35
    # radial speed lines
    x, y = grid(h, w)
    th = np.arctan2(y - h / 2, x - w / 2)
    rng = np.random.default_rng(seed + tq)
    lines = np.sin(th * 90 + rng.uniform(0, 6.28)) * np.sin(th * 37 + rng.uniform(0, 6.28))
    r = np.sqrt((x - w / 2) ** 2 + (y - h / 2) ** 2) / (0.5 * math.hypot(w, h))
    sl = ((lines > 0.86) * np.clip(r * 1.6 - 0.35, 0, 1)).astype(np.float32)
    out = out * (1 - sl[..., None] * 0.7) + col(PAPER) * sl[..., None] * 0.7
    return np.clip(out, 0, 1)
