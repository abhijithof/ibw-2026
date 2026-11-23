"""gaps.py guest t [t ...]: silence runs (>= 80 ms, 30 dB under the guest's speech level) within +-0.9 s of each time"""
import sys, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from guests import WIN
g = sys.argv[1]; x = sf.read(f"work/aud/{g}.wav", dtype="float32")[0]; off = WIN[g][0]
h = 480; k = len(x) // h; d = 20 * np.log10(np.sqrt((x[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-9)
lvl = np.percentile(d[d > -70], 70); q = d < lvl - 30
runs, s = [], None
for i, v in enumerate(q):
    if v and s is None: s = i
    if not v and s is not None:
        if i - s >= 8: runs.append((off + s / 100, off + i / 100))
        s = None
dips, s = [], None
q2 = d < lvl - 25
for i, v in enumerate(q2):
    if v and s is None: s = i
    if not v and s is not None:
        if i - s >= 3: dips.append((off + s / 100, off + i / 100))
        s = None
for t in map(float, sys.argv[2:]):
    dn = [f"{a:.2f}-{b:.2f}" for a, b in dips if b > t - 0.9 and a < t + 0.9]
    print(f"   dips: {', '.join(dn) or '-'}")
    near = [f"{a:.2f}-{b:.2f}" for a, b in runs if b > t - 0.9 and a < t + 0.9]
    print(f"{g} {t:.2f}: {', '.join(near) or 'NO SILENCE NEARBY'}")
