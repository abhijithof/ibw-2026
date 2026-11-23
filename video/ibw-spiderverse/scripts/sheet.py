"""python sheet.py start end step out.png [cols] - labelled contact sheet of work/frames."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
W = Path(__file__).resolve().parent.parent / "work"
a, b, st, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 4
src = sys.argv[6] if len(sys.argv) > 6 else "frames"
idx = list(range(a, b + 1, st))
tw, th = 424, 232
rows = (len(idx) + cols - 1) // cols
S = Image.new("RGB", (cols * tw, rows * th))
fnt = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
for k, n in enumerate(idx):
    im = Image.open(W / src / f"{n:05d}.png").convert("RGB").resize((tw, th))
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 70, 22), fill="black"); d.text((4, 1), str(n), fill="yellow", font=fnt)
    S.paste(im, ((k % cols) * tw, (k // cols) * th))
S.save(W / out)
