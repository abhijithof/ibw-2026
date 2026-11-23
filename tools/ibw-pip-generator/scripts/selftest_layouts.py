"""Rebuild each wall layout with the sample photo + sample text and diff against the original Figma SVG."""
import base64, io, sys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generator"))
import template as T, layouts as L
href = "data:image/png;base64," + base64.b64encode(Path("work/sample_large.png").read_bytes()).decode()
meta = {"size": list(T.SAMPLE_PX), "face": list(T.SAMPLE_FACE)}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(device_scale_factor=0.5, viewport={"width": 4608, "height": 1536})
    for key in ["keynote", "two", "three", "four"]:
        l = L.layout(key)
        sps = [{"id": f"s{i}", "name": "Speaker Name", "designation": "Designation", "company": "Monad Labs"} for i in range(len(l.slots))]
        mine = l.svg({"title": "Registration & Networking"}, sps, {s["id"]: (href, meta) for s in sps}, embed_font=True)
        orig = (L.LAYOUT_DIR / f"{key}.svg").read_text(encoding="utf-8")
        shots = []
        for s in (orig, mine):
            pg.set_content(f"<style>body{{margin:0;background:#000}}</style>{s}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(800)
            shots.append(np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("RGB")).astype(int))
        d = np.abs(shots[0] - shots[1]).max(-1)
        print(key, "mean diff", d.mean().round(3), "px>60", int((d > 60).sum()))
        Image.fromarray(np.vstack(shots).astype(np.uint8)).save(f"work/layout_{key}.jpg")
        Image.fromarray(np.clip(d * 3, 0, 255).astype(np.uint8)).save(f"work/layout_{key}_diff.png")
    b.close()
