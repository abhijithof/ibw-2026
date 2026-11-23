"""python trackcheck.py track x0 y0 x1 y1 [first last] : rectify the region (anchor coords) through the
track for every frame and phase-correlate against the previous frame's rectification.
Prints residual jitter (px, plate scale) for raw and smoothed homographies."""
import sys
from pathlib import Path
import cv2, numpy as np
W = Path(__file__).resolve().parent.parent / "work"
name = sys.argv[1]
x0, y0, x1, y1 = map(float, sys.argv[2:6])
d = np.load(W / "tracks" / f"{name}.npz")
fr = d["frames"]
a, b = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (fr[0], fr[-1])
S = 2.0
w, h = int((x1 - x0) * S), int((y1 - y0) * S)
T = np.array([[1 / S, 0, x0], [0, 1 / S, y0], [0, 0, 1]])  # rect px -> anchor
win = cv2.createHanningWindow((w, h), cv2.CV_32F)
def rect(f, H):
    g = cv2.cvtColor(cv2.imread(str(W / "frames" / f"{f:05d}.png")), cv2.COLOR_BGR2GRAY).astype(np.float32)
    m = cv2.imread(str(W / "matte_lo" / f"{f:05d}.png"), 0)
    r = cv2.warpPerspective(g, H @ T, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
    vis = cv2.warpPerspective(np.ones_like(g), H @ T, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
    rect.vis = vis.mean()
    r = np.where(vis > 0.5, r, r[vis > 0.5].mean() if (vis > 0.5).any() else 0)
    if m is not None:
        mm = cv2.warpPerspective(m.astype(np.float32), H @ T, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
        r = np.where(mm > 40, r.mean(), r)
    return r
def ecc(a, b):
    A = cv2.GaussianBlur(a, (0, 0), 1.2); B = cv2.GaussianBlur(b, (0, 0), 1.2)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        _, M = cv2.findTransformECC(A, B, M, cv2.MOTION_TRANSLATION,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4), None, 5)
    except cv2.error:
        return np.nan, np.nan
    return M[0, 2], M[1, 2]
res = {}
for key in ("H_raw", "H"):
    prev = None; js = []; drift = []
    ref = None
    for f, H in zip(fr, d[key]):
        if f < a or f > b: continue
        r = rect(f, H)
        if rect.vis < 0.75:
            prev = None
            continue
        if ref is None: ref = r
        if prev is not None:
            dx, dy = ecc(prev, r)
            js.append((f, dx / S, dy / S))
        ex, ey = (0, 0) if len(drift) % 10 else ecc(ref, r)
        drift.append((f, ex / S, ey / S))
        prev = r
    js = np.array(js); drift = np.array(drift)
    js = js[~np.isnan(js[:, 1])]; mag = np.hypot(js[:, 1], js[:, 2])
    drift = drift[~np.isnan(drift[:, 1])]; dm = np.hypot(drift[:, 1], drift[:, 2])
    worst = js[np.argsort(mag)[-5:], 0].astype(int).tolist()
    print(f"{name} {key:6s} jitter rms {np.sqrt((mag**2).mean()):.3f}px  p95 {np.percentile(mag,95):.3f}  max {mag.max():.2f} at {worst} | drift vs first max {dm.max():.2f}")
