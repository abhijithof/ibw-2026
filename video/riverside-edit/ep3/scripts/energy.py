import numpy as np, soundfile as sf
W = "C:/Users/USER/riverside-edit/ep3/work/"
def rms(path, hop=0.05):
    a, sr = sf.read(path, dtype="float32")
    h = int(sr*hop); k = len(a)//h
    return 20*np.log10(np.sqrt((a[:k*h].reshape(k,h)**2).mean(1)+1e-10))
for suf in ["", "_dn"]:
    g, n = rms(W+f"tajinder48{suf}.wav"), rms(W+f"nidhi48{suf}.wav")
    k = min(len(g), len(n)); g, n = g[:k], n[:k]
    if suf: np.save(W+"db_tajinder.npy", g); np.save(W+"db_nidhi.npy", n)
    for name, x in [("tajinder", g), ("nidhi", n)]:
        print(name+suf, "pctl 5/10/50/90/99:", np.percentile(x,[5,10,50,90,99]).round(1))
    for a,b,an,bn in [(g,n,"tajinder","nidhi"),(n,g,"nidhi","tajinder")]:
        m = a > np.percentile(a,90)
        print(f"  when {an} loud: {bn} median {np.median(b[m]):.1f}")
