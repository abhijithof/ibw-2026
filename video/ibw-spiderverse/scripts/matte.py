"""Per-frame subject matte with BiRefNet (general, 1024) -> work/matte/%05d.png (L, 848x464)."""
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms
import torchvision.transforms.functional as TF
from transformers import AutoModelForImageSegmentation

WORK = Path(__file__).resolve().parent.parent / "work"
repo = sys.argv[1] if len(sys.argv) > 1 else "ZhengPeng7/BiRefNet"
outdir = WORK / "matte"
lodir = WORK / "matte_lo"
outdir.mkdir(exist_ok=True)
lodir.mkdir(exist_ok=True)

model = AutoModelForImageSegmentation.from_pretrained(repo, trust_remote_code=True)
model.to("cuda", torch.float16).eval()
norm = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])

frames = sorted((WORK / "up").glob("*.png"))
for i, f in enumerate(frames):
    dst = outdir / f.name
    if dst.exists():
        continue
    img = Image.open(f).convert("RGB")
    w, h = img.size
    x = norm(TF.to_tensor(img.resize((1024, 1024), Image.BICUBIC))).unsqueeze(0).to("cuda", torch.float16)
    with torch.inference_mode():
        p = model(x)[-1].sigmoid().float()
    p = F.interpolate(p, size=(h, w), mode="bilinear", align_corners=False)[0, 0]
    m = Image.fromarray(p.clamp(0, 1).mul(255).round().byte().cpu().numpy())
    m.save(dst)
    m.resize((w // 2, h // 2), Image.BILINEAR).save(lodir / f.name)
    if i % 100 == 0:
        print(i, flush=True)
print("done")
