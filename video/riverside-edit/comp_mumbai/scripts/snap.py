"""snap.py guest t [t ...]: move each time to the quietest 10 ms frame within +-0.12 s (prints source seconds and the dB there)"""
import sys, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from guests import WIN
g = sys.argv[1]; x = sf.read(f"work/aud/{g}.wav", dtype="float32")[0]; off = WIN[g][0]
def db(t): a = int((t - off) * 48000); return 20 * np.log10(np.sqrt((x[a:a + 480] ** 2).mean()) + 1e-9)
for t in map(float, sys.argv[2:]):
    c = min(np.arange(t - 0.12, t + 0.121, 0.01), key=db)
    print(f"{t:.2f} -> {c:.2f} ({db(c):.0f} dB)")
