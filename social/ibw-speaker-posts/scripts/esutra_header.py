"""Lift the header logos (IBW + "Institutional Forum", E-SUTRA) off the user's finished Kaustubh Dhavse post.
The post is the IIF portrait template at 2x, so the empty template (header removed) rendered at 2x is its exact
background; alpha comes from how far each pixel is from that background.
usage: python scripts/esutra_header.py   -> assets/iif/esutra_left.png, esutra_right.png"""
import re
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
import build as B

REF = B.ROOT / "assets" / "iif" / "kaustubh_ref.png"
BOXES = {"left": (110, 115, 345, 280), "right": (815, 170, 1100, 235)}  # 2x px; /2 = header positions in build.py
FULL = 60  # colour distance from the background that counts as fully opaque

st = B.STYLES["iif_esutra"]
svg = B.strip_template(st["templates"]["portrait"].read_text(encoding="utf-8"), st).replace("<!--TEXT-->", "")
svg = re.sub(st["remove"], "", svg)
svg = svg.replace(*st["card_stroke"], 1)
svg = re.sub(r'<rect x="[\d.]+" y="' + st["pill_y"] + r'"[^>]*/>\n<path [^>]*fill="black"/>\n', "", svg)
tmp = B.ROOT / "assets" / "iif" / "_bg2x.png"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 624, "height": 780}, device_scale_factor=2)
    pg.set_content(f"<html><body style='margin:0;background:#000'>{svg}</body></html>")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(tmp), clip={"x": 0, "y": 0, "width": 624, "height": 780})
    b.close()
bg = np.asarray(Image.open(tmp).convert("RGB")).astype(float)
ref = np.asarray(Image.open(REF).convert("RGB")).astype(float)
tmp.unlink()
for name, (x0, y0, x1, y1) in BOXES.items():
    k, g = ref[y0:y1, x0:x1], bg[y0:y1, x0:x1]
    a = np.clip(np.abs(k - g).max(2) / FULL, 0, 1)
    a[a < 0.08] = 0  # background noise / pattern differences
    f = np.where(a[..., None] > 0, g + (k - g) / np.maximum(a[..., None], 1e-3), 0)
    rgba = np.dstack([np.clip(f, 0, 255), a * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(B.ROOT / "assets" / "iif" / f"esutra_{name}.png")
    print(name, rgba.shape, "max bg diff outside logo", round(float(np.abs(k - g).max(2)[a == 0].max()), 1))
