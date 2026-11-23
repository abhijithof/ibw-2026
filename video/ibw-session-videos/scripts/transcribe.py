"""Transcribe a long wav with faster-whisper (turbo) -> JSON segments + readable txt.
usage: python transcribe.py in.wav out_prefix
"""
import sys, json, time, os, glob, site
for d in glob.glob(os.path.join(site.getsitepackages()[-1], "nvidia", "*", "bin")):
    os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel

src, out = sys.argv[1], sys.argv[2]
m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="float16")
t0 = time.time()
segs, info = m.transcribe(src, language="en", vad_filter=True, beam_size=1,
                          condition_on_previous_text=False)
rows = []
with open(out + ".txt", "w", encoding="utf-8") as f:
    for s in segs:
        rows.append({"s": round(s.start, 2), "e": round(s.end, 2), "t": s.text.strip()})
        h, r = divmod(int(s.start), 3600); mi, se = divmod(r, 60)
        f.write(f"[{h}:{mi:02d}:{se:02d}] {s.text.strip()}\n")
        f.flush()
json.dump(rows, open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False)
print("done", len(rows), "segments in", round(time.time() - t0), "s")
