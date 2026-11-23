"""Photo -> transparent cut-out PNG (+ face box) using the BG Remover app's BiRefNet HR-matting.
usage: python scripts/cutout.py <slug> <photo path> [more slug/photo pairs...]"""
import sys, json
from pathlib import Path
from PIL import Image, ImageOps

sys.path.insert(0, r"C:\Users\USER")
import bg_remover as bgr  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MODEL = "Best - HR Matting (2K)"
MIN_SIDE = 1600  # upscale smaller photos with Real-ESRGAN first

_sessions = {}


def session(name):
    if name not in _sessions:
        _sessions[name] = bgr.BiRefNetSession(name)
    return _sessions[name]


def face_box(rgb):
    """Largest face as (x, y, w, h) or None (YuNet, run on a <=1280px copy)."""
    k = min(1.0, 1280 / max(rgb.size))
    small = rgb.resize((round(rgb.width * k), round(rgb.height * k)))
    bgr_img = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2BGR)
    det = cv2.FaceDetectorYN.create(str(ROOT / "models" / "yunet.onnx"), "", small.size, 0.7)
    _, faces = det.detect(bgr_img)
    if faces is None:
        return None
    f = max(faces, key=lambda f: f[2] * f[3])
    return [round(v / k) for v in f[:4]]


def process(slug, path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if min(im.size) < MIN_SIDE:
        up = _sessions.setdefault("up", bgr.UpscalerSession("Real-ESRGAN x2 (photos)"))
        im = im.crop((0, 0, im.width // 2 * 2, im.height // 2 * 2))
        im = up.upscale(im, 2)
    raw, alpha, fg = bgr.cut_out(im, MODEL, session)
    out = bgr.compose_output(fg, alpha)
    box = bgr.subject_bbox(alpha, 0)
    face = face_box(im)
    out = out.crop(box)
    if face:
        face = [face[0] - box[0], face[1] - box[1], face[2], face[3]]
    dst = ROOT / "cutouts" / f"{slug}.png"
    out.save(dst)
    # sides where the subject runs off the original photo (hard cut edges that must not show inside the card)
    cut = [side for side, hit in (("left", box[0] <= 2), ("top", box[1] <= 2),
                                  ("right", box[2] >= im.width - 2), ("bottom", box[3] >= im.height - 2)) if hit]
    meta = {"src": str(path), "size": out.size, "face": face, "cut": cut}
    (ROOT / "cutouts" / f"{slug}.json").write_text(json.dumps(meta))
    print(slug, out.size, "face", face)


if __name__ == "__main__":
    a = sys.argv[1:]
    for slug, path in zip(a[::2], a[1::2]):
        process(slug, Path(path))
