"""Fit Jost weight / size / tracking for the session-box text against the outlined Figma text."""
import io, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generator"))
import template as T, layouts as L

key = sys.argv[1] if len(sys.argv) > 1 else "keynote"
l = L.layout(key)
svg = (L.LAYOUT_DIR / f"{key}.svg").read_text(encoding="utf-8")
grp = re.search(r'<g filter="url\(#' + l.filter_id + r'\)">.*?</g>', svg, re.S).group(0)
tp = re.findall(r'<path d="[^"]+" fill="white"/>', grp)[0]
x1, y1, x2, y2 = l.text_box
pad = 10
vb = f"{x1 - pad} {y1 - pad} {x2 - x1 + 2 * pad} {y2 - y1 + 2 * pad}"
W, H = int(x2 - x1 + 2 * pad), int(y2 - y1 + 2 * pad)
css = f"<style>{T.font_css()}body{{margin:0;background:#000}}</style>"
def doc(inner): return f'{css}<svg width="{W}" height="{H}" viewBox="{vb}" xmlns="http://www.w3.org/2000/svg"><rect x="-9999" y="-9999" width="99999" height="99999" fill="black"/>{inner}</svg>'
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(device_scale_factor=2, viewport={"width": W, "height": H})
    def shot(inner):
        pg.set_content(doc(inner)); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(50)
        return np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("L")).astype(float)
    def ink(a):
        ys, xs = np.nonzero(a > 128); return xs.min(), ys.min(), xs.max(), ys.max(), (a / 255).sum()
    def score(im, ref):
        a, r = ink(im), ink(ref)
        # align ink boxes, then pixel diff
        dx, dy = r[0] - a[0], r[3] - a[3]
        sh = np.roll(np.roll(im, int(dy), 0), int(dx), 1)
        return np.abs(sh - ref).mean() + abs((a[2]-a[0]) - (r[2]-r[0])) * 0.3 + abs((a[3]-a[1]) - (r[3]-r[1])) * 0.3
    ref = shot(tp)
    print("ref ink", ink(ref))
    best = []
    for wt in (550, 562, 575, 587, 600):
        for size in np.arange(47, 48.1, 0.25) * (l.session_size / 53.49):
            for tr in (0, 0.005, 0.01, 0.015):
                t = f'<text x="{x1}" y="{y2}" font-family="{T.FONT_FAMILY}" font-weight="{wt}" font-size="{size:.2f}" letter-spacing="{tr * size:.3f}" fill="white">REGISTRATION &amp; NETWORKING</text>'
                im = shot(t)
                best.append((score(im, ref), wt, round(float(size), 2), tr))
    best.sort()
    for r in best[:8]: print(r)
    b.close()
