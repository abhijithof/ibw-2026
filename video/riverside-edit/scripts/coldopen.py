"""~30 s cold open (same style as the Adithya/Starkware episode): punchy soundbites, jump cuts with
alternating punch-ins, word-by-word captions with the spoken word in a red box.
Outputs out/coldopen.mp4 and out/offstage_sumit_gupta_v3_coldopen_greenscreen.mp4 (+ .srt)."""
import json, subprocess, os, re, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS, SR, W, H = 24, 48000, 1920, 1080
D = "C:/Users/USER/Downloads/Telegram Desktop/"
SRC = {"S": D + "riverside_sumit_gupta_raw_video_cfr_nidhi_tripathi's_st_0019.mp4",
       "N": D + "riverside_nidhi_raw-video-cfr_nidhi_tripathi's st_0020.mp4"}
FONT = ImageFont.truetype(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\HelveticaNeueBold.otf"), 64)
RED = (211, 42, 48)
os.makedirs("work/co", exist_ok=True)

# a/b: source range; cut: removed spans; video: [(from, to, track)] overrides (default S);
# mute: {track: [(from, to)]}; words: caption override [(text, src_start)]
BITES = [
    dict(a=42.28, b=45.05),                                                  # journey: ups and downs
    dict(a=84.22, b=89.62),                                                  # 22 million users
    dict(a=249.55, b=253.72,                                                 # very, very dynamic, volatile
         words=[("Crypto", 249.62), ("is", 249.84), ("a", 250.04), ("very,", 250.12), ("very", 250.38),
                ("dynamic,", 251.56), ("volatile", 252.80), ("industry.", 253.26)]),
    dict(a=644.02, b=647.00),                                                # trust is the product
    dict(a=763.75, b=767.32, cut=[(765.60, 766.12)],                         # "kya, apne ek app bana li?"
         words=[("The", 763.81), ("idea", 763.93), ("to", 764.13), ("build", 764.29), ("business", 764.49),
                ("is", 764.75), ("not", 764.97), ("just", 765.15), ("about", 765.35), ("kya,", 766.18),
                ("apne", 766.54), ("ek", 766.76), ("app", 766.86), ("bana", 766.96), ("li?", 767.14)]),
    dict(a=1158.12, b=1161.18, video=[(1159.85, 1161.18, "N")]),             # world can no longer ignore
    dict(a=1221.25, b=1229.30, cut=[(1222.05, 1225.45), (1226.20, 1227.15)], # blooper
         video=[(1226.6, 1229.3, "N")], mute={"N": [(1221.0, 1222.1)], "S": [(1226.6, 1229.4)]}),
    dict(a=1510.85, b=1513.75),                                              # builder energy
    dict(a=1213.18, b=1216.80),                                              # ender
]

db = {"S": np.load("work/db_sumit.npy"), "N": np.load("work/db_nidhi.npy")}
QUIET = {"S": -45, "N": -50}
WORDS = {k: [w for s in json.load(open(f"work/{n}.json", encoding="utf-8")) for w in s["w"]]
         for k, n in (("S", "sumit"), ("N", "nidhi"))}

def q(t): return round(t * FPS) / FPS
def muted(trk, t, bite): return any(c <= t < d for c, d in bite.get("mute", {}).get(trk, []))
def subtract(iv, cuts):
    for c, d in cuts:
        iv = [x for s, e in iv for x in ((s, min(e, c)), (max(s, d), e)) if x[1] - x[0] > 1e-6]
    return iv

# ---- 1. keep-ranges per bite (explicit cuts + tighten pauses > 0.3 s down to ~0.16 s) ----
shots, captions = [], []   # shots: dict(s, e, trk, bite)   captions: per bite list of (text, src_t)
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
        # split by video track overrides
        cuts = sorted({s, e} | {q(x) for v in B.get("video", []) for x in v[:2] if s < q(x) < e})
        for x, y in zip(cuts, cuts[1:]):
            trk = next((v[2] for v in B.get("video", []) if q(v[0]) <= x + 1e-6 < q(v[1])), "S")
            shots.append(dict(s=x, e=y, trk=trk, bite=bi))
    if "words" in B: ws = B["words"]
    else:
        ws = []
        for trk in "SN":
            ws += [(w[2].strip(), w[0]) for w in WORDS[trk] if B["a"] - 0.02 <= w[0] < B["b"] - 0.05
                   and not muted(trk, w[0] + 0.05, B) and not any(c <= w[0] < d for c, d in B.get("cut", []))]
        ws.sort(key=lambda x: x[1])
    ws = [(re.sub(r",$", ".", t) if i == len(ws) - 1 else t, s) for i, (t, s) in enumerate(ws)]
    ws = [(t[0].upper() + t[1:] if i == 0 else t, s) for i, (t, s) in enumerate(ws)]
    captions.append(ws)

# merge contiguous same-track shots, then assign alternating punch-in per *visible* cut
merged = []
for p in shots:
    if merged and merged[-1]["trk"] == p["trk"] and abs(merged[-1]["e"] - p["s"]) < 1e-6: merged[-1]["e"] = p["e"]
    else: merged.append(dict(p))
for i, p in enumerate(merged):
    p["frames"] = round((p["e"] - p["s"]) * FPS)
    p["zoom"] = 1.0 if p["trk"] == "N" else (1.0 if i % 2 == 0 else 1.15)
starts = np.cumsum([0] + [p["frames"] / FPS for p in merged])
def to_out(src_t, bite):
    for i, p in enumerate(merged):
        if p["bite"] == bite and p["s"] - 1e-6 <= src_t < p["e"]: return starts[i] + src_t - p["s"]
    nxt = [i for i, p in enumerate(merged) if p["bite"] == bite and p["s"] > src_t]   # word inside a removed gap
    return starts[nxt[0]] if nxt else None
total = starts[-1]
print(f"cold open: {len(merged)} shots, {total:.2f}s")

# ---- 2. audio ----
tr = {"S": sf.read("work/sumit48.wav", dtype="float32")[0], "N": sf.read("work/nidhi48.wav", dtype="float32")[0]}
F = int(0.005 * SR); ramp = np.linspace(0, 1, F, dtype=np.float32); out = []
for p in merged:
    a, n = round(p["s"] * SR), p["frames"] * (SR // FPS)
    mix = np.zeros(n, np.float32)
    for k in "SN":
        seg = tr[k][a:a + n].copy()
        for c, d in BITES[p["bite"]].get("mute", {}).get(k, []):
            lo, hi = max(0, round((c - p["s"]) * SR)), min(n, round((d - p["s"]) * SR))
            if hi > lo: seg[lo:hi] = 0
        mix += seg
    mix[:F] *= ramp; mix[-F:] *= ramp[::-1]; out.append(mix)
sf.write("work/co/mix_raw.wav", np.concatenate(out), SR, subtype="FLOAT")
# same loudness treatment as the episode (episode mix_raw measured -28.9 LUFS -> -17)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/co/mix_raw.wav", "-af",
                "volume=11.9dB,alimiter=limit=0.89:attack=5:release=80:level=disabled", "-c:a", "pcm_s24le",
                "work/co/mix.wav"], check=True)

# ---- 3. base video (cuts + punch-ins), lossless-ish intermediate ----
ENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24", "-an"]
with open("work/co/list.txt", "w") as f:
    for i, p in enumerate(merged):
        z = p["zoom"]; cw, ch = 1280 / z, 720 / z
        vf = (f"crop={cw:.0f}:{ch:.0f}:{(1280 - cw) * 0.62:.0f}:{(720 - ch) * 0.35:.0f}," if z != 1 else "") + \
             "scale=1920:1080:flags=lanczos,setsar=1"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['s']:.6f}", "-i", SRC[p["trk"]], "-vf", vf,
                        "-frames:v", str(p["frames"]), "-c:v", "libx264", "-crf", "10", "-preset", "fast",
                        "-pix_fmt", "yuv420p", "-r", "24", "-an", f"work/co/b{i:02d}.mp4"], check=True)
        f.write(f"file 'b{i:02d}.mp4'\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "work/co/list.txt", "-c", "copy",
                "work/co/base.mp4"], check=True)

# ---- 4. captions: groups of <=4 words / ~24 chars, active word boxed in red ----
groups = []   # (out_start, out_end, [(text, out_t)])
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
    G.append((g[0][1], end, g))

def draw_caption(img, g, t):
    words = [w for w, _ in g]
    active = max((i for i, (_, s) in enumerate(g) if s <= t + 1e-6), default=0)
    space = FONT.getlength(" ")
    widths = [FONT.getlength(w) for w in words]
    x = (W - (sum(widths) + space * (len(words) - 1))) / 2
    base_y = 932                                     # top of text box like the reference
    shadow = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(shadow)
    xs = []
    for w, wd in zip(words, widths):
        xs.append(x); sd.text((x, base_y + 3), w, font=FONT, fill=150); x += wd + space
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    img.paste((0, 0, 0), (0, 0), shadow)
    d = ImageDraw.Draw(img)
    asc, desc = FONT.getmetrics()
    bx = xs[active]
    d.rounded_rectangle((bx - 12, base_y - 8, bx + widths[active] + 12, base_y + asc + desc - 2), radius=9, fill=RED)
    for w, x0 in zip(words, xs): d.text((x0, base_y), w, font=FONT, fill=(255, 255, 255))

nfr = round(total * FPS)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "work/co/base.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24",
                        "-i", "-", "-i", "work/co/mix.wav", "-map", "0:v", "-map", "1:a", *ENC[:-1],
                        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", "out/coldopen.mp4"], stdin=subprocess.PIPE)
for fi in range(nfr):
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    img = Image.frombuffer("RGB", (W, H), buf).copy()
    t = fi / FPS
    g = next((g for s, e, g in G if s - 1e-6 <= t < e), None)
    if g: draw_caption(img, g, t)
    enc.stdin.write(img.tobytes())
enc.stdin.close(); enc.wait(); dec.wait()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/co/base.mp4", "-i", "work/co/mix.wav", "-map", "0:v", "-map", "1:a",
                *ENC[:-1], "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", "out/coldopen_no_captions.mp4"], check=True)
json.dump(dict(total=total, frames=nfr, shots=merged, groups=[(s, e, [w for w, _ in g]) for s, e, g in G]),
          open("work/co/coldopen.json", "w"), indent=0, default=float)
print("wrote out/coldopen.mp4", nfr, "frames")
