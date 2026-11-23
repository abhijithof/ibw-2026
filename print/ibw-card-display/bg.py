"""Clean CMYK panel background from the Glass Pillar banner (.ai): keep aurora + lotus, drop logos/text."""
import sys, numpy as np, pymupdf, cv2
from PIL import Image
AI = sys.argv[1]
PPI = 150
TRIM_W, TRIM_H, BLEED = 15.0, 35.0, 0.25
W = int(round((TRIM_W + 2 * BLEED) * PPI))          # 2325
H = int(round((TRIM_H + 2 * BLEED) * PPI))          # 5325
d = pymupdf.open(AI)
# SWOP v2 profile embedded in the .ai
icc = None
for x in range(1, d.xref_length()):
    try:
        o = d.xref_object(x)
    except Exception:
        continue
    if '/N 4' in o and '/Length' in o and len(o) < 200:
        icc = d.xref_stream(x); break
open('work/swop.icc', 'wb').write(icc); print('icc bytes', len(icc))
p = d[0]
zoom = W / p.rect.width
pix = p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csCMYK, alpha=False)
a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 4).astype(np.float32)
print('render', a.shape)
# erase logos + title block (page pt x 55-335, y 92-575) with normalised-convolution fill
s = zoom
x0, x1, y0, y1 = int(55 * s), int(335 * s), int(92 * s), int(575 * s)
mask = np.zeros(a.shape[:2], np.float32); mask[y0:y1, x0:x1] = 1
valid = 1 - mask

def pushpull(img, val):
    """Fill invalid pixels from a weighted pyramid (smooth, reaches big holes)."""
    h, w = val.shape
    if val.min() > 0:
        return img
    if min(h, w) <= 4:
        mean = (img * val[..., None]).sum((0, 1)) / max(val.sum(), 1e-6)
        return img * val[..., None] + mean * (1 - val[..., None])
    wi = img * val[..., None]
    sm_w = cv2.resize(val, (max(w // 2, 1), max(h // 2, 1)), interpolation=cv2.INTER_AREA)
    sm_i = cv2.resize(wi, (max(w // 2, 1), max(h // 2, 1)), interpolation=cv2.INTER_AREA)
    sm = sm_i / np.maximum(sm_w, 1e-6)[..., None]
    sm = pushpull(sm, (sm_w > 1e-6).astype(np.float32))
    up = cv2.resize(sm, (w, h), interpolation=cv2.INTER_CUBIC)
    return img * val[..., None] + up * (1 - val[..., None])

fill = pushpull(a.copy(), valid)
fill = cv2.GaussianBlur(fill, (0, 0), 12)
feather = cv2.GaussianBlur(mask, (0, 0), 30)[..., None]
feather = np.maximum(feather, mask[..., None])
a = a * (1 - feather) + fill * feather
# cut a band from the pure-black middle to go from the banner's 0.40 aspect to the panel's
cut = a.shape[0] - H
mid = int(0.45 * a.shape[0])
a = np.concatenate([a[:mid], a[mid + cut:]], axis=0)
out = np.clip(a, 0, 255).astype(np.uint8)
np.save('work/bg_cmyk.npy', out)
Image.fromarray(out, 'CMYK').save('work/bg_cmyk.tif', compression='tiff_lzw', dpi=(PPI, PPI))
# RGB preview through the same profile
from PIL import ImageCms
srgb = ImageCms.createProfile('sRGB')
prev = ImageCms.profileToProfile(Image.fromarray(out, 'CMYK'), ImageCms.ImageCmsProfile('work/swop.icc'), srgb, outputMode='RGB')
prev.save('work/bg_preview.png'); print('bg', out.shape)
