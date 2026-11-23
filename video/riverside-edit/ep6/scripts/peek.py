"""Word-level transcript of short windows (no VAD) for exact cut points. usage: peek.py name a-b a-b ..."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
name = sys.argv[1]
for r in sys.argv[2:]:
    A, B = map(float, r.split("-"))
    x, _ = sf.read(f"work/{name}48_dn.wav", dtype="float32", start=int(A*48000), stop=int(B*48000))
    x = resample_poly(x, 1, 3).astype(np.float32)
    segs, _ = m.transcribe(x, word_timestamps=True, language="en", condition_on_previous_text=False)
    print(f"--{r}:", " ".join(f"{w.word.strip()}[{w.start+A:.2f}-{w.end+A:.2f}]" for s in segs for w in s.words))
