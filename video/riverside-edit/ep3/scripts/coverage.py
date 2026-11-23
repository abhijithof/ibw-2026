"""Find stretches where a mic clearly has speech but the transcript has no words (whisper drop-outs/hallucinations)."""
import json, numpy as np, sys
from collections import Counter
W = "work/"
for name, key in (("tajinder","tajinder"),("nidhi","nidhi")):
    db = np.load(W+f"db_{key}.npy"); segs = json.load(open(W+name+".json", encoding="utf-8"))
    cov = np.zeros(len(db), bool)
    for s in segs:
        for w in s["w"]: cov[int(w[0]/0.05):int(w[1]/0.05)+2] = True
    loud = db > (-35 if name=="tajinder" else -40)
    miss = loud & ~cov
    # group misses into runs (allowing gaps of 1 s)
    idx = np.flatnonzero(miss); runs=[]
    for i in idx:
        if runs and i - runs[-1][1] <= 20: runs[-1][1] = i
        else: runs.append([i,i])
    big = [(a*0.05, b*0.05, miss[a:b+1].sum()*0.05) for a,b in runs if miss[a:b+1].sum()*0.05 > 1.0]
    print(name, "uncovered speech runs >1s:", [(round(a,1), round(b,1), round(d,1)) for a,b,d in big])
    c = Counter(s["t"].strip() for s in segs); print("  repeated segments:", [(t,n) for t,n in c.items() if n>1 and len(t)>15])
