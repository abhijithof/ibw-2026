exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, json, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
W = r"C:/Users/USER/riverside-edit/ep6/work/"
PROMPT = "Offstage by IBW, India Blockchain Week. Host Nidhi with Edul Patel, co-founder and CEO of Mudrex. Web3, crypto, blockchain, Bitcoin, INR."
for name in sys.argv[1:]:
    x, sr = sf.read(W+name+"48_dn.wav", dtype="float32")
    x = resample_poly(x, 1, 3).astype(np.float32)
    segs, info = m.transcribe(x, word_timestamps=True, vad_filter=True, language="en", initial_prompt=PROMPT,
                              vad_parameters=dict(min_silence_duration_ms=400))
    out = []
    for s in segs:
        out.append({"s":round(s.start,2),"e":round(s.end,2),"t":s.text,"w":[[round(w.start,2),round(w.end,2),w.word,round(w.probability,2)] for w in (s.words or [])]})
    json.dump(out, open(W+name+".json","w",encoding="utf-8"), ensure_ascii=False, indent=0)
    print("done", name, len(out), flush=True)
