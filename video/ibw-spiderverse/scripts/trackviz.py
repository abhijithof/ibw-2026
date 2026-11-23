"""python trackviz.py name [quad x0 y0 x1 y1] -> work/viz_<name>.mp4 + sheet: tracked grid over the plate."""
import sys, subprocess
from pathlib import Path
import cv2, numpy as np
W = Path(__file__).resolve().parent.parent / "work"
name = sys.argv[1]
d = np.load(W / "tracks" / f"{name}.npz")
x0, y0, x1, y1 = d["box"][0][0], d["box"][0][1], d["box"][2][0], d["box"][2][1]
if len(sys.argv) > 5:
    x0, y0, x1, y1 = map(float, sys.argv[2:6])
gx = np.linspace(x0, x1, 9); gy = np.linspace(y0, y1, 6)
segs = []
for x in gx: segs.append(np.float32([[x, y0], [x, y1]]))
for y in gy: segs.append(np.float32([[x0, y], [x1, y]]))
tmp = W / f"viz_{name}"; tmp.mkdir(exist_ok=True)
for f, H in zip(d["frames"], d["H"]):
    im = cv2.imread(str(W / "frames" / f"{f:05d}.png"))
    for s in segs:
        p = cv2.perspectiveTransform(s.reshape(-1, 1, 2), H).reshape(-1, 2)
        dense = np.linspace(p[0], p[1], 2)
        cv2.line(im, tuple(np.int32(p[0])), tuple(np.int32(p[1])), (0, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(im, str(f), (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    cv2.imwrite(str(tmp / f"{f:05d}.png"), im)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-start_number", str(d["frames"][0]), "-i", str(tmp / "%05d.png"),
                "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(W / f"viz_{name}.mp4")])
