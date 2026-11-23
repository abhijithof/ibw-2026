"""Re-hear the rendered mix around every join between non-contiguous pieces (verifies cut edges)."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import json, sys, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
e = json.load(open("work/edl.json")); st = np.cumsum([0] + [p["frames"] / 24 for p in e])
x, sr = sf.read("work/mix.wav", dtype="float32"); x = x.mean(1) if x.ndim > 1 else x; x = resample_poly(x, 1, 3).astype(np.float32)
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
lo = float(sys.argv[1]) if len(sys.argv) > 1 else 0
for i in range(1, len(e)):
    gap = e[i]["s"] - e[i - 1]["e"]
    if abs(gap) < 0.3: continue
    t = st[i]; a = max(0, t - 4); b = t + 4
    segs, _ = m.transcribe(x[int(a * 16000):int(b * 16000)], language="en", word_timestamps=True, condition_on_previous_text=False)
    ws = [(w.start + a, w.word.strip()) for s in segs for w in s.words]
    out = " ".join(w for s0, w in ws if s0 < t) + "  ||  " + " ".join(w for s0, w in ws if s0 >= t)
    print(f"{int(t//60)}:{t%60:05.2f} src {e[i-1]['e']:.1f}->{e[i]['s']:.1f} (gap {gap:.1f}): {out}", flush=True)
