exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, json; sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
W = r"C:/Users/USER/riverside-edit/work/"
for name in sys.argv[1:]:
    segs, info = m.transcribe(W+name+".wav", word_timestamps=True, vad_filter=True, language="en",
                              vad_parameters=dict(min_silence_duration_ms=400))
    out = []
    for s in segs:
        out.append({"s":round(s.start,2),"e":round(s.end,2),"t":s.text,"w":[[round(w.start,2),round(w.end,2),w.word,round(w.probability,2)] for w in (s.words or [])]})
    json.dump(out, open(W+name+".json","w",encoding="utf-8"), ensure_ascii=False, indent=0)
    print("done", name, len(out), flush=True)
