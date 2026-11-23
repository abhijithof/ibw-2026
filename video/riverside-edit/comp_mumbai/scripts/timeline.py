"""Stage 1: clips -> frame-accurate shot timeline, voice / music / SFX stems and the final mix.
Writes work/timeline.json (shots + sections + events), work/voice.wav, work/mix.wav."""
import json, os, sys, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from guests import GUESTS, WIN
import importlib
CL = importlib.import_module(os.environ.get("CLIPS", "clips"))          # CLIPS=clips60 builds the 60-second cut
HOOK, SECTIONS, POST = CL.HOOK, CL.SECTIONS, getattr(CL, "POST", [])

FPS, SR = 24, 48000
MUS = "C:/Users/USER/Downloads/Music/"
BOT = "C:/Users/USER/Downloads/Botanica v4 520+ SFX, Presets, and a Smart Extension to Create Faster/Botanica V4/Botanica V4/"
TITLE_LEN, OUTRO_MIN, LEAD, TAIL = getattr(CL, "TITLE_LEN", 3.5), 4.5, 0.25, 0.25      # seconds
KEEP, LONGEST, SWITCH = getattr(CL, "KEEP", 0.13), getattr(CL, "LONGEST", 0.40), getattr(CL, "SWITCH", None)
OUT = getattr(CL, "OUT", "out/offstage_ibw_compilation")
def q(t): return round(t * FPS) / FPS
import math
def q_in(t): return math.floor(t * FPS + 1e-6) / FPS      # clip starts round down and ends round up,
def q_out(t): return math.ceil(t * FPS - 1e-6) / FPS     # so frame rounding never shaves a word
QUIET_DB = getattr(CL, "QUIET_DB", 22)                  # 'quiet' = this many dB under the guest's speech level

# ---------- guest audio, levels, pause detection ----------
aud = {g: sf.read(f"work/aud/{g}.wav", dtype="float32")[0] for g in WIN}
def db_track(x, hop=0.01):
    h = int(SR * hop); k = len(x) // h
    return 20 * np.log10(np.sqrt((x[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-9)
dbs = {g: db_track(x) for g, x in aud.items()}
level = {g: float(np.percentile(d[d > -70], 70)) for g, d in dbs.items()}

def tighten(g, a, b, keep=KEEP, longest=LONGEST):
    """split [a, b) at pauses longer than `longest`, keeping `keep` s of air either side"""
    d, off = dbs[g], WIN[g][0]
    quiet = d < level[g] - QUIET_DB
    i0, i1 = int((a - off) / 0.01), int((b - off) / 0.01)
    out, s, run = [], a, None
    for i in range(i0, i1):
        if quiet[i] and run is None: run = i
        if (not quiet[i] or i == i1 - 1) and run is not None:
            ra, rb = off + run * 0.01, off + i * 0.01
            if rb - ra > longest and ra > a + 0.05 and rb < b - 0.05:
                out.append((s, ra + keep)); s = rb - keep
            run = None
    out.append((s, b))
    return out

def reframe(g, x, y):
    """split [x, y) at the quietest frame boundary near every SWITCH seconds (no audio cut, only a framing change)"""
    if not SWITCH or y - x < SWITCH * 1.6: return [(x, y)]
    d, off, out, s = dbs[g], WIN[g][0], [], x
    while y - s > SWITCH * 1.6:
        cands = [q(s + SWITCH - 0.4 + k / FPS) for k in range(int(0.8 * FPS))]
        c = min(cands, key=lambda u: d[int((u - off) / 0.01)])
        out.append((s, c)); s = c
    return out + [(s, y)]

def edge_check(g, a, b):
    """True if [a, b) starts and ends in silence (>= 80 ms under level - 30 dB on both sides of each edge)"""
    d, off = dbs[g], WIN[g][0]; thr = level[g] - 30
    def quiet(t0, t1): i0, i1 = int((t0 - off) / 0.01), int((t1 - off) / 0.01); return bool((d[i0:i1] < thr).all())
    ok_a, ok_b = quiet(a - 0.04, a + 0.04), quiet(b - 0.04, b + 0.04)
    if not (ok_a and ok_b): print(f"EDGE {g} {a:.2f}-{b:.2f}: start {'ok' if ok_a else 'IN SPEECH'}, end {'ok' if ok_b else 'IN SPEECH'}")
    return ok_a and ok_b

# ---------- shots ----------
shots, clips_out, sections = [], [], []
t = 0.0
def add_clip(g, ranges, text, kind, zoom0):
    """append the shots of one clip; returns the zoom of its last shot"""
    global t
    first, z = True, zoom0
    c0 = t
    zin = 1.16 if SWITCH else 1.07
    for a, b in ranges:
        edge_check(g, a, b)
        for x, y in tighten(g, a, b):
            x, y = q_in(x), q_out(y)
            n = round((y - x) * FPS)
            if n < 2: continue
            for k, (u, v) in enumerate(reframe(g, x, y)):              # same audio, new framing every ~SWITCH s
                m = round((v - u) * FPS)
                if not first: z = zin if z == 1.0 else 1.0               # jump cut / reframe -> alternate punch-in
                shots.append(dict(kind=kind, g=g, s=u, n=m, t0=t, zoom=z, snap=first and kind == "hook", cont=k > 0))
                t += m / FPS; first = False
    clips_out.append(dict(g=g, kind=kind, t0=c0, t1=t, text=text))
    return z

for g, ranges, text in HOOK:
    add_clip(g, ranges, text, "hook", 1.0)
hook_end = t
title_t = t
shots.append(dict(kind="title", n=round(TITLE_LEN * FPS), t0=t)); t += round(TITLE_LEN * FPS) / FPS
_post_at = len(shots) + 1
for si, (g, items) in enumerate(SECTIONS):
    s0 = t
    first_src = q(items[0][0][0][0])
    shots.append(dict(kind="hold", g=g, s=first_src, n=round(LEAD * FPS), t0=t, zoom=1.0)); t += round(LEAD * FPS) / FPS
    z = 1.0
    for ranges, text in items:
        z = 1.07 if z == 1.0 else 1.0
        z = add_clip(g, ranges, text, "main", z)
    last = shots[-1]
    shots.append(dict(kind="hold", g=g, s=q(last["s"] + (last["n"] - 1) / FPS), n=round(TAIL * FPS), t0=t, zoom=last["zoom"]))
    t += round(TAIL * FPS) / FPS
    sections.append(dict(g=g, t0=s0, t1=t))

for g, ranges, text in POST:
    add_clip(g, ranges, text, "hook", 1.0)

# ---------- music: start so the drop lands on the title card; loop the body; the track's ending plays under the outro ----------
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", MUS + "331music-motion-595452.mp3", "-ac", "2", "-ar", "48000", "work/music_src.wav"], check=True)
mx = sf.read("work/music_src.wav", dtype="float32")[0]
BEAT = 60 / 117.4538
beat0 = 0.81
grid = lambda k: beat0 + k * BEAT
kD, kE = 143, 239                     # drop after the breakdown (73.9 s); ending starts on the next phrase after the body (122.9 s)
D, E = grid(kD), grid(kE)             # body = 96 beats; its last beat is a fill, so looping back to the drop lands naturally
m0 = D - title_t                                                         # music time at video t = 0
# outro starts on the beat grid: pad the last section's tail hold so it does
out_raw = t
body_len = E - D
beats_after = (out_raw - title_t) / BEAT
out_t = title_t + np.ceil(beats_after) * BEAT
pad = round((out_t - out_raw) * FPS)
if pad and sections:                                                     # sections end on a held frame already: just hold longer
    shots[-1]["n"] += pad; t += pad / FPS; sections[-1]["t1"] = t
elif pad:                                                                # bite cut: freeze the last frame (never play past the sentence)
    last = shots[-1]
    shots.append(dict(kind="hold", g=last["g"], s=q(last["s"] + (last["n"] - 1) / FPS), n=pad, t0=t, zoom=last["zoom"], hook=True))
    t += pad / FPS
out_t = t
END_LEN = len(mx) / SR - E
outro_len = getattr(CL, "OUTRO_LEN", None) or max(OUTRO_MIN, END_LEN)
shots.append(dict(kind="outro", n=round(outro_len * FPS), t0=t)); t += round(outro_len * FPS) / FPS
total = t
N = int(round(total * SR))

music = np.zeros((N, 2), np.float32)
# 1) intro + breakdown: source [m0, D) at video [0, title_t)
a = max(0.0, m0); va = a - m0
music[int(va * SR):int(title_t * SR)] = mx[int(a * SR):int(a * SR) + int(title_t * SR) - int(va * SR)]
# 2) body: D.. then loops of [D, E) until out_t, 30 ms crossfades at the loop seam
XF = int(0.03 * SR); fin = np.linspace(0, 1, XF, dtype=np.float32)[:, None]
def seam(chunk, prev_end):
    """jumping in the source: crossfade the new chunk with the old material running on past the cut"""
    chunk = chunk.copy(); chunk[:XF] = chunk[:XF] * fin + mx[prev_end:prev_end + XF] * (1 - fin); return chunk
pos, vt, prev_end = D, title_t, None
while vt < out_t - 1e-6:
    seg_len = min(E - pos, out_t - vt)
    s0, n = int(pos * SR), int(seg_len * SR)
    chunk = mx[s0:s0 + n]
    if prev_end is not None: chunk = seam(chunk, prev_end)
    d0 = int(vt * SR)
    music[d0:d0 + len(chunk)] = chunk[:len(music) - d0]
    vt += seg_len; prev_end = s0 + n; pos = D
# 3) ending: track from E to its end under the outro
d0 = int(out_t * SR); tail = mx[int(E * SR):]
if prev_end is not None and prev_end != int(E * SR): tail = seam(tail, prev_end)
tail = tail[:N - d0]
music[d0:d0 + len(tail)] = tail
music[:int(0.25 * SR)] *= np.linspace(0, 1, int(0.25 * SR))[:, None]
music[-int(0.8 * SR):] *= np.linspace(1, 0, int(0.8 * SR))[:, None] ** 2

# ---------- voice ----------
def loud(x):
    sf.write("work/_l.wav", x, SR, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", "work/_l.wav", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_i"])
gain = {}
for g in WIN:
    parts = [aud[g][int((s["s"] - WIN[g][0]) * SR):int((s["s"] - WIN[g][0]) * SR) + s["n"] * SR // FPS]
             for s in shots if s.get("g") == g and s["kind"] in ("main", "hook")]
    if parts: gain[g] = 10 ** ((-18 - loud(np.concatenate(parts))) / 20)
voice = np.zeros(N, np.float32)
F = int(0.015 * SR); ramp = np.linspace(0, 1, F, dtype=np.float32)
for s in shots:
    if s["kind"] not in ("main", "hook"): continue
    g = s["g"]; a = int((s["s"] - WIN[g][0]) * SR); n = s["n"] * SR // FPS
    seg = aud[g][a:a + n] * gain[g]; seg = np.pad(seg, (0, n - len(seg)))
    if not s.get("cont"): seg[:F] *= ramp                               # no fade inside a reframe split (audio is continuous)
    nxt = shots[shots.index(s) + 1] if shots.index(s) + 1 < len(shots) else None
    if not (nxt and nxt.get("cont")): seg[-F:] *= ramp[::-1]
    d0 = int(round(s["t0"] * SR)); voice[d0:d0 + n] += seg[:N - d0]
sf.write("work/voice_raw.wav", voice, SR, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/voice_raw.wav", "-af",
                "highpass=f=80,equalizer=f=220:t=q:w=1:g=-2.5,equalizer=f=3500:t=q:w=1.2:g=3,treble=g=2:f=9000,"
                "acompressor=threshold=-24dB:ratio=3:attack=8:release=180:knee=6:makeup=3", "-c:a", "pcm_f32le",
                "work/voice_c.wav"], check=True)
voice = sf.read("work/voice_c.wav", dtype="float32")[0]
VOICE_LUFS = -16                                                         # voice sits right on top; music is set under it
voice *= np.float32(10 ** ((VOICE_LUFS - loud(voice)) / 20))
sf.write("work/voice.wav", voice, SR, subtype="FLOAT")

# ---------- ducking: music sits under speech, opens up between lines and on the cards ----------
env = np.zeros(N // 480 + 1, np.float32)                                 # 10 ms frames
vd = db_track(voice)
speech = np.convolve((vd > -45).astype(float), np.ones(25), "same") > 0  # +-125 ms hang
lvl = np.full(len(env), -6.0)                                            # cards / gaps (dB)
for s in shots:
    i0, i1 = int(s["t0"] * 100), min(len(speech), int((s["t0"] + s["n"] / FPS) * 100))
    if s["kind"] == "hook": lvl[i0:i1] = np.where(speech[i0:i1], -15.0, -8.0)
    elif s["kind"] in ("main", "hold"): lvl[i0:i1] = np.where(speech[i0:i1], -20.0, -13.0)
    else: lvl[i0:i1] = -5.0
lvl = lvl[:len(env)]; lvl[len(speech):] = -5.0
sm = np.copy(lvl)                                                        # attack 60 ms down, release 350 ms up
for i in range(1, len(sm)):
    k = 0.15 if lvl[i] < sm[i - 1] else 0.028
    sm[i] = sm[i - 1] + k * (lvl[i] - sm[i - 1])
g_env = np.interp(np.arange(N) / SR, np.arange(len(sm)) * 0.01, 10 ** (sm / 20)).astype(np.float32)
mus_rms = np.sqrt((mx[int(D * SR):int(E * SR)] ** 2).mean())
music *= (10 ** (-20 / 20) / mus_rms) * g_env[:, None]                    # body at ~-20 dBFS RMS before ducking

# ---------- SFX ----------
sfx = np.zeros((N, 2), np.float32)
def load(f):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "2", "-ar", "48000", "-c:a", "pcm_f32le", "work/_s.wav"], check=True)
    return sf.read("work/_s.wav", dtype="float32")[0]
def place(f, at, db, align="onset", lead=None):
    """lead: start the sound at most `lead` s before `at` (trims a long rise so it can't mask the last words)"""
    y = load(f) * np.float32(10 ** (db / 20))
    if align == "end": at -= len(y) / SR
    elif align == "peak": at -= np.argmax(np.abs(y).max(1)) / SR
    if lead is not None and at < at_ref(f, at, y, align) - lead:
        cut = int(round((at_ref(f, at, y, align) - lead - at) * SR)); y = y[cut:].copy(); at += cut / SR
        k = min(len(y), int(0.05 * SR)); y[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
    d0 = int(round(at * SR))
    if d0 < 0: y = y[-d0:]; d0 = 0
    n = min(len(y), N - d0); sfx[d0:d0 + n] += y[:n]
def at_ref(f, at, y, align):
    """the moment the sound was aligned to"""
    return at + (np.argmax(np.abs(y).max(1)) / SR if align == "peak" else len(y) / SR if align == "end" else 0)
WH = [BOT + "Transition ⏩/Whoosh/Deep, Mini, Whoosh (10).wav", MUS + "makoto-ae-swoosh-5-359829.mp3",
      BOT + "Transition ⏩/Whoosh/Deep, Mini, Whoosh (2).wav", MUS + "ksjsbwuil-whoosh3-481204.mp3"]
place(BOT + "Impact & Hit 🔨/Hit Impact (with fx) (4).wav", 0.0, -14)
hook_clips = [c for c in clips_out if c["kind"] == "hook"]
for i, c in enumerate(hook_clips[1:]): place(WH[i % len(WH)], c["t0"], -16, align="peak", lead=0.15)
place(MUS + "dragon-studio-cinematic-riser-03-414575.mp3", title_t, -21, align="end")
place(MUS + "lucadialessandro-cinematic-impact-464937.mp3", title_t, -9)
place(MUS + "dragon-studio-pop-402324.mp3", title_t + 0.55, -15)
for i, sc in enumerate(sections):
    place(MUS + "dragon-studio-whoosh-cinematic-376875.mp3" if i % 2 == 0 else MUS + "makoto-ae-swoosh-5-359829.mp3", sc["t0"], -13, align="peak", lead=0.4)
    place(MUS + "dragon-studio-pop-402324.mp3", sc["t0"] + 0.35, -18)
place(MUS + "dragon-studio-whoosh-cinematic-376875.mp3", out_t, -13, align="peak", lead=0.4)
outro_hit = out_t + 3 * BEAT                                             # the track's last big hit (beat 242)
place(MUS + "lucadialessandro-cinematic-impact-464937.mp3", outro_hit, -12)

# ---------- mix ----------
mix = voice[:, None] + music + sfx
sf.write("work/bed.wav", music + sfx, SR, subtype="FLOAT")
sf.write("work/mix_raw.wav", mix, SR, subtype="FLOAT")
TARGET = -14                                                             # streaming / social loudness
i = loud(mix); g = TARGET - i
for _ in range(3):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/mix_raw.wav", "-af",
                    f"volume={g:.2f}dB,alimiter=limit=0.84:attack=5:release=80:level=disabled", "-ar", "48000", "-c:a", "pcm_s24le",
                    "work/mix.wav"], check=True)
    r = loud(sf.read("work/mix.wav", dtype="float32")[0])
    if abs(r - TARGET) < 0.3: break
    g += TARGET - r
print(f"voice in final {loud(np.repeat(voice[:, None], 2, 1) * np.float32(10 ** (g / 20))):.1f} LUFS, mix {r:.1f} LUFS, total {total:.2f}s, hook {hook_end:.2f}s, title at {title_t:.2f}, outro at {out_t:.2f} ({outro_len:.2f}s)")
json.dump(dict(shots=shots, clips=clips_out, sections=sections, total=total, title_t=title_t, out_t=out_t, out=OUT, outro_hit=outro_hit, beat=BEAT, hook_end=hook_end,
               gain={k: float(v) for k, v in gain.items()}), open("work/timeline.json", "w"), indent=0)
