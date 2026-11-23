"""Pick the best photo per person from photos/cand/<slug>/ without a human in the loop:
1. YuNet finds faces, SFace embeds the main face of every candidate.
2. The person's identity = the candidate most similar to all the others (search results are mostly the right
   person; lookalikes, AI fakes and other people fall outside that cluster).
3. Among same-identity photos, score sharpness of the face, head-and-shoulders room and a lone subject.
Writes photos/<slug>.jpg plus photos/picks.json, and review sheets out/review/picks_*.jpg.
usage: python scripts/pick_photos.py [slug ...]"""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parent.parent
MATCH = 0.363  # SFace cosine threshold for "same person"

det = None
rec = cv2.FaceRecognizerSF.create(str(ROOT / "models" / "sface.onnx"), "")


def faces(bgr):
    global det
    h, w = bgr.shape[:2]
    if det is None:
        det = cv2.FaceDetectorYN.create(str(ROOT / "models" / "yunet.onnx"), "", (w, h), 0.75)
    det.setInputSize((w, h))
    _, f = det.detect(bgr)
    return [] if f is None else sorted(f, key=lambda r: -r[2] * r[3])


def analyse(path):
    try:
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    except Exception:
        return None
    k = min(1.0, 1400 / max(im.size))
    small = im.resize((round(im.width * k), round(im.height * k))) if k < 1 else im
    bgr = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2BGR)
    fs = faces(bgr)
    if not fs:
        return None
    f = fs[0]
    emb = rec.feature(rec.alignCrop(bgr, f)).flatten()
    emb /= np.linalg.norm(emb)
    x, y, fw, fh = (float(v) / k for v in f[:4])
    W, H = im.size
    others = [g for g in fs[1:] if g[2] * g[3] > 0.25 * f[2] * f[3]]
    return {"file": path.name, "W": W, "H": H, "face": [x, y, fw, fh], "emb": emb, "n_big_faces": 1 + len(others),
            "det": float(f[-1])}


def score(c):
    W, H = c["W"], c["H"]
    x, y, fw, fh = c["face"]
    below = (H - (y + fh)) / fh        # room under the chin, in face heights (shoulders/chest)
    above = y / fh                     # headroom
    side = min(x, W - x - fw) / fw     # room either side of the face
    s = min(fw, 420) / 420 * 3         # face resolution, saturating at 420px wide
    s += min(below, 1.6) / 1.6 * 3     # want shoulders in frame
    s += min(above, 0.5) / 0.5 * 1     # don't want the hair cut off
    s += min(side, 1.0) * 1
    s -= 2.5 * (c["n_big_faces"] - 1)  # other people of similar size in shot
    s -= 3 if fw < 150 else 0          # too small to upscale cleanly
    return s


def pick(slug):
    d = ROOT / "photos" / "cand" / slug
    cands = [c for c in (analyse(p) for p in sorted(d.glob("[0-9][0-9].*"))) if c]
    if not cands:
        return None
    E = np.stack([c["emb"] for c in cands])
    sim = E @ E.T
    support = (sim > MATCH).sum(1)
    medoid = int(np.argmax(support + sim.mean(1)))
    same = [i for i in range(len(cands)) if sim[medoid, i] > MATCH]
    for i in same:
        cands[i]["score"] = score(cands[i])
    ranked = sorted(same, key=lambda i: -cands[i]["score"])
    c = cands[ranked[0]]
    return {"slug": slug, "file": c["file"], "score": round(float(c["score"]), 2), "support": int(support[medoid]),
            "n": len(cands), "face_w": round(c["face"][2]), "size": [c["W"], c["H"]],
            "top": [cands[i]["file"] for i in ranked[:4]]}


def sheet(picks, out):
    """One row per person: their top candidates, labelled A-D, so a human can confirm or swap."""
    th = 230
    rows = []
    for p in picks:
        row = Image.new("RGB", (160 + 4 * th, th), "white")
        ImageDraw.Draw(row).text((4, 8), p["slug"] + f"\nsup {p['support']}/{p['n']}", fill="black")
        for j, f in enumerate(p.get("top", [p["file"]])):
            im = ImageOps.exif_transpose(Image.open(ROOT / "photos" / "cand" / p["slug"] / f)).convert("RGB")
            im.thumbnail((th - 6, th - 22))
            row.paste(im, (160 + j * th, 0))
            ImageDraw.Draw(row).text((160 + j * th + 2, th - 18), f"{'ABCD'[j]} {f} {Image.open(ROOT / 'photos' / 'cand' / p['slug'] / f).size}", fill="red")
        rows.append(row)
    s = Image.new("RGB", (rows[0].width, len(rows) * th), "white")
    for i, r in enumerate(rows):
        s.paste(r, (0, i * th))
    s.save(out, quality=85)


if __name__ == "__main__":
    speakers = json.loads((ROOT / "data" / "speakers.json").read_text(encoding="utf-8"))
    slugs = sys.argv[1:] or [s["slug"] for s in speakers]
    picks_path = ROOT / "photos" / "picks.json"
    picks = json.loads(picks_path.read_text()) if picks_path.exists() else {}
    for sl in slugs:
        if picks.get(sl, {}).get("manual"):
            continue
        p = pick(sl)
        if not p:
            print("NO CANDIDATES", sl)
            continue
        picks[sl] = p
        print(p)
    picks_path.write_text(json.dumps(picks, indent=1))
    review = ROOT / "out" / "review"
    review.mkdir(parents=True, exist_ok=True)
    chosen = [picks[s] for s in slugs if s in picks]
    for i in range(0, len(chosen), 8):
        sheet(chosen[i:i + 8], review / f"picks_{i // 8 + 1:02d}.jpg")
