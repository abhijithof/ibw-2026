"""Words in each mic's transcript that fall inside a RANGE but outside every EDL piece (dropped speech), minus deliberate cuts."""
import json, sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
edl = json.load(open("work/edl.json"))
src = open("scripts/edl.py", encoding="utf-8").read()
ns = {}; exec(src[:src.index("PRE, POST, MERGE")], ns)
R = ns["RANGES"]
for k, n in (("A", "kashif"), ("N", "nidhi")):
    miss = []
    for sg in json.load(open(f"work/{n}.json", encoding="utf-8")):
        for w in sg["w"]:
            m = (w[0] + w[1]) / 2
            inr = [r for r in R if r["a"] <= m < r["b"]]
            if not inr or any(c <= m < d for r in inr for c, d in r.get("cut", [])): continue
            if not any(p["s"] <= m < p["e"] and not any(c <= m < d for c, d in p["mute"].get(k, [])) for p in edl):
                miss.append((round(w[0], 2), w[2].strip()))
    print(k, len(miss)); print("  ", miss)
