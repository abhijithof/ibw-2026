import sys, os, glob, site
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import soundfile as sf
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
for fn in ["work/a16.wav", "work/d18_16.wav"]:
    x, sr = sf.read(fn, dtype="float32")
    for a, b in [(0, 3.0), (17, 27.2), (31.3, 40.8), (40.6, 44.6), (53.2, 58.9)]:
        for prompt in [None, "IBW, Binance, Web3, crypto, India."]:
            segs, _ = m.transcribe(x[int(a*sr):int(b*sr)], language="en", beam_size=8, initial_prompt=prompt, vad_filter=False)
            print(fn[5:9], a, "P" if prompt else "-", " ".join(s.text.strip() for s in segs))
