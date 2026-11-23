"""IBW Future Asset Forum stage: background loop and screensaver in the forum website's look
(indiablockchainweek.com/future-asset-forum): near-black void, crimson blooms and red nebula, the
molten planet with its white-hot eclipse rim, drifting embers and stars. Drawn from scratch at the
wall's resolution, so it stays sharp; every motion repeats a whole number of times per 20 s, so the
loop is seamless.

The screensaver is animated (20 s, one background cycle, seamless): the IBW 2026 Conference logo builds
in big as in the IBW Main Day screensaver (prep/faf_intro.py), holds, then shrinks up into its place as
"Future *Asset* Forum" rises in under it word by word; it holds, and hands over to the credits, Hosted by
Hashed Emergent x Strategic partner Ryllo. Its type (prep/faf_assets.py) is set in the site's fonts.
"""
import json
import os
import threading

import cv2
import numpy as np

import engine
import layout
from forum import blit, ease_in, ease_out

ROOT = engine.ROOT
ASSETS = os.path.join(ROOT, "assets", "faf")
LOGO_DIR = os.path.join(ROOT, "logos_faf")          # settings only, for now (no sponsor reel)
MANIFEST = os.path.join(LOGO_DIR, "manifest.json")
OUT_DIR = os.path.join(engine.OUT_DIR, "Future Asset Forum")
FPS = engine.FPS
W, H = 4608, 1536           # the main stage wall (the forum runs on the Main Stage, 2 Nov)
LOOP = 500                  # the background loop (20 s)
RISE, DRIFT = 46, 26        # px: pieces rise in from below and drift up as they leave
TYPE_SCALE = 0.8            # the screensaver's type and logos, about the screen centre (-20%, user 10-30)

# Screensaver timeline (frames): (piece, in, duration). Each page leaves together at its `out`.
# Page 1 opens with the IBW 2026 Conference logo building in big in the middle, as in the IBW Main Day
# screensaver (its plate frames 129-147 land on INTRO_AT + 0..18), holding, then shrinking up into its
# place above the title (SHRINK: start, duration) as the title's words rise in under it.
INTRO_AT, LOGO_C = 4, (W / 2, H / 2)        # the logo builds and holds here, at the IBW screensaver's size
SHRINK = (44, 28)                           # built by 22: it holds big for under a second
# Everything is quick (user 10-30: on screen just long enough to read, loop under 12 s): once a page is
# all in, it holds HOLD frames
HOLD = 50
PAGE1 = [("w1", 58, 24), ("w2", 63, 24), ("w3", 68, 24)]
PAGE1_OUT = 92 + HOLD                       # the last word settles at 92
P2 = PAGE1_OUT + 22                         # page 1 has left
PAGE2 = [("lbl1", P2, 18), ("logo1", P2 + 6, 24), ("x", P2 + 14, 18), ("lbl2", P2 + 18, 18), ("logo2", P2 + 24, 24)]
PAGE2_OUT = P2 + 48 + HOLD                  # the last logo settles at P2 + 48
OUT_D = 16
# the screensaver loop: page 2 gone (+24), then a moment of background before the logo builds again
SS_LOOP = PAGE2_OUT + 30
# The logo loop (user 10-31): page 1 only, held: the logo builds, shrinks into the lockup over the title,
# which holds until LOGO_OUT and leaves; then a moment of background, over the 20 s band loop
LOGO_OUT = 440

# The dashboard's edit mode (screensaver): what can be moved / resized (id, label, preview frame, frames
# on screen). The edits (logos_faf/layout.json) are in output px, sizes about each element's centre.
SHRUNK = SHRINK[0] + SHRINK[1] // 2
ELEMENTS = [("logo_big", "Logo (big, at the start)", 30, (0, SHRUNK)),
            ("logo", "Logo (above the title)", PAGE1_OUT - 20, (SHRUNK, PAGE1_OUT + OUT_D)),
            ("title", "Title", PAGE1_OUT - 20, (55, PAGE1_OUT + OUT_D)),
            ("credit_1", "Hosted by", PAGE2_OUT - 20, (P2 - 2, PAGE2_OUT + OUT_D)),
            ("credit_x", "\u00d7", PAGE2_OUT - 20, (P2 - 2, PAGE2_OUT + OUT_D)),
            ("credit_2", "Strategic partner", PAGE2_OUT - 20, (P2 - 2, PAGE2_OUT + OUT_D))]
TEXT_LABEL = {"title": "Title", "lbl1": "Hosted by label", "lbl2": "Strategic partner label"}


def piece_groups(meta):
    """The pieces each editable element moves (the title is one piece per word)."""
    words = sorted((k for k in meta if k[0] == "w" and k[1:].isdigit()), key=lambda k: int(k[1:]))
    return {"title": words, "credit_1": ["lbl1", "logo1"], "credit_x": ["x"], "credit_2": ["lbl2", "logo2"]}


def group_box(meta, keys):
    """The pieces' box in design px (before TYPE_SCALE): centre x, y, width, height."""
    b = [meta[k]["box"] for k in keys]
    x0, y0 = min(v[0] for v in b), min(v[1] for v in b)
    x1, y1 = max(v[0] + v[2] for v in b), max(v[1] + v[3] for v in b)
    return (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0


def logo_slot(meta, lay, intro_h):
    """The logo's place in the title lockup (output px) and its scale there."""
    x, y, bw, bh = meta["mark"]["box"]
    bx, by, bk = layout.get(lay, "logo")
    s1 = bh * TYPE_SCALE / intro_h * bk
    return W / 2 + (x + bw / 2 - W / 2) * TYPE_SCALE + bx, H / 2 + (y + bh / 2 - H / 2) * TYPE_SCALE + by, s1


def edit_boxes():
    """Each element's box as it now sits (output px: centre x, y, width, height) and its edit."""
    with open(os.path.join(ASSETS, "anim.json")) as f:
        meta = json.load(f)
    with open(os.path.join(ASSETS, "intro.json")) as f:
        ih, iw = (lambda m: (m["h"], m["w"]))(json.load(f))
    lay = layout.load(LOGO_DIR)
    out = {}

    def rec(eid, cx, cy, w, h):
        dx, dy, k = layout.get(lay, eid)
        out[eid] = {"box": [cx, cy, w, h], "dx": dx, "dy": dy, "k": k}

    dx, dy, k = layout.get(lay, "logo_big")
    rec("logo_big", LOGO_C[0] + dx, LOGO_C[1] + dy, iw * k, ih * k)
    x1, y1, s1 = logo_slot(meta, lay, ih)
    rec("logo", x1, y1, iw * s1, ih * s1)
    for g, keys in piece_groups(meta).items():
        gx, gy, gw, gh = group_box(meta, keys)
        dx, dy, k = layout.get(lay, g)
        rec(g, W / 2 + (gx - W / 2) * TYPE_SCALE + dx, H / 2 + (gy - H / 2) * TYPE_SCALE + dy,
            gw * TYPE_SCALE * k, gh * TYPE_SCALE * k)
    return out


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


# site palette (.faf-root)
VOID, CRIMSON, CRIMSON_DK = rgb("#050304"), rgb("#e32940"), rgb("#9e1024")
EMBER, BONE = rgb("#ff6274"), rgb("#f2ecea")

# The planet: a horizon along the bottom edge. Its centre is far below the screen; CAP px of it show.
PLANET_R = 2600
PLANET_CAP = {"background": 470, "screensaver": 250, "logo": 250}   # the screensaver's type needs the room
PLANET_GAIN = 0.5            # lava brightness: dark, so it never competes with what plays over it
# The surface texture repeats K times around the globe and each layer turns by one repeat per loop
# (seamless); the two layers turn at slightly different speeds, so the lava slowly shifts as it moves
PLANET_K = (24, 20)
AXIS = np.array([0, 0.292, 0.956], np.float32)   # spin axis tipped towards us: the surface slides along the horizon
GLOW_H = 300                 # px of glow above the rim
NEBULA_DRIFT = 45            # px: each nebula layer circles this far over a loop

# The red bands (the default look, like the IBW Main Day background in the forum's red): light flows
# along the top and bottom edges into a black centre where faint stars twinkle. It runs clockwise
# around the screen (right along the top, back left along the bottom) as a sum of waves around that
# circuit, each turning a whole number of times per LOOP, so the loop is seamless.
# (waves around the circuit, turns per loop (- runs back), amplitude, phase)
# ~1.5x livelier than first set (user 10-30): the broad drift keeps its pace, the ripples on it run faster
BAND_WAVES = [(2, 1, 1.0, 0.3), (3, 2, 0.8, 2.1), (5, 3, 0.5, 4.0), (7, -2, 0.3, 1.2), (11, 3, 0.22, 5.5)]
BAND_L = (70, 165)           # px: how far the light reaches in from the edge, dim to bright
BAND_FLOOR = 0.3             # the band never goes fully dark: it runs along the whole edge, like IBW's
BAND_GAIN = 0.56             # peak brightness: it stays behind what plays over it
# brightness ramp: wine -> deep crimson -> crimson -> ember at the brightest
BAND_X = np.array([0.0, 0.45, 0.8, 1.0], np.float32)
BAND_C = np.array([[0.16, 0.012, 0.03], [0.62, 0.06, 0.12], [0.89, 0.16, 0.25], [1.0, 0.38, 0.45]], np.float32)


def load_manifest():
    m = engine.load_manifest(MANIFEST)
    m.setdefault("bands", True)
    m.setdefault("planet", True)
    return m


def save_manifest(m):
    engine.save_manifest(m, MANIFEST)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def fbm(rng, w, h, base, octaves=5, gain=0.55):
    """Fractal value noise in 0..1 (cubic-upsampled random grids)."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    cell = base
    for _ in range(octaves):
        gw, gh = max(2, int(w / cell) + 3), max(2, int(h / cell) + 3)
        g = rng.random((gh, gw), np.float32)
        up = cv2.resize(g, (int(gw * cell), int(gh * cell)), interpolation=cv2.INTER_CUBIC)
        out += amp * up[:h, :w]
        tot += amp
        amp *= gain
        cell /= 2
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


# ---------------------------------------------------------------- static layers (per scale)

_static = {}
_lock = threading.Lock()


def static_layers(scale):
    with _lock:
        if scale not in _static:
            _static[scale] = build_static(scale)
        return _static[scale]


def build_static(scale):
    rng = np.random.default_rng(26)
    w, h = round(W * scale), round(H * scale)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    vig = np.clip(1 - 0.30 * nx ** 2 - 0.30 * ny ** 2, 0, 1)

    # base: the void, with the site's crimson bloom (radial, centred high) and a low ember glow
    base = np.empty((h, w, 3), np.float32)
    base[:] = VOID
    bloom = np.exp(-((nx / 0.70) ** 2 + ((ny + 0.40) / 0.75) ** 2) * 1.7)
    base += (bloom * 0.11)[..., None] * CRIMSON + (bloom ** 2 * 0.05)[..., None] * CRIMSON_DK
    low = np.exp(-((nx / 0.9) ** 2 + ((ny - 1.1) / 0.5) ** 2) * 2.0)
    base += (low * 0.035)[..., None] * CRIMSON_DK
    base *= vig[..., None]

    # nebula: two cloud layers at quarter resolution, with room to drift
    q = 4
    qw, qh = w // q + 2, h // q + 2
    m = int(np.ceil(NEBULA_DRIFT * scale / q)) + 2
    neb = []
    for i, (cell, op) in enumerate([(150, 0.36), (70, 0.17)]):
        n = fbm(rng, qw + 2 * m, qh + 2 * m, cell * scale / q * (W / 4608) * 4 / 4)
        d = smooth((n - 0.42) / 0.5) ** 1.5
        # clouds gather around the planet and thin out towards the edges, like the site's hero
        gy, gx = np.mgrid[0:qh + 2 * m, 0:qw + 2 * m].astype(np.float32)
        ex, ey = ((gx - m) / (qw - 2) - 0.5) * 2, ((gy - m) / (qh - 2) - 0.5) * 2
        d *= np.exp(-((ex / 0.85) ** 2 + (ey / 1.3) ** 2) * 1.1) * op
        neb.append((d.astype(np.float32), m, i * 2.1))

    # stars and drifting embers
    stars = []
    for _ in range(int(700 * scale ** 0.5)):
        stars.append((rng.random() * w, rng.random() * h, rng.uniform(0.5, 1.3) * max(scale, 0.35),
                      rng.uniform(0.12, 0.5), rng.integers(1, 5), rng.random() * 2 * np.pi))
    embers = []
    for _ in range(int(70 * scale ** 0.5)):       # a few slow embers: this plays behind other video
        P = 500
        v = np.array([rng.uniform(-0.1, 0.3), rng.uniform(-0.35, -0.08)], np.float32) * scale
        embers.append((rng.random() * w, rng.random() * h * 0.8, v, P, rng.random(),
                       rng.uniform(0.8, 2.2) * max(scale, 0.35), rng.uniform(0.15, 0.5)))
    return {"base": base, "vig": vig, "neb": neb, "q": q, "stars": stars, "embers": embers,
            "noise": (rng.random((h, w, 1), np.float32) + rng.random((h, w, 1), np.float32) - 1) * 0.75 + 0.5}


_bands = {}


def band_layers(scale):
    with _lock:
        if scale not in _bands:
            _bands[scale] = build_bands(scale)
        return _bands[scale]


def build_bands(scale):
    rng = np.random.default_rng(2611)
    w, h = round(W * scale), round(H * scale)
    x = (np.arange(w, dtype=np.float32) + 0.5) / w
    # position around the circuit (0..1): the top runs left to right, the bottom right to left
    u = np.concatenate([x * 0.5, 0.5 + (1 - x) * 0.5])
    # light level is mapped through the range the waves actually reach over the loop
    samples = np.concatenate([band_field(u, t) for t in np.linspace(0, LOOP, 50, endpoint=False)])
    lo, hi = np.percentile(samples, [1, 99.5])
    # stars: small and faint, in the black middle, each twinkling a whole number of times per loop
    stars = []
    for _ in range(int(420 * scale ** 0.5)):
        y = rng.uniform(0.12, 0.88) * h
        mid = smooth(min(y / h - 0.12, 0.88 - y / h) / 0.14)    # fade out towards the bands
        stars.append((rng.random() * w, y, rng.uniform(0.6, 1.4) * max(scale, 0.35),
                      rng.uniform(0.14, 0.42) * mid, rng.integers(1, 5), rng.random() * 2 * np.pi,
                      rng.random() < 0.4))                          # sharp: dim most of the time, then a glint
    rows = np.arange(h // 2, dtype=np.float32) / scale              # design px in from the edge
    return {"u": u, "lo": lo, "hi": hi, "rows": rows, "w": w, "h": h, "stars": stars,
            "noise": (rng.random((h, w, 1), np.float32) + rng.random((h, w, 1), np.float32) - 1) * 0.75 + 0.5}


def band_field(u, n, period=LOOP):
    th = 2 * np.pi * (n % period) / period
    return sum(a * np.cos(2 * np.pi * k * u - m * th + ph) for k, m, a, ph in BAND_WAVES)


def render_bands(bl, n, period=LOOP):
    """The red bands and twinkling stars at frame n of a `period`-frame loop, float RGB 0..1."""
    w, h = bl["w"], bl["h"]
    lvl = np.clip((band_field(bl["u"], n, period) - bl["lo"]) / (bl["hi"] - bl["lo"]), 0, 1).astype(np.float32)
    lvl = BAND_FLOOR + (1 - BAND_FLOOR) * lvl * lvl * (3 - 2 * lvl)
    col = np.stack([np.interp(lvl, BAND_X, BAND_C[:, c]) for c in range(3)], -1).astype(np.float32) * BAND_GAIN
    reach = BAND_L[0] + (BAND_L[1] - BAND_L[0]) * lvl                # bright light reaches further in
    # a soft wide haze along with it, smoothed across, tinting the dark towards the middle
    k = max(3, int(w / 12) | 1)
    haze = cv2.GaussianBlur(col.reshape(2, w, 3), (k, 1), 0).reshape(2 * w, 3) * 0.16
    r = bl["rows"][:, None]
    f = np.empty((h, w, 3), np.float32)
    f[:] = VOID
    half = h // 2
    for i, (sl, flip) in enumerate([(slice(0, half), False), (slice(h - half, h), True)]):
        cs = slice(i * w, (i + 1) * w)
        fall = np.exp(-(r / reach[None, cs]) ** 1.6)[..., None]
        glow = np.exp(-r / 420)[..., None]
        band = fall * col[None, cs] + glow * haze[None, cs]
        f[sl] += band[::-1] if flip else band

    # stars (additive)
    th = 2 * np.pi * (n % period) / period
    dots = np.zeros((h, w), np.uint8)
    for x, y, rad, b, kk, ph, sharp in bl["stars"]:
        s = 0.5 + 0.5 * np.sin(kk * th + ph)
        v = b * (0.12 + 0.88 * s ** 4 if sharp else 0.35 + 0.65 * s)
        cv2.circle(dots, (int(x * 16), int(y * 16)), max(1, int(rad * 16)), int(255 * v), -1, cv2.LINE_AA, 4)
    dl = dots.astype(np.float32) / 255
    for c in range(3):
        f[..., c] += dl * BONE[c]
    return f


def fbm_periodic(rng, T, beta=2.6):
    """Noise that tiles in both directions (spectral synthesis), 0..1."""
    f = np.fft.fftfreq(T) * T
    r = np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)
    r[0, 0] = 1
    amp = r ** (-beta / 2)
    amp[0, 0] = 0
    n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((T, T))) * amp).real.astype(np.float32)
    return (n - n.min()) / (n.max() - n.min() + 1e-6)


_planets = {}


def planet_layers(scale, cap):
    with _lock:
        if (scale, cap) not in _planets:
            _planets[(scale, cap)] = build_planet(scale, cap)
        return _planets[(scale, cap)]


def build_planet(scale, cap):
    rng = np.random.default_rng(2026)
    w, h = round(W * scale), round(H * scale)
    R = PLANET_R * scale
    cx, cy = w / 2, (H - cap + PLANET_R) * scale
    y0 = max(0, int((H - cap - GLOW_H) * scale))
    yy, xx = np.mgrid[y0:h, 0:w].astype(np.float32)
    dx, dy = (xx + 0.5 - cx) / R, (yy + 0.5 - cy) / R
    d = np.sqrt(dx * dx + dy * dy)
    inside = np.clip((1 - d) * R + 0.5, 0, 1)
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    # longitude / latitude about the tipped spin axis
    lat = np.arcsin(np.clip(dy * AXIS[1] + z * AXIS[2], -1, 1))
    lon = np.arctan2(dy * AXIS[2] - z * AXIS[1], dx)
    # molten surface: two tiling, domain-warped noise textures
    T = 1024
    gy, gx = np.mgrid[0:T, 0:T].astype(np.float32)
    tex = []
    for _ in PLANET_K:
        wx, wy = fbm_periodic(rng, T, 3.0) - 0.5, fbm_periodic(rng, T, 3.0) - 0.5
        f = cv2.remap(fbm_periodic(rng, T), gx + wx * 160, gy + wy * 160, cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_WRAP)
        tex.append((f - f.min()) / (f.max() - f.min() + 1e-6))
    uv = [((lon * k / (2 * np.pi) * T).astype(np.float32), (lat * k / (2 * np.pi) * T).astype(np.float32))
          for k in PLANET_K]
    up = np.clip(-dy / np.clip(d, 1e-4, None), 0, 1)       # 1 on top of the horizon, less down its sides
    out = np.clip(d - 1, 0, None) * R / scale               # design px above the rim
    top = smooth((yy - y0) / (90 * scale))                  # the glow fades out before the band's top
    return {"y0": y0, "inside": inside, "tex": tex, "uv": uv, "T": T,
            "shade": (0.15 + 0.85 * z ** 0.7).astype(np.float32),
            # the eclipse rim: a thin white-hot line along the top of the horizon
            "rim": (np.exp(-(((1 - d) * R) / max(1.2, 5 * scale)) ** 2) * (d <= 1.002) * up ** 4 * 0.85
                    ).astype(np.float32),
            # its glow above: white close to the rim, crimson further up
            "halo_w": (np.exp(-out / 14) * up ** 4 * (d > 1) * top * 0.55).astype(np.float32),
            "halo_r": (np.exp(-out / 120) * up ** 3 * (d > 1) * top * 0.5).astype(np.float32)}


# lava colour ramp: cracks -> deep red -> orange -> yellow-white
LAVA_X = np.array([0.0, 0.35, 0.62, 0.82, 0.95, 1.0], np.float32)
LAVA = np.array([[0.025, 0.006, 0.006], [0.20, 0.02, 0.015], [0.62, 0.08, 0.03],
                 [0.95, 0.32, 0.07], [1.0, 0.66, 0.28], [1.0, 0.86, 0.6]], np.float32)


def planet_rgba(pl, n, period=LOOP):
    """Premultiplied planet colour, its alpha and its additive glow at frame n (band rows only)."""
    shift = np.float32((n % period) / period * pl["T"])
    a_, b_ = [cv2.remap(t, u + shift, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
              for t, (u, v) in zip(pl["tex"], pl["uv"])]
    m = 0.6 * a_ + 0.4 * b_
    veins = (1 - np.abs(2 * m - 1)) ** 3.5                      # bright interconnected seams
    heat = np.clip(0.62 * veins + 0.5 * m ** 1.3, 0, 1)
    col = np.stack([np.interp(heat, LAVA_X, LAVA[:, c]) for c in range(3)], -1).astype(np.float32)
    col *= (pl["shade"] * pl["inside"] * PLANET_GAIN)[..., None]
    rim = pl["rim"][..., None]
    col = col * (1 - rim) + np.array([1.0, 0.95, 0.9], np.float32) * rim
    glow = (pl["halo_w"][..., None] * np.array([1.0, 0.82, 0.76], np.float32)
            + pl["halo_r"][..., None] * np.array([0.95, 0.2, 0.22], np.float32) * 0.55)
    return col, pl["inside"], glow


# ---------------------------------------------------------------- the screensaver's opening logo

def smootherstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def draw_scaled(f, spr, cx, cy, s, op):
    """blit, but shrinking a premultiplied sprite by area averaging first, so it stays clean when small."""
    if s < 0.98:
        h, w = spr.shape[:2]
        nw, nh = max(1, round(w * s)), max(1, round(h * s))
        spr = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_AREA)
        s *= w / nw
    blit(f, spr, cx, cy, s, op)


class IntroLogo:
    """The IBW 2026 Conference logo's layers (prep/faf_intro.py) at its big size, premultiplied, and its
    build. t is in frames from the start of the build; the timings follow the IBW plate (frames 129-147):
    the lotus's pieces snap in clockwise from the top left while it turns upright and grows to size
    (0-14), "IBW 2026" slides in from the right, brightening (4-16), and the white tag grows out to the
    right, uncovering CONFERENCE (6.5-18)."""
    END = 19

    def __init__(self):
        with open(os.path.join(ASSETS, "intro.json")) as f:
            m = json.load(f)
        self.L = {k: engine.premul_sprite(os.path.join(ASSETS, v), 1.0) for k, v in m["layers"].items()}
        self.lab = cv2.imread(os.path.join(ASSETS, m["facets"]), cv2.IMREAD_GRAYSCALE)
        self.n_facets, self.lotus_c = m["n_facets"], tuple(m["lotus_c"])
        self.h, self.w = m["h"], m["w"]
        tg = m["tag"]
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        # each pixel's distance right of the tag's (slanted) left side: the growing edge stays parallel to it
        self.tag_x = xx - (tg["x_top"] + (yy - tg["y0"]) * (tg["x_bot"] - tg["x_top"]) / (tg["y1"] - tg["y0"]))
        self.tag_span = tg["x_right_top"] - tg["x_top"] + 60
        self.full = self.compose(self.END)

    def build(self, t):
        return self.full if t >= self.END else self.compose(t)

    @staticmethod
    def over(out, layer, op=1.0):
        out *= 1 - layer[..., 3:4] * op
        out += layer * op

    def compose(self, t):
        L = self.L
        out = np.zeros((self.h, self.w, 4), np.float32)
        # the lotus: the pieces snap in whole, as on the plate (a half-faded piece looks dull), over 4.5 frames
        k = np.arange(self.n_facets + 1, dtype=np.float32)
        ops = (t >= (k - 1) * 4.5 / max(1, self.n_facets - 1)).astype(np.float32)
        ops[0] = 0
        lotus = L["lotus"] * ops[self.lab][..., None]
        e = ease_out(t / 14)
        if e < 1:
            M = cv2.getRotationMatrix2D(self.lotus_c, -14 * (1 - e), 0.84 + 0.16 * e)
            lotus = cv2.warpAffine(lotus, M, (self.w, self.h), flags=cv2.INTER_LINEAR)
        self.over(out, lotus)
        # "IBW 2026": slides in from the right, brightening from a dim grey
        if t >= 4:
            dx = 520 * (1 - ease_out((t - 4) / 12))
            text = L["text"]
            if dx > 0.01:
                text = cv2.warpAffine(text, np.float32([[1, 0, dx], [0, 1, 0]]), (self.w, self.h),
                                      flags=cv2.INTER_LINEAR)
            self.over(out, text, 0.2 + 0.8 * float(smooth((t - 4) / 9)))
        # the tag grows out to the right from under the lotus, uncovering CONFERENCE with it
        g = ease_out((t - 6.5) / 11.5)
        if g > 0:
            mask = np.clip(g * self.tag_span - self.tag_x + 0.5, 0, 1)[..., None] if g < 1 else 1.0
            self.over(out, L["tag"] * mask)
            self.over(out, L["letters"] * mask)
        return out


_intro = None


def intro_layers():
    global _intro
    with _lock:
        if _intro is None:
            _intro = IntroLogo()
        return _intro


# ---------------------------------------------------------------- scene

def env(n, t_in, d_in, t_out, d_out=OUT_D):
    """Opacity and vertical offset (design px) of a piece that rises in and drifts out."""
    a = ease_out((n - t_in) / d_in)
    b = ease_in((n - t_out) / d_out)
    return a * (1 - b), (1 - a) * RISE - b * DRIFT


class LoopScene:
    def __init__(self, manifest, scale=1.0, mode="background"):
        self.scale, self.mode = scale, mode
        self.frames = SS_LOOP if mode == "screensaver" else LOOP
        self.page1_out = LOGO_OUT if mode == "logo" else PAGE1_OUT
        self.bands = band_layers(scale) if manifest.get("bands", True) else None
        self.st = static_layers(scale) if self.bands is None else None
        self.planet = (planet_layers(scale, PLANET_CAP[mode])
                       if self.bands is None and manifest.get("planet", True) else None)
        self.pieces = None
        if mode in ("screensaver", "logo"):
            with open(os.path.join(ASSETS, "anim.json")) as f:
                self.meta = json.load(f)
            self.lay = layout.load(LOGO_DIR)        # edit-mode moves / sizes (none: as designed)
            self.group_of, self.centre = {}, {}
            for g, keys in piece_groups(self.meta).items():
                self.centre[g] = group_box(self.meta, keys)[:2]
                self.group_of.update((k, g) for k in keys)
            self.pieces = {k: engine.premul_sprite(os.path.join(ASSETS, v["file"]),
                                                   scale * TYPE_SCALE * layout.get(self.lay, self.group_of.get(k))[2])
                           for k, v in self.meta.items() if k != "mark"}    # the logo is drawn by logo_layer
            # the title's words rise in 5 frames apart (closer if the title has more than three words)
            words = piece_groups(self.meta)["title"]
            nw = len(words)
            self.page1 = [(k, 58 + (round(10 * i / (nw - 1)) if nw > 1 else 5), 24) for i, k in enumerate(words)]
            self.intro = intro_layers()

    def logo_layer(self, f, n):
        """The IBW 2026 Conference logo: builds in big, holds, shrinks up into the title's lockup, leaves."""
        t = n - INTRO_AT
        if t < 0 or n > self.page1_out + 2 * len(self.page1) + OUT_D + 1:
            return
        it = self.intro
        x1, y1, s1 = logo_slot(self.meta, self.lay, it.h)  # its place in the lockup
        lx, ly, s0 = layout.get(self.lay, "logo_big")      # where / how big it builds (edit mode)
        x0, y0 = LOGO_C[0] + lx, LOGO_C[1] + ly
        e = smootherstep((n - SHRINK[0]) / SHRINK[1])
        s = s0 * (s1 / s0) ** e                            # an even shrink (geometric)
        # moves in step with the shrink, like a zoom
        u = (s0 - s) / (s0 - s1) if abs(s0 - s1) > 1e-6 else e
        cx, cy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        op, dy = env(n, -100, 1, self.page1_out + 2 * len(self.page1))   # leaves last, with the title
        draw_scaled(f, it.build(t), cx * self.scale, (cy + dy * TYPE_SCALE) * self.scale, s * self.scale, op)

    def type_layer(self, f, n):
        self.logo_layer(f, n)
        # design px -> output px, shrunk about the screen centre
        px = lambda x: (W / 2 + (x - W / 2) * TYPE_SCALE) * self.scale
        py = lambda y: (H / 2 + (y - H / 2) * TYPE_SCALE) * self.scale
        pages = [(self.page1, self.page1_out)] + ([(PAGE2, PAGE2_OUT)] if self.mode == "screensaver" else [])
        for page, out in pages:
            if n < page[0][1] - 1 or n > out + OUT_D + 1:
                continue
            for i, (k, t, d) in enumerate(page):
                # leave in reverse order, a frame or two apart
                op, dy = env(n, t, d, out + 2 * (len(page) - 1 - i))
                if op > 0.002:
                    m = self.meta[k]
                    # its element's edit: sized about the element's centre, moved (output px)
                    g = self.group_of[k]
                    ex, ey, ek = layout.get(self.lay, g)
                    gx, gy = self.centre[g]
                    x = m["cx"] + (m["cx"] - gx) * (ek - 1) + ex / TYPE_SCALE
                    y = m["cy"] + (m["cy"] - gy) * (ek - 1) + ey / TYPE_SCALE
                    blit(f, self.pieces[k], px(x), py(y + dy), 1.0, op)

    def render(self, n):
        if self.bands is not None:
            f = render_bands(self.bands, n, self.frames)
            if self.pieces is not None:
                self.type_layer(f, n % self.frames)
            f *= 255
            f += self.bands["noise"]
            np.clip(f, 0, 255, out=f)
            return f.astype(np.uint8)
        st, sc = self.st, self.scale
        h, w = st["base"].shape[:2]
        th = 2 * np.pi * (n % self.frames) / self.frames    # every motion repeats once per loop
        f = st["base"].copy()

        # nebula: each layer circles slowly, at its own phase
        q = st["q"]
        for d, m, ph in st["neb"]:
            ox = m + NEBULA_DRIFT * sc / q * np.sin(th + ph)
            oy = m + NEBULA_DRIFT * sc / q * 0.6 * np.cos(th + ph)
            M = np.float32([[1, 0, -ox], [0, 1, -oy]])
            lay = cv2.warpAffine(d, M, (w // q + 2, h // q + 2), flags=cv2.INTER_LINEAR)
            lay = cv2.resize(lay, (w + 2 * q, h + 2 * q), interpolation=cv2.INTER_CUBIC)[q:q + h, q:q + w]
            for c in range(3):
                f[..., c] += lay * (CRIMSON_DK[c] * 0.8 + CRIMSON[c] * 0.35 * lay)

        # stars and embers (additive)
        sh = 4
        dots = np.zeros((h, w), np.uint8)
        for x, y, r, b, k, ph in st["stars"]:
            v = b * (0.65 + 0.35 * np.sin(k * th + ph))
            cv2.circle(dots, (int(x * 16), int(y * 16)), max(1, int(r * 16)), int(255 * v), -1, cv2.LINE_AA, sh)
        sparks = np.zeros((h, w), np.uint8)
        for x, y, v, P, ph, r, b in st["embers"]:
            a = (n / self.frames + ph) % 1
            px, py = x + v[0] * (a - 0.5) * P, y + v[1] * (a - 0.5) * P
            cv2.circle(sparks, (int(px * 16), int(py * 16)), max(1, int(r * 16)),
                       int(255 * b * np.sin(np.pi * a) ** 2), -1, cv2.LINE_AA, sh)
        dl = dots.astype(np.float32) / 255
        sp = sparks.astype(np.float32) / 255
        sp += cv2.GaussianBlur(sp, (0, 0), max(1.0, 3 * sc)) * 1.5
        for c in range(3):
            f[..., c] += dl * BONE[c] * 0.8 + sp * EMBER[c]
        del dots, sparks, dl, sp

        # the planet
        if self.planet is not None:
            col, a, glow = planet_rgba(self.planet, n, self.frames)
            reg = f[self.planet["y0"]:]
            reg *= 1 - a[..., None]
            reg += col + glow

        if self.pieces is not None:
            self.type_layer(f, n % self.frames)
        f *= 255
        f += st["noise"]
        np.clip(f, 0, 255, out=f)
        return f.astype(np.uint8)


def make_scene(manifest, scale, mode):
    return LoopScene(manifest, scale, mode)


# ---------------------------------------------------------------- render job / dashboard hooks

class RenderJob(engine.RenderJob):
    OUT = OUT_DIR
    PROJECT = "faf"
    TITLE = "IBW 2026 Future Asset Forum"
    NAMES = {"background": "IBW_2026_Future_Asset_Forum_Background",
             "screensaver": "IBW_2026_Future_Asset_Forum_Screensaver",
             "logo": "IBW_2026_Future_Asset_Forum_Logo_Loop"}
    SIZE = (W, H)

    def manifest(self):
        return load_manifest()

    def scene(self):
        return make_scene(self.manifest(), self.scale, self.mode)


class Project:
    key, title = "faf", "Future Asset Forum"
    logo_dir, out_dir = LOGO_DIR, OUT_DIR
    labels = engine.TIER_LABEL
    modes = ["screensaver", "background", "logo"]
    edit_modes = ["screensaver"]
    size = (W, H)
    hint = ""

    def load(self):
        return load_manifest()

    def save(self, m):
        save_manifest(m)

    def max(self, tier):
        return 0

    def info(self, m, mode="background"):
        options = [{"id": "bands", "label": "Red bands", "on": bool(m.get("bands", True))}]
        if not m.get("bands", True):     # the planet look
            options.append({"id": "planet", "label": "Planet", "on": bool(m.get("planet", True))})
        ready = os.path.exists(os.path.join(ASSETS, "anim.json"))
        mode = mode if mode in self.modes else "background"
        info = engine.loop_info(mode, SS_LOOP if mode == "screensaver" else LOOP, options, ready)
        if mode == "logo":
            info["marks"] = {"start": 0, "logo": 30, "title": 200, "seam": LOOP - 1}
            info["note"] = (f"Logo loop: {LOOP / FPS:.0f} s ({LOOP} frames). The IBW 2026 Conference logo builds, "
                            "shrinks into its place over “Future Asset Forum”, holds, and leaves; the "
                            "background loops with it, so the loop is seamless. Moves / sizes / text from the "
                            "Screensaver's edit mode apply here too.")
        if mode == "screensaver":   # preview buttons on each page
            info["marks"] = {"logo": 30, "title": PAGE1_OUT - 20, "credits": PAGE2_OUT - 20, "seam": SS_LOOP - 1}
        return info

    def set_option(self, key, on):
        if key not in ("bands", "planet"):
            raise ValueError("unknown option")
        m = load_manifest()
        m[key] = bool(on)
        save_manifest(m)

    def still(self, n, scale, mode="background"):
        scene = make_scene(load_manifest(), scale, mode)
        return scene.render(max(0, min(n, scene.frames - 1)))

    def job(self, preview, formats, mode="background"):
        return RenderJob(preview=preview, formats=formats, mode=mode)

    # ---------------------------------------------------------- edit mode (the screensaver)
    def layout_info(self, m, mode="background"):
        if mode != "screensaver" or not os.path.exists(os.path.join(ASSETS, "anim.json")):
            return {"editable": False}
        boxes = edit_boxes()
        els = [{"id": eid, "label": label, "frame": frame, "range": list(rng), **boxes[eid]}
               for eid, label, frame, rng in ELEMENTS if eid in boxes]
        try:
            with open(os.path.join(ASSETS, "text.json"), encoding="utf-8") as f:
                rec = json.load(f)
        except (OSError, ValueError):
            rec = {}
        text = [{"id": k, "label": TEXT_LABEL.get(k, k), "value": v["markup"], "default": v["default"],
                 "italic": k == "title"} for k, v in rec.items()]
        return {"editable": True, "design": [W, H], "unit": 1.0, "elements": els, "text": text}

    def set_layout(self, eid, dx=None, dy=None, k=None):
        if eid not in {e[0] for e in ELEMENTS}:
            raise ValueError("unknown element")
        layout.set_element(LOGO_DIR, eid, dx, dy, k)

    def reset_layout(self, eid=None):
        layout.reset(LOGO_DIR, eid)

    def set_text(self, values):
        with open(os.path.join(ASSETS, "text.json"), encoding="utf-8") as f:
            defaults = {k: v["default"] for k, v in json.load(f).items()}
        layout.apply_text(LOGO_DIR, values, defaults, os.path.join(ROOT, "prep", "faf_assets.py"))


PROJECT = Project()
