"""Drop the front panel artwork onto the podium render's vinyl face."""
import sys, numpy as np
from PIL import Image, ImageFilter
# args: render panel_png out_png crop_png x0 x1 y0 y1   (face box in render pixels)
RENDER, PANEL, OUT, CROP = (sys.argv[1:5] if len(sys.argv) > 4 else
    ('work/podium_render.png', 'work/preview_0.png', 'out/Mockup_Front_on_Podium.png', 'work/mockup_crop.png'))
FX0, FX1, FY0, FY1 = (map(int, sys.argv[5:9]) if len(sys.argv) > 8 else (749, 923, 485, 865))
S = 2  # upscale render for a crisper mockup
ren = Image.open(RENDER).convert('RGB')
ren = ren.resize((ren.width * S, ren.height * S), Image.LANCZOS)
x0, x1, y0, y1 = FX0 * S, FX1 * S, FY0 * S, FY1 * S
w, h = x1 - x0, y1 - y0
panel = Image.open(PANEL).convert('RGB').resize((w, h), Image.LANCZOS)
# keep the render's lighting: soft luminance ratio of the original face
face = np.asarray(ren.crop((x0, y0, x1, y1))).astype(np.float32)
lum = face.mean(axis=2)
shade = lum / lum.mean()
shade = np.asarray(Image.fromarray(np.clip(shade * 100, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32) / 100
shade = np.clip(0.9 + (shade - 1) * 0.35, 0.85, 1.1)
p = np.asarray(panel).astype(np.float32) * shade[..., None]
# subtle edge falloff on the left/right like the lit box
xx = np.linspace(0, 1, w)[None, :]
edge = 1 - 0.12 * (np.abs(xx - 0.5) * 2) ** 3
p = p * edge[..., None]
out = np.asarray(ren).copy()
out[y0:y1, x0:x1] = np.clip(p, 0, 255).astype(np.uint8)
im = Image.fromarray(out)
im.save(OUT)
# tight crop around the unit
cx = (x0 + x1) // 2
im.crop((cx - 520 * S // 2, max(0, y0 - 300 * S) , cx + 520 * S // 2, 941 * S)).save(CROP)
print(im.size)
