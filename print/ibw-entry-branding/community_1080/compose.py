# 1920x1080 COMMUNITY PARTNERS board: logos + headline cut from the Entry Branding master, on its aurora background.
import glob, math
from PIL import Image, ImageDraw, ImageFilter
W, H = 1920, 1080
SS = 2                                                   # supersample, downscale at the end

# background: aurora crop (white bleed edges trimmed), centre band darkened so logos read
au = Image.open('work/aurora_2400.png').convert('RGB')
bg = au.crop((6, 44, 2346, 1360)).resize((W * SS, H * SS), Image.LANCZOS).convert('RGBA')
shade = Image.new('L', (1, H * SS))
for y in range(H * SS):
    t = y / (H * SS)                                     # keep glow at the very top/bottom, calm the middle
    d = min(1, max(0, (t - 0.10) / 0.12)) * min(1, max(0, (0.93 - t) / 0.12))
    shade.putpixel((0, y), int(150 * d))
dark = Image.new('RGBA', bg.size, (0, 0, 0, 255)); dark.putalpha(shade.resize(bg.size))
bg.alpha_composite(dark)

# headline (the file's own type) + hairlines
src = Image.open('work/community_layer.png')
head = src.crop((3589, 873, 6779, 1053))
hw = 560 * SS; head = head.resize((hw, round(head.height * hw / head.width)), Image.LANCZOS)
HY = 118 * SS
bg.alpha_composite(head, ((W * SS - hw) // 2, HY - head.height // 2))
ln = Image.new('RGBA', bg.size); dr = ImageDraw.Draw(ln)
gap, MX = 34 * SS, 110 * SS
for x0, x1 in ((MX, (W * SS - hw) // 2 - gap), ((W * SS + hw) // 2 + gap, W * SS - MX)):
    dr.rectangle((x0, HY - SS // 2, x1, HY + SS // 2), fill=(255, 255, 255, 119))
bg.alpha_composite(ln)

# logo grid: 8 columns x 5 rows, wall order kept, last row centred; equal visual area per logo
logos = [Image.open(f) for f in sorted(glob.glob('work/logos/*.png'))]
COLS, CW = 8, (W - 2 * 110) / 8
TOP, RH = 255, 158
AREA, MAXW, MAXH = 7600, 178, 92
for i, lg in enumerate(logos):
    r, c = divmod(i, COLS)
    n_row = min(COLS, len(logos) - r * COLS)
    cx = W / 2 + (c - (n_row - 1) / 2) * CW
    cy = TOP + r * RH
    ar = lg.width / lg.height
    w, h = math.sqrt(AREA * ar), math.sqrt(AREA / ar)
    s = min(1, MAXW / w, MAXH / h); w, h = w * s * SS, h * s * SS
    im = lg.resize((round(w), round(h)), Image.LANCZOS)
    bg.alpha_composite(im, (round(cx * SS - w / 2), round(cy * SS - h / 2)))

out = bg.resize((W, H), Image.LANCZOS).convert('RGB')
out.save('IBW2026_Community_Partners_1920x1080.png')
print('saved', out.size, len(logos), 'logos')
