# Mockup: the trimmed table artwork dropped onto the kiosk render from the guideline deck (p.2), plus a trim-size proof PNG.
import sys, numpy as np, cv2, pymupdf as fitz
from PIL import Image, ImageFilter
AI, PKG = sys.argv[1], sys.argv[2]
d = fitz.open(AI); p = d[0]; b = 3 * 72
clip = fitz.Rect(p.rect.x0 + b, p.rect.y0 + b, p.rect.x1 - b, p.rect.y1 - b)
pm = p.get_pixmap(dpi=40, clip=clip); art = Image.frombytes('RGB', (pm.width, pm.height), pm.samples)
art.save(PKG + '/Preview_Trim_35x33in.png')
page = Image.open('ref/guideline_p2.png').convert('RGB')
OX, OY = 1800, 280
x0, y0, x1, y1 = OX + 76, OY + 449, OX + 574, OY + 924          # table-front vinyl in the render
a = np.array(page)
a[OY + 60:OY + 130, OX + 140:OX + 215] = cv2.inpaint(a[OY + 60:OY + 130, OX + 140:OX + 215], np.full((70, 75), 255, np.uint8)[:, :] * 0 + 255, 9, cv2.INPAINT_TELEA) if False else a[OY + 60:OY + 130, OX + 140:OX + 215]
page = Image.fromarray(a)
# cover the old table graphic (incl. its glow) with the kiosk's white body, then the art
from PIL import ImageDraw
dr = ImageDraw.Draw(page); dr.rectangle([x0 - 14, y0 - 10, x1 + 14, y1 + 8], fill=(244, 244, 242))
page.paste(art.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
dr.line([x0, y0 - 2, x1, y0 - 2], fill=(255, 250, 235), width=4)   # LED profile light along the top edge
# the yellow "B" badge on the TV: patch with the screen colour around it
bx, by = OX + 177, OY + 92
a = np.array(page); m = np.zeros(a.shape[:2], np.uint8); cv2.circle(m, (bx, by), 24, 255, -1)
page = Image.fromarray(cv2.inpaint(a, m, 7, cv2.INPAINT_TELEA))
crop = page.crop((1230, 230, 2440, 1300))
crop.save(PKG + '/Preview_Kiosk_Mockup.png'); print(crop.size)
