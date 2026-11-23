"""Word timings (source seconds) of short windows of a guest's denoised IBW window. usage: peek.py guest a-b a-b ..."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, os, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(__file__))
from guests import WIN
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
g = sys.argv[1]; off = WIN[g][0]
for r in sys.argv[2:]:
    A, B = map(float, r.split("-"))
    x, _ = sf.read(f"work/aud/{g}.wav", dtype="float32", start=int((A - off) * 48000), stop=int((B - off) * 48000))
    x = resample_poly(x, 1, 3).astype(np.float32)
    segs, _ = m.transcribe(x, word_timestamps=True, language="en", condition_on_previous_text=False)
    print(f"--{g} {r}:", " ".join(f"{w.word.strip()}[{w.start+A:.2f}-{w.end+A:.2f}]" for s in segs for w in s.words))
