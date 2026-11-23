# Low-res CMYK rasters -> ICC to sRGB -> upscayl 4x -> back to CMYK (doc profile, U.S. Web Coated SWOP v2) TIFF, with alpha where the original had a soft mask.
import sys, subprocess, pymupdf as f
from PIL import Image, ImageCms
D = 'C:/Users/USER/print-audit/kols/up/'
U = 'C:/Program Files/Upscayl/resources'
cmyk = ImageCms.getOpenProfile(D + 'doc.icc'); srgb = ImageCms.createProfile('sRGB')
F = ImageCms.Flags.BLACKPOINTCOMPENSATION
toRGB = ImageCms.buildTransform(cmyk, srgb, 'CMYK', 'RGB', ImageCms.Intent.RELATIVE_COLORIMETRIC, F)
toCMYK = ImageCms.buildTransform(srgb, cmyk, 'RGB', 'CMYK', ImageCms.Intent.RELATIVE_COLORIMETRIC, F)
d = f.open('C:/Users/USER/print-audit/kols/inspect_copy.ai')
for x, smask, name, model in ((9, None, 'keyur_photo', 'digital-art-4x'), (21, 1035, 'icr_qr', 'ultrasharp-4x')):
    p = f.Pixmap(d, x); assert p.n == 4 and not p.alpha
    im = ImageCms.applyTransform(Image.frombytes('CMYK', (p.width, p.height), p.samples), toRGB)
    im.save(D + name + '_rgb.png')
    subprocess.run([U + '/bin/upscayl-bin.exe', '-i', D + name + '_rgb.png', '-o', D + name + '_rgb4x.png', '-m', U + '/models', '-n', model, '-s', '4'], check=True, capture_output=True)
    big = Image.open(D + name + '_rgb4x.png').convert('RGB')
    out = ImageCms.applyTransform(big, toCMYK)
    if smask:   # keep the soft mask: RGB PNG + alpha; Illustrator converts it to the doc's SWOP CMYK on embed
        m = f.Pixmap(d, smask); a = Image.frombytes('L', (m.width, m.height), m.samples).resize(big.size, Image.LANCZOS)
        if a.getextrema()[0] < 255: big.putalpha(a); big.save(D + name + '_4x_alpha.png', dpi=(300, 300)); print(name, 'has transparency'); continue
    if True:
        out.save(D + name + '_CMYK.tif', compression='tiff_lzw', icc_profile=open(D + 'doc.icc', 'rb').read(), dpi=(300, 300))
    print(name, p.width, '->', big.size)
