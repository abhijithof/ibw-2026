# Rear (artboard 2) print raster for PhotoOp_PRINT.ai: the Vintage Waterfront poster resampled to 100 ppi, laid into the exact
# 150x102 in bleed box at its placed position, the 4.5 in gap above it (its top edge sat 1.5 in inside the trim, exposing a seam
# against the Blockchain Week poster under it) filled by mirroring its own top rows, then sRGB -> CMYK (US Web Coated SWOP).
from PIL import Image, ImageCms, ImageOps
Image.MAX_IMAGE_PIXELS = None
SRC = 'C:/Users/USER/Downloads/Vintage Mumbai Waterfront Poster_upscayl_4x_high-fidelity-4x.png'
PPI = 100; K = PPI / 72
BLEED = (-216.0, -3705.75254436095, 10584.0, -11049.7525443609)              # L T R B in pt (AB2 rect +/- 3 in)
POSTER = (-282.914058855338, -4032.28706138062, 10583.9944376975, -12182.4684337952)
W, H = round((BLEED[2] - BLEED[0]) * K), round((BLEED[1] - BLEED[3]) * K)
pw, ph = round((POSTER[2] - POSTER[0]) * K), round((POSTER[1] - POSTER[3]) * K)
px, py = round((POSTER[0] - BLEED[0]) * K), round((BLEED[1] - POSTER[1]) * K)
print('canvas', W, H, 'poster', pw, ph, 'at', px, py, flush=True)
src = Image.open(SRC).convert('RGB')
po = src.resize((pw, ph), Image.LANCZOS, reducing_gap=3.0); del src
can = Image.new('RGB', (W, H))
can.paste(po, (px, py))
if py > 0:                                                                   # mirror the top py rows upward
    strip = ImageOps.flip(po.crop((0, 0, pw, py)))
    can.paste(strip, (px, 0))
if px + pw < W:                                                              # sub-pixel right edge: replicate last column
    col = can.crop((px + pw - 1, 0, px + pw, H)).resize((W - px - pw, H))
    can.paste(col, (px + pw, 0))
del po
can.resize((W // 10, H // 10), Image.LANCZOS).save('rear_print_preview.png')
can.crop((0, 0, W, 900)).resize((W // 4, 225), Image.LANCZOS).save('rear_print_top.png')
srgb = ImageCms.createProfile('sRGB')
swop = ImageCms.getOpenProfile('C:/Program Files (x86)/Common Files/Adobe/Color/Profiles/Recommended/USWebCoatedSWOP.icc')
t = ImageCms.buildTransform(srgb, swop, 'RGB', 'CMYK', renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                            flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
cm = ImageCms.applyTransform(can, t); del can
cm.save('C:/Users/USER/print-audit/photoop/rear_CMYK_100ppi.tif', compression='tiff_lzw', dpi=(PPI, PPI),
        icc_profile=swop.tobytes())
print('saved', cm.size, cm.mode)
