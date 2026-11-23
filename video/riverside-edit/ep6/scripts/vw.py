"""vw.py a-b ...: verbatim words (start-end) from the last verbatim pass in a window"""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
P = "Umm, so, so I, I think, uh, we, we were... Like, the the thing is, uh, you know."
x, _ = sf.read("work/edul48_dn.wav", dtype="float32")
for r in sys.argv[1:]:
    A, B = map(float, r.split("-"))
    y = resample_poly(x[int(A*48000):int(B*48000)], 1, 3).astype(np.float32)
    segs, _ = m.transcribe(y, word_timestamps=True, language="en", initial_prompt=P, condition_on_previous_text=False)
    print(f"--{r}:", " ".join(f"{w.word.strip()}[{w.start+A:.2f}-{w.end+A:.2f}]" for s in segs for w in s.words), flush=True)
