"""Build the Institutional Forum reel's assets from assets/forum/src (taken from
indiablockchainweek.com/institutional-forum): text sprites, brand logos, the world-map land mask
and the optional background pattern.

Text is rendered by Chromium with the site's own fonts (Georgia, Archivo), so kerning, italics and
letter-spacing match the website. Run again after changing TEXT below. Text edited in the dashboard's
edit mode (logos_forum/layout.json) replaces the words of TEXT_EDIT's groups, keeping their style.

    python -I prep/forum_assets.py               (needs playwright + its Chromium)
    python -I prep/forum_assets.py --text-only   just the text (what the dashboard runs after a text edit)
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "generator"))
import layout  # noqa: E402

DIR = os.path.join(ROOT, "assets", "forum")
LOGO_DIR = os.path.join(ROOT, "logos_forum")
SRC = os.path.join(DIR, "src")
OUT = os.path.join(DIR, "text")

CREAM, GOLD, SAGE = "#f4f1e8", "#c8a86b", "#8aa493"
SERIF = "font-family:G; letter-spacing:-0.02em"
CAPS = "font-family:A; font-weight:600; text-transform:uppercase"

# group -> (css, [(text, extra css)])  - each item becomes one sprite, laid out on one line
TEXT = {
    "intro_title": (f"{SERIF}; font-size:236px; color:{CREAM}",
                    [("IBW", ""), ("Institutional", "font-style:italic"), ("Forum", ""), ("2026", "")]),
    "intro_meta": (f"{CAPS}; font-size:44px; letter-spacing:0.24em; color:{CREAM}",
                   [("1–2 November 2026", ""), ("•", f"color:{GOLD}"), ("Fairmont Mumbai", "")]),
    # the partners page heading, in the title's serif (italic accent, like "Institutional")
    "partners_title": (f"{SERIF}; font-size:150px; color:{CREAM}",
                       [("Partners", "font-style:italic")]),
    "out_title": (f"{SERIF}; font-size:176px; color:{CREAM}",
                  [("IBW", ""), ("Institutional", "font-style:italic"), ("Forum", ""), ("2026", "")]),
    "out_hosted": (f"{CAPS}; font-size:36px; letter-spacing:0.34em; color:{SAGE}", [("Hosted by", "")]),
    "out_partner": (f"{CAPS}; font-size:36px; letter-spacing:0.34em; color:{SAGE}", [("Strategic partner", "")]),
    # eSutra's wordmark until their logo file is supplied (assets/forum/esutra.png replaces it)
    "partner_word": (f"{SERIF}; font-size:150px; color:{CREAM}", [("eSutra", "")]),
}
# editable in the dashboard: how a group's words are split into sprites ("words": one per word, *word*
# italic; "phrases": runs between gold bullets; "one": a single run)
TEXT_EDIT = {"intro_title": "words", "intro_meta": "phrases", "partners_title": "words", "out_title": "words",
             "out_hosted": "one", "out_partner": "one"}


def to_markup(gid):
    items = TEXT[gid][1]
    if TEXT_EDIT[gid] == "words":
        return layout.to_markup([(t, "italic" in extra) for t, extra in items])
    return " ".join(t for t, _ in items)


def from_markup(gid, markup):
    kind = TEXT_EDIT[gid]
    if kind == "words":
        return [(w, "font-style:italic" if it else "") for w, it in layout.words(markup)]
    if kind == "phrases":
        markup = markup.replace("*", "").replace("|", "•")      # | is easier to type than the bullet
        return [(ph, f"color:{GOLD}" if ph == "•" else "") for ph in layout.phrases(markup)]
    return [(" ".join(markup.replace("*", "").split()), "")]


def apply_edits():
    """TEXT with the dashboard's text edits; returns {group: (current markup, design markup)}."""
    edits = layout.load(LOGO_DIR)["text"]
    marks = {}
    for gid in TEXT_EDIT:
        default = to_markup(gid)
        if edits.get(gid) and edits[gid] != default:
            TEXT[gid] = (TEXT[gid][0], from_markup(gid, edits[gid]))
        marks[gid] = {"markup": to_markup(gid), "default": default}
    return marks


def font_url(name):
    return "file:///" + os.path.join(DIR, "fonts", name).replace("\\", "/")


def page_html():
    css = f"""
    @font-face {{ font-family:G; src:url('{font_url("Georgia.ttf")}'); font-style:normal; }}
    @font-face {{ font-family:G; src:url('{font_url("GeorgiaItalic.ttf")}'); font-style:italic; }}
    @font-face {{ font-family:A; src:url('{font_url("Archivo-SemiBold.ttf")}'); font-weight:600; }}
    html, body {{ margin:0; background:transparent; }}
    .g {{ position:absolute; left:0; width:4608px; text-align:center; white-space:nowrap; line-height:1.3; }}
    .w {{ display:inline-block; padding:0.12em 0.18em; margin:0 -0.18em; }}
    """
    body, y = [], 20
    for gid, (gcss, items) in TEXT.items():
        spans = []
        for i, (txt, extra) in enumerate(items):
            spans.append(f'<span class="w" id="{gid}-{i}" style="{extra}">{txt}</span>')
        body.append(f'<div class="g" style="top:{y}px; {gcss}">{" ".join(spans)}</div>')
        y += 400
    return f"<html><head><style>{css}</style></head><body>{''.join(body)}</body></html>", y


def render_text():
    os.makedirs(OUT, exist_ok=True)
    html, height = page_html()
    path = os.path.join(DIR, "_text.html")
    with open(path, "w", encoding="utf8") as f:
        f.write(html)
    meta = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 4608, "height": height})
        pg.goto("file:///" + path.replace("\\", "/"))
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(500)
        ids = [f"{g}-{i}" for g, (_, items) in TEXT.items() for i in range(len(items))]
        for sid in ids:
            # each sprite alone (italic overhangs would otherwise leak into neighbours)
            pg.evaluate("id => document.querySelectorAll('.w').forEach(e => e.style.visibility = e.id === id ? 'visible' : 'hidden')", sid)
            box = pg.locator(f"#{sid}").bounding_box()
            png = os.path.join(OUT, f"{sid}.png")
            pg.locator(f"#{sid}").screenshot(path=png, omit_background=True)
            im = np.asarray(Image.open(png).convert("RGBA"))
            ys, xs = np.where(im[..., 3] > 0)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            Image.fromarray(im[y0:y1, x0:x1]).save(png)
            g = sid.rsplit("-", 1)[0]
            meta.setdefault(g, []).append({"file": f"text/{sid}.png", "x": box["x"] + int(x0), "y": box["y"] + int(y0),
                                           "w": int(x1 - x0), "h": int(y1 - y0)})
        b.close()
    os.remove(path)
    # positions relative to each group's ink-box centre
    for g, items in meta.items():
        gx0 = min(i["x"] for i in items)
        gx1 = max(i["x"] + i["w"] for i in items)
        gy0 = min(i["y"] for i in items)
        gy1 = max(i["y"] + i["h"] for i in items)
        cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
        for i in items:
            i["dx"] = round(i.pop("x") + i["w"] / 2 - cx, 2)
            i["dy"] = round(i.pop("y") + i["h"] / 2 - cy, 2)
        meta[g] = {"w": round(gx1 - gx0, 1), "h": round(gy1 - gy0, 1), "items": items}
    return meta


def render_svgs():
    """Brand logos (India Blockchain Week 2026 stacked logo, Hashed Emergent) as large trimmed PNGs."""
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2400, "height": 1200})
        for name, width in [("logo-colored", 2400), ("ibw-full", 2400), ("hashed", 2000)]:
            src = os.path.join(SRC, f"{name}.svg")
            html = os.path.join(SRC, "_svg.html")
            with open(html, "w") as f:
                f.write(f"<html><body style='margin:0;background:transparent'>"
                        f"<img id=i src='{name}.svg' style='width:{width}px;display:block'></body></html>")
            pg.goto("file:///" + html.replace("\\", "/"))
            pg.wait_for_timeout(300)
            png = os.path.join(DIR, f"{name}.png")
            pg.locator("#i").screenshot(path=png, omit_background=True)
            os.remove(html)
            im = np.asarray(Image.open(png).convert("RGBA"))
            ys, xs = np.where(im[..., 3] > 2)
            Image.fromarray(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).save(png)
            out[name] = f"{name}.png"
        b.close()
    return out


def land_mask():
    """Land areas of the site's dotted world map (arcs and city glows removed), plus the city nodes."""
    im = cv2.imread(os.path.join(SRC, "world-map.jpg")).astype(np.float32)
    g = im.mean(2)
    d = cv2.GaussianBlur(g, (0, 0), 3)
    land = (d > 40).astype(np.uint8)
    land = cv2.morphologyEx(land, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    land = cv2.morphologyEx(land, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    cv2.imwrite(os.path.join(DIR, "land.png"), land * 255)
    # city glows: bright local maxima; the brightest (gold) one is Mumbai
    b = cv2.GaussianBlur(g, (0, 0), 6)
    peaks = (b == cv2.dilate(b, np.ones((41, 41)))) & (b > np.percentile(b, 99.7))
    ys, xs = np.where(peaks)
    nodes = sorted(((float(b[y, x]), int(x), int(y)) for y, x in zip(ys, xs)), reverse=True)
    return {"size": [im.shape[1], im.shape[0]], "hub": nodes[0][1:], "cities": [n[1:] for n in nodes[1:]]}


def render_pattern():
    """The forum site's geometric background pattern (src/bg-pattern.svg, white lines with its own
    gradient) at output width, centre-cropped to 4608 x 1536, stored as an alpha map."""
    html = os.path.join(SRC, "_pattern.html")
    with open(html, "w") as f:
        f.write("<html><body style='margin:0;background:transparent'>"
                "<img id=i src='bg-pattern.svg' style='width:4608px;display:block'></body></html>")
    png = os.path.join(DIR, "pattern.png")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 4608, "height": 2200})
        pg.goto("file:///" + html.replace("\\", "/"))
        pg.wait_for_timeout(800)
        pg.locator("#i").screenshot(path=png, omit_background=True)
        b.close()
    os.remove(html)
    a = np.asarray(Image.open(png).convert("RGBA"))[..., 3]
    y0 = (a.shape[0] - 1536) // 2
    Image.fromarray(a[y0:y0 + 1536]).save(png)
    return "pattern.png"


def main():
    marks = apply_edits()
    path = os.path.join(DIR, "forum.json")
    if "--text-only" in sys.argv:
        with open(path) as f:
            meta = json.load(f)
        meta["text"] = render_text()
    else:
        meta = {"text": render_text(), "logos": render_svgs(), "map": land_mask(), "pattern": render_pattern()}
    meta["text_edit"] = marks
    with open(path + ".tmp", "w") as f:
        json.dump(meta, f, indent=1)
    os.replace(path + ".tmp", path)
    print("text groups:", ", ".join(f"{k} {v['w']:.0f}x{v['h']:.0f}" for k, v in meta["text"].items()))
    print("map:", meta["map"])


if __name__ == "__main__":
    main()
