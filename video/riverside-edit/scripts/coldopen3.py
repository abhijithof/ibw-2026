"""Cold open v3 (client notes on 0929(19).mp4: finish the $2.45B line, drop the "volatile" and
"beyond gold" bites, drop Sumit's half of the blooper, add the Web3 and "largest market" clips). Same look as v2: Nidhi's questions -> Sumit's answers, animated push-in / push-back zooms, snap zooms
with motion blur on every bite, impact punches on key words, a crash zoom on the blooper, animated
word-by-word captions, and SFX from the Botanica pack / Downloads synced to the cuts.
Outputs out/coldopen_v2.mp4, out/coldopen_v2_no_captions.mp4 and voice / SFX stems (.wav)."""
import json, subprocess, os, re, math, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS, SR, W, H = 24, 48000, 1920, 1080
D = "C:/Users/USER/Downloads/Telegram Desktop/"
SRC = {"S": D + "riverside_sumit_gupta_raw_video_cfr_nidhi_tripathi's_st_0019.mp4",
       "N": D + "riverside_nidhi_raw-video-cfr_nidhi_tripathi's st_0020.mp4"}
FACE = {"S": (740, 390), "N": (575, 330)}          # zoom anchors in the 1280x720 source
FONT = ImageFont.truetype(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\HelveticaNeueBold.otf"), 64)
RED = (211, 42, 48)
OUT = "out/coldopen_v3"
os.makedirs("work/co3", exist_ok=True)

# a/b: source range; who: whose mic/camera (other mic muted unless 'mute' given); cut: removed spans;
# video: [(from, to, track)] camera overrides; words: caption override [(text, src_t)]; hits: src times to punch
BITES = [
    dict(a=1158.135, b=1161.90, who="S", video=[(1161.22, 1161.90, "N")], mute={"S": [(1161.26, 1162.0)]},
         hits=[1160.69]),                                                          # world can no longer ignore + Nidhi smile
    dict(a=173.15, b=178.74, who="N", pop=[174.75],                                           # $2.45B valuation (full sentence)
         words=[("Last", 173.23), ("year", 173.51), ("they", 173.73), ("invested", 173.85), ("again", 174.19),
                ("at", 174.51), ("$2.45", 174.75), ("billion", 175.41), ("valuation,", 175.78), ("which", 176.70),
                ("is", 176.96), ("a", 177.06), ("big", 177.14), ("moment", 177.34), ("for", 177.58), ("Indian", 177.90),
                ("exchange.", 178.20)]),
    dict(a=1041.82, b=1050.22, who="S", cut=[(1044.58, 1046.92)], hits=[1047.70],              # every Indian, 50 million users
         words=[("The", 1041.88), ("idea", 1042.32), ("is", 1042.56), ("to", 1042.66), ("get", 1042.74), ("every", 1043.00),
                ("Indian", 1043.32), ("access", 1043.66), ("to", 1044.05), ("crypto", 1044.18), ("and", 1044.45),
                ("initially", 1046.95), ("to", 1047.30), ("get", 1047.52), ("50", 1047.70), ("million", 1047.90),
                ("users", 1048.16), ("on", 1048.48), ("board", 1048.68), ("into", 1048.96), ("the", 1049.54),
                ("world", 1049.68), ("of", 1049.88), ("Web3.", 1050.00)]),
    dict(a=1295.36, b=1302.48, who="N", cut=[(1298.72, 1299.02)], pop=[1298.44],              # the gold question
         words=[("A", 1295.38), ("lot", 1295.44), ("of", 1295.62), ("people", 1295.74), ("in", 1295.94), ("India", 1296.10),
                ("who", 1296.38), ("still", 1296.78), ("don't", 1296.98), ("invest", 1297.32), ("in", 1297.46),
                ("anything", 1297.68), ("other", 1297.96), ("than", 1298.24), ("gold.", 1298.44),
                ("How", 1299.04), ("can", 1299.22), ("we", 1299.40), ("encourage", 1299.52), ("these", 1299.84),
                ("people", 1300.08), ("to", 1300.44), ("invest", 1300.66), ("in", 1300.98), ("a", 1301.20),
                ("digital", 1301.29), ("form", 1301.50), ("of", 1301.76), ("currency?", 1301.92)]),
    dict(a=644.08, b=647.00, who="S", hits=[646.03]),                                         # trust is the product
    dict(a=1186.32, b=1203.68, who="S", cut=[(1199.94, 1200.74), (1201.92, 1202.57)], pop=[1189.30],  # largest market
         split=[1191.88], video=[(1193.30, 1195.90, "N")], hits=[1196.36],
         words=[("India", 1186.35), ("is", 1186.52), ("a", 1186.66), ("market", 1186.68), ("that", 1186.94), ("I", 1187.14),
                ("genuinely", 1187.26), ("believe", 1187.74), ("will", 1188.22), ("be", 1189.02), ("the", 1189.14),
                ("largest", 1189.30), ("market", 1189.62), ("globally", 1190.10), ("in", 1191.10), ("terms", 1191.28),
                ("of", 1191.44), ("scale.", 1191.60), ("And", 1191.90), ("it", 1192.22), ("is", 1192.56), ("a", 1192.68),
                ("market", 1192.74), ("that", 1193.00), ("maybe", 1193.36), ("the", 1193.88), ("world", 1194.02),
                ("has", 1194.22), ("ignored", 1194.36), ("5", 1194.58), ("years", 1194.92), ("back,", 1195.16),
                ("10", 1195.48), ("years", 1195.56), ("back,", 1195.74), ("but", 1195.94), ("it", 1196.16),
                ("cannot", 1196.36), ("be", 1196.68), ("ignored.", 1197.02), ("Every", 1197.56), ("company", 1198.00),
                ("that", 1198.34), ("wants", 1198.50), ("to", 1198.70), ("become", 1198.90), ("meaningful", 1199.08),
                ("in", 1200.76), ("crypto", 1200.92), ("space,", 1201.18), ("they", 1201.74), ("have", 1202.60),
                ("to", 1202.82), ("be", 1203.04), ("in", 1203.12), ("India.", 1203.28)]),
    dict(a=1227.15, b=1229.56, who="N",                                                       # IBW question
         words=[("So,", 1227.30), ("you're", 1227.68), ("also", 1227.92), ("speaking", 1228.10), ("at", 1228.34),
                ("IBW", 1228.58), ("this", 1228.90), ("year.", 1229.12)]),
    dict(a=1213.18, b=1216.80, who="S"),                                                      # ender
]

db = {"S": np.load("work/db_sumit.npy"), "N": np.load("work/db_nidhi.npy")}
QUIET = {"S": -45, "N": -50}
WORDS = {k: [w for s in json.load(open(f"work/{n}.json", encoding="utf-8")) for w in s["w"]]
         for k, n in (("S", "sumit"), ("N", "nidhi"))}

def q(t): return round(t * FPS) / FPS
def mutes(B):
    m = {k: list(v) for k, v in B.get("mute", {}).items()}
    for k in "SN":
        if k not in B["who"]: m[k] = [(B["a"] - 1, B["b"] + 1)]
    return m
def muted(trk, t, B): return any(c <= t < d for c, d in mutes(B).get(trk, []))
def subtract(iv, cuts):
    for c, d in cuts:
        iv = [x for s, e in iv for x in ((s, min(e, c)), (max(s, d), e)) if x[1] - x[0] > 1e-6]
    return iv

# ---------- 1. shots: explicit cuts + pauses > 0.3 s tightened ----------
shots, captions = [], []
for bi, B in enumerate(BITES):
    keep = subtract([(B["a"], B["b"])], B.get("cut", []))
    quiet_runs, t0 = [], None
    for k in range(int(B["a"] / 0.05), int(B["b"] / 0.05) + 1):
        t = k * 0.05
        loud = any(db[x][k] > QUIET[x] and not muted(x, t, B) for x in "SN")
        if not loud and t0 is None: t0 = t
        if loud and t0 is not None:
            if t - t0 > 0.30 and t0 > B["a"] + 0.1: quiet_runs.append((t0 + 0.08, t - 0.08))
            t0 = None
    keep = subtract(keep, quiet_runs)
    for s, e in keep:
        s, e = q(s), q(e)
        if e - s < 1 / FPS: continue
        splits = {q(x) for x in B.get("split", [])}                      # extra camera cuts inside one take
        cuts = sorted({s, e} | {q(x) for v in B.get("video", []) for x in v[:2] if s < q(x) < e} | {x for x in splits if s < x < e})
        for x, y in zip(cuts, cuts[1:]):
            trk = next((v[2] for v in B.get("video", []) if q(v[0]) <= x + 1e-6 < q(v[1])), B["who"][0])
            shots.append(dict(s=x, e=y, trk=trk, bite=bi, brk=any(abs(x - z) < 1e-6 for z in splits)))
    if "words" in B: ws = B["words"]
    else:
        ws = sorted([(w[2].strip(), w[0]) for trk in "SN" for w in WORDS[trk] if B["a"] - 0.02 <= w[0] < B["b"] - 0.05
                     and not muted(trk, w[0] + 0.05, B) and not any(c <= w[0] < d for c, d in B.get("cut", []))],
                    key=lambda x: x[1])
        ws = [(re.sub(r",$", ".", t) if i == len(ws) - 1 else t, s) for i, (t, s) in enumerate(ws)]
        ws = [(t[0].upper() + t[1:] if i == 0 else t, s) for i, (t, s) in enumerate(ws)]
    captions.append(ws)

merged = []
for p in shots:
    if merged and merged[-1]["trk"] == p["trk"] and merged[-1]["bite"] == p["bite"] and abs(merged[-1]["e"] - p["s"]) < 1e-6             and not p["brk"]:
        merged[-1]["e"] = p["e"]
    else: merged.append(dict(p))
for i, p in enumerate(merged):
    p["frames"] = round((p["e"] - p["s"]) * FPS)
    p["first"] = i == 0 or merged[i - 1]["bite"] != p["bite"]
starts = np.cumsum([0] + [p["frames"] / FPS for p in merged])
for i, p in enumerate(merged): p["t0"] = float(starts[i])
# camera move per shot: Sumit alternates push-in / push-back, Nidhi always pushes in
sumit_n = 0
for p in merged:
    if p["trk"] == "N": p["move"] = "in"
    else: p["move"] = "in" if sumit_n % 2 == 0 else "back"; sumit_n += 1
def to_out(src_t, bite):
    for i, p in enumerate(merged):
        if p["bite"] == bite and p["s"] - 1e-6 <= src_t < p["e"]: return starts[i] + src_t - p["s"]
    nxt = [i for i, p in enumerate(merged) if p["bite"] == bite and p["s"] > src_t]
    return starts[nxt[0]] if nxt else None
total = float(starts[-1]); nfr = round(total * FPS)
bite_start = [min(p["t0"] for p in merged if p["bite"] == bi) for bi in range(len(BITES))]
hits = [to_out(h, bi) for bi, B in enumerate(BITES) for h in B.get("hits", [])]
pops = [to_out(h, bi) for bi, B in enumerate(BITES) for h in B.get("pop", [])]
crash = [(to_out(B["crash"], bi), bi) for bi, B in enumerate(BITES) if "crash" in B]
print(f"cold open v3: {len(merged)} shots, {total:.2f}s; bites at", [f"{t:.2f}" for t in bite_start])

# ---------- 2. audio: voice + SFX stems ----------
tr = {"S": sf.read("work/sumit48.wav", dtype="float32")[0], "N": sf.read("work/nidhi48.wav", dtype="float32")[0]}
F = int(0.005 * SR); ramp = np.linspace(0, 1, F, dtype=np.float32); out = []
for p in merged:
    a, n = round(p["s"] * SR), p["frames"] * (SR // FPS)
    mix = np.zeros(n, np.float32)
    for k in "SN":
        seg = tr[k][a:a + n].copy()
        for c, d in mutes(BITES[p["bite"]]).get(k, []):
            lo, hi = max(0, round((c - p["s"]) * SR)), min(n, round((d - p["s"]) * SR))
            if hi > lo:                                         # 10 ms fades either side of a mute
                seg[lo:hi] = 0; R = int(0.01 * SR)
                if lo > 0: seg[max(0, lo - R):lo] *= np.linspace(1, 0, lo - max(0, lo - R), dtype=np.float32)
                if hi < n: seg[hi:hi + R] *= np.linspace(0, 1, len(seg[hi:hi + R]), dtype=np.float32)
        mix += seg
    mix[:F] *= ramp; mix[-F:] *= ramp[::-1]; out.append(mix)
voice = np.concatenate(out) * 10 ** (11.9 / 20)          # same gain as the first cold open / episode (-17 LUFS)
N = len(voice)

BOT = "C:/Users/USER/Downloads/Botanica v4 520+ SFX, Presets, and a Smart Extension to Create Faster/Botanica V4/Botanica V4/"
DL = "C:/Users/USER/Downloads/"
def load(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    env = np.sqrt(np.convolve(x * x, np.ones(480) / 480, "same"))
    return x / (env.max() + 1e-9), env.argmax() / SR      # normalised to 0 dB envelope peak, peak time
sfx = np.zeros(N + SR * 4, np.float32)
cues = []
def place(f, t, db_level, align="peak", maxlen=None):
    x, pk = load(f)
    if maxlen: x = x[:int(maxlen * SR)]; x[-480:] *= np.linspace(1, 0, 480)
    st = t - (pk if align == "peak" else 0)
    i = round(st * SR); x = x * 10 ** (db_level / 20)
    if i < 0: x = x[-i:]; i = 0
    sfx[i:i + len(x)] += x[:len(sfx) - i]
    cues.append((round(t, 3), os.path.basename(f), db_level))
WH = [BOT + "Transition ⏩/Whoosh/Deep, Mini, Whoosh (10).wav", DL + "makoto-ae-swoosh-5-359829.mp3",
      BOT + "Transition ⏩/Whoosh/Deep, Mini, Whoosh (2).wav", DL + "dragon-studio-whoosh-cinematic-376875.mp3"]
place(BOT + "Impact & Hit 🔨/Hit Impact (with fx) (4).wav", 0.0, -16, align="onset")     # opening thud
for k, bi in enumerate(range(1, len(BITES))):
    if "crash" in BITES[bi]: continue                                    # blooper gets the rewind instead
    place(WH[k % len(WH)], bite_start[bi] + 0.02, -21)
for h in hits: place(BOT + "Impact & Hit 🔨/Hit Impact (No FX) (3).wav", h, -15, align="onset")
for h in pops: place(BOT + "Cartoon/Cartoon Pop.wav", h, -22)
for bi, B in enumerate(BITES):
    if "crash" in B: place(BOT + "Transition ⏩/DJ Spinner/Spinback  (2).wav", bite_start[bi] + 0.02, -20)       # rewind into blooper
for t, _ in crash: place(DL + "vine-boom.mp3", t, -17)
place(BOT + "Transition ⏩/Risers/Riser (2).wav", total, -19)                               # riser peaks on the last frame
sfx = sfx[:N]
mixed = voice + sfx
sf.write("work/co3/voice.wav", voice, SR, subtype="FLOAT"); sf.write("work/co3/sfx.wav", sfx, SR, subtype="FLOAT")
sf.write("work/co3/mix_raw.wav", mixed, SR, subtype="FLOAT")
LIM = "alimiter=limit=0.89:attack=5:release=80:level=disabled"
for src, dst in (("mix_raw", "mix"), ("voice", "voice_l"), ("sfx", "sfx_l")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"work/co3/{src}.wav", "-af", LIM, "-c:a", "pcm_s24le",
                    f"work/co3/{dst}.wav"], check=True)
for s, n in (("voice_l", "voice"), ("sfx_l", "sfx")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"work/co3/{s}.wav", "-c:a", "pcm_s24le", f"{OUT}_{n}.wav"], check=True)

# ---------- 3. camera animation ----------
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_io(x): x = min(max(x, 0), 1); return 3 * x * x - 2 * x * x * x
def ease_in(x): x = min(max(x, 0), 1); return x ** 3
def cam(p, u):
    """zoom and pixel shake for shot p at local time u (seconds)."""
    D_ = p["frames"] / FPS; t = p["t0"] + u
    if p["move"] == "in": z = 1.0 + 0.10 * ease_io(u / D_) if p["trk"] == "S" else 1.03 + 0.09 * ease_io(u / D_)
    else: z = 1.24 - 0.12 * ease_out(u / min(D_, 1.6))
    if p["first"]: z += 0.32 * (1 - ease_out(u / 0.25))     # snap: starts tight and springs back
    dx = dy = 0.0
    for h in hits:
        v = t - h
        if 0 <= v < 0.5:
            k = math.exp(-v / 0.11); z += 0.09 * k * min(1, v * FPS / 1.5 + 0.4)
            dx += 9 * k * math.sin(v * 70); dy += 6 * k * math.cos(v * 55)
    for c, bi in crash:
        if p["bite"] == bi and p["trk"] == "S" and t >= c: z = max(z, 1.0 + 0.75 * ease_out((t - c) / 0.12))
    if t > total - 0.55: z += 0.55 * ease_in((t - (total - 0.55)) / 0.55)
    return z, dx, dy

def frame_at(img, trk, z, dx, dy):
    fx, fy = FACE[trk]; w, h = 1280 / z, 720 / z
    x0 = min(max(fx * (1 - 1 / z) + dx / 1.5, 0), 1280 - w); y0 = min(max(fy * (1 - 1 / z) + dy / 1.5, 0), 720 - h)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

def render_base():
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24",
                            "-i", "-", "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv420p",
                            "work/co3/base.mp4"], stdin=subprocess.PIPE)
    for p in merged:
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{p['s']:.6f}", "-i", SRC[p["trk"]], "-frames:v", str(p["frames"]),
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        for f in range(p["frames"]):
            buf = dec.stdout.read(1280 * 720 * 3)
            if len(buf) < 1280 * 720 * 3: buf = last
            last = buf
            img = Image.frombuffer("RGB", (1280, 720), buf)
            u = f / FPS
            samples = [cam(p, u - k / FPS / 4) for k in range(4)]            # 180-degree shutter sub-samples
            spread = max(abs(s[0] - samples[0][0]) for s in samples)
            if spread > 0.012 and u > 0:
                acc = sum(np.asarray(frame_at(img, p["trk"], *s), np.float32) for s in samples) / len(samples)
                fr = Image.fromarray(acc.astype(np.uint8))
            else: fr = frame_at(img, p["trk"], *samples[0])
            enc.stdin.write(fr.tobytes())
        dec.stdout.close(); dec.wait()
    enc.stdin.close(); enc.wait()
render_base()

# ---------- 4. captions: groups of <=5 words / 22 chars; group pops in, red box slides word to word ----------
groups = []
for bi, ws in enumerate(captions):
    ws = [(t, to_out(s, bi)) for t, s in ws]
    ws = [(t, o) for t, o in ws if o is not None]
    bite_end = max(starts[i + 1] for i, p in enumerate(merged) if p["bite"] == bi)
    cur = []
    for t, o in ws:
        if cur and (len(cur) >= 5 or len(" ".join(x[0] for x in cur + [(t, o)])) > 22 or re.search(r"[.?!,]$", cur[-1][0])):
            groups.append(cur); cur = []
        cur.append((t, o))
    if cur: groups.append(cur)
    groups[-1] = groups[-1] + [("__END__", bite_end)]
G = []
for i, g in enumerate(groups):
    end = g[-1][1] if g[-1][0] == "__END__" else groups[i + 1][0][1]
    g = [x for x in g if x[0] != "__END__"]
    G.append((float(g[0][1]), float(end), g))

ASC, DESC = FONT.getmetrics(); SPACE = FONT.getlength(" ")
CH = 200; CY = 880                                       # caption strip: y 880..1080, text top at 932
def ease_back(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def caption_layer(g, t, gs):
    words = [w for w, _ in g]; widths = [FONT.getlength(w) for w in words]
    x = (W - (sum(widths) + SPACE * (len(words) - 1))) / 2; xs = []
    for wd in widths: xs.append(x); x += wd + SPACE
    by = 932 - CY
    act = max((i for i, (_, s) in enumerate(g) if s <= t + 1e-6), default=0)
    k = ease_out((t - g[act][1]) * FPS / 3) if act > 0 else 1.0           # box slides over 3 frames
    pa = act - 1 if act > 0 else 0
    bx0 = xs[pa] + (xs[act] - xs[pa]) * k; bw = widths[pa] + (widths[act] - widths[pa]) * k
    layer = Image.new("RGBA", (W, CH), (0, 0, 0, 0))
    sh = Image.new("L", (W, CH), 0); sd = ImageDraw.Draw(sh)
    for w, x0 in zip(words, xs): sd.text((x0, by + 3), w, font=FONT, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    layer.paste((0, 0, 0, 255), (0, 0), sh)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((bx0 - 12, by - 8, bx0 + bw + 12, by + ASC + DESC - 2), radius=9, fill=RED + (255,))
    for w, x0 in zip(words, xs): d.text((x0, by), w, font=FONT, fill=(255, 255, 255, 255))
    s = 0.82 + 0.18 * ease_back((t - gs) * FPS / 4)                     # group pops in over 4 frames
    if s < 0.999 or s > 1.001:
        lw, lh = round(W * s), round(CH * s)
        sc = layer.resize((lw, lh), Image.BICUBIC)
        layer = Image.new("RGBA", (W, CH), (0, 0, 0, 0))
        cx, cy = W / 2, by + ASC / 2                                   # scale about the text's centre
        layer.paste(sc, (round(cx - cx * s), round(cy - cy * s)), sc)
    return layer

ENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "18", "-b:v", "0",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24"]
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "work/co3/base.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24",
                        "-i", "-", "-i", "work/co3/mix.wav", "-map", "0:v", "-map", "1:a", *ENC,
                        "-c:a", "aac", "-b:a", "256k", "-ac", "2", "-shortest", f"{OUT}.mp4"], stdin=subprocess.PIPE)
for fi in range(nfr):
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    img = Image.frombuffer("RGB", (W, H), buf).convert("RGBA")
    t = fi / FPS
    hit = next(((s, g) for s, e, g in G if s - 1e-6 <= t < e), None)
    if hit:
        strip = img.crop((0, CY, W, H)); strip.alpha_composite(caption_layer(hit[1], t, hit[0])); img.paste(strip, (0, CY))
    enc.stdin.write(img.convert("RGB").tobytes())
enc.stdin.close(); enc.wait(); dec.wait()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/co3/base.mp4", "-i", "work/co3/mix.wav", "-map", "0:v", "-map", "1:a",
                *ENC, "-c:a", "aac", "-b:a", "256k", "-ac", "2", "-shortest", f"{OUT}_no_captions.mp4"], check=True)
json.dump(dict(total=total, frames=nfr, shots=merged, sfx=cues, groups=[(s, e, [w for w, _ in g]) for s, e, g in G]),
          open("work/co3/coldopen3.json", "w", encoding="utf-8"), indent=0, default=float, ensure_ascii=False)
print("wrote", f"{OUT}.mp4", nfr, "frames")
