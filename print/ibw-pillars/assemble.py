"""Compose exported piece PNGs into the assembled views (B | A | C | D) for review."""
import sys
from PIL import Image, ImageDraw
W = sys.argv[1] if len(sys.argv) > 1 else 'work/v2_'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'work/v2_assembled.png'
S = 10  # px per inch in the composite
def load(pid, w_in, h_in):
    im = Image.open(f'{W}{pid}.png').convert('RGBA')
    return im.resize((int(w_in * S), int(h_in * S)), Image.LANCZOS)
def mask_poly(im, poly, h_in):
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).polygon([(x * S, (h_in - y) * S) for x, y in poly], fill=255)
    im.putalpha(m); return im
H = 138
cols = {'B': 0, 'A': 1, 'C': 2, 'D': 3}
CW = 36
GAP = int(sys.argv[3]) if len(sys.argv) > 3 else 10
canvas = Image.new('RGBA', (int((4 * CW + 3 * GAP + 8) * S), int((H + 8) * S)), (235, 235, 235, 255))
def put(col, x, y_bottom, im, h_in):
    X = int((4 + cols[col] * (CW + GAP) + x) * S); Y = int((4 + H - y_bottom - h_in) * S)
    canvas.alpha_composite(im, (X, Y))
put('A', 2, 0, load('A_main', 32, 138), 138)
put('D', 2, 0, load('D_main', 32, 138), 138)
put('B', 2, 18, load('B_mid', 32, 72), 72)
put('C', 2, 48, load('C_mid', 32, 72), 72)
put('B', 0, 90, load('B_top', 36, 48), 48); put('B', 0, 0, load('B_bot', 36, 18), 18)
put('C', 0, 120, load('C_top', 36, 18), 18); put('C', 0, 0, load('C_bot', 36, 48), 48)
put('A', 0, 90, mask_poly(load('A_top', 36, 48), [(0, 48), (36, 48), (36, 30), (0, 0)], 48), 48)
put('A', 0, 0, mask_poly(load('A_bot', 36, 48), [(0, 18), (36, 48), (36, 0), (0, 0)], 48), 48)
put('D', 0, 90, mask_poly(load('D_top', 36, 48), [(0, 48), (36, 48), (36, 0), (0, 30)], 48), 48)
put('D', 0, 0, mask_poly(load('D_bot', 36, 48), [(0, 48), (36, 18), (36, 0), (0, 0)], 48), 48)
canvas.convert('RGB').save(OUT)
print(canvas.size)
