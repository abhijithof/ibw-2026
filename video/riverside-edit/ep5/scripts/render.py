"""Render work/edl.json -> out/offstage_kashif_raza_greenscreen.mp4 (1920x1080, 24fps).
Audio: DeepFilterNet-denoised mics, each levelled to the same speech loudness, presence EQ + compression, -14 LUFS."""
import json, subprocess, os, hashlib, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
FPS, SR = 24, 48000
SPF = SR // FPS
D = "C:/Users/USER/Downloads/Telegram Desktop/"
SRC = {"A": D + "riverside_kashif_raza_raw_video_cfr_nidhi_tripathi's_st_9827.mp4",
       "N": D + "riverside_nidhi_raw-video-cfr_nidhi_tripathi's st_5396.mp4"}
TRACK = {"A": "kashif", "N": "nidhi"}
edl = json.load(open("work/edl.json"))
os.makedirs("work/seg", exist_ok=True); os.makedirs("out", exist_ok=True)
BG = "0x00FF00"   # chroma-key green canvas behind stacked shots
OUT = "out/offstage_kashif_raza_greenscreen.mp4"
RED = "--red" in __import__("sys").argv   # finished-look canvas: the OFFSTAGE red gradient instead of green
if RED: OUT = "work/episode_red.mp4"
TARGET = -14  # LUFS: louder + clearer voices (feedback on the IBW compilation: "audio too low")
SOLO = 0.65   # single-speaker shots at 65% of the frame, centred on the green canvas
def seg_path(p): return ("work/segred/" if RED else "work/seg/") + hashlib.md5(f"{p['s']:.4f}|{p['frames']}|{p['lay']}|{BG if p['lay']=='B' else f'solo{SOLO}'}".encode()).hexdigest()[:12] + ".mp4"

def speech_gain():
    """dB gain per mic so both voices sit at the same median speech level."""
    v = json.load(open("work/vad.json")); med = {}
    for k, n in TRACK.items():
        db = np.load(f"work/db_{n}.npy"); m = np.zeros(len(db), bool)
        for a, b in v[k]: m[int(a / 0.05):int(b / 0.05)] = True
        med[k] = float(np.median(db[m]))
    ref = max(med.values())
    return {k: ref - x for k, x in med.items()}

def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return json.loads(r[r.rindex("{"):r.rindex("}") + 1])

def audio():
    g = speech_gain(); print("speaker levelling (dB):", {k: round(x, 1) for k, x in g.items()}, flush=True)
    tr = {k: sf.read(f"work/{n}48_dn.wav", dtype="float32")[0] * np.float32(10 ** (g[k] / 20)) for k, n in TRACK.items()}
    out = []; F = int(0.004 * SR); ramp = np.linspace(0, 1, F, dtype=np.float32)
    MF = int(0.01 * SR)   # 10 ms fades around mutes
    for i, p in enumerate(edl):
        a = round(p["s"] * SR); n = p["frames"] * SPF
        mix = np.zeros(n, np.float32)
        for k, x in tr.items():
            seg = x[a:a + n].copy(); seg = np.pad(seg, (0, n - len(seg)))
            env = np.ones(n, np.float32)
            for c, d in p["mute"].get(k, []):
                lo, hi = round((c - p["s"]) * SR), round((d - p["s"]) * SR)
                lo2, hi2 = max(0, lo), min(n, hi)
                if hi2 > lo2: env[lo2:hi2] = 0
                if lo > 0: env[max(0, lo - MF):lo] = np.minimum(env[max(0, lo - MF):lo], np.linspace(1, 0, MF, dtype=np.float32)[MF - (lo - max(0, lo - MF)):])
                if hi < n: env[hi:min(n, hi + MF)] = np.minimum(env[hi:min(n, hi + MF)], np.linspace(0, 1, MF, dtype=np.float32)[:min(n, hi + MF) - hi])
            mix += seg * env
        jump_in = i == 0 or abs(edl[i - 1]["e"] - p["s"]) > 1e-6
        jump_out = i == len(edl) - 1 or abs(edl[i + 1]["s"] - p["e"]) > 1e-6
        if jump_in: mix[:F] *= ramp
        if jump_out: mix[-F:] *= ramp[::-1]
        out.append(mix)
    y = np.concatenate(out)
    sf.write("work/mix_raw.wav", y, SR, subtype="FLOAT")
    # gentle compression to even out loud/soft passages, then one static gain to -16 LUFS + true-peak-safe limiter
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/mix_raw.wav", "-af",
                    "highpass=f=80,equalizer=f=220:t=q:w=1:g=-2.5,equalizer=f=3500:t=q:w=1.2:g=3,treble=g=2:f=9000,"
                    "acompressor=threshold=-24dB:ratio=3:attack=8:release=180:knee=6:makeup=3",
                    "-c:a", "pcm_f32le", "work/mix_comp.wav"], check=True)
    m = loudness("work/mix_comp.wav")
    gain = TARGET - float(m["input_i"])
    print(f"audio: {float(m['input_i']):.1f} LUFS -> gain {gain:+.1f} dB", flush=True)
    for _ in range(3):   # the limiter shaves a little loudness off hot voices: nudge the gain until we land on -16
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/mix_comp.wav", "-af",
                        f"volume={gain:.2f}dB,alimiter=limit=0.84:attack=5:release=80:level=disabled",
                        "-ar", "48000", "-c:a", "pcm_s24le", "work/mix.wav"], check=True)
        m = loudness("work/mix.wav")
        if abs(float(m["input_i"]) - TARGET) < 0.3: break
        gain += TARGET - float(m["input_i"])
    print(f"final: {m['input_i']} LUFS, {m['input_tp']} dBTP, LRA {m['input_lra']}", flush=True)

ENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24", "-an"]
def seg(i):
    CANVAS = (f"[{2 if edl[i]['lay'] == 'B' else 1}:v]format=rgb24,setsar=1[bg];" if RED else f"color={BG}:s=1920x1080:r=24[bg];")
    p = edl[i]; outp = seg_path(p)
    if os.path.exists(outp + ".ok"): return
    t = f"{p['s']:.6f}"
    if p["lay"] == "B":
        inp = ["-ss", t, "-i", SRC["N"], "-ss", t, "-i", SRC["A"]]
        fc = (CANVAS +
              "[0:v]scale=864:486:flags=lanczos,setsar=1[n];[1:v]scale=864:486:flags=lanczos,setsar=1[s];"
              "[bg][n]overlay=64:297:shortest=1[t];[t][s]overlay=992:297:shortest=1[v]")
    else:
        inp = ["-ss", t, "-i", SRC[p["lay"]]]
        w, h = round(1920 * SOLO / 2) * 2, round(1080 * SOLO / 2) * 2
        fc = (CANVAS + f"[0:v]scale={w}:{h}:flags=lanczos,setsar=1[s];"
              f"[bg][s]overlay={(1920 - w) // 2}:{(1080 - h) // 2}:shortest=1[v]")
    if RED: inp = inp + ["-loop", "1", "-framerate", "24", "-i", "work/assets/bg.png"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", fc, "-map", "[v]",
                    "-frames:v", str(p["frames"]), *ENC, outp], check=True)
    open(outp + ".ok", "w").close()

if __name__ == "__main__":
    import sys
    os.makedirs("work/segred", exist_ok=True)
    if "--reuse-audio" not in sys.argv or not os.path.exists("work/mix.wav"): audio()
    if "--audio-only" in sys.argv: raise SystemExit
    with ThreadPoolExecutor(4) as ex:
        for k, _ in enumerate(ex.map(seg, range(len(edl)))):
            if k % 10 == 0: print(f"video {k}/{len(edl)}", flush=True)
    with open("work/concat.txt", "w") as f:
        for i in range(len(edl)): f.write(f"file '{seg_path(edl[i])[5:]}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "work/concat.txt",
                    "-i", "work/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", OUT], check=True)
    print("DONE", flush=True)
