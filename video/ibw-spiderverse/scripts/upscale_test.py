import sys, importlib.util
from pathlib import Path
import numpy as np, cv2
from PIL import Image
spec = importlib.util.spec_from_file_location("bgr", "C:/Users/USER/bg_remover.py")
bgr = importlib.util.module_from_spec(spec); spec.loader.exec_module(bgr)
s = bgr.UpscalerSession("Real-ESRGAN x2 (photos)")
W = Path("work")
for n in [60, 400, 990]:
    rgb = np.asarray(Image.open(W/f"frames/{n:05d}.png").convert("RGB"))
    up = s.upscale_rgb(rgb)
    up = cv2.resize(up, (1920, 1050), interpolation=cv2.INTER_AREA)
    lz = cv2.resize(rgb, (1920, 1050), interpolation=cv2.INTER_LANCZOS4)
    Image.fromarray(up).save(W/f"test_esr_{n}.png"); Image.fromarray(lz).save(W/f"test_lz_{n}.png")
