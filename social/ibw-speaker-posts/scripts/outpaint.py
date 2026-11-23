"""Extend a cropped photo (e.g. head-only shot) with SDXL inpainting so the shoulders/torso continue.
The original pixels are pasted back untouched; only the new margin is generated.
usage: python scripts/outpaint.py <slug> "<prompt>" [--bottom 0.6] [--left 0.2] [--right 0.2] [--seed 1]
reads photos/<slug>.png, writes photos/cand/<slug>-ext/00.png (+ preview) for set_pick.py"""
import argparse
from pathlib import Path
import numpy as np
import torch
from PIL import Image, ImageFilter
from diffusers import StableDiffusionXLInpaintPipeline

ROOT = Path(__file__).resolve().parent.parent
NEG = ("holding object, folder, paper, document, book, box, laptop, sign, table, hands, arms raised, cartoon, illustration, painting, deformed, extra arms, extra hands, extra fingers, text, watermark, logo, "
       "blurry, lowres, jpeg artifacts, cropped, frame, border")

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("prompt")
ap.add_argument("--bottom", type=float, default=0.6)
ap.add_argument("--left", type=float, default=0.0)
ap.add_argument("--right", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--n", type=int, default=2, help="variants to generate")
a = ap.parse_args()

src = Image.open(ROOT / "photos" / f"{a.slug}.png").convert("RGB")
w, h = src.size
L, R, B = round(a.left * w), round(a.right * w), round(a.bottom * h)
W, H = w + L + R, h + B
# work at ~1 megapixel, dimensions multiple of 8
s = (1024 * 1024 / (W * H)) ** 0.5
ww, hh = int(W * s) // 8 * 8, int(H * s) // 8 * 8

# init: original in place, margins filled with the stretched/blurred edge so colours carry on
canvas = Image.new("RGB", (W, H))
canvas.paste(src.resize((W, H)).filter(ImageFilter.GaussianBlur(40)))
canvas.paste(src, (L, 0))
mask = Image.new("L", (W, H), 255)
inner = Image.new("L", (w, h), 0)
mask.paste(inner, (L, 0))
band = max(8, round(0.03 * min(w, h)))  # let the model blend a few pixels into the original edge
gen_mask = mask.filter(ImageFilter.MaxFilter(band * 2 + 1)).filter(ImageFilter.GaussianBlur(band / 2))

pipe = StableDiffusionXLInpaintPipeline.from_pretrained(
    "diffusers/stable-diffusion-xl-1.0-inpainting-0.1", torch_dtype=torch.float16, variant="fp16")
pipe.enable_model_cpu_offload()

out_dir = ROOT / "photos" / "cand" / f"{a.slug}-ext"
out_dir.mkdir(parents=True, exist_ok=True)
for i in range(a.n):
    g = torch.Generator("cpu").manual_seed(a.seed + i)
    res = pipe(prompt=a.prompt, negative_prompt=NEG, image=canvas.resize((ww, hh)), mask_image=gen_mask.resize((ww, hh)),
               width=ww, height=hh, strength=0.99, num_inference_steps=32, guidance_scale=6.5, generator=g).images[0]
    res = res.resize((W, H), Image.LANCZOS)
    # keep the real photo exactly; feather into the generated margin
    keep = Image.new("L", (W, H), 0)
    keep.paste(Image.new("L", (w, h), 255), (L, 0))
    keep = keep.filter(ImageFilter.MinFilter(band * 2 + 1)).filter(ImageFilter.GaussianBlur(band / 2))
    final = Image.composite(canvas, res, keep)
    final.save(out_dir / f"{i:02d}.png")
    print("wrote", out_dir / f"{i:02d}.png", final.size)
