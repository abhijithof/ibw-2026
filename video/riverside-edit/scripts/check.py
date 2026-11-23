exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, subprocess; sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
for a, d in [(0, 35), (1170, 30), (1290, 25), (1345, 30), (1500, 32)]:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(d), "-i", "work/mix.wav", "-ac", "1", "-ar", "16000", "work/clip.wav"], check=True)
    segs, _ = m.transcribe("work/clip.wav", language="en")
    print(f"--- {int(a//60)}:{a%60:02d}"); [print(f"  {a+s.start:7.1f} {s.text}") for s in segs]
