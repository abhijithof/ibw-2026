"""Frame-to-frame global motion (partial affine via KLT + RANSAC) -> work/motion.npy [N,4] (dx,dy,da,ds)."""
from pathlib import Path

import cv2
import numpy as np

WORK = Path(__file__).resolve().parent.parent / "work"
frames = sorted((WORK / "frames").glob("*.png"))
prev = cv2.cvtColor(cv2.imread(str(frames[0])), cv2.COLOR_BGR2GRAY)
out = [(0, 0, 0, 1)]
for f in frames[1:]:
    cur = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY)
    m = None
    mp = WORK / "matte_lo" / f.name
    mask = None
    if mp.exists():
        mask = (cv2.imread(str(mp), 0) < 60).astype(np.uint8) * 255
    p0 = cv2.goodFeaturesToTrack(prev, 600, 0.01, 8, mask=mask)
    p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, p0, None, winSize=(21, 21), maxLevel=3)
    g = st[:, 0] == 1
    M, inl = cv2.estimateAffinePartial2D(p0[g], p1[g], method=cv2.RANSAC, ransacReprojThreshold=2.0)
    da = np.arctan2(M[1, 0], M[0, 0])
    ds = np.hypot(M[0, 0], M[1, 0])
    out.append((M[0, 2], M[1, 2], da, ds))
    prev = cur
out = np.array(out)
np.save(WORK / "motion.npy", out)
cum = np.cumsum(out[:, :3], axis=0)
from scipy.ndimage import gaussian_filter1d
for k, name in enumerate(["x", "y", "a"]):
    hf = cum[:, k] - gaussian_filter1d(cum[:, k], 6)
    print(name, "jitter rms", hf.std().round(3), "max", np.abs(hf).max().round(3))
for s in range(0, len(out), 30):
    seg = out[s:s + 30]
    print(s // 30, np.round(seg[:, 0].sum(), 1), np.round(seg[:, 1].sum(), 1), np.round(np.degrees(seg[:, 2].sum()), 2), np.round(np.prod(seg[:, 3]), 3))
