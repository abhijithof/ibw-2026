"""Pixel IoU of template outlined text vs Jost <text> for weight candidates."""
import base64, json, re, io
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
font = "data:font/ttf;base64," + base64.b64encode(Path("assets/Jost-VariableFont_wght.ttf").read_bytes()).decode()
fit = json.loads(Path("assets/layout_fit.json").read_text())
texts = {"name": "SPEAKER NAME", "desig": "Designation", "org": "Monad Labs"}
def top_paths(svg):
    body = svg.split("<defs>")[0]
    tail = body.split('style="mix-blend-mode:soft-light"')[1]  # everything after the diamond border
    return re.findall(r'^<path d="[^"]*" fill="white"/>$', tail, re.M)
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(device_scale_factor=2)
    for size in fit:
        svg = Path(f"assets/{size}.svg").read_text(encoding="utf-8")
        W, H = re.search(r'width="(\d+)" height="(\d+)"', svg).groups()
        paths = top_paths(svg)
        pg.set_viewport_size({"width": int(W), "height": int(H)})
        def shot(inner):
            pg.set_content(f"<style>@font-face{{font-family:J;src:url('{font}')}}body{{margin:0;background:#000}}</style><svg width='{W}' height='{H}' xmlns='http://www.w3.org/2000/svg'>{inner}</svg>")
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
            return np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("L")) > 128
        res[size] = {}
        for k, path in zip(["name", "desig", "org"], paths):
            ref = shot(path); f = fit[size][k]; best = None
            for wt in range(150, 701, 10):
                for ls in (0,):
                    m = shot(f"<text x='{f['x']}' y='{f['baseline']}' font-family='J' font-weight='{wt}' font-size='{f['size']}' fill='#fff'>{texts[k]}</text>")
                    iou = -abs(int(m.sum()) - int(ref.sum())) / ref.sum()  # ink-area match (robust to sub-px offsets)
                    if best is None or iou > best[0]: best = (iou, wt)
            res[size][k] = best; print(size, k, best, flush=True)
    b.close()
