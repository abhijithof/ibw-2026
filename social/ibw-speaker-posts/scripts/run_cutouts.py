"""Cut out every picked photo (one model load): photos/picks.json -> photos/<slug>.png -> cutouts/<slug>.png
usage: python scripts/run_cutouts.py [slug ...]   (default: every speaker without a cut-out yet)"""
import json, sys
from pathlib import Path
from PIL import Image, ImageOps
sys.path.insert(0, str(Path(__file__).parent))
import cutout

ROOT = Path(__file__).resolve().parent.parent
speakers = json.loads((ROOT / "data" / "speakers.json").read_text(encoding="utf-8"))
picks = json.loads((ROOT / "photos" / "picks.json").read_text())
slugs = sys.argv[1:] or [s["slug"] for s in speakers if not (ROOT / "cutouts" / f"{s['slug']}.png").exists()]
for slug in slugs:
    p = picks.get(slug)
    if not p:
        print("NO PICK", slug, flush=True)
        continue
    im = ImageOps.exif_transpose(Image.open(ROOT / "photos" / "cand" / p.get("dir", slug) / p["file"])).convert("RGB")
    if p.get("crop"):
        l, t, r, b = p["crop"]
        im = im.crop((round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height)))
    src = ROOT / "photos" / f"{slug}.png"
    im.save(src)
    try:
        cutout.process(slug, src)
    except Exception as e:
        print("FAIL", slug, repr(e)[:200], flush=True)
print("DONE", flush=True)
