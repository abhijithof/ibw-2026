import json, sys, re
sys.stdout.reconfigure(encoding="utf-8")
L = []
for k, n in (("A","tajinder"),("N","nidhi")):
    for s in json.load(open(f"work/{n}.json", encoding="utf-8")):
        cur = []
        for w in s["w"]:
            if cur and (w[0]-cur[-1][1] > 0.6): L.append((cur[0][0], cur[-1][1], k, "".join(x[2] for x in cur))); cur=[]
            cur.append(w)
            if re.search(r"[.?!]$", w[2].strip()) and len(cur) > 3: L.append((cur[0][0], cur[-1][1], k, "".join(x[2] for x in cur))); cur=[]
        if cur: L.append((cur[0][0], cur[-1][1], k, "".join(x[2] for x in cur)))
L.sort()
open("work/merged.txt","w",encoding="utf-8").write("\n".join(f"{a:7.2f}-{b:7.2f} {k}:{t}" for a,b,k,t in L))
