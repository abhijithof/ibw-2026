"""Re-transcribe a window of one track (fixes whisper hallucination loops) and splice it into work/<name>.json.
usage: retx.py name a b [--dry]"""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, json, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
name, A, B = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
W = "C:/Users/USER/riverside-edit/ep2/work/"
x, sr = sf.read(W+name+"48_dn.wav", dtype="float32", start=int(A*48000), stop=int(B*48000))
x = resample_poly(x, 1, 3).astype(np.float32)
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
segs, _ = m.transcribe(x, word_timestamps=True, vad_filter=True, language="en", condition_on_previous_text=False,
                       initial_prompt="Ashish Singhal, CoinSwitch, Lemon, crypto, bear market.")
new = [{"s":round(s.start+A,2),"e":round(s.end+A,2),"t":s.text,"w":[[round(w.start+A,2),round(w.end+A,2),w.word,round(w.probability,2)] for w in s.words]} for s in segs]
for s in new: print(f"{s['s']:7.2f}-{s['e']:7.2f}{s['t']}")
if "--dry" not in sys.argv:
    old = json.load(open(W+name+".json", encoding="utf-8"))
    keep = []
    for s in old:                                   # word-level splice: keep old words outside [A, B)
        ws = [w for w in s["w"] if w[1] <= A or w[0] >= B]
        if ws: keep.append({"s": ws[0][0], "e": ws[-1][1], "t": "".join(w[2] for w in ws), "w": ws})
    json.dump(sorted(keep+new, key=lambda s: s["s"]), open(W+name+".json","w",encoding="utf-8"), ensure_ascii=False, indent=0)
