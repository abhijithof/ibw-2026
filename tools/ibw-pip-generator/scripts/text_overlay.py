"""Template outlined text (red) under generator text (cyan) -> work/overlay_<size>.png"""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generator"))
import template as T
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(device_scale_factor=2)
    for key, t in T.templates().items():
        svg = Path(f"assets/{key}.svg").read_text(encoding="utf-8")
        tail = svg.split("<defs>")[0].split('style="mix-blend-mode:soft-light"')[1]
        ref = "".join(x.replace('fill="white"', 'fill="#f00"') for x in re.findall(r'^<path d="[^"]*" fill="white"/>$', tail, re.M))
        mine = t.svg({"name": "Speaker Name", "designation": "Designation", "company": "Monad Labs"}, embed_font=True)
        mine = mine[mine.index("<text"):].replace('fill="white"', 'fill="#0ff" fill-opacity="0.55"')
        x0 = int(t.x) - 10
        pg.set_viewport_size({"width": t.w - x0, "height": t.h})
        pg.set_content(f"<style>body{{margin:0;background:#000}}</style><svg width='{t.w - x0}' height='{t.h}' viewBox='{x0} 0 {t.w - x0} {t.h}' xmlns='http://www.w3.org/2000/svg'>{ref}{mine}</svg>")
        pg.wait_for_timeout(500); pg.screenshot(path=f"work/overlay_{key}.png")
    b.close()
