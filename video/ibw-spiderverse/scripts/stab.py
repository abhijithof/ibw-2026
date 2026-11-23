"""Smooth out walking bob, then map the 848x464 plate to the 1920x1080 output.

Writes work/stab.npz: O[n-1] = 3x3 matrix taking plate pixels of frame n to output pixels.
Only high-frequency translation (and a little roll) is removed; the camera move itself stays.
"""
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

WORK = Path(__file__).resolve().parent.parent / "work"
OUT_W, OUT_H = 1920, 1080
PW, PH = 848, 464
ZOOM = 1.05
SIGMA = 7.0
LIM = np.array([13.0, 10.0])  # px (plate) of correction allowed in x, y
ROLL_LIM = np.radians(0.35)

m = np.load(WORK / "motion.npy")  # per-frame dx, dy, dangle, dscale (frame-to-frame)
cum = np.cumsum(m[:, :3], axis=0)
smooth = np.stack([gaussian_filter1d(cum[:, k], SIGMA, mode="nearest") for k in range(3)], 1)
corr = smooth - cum
corr[:, :2] = LIM * np.tanh(corr[:, :2] / LIM)
corr[:, 2] = ROLL_LIM * np.tanh(corr[:, 2] / ROLL_LIM)

s = OUT_H / PH * ZOOM
O = []
for dx, dy, da in corr:
    c, sn = np.cos(da), np.sin(da)
    # rotate about plate centre, translate, scale about centre into output centre
    T1 = np.array([[1, 0, -PW / 2], [0, 1, -PH / 2], [0, 0, 1]])
    R = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])
    T2 = np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]])
    S = np.array([[s, 0, OUT_W / 2], [0, s, OUT_H / 2], [0, 0, 1]])
    O.append(S @ T2 @ R @ T1)
O = np.array(O)
np.savez(WORK / "stab.npz", O=O, corr=corr)
print("max corr px", np.abs(corr[:, :2]).max(0).round(2), "roll deg", np.degrees(np.abs(corr[:, 2]).max()).round(3))
