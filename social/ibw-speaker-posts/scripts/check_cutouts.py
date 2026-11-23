"""Flag cut-outs that are black & white, missing a face, or low resolution for their on-card size."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
for s in json.loads((ROOT / "data" / "speakers.json").read_text(encoding="utf-8")):
    png = ROOT / "cutouts" / f"{s['slug']}.png"
    if not png.exists():
        print("MISSING", s["slug"]); continue
    meta = json.loads(png.with_suffix(".json").read_text())
    a = np.asarray(Image.open(png).convert("RGBA")).astype(float)
    m = a[..., 3] > 200
    rgb = a[..., :3][m]
    sat = (rgb.max(1) - rgb.min(1)).mean()
    flags = []
    if sat < 12: flags.append(f"GRAYSCALE(sat={sat:.1f})")
    if not meta["face"]: flags.append("NO FACE")
    elif meta["face"][2] < 260: flags.append(f"small face {meta['face'][2]}px")
    if flags: print(s["slug"], *flags)
print("checked")
