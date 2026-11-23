"""DeepFilterNet3 speech denoise of each 48k mic track (run with dfenv python). Chunked with crossfades."""
import sys, numpy as np, soundfile as sf, torch
from df.enhance import init_df, enhance
W = "C:/Users/USER/riverside-edit/ep4/work/"
model, st, _ = init_df()
CH, OV = 30 * 48000, 48000           # 30 s chunks, 1 s overlap
for name in sys.argv[1:]:
    x, sr = sf.read(W + name + "48.wav", dtype="float32"); assert sr == 48000
    out = np.zeros_like(x); wsum = np.zeros_like(x)
    fade = np.linspace(0, 1, OV, dtype=np.float32)
    for a in range(0, len(x), CH - OV):
        b = min(len(x), a + CH)
        y = enhance(model, st, torch.from_numpy(x[a:b])[None], atten_lim_db=None)[0].numpy()
        w = np.ones(b - a, np.float32)
        if a > 0: w[:OV] = fade[:b - a]
        if b < len(x): w[-OV:] = np.minimum(w[-OV:], fade[::-1])
        out[a:b] += y * w; wsum[a:b] += w
        if b == len(x): break
    out /= np.maximum(wsum, 1e-6)
    sf.write(W + name + "48_dn.wav", out, sr, subtype="FLOAT")
    print("denoised", name, flush=True)
