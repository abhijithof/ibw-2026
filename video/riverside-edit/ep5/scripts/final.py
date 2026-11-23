"""Finished episode, same look as the user's AE finals (Videos/Outputs/1028.mp4 opening, 092.mp4 full Seker episode):
cold open in a 1590x894 inset on the OFFSTAGE red -> two red sheets fold in from the top-left / bottom-right corners ->
the user's own title card (strips, logo pop, BY IBW, mic; frames + sound taken from 1028.mp4, which is pure graphics from
24.85 s) -> crossfade into the episode (work/episode_red.mp4 = render.py --red) with burned-in captions from the SRT
(Helvetica Neue Heavy 44, white, centred, bottom line at y 973) and the corner logo -> Offstage logo slams in over the last
line, the video fades out, logo holds with a slow settle, zooms up at the very end (end-card sound from 092.mp4).
30 fps, 1920x1080, -14 LUFS. Writes out/offstage_kashif_raza_final.mp4."""
import json, os, re, subprocess, math, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

FPS, W, H, SR = 30, 1920, 1080, 48000
CO, EP = "out/coldopen_kashif.mp4", "work/episode_red.mp4"
SRT = "out/offstage_kashif_raza_greenscreen.srt"
REF_OPEN, REF_FULL = "C:/Users/USER/Videos/Outputs/1028.mp4", "C:/Users/USER/Videos/Outputs/092.mp4"
OUT = "out/offstage_kashif_raza_final.mp4"
A = "work/assets/"

def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                        capture_output=True, text=True).stdout)
D_CO = json.load(open("work/co/coldopen.json", encoding="utf-8"))["frames"] / 24
D_EP = sf.info("work/mix.wav").duration
INSET = (165, 93, 1590, 894)                       # cold open inset (x, y, w, h), measured on 1028.mp4
TITLE_FROM, TITLE_TO = 24.85, 29.9                 # clean title-card span in 1028.mp4
T_WIPE0, T_WIPE1 = D_CO - 1.0, D_CO - 0.15         # sheets fold in over the end of the cold open
T_TITLE = T_WIPE1
T_TEND = T_TITLE + (TITLE_TO - TITLE_FROM)
XF = 0.6                                           # title -> episode crossfade; the intro starts under the title
T_EP = T_TEND - XF
S_END = D_EP                                       # the outro's last word ends with the episode
T_SLAM = T_EP + S_END - 0.9                        # logo slams in over the last line (092: 0.9 s before the end)
T_VFADE = (T_EP + S_END + 0.25, T_EP + S_END + 0.65)
BED = (1506.2, 1514.7)                             # 092.mp4 end-card sound after the last word
T_BED = T_EP + S_END + 0.06
TOTAL = T_BED + BED[1] - BED[0]
NFR = int(round(TOTAL * FPS))
print(f"cold open {D_CO:.2f}s, title {T_TITLE:.2f}-{T_TEND:.2f}, episode {T_EP:.2f}-{T_EP + D_EP:.2f}, total {TOTAL:.2f}s")

ease_out = lambda u: 1 - (1 - min(max(u, 0), 1)) ** 3
ease_in = lambda u: min(max(u, 0), 1) ** 3
ease_io = lambda u: (lambda v: 3 * v * v - 2 * v * v * v)(min(max(u, 0), 1))

# ---------- audio ----------
def load(f, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{a}", "-t", f"{b - a}"] if a is not None else []) + \
          ["-i", f, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
def fade(x, i=0.03, o=0.03):
    n, m = int(i * SR), int(o * SR)
    if n: x[:n] *= np.linspace(0, 1, n)[:, None]
    if m: x[-m:] *= np.linspace(1, 0, m)[:, None]
    return x
mix = np.zeros((int((TOTAL + 1) * SR), 2), np.float32)
def put(x, t): i = int(round(t * SR)); mix[i:i + len(x)] += x[:len(mix) - i]
put(fade(load(CO), 0, 0.02), 0)
put(fade(load(REF_OPEN, 24.95, TITLE_TO), 0.03, 0.4), T_TITLE + 0.10)
put(fade(load("work/mix.wav"), 0.01, 0.06), T_EP)
put(fade(load(REF_FULL, *BED), 0.05, 0.3), T_BED)
mix = mix[:int(TOTAL * SR)]
sf.write("work/final_raw.wav", mix, SR, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/final_raw.wav", "-af", "alimiter=limit=0.84:attack=5:release=80:level=disabled",
                "-c:a", "pcm_s24le", "work/final_mix.wav"], check=True)

# ---------- static layers ----------
BG = np.asarray(Image.open(A + "bg.png").convert("RGB"), np.float32)
BG_IMG = Image.open(A + "bg.png").convert("RGB")
LOGO = Image.open(A + "logo.png").convert("RGBA")
LOGO = LOGO.crop(LOGO.getbbox())
def scale_w(im, w): return im.resize((max(1, round(w)), max(1, round(im.height * w / im.width))), Image.LANCZOS)
CORNER = scale_w(LOGO, 217)                         # 092: logo content at x 1645-1862, top 885
FONT = ImageFont.truetype(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\HelveticaNeueHeavy.otf"), 44)
TOP = FONT.getbbox("l")[1]
CAP_Y0 = 900                                        # caption layer covers y 900..1060

def ts(s): h, m, x = s.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(x)
CUES = []
for blk in open(SRT, encoding="utf-8").read().strip().split("\n\n"):
    ln = blk.strip().split("\n"); a, b = ln[1].split(" --> ")
    CUES.append((ts(a), ts(b), ln[2:]))
def cue_layer(lines):
    im = Image.new("RGBA", (W, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, t in enumerate(lines):
        y = 973 - 44 * (len(lines) - 1 - k) - TOP - CAP_Y0            # bottom line's glyph top at y 973, 44 px pitch
        d.text((W / 2, y), t, font=FONT, fill=(255, 255, 255, 255), anchor="ma")
    return im
LAYERS = {}

# ---------- sheets folding in over the cold open ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
IN_INSET = ((xx >= INSET[0]) & (xx < INSET[0] + INSET[2]) & (yy >= INSET[1]) & (yy < INSET[1] + INSET[3])).astype(np.float32)
def circle3(p1, p2, p3):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1 ** 2 + y1 ** 2) * (y2 - y3) + (x2 ** 2 + y2 ** 2) * (y3 - y1) + (x3 ** 2 + y3 ** 2) * (y1 - y2)) / d
    uy = ((x1 ** 2 + y1 ** 2) * (x3 - x2) + (x2 ** 2 + y2 ** 2) * (x1 - x3) + (x3 ** 2 + y3 ** 2) * (x2 - x1)) / d
    return ux, uy, math.hypot(x1 - ux, y1 - uy)
RC = circle3((1920, 25), (1240, 520), (780, 1080))             # bottom-right sheet edge, traced on 1028.mp4
R_SIGN = np.sign(math.hypot(1920 - RC[0], 1080 - RC[1]) - RC[2])
def sheets(u):
    """signed distances (px, <0 = covered) of the two sheets at wipe progress u (s=1 is the traced 1028 frame)"""
    s = max(1.42 * ease_io(u), 1e-3)                              # 1.4 = the two sheets just cover the whole inset
    ax, by = 835 * s, 1040 * s                                    # top-left sheet: quarter ellipse anchored at (0, 0)
    f = (xx / ax) ** 2 + (yy / by) ** 2 - 1
    g = np.sqrt((2 * xx / ax ** 2) ** 2 + (2 * yy / by ** 2) ** 2) + 1e-9
    dl = f / g
    px, py = 1920 + (xx - 1920) / s, 1080 + (yy - 1080) / s     # bottom-right sheet: scaled about its corner
    dr = -R_SIGN * (np.hypot(px - RC[0], py - RC[1]) - RC[2]) * s
    return dl, dr

# ---------- decoders ----------
def dec(f, a=0.0):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.4f}", "-i", f, "-vf", f"fps={FPS}", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
class Src:
    def __init__(s, f, a=0.0): s.p, s.last = dec(f, a), None
    def read(s):
        b = s.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: s.last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        return s.last
co_dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", CO, "-vf", f"fps={FPS},scale={INSET[2]}:{INSET[3]}:flags=lanczos",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
co_last = None
title, ep = None, None

ENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "18", "-b:v", "0",
       "-profile:v", "high", "-pix_fmt", "yuv420p"]
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-i", "work/final_mix.wav", "-map", "0:v", "-map", "1:a", *ENC,
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)

def episode_frame(t):
    """episode frame (red layout) with captions + corner logo, as a PIL image"""
    global ep
    if ep is None: ep = Src(EP)
    im = Image.fromarray(ep.read())
    te = t - T_EP
    cue = next((c for c in CUES if c[0] <= te < c[1]), None)
    if cue:
        key = "\n".join(cue[2])
        if key not in LAYERS: LAYERS.clear(); LAYERS[key] = cue_layer(cue[2])
        im.paste(LAYERS[key], (0, CAP_Y0), LAYERS[key])
    im.paste(CORNER, (1645, 885), CORNER)
    return im

for fi in range(NFR):
    t = fi / FPS
    if t < T_TITLE:                                                   # cold open in the inset (+ sheets)
        b = co_dec.stdout.read(INSET[2] * INSET[3] * 3)
        if len(b) == INSET[2] * INSET[3] * 3: co_last = b
        fr = BG_IMG.copy(); fr.paste(Image.frombuffer("RGB", INSET[2:], co_last), INSET[:2])
        if t >= T_WIPE0:
            u = (t - T_WIPE0) / (T_WIPE1 - T_WIPE0)
            dl, dr = sheets(u)
            a = np.asarray(fr, np.float32)
            cov = ((dl < 0) | (dr < 0))[..., None]
            a = np.where(cov, BG, a)
            edge = np.clip(1.6 - np.abs(dl), 0, 1) * (dr > 0) + np.clip(1.6 - np.abs(dr), 0, 1) * (dl > 0)
            edge *= IN_INSET                                          # fold line only where a sheet edge crosses the video
            a *= (1 - 0.45 * np.clip(edge, 0, 1))[..., None]
            fr = Image.fromarray(a.astype(np.uint8))
        out = fr
    elif t < T_EP:                                                    # title card (the user's own, from 1028.mp4)
        if title is None: title = Src(REF_OPEN, TITLE_FROM)
        out = Image.fromarray(title.read())
    elif t < T_TEND:                                                  # title -> episode crossfade
        tf = title.read(); e = episode_frame(t)
        k = ease_io((t - T_EP) / XF)
        out = Image.fromarray((tf * (1 - k) + np.asarray(e, np.float32) * k).astype(np.uint8))
    else:
        if t < T_VFADE[1]: e = episode_frame(t)
        if t >= T_VFADE[0]:
            k = ease_io((t - T_VFADE[0]) / (T_VFADE[1] - T_VFADE[0]))
            e = Image.fromarray((np.asarray(e, np.float32) * (1 - k) + BG * k).astype(np.uint8)) if k < 1 else BG_IMG.copy()
        out = e.copy() if t < T_VFADE[1] else BG_IMG.copy()
        if t >= T_SLAM:                                               # end-card logo
            u = t - T_SLAM; v = (t - (TOTAL - 1.6)) / 1.6
            if u < 0.35: s = 1.08 + 0.55 * (1 - ease_out(u / 0.35))
            else: s = 1.08 - 0.08 * ease_io((u - 0.35) / 3.15)
            if v > 0: s += 0.75 * ease_in(v)
            lg = scale_w(LOGO, 810 * s)
            if u < 0.08: lg.putalpha(lg.getchannel("A").point(lambda p: int(p * u / 0.08)))
            out.paste(lg, (round(950 - lg.width / 2), round(529 - lg.height / 2)), lg)
    enc.stdin.write(out.convert("RGB").tobytes())
    if fi % 1800 == 0: print(f"frame {fi}/{NFR}", flush=True)
enc.stdin.close(); enc.wait()
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", OUT, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
print(f"wrote {OUT}: {NFR} frames, {m['input_i']} LUFS, {m['input_tp']} dBTP")
