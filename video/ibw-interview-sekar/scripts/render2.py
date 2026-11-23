"""Multi-source IBW interview renderer (same look as render.py / the Sekar edit).

usage: python render2.py <config.json> [--stills 1,2,3] [--out path]

config: name, role, logo (png), wall (png), out, sources {key: path},
        edl [[src, a, b, "W"|"P", gain_db]], captions [[src, s, e, text, "q"|"a"]], namecard [src, a, b]
"""
import sys, json, subprocess, pathlib, argparse
import numpy as np, cv2, soundfile as sf
from PIL import Image
from scipy.ndimage import gaussian_filter1d

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import render as R          # shared graphics: captions, name card helpers, intro/outro, over()
G = R.G
W, H, FPS = R.W, R.H, R.FPS
ZOOM = 1.12


def name_card(name, role, logo_path, logo_h=36):
    """Text + plain white divider + logo (user's minimal spec), soft text shadow only."""
    from PIL import ImageFilter
    nm = R.text_img(name.upper(), 58, 620, track=2)
    rl = R.text_img(role, 35, 420, fill=(240, 240, 244, 255))
    logo = G.load(logo_path, h=logo_h)
    nm, rl = nm.crop(nm.getbbox()), rl.crop(rl.getbbox())
    cw = max(nm.width, rl.width, logo.width) + 20
    chh = nm.height + 18 + rl.height + 24 + 2 + 22 + logo.height
    P = R.NC_PAD
    card = Image.new("RGBA", (cw + 2 * P, chh + 2 * P), (0, 0, 0, 0))
    y = P
    card.alpha_composite(nm, (P, y)); y += nm.height + 18
    card.alpha_composite(rl, (P, y)); y += rl.height + 24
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


QUESTIONS = json.load(open(ROOT / "configs/questions.json", encoding="utf-8"))
_qcache = {}


def question_card(num):
    """Interviewer has no mic: the question is shown as text on a semi-transparent panel (same card in every video)."""
    if num in _qcache:
        return _qcache[num]
    from PIL import ImageDraw, ImageFilter
    text = QUESTIONS[str(num)]
    f = G.font(46, 520)
    lines = []
    for para in text.split("\n"):
        cur = ""
        for wd in para.split():
            t = (cur + " " + wd).strip()
            if f.getlength(t) > 1120 and cur:
                lines.append(cur); cur = wd
            else:
                cur = t
        lines.append(cur)
    lab = R.text_img(f"QUESTION {num:02d}", 20, 560, fill=(255, 255, 255, 190), track=4)
    lab = lab.crop(lab.getbbox())
    lh = 60
    tw = int(max(f.getlength(l) for l in lines))
    px, py = 56, 38
    w = max(tw, lab.width) + 2 * px
    h = py + lab.height + 22 + lh * len(lines) - 8 + py
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], 20, fill=255)
    panel = np.zeros((h, w, 4), np.uint8); panel[..., :3] = (10, 8, 24)
    panel[..., 3] = (np.array(m) * 0.62).astype(np.uint8)
    card.alpha_composite(Image.fromarray(panel))
    card.alpha_composite(lab, ((w - lab.width) // 2, py))
    d = ImageDraw.Draw(card)
    y0 = py + lab.height + 22
    for i, l in enumerate(lines):
        d.text((w / 2, y0 + i * lh), l, font=f, fill=(255, 255, 255, 255), anchor="ma")
    _qcache[num] = card
    return card


_qbox = {}


def qbox(n):
    """The question as the IBW title box (cut from a title-only PIP wall, same as the intro's title)."""
    if n not in _qbox:
        im = Image.open(ROOT / f"gfx/q{n}.png").convert("RGBA")
        a = np.array(im)[:380, 1400:3200, 3]
        ys, xs = np.where(a > 8)
        title = im.crop((1400 + xs.min(), ys.min(), 1400 + xs.max() + 1, ys.max() + 1))
        sc = min(1.0, 1500 / title.width)
        if sc < 1:
            title = title.resize((round(title.width * sc), round(title.height * sc)), Image.LANCZOS)
        _qbox[n] = title
    return _qbox[n]


_orig_wall_parts = G.wall_parts


# ------------------------------------------------------------------ face tracking (cached per source)
def track(key, path):
    cache = ROOT / f"work2/faces_{key}.json"
    if not cache.exists():
        det = cv2.FaceDetectorYN.create(r"C:/Users/USER/ibw-pip-generator/models/yunet.onnx", "", (960, 540), 0.6)
        cap = cv2.VideoCapture(str(path)); fps = cap.get(cv2.CAP_PROP_FPS) or 30; i = 0; rows = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            if i % 5 == 0:
                _, fs = det.detect(cv2.resize(f, (960, 540)))
                if fs is not None and len(fs):
                    x = max(fs, key=lambda x: x[2])
                    rows.append([i / fps, float((x[0] + x[2] / 2) * 2), float((x[1] + x[3] / 2) * 2)])
            i += 1
        json.dump(rows, open(cache, "w"))
    rows = np.array(json.load(open(cache)))
    tt = np.arange(0, rows[-1, 0] + 2, 1 / FPS)
    cx = gaussian_filter1d(np.interp(tt, rows[:, 0], rows[:, 1]), FPS * 0.8)
    cy = gaussian_filter1d(np.interp(tt, rows[:, 0], rows[:, 2]), FPS * 0.8)
    return lambda ts: (cx[min(len(tt) - 1, int(round(ts * FPS)))], cy[min(len(tt) - 1, int(round(ts * FPS)))])


def punch(frame, cxy):
    cw, chh = int(W / ZOOM), int(H / ZOOM)
    cx, cy = cxy
    x0 = int(np.clip(cx - 0.50 * cw, 0, W - cw))
    y0 = 0  # keep the original headroom: never crop hair/head at the top
    big = cv2.resize(frame[y0:y0 + chh, x0:x0 + cw], (W, H), interpolation=cv2.INTER_CUBIC)
    blur = cv2.GaussianBlur(big, (0, 0), 1.2)
    return cv2.addWeighted(big, 1.35, blur, -0.35, 0)


def seg_frames(path, a, n):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", str(path), "-map", "0:v:0", "-vf", f"fps={FPS},format=rgb24",
           "-frames:v", str(n), "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    for k in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            last = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
        yield a + k / FPS, last.copy()
    p.stdout.close(); p.wait()


# ------------------------------------------------------------------ audio
def voice_chain(src_wav, out_wav):
    if not pathlib.Path(out_wav).exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src_wav), "-af",
                        "highpass=f=80,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=2.5,"
                        "equalizer=f=9000:t=q:w=1.0:g=1.5,deesser=i=0.35",
                        "-c:a", "pcm_f32le", str(out_wav)], check=True)
    x, sr = sf.read(out_wav, dtype="float32")
    return x


def room_tone(x, sr, a, b, n):
    """n samples of looped room tone from x[a:b] with 80 ms crossfades."""
    src = x[int(a * sr):int(b * sr)].copy()
    xf = int(0.08 * sr)
    out = np.zeros(n + len(src), np.float32)
    pos = 0
    r = np.linspace(0, 1, xf, dtype=np.float32)
    while pos < n:
        piece = src.copy()
        piece[:xf] *= r; piece[-xf:] *= r[::-1]
        out[pos:pos + len(piece)] += piece
        pos += len(piece) - xf
    return out[:n]


def build_audio(cfg, edl, out_wav):
    sr = 48000
    srcs = {k: voice_chain(ROOT / f"work2/{pathlib.Path(p).stem}.wav", ROOT / f"work2/{pathlib.Path(p).stem}_eq.wav")
            for k, p in cfg["sources"].items()}
    xf = int(0.06 * sr)
    lens = [int(round((b - a) * FPS)) * sr // FPS for _, a, b, _, _ in edl]
    n_total = sum(lens)
    speech = np.zeros(n_total + xf, np.float32)
    pos_ = 0
    ramp_ = np.linspace(0, 1, xf, dtype=np.float32)
    for i, ((key, a, b, _, gain), n) in enumerate(zip(edl, lens)):
        sp = srcs[key]
        mode = edl[i][3]
        if mode == "Q":
            ra, rb = cfg["roomtone"][key]
            seg = room_tone(sp, sr, ra, rb, n + xf)
        else:
            s0 = int(a * sr) - xf // 2
            seg = sp[max(0, s0):s0 + n + xf].copy()
            if s0 < 0:
                seg = np.concatenate([np.zeros(-s0, np.float32), seg])
            seg = np.pad(seg, (0, n + xf - len(seg))) * (10 ** (gain / 20))
        if i > 0:
            seg[:xf] *= ramp_
        seg[-xf:] *= ramp_[::-1]
        speech[pos_:pos_ + len(seg)] += seg
        pos_ += n
    speech = speech[xf // 2:xf // 2 + n_total]
    # gentle glue compression on the whole dialogue
    tmp = ROOT / "work2/_dlg.wav"
    sf.write(tmp, speech, sr, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af",
                    "acompressor=threshold=-22dB:ratio=2:attack=10:release=180:makeup=2dB", "-c:a", "pcm_f32le",
                    str(tmp.with_name("_dlg_c.wav"))], check=True)
    speech, _ = sf.read(tmp.with_name("_dlg_c.wav"), dtype="float32")
    total = R.INTRO + n_total / sr + R.OUTRO
    mix = np.zeros(int(total * sr) + sr, np.float32)
    i0 = int(R.INTRO * sr)
    mix[i0:i0 + len(speech)] += speech

    def sting(name, start, length, gain_db, fade_out):
        x, _ = sf.read(R.STINGS / name, dtype="float32")
        if x.ndim > 1:
            x = x.mean(1)
        x = x[:int(length * sr)].copy()
        fo = int(fade_out * sr); x[-fo:] *= np.linspace(1, 0, fo) ** 2
        j = int(start * sr); mix[j:j + len(x)] += x * 10 ** (gain_db / 20)
    sting("intro.wav", 0, R.INTRO + 0.2, -3, 0.9)
    sting("outro.wav", R.INTRO + n_total / sr, R.OUTRO, -3, 0.6)
    mix = mix[:int(total * sr)]
    sf.write(out_wav, np.stack([mix, mix], 1), sr, subtype="FLOAT")


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--out", default="")
    ap.add_argument("--stills", default="")
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding="utf-8"))
    out = args.out or cfg["out"]
    stills = [float(s) for s in args.stills.split(",") if s]
    edl = [tuple(e) + (0,) * (5 - len(e)) for e in cfg["edl"]]
    caps = cfg["captions"]
    nc_src, nc_a, nc_b = cfg["namecard"]
    card = name_card(cfg["name"], cfg["role"], cfg["logo"], cfg.get("logo_h", 36))
    global ZOOM
    ZOOM = cfg.get("zoom", ZOOM)
    card_left = W - R.NC_MARGIN - (card.width - 2 * R.NC_PAD)
    bug = G.load(G.A / "ibw_conference.png", h=62)
    pos = {k: track(k, p) for k, p in cfg["sources"].items()}
    R.ROOT_WALL = cfg["wall"]

    def body(frame, key, ts, mode, seg=None):
        if mode == "Q" and seg:
            qa, qb, qn = seg
            t = ts - qa
            dur = qb - qa
            dk = 0.75 * G.ramp(t, 0.0, 0.3) * (1 - G.ramp(t, dur - 0.3, dur))
            frame = (frame.astype(np.float32) * (1 - dk)).astype(np.uint8)
            R.over(frame, bug, 58, 46, 0.95)
            box = qbox(int(qn))
            r = G.ramp(t, 0.25, 1.15)
            if r > 0:
                lay = G.wipe(box, r) if r < 1 else box
                R.over(frame, lay, (W - box.width) / 2, (H - box.height) / 2, 1 - G.ramp(t, dur - 0.35, dur - 0.05))
            return frame
        if mode == "P":
            frame = punch(frame, pos[key](ts))
        R.over(frame, bug, 58, 46, 0.95)
        if key == nc_src and nc_a - 0.01 <= ts <= nc_b:
            k = G.ramp(ts, nc_a, nc_a + 0.55)
            fo = 1 - G.ramp(ts, nc_b - 0.4, nc_b)
            lay = G.wipe(card, k, soft=120) if k < 1 else card
            R.over(frame, lay, W - R.NC_MARGIN - lay.width + R.NC_PAD + 24 * (1 - k),
                   H - R.NC_MARGIN - lay.height + R.NC_PAD, fo)
        nc_on = key == nc_src and nc_a - 0.01 <= ts <= nc_b
        for c in caps:
            ck, s, e, text, who = c
            if ck == key and s <= ts < e:
                # while the name card is up, keep captions clear of it (centred, narrower)
                img = R.caption_img(text, who, 2 * (card_left - 50 - W / 2) - 80 if nc_on else 1380)
                k = G.ramp(ts, s, s + 0.14)
                R.over(frame, img, (W - img.width) / 2, 1000 - img.height + 30 + 10 * (1 - k), k)
                break
        return frame

    n_main = sum(int(round((b - a) * FPS)) for _, a, b, _, _ in edl)
    raw_wav = ROOT / f"work2/mix_{pathlib.Path(args.config).stem}.wav"
    build_audio(cfg, edl, raw_wav)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw_wav), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")

    enc = None
    if not stills:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", str(raw_wav), "-af", ln + ",aresample=48000",
                                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                                "-profile:v", "high", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart",
                                "-shortest", out], stdin=subprocess.PIPE)
    out_i = 0
    tag = pathlib.Path(args.config).stem

    def emit(frame):
        nonlocal out_i
        t = out_i / FPS
        if stills:
            for s in stills:
                if abs(t - s) < 0.5 / FPS:
                    cv2.imwrite(str(ROOT / f"work2/still_{tag}_{s:05.1f}.jpg"), cv2.cvtColor(frame, cv2.COLOR_RGB2BGR),
                                [cv2.IMWRITE_JPEG_QUALITY, 90])
        else:
            enc.stdin.write(frame.tobytes())
        out_i += 1

    # intro (title wall swapped in for this speaker)
    orig_parts = G.wall_parts
    G.wall_parts = lambda _p: orig_parts(cfg["wall"])
    k0, a0, b0, m0, _ = edl[0]
    first = next(seg_frames(cfg["sources"][k0], a0, 1))[1]
    first_body = body(first.copy(), k0, a0, m0)
    n_in = int(R.INTRO * FPS); n_xf = int(R.XF_IN * FPS)
    for i, fr in enumerate(R.intro_frames()):
        if stills and out_i / FPS > max(stills) + 1:
            break
        if i >= n_in - n_xf:
            k = (i - (n_in - n_xf) + 1) / (n_xf + 1)
            fr = (fr.astype(np.float32) * (1 - k) + first_body.astype(np.float32) * k).astype(np.uint8)
        emit(fr)

    last = first_body
    done = 0
    for key, a, b, mode, _g in edl:
        n = int(round((b - a) * FPS))
        if stills and out_i / FPS > max(stills) + 1:
            out_i += n; continue
        for ts, fr in seg_frames(cfg["sources"][key], a, n):
            last = body(fr, key, ts, mode, (a, b, _g) if mode == "Q" else None)
            emit(last)
        done += n
        print(f"body {done}/{n_main}", flush=True)

    if not stills or out_i / FPS <= max(stills) + 1:
        n_xo = int(R.XF_OUT * FPS)
        for i, fr in enumerate(R.outro_frames()):
            if i < n_xo:
                k = (i + 1) / (n_xo + 1)
                fr = (last.astype(np.float32) * (1 - k) + fr.astype(np.float32) * k).astype(np.uint8)
            emit(fr)
    if enc:
        enc.stdin.close(); enc.wait()
        print("wrote", out, round(out_i / FPS, 2), "s")


if __name__ == "__main__":
    main()
