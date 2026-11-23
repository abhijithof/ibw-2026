"""Adaptive exposure fix for the Sony master (yuv420p, Y recorded 16-255).

1. Soft-knee super-white roll-off (Y 190-255 -> 190-235) on every frame:
   players clip >235, which blows out faces/LED text.
2. Per-shot black-point + gamma pull-down, driven by how lifted the shot is
   (close-ups on the LED wall read milky: Y p2 45-76 vs ~26 on wide shots).
   Smoothed over +-1 s inside a shot, never across a cut.
"""
import numpy as np

KNEE, TOP = 190, 235
BLACK_REF = 22.0      # wide-shot p2 black level (no correction at/below this)
B_MAX = 50.0
MED_REF, MED_SPAN, G_MAX = 70.0, 60.0, 0.28
SAT_BOOST = 0.12

_i = np.arange(256, dtype=np.float64)
_x = np.clip((_i - KNEE) / (255 - KNEE), 0, 1)
KNEE_LUT = np.where(_i <= KNEE, _i, KNEE + (TOP - KNEE) * (1 - (1 - _x) ** ((255 - KNEE) / (TOP - KNEE))))


def frame_stats(y_small):
    p2, p50 = np.percentile(y_small, [2, 50])
    hist = np.bincount((y_small >> 3).ravel(), minlength=32).astype(np.float32)
    return p2, p50, hist / hist.sum()


def params(p2, p50):
    b = float(np.clip(p2 - BLACK_REF, 0, B_MAX))
    g = 1.0 + float(np.clip((p50 - MED_REF) / MED_SPAN, 0, 1)) * G_MAX
    return b, g


def luts(b, g):
    v = (KNEE_LUT - 16) / 219.0
    bb = b / 219.0
    v = np.clip((v - bb) / (1 - bb), 0, 1) ** g
    ylut = np.clip(np.round(16 + 219 * v), 0, 255).astype(np.uint8)
    s = 1.0 + SAT_BOOST * min(1.0, b / 30.0)
    clut = np.clip(np.round(128 + (_i - 128) * s), 0, 255).astype(np.uint8)
    return ylut, clut


def is_cut(h0, h1, s0, s1):
    return float(np.abs(h0 - h1).sum()) > 0.45 or float(np.abs(s0.astype(np.int16) - s1).mean()) > 28
