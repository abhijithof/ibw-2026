"""Speaker photo -> studio cut-out for the PIP diamond.

Steps:
1. enhance: "chatgpt" sends the photo to ChatGPT's image model through the Codex CLI (signed in with
   the user's ChatGPT plan, no API key), which returns a clean studio B/W portrait on flat grey.
   "asis" uses the uploaded photo (for example one already edited in ChatGPT by hand).
   "local" is the same as "asis" plus Real-ESRGAN for small photos.
2. identity check: SFace similarity between the original and the ChatGPT result.
3. cut-out: BiRefNet HR-matting + edge-colour refine (C:/Users/USER/bg_remover.py).
4. black & white grade, face box (YuNet) for placement.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, r"C:\Users\USER")
ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
CODEX_IMAGES = Path.home() / ".codex" / "generated_images"
MATTING = "Best - HR Matting (2K)"

PROMPT = """Use your built-in image generation tool exactly once to EDIT the attached photo (image-to-image edit of this exact photo). Do not write code, do not run shell commands, do not browse.

Goal: a premium studio portrait of the SAME real person, for an event speaker card.
- Preserve identity exactly: face shape, every facial feature, skin texture, age, expression, hairline and hairstyle, facial hair, glasses, clothing. Do not beautify, slim, de-age or alter the person.
- {tone}
- Soft, flattering studio key light with gentle fill, crisp detail in eyes, hair and fabric, natural skin texture (no plastic smoothing), no over-sharpening.
- Framing: half-body portrait from just above the top of the head down to the waist, facing the camera, head centred horizontally in the upper third, both shoulders and upper arms fully in frame, the body running off the bottom edge of the image.
- If the photo is cropped tight (only the head or shoulders show), extend the body naturally: shoulders, chest and torso down to the waist, in clothing that continues what is visible, at a natural body proportion.
- If the photo is a poster, video thumbnail, event shot or a low-resolution image, keep only this person: remove every caption, logo, graphic, microphone and other person, and render it as a sharp, high-resolution photograph.
- Background: plain flat seamless mid-grey (#808080), no gradient, no vignette, no props, no other people, no text, no logos added, no watermark.
- Portrait orientation (2:3), highest quality.{extra}

When the image has been generated, reply with the single word: done"""
TONES = {
    True: "Black-and-white photograph with a rich tonal range: deep blacks, clean whites, smooth mid-tones.",
    False: "Natural, true-to-life colour.",
}

_sessions = {}


def _session(name):
    import bg_remover as bgr
    if name not in _sessions:
        _sessions[name] = bgr.BiRefNetSession(name)
    return _sessions[name]


def _upscaler():
    import bg_remover as bgr
    if "up" not in _sessions:
        _sessions["up"] = bgr.UpscalerSession("Real-ESRGAN x2 (photos)")
    return _sessions["up"]


# ---------- faces ----------
def detect_faces(rgb):
    """-> YuNet rows (full 15 values) in rgb's pixel coords, largest first."""
    k = min(1.0, 1280 / max(rgb.size))
    small = rgb.resize((round(rgb.width * k), round(rgb.height * k))) if k < 1 else rgb
    det = cv2.FaceDetectorYN.create(str(MODELS / "yunet.onnx"), "", small.size, 0.7)
    _, faces = det.detect(cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2BGR))
    if faces is None:
        return []
    faces = [np.concatenate([f[:14] / k, f[14:]]) for f in faces]
    return sorted(faces, key=lambda f: -f[2] * f[3])


def face_embedding(rgb):
    faces = detect_faces(rgb)
    if not faces:
        return None
    rec = cv2.FaceRecognizerSF.create(str(MODELS / "sface.onnx"), "")
    img = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR)
    return rec.feature(rec.alignCrop(img, faces[0].astype(np.float32)))


def identity_score(a_rgb, b_rgb):
    """SFace cosine similarity (OpenCV's same-person threshold is 0.363), or None without faces."""
    ea, eb = face_embedding(a_rgb), face_embedding(b_rgb)
    if ea is None or eb is None:
        return None
    rec = cv2.FaceRecognizerSF.create(str(MODELS / "sface.onnx"), "")
    return float(rec.match(ea, eb, cv2.FaceRecognizerSF_FR_COSINE))


# ---------- ChatGPT via Codex ----------
def codex_bin():
    return shutil.which("codex") or shutil.which("codex.cmd")


def chatgpt_enhance(src, dst, work, bw=True, extra="", model="gpt-5.6-luna", effort="low", log=print, timeout=600):
    """Send src to ChatGPT's image model via `codex exec`; save the result as dst. Raises on failure."""
    exe = codex_bin()
    if not exe:
        raise RuntimeError("Codex CLI not found. Install it with: npm i -g @openai/codex, then run: codex login")
    work.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    if max(im.size) > 2048:
        im.thumbnail((2048, 2048), Image.LANCZOS)
    inp = work / "input.png"
    im.save(inp)
    prompt = PROMPT.format(tone=TONES[bool(bw)], extra=f"\n- Also: {extra.strip()}" if extra.strip() else "")
    before = set(glob.glob(str(CODEX_IMAGES / "*" / "*")))
    t0 = time.time()
    cmd = [exe, "exec", "--skip-git-repo-check", "-m", model, "-c", f'model_reasoning_effort="{effort}"',
           "-s", "read-only", "-C", str(work), "-i", str(inp), "-"]
    for attempt in range(4):
        log("Sending to ChatGPT (Codex)..." if not attempt else f"Codex sandbox was busy, retrying ({attempt}/3)...")
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        (work / "codex.log").write_text((p.stdout or "") + "\n---stderr---\n" + (p.stderr or ""), encoding="utf-8")
        new = [f for f in glob.glob(str(CODEX_IMAGES / "*" / "*"))
               if f not in before and os.path.getmtime(f) >= t0 - 1 and f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        # Codex's Windows sandbox sometimes fails to take its lock and can't read the input image; it clears up
        if new or "sandbox_lock_failed" not in (p.stdout or "") + (p.stderr or ""):
            break
        time.sleep(10 + 10 * attempt)
    if not new:
        err = [l for l in (p.stdout + p.stderr).splitlines() if "ERROR" in l or "error" in l.lower()]
        hint = err[-1][:300] if err else f"exit code {p.returncode}"
        raise RuntimeError(f"ChatGPT returned no image ({hint}). Log: {work / 'codex.log'}")
    best = max(new, key=os.path.getmtime)
    Image.open(best).convert("RGB").save(dst)
    log(f"ChatGPT image {Image.open(dst).size[0]}x{Image.open(dst).size[1]} in {time.time() - t0:.0f}s")
    return dst


# ---------- grade ----------
def bw_grade(rgba):
    """Neutral black & white (no colour cast), gentle contrast, highlights held at 245 like the template sample."""
    a = np.asarray(rgba).astype(np.float32) / 255
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    s = lum - 0.15 * np.sin(2 * np.pi * lum) / (2 * np.pi)  # soft S-curve: +15% mid-tone contrast
    s = np.clip(s, 0, 1) * (245 / 255)
    g = (s * 255 + 0.5).astype(np.uint8)
    out = np.dstack([g, g, g, np.asarray(rgba)[..., 3]])
    return Image.fromarray(out, "RGBA")


def fade_cut_edges(rgba, cut):
    """Soften the straight edges where the photo frame cut the body, so they never show as hard lines."""
    a = np.asarray(rgba).copy()
    alpha = a[..., 3].astype(np.float32)
    h, w = alpha.shape

    def ramp(n):
        t = np.linspace(0, 1, n, dtype=np.float32)
        return t * t * (3 - 2 * t)  # smoothstep 0 -> 1
    if cut.get("bottom"):
        n = max(2, int(h * 0.14))
        alpha[h - n:] *= ramp(n)[::-1, None]
    for side in ("left", "right"):
        if cut.get(side):
            n = max(2, int(w * 0.06))
            r = ramp(n)[None, :]
            if side == "left":
                alpha[:, :n] *= r
            else:
                alpha[:, w - n:] *= r[:, ::-1]
    a[..., 3] = np.clip(alpha + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


# ---------- full pipeline ----------
def _cut_out(img):
    """BiRefNet cut-out; on a CUDA out-of-memory error, free the cache and try once more."""
    import bg_remover as bgr
    try:
        return bgr.cut_out(img, MATTING, _session)
    except RuntimeError as e:
        if "out of memory" not in str(e):
            raise
        import torch
        torch.cuda.empty_cache()
        return bgr.cut_out(img, MATTING, _session)


def process(sid, original, mode="chatgpt", bw=True, extra="", settings=None, log=print, reuse=False):
    """-> meta dict. Writes work/<sid>/enhanced.png and cutouts/<sid>.png + _view.png.
    reuse=True keeps a ChatGPT result newer than the original (e.g. after the cut-out step failed)."""
    import bg_remover as bgr
    settings = settings or {}
    wdir = ROOT / "work" / sid
    wdir.mkdir(parents=True, exist_ok=True)
    orig = ImageOps.exif_transpose(Image.open(original)).convert("RGB")
    meta = {"mode": mode, "bw": bool(bw), "identity": None, "warnings": []}

    if mode == "chatgpt":
        enhanced = wdir / "enhanced.png"
        if reuse and enhanced.exists() and enhanced.stat().st_mtime > Path(original).stat().st_mtime:
            log("Reusing the earlier ChatGPT result.")
        else:
                chatgpt_enhance(original, enhanced, wdir / "codex", bw, extra, settings.get("codex_model", "gpt-5.6-luna"),
                            settings.get("codex_effort", "low"), log)
        img = Image.open(enhanced).convert("RGB")
        meta["identity"] = identity_score(orig, img)
        if meta["identity"] is not None and meta["identity"] < 0.363:
            meta["warnings"].append("ChatGPT result may not look like the original person - compare and regenerate if needed.")
    else:
        img = orig
        img.save(wdir / "enhanced.png")

    faces = detect_faces(img)
    face_px = faces[0][3] if faces else min(img.size) / 3
    # want >= ~420 px face height (Large at 3x needs 0.233 * 591 * 3 = 413); upscale small sources
    if face_px < 420 and max(img.size) <= 2600:
        log("Upscaling with Real-ESRGAN x2...")
        img = img.crop((0, 0, img.width // 2 * 2, img.height // 2 * 2))
        img = _upscaler().upscale(img, 2)
        faces = detect_faces(img)

    log("Cutting out (BiRefNet HR matting)...")
    raw, alpha, fg = _cut_out(img)
    out = bgr.compose_output(fg, alpha)
    if bw:
        out = bw_grade(out)
    box = bgr.subject_bbox(alpha, 0.01)
    if not box:
        raise RuntimeError("No person found in the photo.")
    out = out.crop(box)
    cut = {"bottom": box[3] >= img.height - 3, "left": box[0] <= 2, "right": box[2] >= img.width - 2}
    out = fade_cut_edges(out, cut)
    face = None
    if faces:
        f = faces[0]
        face = [float(f[0] - box[0]), float(f[1] - box[1]), float(f[2]), float(f[3])]
    else:
        meta["warnings"].append("No face detected - placed by size; adjust zoom/position by hand.")
    if box[3] < img.height - 3:
        meta["warnings"].append("The body ends inside the photo, so its bottom edge may show in the diamond. Use a photo cropped at chest level or lower.")

    cut_dir = ROOT / "cutouts"
    cut_dir.mkdir(exist_ok=True)
    out.save(cut_dir / f"{sid}.png")
    view = out.copy()
    view.thumbnail((1400, 1400), Image.LANCZOS)
    view.save(cut_dir / f"{sid}_view.png")
    meta.update(size=list(out.size), face=face, cut=cut, view_scale=view.width / out.width, t=time.time())
    (cut_dir / f"{sid}.json").write_text(json.dumps(meta))
    log("Photo ready.")
    return meta
