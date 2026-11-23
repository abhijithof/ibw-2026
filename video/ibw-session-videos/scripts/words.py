"""Word-level timestamps for short windows of a recording wav.
usage: python words.py rec.wav t1 t2 ...   (window = t-25 .. t+25 s)
"""
import sys, os, glob, site, subprocess
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
import numpy as np
from faster_whisper import WhisperModel

wav = sys.argv[1]
m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="float16")
for t in map(float, sys.argv[2:]):
    a0 = max(0, t - 25)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a0), "-t", "50", "-i", wav, "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(x, language="en", word_timestamps=True, vad_filter=False,
                           condition_on_previous_text=False)
    print(f"===== around {t:.1f}")
    line, ls = [], None
    for s in segs:
        for w in s.words:
            if ls is None: ls = w.start
            line.append(w.word)
            if len(line) >= 10 or w.word.rstrip().endswith((".", "?", "!")):
                print(f"{a0 + ls:9.2f}-{a0 + w.end:9.2f} {''.join(line).strip()}")
                line, ls = [], None
    if line:
        print(f"{a0 + ls:9.2f}-      {''.join(line).strip()}")
    # loudness strip (1 s bins, dBFS) to spot applause / silence
    n = len(x) // 16000
    db = [20 * np.log10(np.sqrt(np.mean(x[i*16000:(i+1)*16000] ** 2)) + 1e-9) for i in range(n)]
    print("dB/s from", a0, ":", " ".join(f"{d:.0f}" for d in db))
