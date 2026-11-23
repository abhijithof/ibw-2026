import sys, numpy as np, pymupdf
from PIL import Image, ImageFilter
from collections import deque
d = pymupdf.open('ref/ref.ai')
# --- lotus from page 1 bottom
p = d[1]
clip = pymupdf.Rect(30, 735, 360, 907.2)
pix = p.get_pixmap(matrix=pymupdf.Matrix(10, 10), clip=clip, alpha=False)
im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
im.save('assets/lotus_raw.png')
a = np.asarray(im).astype(np.int32)
lum = a.mean(axis=2)
H, W = lum.shape
# white outline threshold
white = (a.min(axis=2) > 200)
# flood from top row and left/right columns through non-white
bg = np.zeros((H, W), bool)
q = deque()
for x in range(W):
    if not white[0, x]: bg[0, x] = True; q.append((0, x))
for y in range(H):
    for x in (0, W - 1):
        if not white[y, x] and not bg[y, x]: bg[y, x] = True; q.append((y, x))
while q:
    y, x = q.popleft()
    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
        ny, nx = y+dy, x+dx
        if 0 <= ny < H and 0 <= nx < W and not bg[ny, nx] and not white[ny, nx]:
            bg[ny, nx] = True; q.append((ny, nx))
alpha = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8))
# soften: grow outline 1px into bg using minfilter of bg (edge antialias via blur)
alpha = alpha.filter(ImageFilter.GaussianBlur(1.2))
out = im.convert('RGBA'); out.putalpha(alpha)
bb = out.getbbox(); out = out.crop(bb)
out.save('assets/lotus.png'); print('lotus', out.size)
# --- Hashed Emergent logo from page 0
p = d[0]
clip = pymupdf.Rect(125, 125, 265, 175)
pix = p.get_pixmap(matrix=pymupdf.Matrix(24, 24), clip=clip, alpha=False)
im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
im.save('assets/he_raw.png')
a = np.asarray(im).astype(np.float32)
m = a.min(axis=2)
print('bg min stats', np.percentile(m, [5, 50, 80]))
al = np.clip((m - 70) / (235 - 70), 0, 1)
rgba = np.dstack([np.full_like(m, 255), np.full_like(m, 255), np.full_like(m, 255), al * 255]).astype(np.uint8)
he = Image.fromarray(rgba, 'RGBA'); he = he.crop(he.getbbox()); he.save('assets/he_white.png'); print('he', he.size)
