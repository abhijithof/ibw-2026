"""Fit the IIF session title's Jost weight + tracking: the generator's own wall vs the Figma file, title area only.

    python scripts/calibrate_iif_title.py [layout key]   (default iif/one)
"""
import base64
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import layouts as L  # noqa: E402
import template as T  # noqa: E402

key = sys.argv[1] if len(sys.argv) > 1 else "iif/one"
FONT = base64.b64encode(T.FONT_FILE.read_bytes()).decode()
CSS = f"<style>@font-face{{font-family:'{T.FONT_FAMILY}';src:url(data:font/ttf;base64,{FONT})}}html,body{{margin:0;background:#000}}svg{{display:block}}</style>"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 2304, "height": 960}, device_scale_factor=1)
    x1, y1, x2, y2 = (int(v) for v in L.layout(key).box)
    clip = {"x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1}

    def shot(svg):
        pg.set_content(CSS + svg)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(60)
        return np.asarray(Image.open(io.BytesIO(pg.screenshot(clip=clip))).convert("L")).astype(float)

    ref = shot((L.LAYOUT_DIR / f"{key}.svg").read_text(encoding="utf-8"))
    res = []
    for wt in range(540, 611, 10):
        for tr in np.arange(-0.01, 0.0151, 0.0025):
            L.SESSION_STYLE["iif"] = (wt, round(float(tr), 4))
            L.LAYOUT_CACHE.clear()
            im = shot(L.layout(key).svg({"title": L.SAMPLE_TITLE}, [], {}))
            res.append((np.abs(im - ref).mean(), wt, round(float(tr), 4)))
    res.sort()
    for r in res[:6]:
        print(r)
    b.close()
