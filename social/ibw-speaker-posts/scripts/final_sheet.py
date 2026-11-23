"""Grid of rendered posts for review: out/review/final_<kind>_NN.jpg (12 per sheet)."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
kind = sys.argv[1] if len(sys.argv) > 1 else "portrait"
sp = json.loads((ROOT / "data" / "speakers.json").read_text(encoding="utf-8"))
files = [ROOT / "out" / kind / f"{s['slug']}-{kind}.jpg" for s in sp]
files = [f for f in files if f.exists()]
tw = 360
for n in range(0, len(files), 12):
    tiles = []
    for f in files[n:n + 12]:
        im = Image.open(f)
        im = im.resize((tw, round(im.height * tw / im.width)))
        ImageDraw.Draw(im).text((6, 4), f.stem, fill="yellow")
        tiles.append(im)
    th = tiles[0].height
    s = Image.new("RGB", (4 * tw, 3 * th), "white")
    for i, t in enumerate(tiles):
        s.paste(t, ((i % 4) * tw, (i // 4) * th))
    s.save(ROOT / "out" / "review" / f"final_{kind}_{n // 12 + 1:02d}.jpg", quality=85)
print("sheets:", (len(files) + 11) // 12)
