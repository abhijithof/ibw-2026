"""cutcheck.py: snap every fumble cut's edges to the quietest 10 ms point nearby (guest mic), then re-hear each join
(1.6 s before + the join + 1.6 s after, guest + host summed) so each cut can be checked by ear-text.
Prints the snapped cuts as a python list for edl.py."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
sys.path.insert(0, "scripts")
from cuts import CUTS
SR = 48000
a_, _ = sf.read("work/edul48_dn.wav", dtype="float32"); n_, _ = sf.read("work/nidhi48_dn.wav", dtype="float32")
x = a_[:min(len(a_), len(n_))] + n_[:min(len(a_), len(n_))]
H = SR // 100
db = 20 * np.log10(np.sqrt((x[:len(x) // H * H].reshape(-1, H) ** 2).mean(1)) + 1e-9)
def snap(t, w=0.08):
    i0, i1 = int((t - w) * 100), int((t + w) * 100) + 1
    k = i0 + int(np.argmin(db[i0:i1]))
    return round(k / 100 + 0.005, 3), round(float(db[k]), 1)
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
P = "Umm, so, so I, I think, uh, we, we were... Like, the the thing is, uh, you know."
out = []
for c in CUTS:
    a, b = c[0], c[1]
    w = c[2] if len(c) > 2 else 0.08
    (sa, da), (sb, dbb) = snap(a, w), snap(b, w)
    out.append((sa, sb))
    pre, post = x[int((sa - 1.6) * SR):int(sa * SR)].copy(), x[int(sb * SR):int((sb + 1.6) * SR)].copy()
    F = int(0.01 * SR); r = np.linspace(0, 1, F, dtype=np.float32)
    pre[-F:] *= r[::-1]; post[:F] *= r
    y = resample_poly(np.concatenate([np.zeros(8000 * 3, np.float32), pre, post, np.zeros(8000 * 3, np.float32)]), 1, 3).astype(np.float32)
    segs, _ = m.transcribe(y, language="en", initial_prompt=P, condition_on_previous_text=False)
    print(f"({sa:.3f}, {sb:.3f})  edge dB {da:6.1f} {dbb:6.1f}  | {' '.join(s.text.strip() for s in segs)}", flush=True)
print("CUTS =", [(a, b) for a, b in out])
