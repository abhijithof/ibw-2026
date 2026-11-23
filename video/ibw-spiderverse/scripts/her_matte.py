"""Isolate HER from the BiRefNet salient-object matte (which also grabs the bus, passers-by).

1. u2net_human_seg gives people-only masks (coarse).
2. Her blob is followed frame to frame by overlap with the previous frame's blob.
3. Final matte = BiRefNet (fine edges) gated by her dilated blob.
Writes work/her/%05d.png (1696x928) and work/her_lo/%05d.png (848x464).
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from rembg import new_session

WORK = Path(__file__).resolve().parent.parent / "work"
(WORK / "her").mkdir(exist_ok=True)
(WORK / "her_lo").mkdir(exist_ok=True)
sess = new_session("u2net_human_seg")
START = (305, 200)  # her position (plate px) in frame 1

frames = sorted((WORK / "frames").glob("*.png"))
prev = None
for k, f in enumerate(frames):
    img = Image.open(f).convert("RGB")
    hm = np.asarray(sess.predict(img)[0], np.float32) / 255  # people prob, plate size
    bi = cv2.imread(str(WORK / "matte_lo" / f.name), 0).astype(np.float32) / 255
    # people blobs: human seg OR'd with the parts of the salient matte touching a person
    people = (hm > 0.35).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(people, 8)
    best, score = 0, -1e9
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 150:
            continue
        blob = lab == i
        if prev is None:
            s = -np.hypot(*(cent[i] - START))
        else:
            s = (blob & prev).sum() / max(1, blob.sum()) + (blob & prev).sum() / max(1, prev.sum())
        if s > score:
            best, score = i, s
    if best == 0 or (prev is not None and score < 0.15):
        her = prev if prev is not None else np.zeros_like(people, bool)
        print(f"{f.name}: kept previous blob (score {score:.2f})", flush=True)
    else:
        her = lab == best
    prev = her
    gate = cv2.dilate(her.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    gate = cv2.GaussianBlur(gate.astype(np.float32), (0, 0), 3)
    lo = np.clip(bi * gate, 0, 1)
    cv2.imwrite(str(WORK / "her_lo" / f.name), (lo * 255).astype(np.uint8))
    hi = cv2.imread(str(WORK / "matte" / f.name), 0).astype(np.float32) / 255
    gh = cv2.resize(gate, (hi.shape[1], hi.shape[0]), interpolation=cv2.INTER_LINEAR)
    cv2.imwrite(str(WORK / "her" / f.name), (np.clip(hi * gh, 0, 1) * 255).astype(np.uint8))
    if k % 100 == 0:
        print(k, flush=True)
print("done")
