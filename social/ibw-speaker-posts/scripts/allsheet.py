"""Contact sheet of every candidate file for one or more people: out/review/all_<slug>.jpg"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
ROOT = Path(__file__).resolve().parent.parent
for slug in sys.argv[1:]:
    files = sorted((ROOT / "photos" / "cand" / slug).glob("[0-9][0-9]*.*"))
    th, cols = 260, 6
    tiles = []
    for f in files:
        try:
            im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        except Exception:
            continue
        size = im.size
        im.thumbnail((th - 4, th - 20))
        t = Image.new("RGB", (th, th), "white")
        t.paste(im, (2, 0))
        ImageDraw.Draw(t).text((3, th - 17), f"{f.name} {size[0]}x{size[1]}", fill="red")
        tiles.append(t)
    rows = (len(tiles) + cols - 1) // cols
    s = Image.new("RGB", (cols * th, rows * th), "white")
    for i, t in enumerate(tiles):
        s.paste(t, ((i % cols) * th, (i // cols) * th))
    s.save(ROOT / "out" / "review" / f"all_{slug}.jpg", quality=82)
