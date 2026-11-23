"""python grid.py frame [frame...] -> work/grid_<n>.png : frame at 2x with a 50px coordinate grid (848 space)."""
import sys
from pathlib import Path
import cv2
W = Path(__file__).resolve().parent.parent / "work"
for a in sys.argv[1:]:
    n = int(a)
    im = cv2.imread(str(W / "frames" / f"{n:05d}.png"))
    im = cv2.resize(im, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    for x in range(0, 848, 50):
        cv2.line(im, (int(x * 1.5), 0), (int(x * 1.5), im.shape[0]), (0, 255, 255) if x % 100 == 0 else (0, 140, 140), 1)
        cv2.putText(im, str(x), (int(x * 1.5) + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    for y in range(0, 464, 50):
        cv2.line(im, (0, int(y * 1.5)), (im.shape[1], int(y * 1.5)), (0, 255, 255) if y % 100 == 0 else (0, 140, 140), 1)
        cv2.putText(im, str(y), (2, int(y * 1.5) - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    cv2.putText(im, f"#{n}", (im.shape[1] - 90, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
    cv2.imwrite(str(W / f"grid_{n}.png"), im)
