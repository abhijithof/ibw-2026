"""Render work/edl.json -> out/offstage_sumit_gupta.mp4 (1920x1080, 24fps)."""
import json, subprocess, sys, os, hashlib, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
FPS, SR = 24, 48000
SPF = SR // FPS
D = "C:/Users/USER/Downloads/Telegram Desktop/"
SRC = {"S": D + "riverside_sumit_gupta_raw_video_cfr_nidhi_tripathi's_st_0019.mp4",
       "N": D + "riverside_nidhi_raw-video-cfr_nidhi_tripathi's st_0020.mp4"}
edl = json.load(open("work/edl.json"))
os.makedirs("work/seg", exist_ok=True)
BG = "0x00FF00"   # chroma-key green canvas behind stacked shots
OUT = "out/offstage_sumit_gupta_v2_greenscreen.mp4"
def seg_path(p): return "work/seg/" + hashlib.md5(f"{p['s']:.4f}|{p['frames']}|{p['lay']}|{BG if p['lay']=='B' else ''}".encode()).hexdigest()[:12] + ".mp4"

# ---------- audio: sample-exact, both mics summed, 4 ms de-click at every jump ----------
def audio():
    tr = {k: sf.read(f"work/{n}48.wav", dtype="float32")[0] for k, n in (("S", "sumit"), ("N", "nidhi"))}
    out = []; F = int(0.004 * SR); ramp = np.linspace(0, 1, F, dtype=np.float32)
    for i, p in enumerate(edl):
        a = round(p["s"] * SR); n = p["frames"] * SPF
        mix = np.zeros(n, np.float32)
        for k, x in tr.items():
            seg = x[a:a + n].copy(); seg = np.pad(seg, (0, n - len(seg)))
            for c, d in p["mute"].get(k, []):
                lo, hi = max(0, round((c - p["s"]) * SR)), min(n, round((d - p["s"]) * SR))
                if hi > lo: seg[lo:hi] = 0
            mix += seg
        jump_in = i == 0 or abs(edl[i - 1]["e"] - p["s"]) > 1e-6
        jump_out = i == len(edl) - 1 or abs(edl[i + 1]["s"] - p["e"]) > 1e-6
        if jump_in: mix[:F] *= ramp
        if jump_out: mix[-F:] *= ramp[::-1]
        out.append(mix)
    y = np.concatenate(out)
    sf.write("work/mix_raw.wav", y, SR, subtype="FLOAT")
    # measure loudness with ffmpeg, then apply one static gain (no compression)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", "work/mix_raw.wav", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    peak = 20 * np.log10(np.abs(y).max() + 1e-9)
    g = min(-16 - float(m["input_i"]), -1.0 - peak)
    print(f"audio: {float(m['input_i']):.1f} LUFS, peak {peak:.1f} dBFS -> gain {g:+.1f} dB", flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "work/mix_raw.wav", "-af",
                    f"volume={-17 - float(m['input_i']):.1f}dB,alimiter=limit=0.89:attack=5:release=80:level=disabled",
                    "-c:a", "pcm_s24le", "work/mix.wav"], check=True)

# ---------- video pieces ----------
ENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24", "-an"]
def seg(i):
    p = edl[i]; outp = seg_path(p)
    if os.path.exists(outp + ".ok"): return
    t = f"{p['s']:.6f}"
    if p["lay"] == "B":
        inp = ["-ss", t, "-i", SRC["N"], "-ss", t, "-i", SRC["S"]]
        fc = (f"color={BG}:s=1920x1080:r=24[bg];"
              "[0:v]scale=864:486:flags=lanczos,setsar=1[n];[1:v]scale=864:486:flags=lanczos,setsar=1[s];"
              "[bg][n]overlay=64:297:shortest=1[t];[t][s]overlay=992:297:shortest=1[v]")
    else:
        inp = ["-ss", t, "-i", SRC[p["lay"]]]
        fc = "[0:v]scale=1920:1080:flags=lanczos,setsar=1[v]"
    cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", fc, "-map", "[v]",
           "-frames:v", str(p["frames"]), *ENC, outp]
    subprocess.run(cmd, check=True)
    open(outp + ".ok", "w").close()

if __name__ == "__main__":
    audio()
    with ThreadPoolExecutor(4) as ex:
        for k, _ in enumerate(ex.map(seg, range(len(edl)))):
            if k % 10 == 0: print(f"video {k}/{len(edl)}", flush=True)
    with open("work/concat.txt", "w") as f:
        for i in range(len(edl)): f.write(f"file '{seg_path(edl[i])[5:]}'\n")
    os.makedirs("out", exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "work/concat.txt",
                    "-i", "work/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart",
                    OUT], check=True)
    print("DONE", flush=True)
