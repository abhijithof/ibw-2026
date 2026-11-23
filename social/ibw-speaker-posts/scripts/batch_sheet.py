"""Review sheet of a set of posts: python scripts/batch_sheet.py <out.jpg> <slug:style> ..."""
import sys
from PIL import Image
out, items = sys.argv[1], sys.argv[2:]
cols, tw = 4, 400
tiles = []
for it in items:
    slug, style = (it.split(":") + ["ibw"])[:2]
    for kind in ("portrait", "square"):
        sub = kind if style == "ibw" else f"{style}_{kind}"
        im = Image.open(f"out/{sub}/{slug}-{kind}.jpg")
        im.thumbnail((tw, 500))
        tiles.append(im)
rows = (len(tiles) + cols - 1) // cols
s = Image.new("RGB", (cols * tw, rows * 500), "white")
for i, t in enumerate(tiles):
    s.paste(t, ((i % cols) * tw, (i // cols) * 500))
s.save(out, quality=85)
