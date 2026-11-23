"""Assets for the Future Asset Forum stage (generator/faf.py), from indiablockchainweek.com/future-asset-forum:

- the site's fonts (Bodoni Moda roman + italic, Azeret Mono; latin subsets) -> assets/faf/fonts
- the screensaver's type, set in Chromium with the site's CSS values and scaled to the wall, as
  separate pieces so each can animate in (assets/faf/anim/*.png + anim.json, positions in wall px):
    page 1: the IBW 2026 Conference logo (assets/faf/src/ibw-conference.svg; only its place is used:
            faf.py draws the logo itself from prep/faf_intro.py's layers), "Future" "*Asset*" "Forum"
    page 2: Hosted by Hashed Emergent x Strategic partner Ryllo (assets/faf/src; Hashed Emergent
            is the user's HEML.svg, 10-30)
  Each piece keeps its dark halo (the site's text-shadow), so the type reads over the nebula.

    python -I prep/faf_assets.py        (needs playwright + chromium)
"""
import html
import json
import os
import sys
import urllib.request

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "generator"))
import layout  # noqa: E402

LOGO_DIR = os.path.join(ROOT, "logos_faf")
DIR = os.path.join(ROOT, "assets", "faf")
FONTS = os.path.join(DIR, "fonts")
OUT = os.path.join(DIR, "anim")
SITE = "https://indiablockchainweek.com/_next/static/media/"
FONT_FILES = {"bodoni.woff2": "28f82cd8566a528f-s.p.e52237d5.woff2",
              "bodoni-italic.woff2": "10a4c8eca0b9ce81-s.p.9fd5e68b.woff2",
              "azeret.woff2": "2f059f8bf31de55f-s.p.38faf0fb.woff2"}
W, H = 4608, 1536
PAD = 240             # room around each piece for its halo

# site palette (.faf-root)
VOID, CRIMSON, BONE, RULE = "#050304", "#e32940", "#f2ecea", "rgba(242,236,234,.38)"

CSS = """
@font-face {{ font-family: B; src: url(fonts/bodoni.woff2); font-style: normal; font-weight: 400 900; }}
@font-face {{ font-family: B; src: url(fonts/bodoni-italic.woff2); font-style: italic; font-weight: 400 900; }}
@font-face {{ font-family: M; src: url(fonts/azeret.woff2); font-weight: 300 500; }}
@font-face {{ font-family: S; src: url(fonts/SourceSerifPro-Bold.otf); font-style: normal; font-weight: 700; }}
@font-face {{ font-family: S; src: url(fonts/SourceSerifPro-BoldIt.otf); font-style: italic; font-weight: 700; }}
html, body {{ margin: 0; background: transparent; }}
.stage {{ width: {W}px; height: {H}px; display: flex; flex-direction: column; align-items: center;
         justify-content: center; color: {BONE}; box-sizing: border-box; }}
.p1 {{ gap: 64px; }}                                  /* logo + title, centred */
.p2 {{ padding-bottom: 170px; }}
.mark {{ height: 200px; filter: drop-shadow(0 0 40px rgba(5,3,4,.9)); }}
/* the title: Source Serif Pro Bold (user 10-30: reads better on the wall than the site's Bodoni Moda) */
.wm {{ font-family: S; font-weight: 700; letter-spacing: -.01em; font-size: 320px; line-height: 1;
       display: flex; gap: .24em; }}
.wm span {{ text-shadow: 0 0 150px rgba(5,3,4,.9), 0 0 230px rgba(5,3,4,.75); }}
.wm i {{ color: {CRIMSON}; font-style: italic; }}
/* page 2, as in the site's footer: tracked caps label over each logo, a crimson x between */
.credits {{ display: flex; align-items: center; gap: 200px; }}
.credit {{ display: flex; flex-direction: column; align-items: center; gap: 56px; }}
.lbl {{ font-family: M; font-weight: 500; font-size: 46px; letter-spacing: .24em; text-transform: uppercase;
        color: {BONE}; opacity: .8; text-shadow: 0 0 60px rgba(5,3,4,.95); }}
.logo {{ height: 190px; filter: drop-shadow(0 0 60px rgba(5,3,4,.95)); }}
.logo.ryllo {{ height: 216px; }}
.logo.hashed {{ height: 210px; }}
.x {{ color: {CRIMSON}; font-family: M; font-size: 96px; margin-top: 100px; }}
"""

# the words, editable in the dashboard's edit mode (logos_faf/layout.json): the title one sprite per word,
# *word* in the crimson italic
TEXT = {"title": "Future *Asset* Forum", "lbl1": "Hosted by", "lbl2": "Strategic partner"}

PAGE1 = """<div class="stage p1">
<img class="mark" id="mark" src="src/ibw-conference.svg">
<div class="wm">{WORDS}</div>
</div>"""

PAGE2 = """<div class="stage p2"><div class="credits">
  <div class="credit"><div class="lbl" id="lbl1">{LBL1}</div><img class="logo hashed" id="logo1" src="src/hashed-emergent.svg"></div>
  <div class="x" id="x">&times;</div>
  <div class="credit"><div class="lbl" id="lbl2">{LBL2}</div><img class="logo ryllo" id="logo2" src="src/ryllo.png"></div>
</div></div>"""


def text():
    """The words to set: the design's, with the dashboard's edits; and the record for the dashboard."""
    edits = layout.load(LOGO_DIR)["text"]
    cur = {k: edits.get(k) or v for k, v in TEXT.items()}
    return cur, {k: {"markup": cur[k], "default": v} for k, v in TEXT.items()}


def fetch_fonts():
    os.makedirs(FONTS, exist_ok=True)
    for name, remote in FONT_FILES.items():
        path = os.path.join(FONTS, name)
        if not os.path.exists(path):
            with urllib.request.urlopen(SITE + remote) as r, open(path, "wb") as f:
                f.write(r.read())
        print("font", name, os.path.getsize(path))


def render_page(pg, body, ids, meta):
    html = ("<!doctype html><html><head><meta charset='utf-8'><style>" + CSS.format(W=W, H=H, BONE=BONE,
            CRIMSON=CRIMSON) + "</style></head><body>" + body + "</body></html>")
    path = os.path.join(DIR, "_page.html")
    with open(path, "w", encoding="utf8") as f:
        f.write(html)
    pg.goto("file:///" + path.replace("\\", "/"))
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(600)
    for i in ids:
        # each piece alone, with room for its halo
        pg.evaluate("""id => document.querySelectorAll('[id]').forEach(e => {
            e.style.visibility = (e.id === id || e.contains(document.getElementById(id))) ? 'visible' : 'hidden';
            if (e.id === id) e.querySelectorAll('*').forEach(c => c.style.visibility = 'visible'); })""", i)
        b = pg.locator(f"#{i}").bounding_box()
        x0, y0 = max(0, b["x"] - PAD), max(0, b["y"] - PAD)
        x1, y1 = min(W, b["x"] + b["width"] + PAD), min(H, b["y"] + b["height"] + PAD)
        png = os.path.join(OUT, f"{i}.png")
        pg.screenshot(path=png, clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}, omit_background=True)
        im = np.asarray(Image.open(png).convert("RGBA"))
        ys, xs = np.where(im[..., 3] > 0)
        cx0, cx1, cy0, cy1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        Image.fromarray(im[cy0:cy1, cx0:cx1]).save(png)
        meta[i] = {"file": f"anim/{i}.png", "cx": round(x0 + (cx0 + cx1) / 2, 1), "cy": round(y0 + (cy0 + cy1) / 2, 1),
                   "box": [round(b["x"], 1), round(b["y"], 1), round(b["width"], 1), round(b["height"], 1)]}
    os.remove(path)


def render_text():
    os.makedirs(OUT, exist_ok=True)
    cur, record = text()
    words = layout.words(cur["title"])
    spans = "".join(f'<span id="w{i + 1}">{"<i>" if it else ""}{html.escape(w)}{"</i>" if it else ""}</span>'
                    for i, (w, it) in enumerate(words))
    page1 = PAGE1.format(WORDS=spans)
    page2 = PAGE2.format(LBL1=html.escape(cur["lbl1"].replace("*", "")), LBL2=html.escape(cur["lbl2"].replace("*", "")))
    meta = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        render_page(pg, page1, ["mark"] + [f"w{i + 1}" for i in range(len(words))], meta)
        render_page(pg, page2, ["lbl1", "logo1", "x", "lbl2", "logo2"], meta)
        b.close()
    with open(os.path.join(DIR, "anim.json.tmp"), "w") as f:
        json.dump(meta, f, indent=1)
    os.replace(os.path.join(DIR, "anim.json.tmp"), os.path.join(DIR, "anim.json"))
    for f in os.listdir(OUT):           # words left over from a longer title
        if f[0] == "w" and f[1:-4].isdigit() and f.endswith(".png") and int(f[1:-4]) > len(words):
            os.remove(os.path.join(OUT, f))
    with open(os.path.join(DIR, "text.json"), "w", encoding="utf-8") as f:
        json.dump(record, f, indent=1, ensure_ascii=False)
    for k, v in meta.items():
        print(k, v["cx"], v["cy"], v["box"])


if __name__ == "__main__":       # --text-only is accepted (everything here is text)
    os.makedirs(DIR, exist_ok=True)
    fetch_fonts()
    render_text()
