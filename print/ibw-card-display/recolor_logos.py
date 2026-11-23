"""Dark-background versions of the report's knowledge-partner logos (white text, brand colours kept)."""
import numpy as np
from PIL import Image
def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32) / 255
    return a
def save(a, p):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')
    im = im.crop(im.getbbox()); im.save(p); print(p, im.size)
def neutral_to_white(a, sat_max=0.28):
    rgb = a[..., :3]; mx = rgb.max(-1); mn = rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    neutral = (sat < sat_max) | (mx < 0.18)
    a[neutral, :3] = 1.0
    return a
def all_white(a):
    a[..., :3] = 1.0; return a
save(neutral_to_white(load('partner_pwc_ink.png')), 'pwc_dark.png')
save(neutral_to_white(load('partner_risein.png')), 'risein_dark.png')
save(all_white(load('partner_trilegal_ink.png')), 'trilegal_white.png')
save(load('mudrex_white_reel.png'), 'mudrex_dark.png')
