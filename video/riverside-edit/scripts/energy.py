import numpy as np, wave, json
W = r"C:/Users/USER/riverside-edit/work/"
def rms(name, hop=0.05):
    w = wave.open(W+name+".wav"); n = w.getnframes(); sr = w.getframerate()
    a = np.frombuffer(w.readframes(n), np.int16).astype(np.float32)/32768
    h = int(sr*hop); k = len(a)//h
    r = np.sqrt((a[:k*h].reshape(k,h)**2).mean(1)+1e-10)
    return 20*np.log10(r)
s, n = rms("sumit"), rms("nidhi")
k = min(len(s), len(n)); s, n = s[:k], n[:k]
np.save(W+"db_sumit.npy", s); np.save(W+"db_nidhi.npy", n)
for name, x in [("sumit", s), ("nidhi", n)]:
    print(name, "pctl 10/50/90/99:", np.percentile(x,[10,50,90,99]).round(1))
# when one is clearly loud, how loud is the other (bleed)?
for a,b,an,bn in [(s,n,"sumit","nidhi"),(n,s,"nidhi","sumit")]:
    m = a > np.percentile(a,90)
    print(f"when {an} loud: {bn} median {np.median(b[m]):.1f}")
