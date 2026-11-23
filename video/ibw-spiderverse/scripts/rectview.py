"""python rectview.py track x0 y0 x1 y1 f1 f2 ... -> work/rect_<track>.png stacked rectified patches with a fixed grid."""
import sys
from pathlib import Path
import cv2, numpy as np
W = Path(__file__).resolve().parent.parent / "work"
name = sys.argv[1]; x0, y0, x1, y1 = map(float, sys.argv[2:6]); fs = [int(a) for a in sys.argv[6:]]
d = np.load(W / "tracks" / f"{name}.npz"); Hs = {int(f): h for f, h in zip(d["frames"], d["H_raw"])}
S = 2.0; w, h = int((x1 - x0) * S), int((y1 - y0) * S)
T = np.array([[1 / S, 0, x0], [0, 1 / S, y0], [0, 0, 1]])
rows = []
for f in fs:
    im = cv2.imread(str(W / "frames" / f"{f:05d}.png"))
    r = cv2.warpPerspective(im, Hs[f] @ T, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_CUBIC)
    for x in range(0, w, 40): cv2.line(r, (x, 0), (x, h), (0, 255, 255), 1)
    for y in range(0, h, 40): cv2.line(r, (0, y), (w, y), (0, 255, 255), 1)
    cv2.putText(r, str(f), (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    rows.append(r)
cv2.imwrite(str(W / f"rect_{name}.png"), np.vstack(rows))
