import sys, os, glob, site
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import soundfile as sf, librosa, functools; print = functools.partial(print, flush=True)
from faster_whisper import WhisperModel
CL = [(14.9, 16.9), (20.6, 25.0), (27.3, 29.5), (34.8, 40.2), (41.9, 44.2)]
for name in ["large-v3"]:
    try: m = WhisperModel(name, device="cuda", compute_type="float16")
    except Exception as e: print(name, "ERR", e); continue
    for fn in ["work/a16.wav", "work/proc.wav"]:
        x, sr = sf.read(fn, dtype="float32")
        if sr != 16000: x = librosa.resample(x, orig_sr=sr, target_sr=16000); sr = 16000
        for a, b in CL:
            segs, _ = m.transcribe(x[int(a*sr):int(b*sr)], language="en", beam_size=5, vad_filter=False, condition_on_previous_text=False)
            print(name[-12:], fn[5:9], a, "|", " ".join(s.text.strip() for s in segs))
