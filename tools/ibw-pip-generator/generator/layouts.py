"""Full wall layouts -> SVG with live PIP cards + session name, per event brand.

IBW main stage: 4608x1536 walls (Keynote / 2 / 3 / 4 speakers), each with the side screens ({key}.svg) and without
them ({key}_plain.svg, same art minus the screens; the session box and card text keep the screen version's limits so
the pair match). The sample PIPs are cut out and replaced with template.Template cards scaled to the sample's size.
IIF (Institutional Forum, Eon stage): 2304x960 walls, 1-4 speakers (and 5 as 3 + 2 without the screen), each with
or without the screen (an open frame at the top right since 2026-10-31). Its cards only exist on the walls, so each
sample card's diamond is kept where it is (photo swapped in) and its text is set from the sample's outlines
(InplaceCard). A long title's box keeps its bottom edge and grows upward, as in the user's long-title sample.
FAF (Future Asset Forum): 4608x1536 red walls, the user's own designs for 1-4 speakers, each with and without the side
screens (assets/layouts/faf/; the 2026-10-31 set, "Future Asset Forum" header). Cards are the IBW templates with the
conic rainbow diamond turned FAF red (faf_cards).

The wall art (lines, logos, side screens, session box) is kept verbatim from the user's Figma SVGs in
assets/layouts/; the outlined session text is replaced with live Jost text.
"""
import html
import itertools
import re

from PIL import ImageFont  # noqa: F401  (text_width comes from template)

import template as T

LAYOUT_DIR = T.ASSETS / "layouts"
# speakers in a session -> layout; 1 = Large, 2 = Medium stacked, 3+ = Small in rows of two
LAYOUTS = {1: "keynote", 2: "two", 3: "three", 4: "four"}
LABELS = {"keynote": "Keynote", "two": "2 Speakers", "three": "3 Speakers", "four": "4 Speakers"}
CARD_SIZE = {"keynote": "large", "two": "medium", "three": "small", "four": "small"}
IIF_FILES = {1: "one", 2: "two", 3: "three", 4: "four"}
IIF_LABELS = {"one": "1 Speaker", "two": "2 Speakers", "three": "3 Speakers", "four": "4 Speakers", "five": "5 Speakers"}
# widest the session box gets on an IIF wall without the screen: the user's long-title sample ("IIF PIP 4 Speakers-1.svg",
# 2026-10-31), where it also keeps its bottom edge and grows upward
IIF_MAX_BOX = 1654
IIF_LEAD = 1.525 * T.CAP  # line pitch / font size: the user's IIF samples set lines 1.52-1.53 cap heights apart
# Jost weights matched to the IIF walls' outlined sample text (scripts/calibrate_iif.py)
IIF_WEIGHTS = {"name": 570, "desig": 450, "org": 360}
# Chrome sets Jost's first glyph this far (em) right of where PIL's ink box puts it: the same offsets the IBW cards'
# text_bias finds. Shift left by it, with tracking widened to keep the right edge (measured on the IIF samples).
IIF_X_BIAS = {"name": 0.035, "desig": 0.077, "org": 0.041}

BRANDS = {"ibw": "IBW", "iif": "IIF", "faf": "FAF"}
EVENT_BRAND = {"IIF": "iif", "FAF": "faf"}  # session event -> brand; no event = IBW main stage
DESIGNED = {"ibw", "iif", "faf"}  # brands whose walls are in
PAIRED = {"ibw", "iif", "faf"}  # brands exported twice per session: without and with the side screen(s)
FAF_RED = "#FF2F2F"  # the FAF card diamond (user's "PIP Frame.svg")

# session title style per brand: Jost weight, tracking (em). IBW fitted in scripts/calibrate_session.py, IIF in
# scripts/calibrate_iif_title.py
SESSION_STYLE = {"ibw": (580, 0.008), "iif": (580, 0.0025), "faf": (580, 0.008)}  # FAF's box is IBW's
SAMPLE_TITLE = "REGISTRATION & NETWORKING"
SAMPLE_TEXT = {"name": "SPEAKER NAME", "desig": "Designation", "org": "Monad Labs"}  # the Figma sample card's text
TEXT_MARGIN = 40  # least gap between a card's text and the next diamond / side screen
GRID_GAP = 60  # 5+ speakers: least gap between the session box and the top row
GRID_OVERHANG = 120  # 5+ speakers: how far the grid may run below the side screens (the wall's centre is clear there)
EDGE = 30  # 5+ speakers: least gap between the grid and the wall's bottom edge
BOX_GAP = 24  # least gap between a wrapped session box and the first card / the art above the box
# IIF: the title box sits this far under the logo row on every wall, as on the user's "Building Trust" wall (five.svg);
# the cards move with the box (2026-11-02)
IIF_TITLE_GAP = 76
PHOTO_FILL_ZOOM = 1.3  # IIF: most a short cut-out is enlarged before it is lowered to fill its diamond
IIF_EDGE = 84.8  # IIF: the cards' left limit when centring a row (the logo row's margin)

TAG = re.compile(r"<(/?)([a-zA-Z][\w:]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)(/?)>")
NUM = re.compile(r"-?\d*\.?\d+(?:e-?\d+)?")


def brand_of(session):
    return EVENT_BRAND.get((session or {}).get("event"), "ibw")


def layout_key(session, n):
    """Session + speaker count -> layout key ("keynote" / "keynote_plain" for IBW, "iif/two_screen", "faf/four" ...)."""
    m = min(max(n, 1), 4)
    brand, screen = brand_of(session), "_screen" if session.get("screen") else ""
    if brand == "iif":
        if n == 5:  # the 2026-10-31 designs: 3 + 2 without the screen, 2 + 2 + 1 beside it
            return f"iif/five{screen}"
        return f"iif/{IIF_FILES[m]}{screen}"
    if brand == "faf":
        return f"faf/{LAYOUTS[m]}{screen}"
    return LAYOUTS[m] if session.get("screen") else f"{LAYOUTS[m]}_plain"


def variants(session):
    """The walls one session exports: a pair, without and with the side screen(s) (for talks with slides). Each is
    the session with `screen` set, which layout_key reads."""
    if brand_of(session) in PAIRED:
        return [dict(session, screen=False), dict(session, screen=True)]
    return [session]


def variant_suffix(session):
    """File-name suffix of a variants() wall: " - With screen" / " - No screen", "" for single-wall brands."""
    if brand_of(session) not in PAIRED or "screen" not in session:
        return ""
    return " - With screen" if session["screen"] else " - No screen"


def label(key):
    brand, _, rest = key.rpartition("/")
    base, _, screen = rest.partition("_")
    if brand == "iif":
        return f"IIF {IIF_LABELS[base]}" + (" + screen" if screen else "")
    if brand == "faf":
        return f"FAF {LABELS[base]}" + (" + screens" if screen else "")
    return LABELS[base] + ("" if screen == "plain" else " + screens")


def session_label(session, n):
    if not n:
        return "Title only"
    if brand_of(session) in PAIRED and "screen" not in session:  # the stored session: both walls get exported
        return label(layout_key(session, n)) + (f" ({n}, rows of two)" if n > 4 and brand_of(session) != "iif" or n > 5 else "") + ", with and without screen"
    return label(layout_key(session, n)) + (f" ({n}, rows of two)" if n > 4 else "")


FAF_DIAMOND = re.compile(r'<g clip-path="url\(#[^"]*angular[^")]*\)" data-figma-skip-parse="true">.*?</foreignObject></g></g>'
                         r'<path d="([^"]+)" data-figma-gradient-fill="[^"]*"\s*/>', re.S)


def faf_cards(svg):
    """IBW card art -> FAF: the diamond's conic rainbow fill becomes solid FAF red. Everything else on the card
    (shadow, luminosity pattern, soft-light border, text) is the same in the user's FAF "PIP Frame.svg"."""
    return FAF_DIAMOND.sub(lambda m: f'<path d="{m.group(1)}" fill="{FAF_RED}"/>', svg)


def children(svg, start):
    """Spans (a, b) of the direct children of the element whose start tag ends at `start`; -> (spans, close_pos)."""
    depth, spans, a = 0, [], None
    for m in TAG.finditer(svg, start):
        closing, selfclose = m.group(1), m.group(4)
        if closing:
            if depth == 0:
                return spans, m.start()
            depth -= 1
            if depth == 0:
                spans.append((a, m.end()))
        elif selfclose:
            if depth == 0:
                spans.append((m.start(), m.end()))
        else:
            if depth == 0:
                a = m.start()
            depth += 1
    raise ValueError("unbalanced svg")


def path_bbox(d):
    """Rough bbox of an absolute-command Figma path (M/L/H/V/C/Q/Z)."""
    xs, ys = [], []
    for cmd, args in re.findall(r"([MLHVCSQTZmlhvcsqtz])([^MLHVCSQTZmlhvcsqtz]*)", d):
        nums = [float(n) for n in NUM.findall(args)]
        c = cmd.upper()
        if c == "H":
            xs += nums
        elif c == "V":
            ys += nums
        elif c != "Z":
            xs += nums[0::2]
            ys += nums[1::2]
    return (min(xs), min(ys), max(xs), max(ys)) if xs and ys else None


def elem_bbox(frag):
    boxes = []
    for d in re.findall(r'\sd="([^"]+)"', frag):
        b = path_bbox(d)
        if b:
            boxes.append(b)
    for m in re.finditer(r'<(?:rect|foreignObject)\s[^>]*?x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"', frag):
        x, y, w, h = map(float, m.groups())
        boxes.append((x, y, x + w, y + h))
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def text_rows(frag):
    """Outlined text -> the bbox of each line: glyph subpaths grouped by vertical overlap, top to bottom."""
    boxes = sorted((b for d in re.findall(r'\sd="([^"]+)"', frag) for sub in re.findall(r"M[^M]+", d)
                    if (b := path_bbox(sub))), key=lambda b: b[1])
    rows = []
    for b in boxes:
        if rows and b[1] < rows[-1][3] - 2:
            r = rows[-1]
            rows[-1] = [min(r[0], b[0]), min(r[1], b[1]), max(r[2], b[2]), max(r[3], b[3])]
        else:
            rows.append(list(b))
    return rows


def inside(b, r, tol=2.0):
    return b[0] >= r[0] - tol and b[1] >= r[1] - tol and b[2] <= r[2] + tol and b[3] <= r[3] + tol


def measure_text(frags, weights, x0, y0, k, bias=None, precise=False):
    """A sample card's outlined text + divider on the wall -> (fit, divider) in card units, like layout_fit.json.
    Figma's outlines sit a little off PIL's Jost bboxes; `bias` ({kind: (x em, tracking em)}) takes that out.
    precise: measure Jost's ink at 1000 px (no bias needed)."""
    ink = sorted((elem_bbox(f) for f in frags if 'fill="white"' in f[-200:] and "data-figma-bg-blur" not in f), key=lambda b: b[1])
    div = next(f for f in frags if "data-figma-bg-blur-radius" in f)
    fit = {}
    for kind, bb in zip(("name", "desig", "org"), ink):
        text, wt = SAMPLE_TEXT[kind], weights[kind]
        l, t, r, b = T.ink_box(text, wt, precise)
        fs = (bb[3] - bb[1]) / (b - t)
        bx, btr = (bias or {}).get(kind, (0, 0))
        fit[kind] = {"size": fs / k, "x": (bb[0] - (l + bx) * fs - x0) / k,
                     "baseline": (bb[1] + (T.ink_extent(text, wt, precise)[2] - t) * fs - y0) / k,
                     "tracking": ((bb[2] - bb[0]) / fs - (r - l)) / (len(text) - 1) - btr}
    m = re.search(r'd="M([\d.]+) ([\d.]+)H([\d.]+)" stroke-width="([\d.]+)"', div)
    x1, y, x2, w = map(float, m.groups())
    return fit, ((x1 - x0) / k, (y - y0) / k, (x2 - x0) / k, w / k)


_BIAS = {}


def text_bias(size):
    """Measure the stand-alone card's own outlined sample text and compare with its calibrated fit."""
    if size not in _BIAS:
        t = T.templates()[size]
        svg = (T.ASSETS / f"{size}.svg").read_text(encoding="utf-8")
        spans, _ = children(svg, svg.index(">") + 1)
        frags = [svg[a:b] for a, b in spans if not svg[a:b].startswith(("<g ", "<defs"))]
        raw, _ = measure_text(frags, T.WEIGHTS[size], 0, 0, 1)
        _BIAS[size] = {kind: ((raw[kind]["x"] - t.fit[kind]["x"]) / t.fit[kind]["size"],
                              raw[kind]["tracking"] - t.fit[kind]["tracking"]) for kind in raw}
    return _BIAS[size]


def _obb_transform(tr):
    """Pattern <use> transform (objectBoundingBox units) -> (tx, ty, sx, sy)."""
    m = re.match(r"matrix\(([^)]+)\)", tr)
    if m:
        a, _b, _c, d, e, f = map(float, NUM.findall(m.group(1)))
        return e, f, a, d
    t = re.search(r"translate\(([^)]+)\)", tr)
    s = re.search(r"scale\(([^)]+)\)", tr)
    tv = [float(v) for v in NUM.findall(t.group(1))] if t else [0.0]
    sv = [float(v) for v in NUM.findall(s.group(1))] if s else [1.0]
    return tv[0], (tv[1] if len(tv) > 1 else 0.0), sv[0], (sv[1] if len(sv) > 1 else sv[0])


class InplaceCard(T.Template):
    """A card as the wall itself draws it (IIF): the diamond group stays where it is with the sample photo swapped
    for the speaker's, and the text is set where the sample's outlines sit. Coordinates are the wall's."""

    def __init__(self, frag, defs, fit, line, max_w, weights):
        self.key, self.weights = "iif", weights
        rect = re.search(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)" fill="url\(#(pattern[^)"]+)\)"/>', frag)
        rx, ry, rw, rh = map(float, rect.groups()[:4])
        self.pattern = rect.group(5)
        self.head_a, self.head_b = frag[:rect.start()], frag[rect.end():]
        dia = path_bbox(re.search(r'<path d="([^"]+)"', frag).group(1))
        self.ox, self.oy = dia[0], dia[1]
        self.d = dia[2] - dia[0]
        self.w, self.h = line[2] - dia[0], dia[3] - dia[1]

        # the sample photo (same 1124x1081 portrait as the IBW cards) -> reference face in wall units
        m = re.search(rf'<pattern id="{re.escape(self.pattern)}"[^>]*>\s*<use xlink:href="#([^"]+)" transform="([^"]+)"', defs)
        tx, ty, sx, sy = _obb_transform(m.group(2))
        fx, fy, fw, fh = T.SAMPLE_FACE
        self.face_h = fh * sy * rh
        self.face_cx = rx + rw * (tx + sx * (fx + fw / 2))
        self.face_cy = ry + rh * (ty + sy * (fy + fh / 2))

        self.fit, self.x, self.max_w = fit, fit["name"]["x"], max_w
        self.line_x1, self.line_y, self.line_x2, self.line_w = line

    def place(self, meta, zoom=1.0, dx=0.0, dy=0.0):
        """As Template.place, but a cut-out that ends above the diamond's bottom corner (a chest-up crop) is grown
        about the face, up to PHOTO_FILL_ZOOM, and then lowered until it reaches it, so no photo shows a cut-off
        edge inside the diamond (the user, 2026-11-02)."""
        x, y, w, h = super().place(meta, zoom, dx, dy)
        short = self.oy + self.h - (y + h)
        if short > 0.5:
            fcy = self.face_cy + dy * self.d
            s = min(PHOTO_FILL_ZOOM, (self.oy + self.h - fcy) / max(1.0, y + h - fcy))
            fcx = self.face_cx + dx * self.d
            x, y, w, h = fcx - (fcx - x) * s, fcy - (fcy - y) * s, w * s, h * s
            y += max(0.0, self.oy + self.h - (y + h))
        return x, y, w, h

    def svg(self, sp, photo_href=None, box=None, embed_font=False, uid=None):
        grad_id = f"pip-line-iif-{uid}"
        return "".join(self._parts(sp, photo_href, box, grad_id)) + f"<defs>{self._grad(grad_id)}</defs>"


class Layout:
    def __init__(self, key):
        self.key = key
        self.brand = key.split("/")[0] if "/" in key else "ibw"
        self.inplace = self.brand == "iif"
        self.session_weight, self.session_track = SESSION_STYLE[self.brand]
        svg = (LAYOUT_DIR / f"{key}.svg").read_text(encoding="utf-8")
        self.w, self.h = map(int, re.search(r'<svg width="(\d+)" height="(\d+)"', svg).groups())
        g = re.search(r'<g clip-path="url\(#clip0_[^"]*\)">', svg)
        spans, close = children(svg, g.end())
        defs = svg[close:]

        # side screens (rounded rects) bound the session box and the card text; an IBW / FAF wall without screens uses
        # its screen version's, so the two walls of a session set the same box and text
        twin = key.removesuffix("_plain") if key.endswith("_plain") else f"{key}_screen" if self.brand == "faf" and not key.endswith("_screen") else None
        geom = (LAYOUT_DIR / f"{twin}.svg").read_text(encoding="utf-8") if twin else svg
        mid = self.w / 2
        screens = [tuple(map(float, m.groups())) for m in re.finditer(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="[\d.]+" rx=', geom)]
        # a screen is on the side its own centre is (the IIF screen starts left of the wall's centre)
        self._left = max((x + w for x, w in screens if x + w / 2 < mid), default=0)
        self._right = min((x for x, w in screens if x + w / 2 >= mid), default=self.w)
        self._screen_bottom = max((float(y) + float(h) for y, h in re.findall(
            r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)" rx=', geom)), default=self.h)

        self.slots = []
        if self.inplace:
            # card slots: the wall's own diamond groups
            self.card = "iif"
            for a, b in spans:
                frag = svg[a:b]
                if re.match(r'<g filter="url\(#filter\d+_ii_', frag[:200]):
                    dia = path_bbox(re.search(r'<path d="([^"]+)"', frag).group(1))
                    self.slots.append({"size": "iif", "x": dia[0], "y": dia[1], "k": 1.0, "frag": frag, "dia": dia})
        else:
            # card slots: the soft-light diamond borders tell us where each card sits and how much it is scaled
            self.card = CARD_SIZE[key.rpartition("/")[2].partition("_")[0]]
            t = T.templates()[self.card]
            for m in re.finditer(r'<path d="M([\d.]+) [\d.]+L[\d.]+ [\d.]+L([\d.]+) [\d.]+L[\d.]+ ([\d.]+)L[^"]*" stroke="url\(#[^"]+\)" '
                                 r'style="mix-blend-mode:soft-light"', svg):
                right_x, left_x, top_y = map(float, m.groups())
                k = (right_x - left_x) / t.border_w
                self.slots.append({"size": self.card, "x": left_x - t.border_left * k, "y": top_y - t.border_top * k, "k": k,
                                   "w": t.w * k, "h": t.h * k})
        self.slots.sort(key=lambda s: (round(s["y"] / 50), s["x"]))

        def text_limit(s):
            """Right edge a card's text may reach: the next diamond in its row, else the side screen / wall edge."""
            left = s["dia"][0] if self.inplace else s["x"] + T.templates()[self.card].border_left * s["k"]
            nxt = [(o["dia"][0] if self.inplace else o["x"] + T.templates()[self.card].border_left * o["k"])
                   for o in self.slots if abs(o["y"] - s["y"]) < 10 and o["x"] > s["x"]]
            right = self._right if left < self._right else self.w
            return min(nxt, default=right) - TEXT_MARGIN

        # strip the sample cards and the session text from the main group
        if self.inplace:
            rects = [(s["dia"][0], s["dia"][1], text_limit(s) + TEXT_MARGIN, s["dia"][3]) for s in self.slots]
        else:
            # FAF: a little slack on the right, its 2-speaker sample text runs past the (smaller) card's width.
            # IBW keeps the exact card box (its approved walls were measured that way).
            slack = TEXT_MARGIN if self.brand == "faf" else 0
            rects = [(s["x"], s["y"], s["x"] + s["w"] + slack, s["y"] + s["h"]) for s in self.slots]
        keep = []
        self.box = None
        card_frags = [[] for _ in rects]
        for a, b in spans:
            frag = svg[a:b]
            head = frag[:200]
            if re.match(r'<g filter="url\(#filter\d+_ii_', head):
                continue  # card diamond
            if re.match(r'<g filter="url\(#filter\d+_d_', head) and self.box is None:
                keep.append(self._session_box(frag))
                continue
            bb = elem_bbox(frag)
            if re.match(r'<g filter="url\(#filter\d+_f_', head) and bb:
                c = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2) * 2
                if any(inside(c, r, 0) for r in rects):
                    continue  # the card's blurred backing shadow (the card template draws its own)
            hit = [i for i, r in enumerate(rects) if bb and inside(bb, r)]
            if hit:
                if not frag.startswith("<g "):
                    card_frags[hit[0]].append(frag)
                continue  # card text / divider
            keep.append(frag)
        cx = (self.box[0] + self.box[2]) / 2
        # a tall (wrapped) session box must not reach the first card: it moves up instead, as far as the art above it
        # (the FAF header) allows
        self._floor = min((s["dia"][1] if self.inplace else s["y"] + T.templates()[self.card].border_top * s["k"])
                          for s in self.slots) if self.slots else self.h
        # art above the box (logos, header; not the wall-wide background lines) that a grown box must stay clear of
        self._above = [bb for bb in (elem_bbox(f) for f in keep if f != "{SESSION}")
                       if bb and bb[3] <= self.box[1] and bb[2] - bb[0] < self.w / 2]
        if self._left > 0 and self._right < self.w:  # screens both sides (IBW): the gap between them
            self._max_box = self._right - self._left - 2 * 70
        else:  # one screen or none (IIF): the box grows about its centre, so the nearer edge limits it
            self._max_box = 2 * (min(cx - self._left, self._right - cx) - 70)
            if self.inplace:  # IIF, from the user's samples: without the screen the box widens up to IIF_MAX_BOX; beside
                # the screen it keeps its width and a long title shrinks instead ("3 line heading.svg")
                self._max_box = min(self._max_box, IIF_MAX_BOX) if self._right >= self.w else self.box[2] - self.box[0]
                if self.paint_box[2] - self.paint_box[0] > self.box[2] - self.box[0]:  # wrapped sample, no screen: it
                    self._max_box = min(self._max_box, self.paint_box[2] - self.paint_box[0])  # shows the widest box

        # each card's text as the wall sets it, with room up to the next diamond in its row or the right screen
        for s, frags in zip(self.slots, card_frags):
            if self.inplace:
                bias = {k: (bx, -bx / (len(SAMPLE_TEXT[k]) - 1)) for k, bx in IIF_X_BIAS.items()}
                fit, line = measure_text(frags, IIF_WEIGHTS, 0, 0, 1, bias, precise=True)
                # the designer's own sample runs to the divider's end, closer to the next diamond than TEXT_MARGIN
                f = fit["name"]
                sample_w = T.text_width(SAMPLE_TEXT["name"], IIF_WEIGHTS["name"], f["size"], f["tracking"])
                limit = max(text_limit(s), line[2], f["x"] + sample_w + 1)
                s["tpl"] = InplaceCard(s.pop("frag"), defs, fit, line, limit - fit["name"]["x"], IIF_WEIGHTS)
                s["w"], s["h"] = s["tpl"].w, s["tpl"].h
            else:
                t = T.templates()[self.card]
                fit, line = measure_text(frags, T.WEIGHTS[self.card], s["x"], s["y"], s["k"], text_bias(self.card))
                s["tpl"] = t.variant(fit, line, min((text_limit(s) - s["x"]) / s["k"], t.w - 1.5) - fit["name"]["x"])
        if self.inplace:
            defs = self._drop_sample_photos(defs, {s["tpl"].pattern for s in self.slots})
        self.head = svg[:g.end()]
        self.body = keep
        self.tail = defs  # "</g><defs>...</defs></svg>"

    @staticmethod
    def _drop_sample_photos(defs, patterns):
        """Remove the sample cards' photo patterns, and their embedded images once nothing else uses them."""
        for pid in patterns:
            defs = re.sub(rf'<pattern id="{re.escape(pid)}".*?</pattern>\s*', "", defs, flags=re.S)
        for iid in re.findall(r'<image id="([^"]+)"', defs):
            if f"#{iid}" not in defs:
                defs = re.sub(rf'<image id="{re.escape(iid)}"[^>]*/>\s*', "", defs)
        return defs

    def _session_box(self, frag):
        """Session box group -> template string with the outlined text removed; records box + text metrics.
        Its children are the box shapes (fills, then the stroke) and lastly the outlined sample title."""
        sub_start = frag.index(">") + 1
        spans, _ = children(frag, sub_start)
        *shapes, (ta, tb) = spans
        self.box_shapes = [frag[a:b] for a, b in shapes]
        bx = path_bbox(re.search(r'\sd="([^"]+)"', self.box_shapes[0]).group(1))
        self.paint_box = bx  # the box as drawn in the file: its paints and filter region were set for it
        tx = path_bbox(re.search(r'\sd="([^"]+)"', frag[ta:tb]).group(1))
        rows = text_rows(frag[ta:tb])
        if len(rows) > 1:
            # sample title set on several lines (IIF five_screen): measure its last line, in the box it would have
            # alone; the box keeps its bottom edge, as an IIF box does when it grows
            pitch = (rows[-1][1] - rows[0][1]) / (len(rows) - 1)
            bx = (bx[0], bx[1] + pitch * (len(rows) - 1), bx[2], bx[3])
            tx = tuple(rows[-1])
        self.filter_id = re.search(r'filter="url\(#([^)]+)\)"', frag).group(1)
        self.box_paint = list(dict.fromkeys(re.findall(r'url\(#(paint\d+_[a-z]+_[\d_]+)\)', "".join(self.box_shapes))))
        self.box_stroke = float(re.search(r'stroke-width="([\d.]+)"', "".join(self.box_shapes)).group(1))
        self.box = bx  # x1, y1, x2, y2
        self.text_box = tx
        # ink height of the sample title -> font size; its ink bottom sits a little under the baseline
        top, bottom, base = T.ink_extent(SAMPLE_TITLE, self.session_weight, precise=self.inplace)
        self.session_size = (tx[3] - tx[1]) / (bottom - top)
        if len(rows) > 1 and self.inplace and self._right >= self.w:
            # wrapped sample without a screen (IIF five.svg, "PIPIPIPIPI.svg"): the box it would have around the one-line
            # sample, with the sample's own side padding, so short titles get a short box. Beside a screen the box
            # keeps the sample's width (session_layout's screen rule)
            pad = ((bx[2] - bx[0]) - max(r[2] - r[0] for r in rows)) / 2
            half = T.text_width(SAMPLE_TITLE, self.session_weight, self.session_size, self.session_track) / 2 + pad
            cx = (bx[0] + bx[2]) / 2
            self.box = bx = (cx - half, bx[1], cx + half, bx[3])
        self.session_pad = tx[0] - bx[0]
        self.session_baseline = tx[3] - (bottom - base) * self.session_size
        self.box_frag = frag[:shapes[0][0]] + "{BOX}" + frag[tb:]
        return "{SESSION}"

    # ---------- session text ----------
    def session_layout(self, title):
        """-> (lines, font size, box (x1, y1, x2, y2), baselines)."""
        size, sw, st = self.session_size, self.session_weight, self.session_track
        title = (title or "SESSION NAME").upper()
        bx1, by1, bx2, by2 = self.box
        cx = (bx1 + bx2) / 2
        max_box = self.max_box_w()
        avail = max_box - (bx2 - bx1) + T.text_width(SAMPLE_TITLE, sw, size, st)
        manual = [l.strip() for l in re.split(r"\s*(?:\n|\|)\s*", title) if l.strip()] or [title]
        width = lambda s, k=1.0: T.text_width(s, sw, size * k, st)
        lines, k = manual, 1.0
        if len(manual) == 1:
            w = width(title)
            if w > avail:
                words = title.split()

                def split(n):  # most even break into n lines -> (widest, lines)
                    best = None
                    for cuts in itertools.combinations(range(1, len(words)), n - 1):
                        ls = [" ".join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (len(words),))]
                        ww = max(width(x) for x in ls)
                        if best is None or ww < best[0]:
                            best = (ww, ls)
                    return best
                # one line, shrunk a little; else two lines, shrunk as far as they need: never a third (the user's rule)
                k = avail / w
                best = split(2) if len(words) >= 2 and k < T.MIN_SHRINK else None
                if best and avail / best[0] > k:
                    lines, k = best[1], min(1.0, avail / best[0])
        else:
            k = min(1.0, avail / max(width(l) for l in manual))
        fs = size * k
        text_w = max(width(l, k) for l in lines)
        # the box only grows once the text is wider than the sample title (as Jost sets it)
        bw = max(bx2 - bx1, bx2 - bx1 + text_w - width(SAMPLE_TITLE))
        lead = fs * (IIF_LEAD if self.inplace else 1.25)
        bh = (by2 - by1) + lead * (len(lines) - 1)
        # IIF: the box keeps its bottom edge and grows up (the user's long-title sample); IBW / FAF: about its centre
        y1 = by2 - bh if self.inplace else by1 - (bh - (by2 - by1)) / 2
        ceiling = self.ceiling(cx - bw / 2, cx + bw / 2)
        over = y1 + bh - (self._floor - BOX_GAP)
        if self.inplace:  # IIF: a fixed gap under the logos; the cards follow the box (card_slots)
            y1 = ceiling + IIF_TITLE_GAP
        elif over > 0:  # too close to the first card: move up, but stay clear of the art above
            if over <= y1 - (ceiling + BOX_GAP):
                y1 -= over
            else:  # no room for both gaps: centre the box between the art above and the first card
                y1 = min(y1, (ceiling + self._floor - bh) / 2)
        elif y1 < ceiling + BOX_GAP:  # grown into the art above: down, as far as the first card allows
            y1 = ceiling + BOX_GAP if ceiling + BOX_GAP + bh <= self._floor - BOX_GAP else (ceiling + self._floor - bh) / 2
        # template's baseline offset from the box top, re-centred for shrunk caps
        first = y1 + (self.session_baseline - by1) - (1 - k) * T.CAP * size / 2
        base = [first + i * lead for i in range(len(lines))]
        return lines, fs, (cx - bw / 2, y1, cx + bw / 2, y1 + bh), base

    def ceiling(self, x1, x2):
        """Bottom of the art above the session box that overlaps x1..x2 (0 if none)."""
        return max((bb[3] for bb in self._above if bb[0] < x2 and bb[2] > x1), default=0)

    def max_box_w(self):
        """Widest the session box may grow about its centre: up to the side screens' inner edges, minus a margin."""
        return self._max_box

    def _box_svg(self, box):
        """The template's box shapes redrawn at `box`, their paints stretched to follow it."""
        x1, y1, x2, y2 = box
        o = self.paint_box
        s = self.box_stroke
        # stretch the box paints about the box centre so they follow a wider / taller box
        k = (x2 - x1) / (o[2] - o[0])
        ky = (y2 - y1) / (o[3] - o[1])
        cx, cy = (o[0] + o[2]) / 2, (o[1] + o[3]) / 2
        tr = f"translate({cx:.3f} {cy:.3f}) scale({k:.5f} {ky:.5f}) translate({-cx:.3f} {-cy:.3f})"
        out = []
        for shape in self.box_shapes:
            if "stroke-width=" in shape:  # stroke drawn half a width inside the box edge
                d = f"M{x2 - s / 2:.2f} {y1 + s / 2:.2f}V{y2 - s / 2:.2f}H{x1 + s / 2:.2f}V{y1 + s / 2:.2f}Z"
            else:
                d = f"M{x1:.2f} {y1:.2f}H{x2:.2f}V{y2:.2f}H{x1:.2f}Z"
            shape = re.sub(r'\sd="[^"]*"', f' d="{d}"', shape, count=1)
            shape = re.sub(r'url\(#(paint[^)]+)\)', r'url(#\1-s)', shape)
            out.append(shape.replace("/>", ' shape-rendering="crispEdges"/>', 1))
        return "".join(out), tr

    def _stretched_defs(self, defs, tr, box):
        """Copies of the box paints with the stretch transform, and a filter region that fits the box."""
        extra = []
        for pid in self.box_paint:
            m = re.search(rf'<(radialGradient|linearGradient) id="{pid}"(.*?)</\1>', defs, re.S)
            tag, rest = m.group(1), m.group(2)
            if "gradientTransform=" in rest:
                rest = re.sub(r'gradientTransform="([^"]*)"', lambda g: f'gradientTransform="{tr} {g.group(1)}"', rest, count=1)
            else:
                rest = rest.replace(">", f' gradientTransform="{tr}">', 1)
            extra.append(f'<{tag} id="{pid}-s"{rest}</{tag}>')
        m = re.search(rf'<filter id="{self.filter_id}" x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"', defs)
        if m:
            fx, fy, fw, fh = map(float, m.groups())
            o = self.paint_box
            nx1, ny1 = min(fx, box[0] - (o[0] - fx)), min(fy, box[1] - (o[1] - fy))
            nx2, ny2 = max(fx + fw, box[2] + (fx + fw - o[2])), max(fy + fh, box[3] + (fy + fh - o[3]))
            defs = defs.replace(m.group(0), f'<filter id="{self.filter_id}" x="{nx1:.2f}" y="{ny1:.2f}" width="{nx2 - nx1:.2f}" height="{ny2 - ny1:.2f}"', 1)
        return defs.replace("<defs>", "<defs>" + "".join(extra), 1)

    # ---------- cards ----------
    def card_slots(self, n, title=None):
        """n speakers -> [(size, x, y, scale, card template)]. The 4-speaker 2x2 grid is reused for 5+: more rows of two
        (an odd last card centred, as in the 3-speaker art), scaled to fit between the session box (as `title` sizes it)
        and a little below the side screens. For in-place cards, x/y/scale place the card's own diamond origin."""
        if n <= len(self.slots):
            # IIF: the cards keep their gap to the title box, wherever it went (IIF_TITLE_GAP, a wrapped title)
            dy = self.session_layout(title)[2][3] - self.box[3] if self.inplace else 0
            return [(s["size"], s["x"], s["y"] + dy, s["k"], s["tpl"]) for s in self.slots[:n]]
        s0, s1, s2 = self.slots[0], self.slots[1], self.slots[2]
        k0, px, py = s0["k"], s1["x"] - s0["x"], s2["y"] - s0["y"]
        cw, ch = s0["w"], s0["h"]
        cx = s0["x"] + (px + cw) / 2
        rows = (n + 1) // 2
        top = (self.session_layout(title)[2][3] if title is not None else self.box[3]) + GRID_GAP
        bottom = min(max(self._screen_bottom + GRID_OVERHANG, s0["y"] + py + ch), self.h - EDGE)
        f = min(1.0, (bottom - top) / (py * (rows - 1) + ch))
        cy = (top + bottom) / 2
        out = []
        for i in range(n):
            r, c = divmod(i, 2)
            col = 0.5 if (r == rows - 1 and n % 2) else c  # odd last card in the middle
            x = cx + ((col - 0.5) * px - cw / 2) * f
            y = cy + ((r - (rows - 1) / 2) * py - ch / 2) * f
            out.append((self.card, x, y, k0 * f, self.slots[1 if col == 1 else 0]["tpl"]))
        return out

    def _centred(self, slots, speakers):
        """IIF (the user: "all these should be centered"): each row of cards, from its first diamond to the end of its
        last card's text, centred on the content axis: the wall's centre, or the title box's beside the screen. Rows
        with the same number of cards move together, so their columns stay aligned."""
        slots = list(slots[:len(speakers)])
        axis = self.w / 2 if self._right >= self.w else (self.box[0] + self.box[2]) / 2
        hi = min(self._right, self.w) - TEXT_MARGIN
        ext = [(x, x + k * (t.text_right(sp) - t.ox)) for (_, x, _, k, t), sp in zip(slots, speakers)]
        rows = {}
        for i, s in enumerate(slots):
            rows.setdefault(round(s[2] / 50), []).append(i)
        groups = {}
        for row in rows.values():
            groups.setdefault(len(row), []).extend(row)
        for g in groups.values():
            left, right = min(ext[i][0] for i in g), max(ext[i][1] for i in g)
            dx = min(axis - (left + right) / 2, hi - right)  # never into the screen / past the wall's edge
            dx = max(dx, min(0, IIF_EDGE - left))
            for i in g:
                size, x, y, k, t = slots[i]
                slots[i] = (size, x + dx, y, k, t)
        return slots

    def svg(self, session, speakers, photos, embed_font=False):
        """session {title}; speakers [speaker dicts]; photos {speaker id: (href, meta)} -> full wall SVG."""
        lines, fs, box, base = self.session_layout(session.get("title"))
        box_svg, tr = self._box_svg(box)
        cx = (box[0] + box[2]) / 2
        text = "".join(
            f'<text x="{cx:.2f}" y="{y:.2f}" text-anchor="middle" font-family="{T.FONT_FAMILY}" font-weight="{self.session_weight}" '
            f'font-size="{fs:.2f}" letter-spacing="{self.session_track * fs:.3f}" fill="white">{html.escape(l)}</text>'
            for l, y in zip(lines, base))
        session_frag = self.box_frag.replace("{BOX}", box_svg + text)

        import render  # local import: render imports template too
        cards = []
        slots = self.card_slots(len(speakers), session.get("title") or "")
        if self.inplace:
            slots = self._centred(slots, speakers)
        for (size, x, y, k, t), sp in zip(slots, speakers):
            href, meta = photos.get(sp.get("id"), (None, None))
            box_ = render.photo_box(sp, size, meta, t) if href and meta else None
            inner = t.svg(sp, href, box_, uid=f"{len(cards)}")
            if self.inplace:
                if abs(k - 1) > 1e-6 or abs(x - t.ox) > 0.01 or abs(y - t.oy) > 0.01:
                    inner = f'<g transform="translate({x - k * t.ox:.3f} {y - k * t.oy:.3f}) scale({k:.5f})">{inner}</g>'
            else:
                inner = inner.replace("<svg ", f'<svg x="{x:.3f}" y="{y:.3f}" ' + (f'width="{t.w * k:.3f}" height="{t.h * k:.3f}" ' if k != 1 else ""), 1)
                if k != 1:
                    inner = re.sub(r'(<svg [^>]*?) width="\d+" height="\d+"', r"\1", inner, count=1)
            cards.append(faf_cards(inner) if self.brand == "faf" else inner)

        body = "".join(session_frag if f == "{SESSION}" else f for f in self.body)
        tail = self._stretched_defs(self.tail, tr, box)
        if embed_font:
            tail = tail.replace("<defs>", f"<defs><style>{T.font_css()}</style>", 1)
        # tail starts with the main group's "</g>": cards go on top of the wall art, inside the clip
        return self.head + body + "".join(cards) + tail


LAYOUT_CACHE = {}


def layout(key):
    if key not in LAYOUT_CACHE:
        LAYOUT_CACHE[key] = Layout(key)
    return LAYOUT_CACHE[key]


def layout_for(n):
    return LAYOUTS[min(max(n, 1), 4)]
