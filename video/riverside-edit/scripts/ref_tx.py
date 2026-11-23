exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys; sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
segs,_ = m.transcribe("ref/intro.wav", language="en", word_timestamps=True)
for s in segs: print(f"{s.start:6.2f}-{s.end:6.2f} {s.text}")
