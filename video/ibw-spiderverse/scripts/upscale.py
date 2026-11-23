"""Real-ESRGAN x2 on every frame -> work/up/%05d.png (1696x928)."""
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("bgr", "C:/Users/USER/bg_remover.py")
bgr = importlib.util.module_from_spec(spec); spec.loader.exec_module(bgr)
s = bgr.UpscalerSession("Real-ESRGAN x2 (photos)")
W = Path(__file__).resolve().parent.parent / "work"
(W / "up").mkdir(exist_ok=True)
for i, f in enumerate(sorted((W / "frames").glob("*.png"))):
    d = W / "up" / f.name
    if d.exists():
        continue
    Image.fromarray(s.upscale_rgb(np.asarray(Image.open(f).convert("RGB")), tile=1024)).save(d, compress_level=1)
    if i % 100 == 0:
        print(i, flush=True)
print("done")
