exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import json, sys, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
x, sr = sf.read("out/coldopen_tajinder_voice.wav", dtype="float32")
if x.ndim > 1: x = x.mean(1)
x = resample_poly(x, 1, 3).astype(np.float32)
meta = json.load(open("work/co/coldopen.json", encoding="utf-8"))
st = sorted({round(p["t0"], 3) for p in meta["shots"] if p["first"]}) + [meta["total"]]
for a, b in zip(st, st[1:]):
    seg = x[int(a * 16000):int(b * 16000)]
    segs, _ = m.transcribe(np.pad(seg, 8000), word_timestamps=True, language="en", condition_on_previous_text=False)
    print(f"{a:6.2f}-{b:6.2f}:", " ".join(f"{w.word.strip()}[{w.start-0.5+a:.2f}-{w.end-0.5+a:.2f}]" for s in segs for w in s.words))
