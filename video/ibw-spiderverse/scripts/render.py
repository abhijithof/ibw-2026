"""IBW 2026 x Spider-Verse: main compositor.

python render.py                 full render -> work/out/%05d.png, then encode
python render.py 300 420 [step]  render a range of OUTPUT frames (for checks)

Timeline: PRE output frames of portal ignition hold source frame 1, then the 1549 source
frames, then POST frames frozen on the last frame for the end card. All element timings
below are in SOURCE frame numbers (1-based); the audio is delayed by PRE frames to match.
"""
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

import cards
import gfx
import look
import portal
from gfx import CYAN, INK, MAGENTA, PAPER, YELLOW, BNB, Card, over, twos

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
OUTDIR = WORK / "out"
OUTDIR.mkdir(exist_ok=True)
W, H = 1920, 1080
NSRC = 1549
PRE = 14
POST = 72
NOUT = PRE + NSRC + POST

STAB = np.load(WORK / "stab.npz")["O"]
UP2PLATE = np.diag([0.5, 0.5, 1.0])


def src_of(i):
    return int(np.clip(i - PRE + 1, 1, NSRC))


_tracks = {}


def track(name):
    if name not in _tracks:
        d = np.load(WORK / "tracks" / f"{name}.npz")
        _tracks[name] = {int(f): h for f, h in zip(d["frames"], d["H"])}
    return _tracks[name]


def M_at(name, n):
    """anchor-plate -> output pixels for source frame n (clamped to the track range)."""
    T = track(name)
    k = min(max(n, min(T)), max(T))
    return STAB[k - 1] @ T[k]


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_in(x):
    x = min(max(x, 0.0), 1.0)
    return x ** 3


def back_out(x):
    x = min(max(x, 0.0), 1.0)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------------------------------------------------------------- tracked cards

class Placed:
    def __init__(self, name, builder, track_name, quad, start, end, glow=0.22, occlude=True, blur=True):
        self.name = name
        self.builder = builder
        self.track = track_name
        self.quad = np.float32(quad)
        self.start, self.end = start, end
        self.glow = glow
        self.occlude = occlude
        self.blur = blur
        self._card = None

    @property
    def card(self):
        if self._card is None:
            self._card = self.builder()
        return self._card

    def active(self, n):
        return self.start <= n <= self.end

    def image(self, n, i):
        t = n - self.start if n < NSRC else (i - PRE + 1) - self.start
        life = self.end - self.start + 1
        c = self.card
        return c.render(t, life) if isinstance(c, Card) else c(t, life)

    def size(self):
        c = self.card
        return (c.w, c.h) if isinstance(c, Card) else (c.w, c.h)


def warp_card(img, quad_anchor, Ms, size):
    """Warp a premultiplied card onto the output; Ms = list of anchor->output matrices
    (sub-frame samples for motion blur). Pre-shrinks the card to ~screen scale."""
    ch, cw = img.shape[:2]
    rect = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]])
    C = cv2.getPerspectiveTransform(rect, quad_anchor)
    pts = cv2.perspectiveTransform(rect.reshape(-1, 1, 2), Ms[0] @ C).reshape(-1, 2)
    scr = max(np.linalg.norm(pts[1] - pts[0]), np.linalg.norm(pts[2] - pts[3])) / cw
    if scr < 0.8:
        f = max(scr * 1.4, 0.05)
        img = cv2.resize(img, (max(2, int(cw * f)), max(2, int(ch * f))), interpolation=cv2.INTER_AREA)
        rect2 = np.float32([[0, 0], [img.shape[1], 0], [img.shape[1], img.shape[0]], [0, img.shape[0]]])
        C = cv2.getPerspectiveTransform(rect2, quad_anchor)
    acc = None
    for M in Ms:
        w = cv2.warpPerspective(img, M @ C, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        acc = w if acc is None else acc + w
    return acc / len(Ms)


def motion_samples(name, n, quad):
    M0 = M_at(name, n)
    if n >= NSRC:
        return [M0]
    Mp, Mn = M_at(name, n - 1), M_at(name, n + 1)
    q = quad.reshape(-1, 1, 2)
    p0 = cv2.perspectiveTransform(q, M0).reshape(-1, 2)
    pp = cv2.perspectiveTransform(q, Mp).reshape(-1, 2)
    pn = cv2.perspectiveTransform(q, Mn).reshape(-1, 2)
    if np.abs(pn - pp).max() < 8:
        return [M0]
    rect = quad.astype(np.float32)
    out = []
    for f in (-0.3, -0.1, 0.1, 0.3):
        other = pn if f > 0 else pp
        pts = (p0 + (other - p0) * abs(f)).astype(np.float32)
        out.append(cv2.getPerspectiveTransform(rect, pts))
    return out


def add_glow(scene, layer, amt):
    if amt <= 0:
        return scene
    small = cv2.resize(layer[..., :3], (W // 6, H // 6), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 7)
    g = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    return 1 - (1 - scene) * (1 - g * amt)


# ---------------------------------------------------------------- the edit

def led_screen():
    scr = cards.binance_screen()

    class S:
        w, h = 900, 1600

        def __call__(self, t, life):
            if t < 6:  # boot flicker
                base = np.zeros((self.h, self.w, 4), np.float32)
                v = [1.0, 0.0, 0.85, 0.15][twos(t) // 2 % 4]
                base[..., :3] = v * np.array([1.0, 0.92, 0.6], np.float32)
                base[..., 3] = 1
                return gfx.glitch(base, 0.8, t, 11, blocks=True)
            img = scr(t - 6, life)
            # LED texture: faint pixel grid + scan bands
            yy = (np.arange(self.h) % 6 < 1)[:, None]
            xx = (np.arange(self.w) % 6 < 1)[None, :]
            grid = (yy | xx).astype(np.float32)[..., None]
            img[..., :3] *= 1 - 0.18 * grid
            band = 0.92 + 0.08 * np.sin(np.arange(self.h)[:, None, None] * 0.02 - t * 0.6)
            img[..., :3] *= band
            g = 0.0
            to_end = life - 1 - t
            if to_end < 6:
                g = 1 - to_end / 6
            if (t + 3) % 50 < 2:
                g = max(g, 0.4)
            return gfx.glitch(img, g, t, 12, blocks=g > 0.3)
    return S()


ELEMENTS = [
    Placed("title", cards.title_card, "open", [(52, 22), (420, 22), (420, 234), (52, 234)], 75, 195, glow=0.18),
    Placed("date", cards.date_card, "facadeA", [(150, 8), (470, 2), (470, 190), (150, 196)], 235, 415, glow=0.22),
    Placed("inst", cards.inst_card, "facadeB", [(148, -10), (440, -10), (440, 149), (148, 149)], 475, 555, glow=0.2),
    Placed("faf", cards.faf_card, "sky", [(10, -6), (470, -6), (470, 246), (10, 246)], 575, 715, glow=0.18),
    Placed("side", cards.side_card, "plaza", [(352, 0), (588, 0), (588, 142), (352, 142)], 736, 855, glow=0.2),
    Placed("led", led_screen, "led", [(190, -120), (472, -120), (472, 366), (190, 366)], 895, 1062, glow=0.35,
           blur=True),
    Placed("gold", cards.gold_card, "window", [(64, 58), (700, 58), (700, 148), (64, 148)], 1062, 1165, glow=0.15),
    Placed("silver", cards.silver_card, "pillar", [(668, 22), (836, 22), (836, 352), (668, 352)], 1186, 1245, glow=0.15),
    Placed("floor", cards.floor_card, "floor", [(420, 318), (512, 318), (660, 470), (300, 470)], 1348, 1425, glow=0.12),
]

# full-frame glitch hits (source frame, length, strength)
HITS = [(195, 4, 0.5), (895, 4, 0.55), (1186, 3, 0.4), (1429, 4, 0.6)]

# closing portal beats (Sunflower): opens on the downbeat of "unless I stuck by ya",
# swallows the frame on "you're the sunflower", end card on the next beat (OUTPUT frame)
END_OPEN, END_SWALLOW, END_CARD_I = 1429, 1526, 1559


def subject_matte(n):
    p = WORK / "her" / f"{n:05d}.png"
    if not p.exists():
        p = WORK / "matte" / f"{n:05d}.png"
    m = cv2.imread(str(p), 0).astype(np.float32) / 255
    m = cv2.warpAffine(m, (STAB[n - 1] @ UP2PLATE)[:2], (W, H), flags=cv2.INTER_LINEAR)
    m = np.clip((m - 0.08) / 0.84, 0, 1)
    return m


def plate(n):
    up = cv2.imread(str(WORK / "up" / f"{n:05d}.png"))
    up = cv2.cvtColor(up, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    return np.clip(cv2.warpAffine(up, (STAB[n - 1] @ UP2PLATE)[:2], (W, H), flags=cv2.INTER_LANCZOS4,
                                  borderMode=cv2.BORDER_REFLECT), 0, 1)


def rim(m, color, amt):
    """Coloured rim light on the subject's silhouette edge (portal light wrap)."""
    if amt <= 0:
        return None
    er = cv2.erode(m, np.ones((9, 9), np.uint8))
    edge = np.clip(m - er, 0, 1)
    edge = cv2.GaussianBlur(edge, (0, 0), 3) * m
    return edge[..., None] * np.array(color, np.float32) / 255 * amt


# portal anchors (plate coords in the track's anchor frame), filled lazily
_portal = {}


def portal_in_geom(i, n):
    """Intro portal centre/radius in output px."""
    if "in" not in _portal:
        m = cv2.imread(str(WORK / "her_lo" / "00001.png"), 0)
        ys, xs = np.where(m > 128)
        c1 = np.array([xs.mean(), (ys.min() + ys.max()) / 2, 1.0])
        hgt = ys.max() - ys.min()
        T = track("open")
        pa = np.linalg.inv(T[1]) @ c1
        _portal["in"] = (pa / pa[2], hgt)
    pa, hgt = _portal["in"]
    M = M_at("open", n)
    p = M @ pa
    cx, cy = p[0] / p[2], p[1] / p[2]
    sc = math.sqrt(abs(np.linalg.det(M[:2, :2])))
    R0 = hgt * 0.5 * sc / 1.25 * 1.12
    # timeline in output frames
    if i < PRE:
        R = R0 * back_out((i + 1) / PRE)
    elif n < 20:
        R = R0 * (1 + 0.03 * math.sin(n * 0.9))
    else:
        R = R0 + (1500 - R0) * ease_in((n - 20) / 36)
    return cx, cy, R


def portal_end_geom(i, n):
    pa = np.array([470.0, 178.0, 1.0])
    M = M_at("end", n)
    p = M @ pa
    cx, cy = p[0] / p[2], p[1] / p[2]
    sc = math.sqrt(abs(np.linalg.det(M[:2, :2])))
    R1 = 62 * sc
    if n < END_OPEN:
        return None
    k = i - (PRE + END_OPEN - 1)
    if n < END_SWALLOW:
        R = R1 * back_out(k / 10) * (1 + 0.04 * math.sin(n * 0.7))
    else:
        R = R1 + (1700 - R1) * ease_in((i - (PRE + END_SWALLOW - 1)) / 16)
    return cx, cy, R


def end_card():
    c = Card(W, H, seed=21, hold_glitch_every=0, misreg_hold=3.0)
    x0 = 110
    c.add(cards.dims_tag(W, H, x0 + 10, 250, "EARTH-2026 // SEE YOU THERE", YELLOW, 30), 0)
    c.add(gfx.ink_text(W, H, (x0, 300), "INDIA BLOCKCHAIN", gfx.font("anton", 130), PAPER, 8, skew=0.12,
                       shadow=(12, 12, MAGENTA)), 2)
    fill = cards.grad_fill(W, H, YELLOW, MAGENTA, math.pi / 2.3, dots=(INK, 11, 0.0, 0.32))
    c.add(gfx.ink_text(W, H, (x0, 450), "WEEK 2026", gfx.font("anton", 230), YELLOW, 10, skew=0.12,
                       fill_layer=fill, shadow=(16, 16, CYAN)), 4)
    cap, _ = gfx.caption(W, H, x0 + 10, 730, "NOV 1–2  ·  FAIRMONT MUMBAI", gfx.font("anton", 64), YELLOW, INK,
                         skew=0.12)
    c.add(cap, 8)
    url = gfx.blank(W, H)
    over(url, gfx.fill_mask(gfx.text_mask(W, H, (x0 + 14, 850), "indiablockchainweek.com", gfx.font("mono", 40)), PAPER))
    c.add(url, 12, pop=False)
    return c


_end = {}


def render_frame(i):
    n = src_of(i)
    base = plate(n)
    m = subject_matte(n)
    styled = look.style_footage(base, i)
    world = styled.copy()

    # tracked cards
    for el in ELEMENTS:
        if not el.active(n):
            continue
        img = el.image(n, i)
        Ms = motion_samples(el.track, n, el.quad) if el.blur else [M_at(el.track, n)]
        lay = warp_card(img, el.quad, Ms, el.size())
        if el.name == "floor":  # painted on: let the tiles show through a little
            lay = lay * 0.82
        if el.occlude:
            lay = lay * (1 - m[..., None])
        world = world * (1 - lay[..., 3:4]) + lay[..., :3]
        world = add_glow(world, lay, el.glow)

    out = world

    # intro portal
    if i < PRE + 64:
        cx, cy, R = portal_in_geom(i, n)
        energy = 1.0 if n < 50 else max(0.0, 1 - (n - 50) / 10)
        inside, ring = portal.render_portal((H, W), cx, cy, R, i, seed=1, energy=max(energy, 0.2))
        v = portal.void(styled, i, seed=1)
        out = out * inside[..., None] + v * (1 - inside[..., None])
        out = out * (1 - ring[..., 3:4]) + ring[..., :3]
        if i < 2:  # ignition flash
            out = out * 0.3 + 0.7
        out = out * (1 - m[..., None]) + styled * m[..., None]
        r = rim(m, MAGENTA if (i // 2) % 2 else CYAN, 1.4 * energy)
        if r is not None:
            out = np.clip(out + r, 0, 1)

    # closing portal
    g = portal_end_geom(i, n)
    if g is not None:
        cx, cy, R = g
        inside, ring = portal.render_portal((H, W), cx, cy, R, i, seed=5, energy=1.0)
        v = portal.void(styled, i, seed=5, zoom=1.3)
        out = out * (1 - inside[..., None]) + v * inside[..., None]
        out = out * (1 - ring[..., 3:4]) + ring[..., :3]
        out = out * (1 - m[..., None]) + styled * m[..., None]
        out = np.clip(out + rim(m, MAGENTA if (i // 2) % 2 else CYAN, 1.1), 0, 1)
        if i >= END_CARD_I:
            if "c" not in _end:
                _end["c"] = end_card()
            t = i - END_CARD_I
            ec = _end["c"].render(t, 10_000)
            out = out * (1 - ec[..., 3:4]) + ec[..., :3]

    # glitch hits
    for hn, ln, st in HITS:
        if hn <= n < hn + ln and i < PRE + NSRC:
            out = look.frame_glitch(out, st * (1 - (n - hn) / ln), i, seed=hn)
    if PRE + 54 <= i < PRE + 62:  # intro portal passes the lens
        out = look.frame_glitch(out, 0.6 * (1 - (i - PRE - 54) / 8), i, seed=3)

    return look.lens(out, i)


def main():
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    b = int(sys.argv[2]) if len(sys.argv) > 2 else NOUT - 1
    step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    t0 = time.time()
    for k, i in enumerate(range(a, b + 1, step)):
        f = render_frame(i)
        cv2.imwrite(str(OUTDIR / f"{i:05d}.png"), cv2.cvtColor((f * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR),
                    [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if k % 20 == 0:
            el = time.time() - t0
            print(f"{i} ({(k + 1) / el:.2f} fps)", flush=True)


if __name__ == "__main__":
    main()
