# Previews from the built .ai: (1) front elevation to scale, (2) the artwork mapped onto the supplied arch render (shading kept).
import sys, numpy as np, cv2, pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
AI, PKG = sys.argv[1], sys.argv[2]
SUF = sys.argv[4] if len(sys.argv) > 4 else ''
BLEED = {'A': 3, 'B': 3, 'C': 3, 'D': 3, 'E': 3, 'F': 1, 'G': 1}
doc = fitz.open(AI)
def panel(i, k, dpi):   # trim area only
    p = doc[i]; b = BLEED[k] * 72; clip = fitz.Rect(p.rect.x0 + b, p.rect.y0 + b, p.rect.x1 - b, p.rect.y1 - b)
    pm = p.get_pixmap(dpi=dpi, clip=clip); return Image.frombytes('RGB', (pm.width, pm.height), pm.samples)
P = {k: panel(i, k, 20) for i, k in enumerate('ABCDEFG')}

# ---- 1. front elevation, 6 px per inch; x from F's left edge (15" left of the arch)
S, X0, M = 6, 15, 40
W, H = int((15 + 198) * S + 2 * M), int(156 * S + 2 * M + 70)
ev = Image.new('RGB', (W, H), (236, 236, 233)); d = ImageDraw.Draw(ev)
def put(k, x, y, w, h): ev.paste(P[k].resize((int(w * S), int(h * S)), Image.LANCZOS), (int(M + (x + X0) * S), int(M + y * S)))
d.rectangle([M + (30 + X0) * S, M + 30 * S, M + (150 + X0) * S, M + 156 * S], fill=(58, 60, 66))
put('A', 0, 0, 180, 30); put('B', 0, 30, 30, 126); put('C', 150, 30, 30, 126); put('G', 180, 60, 18, 96); put('F', -15, 84, 36, 72)
d.line([M - 20, M + 156 * S, W - M + 20, M + 156 * S], fill=(120, 120, 120), width=3)
fx = M + (95 + X0) * S; fy = M + 156 * S   # 5'9" scale figure
d.ellipse([fx - 22, fy - 69 * S, fx + 22, fy - 69 * S + 48], fill=(150, 150, 150)); d.rounded_rectangle([fx - 40, fy - 69 * S + 56, fx + 40, fy], 18, fill=(150, 150, 150))
try: fnt = ImageFont.truetype('C:/Windows/Fonts/Montserrat-Bold.ttf', 26)
except Exception: fnt = None
d.text((M, H - 50), "Front elevation to scale - arch 15' x 13', F 3' x 6' (front, left), G 1'6\" x 8' (right), figure 5'9\"", fill=(70, 70, 70), font=fnt)
ev.save(PKG + '/Preview_Front_Elevation' + SUF + '.png'); print('elevation', ev.size)

# ---- 2. mockup on the supplied render
R = cv2.cvtColor(cv2.imread(sys.argv[3]), cv2.COLOR_BGR2RGB).astype(np.float32)
# shading from the render's plain yellow only (its old logos/text masked out), so no ghosts of the old artwork
hsv = cv2.cvtColor(R.astype(np.uint8), cv2.COLOR_RGB2HSV); g = cv2.cvtColor(R.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
ym = ((hsv[..., 0] > 15) & (hsv[..., 0] < 35) & (hsv[..., 1] > 120) & (hsv[..., 2] > 120)).astype(np.float32)
ym = cv2.erode(ym, np.ones((9, 9), np.uint8))
lum = cv2.GaussianBlur(g * ym, (0, 0), 30) / np.maximum(cv2.GaussianBlur(ym, (0, 0), 30), 1e-3)
out = R.copy()
QUADS = [('A', 67, 13, 1076, 181), ('B', 67, 181, 235, 856), ('C', 905, 181, 1075, 855), ('G', 1075, 296, 1154, 850), ('F', 6, 402, 178, 857)]
for k, x0, y0, x1, y1 in QUADS:
    art = np.asarray(P[k].resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(np.float32)
    y1c = min(y1, R.shape[0]); art = art[:y1c - y0]
    L = lum[y0:y1c, x0:x1]; shade = np.clip(L / np.median(L), 0.82, 1.08)[..., None]
    out[y0:y1c, x0:x1] = np.clip(art * shade, 0, 255)
Image.fromarray(out.astype(np.uint8)).save(PKG + '/Preview_Mockup' + SUF + '.jpg', quality=92); print('mockup ok')
