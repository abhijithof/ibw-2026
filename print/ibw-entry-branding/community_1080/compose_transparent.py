# Logos-only variant: same 8x5 grid as compose.py, transparent 1920x1080, grid centred vertically.
import glob, math
from PIL import Image
W, H, SS = 1920, 1080, 2
logos = [Image.open(f) for f in sorted(glob.glob('work/logos/*.png'))]
COLS, CW = 8, (W - 2 * 110) / 8
ROWS = math.ceil(len(logos) / COLS)
RH = 180
TOP = H / 2 - (ROWS - 1) / 2 * RH
AREA, MAXW, MAXH = 8400, 186, 98
cv = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
for i, lg in enumerate(logos):
    r, c = divmod(i, COLS)
    n_row = min(COLS, len(logos) - r * COLS)
    cx = W / 2 + (c - (n_row - 1) / 2) * CW
    cy = TOP + r * RH
    ar = lg.width / lg.height
    w, h = math.sqrt(AREA * ar), math.sqrt(AREA / ar)
    s = min(1, MAXW / w, MAXH / h); w, h = w * s * SS, h * s * SS
    cv.alpha_composite(lg.resize((round(w), round(h)), Image.LANCZOS), (round(cx * SS - w / 2), round(cy * SS - h / 2)))
out = cv.resize((W, H), Image.LANCZOS)
out.save('IBW2026_Community_Partners_1920x1080_transparent.png')
prev = Image.new('RGBA', (W, H), (40, 40, 48, 255)); prev.alpha_composite(out); prev.convert('RGB').save('work/transparent_preview.png')
print(out.mode, out.size)
