import time, sys
import cv2, numpy as np
from PIL import Image
import look
n = int(sys.argv[1]) if len(sys.argv) > 1 else 620
up = cv2.cvtColor(cv2.imread(f"../work/up/{n:05d}.png"), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
img = cv2.resize(up, (1974, 1080), interpolation=cv2.INTER_LANCZOS4)[:, 27:1947]
t = time.time()
s = look.lens(look.style_footage(img, 0), 0)
print("look", time.time() - t)
a = (np.clip(img, 0, 1) * 255).astype(np.uint8); b = (s * 255).astype(np.uint8)
Image.fromarray(np.hstack([a[200:800, 500:1300], b[200:800, 500:1300]])).save(f"../work/look_{n}.png")
