import numpy as np
from PIL import Image
M = 'card/unz/ppt/media/'
ph = Image.open(M + 'image4.png').convert('RGB')   # 1672x941 card render
W, H = 2400, 1350
# hero: photo scaled to full height, shifted right; spotlight mask around figure + podium
s = H / ph.height; pw = int(ph.width * s)
big = ph.resize((pw, H), Image.LANCZOS)
x0 = W - pw + int(pw * 0.17)           # push right; crops empty grey on the right
canvas = np.zeros((H, W, 3), np.float32)
arr = np.asarray(big).astype(np.float32) / 255
xs = slice(max(x0, 0), min(x0 + pw, W))
canvas[:, xs] = arr[:, (max(x0, 0) - x0):(min(x0 + pw, W) - x0)]
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
# spotlight centred between the presenter and podium
cx = x0 + pw * 0.47; cy = H * 0.52
rx, ry = pw * 0.30, H * 0.62
r = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
mask = np.clip(1 - (r - 0.55) / 0.6, 0, 1) ** 1.6
# darken studio grey a touch so it sits in the black scene
grade = canvas * 0.82
out = grade * mask[..., None]
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save('assets/hero_photo.jpg', quality=93)
# tall podium crop for spec slide
x1, x2 = int(ph.width * 0.40), int(ph.width * 0.60)
y1 = int(ph.height * 0.22)
tall = ph.crop((x1, y1, x2, ph.height))
tall = tall.resize((tall.width * 2, tall.height * 2), Image.LANCZOS)
t = np.asarray(tall).astype(np.float32) / 255 * 0.85
h, w = t.shape[:2]
Yy, Xx = np.mgrid[0:h, 0:w].astype(np.float32)
rr = np.sqrt(((Xx - w / 2) / (w * 0.55)) ** 2 + ((Yy - h * 0.55) / (h * 0.55)) ** 2)
m = np.clip(1 - (rr - 0.6) / 0.45, 0, 1) ** 1.5
Image.fromarray((np.clip(t * m[..., None], 0, 1) * 255).astype(np.uint8)).save('assets/podium_tall.jpg', quality=93)
print(tall.size)
