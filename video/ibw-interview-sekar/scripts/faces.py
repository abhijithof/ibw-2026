"""Track Sekar's face (rightmost large face) every 5th frame -> work/faces.json [t, cx, cy, w]."""
import cv2, json, numpy as np, subprocess
SRC = r"C:/Users/USER/Downloads/Telegram Desktop/IMG_5647_cleaned.MOV"
det = cv2.FaceDetectorYN.create(r"C:/Users/USER/ibw-pip-generator/models/yunet.onnx", "", (960, 540), 0.6)
cap = cv2.VideoCapture(SRC); fps = cap.get(cv2.CAP_PROP_FPS); i = 0; out = []
while True:
    ok, f = cap.read()
    if not ok: break
    if i % 5 == 0:
        s = cv2.resize(f, (960, 540)); _, fs = det.detect(s)
        fs = [] if fs is None else fs
        r = [x for x in fs if x[0] * 2 > 900]           # right half = Sekar
        l = [x for x in fs if x[0] * 2 <= 900]
        row = {"t": i / fps}
        if r: x = max(r, key=lambda x: x[2]); row["s"] = [float((x[0] + x[2] / 2) * 2), float((x[1] + x[3] / 2) * 2), float(x[2] * 2)]
        if l: x = max(l, key=lambda x: x[2]); row["i"] = [float((x[0] + x[2] / 2) * 2), float((x[1] + x[3] / 2) * 2), float(x[2] * 2)]
        out.append(row)
    i += 1
json.dump(out, open("work/faces.json", "w"))
s = np.array([r["s"] for r in out if "s" in r]); print(len(out), len(s), s.min(0).round(), s.max(0).round(), s.mean(0).round())
ii = np.array([r["i"] for r in out if "i" in r]); print(len(ii), ii.min(0).round(), ii.max(0).round())
