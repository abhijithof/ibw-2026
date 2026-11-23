"""Cut each guest's IBW window out of the raw Riverside track (48 kHz mono) and DeepFilterNet-denoise it.
Run with the dfenv python. Writes work/aud/<g>.wav (denoised, starts at WIN[g][1] source seconds)."""
import subprocess, os, sys, numpy as np, soundfile as sf, torch
from df.enhance import init_df, enhance
sys.path.insert(0, os.path.dirname(__file__))
from guests import GUESTS, WIN
os.makedirs("work/aud", exist_ok=True)
model, st, _ = init_df()
for g, (a, b) in WIN.items():
    out = f"work/aud/{g}.wav"
    if os.path.exists(out): continue
    raw = f"work/aud/{g}_raw.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", GUESTS[g]["src"],
                    "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_f32le", raw], check=True)
    x, sr = sf.read(raw, dtype="float32")
    y = enhance(model, st, torch.from_numpy(x)[None], atten_lim_db=None)[0].numpy()
    sf.write(out, y, sr, subtype="FLOAT"); print("denoised", g, round(len(y) / sr, 1), "s", flush=True)
