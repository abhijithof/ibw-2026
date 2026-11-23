"""Solve letter-spacing + x per text element by rendering in Chromium and matching the template's ink box."""
import io, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generator"))
import template as T
texts = {"name": "SPEAKER NAME", "desig": "Designation", "org": "Monad Labs"}
fit = json.loads(Path("assets/layout_fit.json").read_text())
SC = 4
def ink(pg, w, h, inner):
    pg.set_viewport_size({"width": w, "height": h})
    pg.set_content(f"<style>{T.font_css()}body{{margin:0;background:#000}}</style><svg width='{w}' height='{h}' xmlns='http://www.w3.org/2000/svg'>{inner}</svg>")
    pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(120)
    a = np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("L")) > 100
    ys, xs = np.where(a)
    return xs.min() / SC, ys.min() / SC, (xs.max() + 1) / SC, (ys.max() + 1) / SC
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(device_scale_factor=SC)
    for key, t in T.templates().items():
        svg = Path(f"assets/{key}.svg").read_text(encoding="utf-8")
        tail = svg.split("<defs>")[0].split('style="mix-blend-mode:soft-light"')[1]
        refs = re.findall(r'^<path d="[^"]*" fill="white"/>$', tail, re.M)
        W = t.w + 200
        for k, ref in zip(texts, refs):
            rx0, ry0, rx1, ry1 = ink(pg, W, t.h, ref)
            f = fit[key][k]; wt = T.WEIGHTS[key][k]; size = f["size"]
            def mk(ls, x=f["x"], y=f["baseline"], s=size):
                return f"<text x='{x}' y='{y}' font-family='{T.FONT_FAMILY}' font-weight='{wt}' font-size='{s}' letter-spacing='{ls}' fill='#fff'>{texts[k]}</text>"
            # size from ink height
            a = ink(pg, W, t.h, mk(0)); size = size * (ry1 - ry0) / (a[3] - a[1])
            a0 = ink(pg, W, t.h, mk(0, s=size)); a1 = ink(pg, W, t.h, mk(-1, s=size))
            per = (a0[2] - a0[0]) - (a1[2] - a1[0])
            ls = -((a0[2] - a0[0]) - (rx1 - rx0)) / per
            a2 = ink(pg, W, t.h, mk(ls, s=size))
            f.update(size=round(size, 3), tracking=round(ls / size, 5), x=round(f["x"] + rx0 - a2[0], 3), baseline=round(f["baseline"] + ry1 - a2[3], 3) if k != "desig" else round(f["baseline"] + ry0 - a2[1], 3))
            print(key, k, f)
    b.close()
Path("assets/layout_fit.json").write_text(json.dumps(fit, indent=1))
