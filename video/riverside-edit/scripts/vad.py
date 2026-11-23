import numpy as np, json
W = "work/"; HOP = 0.05
s = np.load(W+"db_sumit.npy"); n = np.load(W+"db_nidhi.npy")
def act(db, on, off, fill=0.4, minlen=0.2):
    a = np.zeros(len(db), bool); st = False
    for i,v in enumerate(db):
        st = v > on if not st else v > off
        a[i] = st
    # intervals
    iv=[]; i=0
    while i < len(a):
        if a[i]:
            j=i
            while j<len(a) and a[j]: j+=1
            iv.append([i*HOP, j*HOP]); i=j
        else: i+=1
    m=[]
    for x in iv:
        if m and x[0]-m[-1][1] < fill: m[-1][1]=x[1]
        else: m.append(x)
    return [x for x in m if x[1]-x[0] >= minlen]
S = act(s, -42, -47); N = act(n, -46, -52)
json.dump({"S":S,"N":N}, open(W+"vad.json","w"))
print(len(S), len(N))
