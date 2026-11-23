"""Square face crops for the end-card roll call: video/public/img/av_<clip>.png"""
import subprocess, sys
from pathlib import Path
import cv2, numpy as np

ROOT = Path(__file__).resolve().parent.parent
CLIPS = ROOT / "video" / "public" / "clips"
OUT = ROOT / "video" / "public" / "img"
AT = {"pratik": 3.0, "kol491": 2.0, "abhishek": 1.0, "kol4274": 2.2, "kol0354": 2.0, "abhijit": 2.0, "shyam": 1.0}
det = cv2.FaceDetectorYN.create(str(ROOT / "models" / "yunet.onnx"), "", (1080, 1920), 0.4)
OUT.mkdir(parents=True, exist_ok=True)
for cid, t in AT.items():
    tmp = ROOT / "work" / f"still_{cid}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(CLIPS / f"{cid}.mp4"), "-frames:v", "1", str(tmp)], check=True)
    im = cv2.imread(str(tmp))
    _, faces = det.detect(im)
    x, y, w, h = faces[0][:4] if faces is not None else (390, 600, 300, 380)
    cx, cy, s = x + w / 2, y + h * 0.55, max(w, h) * 2.1
    x0, y0 = int(max(0, cx - s / 2)), int(max(0, cy - s / 2))
    crop = im[y0:y0 + int(s), x0:x0 + int(s)]
    cv2.imwrite(str(OUT / f"av_{cid}.png"), cv2.resize(crop, (420, 420), interpolation=cv2.INTER_AREA))
    print(cid, "face" if faces is not None else "FALLBACK", int(w), int(h))
