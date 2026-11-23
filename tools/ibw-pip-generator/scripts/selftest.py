"""Render each template with the sample photo through generator/template.py and diff against the original SVG."""
import base64, io, sys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generator"))
import template as T
sp = {"name": "Speaker Name", "designation": "Designation", "company": "Monad Labs"}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(device_scale_factor=2)
    for key, t in T.templates().items():
        href = "data:image/png;base64," + base64.b64encode(Path("work/sample_large.png").read_bytes()).decode()
        meta = {"size": list(T.SAMPLE_PX), "face": list(T.SAMPLE_FACE)}
        mine = t.svg(sp, href, t.place(meta), embed_font=True)
        orig = Path(f"assets/{key}.svg").read_text(encoding="utf-8")
        pg.set_viewport_size({"width": t.w, "height": t.h}); shots = []
        for s in (orig, mine):
            pg.set_content(f"<style>body{{margin:0}}</style>{s}"); pg.wait_for_timeout(600)
            shots.append(np.asarray(Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA")).astype(int))
        d = np.abs(shots[0] - shots[1])
        D = int(t.d * 2)
        print(key, "diamond diff", d[:, :D].mean().round(3), "text diff", d[:, D:].mean().round(3), "text px>40", int((d[:, D:].max(-1) > 40).sum()))
        bg = Image.new("RGBA", (t.w * 2, t.h * 4), (60, 60, 60, 255))
        bg.alpha_composite(Image.fromarray(shots[0].astype(np.uint8)), (0, 0)); bg.alpha_composite(Image.fromarray(shots[1].astype(np.uint8)), (0, t.h * 2))
        bg.convert("RGB").save(f"work/selftest_{key}.jpg")
    b.close()
