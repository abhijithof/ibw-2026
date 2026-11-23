"""Jost weights for the IIF walls' card text and session title: ink-area match against the outlined Figma samples.

    python scripts/calibrate_iif.py
"""
import base64
import io
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import layouts as L  # noqa: E402
import template as T  # noqa: E402

FONT = "data:font/ttf;base64," + base64.b64encode(T.FONT_FILE.read_bytes()).decode()
SAMPLES = {"name": "SPEAKER NAME", "desig": "Designation", "org": "Monad Labs", "title": L.SAMPLE_TITLE}


def samples(svg):
    """-> {kind: outlined path fragment} for the first card's text and the session title."""
    g = re.search(r'<g clip-path="url\(#clip0_[^"]*\)">', svg)
    spans, _ = L.children(svg, g.end())
    frags = [svg[a:b] for a, b in spans]
    card = next(L.elem_bbox(f) for f in frags if re.match(r'<g filter="url\(#filter\d+_ii_', f))
    texts = sorted((f for f in frags if f.startswith("<path") and f.rstrip().endswith('fill="white"/>')
                    and (b := L.elem_bbox(f)) and card[1] <= (b[1] + b[3]) / 2 <= card[3] and b[0] > (card[0] + card[2]) / 2
                    and b[0] < card[2] + 400), key=lambda f: L.elem_bbox(f)[1])
    box = next(f for f in frags if re.match(r'<g filter="url\(#filter\d+_d_', f))
    sub, _ = L.children(box, box.index(">") + 1)
    out = dict(zip(("name", "desig", "org"), texts))
    out["title"] = box[sub[-1][0]:sub[-1][1]]
    return out


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(device_scale_factor=2)
        for key in ("one", "four", "two_screen", "four_screen"):
            svg = (L.LAYOUT_DIR / "iif" / f"{key}.svg").read_text(encoding="utf-8")
            w, h = map(int, re.search(r'width="(\d+)" height="(\d+)"', svg).groups())
            pg.set_viewport_size({"width": w, "height": h})

            def shot(inner):
                pg.set_content(f"<style>@font-face{{font-family:J;src:url('{FONT}')}}body{{margin:0;background:#000}}</style>"
                               f"<svg width='{w}' height='{h}' xmlns='http://www.w3.org/2000/svg'>{inner}</svg>")
                pg.evaluate("document.fonts.ready")
                pg.wait_for_timeout(120)
                return np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("L")) > 128

            res = {}
            for kind, frag in samples(svg).items():
                ref = shot(frag.replace('fill="white"', 'fill="#fff"'))
                bb = L.elem_bbox(frag)
                text = SAMPLES[kind]
                best = None
                for wt in range(300, 701, 10):
                    l, t, r, btm = T.ink_box(text, wt, True)
                    fs = (bb[3] - bb[1]) / (btm - t)
                    tr = ((bb[2] - bb[0]) / fs - (r - l)) / (len(text) - 1)
                    base = bb[1] + (T.ink_extent(text, wt, True)[2] - t) * fs
                    m = shot(f"<text x='{bb[0] - l * fs:.2f}' y='{base:.2f}' font-family='J' font-weight='{wt}' font-size='{fs:.3f}' "
                             f"letter-spacing='{tr * fs:.3f}' fill='#fff'>{text}</text>")
                    score = abs(int(m.sum()) - int(ref.sum())) / ref.sum()
                    if best is None or score < best[0]:
                        best = (score, wt, round(fs, 2), round(tr, 4))
                res[kind] = best[1:]
            print(key, res, flush=True)
        b.close()


if __name__ == "__main__":
    main()
