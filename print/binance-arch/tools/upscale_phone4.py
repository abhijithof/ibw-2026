# 4x Real-ESRGAN (anime model) of Binance's app visual, in overlapping strips; written with cv2 (BGRA) to keep memory low.
import sys; sys.path.insert(0, 'C:/Users/USER')
import numpy as np, cv2
from PIL import Image
from bg_remover import UpscalerSession
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGBA'); a = np.asarray(im); rgb = np.ascontiguousarray(a[..., :3]); H, W = rgb.shape[:2]
up = UpscalerSession("Real-ESRGAN x4 Anime"); S, OV, STEP = 4, 24, 256
out = np.zeros((H * S, W * S, 4), np.uint8)
out[..., 3] = cv2.resize(a[..., 3], (W * S, H * S), interpolation=cv2.INTER_LANCZOS4)
for y0 in range(0, H, STEP):
    p, q = max(0, y0 - OV), min(H, y0 + STEP + OV); big = up.upscale_rgb(rgb[p:q]); y1 = min(H, y0 + STEP)
    out[y0 * S:y1 * S, :, :3] = big[(y0 - p) * S:(y1 - p) * S, :, ::-1]; del big
cv2.imwrite(dst, out); print(dst, out.shape)
