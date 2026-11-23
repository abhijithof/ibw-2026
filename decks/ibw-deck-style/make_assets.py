import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
M = 'card/unz/ppt/media/'
# ---------- technical drawing -> white line art on transparent
src = Image.open(M + 'image5.png').convert('RGB')
crop = src.crop((1520, 440, 2592, 1500))
a = np.asarray(crop).astype(np.float32) / 255
mn = a.min(axis=2); mx = a.max(axis=2)
alpha = np.clip(1 - mn, 0, 1)                       # ink amount vs white paper
sat = (mx - mn) / np.maximum(mx, 1e-3)
safe = np.maximum(alpha, 1e-3)[..., None]
col = np.clip((a - (1 - alpha[..., None])) / safe, 0, 1)  # unmultiply white
r, g, b = a[..., 0], a[..., 1], a[..., 2]
out = np.zeros(a.shape[:2] + (4,), np.float32)
neutral = sat < 0.25
out[..., :3] = np.where(neutral[..., None], 1.0, col)   # neutral ink -> white
# link blue labels -> white
link = (b > 0.55) & (r < 0.35) & (g < 0.35) & (b - g > 0.4)
out[link, :3] = 1.0
# red leaders -> IBW pink
red = (r > 0.55) & (g < 0.45) & (b < 0.45) & ~neutral
out[red, :3] = np.array([0xEC, 0x4E, 0x9C]) / 255
# vinyl body fill (steel blue) -> IBW violet-blue, fully opaque
body = (b > 0.5) & (g > 0.3) & (r < 0.45) & ~link
out[body, :3] = np.array([0x5B, 0x4B, 0xF0]) / 255
alpha = np.where(body | red, np.maximum(alpha, 0.95), alpha)
# neutrals: lines boosted for legibility on black
alpha = np.where(neutral, np.clip(alpha * 1.6, 0, 1), alpha)
out[..., 3] = alpha
img = Image.fromarray((out * 255).astype(np.uint8), 'RGBA')
img = img.crop(img.getbbox()); img.save('assets/drawing.png'); print('drawing', img.size)
# ---------- showtime logo -> white text, keep colour ring
s = Image.open(M + 'image3.png').convert('RGBA')
s = s.resize((s.width * 4, s.height * 4), Image.LANCZOS)
sa = np.asarray(s).astype(np.float32) / 255
mx = sa[..., :3].max(axis=2); mn = sa[..., :3].min(axis=2)
sat = (mx - mn) / np.maximum(mx, 1e-3)
dark = (sat < 0.22) | (mx < 0.35)
sa[dark, :3] = 1.0
Image.fromarray((sa * 255).astype(np.uint8), 'RGBA').save('assets/showtime_white.png')
# ---------- hairline fades (white -> transparent), 1200x8
for name, rev in (('hair_l', False), ('hair_r', True)):
    w, h = 1200, 6
    ramp = np.linspace(0, 1, w) ** 1.4
    if rev: ramp = ramp[::-1]
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = 255; arr[..., 3] = (ramp * 255).astype(np.uint8)[None, :]
    Image.fromarray(arr, 'RGBA').save(f'assets/{name}.png')
# ---------- IBW lockup: mark + wordmark + 2026 (as reference page 2)
mark = Image.open('C:/Users/USER/Downloads/IBW ANIm/Layer_1.png').convert('RGBA')
word = Image.open('C:/Users/USER/Downloads/IBW ANIm/Group 877.png').convert('RGBA')
word = word.crop(word.getbbox()); mark = mark.crop(mark.getbbox())
WH = 900
word = word.resize((int(word.width * WH / word.height), WH), Image.LANCZOS)
mh = int(WH * 1.05); mark = mark.resize((int(mark.width * mh / mark.height), mh), Image.LANCZOS)
font = ImageFont.truetype('C:/Users/USER/AppData/Local/Microsoft/Windows/Fonts/Jost-Italic-VariableFont_wght.ttf', int(WH * 0.36))
try: font.set_variation_by_name('Light Italic')
except Exception as e: print('var', e, font.get_variation_names())
yr = '2026'
bb = font.getbbox(yr)
ox = int(mark.width * 0.62); oy = int(mark.height * 0.62)
W = ox + word.width + 400; H = oy + word.height + 200
can = Image.new('RGBA', (W, H), (0, 0, 0, 0))
can.alpha_composite(mark, (0, 0))
can.alpha_composite(word, (ox, oy))
# year after WEEK on last line: WEEK ends ~0.38 of wordmark width
d = ImageDraw.Draw(can)
line_h = word.height / 3
d.text((ox + int(word.width * 0.43), oy + word.height - int(line_h * 0.02)), yr, font=font, fill=(255, 255, 255, 255), anchor='ls')
can = can.crop(can.getbbox()); can.save('assets/ibw_lockup.png'); print('lockup', can.size)
