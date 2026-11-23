import sys, json, os, glob, site
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="float16")
segs, info = m.transcribe(src, language="en", beam_size=5, word_timestamps=True, initial_prompt="Interview at IBW, India Blockchain Week 2026, with SB Sekar, Head of APAC at Binance. Crypto, Web3, India.", condition_on_previous_text=False)
rows = []
for s in segs:
    rows.append({"s": s.start, "e": s.end, "t": s.text.strip(), "w": [[w.start, w.end, w.word] for w in s.words]})
    print(f"[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}")
json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
