"""PIP card templates (Small / Medium / Large) -> SVG with a speaker's photo + live Jost text.

The diamond (background, photo mask, inner shadows, border) is kept verbatim from the user's Figma
SVGs in assets/; only the sample photo and the outlined text are replaced.
"""
import base64
import html
import json
import re
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_FILE = ASSETS / "Jost-VariableFont_wght.ttf"
FONT_FAMILY = "Jost IBW"
SIZES = ["small", "medium", "large"]
LABELS = {"small": "PIP Small", "medium": "PIP Medium", "large": "PIP Large"}

# Jost weights matched to the ink area of the template's outlined text (scripts/iou_check.py);
# sizes, baselines and letter-spacing (em) come from assets/layout_fit.json
# (scripts/calibrate.py, then scripts/calibrate_track.py).
WEIGHTS = {
    "small": {"name": 600, "desig": 380, "org": 370},
    "medium": {"name": 600, "desig": 370, "org": 360},
    "large": {"name": 600, "desig": 470, "org": 370},
}
CAP = 0.70          # Jost cap height / font size
NAME_LEADING = 1.04  # line spacing for a wrapped name, in font sizes
DESIG_LEADING = 1.18
MIN_SHRINK = 0.86    # shrink a single line down to this before wrapping it
DESIG_WRAP = 1.3     # a designation wider than this many divider lengths wraps onto two lines

# Face of the template's sample photo (YuNet on work/sample_large.png, 1124x1081 px), used to place
# every new cut-out at the same face size and position.
SAMPLE_PX = (1124, 1081)
SAMPLE_FACE = (514.0043, 242.34654, 161.54605, 217.66928)


def _font_css():
    b64 = base64.b64encode(FONT_FILE.read_bytes()).decode()
    return f"@font-face{{font-family:'{FONT_FAMILY}';src:url(data:font/ttf;base64,{b64}) format('truetype');font-weight:100 900}}"


FONT_CSS = None


def font_css():
    global FONT_CSS
    if FONT_CSS is None:
        FONT_CSS = _font_css()
    return FONT_CSS


@lru_cache(maxsize=64)
def _pil_font(weight, px=100):
    f = ImageFont.truetype(str(FONT_FILE), px)
    f.set_variation_by_axes([weight])
    return f


def text_width(text, weight, size, tracking=0.0):
    return (_pil_font(weight).getlength(text) + tracking * 100 * max(0, len(text) - 1)) * size / 100


def ink_box(text, weight, precise=False):
    """(left, top, right, bottom) of text's ink, per unit font size, from the left/ascender origin.
    PIL rounds the ink box to whole pixels: at 100 px that is 1% of the size, which the IBW cards' calibration
    (layouts.text_bias) already absorbs; precise=True measures at 1000 px instead (IIF)."""
    px = 1000 if precise else 100
    return tuple(v / px for v in _pil_font(weight, px).getbbox(text))


def ink_extent(text, weight, precise=False):
    """(ink top, ink bottom, baseline) of text, per unit font size (y down)."""
    px = 1000 if precise else 100
    f = _pil_font(weight, px)
    _, t, _, b = f.getbbox(text)
    return t / px, b / px, f.getmetrics()[0] / px


class Template:
    def __init__(self, key):
        self.key = key
        self.weights = WEIGHTS[key]
        svg = (ASSETS / f"{key}.svg").read_text(encoding="utf-8")
        self.w, self.h = map(int, re.search(r'<svg width="(\d+)" height="(\d+)"', svg).groups())
        fit = json.loads((ASSETS / "layout_fit.json").read_text())[key]

        # head: everything up to the end of the diamond group (border path, then its closing </g>)
        border = svg.index('style="mix-blend-mode:soft-light"')
        head_end = svg.index("</g>", border) + len("</g>")
        head = svg[:head_end]
        rect = re.search(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)" fill="url\(#pattern0[^"]*\)"/>', head)
        rx, ry, rw, rh = map(float, rect.groups())
        self.head_a, self.head_b = head[:rect.start()], head[rect.end():]

        # defs without the sample photo
        defs = svg[svg.index("<defs>"):]
        defs = re.sub(r'<pattern id="pattern0.*?</pattern>\s*', "", defs, flags=re.S)
        defs = re.sub(r'<image id="image0[^>]*/>\s*', "", defs)
        self.defs = defs

        diamond = re.search(r'<path d="M([\d.]+) [\d.]+L([\d.]+) ', svg)
        self.d = float(diamond.group(2))  # diamond width = height
        # soft-light border's left and top vertices: where the card sits on the wall layouts
        b = re.search(r'<path d="M([\d.]+) [\d.]+L[\d.]+ [\d.]+L([\d.]+) [\d.]+L[\d.]+ ([\d.]+)L[^"]*" stroke="url\(#[^"]+\)" style="mix-blend-mode:soft-light"', svg)
        self.border_left, self.border_top = float(b.group(2)), float(b.group(3))
        self.border_w = float(b.group(1)) - self.border_left  # the walls may place the card scaled; this gives the scale

        # sample photo placement -> reference face in canvas units
        k = rh / SAMPLE_PX[1]
        ox = rx + (rw - SAMPLE_PX[0] * k) / 2
        fx, fy, fw, fh = SAMPLE_FACE
        self.face_h = fh * k
        self.face_cx = ox + (fx + fw / 2) * k
        self.face_cy = ry + (fy + fh / 2) * k

        # text + divider from the template
        tail = svg[head_end:svg.index("<defs>")]
        line = re.search(r'<path data-figma-bg-blur-radius="[\d.]+" d="M([\d.]+) ([\d.]+)H([\d.]+)" stroke-width="([\d.]+)"', tail)
        self.line_x1, self.line_y, self.line_x2, self.line_w = map(float, line.groups())
        self.fit = fit
        self.x = fit["name"]["x"]
        self.max_w = self.w - self.x - 1.5

    def variant(self, fit, line, max_w):
        """Copy with another text fit (sizes, x, baselines, tracking), divider (x1, y, x2, width) and text width,
        all in card units: the wall layouts set the text larger than the stand-alone cards do."""
        import copy
        v = copy.copy(self)
        v.fit, v.x, v.max_w = fit, fit["name"]["x"], max_w
        v.line_x1, v.line_y, v.line_x2, v.line_w = line
        return v

    # ---------- text layout ----------
    def _fit(self, kind, text, size, max_lines):
        """-> (lines, scale). Manual line breaks are kept; otherwise shrink a little, then wrap, then shrink."""
        weight, tr = self.weights[kind], self.fit[kind]["tracking"]
        manual = [l.strip() for l in re.split(r"\s*(?:\n|\|)\s*", text) if l.strip()]
        if len(manual) > 1:
            widest = max(text_width(l, weight, size, tr) for l in manual)
            return manual, min(1.0, self.max_w / widest)
        text = manual[0] if manual else ""
        w = text_width(text, weight, size, tr)
        words = text.split()
        # a designation longer than the divider goes onto two lines rather than running past it (the user's rule)
        wrap = kind == "desig" and max_lines >= 2 and len(words) >= 2 and w > (self.line_x2 - self.line_x1) * DESIG_WRAP
        if w <= self.max_w and not wrap:
            return [text], 1.0
        one = min(1.0, self.max_w / w)
        if not wrap and (one >= MIN_SHRINK or max_lines < 2 or len(words) < 2):
            return [text], one
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            widest = max(text_width(a, weight, size, tr), text_width(b, weight, size, tr))
            if best is None or widest < best[0]:
                best = (widest, [a, b])
        two = min(1.0, self.max_w / best[0])
        if wrap and two < MIN_SHRINK and max_lines >= 3 and len(words) >= 3:  # very long: a third line beats tiny text
            three = min((max(text_width(" ".join(p), weight, size, tr) for p in (words[:i], words[i:j], words[j:])), i, j)
                        for i in range(1, len(words) - 1) for j in range(i + 1, len(words)))
            w3, i, j = three
            if min(1.0, self.max_w / w3) > two:
                return [" ".join(words[:i]), " ".join(words[i:j]), " ".join(words[j:])], min(1.0, self.max_w / w3)
        return (best[1], two) if two > one or (wrap and two >= one) else ([text], one)

    def layout(self, name, desig, org):
        f = self.fit
        name = (name or "SPEAKER NAME").upper()
        n_lines, n_s = self._fit("name", name, f["name"]["size"], 2)
        d_lines, d_s = self._fit("desig", desig, f["desig"]["size"], 3) if desig else ([], 1)
        o_lines, o_s = self._fit("org", org, f["org"]["size"], 2) if org else ([], 1)
        ns, ds, os_ = f["name"]["size"] * n_s, f["desig"]["size"] * d_s, f["org"]["size"] * o_s

        # template gaps (baseline to baseline / line), adjusted for shrunk caps
        g1 = f["desig"]["baseline"] - f["name"]["baseline"] - (1 - d_s) * CAP * f["desig"]["size"]
        g2 = self.line_y - f["desig"]["baseline"]
        g3 = f["org"]["baseline"] - self.line_y - (1 - o_s) * CAP * f["org"]["size"]

        items, y = [], 0.0
        for i, l in enumerate(n_lines):
            if i:
                y += ns * NAME_LEADING
            items.append(("name", l, y, ns))
        top = -CAP * ns
        bottom = y
        if d_lines:
            y += g1
            for i, l in enumerate(d_lines):
                if i:
                    y += ds * DESIG_LEADING
                items.append(("desig", l, y, ds))
            bottom = y
        line_y = None
        if o_lines:
            y += g2 if d_lines else g1 * 0.7
            line_y = y
            y += g3
            for i, l in enumerate(o_lines):
                if i:
                    y += os_ * DESIG_LEADING
                items.append(("org", l, y, os_))
            bottom = y

        # centre the block where the template's block sits (unchanged text -> exact template positions)
        t_top = f["name"]["baseline"] - CAP * f["name"]["size"]
        t_mid = (t_top + f["org"]["baseline"]) / 2
        shift = t_mid - (top + bottom) / 2
        return [(k, l, yy + shift, s) for k, l, yy, s in items], (line_y + shift if line_y is not None else None), \
            {"name": n_s, "desig": d_s, "org": o_s}

    def text_right(self, sp):
        """Right end of the card's text and divider for this speaker, in card units."""
        lines, line_y, _ = self.layout(sp.get("name"), sp.get("designation"), sp.get("company"))
        ends = [self.fit[k]["x"] + text_width(l, self.weights[k], size, self.fit[k]["tracking"]) for k, l, _, size in lines]
        return max(ends + ([self.line_x2] if line_y is not None else []))

    # ---------- photo placement ----------
    def place(self, meta, zoom=1.0, dx=0.0, dy=0.0):
        """Cut-out meta {size:[w,h], face:[x,y,w,h]|None} -> (x, y, w, h) in canvas units."""
        w, h = meta["size"]
        face = meta.get("face")
        if face:
            k = self.face_h / face[3] * zoom
            fcx, fcy = face[0] + face[2] / 2, face[1] + face[3] / 2
        else:  # no face found: fill ~62% of the diamond width, head near the top
            k = 0.62 * self.d / w * zoom
            fcx, fcy = w / 2, h * 0.22
        x = self.face_cx + dx * self.d - fcx * k
        y = self.face_cy + dy * self.d - fcy * k
        return x, y, w * k, h * k

    def _parts(self, sp, photo_href, box, grad_id):
        """Diamond with the photo, the text and the divider -> [svg strings]."""
        lines, line_y, _ = self.layout(sp.get("name"), sp.get("designation"), sp.get("company"))
        wt = self.weights
        out = [self.head_a]
        if photo_href and box:
            x, y, w, h = box
            out.append(f'<image class="pip-photo" href="{html.escape(photo_href)}" x="{x:.3f}" y="{y:.3f}" '
                       f'width="{w:.3f}" height="{h:.3f}" preserveAspectRatio="none"/>')
        out.append(self.head_b)
        for kind, text, y, size in lines:
            out.append(f'<text x="{self.fit[kind]["x"]:.2f}" y="{y:.2f}" font-family="{FONT_FAMILY}" '
                       f'font-weight="{wt[kind]}" font-size="{size:.2f}" letter-spacing="{self.fit[kind]["tracking"] * size:.3f}" fill="white">{html.escape(text)}</text>')
        if line_y is not None:
            out.append(f'<path d="M{self.line_x1} {line_y:.2f}H{self.line_x2}" stroke-width="{self.line_w}" stroke="url(#{grad_id})"/>')
        return out

    def _grad(self, grad_id):
        return (f'<linearGradient id="{grad_id}" x1="{self.line_x1}" y1="0" x2="{self.line_x2}" y2="0" '
                'gradientUnits="userSpaceOnUse"><stop stop-color="white" stop-opacity="0.3"/>'
                '<stop offset="1" stop-color="white" stop-opacity="0"/></linearGradient>')

    def svg(self, sp, photo_href=None, box=None, embed_font=False, uid=None):
        """Full SVG for one speaker. box = photo (x, y, w, h); photo_href = URL or data URI.
        uid suffixes every id, so several cards can share one document."""
        grad_id = f"pip-line-{self.key}"
        out = self._parts(sp, photo_href, box, grad_id)
        defs = self.defs.replace("<defs>", "<defs>" + self._grad(grad_id), 1)
        if embed_font:
            defs = defs.replace("<defs>", f"<defs><style>{font_css()}</style>", 1)
        out.append(defs)
        doc = "".join(out)
        if uid is not None:
            doc = re.sub(r'(id="|url\(#)([^")]+)', lambda m: f"{m.group(1)}{m.group(2)}-c{uid}", doc)
        return doc


TEMPLATES = None


def templates():
    global TEMPLATES
    if TEMPLATES is None:
        TEMPLATES = {k: Template(k) for k in SIZES}
    return TEMPLATES
