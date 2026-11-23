# Composite AB2 (rear) from the source posters using the placements read from Illustrator; mark trim/bleed + vector overlay boxes.
from PIL import Image, ImageDraw
D = 'C:/Users/USER/Downloads/'
S = 10  # px per inch
# bleed box of AB2 in doc inches (x right, y up)
X0, Y0, X1, Y1 = -3, -54.47 + 3, 147, -54.47 - 96 - 3
W, H = int((X1 - X0) * S), int((Y0 - Y1) * S)
can = Image.new('RGB', (W, H), (255, 0, 255))
def put(f, L, T, w, h):
    im = Image.open(D + f).convert('RGB').resize((int(w * S), int(h * S)))
    can.paste(im, (int((L - X0) * S), int((Y0 - T) * S)))
put('Mumbai Blockchain Week Poster.png', -2.6, -51.5, 152.5, 114.4)          # bottom
put('Vintage Mumbai Waterfront Poster.png', -3.9, -56.0, 150.9, 113.2)       # top
d = ImageDraw.Draw(can)
def box(L, T, w, h, c): d.rectangle([(L - X0) * S, (Y0 - T) * S, (L + w - X0) * S, (Y0 - T + h) * S], outline=c, width=3)
box(0, -54.47, 144, 96, (0, 255, 0))
for g in [(15.4, -109.2, 9.4, 2.2), (61.1, -58.0, 21.8, 12.6), (30.5, -107.1, 6.5, 16.5), (2.4, -107.1, 6.5, 16.5), (73.3, -67.2, 5, 2)]: box(*g, (255, 255, 0))
can.save('rear_preview.png')
