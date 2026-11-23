import os, glob, site
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import soundfile as sf
from faster_whisper import WhisperModel
m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="float16")
x, sr = sf.read("work/a16.wav", dtype="float32")
for a, b in [(14.9, 16.9), (39.3, 40.9)]:
    segs, _ = m.transcribe(x[int(a*sr):int(b*sr)], language="en", beam_size=5, word_timestamps=True)
    print(a, [(round(w.start + a, 2), round(w.end + a, 2), w.word) for s in segs for w in s.words], flush=True)
