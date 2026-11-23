"""Fit Jost weight/size/baseline to the template's outlined text boxes."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64
font = "data:font/ttf;base64," + base64.b64encode(Path("assets/Jost-VariableFont_wght.ttf").read_bytes()).decode()
targets = {
 "small":  {"name": [453.25, 85.68, 524.98, 55.87], "desig": [455.21, 178.22, 260.43, 52.36], "org": [452.49, 295.38, 215.05, 34.76]},
 "medium": {"name": [521.41, 126.03, 466.65, 49.66], "desig": [523.33, 210.05, 241.82, 48.62], "org": [520.77, 330.52, 195.49, 31.6]},
 "large":  {"name": [674.75, 123.78, 744.15, 79.2], "desig": [676.79, 253.72, 350.07, 67.9], "org": [673.41, 420.09, 273.69, 44.24]},
}
texts = {"name": "SPEAKER NAME", "desig": "Designation", "org": "Monad Labs"}
html = f"""<style>@font-face{{font-family:J;src:url('{font}')}}</style><canvas id=c></canvas>
<script>window.m=(t,w,s)=>{{const x=document.getElementById('c').getContext('2d');x.font=`${{w}} ${{s}}px J`;const r=x.measureText(t);
return [r.actualBoundingBoxLeft,r.actualBoundingBoxAscent,r.actualBoundingBoxLeft+r.actualBoundingBoxRight,r.actualBoundingBoxAscent+r.actualBoundingBoxDescent]}}</script>
<div style="font-family:J">.</div>"""
out = {}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.set_content(html); pg.wait_for_timeout(500)
    pg.evaluate("document.fonts.load('400 20px J')"); pg.wait_for_timeout(500)
    for size, tg in targets.items():
        out[size] = {}
        for k, (x, y, w, h) in tg.items():
            best = None
            for wt in range(100, 901, 10):
                l, a, ww, hh = pg.evaluate("([t,w])=>m(t,w,100)", [texts[k], wt])
                s = 100 * h / hh            # size from height
                err = abs(ww * s / 100 - w)
                if best is None or err < best[0]:
                    best = (err, wt, s, l * s / 100, a * s / 100)
            err, wt, s, l, a = best
            out[size][k] = {"weight": wt, "size": round(s, 2), "x": round(x + l, 2), "baseline": round(y + a, 2), "werr": round(err, 2)}
    b.close()
print(json.dumps(out, indent=1)); Path("assets/layout_fit.json").write_text(json.dumps(out, indent=1))
