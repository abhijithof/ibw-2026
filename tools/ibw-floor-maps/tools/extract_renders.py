"""Export deck slides used as reference renders. Usage: python -I extract_renders.py deck.pdf outdir"""
import sys, io, pymupdf
from PIL import Image
PAGES = {'main-stage-a':8,'main-stage-b':17,'sponsor-stage':28,'sponsor-stage-b':31,'eon':37,'ibw-wall':40,'map-wall':41,
 'arch-1':44,'arch-2':46,'card-display':47,'podcast':48,'branding-1':49,'branding-led':50,'branding-2':52,'branding-3':54,
 'main-booth-1':59,'main-booth-2':61,'title-booth':63,'large-booth':66,'large-booth-b':76,'medium-booth':69,'small-booth':72,'kiosk':73}
d = pymupdf.open(sys.argv[1])
for name, p in PAGES.items():
    pix = d[p].get_pixmap(dpi=110)
    im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
    im.thumbnail((1100, 1100))
    im.save(f'{sys.argv[2]}/{name}.jpg', quality=80, optimize=True)
    print(name, im.size)
