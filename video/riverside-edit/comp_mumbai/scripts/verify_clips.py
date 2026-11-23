"""Re-hear every clip of the built voice stem on its own (no VAD), to check each bite's first and last words."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import json, numpy as np, soundfile as sf, sys; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
tl = json.load(open("work/timeline.json")); v = sf.read("work/voice.wav", dtype="float32")[0]
if v.ndim > 1: v = v.mean(1)
for c in tl["clips"]:
    x = resample_poly(v[int(c["t0"] * 48000):int(c["t1"] * 48000)], 1, 3).astype(np.float32)
    s, _ = m.transcribe(x, language="en", word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    print(f"{c['g']:9s} {c['t0']:6.2f}-{c['t1']:6.2f}:", " ".join(w.word.strip() for z in s for w in z.words))
