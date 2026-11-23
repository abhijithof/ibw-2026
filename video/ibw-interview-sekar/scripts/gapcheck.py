import os, glob, site, sys
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import soundfile as sf, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
JOBS = {"IMG_9522": [(0, 6.5), (28.5, 38.5)], "IMG_9523": [(0, 8.2), (28.8, 39.5), (42.0, 47.6), (67.5, 72.6)],
        "IMG_9524": [(0, 12.5), (21.5, 33.0), (54.5, 58.5), (78.0, 84.0), (88.0, 101.0), (126.0, 132.7)]}
for b, rngs in JOBS.items():
    x, sr = sf.read(f"work2/{b}_16.wav", dtype="float32")
    for a, e in rngs:
        segs, _ = m.transcribe(x[int(a*sr):int(e*sr)], language="en", beam_size=5, word_timestamps=True, condition_on_previous_text=False)
        ws = [f"{w.word.strip()}[{w.start+a:.2f}-{w.end+a:.2f}]" for s in segs for w in s.words]
        print(b, a, e, "|", " ".join(ws), flush=True)
