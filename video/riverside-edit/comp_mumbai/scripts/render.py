"""Stage 3: compose every frame (PIL) and pipe to h264_nvenc, muxed with work/mix.wav.
Hook: big inset, snap zooms, flashes, word-pop captions. Title / outro: OFF STAGE strips, logo slam, mic, sticker.
Sections: the episode layout (inset 1248x702 @ 336,188, logo bottom-right, white captions) + name sticker,
alternating punch-ins on jump cuts, a slow push, and a maroon OFF STAGE band wiping across every section change.
usage: render.py [out.mp4] [--from T --to T] (a time range renders a preview)"""
import json, os, sys, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from guests import GUESTS

W, H, FPS = 1920, 1080, 24
A = "work/assets/"
FD = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\\")
BLACK, BOLD, HEAVY = FD + "HelveticaNeueBlack.otf", FD + "HelveticaNeueBold.otf", FD + "HelveticaNeueHeavy.otf"
MAROON, ORANGE, WHITE = (124, 0, 29), (255, 109, 68), (255, 255, 255)
tl = json.load(open("work/timeline.json"))
words = json.load(open("work/words.json", encoding="utf-8"))
cues = json.load(open("work/cues.json", encoding="utf-8"))
args = sys.argv[1:]
OUT = args[0] if args and not args[0].startswith("--") else tl.get("out", "out/offstage_ibw_compilation") + ".mp4"
T_FROM = float(args[args.index("--from") + 1]) if "--from" in args else 0.0
T_TO = float(args[args.index("--to") + 1]) if "--to" in args else tl["total"]
NF = round(tl["total"] * FPS)
font = lambda f, s: ImageFont.truetype(f, s)
ease_out = lambda u: 1 - (1 - min(max(u, 0), 1)) ** 3
ease_io = lambda u: (lambda v: 3 * v * v - 2 * v * v * v)(min(max(u, 0), 1))
def back_out(u, s=2.2):
    u = min(max(u, 0), 1) - 1; return 1 + (s + 1) * u ** 3 + s * u ** 2

# ---------- static layers ----------
BG = Image.open(A + "bg.png").convert("RGBA")
LOGO = Image.open(A + "logo.png").convert("RGBA")
MIC = Image.open(A + "mic.png").convert("RGBA")
def scale_w(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
LOGO_CORNER = scale_w(LOGO, 230)
STRIP = Image.open(A + "strip.png").convert("RGBA")
def strip_band(h, alpha, angle):
    """a long OFF STAGE strip (tiled 3x), faded to `alpha`, rotated"""
    s = STRIP.resize((round(STRIP.width * h / STRIP.height), h), Image.LANCZOS)
    t = Image.new("RGBA", (s.width * 3, h)); [t.paste(s, (i * s.width, 0)) for i in range(3)]
    if alpha < 1: t.putalpha(t.getchannel("A").point(lambda v: int(v * alpha)))
    r = t.rotate(angle, expand=True, resample=Image.BICUBIC)
    return r, s.width * math.cos(math.radians(angle)), math.tan(math.radians(angle))
FAINT = [strip_band(170, 0.13, 7)]
BIG = [strip_band(230, 1.0, 8), strip_band(230, 1.0, 8)]
def strips_layer(base, t, bands, ys, speed):
    """scroll each band along itself (alternate directions); ys = where its centreline crosses the screen centre"""
    for k, ((im, per, tn), ty) in enumerate(zip(bands, ys)):
        off = (t * speed) % per
        x = -per + off if k % 2 == 0 else -off
        X = W / 2 - x                                                    # image column under the screen centre
        y = ty - (im.height / 2 - (X - im.width / 2) * tn)
        paste(base, im, x, y)
    return base
def shadow(w, h, r=28, a=150, grow=10):
    im = Image.new("RGBA", (w + 4 * r, h + 4 * r), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle((2 * r - grow, 2 * r - grow, 2 * r + w + grow, 2 * r + h + grow), fill=(40, 0, 8, a))
    return im.filter(ImageFilter.GaussianBlur(r)), 2 * r
SEC_INSET, HOOK_INSET = (336, 188, 1248, 702), (240, 54, 1440, 810)
SH = {k: shadow(r[2], r[3]) for k, r in (("sec", SEC_INSET), ("hook", HOOK_INSET))}

# ---------- stickers ----------
def sticker(lines, angle=3):
    """stacked tilted boxes: (text, font, size, fg, bg) each"""
    parts = []
    for text, f, size, fg, bg in lines:
        ft = font(f, size); x0, y0, x1, y1 = ft.getbbox(text)
        px, py = round(size * 0.38), round(size * 0.22)
        im = Image.new("RGBA", (x1 - x0 + 2 * px, y1 - y0 + 2 * py), bg + (255,))
        ImageDraw.Draw(im).text((px - x0, py - y0), text, font=ft, fill=fg)
        parts.append(im)
    w = max(p.width for p in parts) + 40; h = sum(p.height for p in parts) + 10
    can = Image.new("RGBA", (w, h)); y = 0
    for i, p in enumerate(parts):
        can.alpha_composite(p, (i * 22, y)); y += p.height - 6
    can = can.crop(can.getbbox())
    sh = Image.new("RGBA", (can.width + 40, can.height + 40)); sh.alpha_composite(can, (14, 18))
    sh = Image.merge("RGBA", [Image.new("L", sh.size, 0)] * 3 + [sh.getchannel("A").point(lambda v: int(v * 0.45))]).filter(ImageFilter.GaussianBlur(7))
    out = Image.new("RGBA", sh.size); out.alpha_composite(sh); out.alpha_composite(can, (10, 10))
    return out.rotate(angle, expand=True, resample=Image.BICUBIC)
NAME = {g: sticker([(v["name"], BLACK, 58, MAROON, WHITE), (v["org"].upper(), HEAVY, 36, WHITE, MAROON)]) for g, v in GUESTS.items()}
NAME_S = {g: sticker([(v["name"], BLACK, 46, MAROON, WHITE), (v["org"].upper(), HEAVY, 30, WHITE, MAROON)]) for g, v in GUESTS.items()}
TITLE_ST = sticker([("MUMBAI", BLACK, 64, WHITE, MAROON), ("IN THEIR OWN WORDS", BLACK, 64, MAROON, WHITE)], angle=4)
OUTRO_ST = sticker([("SEE YOU IN MUMBAI", HEAVY, 46, WHITE, MAROON), ("IBW 2026", BLACK, 84, MAROON, WHITE)], angle=4)
def pop(base, im, cx, cy, u, anchor="c"):
    """paste `im` scaled by an overshooting pop (u: 0..1 over the pop)"""
    if u <= 0: return
    s = back_out(u)
    if s <= 0.02: return
    im2 = im if abs(s - 1) < 1e-3 else im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BILINEAR)
    if anchor == "c": x, y = cx - im2.width // 2, cy - im2.height // 2
    else: x, y = cx - round(im.width * (s - 1) / 2), cy - round(im.height * (s - 1) / 2)   # top-left anchored, grows from centre
    paste(base, im2, x, y)
def paste(base, im, x, y):
    x, y = int(x), int(y)
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.width or sy >= im.height or x >= base.width or y >= base.height: return
    base.alpha_composite(im, (max(0, x), max(0, y)), (sx, sy, min(im.width, base.width - x), min(im.height, base.height - y)))

# ---------- captions ----------
CAPF = font(BOLD, 46)
_cap = {}
def caption_img(lines):
    key = tuple(lines)
    if key not in _cap:
        im = Image.new("RGBA", (W, 130)); d = ImageDraw.Draw(im)
        for i, ln in enumerate(lines):
            w = d.textlength(ln, font=CAPF); y = 8 + i * 56 + (28 if len(lines) == 1 else 0)
            d.text(((W - w) / 2 + 2, y + 3), ln, font=CAPF, fill=(60, 0, 12, 170))
            d.text(((W - w) / 2, y), ln, font=CAPF, fill=WHITE)
        _cap[key] = im
    return _cap[key]
POPF = font(BLACK, 72)
def chunks(ws, maxc=20, maxw=4):
    out, cur = [], []
    for k, w in enumerate(ws):
        if cur and (len(" ".join(x[0] for x in cur + [w])) > maxc or len(cur) >= maxw): out.append(cur); cur = []
        cur.append(w)
        if w[0][-1] in ".?!,": out.append(cur); cur = []
    return out + ([cur] if cur else [])
_pop = {}
def popcap_img(chunk, cur):
    key = (tuple(w[0] for w in chunk), cur)
    if key not in _pop:
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        txt = [w[0].upper() for w in chunk]; gap = 22
        ws = [d0.textlength(t, font=POPF) for t in txt]; tot = sum(ws) + gap * (len(txt) - 1)
        im = Image.new("RGBA", (W, 130)); d = ImageDraw.Draw(im); x = (W - tot) / 2
        for k, (t, w) in enumerate(zip(txt, ws)):
            if k == cur:
                d.rounded_rectangle((x - 12, 14, x + w + 12, 112), 10, fill=WHITE)
                d.text((x, 22), t, font=POPF, fill=MAROON)
            else:
                d.text((x + 3, 26), t, font=POPF, fill=(60, 0, 12, 170)); d.text((x, 22), t, font=POPF, fill=WHITE)
            x += w + gap
        _pop[key] = im
    return _pop[key]
HOOK_CH = [dict(t0=c["t0"], t1=c["t1"], ch=chunks(c["words"])) for c in words if c["kind"] == "hook"]

# ---------- video frames ----------
class Src:
    """sequential reader of one shot's frames"""
    def __init__(self, path, s, n):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s:.4f}", "-i", path, "-frames:v", str(n), "-vf", "scale=1280:720",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None
    def get(self):
        b = self.p.stdout.read(1280 * 720 * 3)
        if len(b) == 1280 * 720 * 3: self.last = Image.frombuffer("RGB", (1280, 720), b)
        return self.last
def view(fr, zoom, face, w, h):
    """crop `fr` (1280x720) by `zoom` around the face anchor and fit to w x h"""
    cw, ch = 1280 / zoom, 720 / zoom
    fx, fy = face
    x0 = min(max(fx - cw / 2, 0), 1280 - cw); y0 = min(max(fy - ch * 0.42, 0), 720 - ch)
    return fr.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

# ---------- transitions: band wipe centred on every section boundary ----------
BOUNDS = [s["t0"] for s in tl["sections"]] + [tl["out_t"]]
def band_img():
    bw, bh = 3000, 1900
    im = Image.new("RGBA", (bw, bh), MAROON + (255,))
    s = strip_band(260, 1.0, 0)[0]
    for k, y in enumerate((bh // 2 - 330, bh // 2 + 70)):
        im.alpha_composite(s, (-200 - k * 700, y))
    return im.rotate(12, expand=True, resample=Image.BICUBIC)
BAND = band_img()
WIPE = 9                                                                 # frames each side of the boundary
def band(base, f):
    for b in BOUNDS:
        fb = round(b * FPS); u = (f - fb + WIPE) / (2 * WIPE)
        if 0 <= u <= 1:
            x = W + 80 - ease_io(u) * (W + BAND.width + 160)
            paste(base, BAND, x, (H - BAND.height) // 2)

# ---------- per-kind frame builders ----------
def shake(f, f0, amp=14, n=7):
    k = f - f0
    if not 0 <= k < n: return 0, 0
    r = np.random.default_rng(k + f0); d = amp * (1 - k / n)
    return int(r.uniform(-d, d)), int(r.uniform(-d, d))
def flash(base, f, f0, a0=0.75, n=4):
    k = f - f0
    if 0 <= k < n: base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * a0 * (1 - k / n)))))

# mic: big, leaning ~45 deg left, its base running off the bottom-right corner; it drops in from the right side and lands
MIC_K, MIC_ANG, MIC_REST = 1.55, 18.4, (1990, 1130)       # mic.png already leans ~27 deg; +18.4 -> 45; rest = screen pos of its base
_ms = MIC.resize((round(MIC.width * MIC_K), round(MIC.height * MIC_K)), Image.LANCZOS)
_piv = (round(600 * MIC_K), round(700 * MIC_K))            # centre of the mic's base in mic.png, scaled
MR = 1440
MIC_PAD = Image.new("RGBA", (2 * MR, 2 * MR)); MIC_PAD.paste(_ms, (MR - _piv[0], MR - _piv[1]))
def mic_img(ang, fast):
    im = MIC_PAD.rotate(ang, resample=Image.BILINEAR if fast else Image.BICUBIC)
    a = im.getchannel("A")
    sm = a.resize((a.width // 4, a.height // 4)).filter(ImageFilter.GaussianBlur(6)).resize(a.size).point(lambda v: int(v * 0.5))
    sh = Image.merge("RGBA", (Image.new("L", a.size, 40), Image.new("L", a.size, 0), Image.new("L", a.size, 8), sm))
    out = Image.new("RGBA", im.size); out.alpha_composite(sh, (34, 30)); out.alpha_composite(im)
    return out
MIC_RESTIMG = mic_img(MIC_ANG, False)
def mic_layer(base, u):
    """u: 0..1 progress of the drop (0.55 s); it swings in from off the right edge and settles with a small overshoot"""
    if u <= 0: return
    if u >= 1: im, (x, y) = MIC_RESTIMG, MIC_REST
    else:
        e = back_out(u, 1.4)
        im = mic_img(MIC_ANG - 32 * (1 - e), True)
        x, y = MIC_REST[0] + 950 * (1 - e), MIC_REST[1] - 260 * (1 - e)
    paste(base, im, x - MR, y - MR)

def card(f, t0, kind):
    t = f / FPS - t0
    base = BG.copy()
    strips_layer(base, f / FPS, BIG, (95, 1045), 260)
    if kind == "title":
        slam = round(t0 * FPS)
        mic_layer(base, t / 0.55)
        s = 1.0 + 0.6 * (1 - ease_out((f - slam) / 5))
        lg = scale_w(LOGO, round(820 * s)); paste(base, lg, 470 - lg.width // 2, 470 - lg.height // 2)
        pop(base, TITLE_ST, 500, 830, (t - 0.55) / 0.3)
        flash(base, f, slam)
        dx, dy = shake(f, slam)
    else:
        hit = round(tl["outro_hit"] * FPS)
        mic_layer(base, (t - 0.15) / 0.55)
        if f >= hit:
            s = 1.0 + 0.6 * (1 - ease_out((f - hit) / 5))
            lg = scale_w(LOGO, round(820 * s)); paste(base, lg, 470 - lg.width // 2, 440 - lg.height // 2)
            pop(base, OUTRO_ST, 470, 880, (f - hit - 7) / 7)
        flash(base, f, hit)
        dx, dy = shake(f, hit)
    if dx or dy:
        sh = Image.new("RGBA", (W, H), MAROON + (255,)); sh.alpha_composite(base, (max(dx, 0), max(dy, 0)), (max(-dx, 0), max(-dy, 0))); base = sh
    return base

SECT = {s["g"]: s for s in tl["sections"]}
def section_frame(f, shot, fr):
    g, sec = shot["g"], None
    for s in tl["sections"]:
        if s["t0"] <= f / FPS < s["t1"] + 1e-6: sec = s
    base = BG.copy()
    strips_layer(base, f / FPS, FAINT, (560,), 50)
    x, y, w, h = SEC_INSET
    im, o = SH["sec"]; base.alpha_composite(im, (x - o, y - o + 10))
    u = (f / FPS - sec["t0"]) / (sec["t1"] - sec["t0"]) if sec else 0
    base.paste(view(fr, shot["zoom"] * (1 + 0.035 * u), GUESTS[g]["face"], w, h), (x, y))
    paste(base, LOGO_CORNER, 1640, 885)
    if sec: pop(base, NAME[g], 296, 64, (f / FPS - sec["t0"] - 0.35) / 0.3, anchor="tl")
    for q in cues:
        if q["t0"] <= f / FPS < q["t1"]:
            base.alpha_composite(caption_img(q["lines"]), (0, 915)); break
    return base

def hook_frame(f, shot, fr):
    base = BG.copy()
    strips_layer(base, f / FPS, FAINT, (560,), 140)
    x, y, w, h = HOOK_INSET
    im, o = SH["hook"]; base.alpha_composite(im, (x - o, y - o + 10))
    clip = [c for c in tl["clips"] if c["kind"] == "hook" and c["t0"] - 1e-6 <= f / FPS][-1]
    f0 = round(clip["t0"] * FPS)
    z = shot["zoom"] * (1 + 0.15 * (1 - ease_out((f - f0) / 6))) * (1 + 0.03 * (f - f0) / max(1, (clip["t1"] - clip["t0"]) * FPS))
    base.paste(view(fr, z, GUESTS[shot["g"]]["face"], w, h), (x, y))
    pop(base, NAME_S[shot["g"]], 210, 735, (f - f0 - 2) / 6, anchor="tl")
    paste(base, LOGO_CORNER, 1640, 885)
    t = f / FPS
    for hc in HOOK_CH:
        if hc["t0"] <= t < hc["t1"]:
            for ch in hc["ch"]:
                if t < ch[-1][2] + 0.08 or ch is hc["ch"][-1]:
                    if t < ch[0][1] - 0.02 and ch is hc["ch"][0]: break
                    cur = max([k for k, w_ in enumerate(ch) if w_[1] <= t + 0.02] or [0])
                    base.alpha_composite(popcap_img(ch, cur), (0, 905)); break
    flash(base, f, f0, a0=0.55, n=3)
    return base

# ---------- render ----------
f_from, f_to = round(T_FROM * FPS), min(NF, round(T_TO * FPS))
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-ss", f"{f_from / FPS:.4f}", "-t", f"{(f_to - f_from) / FPS:.4f}", "-i", "work/mix.wav",
                        "-map", "0:v", "-map", "1:a", "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "17", "-b:v", "0",
                        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
for shot in tl["shots"]:
    s0 = round(shot["t0"] * FPS); s1 = s0 + shot["n"]
    if s1 <= f_from or s0 >= f_to: continue
    a, b = max(s0, f_from), min(s1, f_to)
    src = None
    if shot["kind"] in ("hook", "main"):
        src = Src(GUESTS[shot["g"]]["src"], shot["s"] + (a - s0) / FPS, b - a)
    elif shot["kind"] == "hold":
        src = Src(GUESTS[shot["g"]]["src"], shot["s"], 1); fr_hold = src.get()
    for f in range(a, b):
        if shot["kind"] in ("title", "outro"):
            base = card(f, shot["t0"], shot["kind"])
        else:
            fr = fr_hold if shot["kind"] == "hold" else src.get()
            base = hook_frame(f, shot, fr) if shot["kind"] == "hook" or shot.get("hook") else section_frame(f, shot, fr)
        band(base, f)
        if shot["kind"] == "outro":                                       # fade out over the last 0.6 s
            k = NF - f
            if k < 15: base.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - k / 15)))))
        if f < 4: base.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - f / 4)))))
        enc.stdin.write(base.convert("RGB").tobytes())
        if f % 240 == 0: print(f"{f / FPS:6.1f}s", flush=True)
    if src: src.p.stdout.close(); src.p.wait()
enc.stdin.close(); enc.wait()
print("wrote", OUT)
