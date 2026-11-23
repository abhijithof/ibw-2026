import os, glob, site
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import soundfile as sf, numpy as np
from faster_whisper import WhisperModel
JOBS = [("IMG_9523", 29.2, 38.7), ("IMG_9524", 23.0, 30.8), ("IMG_9524", 81.5, 89.6), ("IMG_9522", 0, 6.2), ("IMG_9524", 2, 8.2)]
for name in ["large-v3", "mobiuslabsgmbh/faster-whisper-large-v3-turbo"]:
    m = WhisperModel(name, device="cuda", compute_type="float16")
    for b, a, e in JOBS:
        x, sr = sf.read(f"work2/{b}_16.wav", dtype="float32")
        c = x[int(a*sr):int(e*sr)].copy()
        c *= 0.1 / (np.sqrt(np.mean(c**2)) + 1e-9)        # boost to -20 dBFS
        c = np.clip(c, -1, 1)
        segs, _ = m.transcribe(c, language="en", beam_size=5, word_timestamps=True, condition_on_previous_text=False,
                               initial_prompt="Interview questions at IBW, India Blockchain Week.")
        print(name[-8:], b, a, "|", " ".join(f"{w.word.strip()}[{w.start+a:.2f}]" for s in segs for w in s.words), flush=True)
