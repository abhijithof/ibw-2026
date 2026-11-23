import numpy as np
from PIL import Image
W, H = 2400, 1350
def hexc(h): return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32) / 255
def ramp(stops, n):
    xs = np.linspace(0, 1, n); out = np.zeros((n, 3), np.float32)
    for c in range(3): out[:, c] = np.interp(xs, [s[0] for s in stops], [hexc(s[1])[c] for s in stops])
    return out
top = ramp([(0, 'E3459B'), (0.2, 'A24C93'), (0.45, '1597CF'), (0.7, '2A8E9E'), (0.88, '8FB25A'), (1, 'D6DC4A')], W)
bot = ramp([(0, '5A7BC0'), (0.25, '6A3A6E'), (0.55, '4A2C3C'), (0.8, '9A7428'), (1, 'E0C93C')], W)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
y = Y / H; x = X / W
def silk(phase, amp, freq, tilt):
    # sweeping fabric ribbons: bright crest along a wavy curve plus soft folds
    c = 0.5 + amp * np.sin(2 * np.pi * (x * freq + phase)) + tilt * (x - 0.5)
    d = (y - c)
    crest = np.exp(-(d / 0.035) ** 2) * 0.9 + np.exp(-(d / 0.12) ** 2) * 0.5
    folds = 0.5 + 0.5 * np.sin(2 * np.pi * (x * 1.3 + y * 0.8 + phase))
    return crest, folds
def build(name, rt, rb, kt, kb, side, ribbon):
    yt = y; yb = 1 - y
    ct, ft = silk(0.15, 0.06, 0.9, -0.1)
    mt = np.exp(-(yt / rt) ** 1.5)
    # curved ribbon highlight across the top band
    rib_t = np.exp(-((yt - (0.10 + 0.07 * np.sin(2 * np.pi * (x * 0.8 + 0.1)))) / 0.03) ** 2)
    rib_b = np.exp(-((yb - (0.10 + 0.06 * np.sin(2 * np.pi * (x * 0.7 + 0.55)))) / 0.035) ** 2)
    edge = np.exp(-(np.minimum(x, 1 - x) / side) ** 1.3)
    At = kt * mt * (0.55 + 0.25 * ft) * (0.6 + 0.4 * edge) + ribbon * rib_t * 0.35
    mb = np.exp(-(yb / rb) ** 1.5)
    Ab = kb * mb * (0.55 + 0.25 * (1 - ft)) * (0.5 + 0.5 * edge) + ribbon * rib_b * 0.25
    img = top[None] * At[..., None] + bot[None] * Ab[..., None]
    img = 1 - np.exp(-img * 1.4)
    noise = (np.random.default_rng(1).random((H, W, 1)) - 0.5) * 0.012  # dither vs banding
    img = np.clip(img + noise, 0, 1)
    Image.fromarray((img * 255).astype(np.uint8), 'RGB').save(f'assets/{name}.jpg', quality=93)
    print(name)
build('bg_hero', 0.26, 0.20, 1.25, 0.95, 0.22, 1.0)
build('bg_content', 0.11, 0.08, 0.95, 0.6, 0.14, 0.45)
