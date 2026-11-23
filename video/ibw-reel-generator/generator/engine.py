"""Compositing engine: clean plate + uploaded sponsor logos -> final video.

All timing / motion comes from assets/analysis/analysis.json, which was
measured frame by frame from the 2025 reference (see prep/analyze.py).
Two timelines exist: the 2025 structure (title..silver, 631 frames) and the
bronze variant (silver exits like gold did, bronze follows; 739 frames),
used automatically as soon as the Bronze tier has a logo.
"""
import json
import os
import subprocess
import threading
import time
import uuid

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
LOGO_DIR = os.path.join(ROOT, "logos")
OUT_DIR = os.path.join(ROOT, "out")
MANIFEST = os.path.join(LOGO_DIR, "manifest.json")
PLATES = {"standard": os.path.join(ASSETS, "plate.mkv"),
          "bronze": os.path.join(ASSETS, "plate_bronze.mkv")}

W, H, FPS = 4608, 1536, 25
SRC_SCALE = H / 1344                       # reference px -> output px
SRC_XSHIFT = (4608 * SRC_SCALE - W) / 2

TIER_ORDER = ["title", "platinum", "gold", "silver", "bronze"]
TIER_LABEL = {"title": "Title Sponsor", "platinum": "Platinum Sponsor", "gold": "Gold Sponsor",
              "silver": "Silver Sponsor", "bronze": "Bronze Sponsor"}

# Layout of each tier in reference px, matched to the 2025 video:
# row centres (extra rows continue at `pitch`), max logos per row, and either an
# even `gap` between logos (title/platinum/gold) or a fixed column grid (silver).
# Logos are sized to equal optical area, clamped to max width/height.
LAYOUT = {
    "title":    {"rows": [778], "pitch": 215, "gap": 90, "per_row": 5, "max": 10,
                 "area": 70000, "max_w": 640, "max_h": 150},
    "platinum": {"rows": [782], "pitch": 215, "gap": 110, "per_row": 5, "max": 10,
                 "area": 50000, "max_w": 560, "max_h": 120},
    "gold":     {"rows": [658, 863], "pitch": 205, "gap": 150, "per_row": 5, "max": 15,
                 "area": 46000, "max_w": 560, "max_h": 135},
    "silver":   {"rows": [455, 670, 871, 1095], "pitch": 215, "gap": 140, "per_row": 5, "max": 20,
                 "area": 44000, "max_w": 450, "max_h": 150},
}
LAYOUT["bronze"] = dict(LAYOUT["silver"])  # bronze reuses the silver page layout

# Frames that show each tier fully on screen (dashboard preview buttons).
PREVIEW = {
    "standard": {"intro": 50, "lockup": 180, "title": 262, "platinum": 325, "gold": 425, "silver": 600},
    "bronze": {"intro": 50, "lockup": 180, "title": 262, "platinum": 325, "gold": 425, "silver": 545,
               "bronze": 690},
}

# Output formats. All are encoded in one pass from the same frames.
FORMATS = {
    "hap":    {"label": "HAP (.mov) - same format as the 2025 file", "ext": "mov", "suffix": "HAP",
               "v": ["-c:v", "hap", "-format", "hap", "-compressor", "snappy", "-chunks", "8"],
               "a": ["-c:a", "pcm_s24le"]},
    "hapq":   {"label": "HAP Q (.mov) - best for the video wall", "ext": "mov", "suffix": "HAPQ",
               "v": ["-c:v", "hap", "-format", "hap_q", "-compressor", "snappy", "-chunks", "8"],
               "a": ["-c:a", "pcm_s24le"]},
    "prores": {"label": "ProRes 422 HQ (.mov) - master", "ext": "mov", "suffix": "ProRes422HQ",
               "v": ["-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-pix_fmt", "yuv422p10le"],
               "a": ["-c:a", "pcm_s24le"]},
    "mp4":    {"label": "H.264 MP4 - max quality", "ext": "mp4", "suffix": "H264",
               "v": ["-c:v", "libx264", "-preset", "slow", "-crf", "8", "-profile:v", "high",
                     "-pix_fmt", "yuv420p", "-x264-params", "keyint=50", "-movflags", "+faststart"],
               "a": ["-c:a", "aac", "-b:a", "320k"]},
}
DEFAULT_FORMATS = ["hapq", "hap", "mp4"]
# YUV outputs (ProRes, H.264): convert with the BT.709 matrix, accurately rounded, and tag the frames
# BT.709 (ffmpeg 8 writes the stream's colour tags from the frames; -color_trc etc. alone come out
# "unknown", and players such as QuickTime then guess). HAP / HAP Q are RGB and need neither.
YUV_709 = ("setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,"
           "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int")

_analysis = None


def analysis():
    global _analysis
    if _analysis is None:
        with open(os.path.join(ASSETS, "analysis", "analysis.json")) as f:
            _analysis = json.load(f)
    return _analysis


# ---------------------------------------------------------------- manifest

_lock = threading.RLock()


def load_manifest(path=MANIFEST):
    with _lock:
        if not os.path.exists(path):
            return {"tiers": {t: [] for t in TIER_ORDER}}
        with open(path) as f:
            m = json.load(f)
        for t in TIER_ORDER:
            m["tiers"].setdefault(t, [])
        return m


def save_manifest(m, path=MANIFEST):
    with _lock:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(m, f, indent=1)
        os.replace(tmp, path)


def find_logo(m, logo_id):
    for t in TIER_ORDER:
        for i, lg in enumerate(m["tiers"][t]):
            if lg["id"] == logo_id:
                return t, i, lg
    return None, None, None


def variant(manifest):
    return "bronze" if manifest["tiers"]["bronze"] else "standard"


# ---------------------------------------------------------------- logo processing

def process_upload(data, filename, logo_dir=LOGO_DIR):
    """Store an uploaded logo: original file + trimmed RGBA master (PNG)."""
    os.makedirs(os.path.join(logo_dir, "files"), exist_ok=True)
    logo_id = uuid.uuid4().hex[:10]
    ext = os.path.splitext(filename)[1].lower() or ".png"
    orig = os.path.join(logo_dir, "files", f"{logo_id}_orig{ext}")
    with open(orig, "wb") as f:
        f.write(data)
    im = Image.open(orig)
    im.load()
    rgba = np.asarray(im.convert("RGBA")).astype(np.float32)
    alpha = rgba[..., 3]
    if alpha.min() > 250:
        # no transparency: key out the background colour sampled from the border
        border = np.concatenate([rgba[0, :, :3], rgba[-1, :, :3], rgba[:, 0, :3], rgba[:, -1, :3]])
        bg = np.median(border, axis=0)
        dist = np.sqrt(((rgba[..., :3] - bg) ** 2).sum(-1))
        alpha = np.clip(dist / max(np.percentile(dist, 99.5), 1) * 255 * 1.15, 0, 255)
    ys, xs = np.where(alpha > 6)
    if len(xs) == 0:
        raise ValueError("logo looks empty")
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    out = np.dstack([rgba[y0:y1, x0:x1, :3], alpha[y0:y1, x0:x1]]).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    if max(img.size) > 3000:
        img.thumbnail((3000, 3000), Image.LANCZOS)
    master = os.path.join(logo_dir, "files", f"{logo_id}.png")
    img.save(master)
    name = os.path.splitext(os.path.basename(filename))[0]
    return {"id": logo_id, "name": name, "file": f"files/{logo_id}.png",
            "w": img.size[0], "h": img.size[1], "scale": 1.0, "mode": "white"}


def logo_rgba(lg, logo_dir=LOGO_DIR):
    """Master logo as float RGBA (0..1, linear-ish sRGB), recoloured per its mode."""
    white = lg.get("mode", "white") == "white"
    # optional hand-made white version (knock-outs etc.) for logos that don't work as a flat silhouette
    path = lg["file_white"] if white and lg.get("file_white") else lg["file"]
    im = np.asarray(Image.open(os.path.join(logo_dir, path)).convert("RGBA")).astype(np.float32) / 255
    if white:
        im = im.copy()
        im[..., :3] = 1.0
    return im


# ---------------------------------------------------------------- layout

def logo_size(L, lg):
    ar = lg["w"] / lg["h"]
    h = (L["area"] / ar) ** 0.5
    w = h * ar
    k = min(1.0, L["max_w"] / w, L["max_h"] / h) * float(lg.get("scale", 1.0))
    return w * k, h * k


def layout_tier(tier, logos):
    """Return [(logo, cx, cy, w, h)] in output px at the tier's hold frame.

    Every tier works like Gold: rows start under the tier's pill and grow downwards, each row is
    centred with even gaps, and the logos are shared out evenly so the last row is never a stub
    (7 logos -> 4 + 3, 11 -> 4 + 4 + 3)."""
    L = LAYOUT[tier]
    logos = logos[:L["max"]]
    n_rows = -(-len(logos) // L["per_row"])
    base, extra = divmod(len(logos), n_rows) if n_rows else (0, 0)
    placed, i = [], 0
    for r in range(n_rows):
        row = logos[i:i + base + (r < extra)]
        i += len(row)
        y = L["rows"][r] if r < len(L["rows"]) else L["rows"][-1] + L["pitch"] * (r - len(L["rows"]) + 1)
        sizes = [logo_size(L, lg) for lg in row]
        total = sum(w for w, _ in sizes) + L["gap"] * (len(row) - 1)
        x, xs = 2304 - total / 2, []
        for w, _ in sizes:
            xs.append(x + w / 2)
            x += w + L["gap"]
        for lg, (w, h), cx in zip(row, sizes, xs):
            placed.append((lg, cx * SRC_SCALE - SRC_XSHIFT, y * SRC_SCALE, w * SRC_SCALE, h * SRC_SCALE))
    return placed


# ---------------------------------------------------------------- timing

def shifted(c, shift, length):
    out = np.zeros(length, np.float32)
    src = np.arange(length) - shift
    ok = (src >= 0) & (src < len(c))
    out[ok] = c[src[ok]]
    return out


def timeline(var):
    """Per tier: base opacity curves (slots x frames), zoom hold frame, exit drift table."""
    a = analysis()
    tiers = a["logos"]["tiers"]
    n = a["frames"] if var == "standard" else a["bronze"]["frames"]
    tl = {"frames": n, "tiers": {}}
    for t in ["title", "platinum", "gold", "silver"]:
        c = np.array(tiers[t]["curves"], np.float32)
        c = np.pad(c, ((0, 0), (0, n - c.shape[1])))
        tl["tiers"][t] = {"curves": c, "hold": tiers[t]["hold"],
                          "exit": {int(k): v for k, v in tiers[t].get("exit_dy", {}).items()}}
    if var == "bronze":
        b = a["bronze"]
        gs = b["gold_exit_shift"]
        # silver now leaves the way gold did (same fade curve and upward drift)
        gold = np.array(tiers["gold"]["curves"], np.float32)
        tail = np.median(gold, axis=0)
        tail[:448] = 1.0
        exit_fade = shifted(tail, gs, n)
        exit_fade[:448 + gs] = 1.0
        s = tl["tiers"]["silver"]
        s["curves"] = s["curves"] * exit_fade[None, :]
        s["exit"] = {k + gs: v for k, v in tl["tiers"]["gold"]["exit"].items()}
        # bronze: silver's fade-in stagger, then the original end crossfade
        silver = np.array(tiers["silver"]["curves"], np.float32)
        rise = np.stack([shifted(c, b["logo_shift"], n) for c in silver])
        for i, c in enumerate(silver):
            full = int(np.argmax(c >= 0.999)) + b["logo_shift"]
            rise[i, full:] = 1.0
        fall = np.stack([shifted(c, b["offset"], n) for c in silver])
        fall[:, :600 + b["offset"]] = 1.0
        tl["tiers"]["bronze"] = {"curves": rise * fall, "hold": 600 + b["offset"], "exit": {}}
    return tl


def slot_curves(base, count):
    """Opacity per frame for `count` logos (reference stagger, extended if needed)."""
    out = []
    for i in range(count):
        if i < len(base):
            out.append(base[i])
            continue
        last = base[-1]
        shift = 2 * (i - len(base) + 1)
        peak = int(np.argmax(last >= 0.999))
        c = last.copy()
        c[:peak + shift] = np.concatenate([np.zeros(shift, np.float32), last[:peak]])[:peak + shift]
        out.append(c)
    return out


def exit_offset(table, n):
    if not table or n < min(table):
        return 0
    return table.get(n, table[max(k for k in table if k <= n)])


class Scene:
    """Everything needed to composite logos onto any frame, at a given output scale."""

    def __init__(self, manifest, scale=1.0):
        self.scale = scale
        self.var = variant(manifest)
        self.tl = timeline(self.var)
        self.K = analysis()["logos"]["K"]
        # label + logos of each tier are shifted together so the group is centred on screen
        self.offsets = tier_offsets(self.var, manifest)
        self.label_dy = label_offsets(self.var, self.offsets) if "label" in analysis() else None
        self.pattern = pattern_alpha(scale) if manifest.get("pattern") else None
        self.items = []          # (rgba premultiplied, cx, cy, curve, hold, exit table)
        for tier in TIER_ORDER:
            if tier not in self.tl["tiers"]:
                continue
            logos = manifest["tiers"][tier][:LAYOUT[tier]["max"]]
            if not logos:
                continue
            t = self.tl["tiers"][tier]
            curves = slot_curves(t["curves"], len(logos))
            for (lg, cx, cy, w, h), curve in zip(layout_tier(tier, logos), curves):
                src = logo_rgba(lg)
                tw, th = max(1, round(w * scale)), max(1, round(h * scale))
                # premultiply before resampling so edges don't pick up fringe colour
                src[..., :3] *= src[..., 3:4]
                interp = cv2.INTER_AREA if tw < src.shape[1] else cv2.INTER_CUBIC
                rgba = cv2.resize(src, (tw, th), interpolation=interp).clip(0, 1)
                self.items.append((rgba, cx * scale, (cy + self.offsets[tier]) * scale, curve, t["hold"],
                                   t["exit"]))

    @property
    def frames(self):
        return self.tl["frames"]

    def stream(self, w, h):
        """Plate frames with the logos composited on."""
        dec = decode(PLATES[self.var], 0, self.frames, w, h)
        for n, frame in enumerate(dec):
            fix_plate(self.var, n, frame, w / W)
            self.composite(frame, n)
            yield frame

    def composite(self, frame, n):
        """frame: HxWx3 uint8 RGB plate frame n (modified in place).

        Plain "over" blending at the measured opacity; this also matches the
        reference's ending, where the logos fade over the swelling bands."""
        Hh, Ww = frame.shape[:2]
        fg, bg = end_fades(n, self.frames)
        D = float(self.label_dy[n]) if self.label_dy is not None and n < len(self.label_dy) else 0.0
        if abs(D) > 0.05 or fg < 1:
            box = label_box(self.var, n)
            if box:
                move_label(frame, box, D, self.scale, fg)
        if self.pattern is not None:
            add_pattern(frame, self.pattern)
        ccx, ccy = Ww / 2, Hh / 2
        for rgba, cx, cy, curve, hold, exit_dy in self.items:
            op = (float(curve[n]) if n < len(curve) else 0.0) * fg
            if op <= 0.001:
                continue
            s = 1 - self.K * (n - hold)
            dy = exit_offset(exit_dy, n) * SRC_SCALE * self.scale
            # logo centre after the slow zoom about the frame centre
            px = ccx + s * (cx - ccx)
            py = ccy + s * (cy - ccy) + dy
            h, w = rgba.shape[:2]
            ox, oy = px - s * w / 2, py - s * h / 2
            x0, y0 = int(np.floor(ox)) - 2, int(np.floor(oy)) - 2
            x1, y1 = int(np.ceil(ox + s * w)) + 3, int(np.ceil(oy + s * h)) + 3
            x0c, y0c, x1c, y1c = max(x0, 0), max(y0, 0), min(x1, Ww), min(y1, Hh)
            if x1c <= x0c or y1c <= y0c:
                continue
            M = np.array([[s, 0, ox - x0c], [0, s, oy - y0c]], np.float32)
            layer = cv2.warpAffine(rgba, M, (x1c - x0c, y1c - y0c), flags=cv2.INTER_CUBIC).clip(0, 1)
            a = layer[..., 3:4] * op
            col = layer[..., :3] * op * 255
            region = frame[y0c:y1c, x0c:x1c].astype(np.float32)
            out = region * (1 - a) + col
            frame[y0c:y1c, x0c:x1c] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
        if bg < 1:
            frame[:] = (frame * np.float32(bg) + 0.5).astype(np.uint8)


# Ending. The 2025 reel just stops mid-swell, with the last logos and the pill still faintly visible,
# which looks rough on a big screen. Ours eases the foreground (pill, line, logos) out first, then
# fades the whole frame to black, so the reel ends clean.
END_FG = (46, 16)   # frames before the end: foreground fade-out starts / is complete
END_BG = 26         # frames before the end: the whole frame starts fading to black


def smoother(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def end_fades(n, frames):
    """(foreground opacity, whole-frame brightness) at frame n."""
    fg = 1 - smoother((n - (frames - END_FG[0])) / (END_FG[0] - END_FG[1]))
    bg = 1 - smoother((n - (frames - END_BG)) / (END_BG - 1))
    return fg, bg


# ---------------------------------------------------------------- background pattern
# Optional: the geometric cube pattern from the Institutional Forum site (assets/forum/pattern.png,
# built by prep/forum_assets.py), very faint. It only shows in the plate's dark background, so the
# pills, lines, lockup text and colour bands stay clean, as if it sat behind them.

PATTERN = os.path.join(ASSETS, "forum", "pattern.png")
PATTERN_OP = 0.084         # strength of the pattern's lines at full alpha (+20% on 10-29, user)
PATTERN_DARK = 70          # plate brightness (0-255) above which the pattern is fully hidden
_pattern = {}


def pattern_alpha(scale):
    if scale not in _pattern:
        a = cv2.imread(PATTERN, cv2.IMREAD_GRAYSCALE).astype(np.float32)
        a = cv2.resize(a, (round(W * scale), round(H * scale)), interpolation=cv2.INTER_AREA)
        _pattern[scale] = a * (PATTERN_OP / 255)
    return _pattern[scale]


def add_pattern(frame, alpha):
    """Light the pattern's lines into the dark parts of an RGB uint8 frame (in place)."""
    lum = frame.max(-1).astype(np.float32)
    w = np.clip(1 - lum / PATTERN_DARK, 0, 1)
    w *= alpha
    for c in range(3):
        ch = frame[..., c].astype(np.float32)
        ch += w * (235 - ch)
        frame[..., c] = (ch + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- label move
# Each tier's label (pill + line) is part of the plate. To keep label + logos centred on screen
# for any number of rows, the label is lifted out of the plate and pasted back shifted.

LABEL_MARGIN = 6  # rows beyond the tracked label that are always rebuilt (its faint anti-aliased edge)
LABEL_PAD = 10   # then real-background rows around it, used to feather the rebuilt strip
LABEL_CTX = 60   # rows above and below used to rebuild the background behind the label


def label_box(var, n):
    lab = analysis().get("label", {}).get(var)
    if not lab or n >= len(lab["box"]):
        return None
    return lab["box"][n]


def tier_offsets(var, manifest):
    """Vertical shift per tier (output px, at the tier's hold frame) that centres label + logos."""
    tl = timeline(var)
    out = {}
    for tier in TIER_ORDER:
        if tier not in tl["tiers"]:
            continue
        box = label_box(var, tl["tiers"][tier]["hold"])
        if box is None:
            out[tier] = 0.0
            continue
        placed = layout_tier(tier, manifest["tiers"][tier])
        bottom = max([cy + h / 2 for _, _, cy, _, h in placed], default=box[1])
        out[tier] = H / 2 - (box[0] + bottom) / 2
    return out


def label_offsets(var, offsets):
    """Per-frame label shift (output px). Follows the tier offsets, eased over each handover:
    where the label slides to the next tier's height it uses the original slide's timing,
    otherwise a smoothstep while one tier's logos fade out and the next fade in."""
    a = analysis()
    tl, K, lab = timeline(var), a["logos"]["K"], a["label"][var]
    n = tl["frames"]
    frames = np.arange(n, dtype=np.float32)
    tiers = [t for t in TIER_ORDER if t in tl["tiers"]]

    def own(t):  # the tier's offset follows the slow zoom like its logos do
        return offsets.get(t, 0.0) * (1 - K * (frames - tl["tiers"][t]["hold"]))

    centre = np.array([(b[0] + b[1]) / 2 if b else np.nan for b in lab["box"]], np.float32)
    D = own(tiers[0])
    for ta, tb in zip(tiers, tiers[1:]):
        full_end = int(np.where(tl["tiers"][ta]["curves"].min(0) > 0.99)[0].max())
        b_start = int(np.where(tl["tiers"][tb]["curves"].max(0) > 0.01)[0].min())
        mv = next((m for m in lab["moves"] if full_end - 5 <= m[0] <= b_start + 5), None)
        if mv:
            n0, n1 = mv
            e = np.ones(n, np.float32)
            e[:n0] = 0
            e[n0:n1 + 1] = (centre[n0:n1 + 1] - centre[n0]) / (centre[n1] - centre[n0])
        else:
            n0, n1 = full_end + 1, b_start + 8
            t = np.clip((frames - n0) / (n1 - n0), 0, 1)
            e = t * t * (3 - 2 * t)
        e = np.clip(e, 0, 1)
        D = D * (1 - e) + own(tb) * e
    return D


def move_label(frame, box, D, scale=1.0, op=1.0):
    """Shift the plate's label strip down by D output px (in place, frame at `scale`), at opacity op
    (0 erases it)."""
    Hh, Ww = frame.shape[:2]
    a = int(np.floor((box[0] - LABEL_MARGIN - LABEL_PAD) * scale))
    b = int(np.ceil((box[1] + LABEL_MARGIN + LABEL_PAD) * scale))
    pad, ctx = max(2, round(LABEL_PAD * scale)), max(8, round(LABEL_CTX * scale))
    ca, cb = max(0, a - ctx), min(Hh, b + ctx)
    Dp = D * scale
    ta, tb = max(0, int(np.floor(a + Dp)) - 2), min(Hh, int(np.ceil(b + Dp)) + 2)
    if a - ca < 4 or cb - b < 4 or tb <= ta:
        return
    r0, r1 = min(ca, ta), max(cb, tb)            # work only on the rows involved
    f = frame[r0:r1].astype(np.float32)
    a, b, ca, cb, ta, tb = a - r0, b - r0, ca - r0, cb - r0, ta - r0, tb - r0

    # 1. rebuild the background behind the label: a cubic per column through the rows around it
    ys = np.r_[np.arange(ca, a), np.arange(b, cb)].astype(np.float64)
    c0, s0 = (a + b) / 2, (cb - ca) / 2
    fit = np.vander((np.arange(a, b) - c0) / s0, 4) @ np.linalg.pinv(np.vander((ys - c0) / s0, 4))
    rows = np.concatenate([f[ca:a], f[b:cb]]).reshape(len(ys), -1)
    bg = (fit.astype(np.float32) @ rows).reshape(b - a, Ww, 3)
    bg = cv2.GaussianBlur(bg, (0, 1), sigmaX=4 * scale + 0.5)
    w = np.ones(b - a, np.float32)
    w[:pad] = np.arange(pad) / pad
    w[-pad:] = np.arange(pad)[::-1] / pad
    band = f[a:b].copy()
    clean = f
    clean[a:b] = band * (1 - w[:, None, None]) + bg * w[:, None, None]

    # 2. split the label into the opaque pill and the light on top of the background (the line)
    light = band - clean[a:b]
    body = (np.abs(light).max(-1) > 18).astype(np.uint8)
    k = max(3, round(9 * scale) | 1)
    body = cv2.morphologyEx(body, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, k)))
    ff = np.zeros((body.shape[0] + 2, body.shape[1] + 2), np.uint8)
    ff[1:-1, 1:-1] = body
    cv2.floodFill(ff, np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8), (0, 0), 2)
    body = cv2.GaussianBlur((ff[1:-1, 1:-1] != 2).astype(np.float32), (0, 0), 0.8 * scale + 0.3)

    # 3. paste it back D px lower: pill over the new background, light added to it
    M = np.float32([[1, 0, 0], [0, 1, a + Dp - ta]])   # strip row a lands on a + Dp

    def sh(img):
        return cv2.warpAffine(img, M, (Ww, tb - ta), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)

    Ls, Ps, Bs = sh(light), sh(band), np.clip(sh(body), 0, 1)[..., None]
    Bs *= op
    clean[ta:tb] = (clean[ta:tb] + Ls * op) * (1 - Bs) + Ps * Bs
    frame[r0:r1] = np.clip(clean + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- plate access

def plate_frame(var, n, scale=1.0):
    w, h = round(W * scale), round(H * scale)
    # accurate seek: jump to the keyframe before n (one per second) and decode forward
    vf = ["-vf", f"scale={w}:{h}:flags=lanczos"] if scale != 1 else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{n / FPS:.4f}", "-i", PLATES[var], *vf,
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).copy()


# A small flash left in the plates from 2025: it brightens just under the label for six frames,
# then cuts, between Silver logos (the bronze plate replays it). Painted out (rows, cols, output px).
BLEMISH_BOX = (826, 894, 2196, 2384)
BLEMISH = {"standard": set(range(481, 487)), "bronze": set(range(481, 487)) | set(range(589, 595))}


def fix_plate(var, n, frame, scale=1.0):
    if n in BLEMISH[var]:
        y0, y1, x0, x1 = (round(v * scale) for v in BLEMISH_BOX)
        p = max(2, round(12 * scale))
        sub = frame[y0 - p:y1 + p, x0 - p:x1 + p]
        m = np.zeros(sub.shape[:2], np.uint8)
        m[p:-p, p:-p] = 1
        sub[:] = cv2.inpaint(sub, m, 3, cv2.INPAINT_TELEA)
    return frame


def decode(path, start, count, w, h):
    """Frames start .. start + count - 1 of a plate, as writable RGB uint8 arrays at w x h."""
    vf = ["-vf", f"scale={w}:{h}:flags=lanczos"] if (w, h) != (W, H) else []
    ss = ["-ss", f"{start / FPS:.4f}"] if start else []
    dec = subprocess.Popen(["ffmpeg", "-v", "error", *ss, "-i", path, *vf, "-frames:v", str(count),
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=w * h * 3)
    size = w * h * 3
    try:
        for _ in range(count):
            buf = dec.stdout.read(size)
            if len(buf) < size:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
    finally:
        if dec.poll() is None:
            dec.kill()


_still_cache = {}


def still(n, scale=0.5, manifest=None):
    manifest = manifest or load_manifest()
    scene = Scene(manifest, scale)
    n = max(0, min(n, scene.frames - 1))
    key = (scene.var, n, scale)
    if key not in _still_cache:
        if len(_still_cache) > 40:
            _still_cache.clear()
        _still_cache[key] = fix_plate(scene.var, n, plate_frame(scene.var, n, scale), scale)
    frame = _still_cache[key].copy()
    scene.composite(frame, n)
    return frame


# ---------------------------------------------------------------- background loop
# The plate's colour bands without the label, as a seamless loop for the stage between sessions.
# Source: bronze-plate frames LOOP_A .. LOOP_A + LOOP_LEN (the two ends whose bands match best);
# the loop starts LOOP_XFADE frames in, and its last LOOP_XFADE frames crossfade into that start.

LOOP_PLATE, LOOP_A, LOOP_LEN, LOOP_XFADE = "bronze", 280, 374, 40


def loop_sources(j):
    """Plate frame(s) behind loop frame j: (main, partner, partner weight)."""
    src = LOOP_A + LOOP_XFADE + j
    k = j - (LOOP_LEN - LOOP_XFADE)
    if k < 0:
        return src, None, 0.0
    return src, LOOP_A + k, smoother((k + 0.5) / LOOP_XFADE)


def premul_sprite(path, scale):
    """Straight-alpha PNG (8 or 16 bit) -> premultiplied float RGBA, resized by scale."""
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    img = cv2.cvtColor(img, cv2.COLOR_BGRA2RGBA).astype(np.float32) / (65535 if img.dtype == np.uint16 else 255)
    img[..., :3] *= img[..., 3:4]
    if scale != 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    return img


def over(frame, spr, cx, cy, s=1.0, op=1.0):
    """Premultiplied float sprite over an RGB uint8 frame, centred at (cx, cy) px, scaled by s (in place)."""
    Hh, Ww = frame.shape[:2]
    h, w = spr.shape[:2]
    ox, oy = cx - s * w / 2, cy - s * h / 2
    x0, y0 = max(0, int(np.floor(ox)) - 2), max(0, int(np.floor(oy)) - 2)
    x1, y1 = min(Ww, int(np.ceil(ox + s * w)) + 3), min(Hh, int(np.ceil(oy + s * h)) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    M = np.float32([[s, 0, ox - x0], [0, s, oy - y0]])
    lay = cv2.warpAffine(spr, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC).clip(0, 1)
    region = frame[y0:y1, x0:x1].astype(np.float32)
    region = region * (1 - lay[..., 3:4] * op) + lay[..., :3] * (255 * op)
    frame[y0:y1, x0:x1] = np.clip(region + 0.5, 0, 255).astype(np.uint8)


class LoopScene:
    """Background: the colour bands, looping."""
    frames = LOOP_LEN

    def __init__(self, manifest, scale=1.0):
        self.scale = scale
        self.pattern = pattern_alpha(scale) if manifest.get("pattern") else None

    def clean(self, frame, src):
        box = label_box(LOOP_PLATE, src)
        if box:
            move_label(frame, box, 0.0, self.scale, 0.0)   # erase the pill and line
        return fix_plate(LOOP_PLATE, src, frame, self.scale)

    def finish(self, frame, j, partner=None, wt=0.0):
        if partner is not None:
            frame[:] = (frame * np.float32(1 - wt) + partner * np.float32(wt) + 0.5).astype(np.uint8)
        if self.pattern is not None:
            add_pattern(frame, self.pattern)
        return frame

    def plate(self, src):
        key = ("loop", src, self.scale)
        if key not in _still_cache:
            if len(_still_cache) > 40:
                _still_cache.clear()
            _still_cache[key] = self.clean(plate_frame(LOOP_PLATE, src, self.scale), src)
        return _still_cache[key].copy()

    def render(self, j):
        src, other, wt = loop_sources(j)
        return self.finish(self.plate(src), j, self.plate(other) if other is not None else None, wt)

    def stream(self, w, h):
        main = decode(PLATES[LOOP_PLATE], LOOP_A + LOOP_XFADE, LOOP_LEN, w, h)
        partners = None
        for j, frame in enumerate(main):
            src, other, wt = loop_sources(j)
            partner = None
            if other is not None:
                partners = partners or decode(PLATES[LOOP_PLATE], LOOP_A, LOOP_XFADE, w, h)
                partner = self.clean(next(partners), other)
            yield self.finish(self.clean(frame, src), j, partner, wt)


# ---------------------------------------------------------------- logo loop
# 20 s, from black to black (user 10-31): the plate's own opening (light streaks, the India Blockchain
# Week logo, the IBW 2026 Conference logo building and leaving), with each logo held longer. Plate
# frames play in order 0 .. LL_PLATE_END - 1; a hold is spliced in at plate frame `at`: the logo, cut
# from plate frame `src` (where it stands still), over the background loop's bands, which crossfade
# from and back to the plate's over LL_XF frames either side.
LOGO_LOOP = 500
LL_SPLICES = [(100, 112, 60),       # India Blockchain Week (still on the plate 51-119)
              (180, 160, 155)]      # IBW 2026 Conference (still 150-205; it leaves 206-226)
LL_PLATE_END = 228                  # the tier label comes in at 229
LL_XF = 20
LL_FADE = (15, 22)                  # frames from black at the start / to black at the end
LL_PLATE = "standard"


def logo_loop_plan():
    """Per output frame: (plate frame or None, hold index or None, weight of the hold, bg loop frame)."""
    plan, p, j = [], 0, 0
    splices = {at: (i, length) for i, (at, length, _) in enumerate(LL_SPLICES)}
    while p < LL_PLATE_END:
        if p in splices:
            i, length = splices.pop(p)
            for _ in range(length):
                plan.append((None, i, 1.0, j))
                j += 1
        # crossfade windows: into a hold just before it, out of it just after
        w, hold = 0.0, None
        for i, (at, _, _) in enumerate(LL_SPLICES):
            if at - LL_XF <= p < at:
                w, hold = smoother((p - (at - LL_XF) + 0.5) / LL_XF), i
            elif at <= p < at + LL_XF:
                w, hold = 1 - smoother((p - at + 0.5) / LL_XF), i
        plan.append((p, hold, w, j if w > 0 else None))
        if w > 0:
            j += 1
        p += 1
    assert len(plan) == LOGO_LOOP and j <= LOOP_LEN, (len(plan), j)
    return plan


def logo_mask(frame, scale):
    """Soft mask over the logo of a plate frame (it sits in the dark middle, clear of the bands): the
    logo's own shape, spread wide and tapering, so the plate's soft glow round it fades out evenly."""
    h, w = frame.shape[:2]
    lum = frame.max(-1)
    y0, y1, x0, x1 = int(0.15 * h), int(0.85 * h), int(0.15 * w), int(0.85 * w)
    m = np.zeros((h, w), np.float32)
    m[y0:y1, x0:x1] = lum[y0:y1, x0:x1] > 64
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(40 * scale)) + 1,) * 2))
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, 70 * scale))
    return np.clip(m * 2.2, 0, 1)[..., None]


class LogoLoopScene:
    frames = LOGO_LOOP

    def __init__(self, manifest, scale=1.0):
        self.scale = scale
        self.plan = logo_loop_plan()
        self.bg = LoopScene({}, scale)                  # the bands, without the pattern (added at the end)
        self.pattern = pattern_alpha(scale) if manifest.get("pattern") else None
        self.holds = {}

    def hold(self, i, get_plate):
        """Hold i's still plate frame and the mask over its logo."""
        if i not in self.holds:
            f = get_plate(LL_SPLICES[i][2]).astype(np.float32)
            self.holds[i] = (f, logo_mask(f, self.scale))
        return self.holds[i]

    def compose(self, t, plate, bg, get_plate):
        p, hold, w, _ = self.plan[t]
        if hold is not None:
            logo, m = self.hold(hold, get_plate)
            # lighten: only the logo (brighter than the dark middle) comes over, never the still frame's
            # own darker backdrop, which would show as a box over the live bands
            held = bg.astype(np.float32)
            held += m * np.maximum(logo - held, 0)
            if plate is not None:
                held = plate.astype(np.float32) * np.float32(1 - w) + held * np.float32(w)
            frame = np.clip(held + 0.5, 0, 255).astype(np.uint8)
        else:
            frame = plate
        if self.pattern is not None:
            add_pattern(frame, self.pattern)
        k = min(smoother(t / LL_FADE[0]), smoother((LOGO_LOOP - 1 - t) / LL_FADE[1]))
        if k < 1:
            frame[:] = (frame * np.float32(k) + 0.5).astype(np.uint8)
        return frame

    def plate(self, n):
        key = ("logoloop", n, self.scale)
        if key not in _still_cache:
            if len(_still_cache) > 40:
                _still_cache.clear()
            _still_cache[key] = fix_plate(LL_PLATE, n, plate_frame(LL_PLATE, n, self.scale), self.scale)
        return _still_cache[key].copy()

    def bg_frame(self, j):
        src, other, wt = loop_sources(j)
        return self.bg.finish(self.bg.plate(src), j, self.bg.plate(other) if other is not None else None, wt)

    def render(self, t):
        p, hold, w, j = self.plan[t]
        return self.compose(t, self.plate(p) if p is not None else None,
                            self.bg_frame(j) if j is not None else None, self.plate)

    def stream(self, w, h):
        plates = decode(PLATES[LL_PLATE], 0, LL_PLATE_END, w, h)
        bgs = self.bg.stream(w, h)
        seen = {}
        for t, (p, hold, wt, j) in enumerate(self.plan):
            plate = None
            if p is not None:
                plate = fix_plate(LL_PLATE, p, next(plates), w / W)
                if p in (src for _, _, src in LL_SPLICES):
                    seen[p] = plate.copy()
            # each hold's frame has played before the hold is needed
            yield self.compose(t, plate, next(bgs) if j is not None else None, seen.__getitem__)


# ---------------------------------------------------------------- countdown
# 10 to 0 over the background loop's bands (user 10-31), one number a second, set in the plate's own
# Jost (Black Italic), white with a faint glow (user 10-31). 0 holds, then the frame
# fades to black, ready to cut to the show.
CD_FROM, CD_SEC = 10, 25
CD_HOLD0, CD_FADE = 50, 22          # 0 stays this long (frames), the last CD_FADE fading to black
CD_FRAMES = CD_FROM * CD_SEC + CD_HOLD0
CD_H = 0.52                         # digit height / screen height: big, inside the dark middle
CD_WGHT = 900                       # Jost Black
CD_IN, CD_OUT = 8, 5                # a number pops in / slips out (frames)
CD_POP = 0.10                       # ...settling from this much bigger
CD_GLOW = 0.28                      # strength of the white glow round the numbers
JOST_ITALIC = os.path.join(ASSETS, "fonts", "JostItalic.ttf")


def jost(px, wght):
    from PIL import ImageFont
    f = ImageFont.truetype(JOST_ITALIC, max(1, int(px)))
    f.set_variation_by_axes([wght])
    return f


def number_sprite(txt, scale):
    """Premultiplied float RGBA of a countdown number (white) at (1 + CD_POP) x its size, with its glow."""
    from PIL import Image, ImageDraw
    ss = 2
    probe = jost(200, CD_WGHT)
    b = probe.getbbox("0")
    px = 200 * CD_H * H * scale * (1 + CD_POP) * ss / (b[3] - b[1])
    font = jost(px, CD_WGHT)
    x0, y0, x1, y1 = font.getbbox(txt)
    pad = int(0.25 * (y1 - y0))
    im = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad))
    ImageDraw.Draw(im).text((pad - x0, pad - y0), txt, font=font, fill=255)
    a = np.asarray(im, np.float32) / 255
    a = cv2.resize(a, (max(1, a.shape[1] // ss), max(1, a.shape[0] // ss)), interpolation=cv2.INTER_AREA)
    h, w = a.shape
    glow = cv2.GaussianBlur(a, (0, 0), max(1.0, 60 * scale)) * CD_GLOW
    spr = np.zeros((h, w, 4), np.float32)
    spr[..., :3] = glow[..., None]               # white, premultiplied
    spr[..., 3] = glow
    spr *= (1 - a)[..., None]                    # the number over its glow
    spr[..., :3] += a[..., None]
    spr[..., 3] += a
    return spr


class CountdownScene:
    frames = CD_FRAMES

    def __init__(self, manifest, scale=1.0):
        self.scale = scale
        self.bg = LoopScene({}, scale)
        self.pattern = pattern_alpha(scale) if manifest.get("pattern") else None
        self.nums = {k: number_sprite(str(k), scale) for k in range(CD_FROM + 1)}

    def finish(self, frame, n):
        if self.pattern is not None:
            add_pattern(frame, self.pattern)
        h, w = frame.shape[:2]
        k = CD_FROM - min(CD_FROM, n // CD_SEC)
        t = n - (CD_FROM - k) * CD_SEC
        e = 1 - (1 - min(1.0, t / CD_IN)) ** 3
        op, s = e, 1 + CD_POP * (1 - min(1.0, t / 12)) ** 3   # settles from 1 + CD_POP
        if k > 0 and t > CD_SEC - CD_OUT:              # slips out just before the next
            o = smoother((t - (CD_SEC - CD_OUT)) / CD_OUT)
            op *= 1 - o
            s *= 1 - 0.06 * o
        if op > 0.002:
            over(frame, self.nums[k], w / 2, h / 2, s / (1 + CD_POP), op)
        fade = 1 - smoother((n - (CD_FRAMES - CD_FADE)) / (CD_FADE - 1))
        if fade < 1:
            frame[:] = (frame * np.float32(fade) + 0.5).astype(np.uint8)
        return frame

    def render(self, n):
        src, other, wt = loop_sources(n)
        bg = self.bg.finish(self.bg.plate(src), n, self.bg.plate(other) if other is not None else None, wt)
        return self.finish(bg, n)

    def stream(self, w, h):
        for n, frame in enumerate(self.bg.stream(w, h)):
            if n >= CD_FRAMES:
                break
            yield self.finish(frame, n)


# ---------------------------------------------------------------- render jobs

# Every stage has two videos: the Screensaver (the animated one) and the Background loop. On IBW and the
# Institutional Forum the screensaver is the sponsor reel (mode "reel"; the 2025 file is ..._SS1); on the
# Future Asset Forum it is the animated title + credits (mode "screensaver").
MODES = {"reel": "Screensaver", "background": "Background loop", "screensaver": "Screensaver", "logo": "Logo loop",
         "countdown": "Countdown"}


def readme_formats(w):
    return ("HAP / HAP Q .mov: for the media server (Resolume, Millumin, Watchout...).\n"
            "ProRes 422 HQ .mov: master / archive.\n"
            + ("H.264 .mp4: preview and sharing. Over 4096 px wide is beyond the Windows built-in\n"
               "player's H.264 limit: open it in VLC or MPC-HC.\n" if w > 4096 else
               "H.264 .mp4: preview and sharing.\n"))


class RenderJob:
    OUT = OUT_DIR
    PROJECT = "ibw"
    TITLE = "IBW 2026 Main Day"
    NAMES = {"reel": "IBW_2026_Main_Day_SS1", "background": "IBW_2026_Main_Day_Background",
             "logo": "IBW_2026_Main_Day_Logo_Loop", "countdown": "IBW_2026_Main_Day_Countdown"}
    SIZE = (W, H)       # design space of the scene (px)
    OUT_SCALE = 1.0     # output px per design px

    def __init__(self, preview=False, formats=None, mode="reel"):
        if mode not in self.NAMES:
            raise ValueError(f"unknown mode {mode}")
        self.mode = mode
        self.NAME = self.NAMES[mode]
        if self.manifest().get("pattern"):
            self.NAME += "_Pattern"   # both versions can sit side by side
        self.id = uuid.uuid4().hex[:8]
        self.preview = preview
        self.scale = self.OUT_SCALE * (0.25 if preview else 1.0)
        self.formats = ["preview"] if preview else [f for f in (formats or DEFAULT_FORMATS) if f in FORMATS]
        if not self.formats:
            raise ValueError("pick at least one output format")
        self.state = "queued"
        self.frame = 0
        self.total = 1
        self.started = time.time()
        self.finished = None
        self.error = None
        stamp = time.strftime("%Y-%m-%d_%H%M%S")
        self.folder = os.path.join(OUT_DIR, "previews") if preview else os.path.join(self.OUT, stamp)
        if preview:
            self.files = [os.path.join(self.folder, f"preview_{stamp}.mp4")]
        else:
            self.files = [os.path.join(self.folder, f"{self.NAME}_{FORMATS[f]['suffix']}.{FORMATS[f]['ext']}")
                          for f in self.formats]

    # what the frames come from; the other stages override these
    def manifest(self):
        return load_manifest()

    def scene(self):
        return make_scene(self.manifest(), self.scale, self.mode)

    def source(self, scene, w, h):
        """Scenes that read a plate stream their frames; drawn scenes render them one by one."""
        if hasattr(scene, "stream"):
            return scene.stream(w, h)
        return (scene.render(n) for n in range(scene.frames))

    def readme(self, scene, w, h):
        loop = ("\nSeamless loop: set the media server to loop it; the last frame flows into the first.\n"
                if self.mode != "reel" else "")
        return (f"{self.TITLE} - {MODES[self.mode]} - {w}x{h}, {FPS} fps, {scene.frames} frames "
                f"({scene.frames / FPS:.2f} s)\n{loop}\n") + readme_formats(w)

    def info(self):
        el = (self.finished or time.time()) - self.started
        eta = el / self.frame * (self.total - self.frame) if self.frame and self.state == "rendering" else None
        return {"id": self.id, "project": self.PROJECT, "mode": self.mode, "preview": self.preview, "state": self.state, "frame": self.frame,
                "total": self.total, "elapsed": round(el, 1), "eta": None if eta is None else round(eta),
                "folder": os.path.relpath(self.folder, OUT_DIR).replace("\\", "/"),
                "files": [os.path.relpath(p, OUT_DIR).replace("\\", "/") for p in self.files],
                "formats": self.formats, "error": self.error}

    def encoder_args(self, w, h, frames):
        dur = f"{frames / FPS:.4f}"
        args = ["ffmpeg", "-v", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        if self.preview:
            return args + ["-map", "0:v", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-vf", YUV_709,
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", self.files[0]]
        for fmt, path in zip(self.formats, self.files):
            f = FORMATS[fmt]
            args += ["-map", "0:v", "-map", "1:a", *f["v"], *f["a"], "-ar", "48000", "-t", dur]
            if fmt in ("prores", "mp4"):
                args += ["-vf", YUV_709]
            args.append(path)
        return args

    def run(self):
        enc = None
        try:
            self.state = "rendering"
            os.makedirs(self.folder, exist_ok=True)
            scene = self.scene()
            self.total = scene.frames
            w, h = round(self.SIZE[0] * self.scale), round(self.SIZE[1] * self.scale)
            enc = subprocess.Popen(self.encoder_args(w, h, scene.frames), stdin=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
            err_chunks = []
            threading.Thread(target=lambda: err_chunks.append(enc.stderr.read()), daemon=True).start()
            n = 0
            for frame in self.source(scene, w, h):
                enc.stdin.write(frame.tobytes())
                n += 1
                self.frame = n
            enc.stdin.close()
            code = enc.wait()
            time.sleep(0.2)
            if code != 0:
                err = b"".join(err_chunks).decode(errors="ignore")
                raise RuntimeError(err[-800:] or "encoder failed")
            if n != scene.frames:
                raise RuntimeError(f"got {n} frames, expected {scene.frames}")
            # a small note for whoever picks the files up
            if not self.preview:
                with open(os.path.join(self.folder, "README.txt"), "w") as f:
                    f.write(self.readme(scene, w, h))
            self.state = "done"
        except Exception as e:  # surfaced in the dashboard
            self.state = "error"
            self.error = str(e)
            if isinstance(e, MemoryError):
                self.error = ("Not enough free memory for a full-size render. Close some other programs "
                              "and try again.")
            if enc and enc.poll() is None:   # don't leave the encoder waiting for frames
                enc.kill()
        finally:
            self.finished = time.time()


# ---------------------------------------------------------------- dashboard hooks

def make_scene(manifest, scale, mode):
    if mode == "reel":
        return Scene(manifest, scale)
    if mode == "logo":
        return LogoLoopScene(manifest, scale)
    if mode == "countdown":
        return CountdownScene(manifest, scale)
    return LoopScene(manifest, scale)


PATTERN_NOTE = " Background pattern on: renders are named …_Pattern."


def loop_info(mode, frames, options, ready, pattern=False):
    """Dashboard info for a looping video (any stage)."""
    what = {"background": "Background", "screensaver": "Screensaver", "logo": "Logo loop", "countdown": "Countdown"}[mode]
    return {"marks": {"start": 0, "middle": frames // 2, "seam": frames - 1}, "tierFrames": {}, "frames": frames,
            "note": f"{what}: a seamless {frames / FPS:.1f} s loop ({frames} frames); set the media server to loop "
                    "it. Seam shows the last frame, which flows straight into the first."
                    + (PATTERN_NOTE if pattern else ""),
            "options": options, "ready": ready}


class Project:
    key, title = "ibw", "IBW 2026 Main Day"
    logo_dir, out_dir = LOGO_DIR, OUT_DIR
    labels = TIER_LABEL
    modes = ["reel", "background", "logo", "countdown"]
    size = (W, H)        # output px
    hint = ("Drop logos (PNG, SVG, JPG or WebP) into a tier. Drag the ⋮⋮ handle to reorder logos or move "
            "them to another tier; logos fill rows left to right, five per row, in the same order and timing "
            "as the 2025 video. <b>White</b> turns a logo into a white silhouette, like the original. "
            "<b>Original</b> keeps its colours.")

    def load(self):
        return load_manifest()

    def save(self, m):
        save_manifest(m)

    def max(self, tier):
        return LAYOUT[tier]["max"]

    def info(self, m, mode="reel"):
        options = [{"id": "pattern", "label": "Pattern", "on": bool(m.get("pattern"))}]
        if mode == "countdown":
            info = loop_info(mode, CD_FRAMES, options, os.path.exists(PLATES[LOOP_PLATE]), m.get("pattern"))
            info["marks"] = {"ten": 15, "five": 5 * CD_SEC + 15, "one": 9 * CD_SEC + 15, "zero": CD_FROM * CD_SEC + 15,
                             "end": CD_FRAMES - 1}
            info["note"] = (f"Countdown: 10 to 0, one number a second, over the background bands; 0 holds, then "
                            f"fades to black. {CD_FRAMES / FPS:.0f} s ({CD_FRAMES} frames), plays once (not a loop)."
                            + (PATTERN_NOTE if m.get("pattern") else ""))
            return info
        if mode == "logo":
            info = loop_info(mode, LOGO_LOOP, options, all(os.path.exists(p) for p in PLATES.values()),
                             m.get("pattern"))
            info["marks"] = {"start": 0, "week": 160, "conference": 370, "seam": LOGO_LOOP - 1}
            info["note"] = (f"Logo loop: {LOGO_LOOP / FPS:.0f} s ({LOGO_LOOP} frames), the opening of the reel with "
                            "the India Blockchain Week and IBW 2026 Conference logos held longer. It starts "
                            "and ends on black, so it loops cleanly." + (PATTERN_NOTE if m.get("pattern") else ""))
            return info
        if mode != "reel":
            return loop_info(mode, LOOP_LEN, options, os.path.exists(PLATES[LOOP_PLATE]),
                             m.get("pattern"))
        var = variant(m)
        frames = timeline(var)["frames"]
        note = (f"Bronze tier is on: the video runs {frames / FPS:.2f} s ({frames} frames)." if var == "bronze"
                else f"No Bronze logos: the video keeps the 2025 structure, {frames / FPS:.2f} s ({frames} frames). "
                     "Add a Bronze logo to switch the Bronze tier on.")
        return {"marks": PREVIEW[var],
                "tierFrames": {t: PREVIEW["bronze"][t] if t == "bronze" else PREVIEW[var][t] for t in TIER_ORDER},
                "frames": frames,
                "note": note + (PATTERN_NOTE if m.get("pattern") else ""),
                "options": options,
                "ready": all(os.path.exists(p) for p in PLATES.values())}

    def set_option(self, key, on):
        if key != "pattern":
            raise ValueError("unknown option")
        m = self.load()
        m["pattern"] = bool(on)
        self.save(m)

    def still(self, n, scale, mode="reel"):
        if mode == "reel":
            return still(n, scale)
        scene = make_scene(load_manifest(), scale, mode)
        return scene.render(max(0, min(n, scene.frames - 1)))

    def job(self, preview, formats, mode="reel"):
        return RenderJob(preview=preview, formats=formats, mode=mode)


PROJECT = Project()
