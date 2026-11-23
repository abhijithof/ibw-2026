"""IBW 2026 speaker posts: template SVG (photo + name/designation swapped) -> PNG/JPG via headless Chromium.
usage: python scripts/build.py [slug ...]   (no args = everyone in data/speakers.json that has a cut-out)
       --ref  overlays the live text on the template's original outlined text (red) to check calibration"""
import base64, html, json, re, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_W = 1080  # export width in px (portrait 1080x1350, square 1080x1080)
FONT = "data:font/ttf;base64," + base64.b64encode((ROOT / "assets" / "Jost-VariableFont_wght.ttf").read_bytes()).decode()
FONT_CSS = f"@font-face{{font-family:Jost;src:url({FONT});font-weight:100 900}}"

# Layout in template units (all templates are 780 high; the squares are 156 wider).
# "ibw": main IBW speaker card; reference = Sean Ballard, face box 174 wide, top of face box at y=158.
# "iif": IBW Institutional Forum; full-bleed photo, reference = Ashish Singhal.
STYLES = {
    "ibw": {
        "templates": {"portrait": ROOT / "assets" / "portrait.svg", "square": ROOT / "assets" / "square.svg"},
        "layout": {"portrait": {"text_x": 57.25, "face_cx": 321.0, "face_w": 174.0, "face_top": 158.0, "card": (24, 30, 600, 750)},
                   "square": {"text_x": 63.25, "face_cx": 438.8, "face_w": 174.0, "face_top": 158.0, "card": (30, 30, 750, 750)}},
        "pill_y": "467.199", "photo_under": '<rect opacity="0.9"', "card_rx": 11.6442,
        # the dark gradients behind the text end in hard straight edges that show over light clothing; the
        # gradients are in user space, so making the rects bigger only lets them fade out naturally
        "overlay_grow": {
            '<rect opacity="0.9" x="-37.1221" y="464.592" width="368.806" height="360.518"': '<rect opacity="0.9" x="-200" y="250" width="1000" height="700"',
            '<rect opacity="0.9" x="24" y="390" width="576" height="360"': '<rect opacity="0.9" x="-200" y="150" width="1000" height="800"',
            '<rect opacity="0.9" x="41" y="409" width="709" height="341"': '<rect opacity="0.9" x="-200" y="150" width="1200" height="800"',
        },
        "name": {"size": 63, "weight": 600, "lead": 62.85, "max_w": 400},
        "desig": {"size": 26.7, "weight": 400, "lead": 35.4, "max_w": 345},
        "name_cap_top": 521.9,     # top of the first name line in the reference
        "desig_last_base": 704.3,  # baseline of the last designation line in the reference
        "name_to_desig": 36.9,     # last name baseline -> first designation baseline, reference
    },
    "iif": {
        "templates": {"portrait": ROOT / "assets" / "iif" / "portrait.svg", "square": ROOT / "assets" / "iif" / "square.svg"},
        "layout": {"portrait": {"text_x": 80.1, "face_cx": 373.7, "face_w": 202.3, "face_top": 201.3, "card": (0, 0, 624, 780)},
                   "square": {"text_x": 61.1, "face_cx": 450.9, "face_w": 216.7, "face_top": 200.4, "card": (0, 0, 780, 780)}},
        "pill_y": "518.199", "photo_under": '<rect opacity="0.7"', "card_rx": 0,
        "name": {"size": 65.5, "weight": 600, "lead": 61.76, "max_w": 400},
        "desig": {"size": 27, "weight": 400, "lead": 35.8, "max_w": 345},
        "name_cap_top": 572.14,
        "desig_last_base": 720.25,
        "name_to_desig": 37.25,
    },
}
# "iif_esutra": the IIF card as the user finished it for Kaustubh Dhavse (assets/iif/kaustubh_ref.png, 2x):
# card outline, IBW logo + "Institutional Forum" top left, E-SUTRA top right (both lifted from that post by
# scripts/esutra_header.py), text block further left and lower.
_IIF_HEADER = r'<path d="M6[78]\.\d+ [^"]*" fill="(?:#F4F2E9|white)"/>\n|<rect width="102.404" height="55.5182" [^>]*/>\n'
STYLES["iif_esutra"] = {
    **STYLES["iif"],
    "layout": {"portrait": {**STYLES["iif"]["layout"]["portrait"], "text_x": 65.3, "pill_dx": -15},
               "square": STYLES["iif"]["layout"]["square"]},
    "remove": _IIF_HEADER,
    "card_stroke": ('fill="white" fill-opacity="0.02"/>',
                    'fill="white" fill-opacity="0.02" stroke="white" stroke-opacity="0.45" stroke-width="0.6"/>'),
    # header PNG (from the 2x reference) and where it goes, in template units; the square card is 157 wider
    # and its header sits 10 lower
    "header": {"portrait": [("left", 55, 57.5), ("right", 407.5, 85)],
               "square": [("left", 55, 67.5), ("right", 564.5, 95)]},
    "name": {**STYLES["iif"]["name"], "lead": 63},
    "desig": {**STYLES["iif"]["desig"], "lead": 34},
    "desig_last_base": 731,
    "name_to_desig": 36,
}
# "iif_forum": the same card without the E-SUTRA logo (batch 5 onwards)
STYLES["iif_forum"] = {
    **STYLES["iif_esutra"],
    "header": {k: [h for h in v if h[0] != "right"] for k, v in STYLES["iif_esutra"]["header"].items()},
}
MAX_ZOOM = 1.25   # how much bigger than the reference a face may get so the photo reaches the bottom edge
MAX_SHIFT = 60    # how far a photo cropped on one side may slide to hide that edge behind the card edge
CHIN_GAP = 14     # minimum gap between the chin and the top of the SPEAKER pill
MIN_SHRINK = 0.85  # a face may shrink to this much of its size to clear the text, then the photo moves up instead


def esc(s):
    return html.escape(s, quote=True)


def text_re(st):
    """SPEAKER pill + its label (group 1), then the outlined name and designation (group 2)."""
    return re.compile(r'(<rect x="[\d.]+" y="' + st["pill_y"] + r'"[^>]*/>\n<path [^>]*fill="black"/>\n)'
                      r'(<path [^>]*fill="white"/>\n<path [^>]*fill="white"/>\n)')


def strip_template(svg, st):
    """Drop the sample photo and the outlined name + designation; keep everything else."""
    svg, n = re.subn(r'<rect x="\d+" y="\d+" width="\d+" height="\d+" fill="url\(#pattern0_[^"]+\)"/>\n', "", svg, count=1)
    assert n == 1, "sample photo rect not found"
    svg = re.sub(r'<image id="image0_[^"]+"[^>]*/>', "", svg, count=1)
    m = text_re(st).search(svg)
    assert m, "template text paths not found"
    return svg[:m.start(2)] + "<!--TEXT-->\n" + svg[m.end(2):]


def photo_layer(st, kind, cut_png, meta, tid, text_top=None):
    L = st["layout"][kind]
    FACE_W, FACE_TOP = L["face_w"], L["face_top"]
    x0, y0, x1, y1 = L["card"]
    w, h = meta["size"]
    # no face found (profile shot, glasses glare...): assume a head-and-shoulders crop, face ~40% of the width
    fx, fy, fw, fh = meta["face"] or (w * 0.3, h * 0.12, w * 0.4, w * 0.55)
    k = FACE_W / fw
    if FACE_TOP + (h - fy) * k < y1:  # grow the photo if its bottom would float above the card edge
        k = min(k * MAX_ZOOM, (y1 - FACE_TOP) / (h - fy))
    k *= meta.get("zoom", 1.0)
    px = L["face_cx"] + meta.get("dx", 0) - (fx + fw / 2) * k
    py = FACE_TOP + meta.get("dy", 0) - fy * k
    if text_top is not None and py + (fy + fh) * k > text_top - CHIN_GAP:
        # the chin would sit under the name: shrink the face (keeping its top), then lift the photo
        top = py + fy * k
        k0, k2 = k, max(k * MIN_SHRINK, (text_top - CHIN_GAP - top) / fh)
        px += (fx + fw / 2) * (k - k2)
        k = k2
        py = top - fy * k
        lift = py + (fy + fh) * k - (text_top - CHIN_GAP)
        if lift > 0:
            py -= lift
        print(f"  {kind}: face kept clear of the text (scale {k2 / k0:.2f}, lift {max(lift, 0):.0f})")
    cut = meta.get("cut", [])
    if "right" in cut and px + w * k < x1:  # photo cropped on the right: push it to the card edge
        px += min(MAX_SHIFT, x1 - (px + w * k))
    left, right, bottom = px, px + w * k, py + h * k
    # hard photo-crop edges still inside the card get faded out instead of showing as straight lines
    edges = []
    if bottom < y1 - 1:
        edges.append((0, bottom - 110, 0, bottom))
    if "right" in cut and right < x1 - 1:
        edges.append((right - 70, 0, right, 0))
    if "left" in cut and left > x0 + 1:
        edges.append((left + 70, 0, left, 0))
    data = "data:image/png;base64," + base64.b64encode(cut_png.read_bytes()).decode()
    fade = mask = ""
    if edges:
        grads = "".join(
            f'<linearGradient id="f{tid}_{i}" x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-opacity="0"/><stop offset="1"/></linearGradient>' for i, (a, b, c, d) in enumerate(edges))
        rects = "".join(f'<rect x="-500" y="-500" width="3000" height="3000" fill="url(#f{tid}_{i})"/>' for i in range(len(edges)))
        fade = (f'{grads}<mask id="m{tid}" maskUnits="userSpaceOnUse" x="-500" y="-500" width="3000" height="3000">'
                f'<rect x="-500" y="-500" width="3000" height="3000" fill="white"/>{rects}</mask>')
        mask = f' mask="url(#m{tid})"'
    return (f'<defs><clipPath id="card{tid}"><rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{st["card_rx"]}"/></clipPath>{fade}</defs>\n'
            f'<g clip-path="url(#card{tid})"><image x="{px:.2f}" y="{py:.2f}" width="{w * k:.2f}" height="{h * k:.2f}" '
            f'preserveAspectRatio="none" xlink:href="{data}"{mask}/></g>\n')


def text_layer(st, kind, sp, fill="white"):
    """Live text, stacked upward from the template's bottom line so the block always ends in the same place.
    Returns (svg, how far the SPEAKER pill must move to stay the same distance above the name)."""
    x = st["layout"][kind]["text_x"]
    NAME, DESIG = st["name"], st["desig"]
    ns, ds = sp["name_size"], sp["desig_size"]
    nl, dl = NAME["lead"] * ns / NAME["size"], DESIG["lead"] * ds / DESIG["size"]
    des_first = st["desig_last_base"] - (len(sp["desig_lines"]) - 1) * dl
    name_last = des_first - st["name_to_desig"] * (ds / DESIG["size"] + ns / NAME["size"]) / 2
    name_first = name_last - (len(sp["name_lines"]) - 1) * nl
    shift = (name_first - 0.75 * ns) - st["name_cap_top"]
    out = [f'<text font-family="Jost" font-weight="{NAME["weight"]}" font-size="{ns}" fill="{fill}">']
    out += [f'<tspan x="{x}" y="{name_first + i * nl:.2f}">{esc(t)}</tspan>' for i, t in enumerate(sp["name_lines"])]
    out.append(f'</text>\n<text font-family="Jost" font-weight="{DESIG["weight"]}" font-size="{ds}" fill="{fill}">')
    out += [f'<tspan x="{x}" y="{des_first + i * dl:.2f}">{esc(t)}</tspan>' for i, t in enumerate(sp["desig_lines"])]
    out.append("</text>\n")
    return "".join(out), shift


def compose(st, kind, sp, tid, debug_ref=False):
    svg = st["templates"][kind].read_text(encoding="utf-8")
    style = f"<style>{FONT_CSS}</style>"
    TEXT_RE = text_re(st)
    if debug_ref:
        txt, _ = text_layer(st, kind, sp, fill="#00e5ff")
        svg = TEXT_RE.sub(lambda m: m.group(1) + m.group(2).replace('fill="white"', 'fill="red"'), svg)
        svg = svg.replace("</svg>", f'<g opacity="0.6">{txt}</g></svg>')
        return svg.replace(">", ">" + style, 1)
    svg = strip_template(svg, st)
    if "remove" in st:
        svg, n = re.subn(st["remove"], "", svg)
        assert n == 3, f"template header: {n} elements"
    if "card_stroke" in st:
        assert st["card_stroke"][0] in svg
        svg = svg.replace(*st["card_stroke"], 1)
    meta = json.loads((ROOT / "cutouts" / f"{sp['slug']}.json").read_text())
    meta.update(sp.get("photo", {}))
    txt, shift = text_layer(st, kind, sp)
    # the photo goes where the sample photo was: under the dark overlays, logos and text
    under = st["photo_under"]
    assert under in svg
    text_top = float(st["pill_y"]) + shift
    for old, new in st.get("overlay_grow", {}).items():
        svg = svg.replace(old, new)
    svg = svg.replace(under, photo_layer(st, kind, ROOT / "cutouts" / f"{sp['slug']}.png", meta, tid, text_top) + under, 1)
    svg = svg.replace("<!--TEXT-->", txt + header_layer(st, kind))
    m = TEXT_RE.pattern.split(")(")[0][1:]  # pill + SPEAKER label
    svg = re.sub("(" + m + ")", lambda g: f'<g transform="translate({st["layout"][kind].get("pill_dx", 0)} {shift:.2f})">{g.group(1)}</g>\n', svg, count=1)
    return svg.replace(">", ">" + style, 1)


def header_layer(st, kind):
    """Logos lifted from the reference post (2x PNGs), placed in template units."""
    out = ""
    for part, x, y in st.get("header", {}).get(kind, []):
        png = ROOT / "assets" / "iif" / f"esutra_{part}.png"
        w, h = Image.open(png).size
        data = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
        out += f'<image x="{x}" y="{y}" width="{w / 2}" height="{h / 2}" xlink:href="{data}"/>\n'
    return out


MEASURE_JS = "([t, w, s]) => { const c = document.createElement('canvas').getContext('2d'); c.font = `${w} ${s}px Jost`; return c.measureText(t).width }"


def wrap(page, text, size, max_w, weight):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = f"{cur} {w}" if cur else w
        if cur and page.evaluate(MEASURE_JS, [t, weight, size]) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])


def layout_text(page, sp, st):
    """Name: first / rest on two lines in caps, shrunk if a line is too wide. Designation: wrapped to <= 3 lines."""
    NAME, DESIG = st["name"], st["desig"]
    if "name_lines" not in sp:
        parts = sp["name"].upper().split()
        sp["name_lines"] = [parts[0], " ".join(parts[1:])] if len(parts) > 1 else parts
    if "name_size" not in sp:
        widest = max(page.evaluate(MEASURE_JS, [t, NAME["weight"], NAME["size"]]) for t in sp["name_lines"])
        sp["name_size"] = round(min(NAME["size"], NAME["size"] * NAME["max_w"] / widest), 1)
    if "desig_lines" not in sp:
        size = DESIG["size"]
        while True:
            # "Title | Org" on one line when it fits; otherwise the org gets its own line(s) and is never split
            # mid-name ("Real / Vision"), and the separator is dropped
            one = f"{sp['designation']} | {sp['org']}" if sp.get("org") else sp["designation"]
            if page.evaluate(MEASURE_JS, [one, DESIG["weight"], size]) <= DESIG["max_w"]:
                lines = [one]
            else:
                lines = wrap(page, sp["designation"], size, DESIG["max_w"], DESIG["weight"])
                tail = f"{lines[-1]} | {sp['org']}" if sp.get("org") else None
                if tail and page.evaluate(MEASURE_JS, [tail, DESIG["weight"], size]) <= DESIG["max_w"]:
                    lines[-1] = tail  # "Global Managing Partner &" / "CMO | OKX"
                elif sp.get("org"):
                    lines += wrap(page, sp["org"], size, DESIG["max_w"], DESIG["weight"])
            if len(lines) <= 3 or size <= 20:
                break
            size -= 1
        sp["desig_lines"], sp["desig_size"] = lines, size
    sp.setdefault("desig_size", DESIG["size"])
    sp.setdefault("name_size", NAME["size"])


def main(slugs=None, debug_ref=False):
    speakers = json.loads((ROOT / "data" / "speakers.json").read_text(encoding="utf-8"))
    if slugs:
        speakers = [s for s in speakers if s["slug"] in slugs]
    if not debug_ref:
        speakers = [s for s in speakers if (ROOT / "cutouts" / f"{s['slug']}.png").exists()]
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(f"<style>{FONT_CSS}</style><p style='font-family:Jost'>x</p>")
        pg.evaluate("Promise.all([document.fonts.load('600 64px Jost'), document.fonts.load('700 64px Jost'), document.fonts.load('400 26px Jost')])")
        for n, sp in enumerate(speakers):
            style = sp.get("style", "ibw")
            st = STYLES[style]
            layout_text(pg, sp, st)
            for kind in ("portrait", "square"):
                svg = compose(st, kind, sp, n, debug_ref)
                vw = 624 if kind == "portrait" else 780
                sub = ("ref" if debug_ref else kind) if style == "ibw" else f"{style}_{'ref' if debug_ref else kind}"
                dst = ROOT / "out" / sub / f"{sp['slug']}-{kind}.png"
                dst.parent.mkdir(parents=True, exist_ok=True)
                page = b.new_page(viewport={"width": vw, "height": 780}, device_scale_factor=OUT_W / vw)
                page.set_content(f"<html><body style='margin:0;background:#000'>{svg}</body></html>")
                page.evaluate("document.fonts.ready.then(() => Promise.all([document.fonts.load('600 64px Jost'), document.fonts.load('700 64px Jost')]))")
                page.wait_for_timeout(200)
                page.screenshot(path=str(dst), clip={"x": 0, "y": 0, "width": vw, "height": 780})
                page.close()
                if not debug_ref:
                    Image.open(dst).convert("RGB").save(dst.with_suffix(".jpg"), quality=95)
            print(sp["slug"], sp["name_lines"], sp["name_size"], sp["desig_lines"], sp["desig_size"])
        b.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args or None, debug_ref="--ref" in sys.argv)
