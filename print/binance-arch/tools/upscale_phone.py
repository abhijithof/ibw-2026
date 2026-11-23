# 2x Real-ESRGAN (anime model: crisp flat UI + text) of Binance's app visual, alpha kept. Uses the BG Remover app's upscaler.
# Runs in overlapping horizontal strips and shrinks each 4x strip to 2x at once, so the full 4x frame never sits in memory.
import sys; sys.path.insert(0, 'C:/Users/USER')
import numpy as np, cv2
from PIL import Image
from bg_remover import UpscalerSession
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGBA'); rgb = np.asarray(im.convert('RGB')); W, H = im.size
up = UpscalerSession("Real-ESRGAN x4 Anime"); S, OV, STEP = up.scale, 24, 384
out = np.zeros((H * 2, W * 2, 3), np.uint8)
for y0 in range(0, H, STEP):
    a, b = max(0, y0 - OV), min(H, y0 + STEP + OV)
    big = up.upscale_rgb(rgb[a:b])
    half = cv2.resize(big, (W * 2, (b - a) * 2), interpolation=cv2.INTER_AREA); del big
    y1 = min(H, y0 + STEP); out[y0 * 2:y1 * 2] = half[(y0 - a) * 2:(y1 - a) * 2]
res = Image.fromarray(out, 'RGB'); res.putalpha(im.split()[3].resize((W * 2, H * 2), Image.LANCZOS))
res.save(dst, dpi=(150, 150)); print(dst, res.size)
