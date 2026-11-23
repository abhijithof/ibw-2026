"""Normalise every kept submission to 1080x1920 30fps H.264 with the voice at -16 LUFS.
Usage: python scripts/prep.py [id ...]"""
import json, subprocess, sys
from pathlib import Path

SRC = Path(r"C:/Users/USER/Downloads/Telegram Desktop")
OUT = Path(__file__).resolve().parent.parent / "video" / "public" / "clips"
CLIPS = {
    "pratik":   "IMG_6772.MP4",
    "kol491":   "VID_20261026_080820_491_bsl.mp4",
    "abhishek": "lv_0_20261026103219.mp4",
    "kol4274":  "IMG_4274.mp4",
    "kol0354":  "video_2026-10-29_03-54-14.mp4",   # 464x848 Telegram copy: lanczos + light sharpen
    "abhijit":  "ibw kol fINAL.mov",
    "shyam":    "video_2026-10-29_03-53-57.mp4",
    "kol0483":  "IMG_0483.MOV",
    "kol5756":  "IMG_5756.MOV",
    # left out: "Sequence 17_3.mp4" (pre-edited promo, says "October", discount-code plug)
}
SHARPEN = {"kol0354": ",unsharp=5:5:0.6:5:5:0.0"}
AF = "highpass=f=70,lowpass=f=15000"

def loud(src):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-vn", "-af", AF + ",loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    s = r.stderr[r.stderr.rindex("{"):]
    return json.loads(s[:s.index("}") + 1])

OUT.mkdir(parents=True, exist_ok=True)
for cid in sys.argv[1:] or CLIPS:
    src = SRC / CLIPS[cid]
    m = loud(src)
    ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    vf = f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920{SHARPEN.get(cid, '')},fps=30,format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-af", f"{AF},{ln},aresample=48000", "-ac", "2",
                    "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-g", "15", "-bf", "0", "-c:a", "aac", "-b:a", "256k",
                    "-movflags", "+faststart", str(OUT / f"{cid}.mp4")], check=True)
    print(cid, "in", m["input_i"], "LUFS ->", "-16")
