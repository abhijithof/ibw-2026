import os, torch, json, sys
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), "lib"))
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
out = {}
for i in range(1, 9):
    p = f"C:/Users/USER/ibw-kol-compilation/work/audio/a{i}.wav"
    segs, info = m.transcribe(p, word_timestamps=True)
    segs = list(segs)
    out[i] = {"lang": info.language, "segs": [{"s": s.start, "e": s.end, "t": s.text, "w": [(w.start, w.end, w.word) for w in s.words]} for s in segs]}
    print(f"== {i} [{info.language}]")
    for s in segs: print(f"  {s.start:6.2f}-{s.end:6.2f} {s.text}")
    if info.language != "en":
        tr, _ = m.transcribe(p, task="translate")
        out[i]["en"] = [{"s": s.start, "e": s.end, "t": s.text} for s in tr]
        for s in out[i]["en"]: print(f"   EN {s['s']:6.2f}-{s['e']:6.2f} {s['t']}")
json.dump(out, open("C:/Users/USER/ibw-kol-compilation/work/transcripts.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
