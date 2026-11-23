"""IBW 2026 session-video graphics: intro (title box -> speaker cards) and outro.

Modelled on the IBW 2025 YouTube uploads: band background, IBW Conference lockup
top, title box revealed, then the session's PIP cards, host/sponsor row at the
bottom; outro = IBW logo on the band background, fade to black.

usage:
  python gfx.py intro <wall_no_screen.png> <out.mov>
  python gfx.py outro <out.mov>
"""
import sys, subprocess, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / "assets"
BGS = {"ibw": r"C:/Users/USER/ibw-reel-generator/out/2026-10-31_200419/IBW_2026_Main_Day_Background_Pattern_ProRes422HQ.mov",
       "faf": r"C:/Users/USER/ibw-reel-generator/out/Future Asset Forum/2026-10-30_150331/IBW_2026_Future_Asset_Forum_Background_ProRes422HQ.mov"}
BG = BGS["ibw"]
FONT = r"C:/Users/USER/ibw-pip-generator/assets/Jost-VariableFont_wght.ttf"
W, H, FPS = 1920, 1080, 50
INTRO_S, OUTRO_S = 8.0, 4.0


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def load(p, h=None, w=None):
    im = Image.open(p).convert("RGBA")
    im = im.crop(im.getbbox())
    if h:
        im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    if w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    return im


def white(im):
    a = np.array(im)
    a[..., :3] = 255
    return Image.fromarray(a)


def font(size, wght=500):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([wght])
    except Exception:
        pass
    return f


def label(text, size=19, wght=500, track=3):
    f = font(size, wght)
    ws = [f.getbbox(c)[2] for c in text]
    tw = sum(ws) + track * (len(text) - 1)
    im = Image.new("RGBA", (tw + 4, size + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 2
    for c, w in zip(text, ws):
        d.text((x, 2), c, font=f, fill=(255, 255, 255, 235))
        x += w + track
    return im.crop(im.getbbox())


def footer(theme="ibw"):
    """HOSTED BY Hashed Emergent | TITLE SPONSOR Binance (FAF: STRATEGIC PARTNER Ryllo), centred row."""
    hashed = load(A / "hashed.png", h=54)
    if theme == "faf":
        binance = white(load(r"C:/Users/USER/ibw-reel-generator/assets/faf/src/ryllo.png", h=40))
        l1, l2 = label("HOSTED BY"), label("STRATEGIC PARTNER")
    else:
        binance = white(load(A / "binance.png", h=36))
        l1, l2 = label("HOSTED BY"), label("TITLE SPONSOR")
    gap = 70
    b1w = max(hashed.width, l1.width)
    b2w = max(binance.width, l2.width)
    h = 14 + l1.height + 12 + hashed.height
    im = Image.new("RGBA", (b1w + gap * 2 + b2w, h), (0, 0, 0, 0))
    lh = l1.height + 12
    im.alpha_composite(l1, ((b1w - l1.width) // 2, 0))
    im.alpha_composite(hashed, ((b1w - hashed.width) // 2, lh))
    x2 = b1w + gap * 2
    im.alpha_composite(l2, (x2 + (b2w - l2.width) // 2, 0))
    im.alpha_composite(binance, (x2 + (b2w - binance.width) // 2, lh + (hashed.height - binance.height) // 2))
    d = ImageDraw.Draw(im)
    d.line([(b1w + gap, 6), (b1w + gap, h - 4)], fill=(255, 255, 255, 90), width=2)
    return im


def wall_parts(path):
    """Cut the title box and the card block out of a 4608x1536 PIP wall."""
    im = Image.open(path).convert("RGBA")
    a = np.array(im)[..., 3]
    X0, X1 = 1400, 3200

    def cut(y0, y1, thr=8):
        sub = a[y0:y1, X0:X1]
        ys = np.where((sub > thr).any(1))[0]
        xs = np.where((sub > thr).any(0))[0]
        return im.crop((X0 + xs.min(), y0 + ys.min(), X0 + xs.max() + 1, y0 + ys.max() + 1))

    return cut(0, 380), cut(380, 1340, thr=20)


def bg_frames(n, start=0.0, theme="ibw"):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-stream_loop", "-1", "-i", BGS[theme], "-vf",
           f"scale=-2:{H}:flags=lanczos,crop={W}:{H},fps={FPS},format=rgb24",
           "-frames:v", str(n), "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    p.stdout.close(); p.wait()


def writer(out):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
           "-c:a", "pcm_s16le", str(out)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def place(canvas, layer, cx, cy, alpha=1.0, scale=1.0, blur=0.0):
    if alpha <= 0.001:
        return
    im = layer
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BICUBIC)
    if blur > 0.3:
        pad = int(blur * 3)
        big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
        big.alpha_composite(im, (pad, pad))
        im = big.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 0.999:
        a = np.array(im)
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        im = Image.fromarray(a)
    canvas.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))


def wipe(layer, frac, soft=60):
    """Left-to-right reveal with a soft leading edge (typing feel)."""
    a = np.array(layer)
    w = a.shape[1]
    edge = frac * (w + soft)
    x = np.arange(w)
    m = np.clip((edge - x) / soft, 0, 1)
    a[..., 3] = (a[..., 3] * m[None, :]).astype(np.uint8)
    return Image.fromarray(a)


def compose(bg, overlay, fade=1.0):
    o = np.asarray(overlay, dtype=np.float32)
    al = o[..., 3:4] / 255.0
    f = bg.astype(np.float32) * (1 - al) + o[..., :3] * al
    return (f * fade).clip(0, 255).astype(np.uint8)


def intro(wall, out, theme="ibw"):
    title, cards = wall_parts(wall)
    logo = load(A / "ibw_conference.png", h=118)
    foot = footer(theme)
    # card block: fit inside the middle band
    cs = min(1250 / cards.width, 600 / cards.height, 1.0)
    cards = cards.resize((round(cards.width * cs), round(cards.height * cs)), Image.LANCZOS)
    ts = min(1.0, 1500 / title.width)
    if ts < 1:
        title = title.resize((round(title.width * ts), round(title.height * ts)), Image.LANCZOS)
    mid = 545
    n = int(INTRO_S * FPS)
    p = writer(out)
    for i, bg in enumerate(bg_frames(n, theme=theme)):
        t = i / FPS
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = ramp(t, 0.3, 1.1)
        place(ov, logo, W / 2, 112 + 14 * (1 - k), k)
        place(ov, foot, W / 2, 968 + 14 * (1 - k), k)
        if t < 4.4:
            r = ramp(t, 1.0, 2.2)
            if r > 0:
                tl = wipe(title, r) if r < 1 else title
                place(ov, tl, W / 2, mid, 1 - ramp(t, 3.9, 4.4))
        c = ramp(t, 4.3, 5.2)
        if c > 0:
            place(ov, cards, W / 2, mid, c, 0.965 + 0.035 * c, 6 * (1 - c))
        frame = compose(bg, ov, ramp(t, 0.0, 0.7))
        p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()


def outro(out):
    logo = load(A / "ibw_logo.png", h=330)
    n = int(OUTRO_S * FPS)
    p = writer(out)
    for i, bg in enumerate(bg_frames(n, start=3.0)):
        t = i / FPS
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = ramp(t, 0.5, 1.4)
        place(ov, logo, W / 2, H / 2, k, 0.9 + 0.1 * k, 8 * (1 - k))
        frame = compose(bg, ov, 1 - ramp(t, 3.2, 4.0))
        p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()


if __name__ == "__main__":
    if sys.argv[1] == "intro":
        intro(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "ibw")
    else:
        outro(sys.argv[2])
