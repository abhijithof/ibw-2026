import sys, time
import numpy as np, cv2
from PIL import Image
import cards
from gfx import blank, over
W = "../work/"
bg = cv2.cvtColor(cv2.imread(W + "frames/00620.png"), cv2.COLOR_BGR2RGB)
names = sys.argv[1:] or ["title_card", "date_card", "inst_card", "faf_card", "side_card", "gold_card", "silver_card"]
for nm in names:
    t0 = time.time()
    c = getattr(cards, nm)()
    tb = time.time() - t0
    frames = [30, 2, 4]
    tiles = []
    for t in frames:
        t1 = time.time()
        im = c.render(t, 120)
        tr = time.time() - t1
        b = cv2.resize(bg, (c.w, c.h)).astype(np.float32) / 255 * 0.6
        out = b * (1 - im[..., 3:4]) + im[..., :3]
        tiles.append((np.clip(out, 0, 1) * 255).astype(np.uint8))
    s = 700 / max(c.w, c.h)
    tiles = [cv2.resize(x, (int(c.w * s), int(c.h * s)), interpolation=cv2.INTER_AREA) for x in tiles]
    Image.fromarray(np.hstack(tiles)).save(W + f"prev_{nm}.png")
    print(nm, f"build {tb:.2f}s render {tr:.2f}s")
