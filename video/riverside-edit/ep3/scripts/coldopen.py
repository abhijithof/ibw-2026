"""Cold open for the Tajinder Virk (BlockMaze / Finvasia) episode, same look as the Ashish cold open: Nidhi's questions ->
Tajinder's answers, animated push-in / push-back zooms, snap zooms with motion blur on every bite, impact punches on key
words, a crash zoom on the punchline, animated word-by-word captions, SFX from the Botanica pack / Downloads.
Voice = DeepFilterNet-denoised mics, levelled like the episode. Outputs out/coldopen_tajinder*.mp4 + voice / SFX stems."""
import json, subprocess, os, re, math, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS, SR, W, H = 24, 48000, 1920, 1080
D = "C:/Users/USER/Downloads/Telegram Desktop/"
SRC = {"A": D + "riverside_tajinder_virk_raw_video_cfr_nidhi_tripathi's_st_2560.mp4",
       "N": D + "riverside_nidhi_raw-video-cfr_nidhi_tripathi's st_7212.mp4"}
FACE = {"A": (660, 290), "N": (640, 260)}          # zoom anchors in the 1280x720 source
FONT = ImageFont.truetype(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\HelveticaNeueBold.otf"), 64)
RED = (211, 42, 48)
OUT = "out/coldopen_tajinder"
CO = "work/co"
os.makedirs(CO, exist_ok=True)

# a/b: source range; who: whose mic/camera (other mic muted unless 'mute' given); cut: removed spans;
# video: [(from, to, track)] camera overrides; words: caption override [(text, src_t)]; hits: src times to punch;
# pop: cartoon pop; crash: crash zoom + vine boom (rewind=True adds a spinback into the bite); gain: dB on that bite
BITES = [
    dict(a=1630.00, b=1634.95, who="A", hits=[1630.58],                                        # the broker is lying to 90%
         words=[("But", 1630.02), ("he's", 1630.10), ("lying", 1630.24), ("to", 1630.46), ("90%", 1630.58), ("of", 1631.16),
                ("those", 1631.30), ("people,", 1631.44), ("because", 1631.95), ("he", 1632.54), ("knows", 1632.76),
                ("90%", 1633.02), ("of", 1633.40), ("people", 1633.48), ("are", 1633.74), ("going", 1633.88), ("to", 1633.94),
                ("end", 1634.04), ("up", 1634.20), ("losing", 1634.32), ("money.", 1634.50)]),
    dict(a=411.05, b=415.55, who="N", pop=[412.58],                                            # India or Dubai question
         words=[("So", 411.10), ("for", 411.24), ("someone", 411.30), ("who's", 411.66), ("sitting", 411.86), ("in", 412.06),
                ("India", 412.24), ("or", 412.48), ("Dubai,", 412.58), ("what", 412.82), ("does", 413.08), ("that", 413.26),
                ("actually", 413.46), ("let", 413.78), ("them", 414.00), ("do", 414.16), ("that", 414.34), ("they", 414.54),
                ("could", 414.70), ("not", 414.88), ("do", 415.06), ("before?", 415.22)]),
    dict(a=484.02, b=487.70, who="A", hits=[487.08],                                           # money moves borderless
         words=[("The", 484.04), ("money", 484.36), ("moves", 484.56), ("borderless.", 484.82), ("Why", 485.60),
                ("cannot", 486.00), ("assets", 486.28), ("move", 486.74), ("borderless?", 487.08)]),
    dict(a=621.72, b=628.40, who="A", cut=[(623.98, 626.40)], hits=[627.56],                   # token with Claude or Grok
         words=[("Use", 621.76), ("maybe", 622.08), ("Claude", 622.44), ("or", 622.88), ("Grok,", 623.42), ("and", 626.45),
                ("build", 626.56), ("a", 627.00), ("token", 627.12), ("in", 627.42), ("five", 627.56), ("minutes.", 627.74)]),
    dict(a=780.36, b=784.55, who="N", pop=[783.84],                                            # Apple share for a coffee?
         words=[("Is", 780.38), ("the", 780.52), ("end", 780.64), ("goal", 780.86), ("that", 781.10), ("someone", 781.28),
                ("can", 781.54), ("buy", 781.74), ("a", 782.00), ("tokenized", 782.10), ("Apple", 782.54), ("share", 782.82),
                ("and", 783.04), ("pay", 783.40), ("for", 783.56), ("a", 783.74), ("coffee", 783.84), ("with", 784.10),
                ("it?", 784.28)]),
    dict(a=1121.20, b=1127.60, who="A", cut=[(1123.00, 1124.58)], hits=[1125.84],             # yes: coffee shop
         words=[("If", 1121.50), ("I", 1121.66), ("hold", 1121.82), ("an", 1122.12), ("Apple", 1122.26), ("share,", 1122.58),
                ("I", 1124.64), ("should", 1125.10), ("be", 1125.26), ("able", 1125.38), ("to", 1125.46), ("go", 1125.54),
                ("to", 1125.64), ("a", 1125.74), ("coffee", 1125.84), ("shop", 1126.10), ("and", 1126.40), ("pay", 1126.92),
                ("from", 1127.06), ("that.", 1127.30)]),
    dict(a=1142.30, b=1147.62, who="A", crash=1147.12,                                          # punchline: barter system
         words=[("If", 1142.40), ("you", 1143.08), ("project", 1143.16), ("that", 1143.54), ("large", 1143.70),
                ("enough", 1144.02), ("and", 1144.26), ("long", 1144.44), ("enough,", 1144.64), ("you", 1144.90),
                ("see", 1145.10), ("that", 1145.40), ("the", 1145.85), ("world", 1145.92), ("is", 1146.12),
                ("actually", 1146.24), ("going", 1146.46), ("towards", 1146.64), ("a", 1146.94), ("barter", 1147.12),
                ("system.", 1147.36)]),
    dict(a=1173.35, b=1175.40, who="N", gain=6.0,                                              # host reaction
         words=[("That", 1173.40), ("was", 1173.80), ("like", 1174.04), ("an", 1174.20), ("insane", 1174.36),
                ("answer.", 1174.82)]),
    dict(a=1950.95, b=1956.80, who="A", hits=[1954.88],                                        # ender / teaser
         words=[("We", 1951.00), ("are", 1951.50), ("hoping", 1951.64), ("to", 1951.94), ("bring", 1952.22), ("some", 1952.72),
                ("surprises", 1953.36), ("and", 1954.02), ("pull", 1954.32), ("out", 1954.50), ("some", 1954.64),
                ("rabbits", 1954.88), ("out", 1956.06), ("of", 1956.34), ("the", 1956.44), ("hat...", 1956.48)]),
]

db = {"A": np.load("work/db_tajinder.npy"), "N": np.load("work/db_nidhi.npy")}
QUIET = {"A": -42, "N": -49}
WORDS = {k: [w for s in json.load(open(f"work/{n}.json", encoding="utf-8")) for w in s["w"]]
         for k, n in (("A", "tajinder"), ("N", "nidhi"))}

def q(t): return round(t * FPS) / FPS
def mutes(B):
    m = {k: list(v) for k, v in B.get("mute", {}).items()}
    for k in "AN":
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
        loud = any(db[x][k] > QUIET[x] and not muted(x, t, B) for x in "AN")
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
        ws = sorted([(w[2].strip(), w[0]) for trk in "AN" for w in WORDS[trk] if B["a"] - 0.02 <= w[0] < B["b"] - 0.05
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
# camera move per shot: Tajinder alternates push-in / push-back, Nidhi always pushes in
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
print(f"cold open: {len(merged)} shots, {total:.2f}s; bites at", [f"{t:.2f}" for t in bite_start])

# ---------- 2. audio: voice + SFX stems ----------
GAIN = {"A": 0.0, "N": 5.8}                               # dB, matches the episode's speaker levelling
tr = {k: sf.read(f"work/{n}48_dn.wav", dtype="float32")[0] * np.float32(10 ** (GAIN[k] / 20)) for k, n in (("A", "tajinder"), ("N", "nidhi"))}
F = int(0.005 * SR); ramp = np.linspace(0, 1, F, dtype=np.float32); out = []
for p in merged:
    a, n = round(p["s"] * SR), p["frames"] * (SR // FPS)
    mix = np.zeros(n, np.float32)
    for k in "AN":
        seg = tr[k][a:a + n].copy()
        for c, d in mutes(BITES[p["bite"]]).get(k, []):
            lo, hi = max(0, round((c - p["s"]) * SR)), min(n, round((d - p["s"]) * SR))
            if hi > lo:                                         # 10 ms fades either side of a mute
                seg[lo:hi] = 0; R = int(0.01 * SR)
                if lo > 0: seg[max(0, lo - R):lo] *= np.linspace(1, 0, lo - max(0, lo - R), dtype=np.float32)
                if hi < n: seg[hi:hi + R] *= np.linspace(0, 1, len(seg[hi:hi + R]), dtype=np.float32)
        mix += seg
    mix *= np.float32(10 ** (BITES[p["bite"]].get("gain", 0) / 20))
    mix[:F] *= ramp; mix[-F:] *= ramp[::-1]; out.append(mix)
voice = np.concatenate(out)
sf.write(f"{CO}/voice_raw.wav", voice, SR, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{CO}/voice_raw.wav", "-af",            # same chain as the episode
                "highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=15:release=250:knee=6", "-c:a", "pcm_f32le",
                f"{CO}/voice_comp.wav"], check=True)
_r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{CO}/voice_comp.wav", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_i = float(json.loads(_r[_r.rindex("{"):_r.rindex("}") + 1])["input_i"])
voice = sf.read(f"{CO}/voice_comp.wav", dtype="float32")[0] * np.float32(10 ** ((-16.5 - _i) / 20))
print(f"voice {_i:.1f} LUFS -> {-16.5 - _i:+.1f} dB")
N = len(voice)

BOT = "C:/Users/USER/Downloads/Botanica v4 520+ SFX, Presets, and a Smart Extension to Create Faster/Botanica V4/Botanica V4/"
DL = "C:/Users/USER/Downloads/Music/"            # loose mp3s (moved here since the Sumit episode)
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
    if B.get("rewind"): place(BOT + "Transition ⏩/DJ Spinner/Spinback  (2).wav", bite_start[bi] + 0.02, -20)       # rewind into blooper
for t, _ in crash: place(DL + "vine-boom.mp3", t, -17)
place(BOT + "Transition ⏩/Risers/Riser (2).wav", total, -19)                               # riser peaks on the last frame
sfx = sfx[:N]
mixed = voice + sfx
sf.write(f"{CO}/voice.wav", voice, SR, subtype="FLOAT"); sf.write(f"{CO}/sfx.wav", sfx, SR, subtype="FLOAT")
sf.write(f"{CO}/mix_raw.wav", mixed, SR, subtype="FLOAT")
LIM = "alimiter=limit=0.89:attack=5:release=80:level=disabled"
for src, dst in (("mix_raw", "mix"), ("voice", "voice_l"), ("sfx", "sfx_l")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{CO}/{src}.wav", "-af", LIM, "-c:a", "pcm_s24le",
                    f"{CO}/{dst}.wav"], check=True)
for s, n in (("voice_l", "voice"), ("sfx_l", "sfx")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{CO}/{s}.wav", "-c:a", "pcm_s24le", f"{OUT}_{n}.wav"], check=True)

# ---------- 3. camera animation ----------
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_io(x): x = min(max(x, 0), 1); return 3 * x * x - 2 * x * x * x
def ease_in(x): x = min(max(x, 0), 1); return x ** 3
def cam(p, u):
    """zoom and pixel shake for shot p at local time u (seconds)."""
    D_ = p["frames"] / FPS; t = p["t0"] + u
    if p["move"] == "in": z = 1.0 + 0.10 * ease_io(u / D_) if p["trk"] == "A" else 1.03 + 0.09 * ease_io(u / D_)
    else: z = 1.24 - 0.12 * ease_out(u / min(D_, 1.6))
    if p["first"]: z += 0.32 * (1 - ease_out(u / 0.25))     # snap: starts tight and springs back
    dx = dy = 0.0
    for h in hits:
        v = t - h
        if 0 <= v < 0.5:
            k = math.exp(-v / 0.11); z += 0.09 * k * min(1, v * FPS / 1.5 + 0.4)
            dx += 9 * k * math.sin(v * 70); dy += 6 * k * math.cos(v * 55)
    for c, bi in crash:
        if p["bite"] == bi and p["trk"] == "A" and t >= c: z = max(z, 1.0 + 0.75 * ease_out((t - c) / 0.12))
    if t > total - 0.55: z += 0.55 * ease_in((t - (total - 0.55)) / 0.55)
    return z, dx, dy

def frame_at(img, trk, z, dx, dy):
    fx, fy = FACE[trk]; w, h = 1280 / z, 720 / z
    x0 = min(max(fx * (1 - 1 / z) + dx / 1.5, 0), 1280 - w); y0 = min(max(fy * (1 - 1 / z) + dy / 1.5, 0), 720 - h)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

def render_base():
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24",
                            "-i", "-", "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv420p",
                            f"{CO}/base.mp4"], stdin=subprocess.PIPE)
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
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{CO}/base.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24",
                        "-i", "-", "-i", f"{CO}/mix.wav", "-map", "0:v", "-map", "1:a", *ENC,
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
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{CO}/base.mp4", "-i", f"{CO}/mix.wav", "-map", "0:v", "-map", "1:a",
                *ENC, "-c:a", "aac", "-b:a", "256k", "-ac", "2", "-shortest", f"{OUT}_no_captions.mp4"], check=True)
json.dump(dict(total=total, frames=nfr, shots=merged, sfx=cues, groups=[(s, e, [w for w, _ in g]) for s, e, g in G]),
          open(f"{CO}/coldopen.json", "w", encoding="utf-8"), indent=0, default=float, ensure_ascii=False)
print("wrote", f"{OUT}.mp4", nfr, "frames")
