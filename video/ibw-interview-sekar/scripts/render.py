"""IBW 2026 x SB Sekar (Binance) interview edit.

Intro title card (session-video style) -> interview (wide on questions, tracked punch-in on
Sekar's answers, side name card, captions, IBW logo bug) -> IBW logo outro.

usage: python render.py [--preview SECONDS_LIMIT] [--out path]
"""
import sys, json, subprocess, pathlib, argparse
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter1d

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, r"C:/Users/USER/ibw-session-videos/scripts")
import gfx as G

SRC = r"C:/Users/USER/Downloads/Telegram Desktop/IMG_5647_cleaned.MOV"
AUDIO = ROOT / "work/proc.wav"
W, H, FPS = 1920, 1080, 30
G.FPS = FPS
G.BGS["ibw"] = str(ROOT / "gfx/bg_ibw.mp4")
STINGS = pathlib.Path(r"C:/Users/USER/ibw-session-videos/audio")
INTRO, XF_IN = 5.6, 0.4          # intro length, crossfade into footage
OUTRO, XF_OUT = 3.6, 0.5

# ---- edit decision list (source seconds); P = punch-in on Sekar, Wd = wide ----
EDL = [
    (0.00, 2.90, "W"),   # Q1
    (2.90, 12.42, "P"),  # A1  (continuous cut)
    (12.42, 16.65, "W"),  # Q2  (continuous cut; keeps her trailing words)
    (17.05, 26.95, "P"),  # A2
    (27.30, 31.40, "W"),  # Q3  ("...give them?" tail kept)
    (31.40, 40.55, "P"),  # A3  (continuous; "...own circumstances" ends ~40.5)
    (40.55, 44.30, "W"),  # Q4  ("India?" tail kept)
    (44.78, 58.75, "P"),  # A4
    (58.90, 60.60, "W"),  # thanks
]
ZOOM = 1.32

# ---- captions: (start, end, text, who)  who: q = interviewer, a = Sekar ----
CAPS = json.load(open(ROOT / "captions.json", encoding="utf-8"))
NAMECARD = (3.55, 9.4)  # source seconds

GRAD = [(242, 226, 122), (226, 124, 186), (127, 196, 242)]  # IBW yellow -> pink -> blue


def gradient(w, h, horizontal=True):
    t = np.linspace(0, 1, w if horizontal else h)
    stops = np.array(GRAD, np.float32)
    pos = np.linspace(0, 1, len(GRAD))
    cols = np.stack([np.interp(t, pos, stops[:, c]) for c in range(3)], -1)
    if horizontal:
        return np.broadcast_to(cols[None], (h, w, 3)).astype(np.uint8)
    return np.broadcast_to(cols[:, None], (h, w, 3)).astype(np.uint8)


# ------------------------------------------------------------------ graphics
def text_img(text, size, wght, fill=(255, 255, 255, 255), track=0):
    f = G.font(size, wght)
    if track == 0:
        bb = f.getbbox(text)
        im = Image.new("RGBA", (bb[2] + 8, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((2, 0), text, font=f, fill=fill)
    else:
        ws = [f.getlength(c) for c in text]
        im = Image.new("RGBA", (int(sum(ws) + track * len(text)) + 8, size * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im); x = 2
        for c, w in zip(text, ws):
            d.text((x, 0), c, font=f, fill=fill); x += w + track
    return im


NC_PAD, NC_MARGIN = 40, 72   # shadow padding inside the image; equal gap to the right and bottom edges


def name_card():
    """Text, a plain white divider and the Binance logo only: no panel, outline or colour bar.
    A soft text shadow (like the captions) keeps it readable over the white door."""
    name = text_img("SB SEKAR", 58, 620, track=2)
    role = text_img("Head of APAC", 35, 420, fill=(240, 240, 244, 255))
    logo = G.load(r"C:/Users/USER/ibw-session-videos/assets/binance.png", h=34)
    name, role = name.crop(name.getbbox()), role.crop(role.getbbox())
    cw = max(name.width, role.width, logo.width) + 20
    chh = name.height + 18 + role.height + 24 + 2 + 22 + logo.height
    P = NC_PAD
    card = Image.new("RGBA", (cw + 2 * P, chh + 2 * P), (0, 0, 0, 0))
    y = P
    card.alpha_composite(name, (P, y)); y += name.height + 18
    card.alpha_composite(role, (P, y)); y += role.height + 24
    div = np.zeros((2, cw, 4), np.uint8); div[..., :3] = 255; div[..., 3] = 170
    card.alpha_composite(Image.fromarray(div), (P, y)); y += 2 + 22
    card.alpha_composite(logo, (P, y))
    a = card.split()[3]
    z = Image.new("L", card.size, 0)
    sh = a.filter(ImageFilter.GaussianBlur(8)).point(lambda v: min(255, int(v * 1.3)))
    sh2 = a.filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.6))
    out = Image.new("RGBA", card.size, (0, 0, 0, 0))
    out.alpha_composite(Image.merge("RGBA", (z, z, z, sh)))
    out.alpha_composite(Image.merge("RGBA", (z, z, z, sh2)), (0, 2))
    out.alpha_composite(card)
    return out


CAP_FONT = {"a": (54, 600, (255, 255, 255, 255)), "q": (50, 480, (226, 216, 255, 255))}
_cap_cache = {}


def caption_img(text, who, maxw=1380):
    key = (text, who, maxw)
    if key in _cap_cache:
        return _cap_cache[key]
    size, wght, fill = CAP_FONT[who]
    f = G.font(size, wght)
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if f.getlength(t) > maxw and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    lh = int(size * 1.22)
    cw = int(max(f.getlength(l) for l in lines)) + 80
    ch = lh * len(lines) + 60
    txt = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    for i, l in enumerate(lines):
        d.text((cw / 2, 30 + i * lh), l, font=f, fill=fill, anchor="ma")
    a = np.array(txt)[..., 3]
    sh = Image.fromarray(a).filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 1.6)))
    sh2 = Image.fromarray(a).filter(ImageFilter.GaussianBlur(2)).point(lambda v: min(255, int(v * 0.9)))
    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    z = Image.new("L", (cw, ch), 0)
    out.alpha_composite(Image.merge("RGBA", (z, z, z, sh)))
    out.alpha_composite(Image.merge("RGBA", (z, z, z, sh2)), (0, 2))
    out.alpha_composite(txt)
    _cap_cache[key] = out
    return out


# ------------------------------------------------------------------ framing
def track():
    rows = json.load(open(ROOT / "work/faces.json"))
    t = np.array([r["t"] for r in rows if "s" in r])
    cx = np.array([r["s"][0] for r in rows if "s" in r])
    cy = np.array([r["s"][1] for r in rows if "s" in r])
    tt = np.arange(0, 61.5, 1 / FPS)
    cx = gaussian_filter1d(np.interp(tt, t, cx), FPS * 0.7)
    cy = gaussian_filter1d(np.interp(tt, t, cy), FPS * 0.7)
    return lambda ts: (cx[min(len(tt) - 1, int(round(ts * FPS)))], cy[min(len(tt) - 1, int(round(ts * FPS)))])


def punch(frame, cxy):
    cw, chh = int(W / ZOOM), int(H / ZOOM)
    cx, cy = cxy
    x0 = int(np.clip(cx - 0.60 * cw, 0, W - cw))
    y0 = int(np.clip(cy - 0.36 * chh, 0, H - chh))
    crop = frame[y0:y0 + chh, x0:x0 + cw]
    big = cv2.resize(crop, (W, H), interpolation=cv2.INTER_CUBIC)
    blur = cv2.GaussianBlur(big, (0, 0), 1.2)
    return cv2.addWeighted(big, 1.35, blur, -0.35, 0)


# ------------------------------------------------------------------ helpers
def over(base, layer, x, y, alpha=1.0):
    """alpha-composite RGBA PIL layer onto uint8 RGB numpy frame at (x, y)."""
    if alpha <= 0.002:
        return
    l = np.asarray(layer, np.float32)
    lh, lw = l.shape[:2]
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    dx1, dy1 = min(W, x + lw), min(H, y + lh)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    l = l[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = l[..., 3:4] / 255.0 * alpha
    reg = base[dy0:dy1, dx0:dx1].astype(np.float32)
    base[dy0:dy1, dx0:dx1] = (reg * (1 - a) + l[..., :3] * a).astype(np.uint8)


def src_frames():
    cmd = ["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"fps={FPS},format=rgb24", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    i = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield i / FPS, np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
        i += 1
    p.wait()


def main_timeline():
    """[(out_index, src_time, mode)] for the interview body."""
    tl = []
    for a, b, m in EDL:
        n = int(round((b - a) * FPS))
        tl += [(a + k / FPS, m) for k in range(n)]
    return tl


# ------------------------------------------------------------------ intro / outro frames
def intro_frames():
    title, cards = G.wall_parts(ROOT / "gfx/wall.png")
    logo = G.load(G.A / "ibw_conference.png", h=118)
    foot = G.footer("ibw")
    cs = min(1250 / cards.width, 600 / cards.height, 1.0)
    cards = cards.resize((round(cards.width * cs), round(cards.height * cs)), Image.LANCZOS)
    ts_ = min(1.0, 1500 / title.width)
    if ts_ < 1:
        title = title.resize((round(title.width * ts_), round(title.height * ts_)), Image.LANCZOS)
    mid = 545
    n = int(INTRO * FPS)
    for i, bg in enumerate(G.bg_frames(n)):
        t = i / FPS
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = G.ramp(t, 0.15, 0.8)
        G.place(ov, logo, W / 2, 112 + 14 * (1 - k), k)
        G.place(ov, foot, W / 2, 968 + 14 * (1 - k), k)
        if t < 3.0:
            r = G.ramp(t, 0.6, 1.5)
            if r > 0:
                tl = G.wipe(title, r) if r < 1 else title
                G.place(ov, tl, W / 2, mid, 1 - G.ramp(t, 2.55, 3.0))
        c = G.ramp(t, 2.9, 3.6)
        if c > 0:
            G.place(ov, cards, W / 2, mid, c, 0.965 + 0.035 * c, 6 * (1 - c))
        yield G.compose(bg, ov, G.ramp(t, 0.0, 0.45))


def outro_frames():
    logo = G.load(G.A / "ibw_logo.png", h=330)
    n = int(OUTRO * FPS)
    for i, bg in enumerate(G.bg_frames(n, start=3.0)):
        t = i / FPS
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = G.ramp(t, 0.35, 1.2)
        G.place(ov, logo, W / 2, H / 2, k, 0.9 + 0.1 * k, 8 * (1 - k))
        yield G.compose(bg, ov, 1 - G.ramp(t, OUTRO - 0.7, OUTRO))


# ------------------------------------------------------------------ audio
def build_audio(n_main, out_wav):
    sr = 48000
    sp, s2 = sf.read(AUDIO, dtype="float32")
    assert s2 == sr
    xf = int(0.06 * sr)                       # 60 ms crossfade centred on every cut
    n_total = sum(int(round((b - a) * FPS)) for a, b, _ in EDL) * sr // FPS
    speech = np.zeros(n_total + xf, np.float32)
    pos_ = 0
    for i, (a, b, _) in enumerate(EDL):
        n = int(round((b - a) * FPS)) * sr // FPS
        s0 = int(a * sr) - xf // 2
        seg = sp[max(0, s0):s0 + n + xf].copy()
        if s0 < 0:
            seg = np.concatenate([np.zeros(-s0, np.float32), seg])
        seg = np.pad(seg, (0, n + xf - len(seg)))
        ramp_ = np.linspace(0, 1, xf, dtype=np.float32)
        if i > 0:
            seg[:xf] *= ramp_
        seg[-xf:] *= ramp_[::-1]
        j = pos_  # buffer is offset by xf//2, so source a - xf/2 lands at output pos_ - xf/2
        speech[j:j + len(seg)] += seg
        pos_ += n
    speech = speech[xf // 2:xf // 2 + n_total]
    t_main = INTRO
    total = INTRO + n_main / FPS + OUTRO
    mix = np.zeros(int(total * sr) + sr, np.float32)
    i0 = int(t_main * sr)
    mix[i0:i0 + len(speech)] += speech
    # stings (mono-summed), ducked so they sit under the voice level
    def sting(name, start, length, gain_db, fade_out):
        x, s3 = sf.read(STINGS / name, dtype="float32")
        if x.ndim > 1: x = x.mean(1)
        x = x[:int(length * sr)].copy()
        fo = int(fade_out * sr); x[-fo:] *= np.linspace(1, 0, fo) ** 2
        g = 10 ** (gain_db / 20)
        j = int(start * sr); mix[j:j + len(x)] += x * g
    sting("intro.wav", 0, INTRO + 0.2, -3, 0.9)
    sting("outro.wav", INTRO + n_main / FPS, OUTRO, -3, 0.6)
    mix = mix[:int(total * sr)]
    sf.write(out_wav, np.stack([mix, mix], 1), sr, subtype="FLOAT")
    return total


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(pathlib.Path.home() / "Downloads/IBW2026_SB_Sekar_Interview.mp4"))
    ap.add_argument("--audio", default="")
    ap.add_argument("--remux", default="", help="existing render: swap in this audio only (-c:v copy)")
    ap.add_argument("--stills", default="")  # comma list of output seconds to dump as jpg instead of encoding
    args = ap.parse_args()
    stills = [float(s) for s in args.stills.split(",") if s]
    if args.audio:
        globals()["AUDIO"] = pathlib.Path(args.audio)

    tl = main_timeline()
    n_main = len(tl)
    pos = track()
    card = name_card()
    bug = G.load(G.A / "ibw_conference.png", h=62)

    raw_wav = ROOT / "work/mix_raw.wav"
    total = build_audio(n_main, raw_wav)
    # loudness: two-pass loudnorm to -14 LUFS / -1.5 dBTP (social)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw_wav), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")

    if args.remux:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.remux, "-i", str(raw_wav), "-map", "0:v", "-map", "1:a",
                        "-af", ln + ",aresample=48000", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                        "-movflags", "+faststart", "-shortest", args.out], check=True)
        print("wrote", args.out); return

    enc = None
    if not stills:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", str(raw_wav), "-af", ln + ",aresample=48000",
                                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                                "-profile:v", "high", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart",
                                "-shortest", args.out], stdin=subprocess.PIPE)
    out_i = 0

    def emit(frame):
        nonlocal out_i
        t = out_i / FPS
        if stills:
            for s in stills:
                if abs(t - s) < 0.5 / FPS:
                    cv2.imwrite(str(ROOT / f"work/still_{s:05.1f}.jpg"), cv2.cvtColor(frame, cv2.COLOR_RGB2BGR),
                                [cv2.IMWRITE_JPEG_QUALITY, 90])
        else:
            enc.stdin.write(frame.tobytes())
        out_i += 1

    # intro, last XF_IN seconds crossfaded into the first footage frame
    srcs = src_frames()
    first_t, first = next(srcs)
    pending = [(first_t, first)]
    n_in = int(INTRO * FPS); n_xf = int(XF_IN * FPS)
    for i, fr in enumerate(intro_frames()):
        if i >= n_in - n_xf:
            k = (i - (n_in - n_xf) + 1) / (n_xf + 1)
            body = render_body(first.copy(), 0.0, "W", pos, card, bug, 0)
            fr = (fr.astype(np.float32) * (1 - k) + body.astype(np.float32) * k).astype(np.uint8)
        emit(fr)

    # body
    buf = {}
    def get_src(ts):
        fi = int(round(ts * FPS))
        while fi not in buf:
            t_, f_ = pending.pop(0) if pending else next(srcs)
            buf[int(round(t_ * FPS))] = f_
            for k in [k for k in buf if k < fi - 2]:
                del buf[k]
        return buf[fi]

    last = None
    for j, (ts, mode) in enumerate(tl):
        body = render_body(get_src(ts).copy(), ts, mode, pos, card, bug, j)
        emit(body); last = body
        if j % 150 == 0:
            print(f"body {j}/{n_main}", flush=True)

    # outro crossfade from the frozen last frame
    n_xo = int(XF_OUT * FPS)
    for i, fr in enumerate(outro_frames()):
        if i < n_xo:
            k = (i + 1) / (n_xo + 1)
            fr = (last.astype(np.float32) * (1 - k) + fr.astype(np.float32) * k).astype(np.uint8)
        emit(fr)

    if enc:
        enc.stdin.close(); enc.wait()
        print("wrote", args.out, round(out_i / FPS, 2), "s")


def render_body(frame, ts, mode, pos, card, bug, j):
    if mode == "P":
        frame = punch(frame, pos(ts))
    # logo bug
    over(frame, bug, 58, 46, 0.95)
    # name card (source-time keyed)
    a, b = NAMECARD
    if a - 0.01 <= ts <= b:
        k = G.ramp(ts, a, a + 0.55)
        fo = 1 - G.ramp(ts, b - 0.4, b)
        lay = card
        if k < 1:
            lay = G.wipe(card, k, soft=120)
        over(frame, lay, W - NC_MARGIN - lay.width + NC_PAD + 24 * (1 - k), H - NC_MARGIN - lay.height + NC_PAD, fo)
    # captions
    for c in CAPS:
        s, e, text, who = c
        if s <= ts < e:
            img = caption_img(text, who)
            k = G.ramp(ts, s, s + 0.14)
            over(frame, img, (W - img.width) / 2, 1000 - img.height + 30 + 10 * (1 - k), k)
            break
    return frame


if __name__ == "__main__":
    main()
