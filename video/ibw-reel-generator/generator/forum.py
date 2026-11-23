"""IBW Institutional Forum sponsor reel, drawn from scratch in the forum website's theme.

Same structure as the IBW reel (an intro lockup, then one page per tier with staggered logo
fade-ins and a slow zoom, then an ending), but there is no 2025 plate: the background (deep
green, the site's dotted world map with gold arcs into Mumbai), the text and the logo cards are
all rendered per frame. Tiers without logos are skipped, so the length follows the roster.

Text sprites, brand logos and the map's land mask come from prep/forum_assets.py.
"""
import json
import os
import threading

import cv2
import numpy as np
from PIL import Image

import engine
import layout

ROOT = engine.ROOT
ASSETS = os.path.join(ROOT, "assets", "forum")
LOGO_DIR = os.path.join(ROOT, "logos_forum")
MANIFEST = os.path.join(LOGO_DIR, "manifest.json")
OUT_DIR = os.path.join(engine.OUT_DIR, "Institutional Forum")
FPS = engine.FPS
# The IIF stage screen is 2304 x 960 (2.4 : 1). Everything is laid out in a 1536 px tall design
# space (the IBW reel's height, so text and card sizes carry over) and rendered at 0.625.
W, H = 3686, 1536
OUT_SCALE = 960 / H
OUT_W, OUT_H = round(W * OUT_SCALE), round(H * OUT_SCALE)   # 2304 x 960

TIER_ORDER = engine.TIER_ORDER
TIER_LABEL = {t: f"{t.title()} Partner" for t in TIER_ORDER}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


# website palette
BG, GREEN, CREAM = rgb("#03110c"), rgb("#103a2b"), rgb("#f4f1e8")
GOLD, SAGE = rgb("#c8a86b"), rgb("#8aa493")

# The partners page: every tier's logos together, in dashboard order (tier by tier), under one
# "The 2026 Partners" label - no tier names. Card size (design px), cards per row, max logos.
CARD = (720, 330, 4)
PARTNERS_MAX = 12
MAX = {t: engine.LAYOUT[t]["max"] for t in TIER_ORDER}
GAP = 44             # between cards
LABEL_GAP = 110      # the partners heading to the first row of cards
SAFE_Y, SAFE_X = 120, 240
# The stage screen sits behind the speakers and above the audience, whose heads cover its lower part:
# every page's content starts TOP px from the top instead of sitting centred (user 10-31)
TOP = 160
# The background lifted for the stage screen, where it read too dark (user 10-31): x1.25 in the middle,
# rising to x1.30 at the borders
BG_LIFT = (1.25, 1.30)
CARD_R = 26          # corner radius
HAIR, HAIR_GAP = 200, 48   # hairlines either side of a label: length, gap to the text
RISE, DRIFT = 40, 24       # entry rise and exit drift (px)
KZ = 0.0002                # slow zoom per frame, like the IBW reel's

# world map: the site's map, redrawn as a crisp dot grid
MAP_W, MAP_DY = 3100, 30
DOT_PITCH, DOT_R = 16, 3.6

_meta = None


def meta():
    global _meta
    if _meta is None:
        with open(os.path.join(ASSETS, "forum.json")) as f:
            _meta = json.load(f)
    return _meta


def reload_meta():
    """After the text is rendered again (an edit in the dashboard)."""
    global _meta
    _meta = None


# ---------------------------------------------------------------- manifest

def load_manifest():
    return engine.load_manifest(MANIFEST)


def save_manifest(m):
    engine.save_manifest(m, MANIFEST)


# ---------------------------------------------------------------- easing / timing

def clip01(x):
    return min(1.0, max(0.0, x))


def ease_out(t):
    t = clip01(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clip01(t)
    return t * t


def env(n, t_in, d_in, t_out=None, d_out=14, rise=RISE):
    """Opacity and vertical offset of an element that rises in and drifts out."""
    a = ease_out((n - t_in) / d_in)
    b = ease_in((n - t_out) / d_out) if t_out is not None else 0.0
    return a * (1 - b), (1 - a) * rise - b * DRIFT


def timeline(manifest):
    """Pages in order: intro lockup, partners title, one page per tier with logos, ending."""
    pages = [{"kind": "intro", "start": 0, "out": 176}]
    n = 188
    logos = partner_logos(manifest)
    if logos:
        dur = int(np.clip(100 + 10 * len(logos), 120, 220))
        pages.append({"kind": "partners", "start": n, "out": n + dur})
        n += dur + 8
    pages.append({"kind": "outro", "start": n, "out": None})
    end = n + 150
    marks = {}
    for p in pages:
        p["mid"] = (p["start"] + p["out"]) / 2 if p["out"] else p["start"] + 60
        # a frame where the page is fully on screen (dashboard preview buttons)
        key = p["kind"]
        marks[key] = int(p["out"] - 10) if p["out"] else int(p["start"] + 100)
    # map opacity: bright while the arcs draw, dimmed under the text, faint behind the cards
    keys = [(0, 0), (30, .6), (72, .6), (100, .24)]
    if logos:
        keys += [(pages[1]["start"], .24), (pages[1]["start"] + 20, .16), (n - 8, .16)]
    keys += [(n + 30, .18), (end, .18)]     # the ending: map kept low so the credits read cleanly
    k = np.array(keys, np.float32)
    frames = np.arange(end)
    fade = np.clip(np.minimum(frames / 18, (end - 1 - frames) / 30), 0, 1)
    return {"pages": pages, "frames": end, "marks": marks,
            "map": np.interp(frames, k[:, 0], k[:, 1]).astype(np.float32),
            # start and end dissolve to the plain green (not black), so the looping reel meets itself on green
            "fade": (fade * fade * fade * (fade * (6 * fade - 15) + 10)).astype(np.float32)}   # smootherstep


# ---------------------------------------------------------------- drawing helpers

def premul(rgba):
    rgba = rgba.copy()
    rgba[..., :3] *= rgba[..., 3:4]
    return rgba


def sprite(img, scale, size=None):
    """Straight-alpha float RGBA -> premultiplied, resized to `size` (or by `scale`)."""
    src = premul(img)
    h, w = src.shape[:2]
    tw, th = size if size else (w * scale, h * scale)
    tw, th = max(1, round(tw)), max(1, round(th))
    interp = cv2.INTER_AREA if tw < w else cv2.INTER_CUBIC
    return cv2.resize(src, (tw, th), interpolation=interp).clip(0, 1)


def load_png(path):
    return np.asarray(Image.open(path).convert("RGBA")).astype(np.float32) / 255


def blit(frame, spr, cx, cy, s, op):
    """Draw premultiplied sprite centred at (cx, cy), scaled by s, at opacity op (frame: float RGB 0..1)."""
    if op <= 0.002:
        return
    Hh, Ww = frame.shape[:2]
    h, w = spr.shape[:2]
    ox, oy = cx - s * w / 2, cy - s * h / 2
    x0, y0 = int(np.floor(ox)) - 2, int(np.floor(oy)) - 2
    x1, y1 = int(np.ceil(ox + s * w)) + 3, int(np.ceil(oy + s * h)) + 3
    x0c, y0c, x1c, y1c = max(x0, 0), max(y0, 0), min(x1, Ww), min(y1, Hh)
    if x1c <= x0c or y1c <= y0c:
        return
    M = np.array([[s, 0, ox - x0c], [0, s, oy - y0c]], np.float32)
    layer = cv2.warpAffine(spr, M, (x1c - x0c, y1c - y0c), flags=cv2.INTER_CUBIC).clip(0, 1)
    a = layer[..., 3:4] * op
    region = frame[y0c:y1c, x0c:x1c]
    region *= 1 - a
    region += layer[..., :3] * op


def hline(frame, xa, xb, y, thick, color, op):
    """Anti-aliased horizontal hairline from xa to xb (any order) at y."""
    if op <= 0.002 or abs(xb - xa) < 0.5:
        return
    xa, xb = min(xa, xb), max(xa, xb)
    Hh, Ww = frame.shape[:2]
    x0, x1 = max(0, int(np.floor(xa))), min(Ww, int(np.ceil(xb)) + 1)
    y0, y1 = max(0, int(np.floor(y - thick / 2))), min(Hh, int(np.ceil(y + thick / 2)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    xs = np.arange(x0, x1, dtype=np.float32)
    ys = np.arange(y0, y1, dtype=np.float32)
    cx = np.clip(np.minimum(xs + 1 - xa, xb - xs), 0, 1)
    cy = np.clip(np.minimum(ys + 1 - (y - thick / 2), (y + thick / 2) - ys), 0, 1)
    a = (cy[:, None] * cx[None, :] * op)[..., None]
    region = frame[y0:y1, x0:x1]
    region += a * (color - region)


def rounded_card(cw, ch, r, scale):
    """Logo card like the site's: rounded, soft diagonal green gradient, faint cream border."""
    ss = 4
    w, h = max(2, round(cw * scale)), max(2, round(ch * scale))
    W4, H4, R4 = w * ss, h * ss, max(1, round(r * scale * ss))
    mask = np.zeros((H4, W4), np.uint8)
    cv2.rectangle(mask, (R4, 0), (W4 - 1 - R4, H4 - 1), 255, -1)
    cv2.rectangle(mask, (0, R4), (W4 - 1, H4 - 1 - R4), 255, -1)
    for cx, cy in [(R4, R4), (W4 - 1 - R4, R4), (R4, H4 - 1 - R4), (W4 - 1 - R4, H4 - 1 - R4)]:
        cv2.circle(mask, (cx, cy), R4, 255, -1)
    bw = max(1, round(2 * scale * ss))
    inner = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * bw + 1, 2 * bw + 1)))
    full = cv2.resize(mask.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)
    body = cv2.resize(inner.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((xx / w * 0.45 + yy / h * 0.55), 0, 1)[..., None]
    fill = rgb("#0c2a1e") * (1 - t) + rgb("#04150e") * t
    border = (full - body)[..., None]
    col = fill * body[..., None] + CREAM * 0.16 * border + fill * border * 0.84
    alpha = full * 0.95
    out = np.dstack([col * 0.95, alpha])   # premultiplied
    return out.astype(np.float32)


# ---------------------------------------------------------------- static layers (per scale)

_static = {}
_static_lock = threading.Lock()


def static_layers(scale):
    with _static_lock:
        if scale not in _static:
            _static[scale] = build_static(scale)
        return _static[scale]


PATTERN_OP = 0.09   # the site's geometric pattern, when switched on: a faint sage line work


def pattern_base(scale):
    """The static background with the site's geometric pattern blended in, very faintly."""
    st = static_layers(scale)
    with _static_lock:
        if "base_pattern" not in st:
            h, w = st["dots"].shape
            a = cv2.imread(os.path.join(ASSETS, meta()["pattern"]), cv2.IMREAD_GRAYSCALE).astype(np.float32)
            # same line size as on the IBW wall: scale by height, keep the centre (the stage is narrower)
            pw = round(a.shape[1] * h / a.shape[0])
            a = cv2.resize(a, (pw, h), interpolation=cv2.INTER_AREA)
            x0 = max(0, (pw - w) // 2)
            a = a[:, x0:x0 + w]
            # fades out into the vignette like everything else
            a *= PATTERN_OP / 255 * np.clip(1 - 0.35 * st["nx"] ** 2 - 0.25 * st["ny"] ** 2, 0, 1)
            base = st["base"].copy()
            for c in range(3):
                ch = base[..., c]
                ch += a * (SAGE[c] * st["lift"] - ch)
            st["base_pattern"] = base
        return st["base_pattern"]


def map_xy(x, y, scale):
    """Site map image px -> output px (before the map's own slow zoom)."""
    m = meta()["map"]
    k = MAP_W / m["size"][0]
    return ((W / 2 + (x - m["size"][0] / 2) * k) * scale, (H / 2 + MAP_DY + (y - m["size"][1] / 2) * k) * scale)


def build_static(scale):
    w, h = round(W * scale), round(H * scale)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    # background: deep green, a soft lighter-green pool in the middle, warm light from above, vignette
    base = np.empty((h, w, 3), np.float32)
    base[:] = BG
    pool = np.exp(-((nx / 0.75) ** 2 + (ny / 1.1) ** 2) * 1.6)[..., None]
    base += pool * (GREEN - BG) * 0.55
    warm = np.exp(-((nx / 0.55) ** 2 + ((ny + 1.15) / 0.75) ** 2) * 2.0)[..., None]
    base += warm * GOLD * 0.05
    base *= np.clip(1 - 0.22 * nx ** 2 - 0.18 * ny ** 2, 0, 1)[..., None]
    border = np.clip((nx ** 4 + ny ** 4) ** 0.25, 0, 1)          # 0 in the middle, 1 along every edge
    lift = (BG_LIFT[0] + (BG_LIFT[1] - BG_LIFT[0]) * border).astype(np.float32)
    base *= lift[..., None]       # the map's sage / gold are lifted the same where they are drawn

    # dotted land
    m = meta()["map"]
    land = cv2.imread(os.path.join(ASSETS, "land.png"), cv2.IMREAD_GRAYSCALE)
    k = MAP_W / m["size"][0]
    dots = np.zeros((h, w), np.uint8)
    rng = np.random.default_rng(7)
    sh = 4
    rows = int(m["size"][1] * k / (DOT_PITCH * 0.866)) + 2
    cols = int(MAP_W / DOT_PITCH) + 2
    for r in range(rows):
        for c in range(cols):
            ox = (c + 0.5 * (r % 2)) * DOT_PITCH
            oy = r * DOT_PITCH * 0.866
            ix, iy = int(ox / k), int(oy / k)
            if ix >= land.shape[1] or iy >= land.shape[0] or not land[iy, ix]:
                continue
            X, Y = map_xy(ox / k, oy / k, scale)
            v = int(255 * (0.7 + 0.3 * rng.random()))
            cv2.circle(dots, (int(X * (1 << sh)), int(Y * (1 << sh))), max(1, int(DOT_R * scale * (1 << sh))),
                       v, -1, cv2.LINE_AA, sh)
    # dissolve the map's left / right edges into the vignette
    dots = dots.astype(np.float32) / 255 * np.clip(1.25 - 0.9 * np.abs(nx) ** 3, 0, 1)

    # arcs from the city glows into Mumbai (quadratic curves bowing north)
    hub = np.array(map_xy(*m["hub"], scale), np.float32)
    arcs = []
    for cx, cy in m["cities"]:
        a = np.array(map_xy(cx, cy, scale), np.float32)
        d = np.linalg.norm(hub - a)
        ctrl = (a + hub) / 2 - np.array([0, 0.32 * d], np.float32)
        t = np.linspace(0, 1, 160, dtype=np.float32)[:, None]
        arcs.append((1 - t) ** 2 * a + 2 * (1 - t) * t * ctrl + t ** 2 * hub)
    return {"base": base, "lift": lift, "dots": dots, "arcs": arcs, "hub": hub, "nx": nx, "ny": ny,
            # triangular dither (+0.5 for rounding), +-0.75 LSB
            "noise": (rng.random((h, w, 1), np.float32) + rng.random((h, w, 1), np.float32) - 1) * 0.75 + 0.5}


ARC_START, ARC_STEP, ARC_DUR = 4, 4, 26


def gold_layer(st, n, scale):
    """Arcs, city nodes and the Mumbai glow (alpha, additive gold) at frame n."""
    h, w = st["dots"].shape
    lines = np.zeros((h, w), np.uint8)
    sh = 4
    th = max(1, round(2.2 * scale))
    tips = []
    for i, pts in enumerate(st["arcs"]):
        p = ease_out((n - ARC_START - ARC_STEP * i) / ARC_DUR)
        if p <= 0:
            continue
        k = max(2, int(len(pts) * p))
        cv2.polylines(lines, [(pts[:k] * (1 << sh)).astype(np.int32)], False, 191, th, cv2.LINE_AA, sh)
        tips.append((pts[0], 0.9 * min(1, p * 4)))          # city node
        if p < 1:
            tips.append((pts[k - 1], 1.0 * (1 - p) ** 0.5))   # travelling head
    lay = lines.astype(np.float32)
    lay *= 1 / 255
    # soft glow around everything drawn so far (quarter res)
    small = cv2.resize(lay, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), max(0.6, 1.6 * scale)), (w, h))
    cv2.scaleAdd(glow, 0.9, lay, dst=lay)
    del glow
    for (x, y), a in tips:
        node(lay, x, y, 5 * scale, 14 * scale, a)
    arrived = sum(1 for i in range(len(st["arcs"])) if n >= ARC_START + ARC_STEP * i + ARC_DUR)
    hub_a = min(1.0, (n - ARC_START - ARC_DUR + 4) / 10) if n > ARC_START + ARC_DUR - 4 else 0.0
    if hub_a > 0:
        hx, hy = st["hub"]
        node(lay, hx, hy, 9 * scale, (34 + 2 * arrived) * scale, hub_a * 1.4)
        # slow pulse ring
        ph = ((n - ARC_START - ARC_DUR) % 50) / 50
        r = (12 + 80 * ease_out(ph)) * scale
        ring = np.zeros_like(lay)
        cv2.circle(ring, (int(hx * 16), int(hy * 16)), int(r * 16), 1.0, max(1, round(2 * scale)), cv2.LINE_AA, 4)
        cv2.scaleAdd(ring, 0.6 * (1 - ph) * hub_a, lay, dst=lay)
    return lay


def node(lay, x, y, r, glow, a):
    h, w = lay.shape
    R = int(glow * 3) + 2
    x0, x1, y0, y1 = max(0, int(x) - R), min(w, int(x) + R + 1), max(0, int(y) - R), min(h, int(y) + R + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    core = np.clip(r + 0.5 - d, 0, 1)
    lay[y0:y1, x0:x1] += a * (core + 0.55 * np.exp(-(d / max(glow, 1e-3)) ** 2))


# ---------------------------------------------------------------- layout

def logo_size(lg, cw, ch):
    ar = lg["w"] / lg["h"]
    hh = (0.15 * cw * ch / ar) ** 0.5
    ww = hh * ar
    k = min(1.0, 0.70 * cw / ww, 0.40 * ch / hh) * float(lg.get("scale", 1.0))
    return ww * k, hh * k


def partner_logos(manifest):
    return [lg for t in TIER_ORDER for lg in manifest["tiers"][t][:MAX[t]]][:PARTNERS_MAX]


def layout_partners(logos):
    """Label centre y and cards [(logo, cx, cy, cw, ch)] (design px); label + cards from TOP down."""
    cw, ch, per_row = CARD
    n_rows = -(-len(logos) // per_row)
    base, extra = divmod(len(logos), n_rows)
    sizes = [base + (r < extra) for r in range(n_rows)]
    label_h = meta()["text"]["partners_title"]["h"]
    avail_h = H - TOP - SAFE_Y - label_h - LABEL_GAP
    k = min(1.0, avail_h / (n_rows * ch + (n_rows - 1) * GAP),
            (W - 2 * SAFE_X) / (max(sizes) * cw + (max(sizes) - 1) * GAP))
    cw, ch, gap = cw * k, ch * k, GAP * k
    top = TOP
    label_cy = top + label_h / 2
    cards, i = [], 0
    y = top + label_h + LABEL_GAP + ch / 2
    for cnt in sizes:
        row = logos[i:i + cnt]
        i += cnt
        x = W / 2 - (cnt * cw + (cnt - 1) * gap) / 2 + cw / 2
        for lg in row:
            cards.append((lg, x, y, cw, ch))
            x += cw + gap
        y += ch + gap
    return label_cy, cards


# Vertical centres (design px) of the lockups; each group's top edge is at TOP
INTRO_Y = {"logo": 330, "title": 740, "meta": 960}
OUTRO_Y = {"title": 228, "label": 458, "logo": 582}     # title, then the credits
IBW_LOGO_H, HASHED_H = 340, 140      # India Blockchain Week 2026 stacked logo; Hashed Emergent
# Credits: Hosted by (Hashed Emergent) and Strategic partner (eSutra), two columns either side of the centre.
# eSutra's logo is assets/forum/esutra.png (white on transparent; without it a serif wordmark stands in).
CREDIT_GAP, CREDIT_HAIR = 150, 70        # between the two columns (widest parts); shorter hairlines
PARTNER_LOGO, PARTNER_W = os.path.join(ASSETS, "esutra.png"), 650   # a wide lockup: sized by width

# The dashboard's edit mode: what can be moved / resized (id, label, page), and which element each text
# group belongs to. The edits (layout.json) are applied on top of the positions above.
ELEMENTS = [("intro_logo", "IBW logo", "intro"), ("intro_title", "Title", "intro"),
            ("intro_meta", "Date & venue", "intro"), ("partners_title", "Partners heading", "partners"),
            ("partners_cards", "Partner logos", "partners"), ("out_title", "Ending title", "outro"),
            ("credit_1", "Hosted by", "outro"), ("credit_2", "Strategic partner", "outro")]
TEXT_EL = {"intro_title": "intro_title", "intro_meta": "intro_meta", "partners_title": "partners_title",
           "out_title": "out_title", "out_hosted": "credit_1", "out_partner": "credit_2", "partner_word": "credit_2"}
TEXT_EDIT_KIND = {"intro_title": "words", "partners_title": "words", "out_title": "words"}   # *italic* allowed
TEXT_LABEL = {"intro_title": "Title", "intro_meta": "Date & venue", "partners_title": "Partners heading",
              "out_title": "Ending title", "out_hosted": "Hosted by label", "out_partner": "Strategic partner label"}


# ---------------------------------------------------------------- scene

class Scene:
    def __init__(self, manifest, scale=1.0):
        self.scale = scale
        self.tl = timeline(manifest)
        self.st = static_layers(scale)
        self.base = pattern_base(scale) if manifest.get("pattern") else self.st["base"]
        self.lay = layout.load(LOGO_DIR)            # edit-mode moves / sizes (none: as designed)
        k = self.k
        M = meta()
        self.text = {g: [(sprite(load_png(os.path.join(ASSETS, it["file"])), scale * k(TEXT_EL.get(g))),
                          it["dx"], it["dy"]) for it in v["items"]] for g, v in M["text"].items()}
        self.text_w = {g: v["w"] for g, v in M["text"].items()}
        self.text_h = {g: v["h"] for g, v in M["text"].items()}
        ibw = load_png(os.path.join(ASSETS, M["logos"]["ibw-full"]))
        self.ibw = sprite(ibw, scale * IBW_LOGO_H / ibw.shape[0] * k("intro_logo"))
        self.ibw_w = ibw.shape[1] * IBW_LOGO_H / ibw.shape[0]
        hashed = load_png(os.path.join(ASSETS, M["logos"]["hashed"]))
        hashed[..., :3] = CREAM
        self.hashed = sprite(hashed, scale * HASHED_H / hashed.shape[0] * k("credit_1"))
        self.partner = None
        if os.path.exists(PARTNER_LOGO):
            pl = load_png(PARTNER_LOGO)
            pl[..., :3] = CREAM
            self.partner = sprite(pl, scale * PARTNER_W / pl.shape[1] * k("credit_2"))
            self.partner_h = pl.shape[0] * PARTNER_W / pl.shape[1]
        # the two credit columns, the pair centred as a whole: each column is as wide as its widest
        # part (label + hairlines, or logo), with CREDIT_GAP between them
        logo_w = [hashed.shape[1] * HASHED_H / hashed.shape[0],
                  PARTNER_W if self.partner is not None else self.text_w["partner_word"]]
        cols = [max(self.text_w[g] + 2 * (HAIR_GAP + CREDIT_HAIR), lw)
                for g, lw in zip(("out_hosted", "out_partner"), logo_w)]
        total = cols[0] + CREDIT_GAP + cols[1]
        self.credit_x = [W / 2 - total / 2 + cols[0] / 2, W / 2 + total / 2 - cols[1] / 2]
        self.credit_w = cols
        self.partners = None
        self.cards_box = None
        logos = partner_logos(manifest)
        if logos:
            label_cy, cards = layout_partners(logos)
            # the cards move / resize as one group, about the group's centre
            x0 = min(c[1] - c[3] / 2 for c in cards)
            x1 = max(c[1] + c[3] / 2 for c in cards)
            y0 = min(c[2] - c[4] / 2 for c in cards)
            y1 = max(c[2] + c[4] / 2 for c in cards)
            gc = ((x0 + x1) / 2, (y0 + y1) / 2)
            self.cards_box = (gc[0], gc[1], x1 - x0, y1 - y0)
            kc = k("partners_cards")
            items = []
            for lg, cx, cy, cw, ch in cards:
                card = rounded_card(cw, ch, CARD_R * cw / CARD[0], scale * kc)
                lw, lh = logo_size(lg, cw, ch)
                src = engine.logo_rgba(lg, LOGO_DIR)
                if lg.get("mode", "white") == "white":
                    src[..., :3] = CREAM
                x, y = self.place("partners_cards", cx, cy, *gc)
                items.append((card, sprite(src, scale, (lw * scale * kc, lh * scale * kc)), x, y))
            self.partners = (label_cy, items)

    # ---------------------------------------------------------- edit mode
    def k(self, eid):
        return layout.get(self.lay, eid)[2] if eid else 1.0

    def place(self, eid, x, y, cx, cy):
        """A point of an element, moved and scaled (about the element's centre cx, cy) by its edit."""
        dx, dy, k = layout.get(self.lay, eid)
        if k == 1:
            return x + dx, y + dy
        return cx + (x - cx) * k + dx, cy + (y - cy) * k + dy

    def edit_boxes(self):
        """Each element's box as it now sits (design px: centre x, y, width, height) and its edit."""
        out = {}

        def box(eid, cx, cy, w, h, ox=0.0, oy=0.0):
            # (ox, oy): the box centre's offset from the element's scaling centre
            dx, dy, k = layout.get(self.lay, eid)
            out[eid] = {"box": [cx + ox * k + dx, cy + oy * k + dy, w * k, h * k], "dx": dx, "dy": dy, "k": k}

        box("intro_logo", W / 2, INTRO_Y["logo"], self.ibw_w, IBW_LOGO_H)
        for g, y in (("intro_title", INTRO_Y["title"]), ("intro_meta", INTRO_Y["meta"]),
                     ("out_title", OUTRO_Y["title"])):
            box(g, W / 2, y, self.text_w[g], self.text_h[g])
        if self.partners:
            box("partners_title", W / 2, self.partners[0], self.text_w["partners_title"], self.text_h["partners_title"])
            box("partners_cards", *self.cards_box)
        logo_h = [HASHED_H, self.partner_h if self.partner is not None else self.text_h["partner_word"]]
        yl, yg = OUTRO_Y["label"], OUTRO_Y["logo"]
        for i, g in enumerate(("out_hosted", "out_partner")):
            top, bot = yl - self.text_h[g] / 2, yg + logo_h[i] / 2
            cy = (yl + yg) / 2
            box(f"credit_{i + 1}", self.credit_x[i], cy, self.credit_w[i], bot - top, 0.0, (top + bot) / 2 - cy)
        return out

    @property
    def frames(self):
        return self.tl["frames"]

    # ---------------------------------------------------------- per-frame
    def render(self, n):
        sc, st = self.scale, self.st
        h, w = st["dots"].shape
        f = self.base.copy()
        # map: dots + gold arcs, slowly zooming out over the whole reel
        z = 1.06 - 0.06 * n / max(1, self.frames - 1)
        cx, cy = w / 2, h / 2 + MAP_DY * sc
        M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
        mop = float(self.tl["map"][min(n, self.frames - 1)])
        if mop > 0.002:
            # per channel, in place: full-frame float temporaries add up at 4608 x 1536
            dots = cv2.warpAffine(st["dots"], M, (w, h), flags=cv2.INTER_LINEAR)
            dots *= mop
            gl = cv2.warpAffine(gold_layer(st, n, sc), M, (w, h), flags=cv2.INTER_LINEAR)
            gl *= min(1.0, mop / 0.6 * 1.1)
            lift = st["lift"]
            for c in range(3):
                ch = f[..., c]
                ch += dots * (SAGE[c] * lift - ch)
                ch += gl * (GOLD[c] * lift)
            del dots, gl
        for p in self.tl["pages"]:
            if n < p["start"] - 2 or (p["out"] is not None and n > p["out"] + 16):
                continue
            s = 1 + KZ * (p["mid"] - n)
            getattr(self, "page_" + p["kind"])(f, n, p, s)
        fade = float(self.tl["fade"][min(n, self.frames - 1)])
        if fade < 1:            # everything dissolves into the bare background (green, + pattern if on)
            f -= self.base
            f *= fade
            f += self.base
        f *= 255
        f += st["noise"]        # dither against banding in the dark gradients
        np.clip(f, 0, 255, out=f)
        return f.astype(np.uint8)

    def put(self, f, spr, x, y, s, op, dy=0.0):
        """Place a sprite whose centre is (x, y) in output px, inside a page zooming by s."""
        sc = self.scale
        cx, cy = W / 2, H / 2
        blit(f, spr, (cx + s * (x - cx)) * sc, (cy + s * (y + dy - cy)) * sc, s, op)

    def words(self, f, n, group, y, s, t0, step, d_in, t_out):
        ex, ey, k = layout.get(self.lay, TEXT_EL[group])
        for i, (spr, dx, dy) in enumerate(self.text[group]):
            op, oy = env(n, t0 + step * i, d_in, t_out)
            self.put(f, spr, W / 2 + ex + dx * k, y + ey + dy * k, s, op, oy)

    def label(self, f, n, group, y, s, t0, t_out, x=W / 2, hair=HAIR):
        """Tracked caps label with hairlines growing out either side (the site's section labels)."""
        spr = self.text[group][0][0]
        k = self.k(TEXT_EL[group])
        op, oy = env(n, t0, 16, t_out, rise=RISE / 2)
        self.put(f, spr, x, y, s, op, oy)
        grow = ease_out((n - t0 - 4) / 24)
        half = self.text_w[group] / 2 * k + HAIR_GAP * k
        hair = hair * k
        sc, cx, cy = self.scale, W / 2, H / 2
        yy = (cy + s * (y + oy - cy)) * sc
        for sign in (-1, 1):
            xa = x + sign * half
            xb = xa + sign * hair * grow
            hline(f, (cx + s * (xa - cx)) * sc, (cx + s * (xb - cx)) * sc, yy, max(1.0, 2 * sc),
                  GOLD, op * 0.55)

    def page_intro(self, f, n, p, s):
        op, dy = env(n, 66, 20, p["out"])
        x, y = self.place("intro_logo", W / 2, INTRO_Y["logo"], W / 2, INTRO_Y["logo"])
        self.put(f, self.ibw, x, y, s, op, dy)
        self.words(f, n, "intro_title", INTRO_Y["title"], s, 74, 5, 22, p["out"])
        self.words(f, n, "intro_meta", INTRO_Y["meta"], s, 98, 2, 20, p["out"])

    def page_partners(self, f, n, p, s):
        t = p["start"]
        label_cy, items = self.partners
        self.words(f, n, "partners_title", label_cy, s, t, 4, 22, p["out"])
        for i, (card, logo, x, y) in enumerate(items):
            op, dy = env(n, t + 14 + 3 * i, 22, p["out"])
            self.put(f, card, x, y, s, op, dy)
            lop, _ = env(n, t + 18 + 3 * i, 20, p["out"])
            self.put(f, logo, x, y, s, lop, dy)

    def page_outro(self, f, n, p, s):
        t = p["start"]
        self.words(f, n, "out_title", OUTRO_Y["title"], s, t, 4, 24, None)
        self.credits(f, n, OUTRO_Y["label"], OUTRO_Y["logo"], s, t + 26)

    def credits(self, f, n, y_label, y_logo, s, t):
        """Hosted by Hashed Emergent | Strategic partner eSutra, rising in left to right."""
        for i, (group, logo) in enumerate((("out_hosted", self.hashed), ("out_partner", self.partner))):
            eid, cx, cy = f"credit_{i + 1}", self.credit_x[i], (y_label + y_logo) / 2
            k = self.k(eid)
            t0 = t + 12 * i
            lx, ly = self.place(eid, cx, y_label, cx, cy)
            self.label(f, n, group, ly, s, t0, None, lx, CREDIT_HAIR)
            op, dy = env(n, t0 + 6, 22)
            x, y = self.place(eid, cx, y_logo, cx, cy)
            if logo is not None:
                self.put(f, logo, x, y, s, op, dy)
            else:
                spr, ox, oy = self.text["partner_word"][0]
                self.put(f, spr, x + ox * k, y + oy * k, s, op, dy)


# ---------------------------------------------------------------- background loop

LOOP = 500                 # 20 s; every motion below repeats a whole number of times per loop
MAP_OP = 0.16              # the map, faint (other video plays over it)
# soft bands of light sweeping across the dots: (angle, start phase, width px, strength)
WAVES = [(0.35, 0.0, 420, 0.55), (-0.25, 0.5, 520, 0.4)]
RIPPLE_P = 125             # each city sends out a slow ring every 5 s, at its own moment
EDGE = (0.55, 0.5)         # extra darkening towards the left / right and top / bottom edges


class LoopScene(Scene):
    """Background loop: the forum's green, darker at the edges, the dotted map faint, with soft bands
    of light passing across it and a few cities glowing and rippling. No arcs: it plays behind PIPs
    and speaker videos, so it stays calm."""

    def __init__(self, manifest, scale=1.0):
        super().__init__(manifest, scale)
        self.mop = MAP_OP
        st, sc = self.st, scale
        h, w = st["dots"].shape
        nx, ny = st["nx"], st["ny"]
        self.edge = ((1 - EDGE[0] * np.abs(nx) ** 3) * (1 - EDGE[1] * np.abs(ny) ** 3)).astype(np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.waves = []
        for ang, ph, width, k in WAVES:
            xp = (xx * np.cos(ang) + yy * np.sin(ang)) / sc          # design px along the wave's travel
            lo, hi = float(xp.min()) - 3 * width, float(xp.max()) + 3 * width
            self.waves.append((xp.astype(np.float32), lo, hi, ph, width, k))
        self.cities = [pts[0] for pts in st["arcs"]] + [st["hub"]]

    @property
    def frames(self):
        return LOOP

    def wave(self, n):
        """Brightness (0..1) of the light bands at frame n; each crosses the screen once per loop
        and is off screen at the wrap, so the loop is seamless."""
        lit = None
        for xp, lo, hi, ph, width, k in self.waves:
            pos = lo + ((n / LOOP + ph) % 1) * (hi - lo)
            band = np.exp(-((xp - pos) / width) ** 2) * k
            lit = band if lit is None else np.maximum(lit, band)
        return lit

    def cities_layer(self, n):
        st, sc = self.st, self.scale
        h, w = st["dots"].shape
        rings = np.zeros((h, w), np.uint8)
        lay = np.zeros((h, w), np.float32)
        for i, (x, y) in enumerate(self.cities):
            p = ((n + i * 47) % RIPPLE_P) / RIPPLE_P
            node(lay, x, y, 3.5 * sc, 12 * sc, 0.45 + 0.25 * np.sin(np.pi * p) ** 2)
            r = (10 + 90 * ease_out(p)) * sc
            cv2.circle(rings, (int(x * 16), int(y * 16)), int(r * 16), int(150 * (1 - p) ** 1.6),
                       max(1, round(2 * sc)), cv2.LINE_AA, 4)
        lay += rings.astype(np.float32) / 255
        return lay

    def render(self, n):
        st = self.st
        f = self.base.copy()
        lit = self.wave(n)
        dots = st["dots"]
        a = dots * (self.mop + 0.35 * lit)           # dots: faint sage, lifted where a band passes
        add = dots * lit * 0.22
        gl = self.cities_layer(n)
        add += gl * 0.55
        add *= st["lift"]
        for c in range(3):
            ch = f[..., c]
            ch += a * (SAGE[c] * st["lift"] - ch)
            ch += add * GOLD[c]
        del a, add, gl, lit
        f *= self.edge[..., None]
        f *= 255
        f += st["noise"]
        np.clip(f, 0, 255, out=f)
        return f.astype(np.uint8)


# ---------------------------------------------------------------- logo loop
# 20 s (user 10-31): the forum's lockup (the IBW logo and "IBW Institutional Forum 2026") over the map,
# where gold lines keep coming in from the cities to Mumbai, on and on. The lockup rises in at the
# start and fades out at the end, and every line repeats a whole number of times per loop, so the last
# frame flows into the first.
LOGO_LOOP = 500
LL_IN, LL_OUT, LL_OUT_D = 8, 446, 34        # the lockup: in, starts leaving, fade-out length (frames)
LL_MAP = 0.30                               # the dots, a little stronger than under the reel's title
ARC_P = LOGO_LOOP // 2                      # each city sends a line twice per loop
ARC_DRAW, ARC_STAY, ARC_FADE = 40, 105, 55  # a line: draws in, stays, fades (within ARC_P)
ARC_ORDER = [0, 6, 3, 9, 1, 7, 4, 10, 2, 8, 5]   # the cities take turns, scattered over the map
ARC_GAIN = 0.75
LL_KNOCK = 0.65                             # the lines are this much fainter behind the lockup, for the text


def loop_gold_layer(st, n, scale):
    """Gold lines arriving from the cities into Mumbai one after another (alpha, additive gold),
    periodic in LOGO_LOOP."""
    h, w = st["dots"].shape
    lay = np.zeros((h, w), np.float32)
    sh = 4
    th = max(1, round(2.2 * scale))
    pad = int(20 * scale) + 4
    arcs = st["arcs"]
    order = [i for i in ARC_ORDER if i < len(arcs)] + [i for i in range(len(arcs)) if i not in ARC_ORDER]
    tips = []
    arrivals = 0.0
    for slot, i in enumerate(order):
        pts = arcs[i]
        u = (n - slot * ARC_P / len(order)) % ARC_P
        if u >= ARC_DRAW + ARC_STAY + ARC_FADE:
            continue
        p = ease_out(u / ARC_DRAW)
        a = 1.0 - ease_in((u - ARC_DRAW - ARC_STAY) / ARC_FADE)
        k = max(2, int(len(pts) * p))
        x0, y0 = np.floor(pts[:k].min(0)).astype(int) - pad
        x1, y1 = np.ceil(pts[:k].max(0)).astype(int) + pad
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        if x1 <= x0 or y1 <= y0:
            continue
        sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.polylines(sub, [((pts[:k] - (x0, y0)) * (1 << sh)).astype(np.int32)], False, 191, th, cv2.LINE_AA, sh)
        np.maximum(lay[y0:y1, x0:x1], sub.astype(np.float32) * (a / 255), out=lay[y0:y1, x0:x1])
        tips.append((pts[0], 0.9 * min(1, p * 4) * a))                  # city node
        if p < 1:
            tips.append((pts[k - 1], 1.0 * (1 - p) ** 0.5))              # travelling head
        # Mumbai flares as each line lands
        arrivals += max(0.0, 1 - abs(u - ARC_DRAW) / 14)
    small = cv2.resize(lay, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), max(0.6, 1.6 * scale)), (w, h))
    cv2.scaleAdd(glow, 0.9, lay, dst=lay)
    del glow
    for (x, y), a in tips:
        node(lay, x, y, 5 * scale, 14 * scale, a)
    hx, hy = st["hub"]
    node(lay, hx, hy, 9 * scale, 44 * scale, 1.4 + 0.5 * min(1.0, arrivals))
    ph = (n % 50) / 50                                # slow pulse ring, 10 per loop
    r = (12 + 80 * ease_out(ph)) * scale
    ring = np.zeros_like(lay)
    cv2.circle(ring, (int(hx * 16), int(hy * 16)), int(r * 16), 1.0, max(1, round(2 * scale)), cv2.LINE_AA, 4)
    cv2.scaleAdd(ring, 0.6 * (1 - ph), lay, dst=lay)
    return lay


class LogoLoopScene(Scene):
    """The lockup over the map with lines coming in (see LOGO_LOOP)."""

    def __init__(self, manifest, scale=1.0):
        super().__init__(manifest, scale)
        # where the lockup sits (soft): the lines dim behind it
        h, w = self.st["dots"].shape
        m = np.zeros((h, w), np.float32)
        b = self.edit_boxes()
        for eid in ("intro_logo", "intro_title"):
            cx, cy, bw, bh = b[eid]["box"]
            pad = 40
            m[max(0, int((cy - bh / 2 - pad) * scale)):int((cy + bh / 2 + pad) * scale),
              max(0, int((cx - bw / 2 - pad) * scale)):int((cx + bw / 2 + pad) * scale)] = 1
        m = cv2.GaussianBlur(m, (0, 0), max(1.0, 50 * scale))
        self.knock = (1 - LL_KNOCK * m) * ARC_GAIN

    @property
    def frames(self):
        return LOGO_LOOP

    def lockup_op(self, n):
        return env(n, LL_IN, 24, LL_OUT, LL_OUT_D)[0]

    def render(self, n):
        st, sc = self.st, self.scale
        f = self.base.copy()
        dots = st["dots"] * LL_MAP
        gl = loop_gold_layer(st, n, sc)
        # behind the lockup only while it is there, so the loop's ends match
        op = self.lockup_op(n)
        gl *= self.knock if op >= 1 else ARC_GAIN + op * (self.knock - ARC_GAIN)
        lift = st["lift"]
        for c in range(3):
            ch = f[..., c]
            ch += dots * (SAGE[c] * lift - ch)
            ch += gl * (GOLD[c] * lift)
        del dots, gl
        # the lockup (moved / sized like the reel's intro in edit mode); it leaves by fading, no drift
        op, dy = env(n, LL_IN, 24, LL_OUT, LL_OUT_D, rise=RISE)
        dy = max(dy, 0.0)
        x, y = self.place("intro_logo", W / 2, INTRO_Y["logo"], W / 2, INTRO_Y["logo"])
        self.put(f, self.ibw, x, y, 1.0, op, dy)
        ex, ey, k = layout.get(self.lay, "intro_title")
        for i, (spr, dx, ddy) in enumerate(self.text["intro_title"]):
            op, oy = env(n, LL_IN + 8 + 5 * i, 22, LL_OUT, LL_OUT_D)
            self.put(f, spr, W / 2 + ex + dx * k, INTRO_Y["title"] + ey + ddy * k, 1.0, op, max(oy, 0.0))
        f *= 255
        f += st["noise"]
        np.clip(f, 0, 255, out=f)
        return f.astype(np.uint8)


def make_scene(manifest, scale, mode):
    if mode == "reel":
        return Scene(manifest, scale)
    if mode == "logo":
        return LogoLoopScene(manifest, scale)
    return LoopScene(manifest, scale)


def still(n, scale=0.5, manifest=None, mode="reel"):
    scene = make_scene(manifest or load_manifest(), scale, mode)
    return scene.render(max(0, min(n, scene.frames - 1)))


# ---------------------------------------------------------------- render job

class RenderJob(engine.RenderJob):
    OUT = OUT_DIR
    PROJECT = "forum"
    TITLE = "IBW 2026 Institutional Forum"
    NAMES = {"reel": "IBW_2026_Institutional_Forum_Screensaver", "background": "IBW_2026_Institutional_Forum_Background",
             "logo": "IBW_2026_Institutional_Forum_Logo_Loop"}
    SIZE = (W, H)
    OUT_SCALE = OUT_SCALE

    def manifest(self):
        return load_manifest()

    def scene(self):
        return make_scene(self.manifest(), self.scale, self.mode)


# ---------------------------------------------------------------- dashboard hooks

class Project:
    key, title = "forum", "Institutional Forum"
    logo_dir, out_dir = LOGO_DIR, OUT_DIR
    labels = TIER_LABEL
    modes = ["reel", "background", "logo"]
    edit_modes = ["reel"]
    size = (OUT_W, OUT_H)
    hint = ("Drop logos (PNG, SVG, JPG or WebP) into any column. They all show together on one "
            "\u201cThe 2026 Partners\u201d page (no tier names), in column order, four per row. <b>White</b> shows a "
            "logo in the site's cream white, <b>Original</b> keeps its colours.")

    def load(self):
        return load_manifest()

    def save(self, m):
        save_manifest(m)

    def max(self, tier):
        return MAX[tier]

    def info(self, m, mode="reel"):
        options = [{"id": "pattern", "label": "Pattern", "on": bool(m.get("pattern"))}]
        ready = os.path.exists(os.path.join(ASSETS, "forum.json"))
        if mode == "logo":
            info = engine.loop_info(mode, LOGO_LOOP, options, ready, m.get("pattern"))
            info["marks"] = {"start": 0, "logo": 200, "seam": LOGO_LOOP - 1}
            info["note"] = (f"Logo loop: {LOGO_LOOP / FPS:.0f} s ({LOGO_LOOP} frames). The forum lockup holds over the "
                            "map while gold lines keep coming in to Mumbai; it rises in at the start and fades out "
                            "at the end, so the loop is seamless. Moving / resizing the IBW logo or title in the "
                            "Screensaver's edit mode moves them here too." + (engine.PATTERN_NOTE if m.get("pattern") else ""))
            return info
        if mode != "reel":
            return engine.loop_info(mode, LOOP, options, ready, m.get("pattern"))
        tl = timeline(m)
        marks = tl["marks"]
        return {"marks": marks, "tierFrames": {t: marks.get("partners") for t in TIER_ORDER},
                "frames": tl["frames"],
                "note": f"The reel runs {tl['frames'] / FPS:.2f} s ({tl['frames']} frames). Every logo shows on one "
                        f"page under \"The 2026 Partners\", in column order (no tier names)."
                        + (engine.PATTERN_NOTE if m.get("pattern") else ""),
                "options": options, "ready": ready}

    def set_option(self, key, on):
        if key != "pattern":
            raise ValueError("unknown option")
        m = load_manifest()
        m["pattern"] = bool(on)
        save_manifest(m)

    def still(self, n, scale, mode="reel"):
        return still(n, scale * OUT_SCALE, mode=mode)

    def job(self, preview, formats, mode="reel"):
        return RenderJob(preview=preview, formats=formats, mode=mode)

    # ---------------------------------------------------------- edit mode (the reel)
    def layout_info(self, m, mode="reel"):
        if mode != "reel" or not os.path.exists(os.path.join(ASSETS, "forum.json")):
            return {"editable": False}
        tl = timeline(m)
        pages = {p["kind"]: p for p in tl["pages"]}
        boxes = make_scene(m, 0.1, "reel").edit_boxes()
        els = [{"id": eid, "label": label, "frame": tl["marks"][page],
                "range": [pages[page]["start"], pages[page]["out"] or tl["frames"]], **boxes[eid]}
               for eid, label, page in ELEMENTS if eid in boxes and page in pages]
        text = [{"id": g, "label": TEXT_LABEL[g], "value": v["markup"], "default": v["default"],
                 "italic": TEXT_EDIT_KIND.get(g) == "words"}
                for g, v in meta().get("text_edit", {}).items()]
        return {"editable": True, "design": [W, H], "unit": OUT_SCALE, "elements": els, "text": text}

    def set_layout(self, eid, dx=None, dy=None, k=None):
        if eid not in {e[0] for e in ELEMENTS}:
            raise ValueError("unknown element")
        layout.set_element(LOGO_DIR, eid, dx, dy, k)

    def reset_layout(self, eid=None):
        layout.reset(LOGO_DIR, eid)

    def set_text(self, values):
        defaults = {g: v["default"] for g, v in meta().get("text_edit", {}).items()}
        try:
            layout.apply_text(LOGO_DIR, values, defaults, os.path.join(ROOT, "prep", "forum_assets.py"))
        finally:
            reload_meta()


PROJECT = Project()
