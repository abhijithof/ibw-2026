"""Verbatim (disfluency-keeping) word list of a mic in 25 s windows -> work/<name>_verb.txt; flags repeats/fillers."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, re, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
name, A, B = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
PROMPT = "Umm, so, so I, I think, uh, we, we were... Like, the the thing is, uh, you know."
x, _ = sf.read(f"work/{name}48_dn.wav", dtype="float32")
words = []
t = A
while t < B:
    e = min(B, t + 25)
    y = resample_poly(x[int(t * 48000):int(e * 48000)], 1, 3).astype(np.float32)
    segs, _ = m.transcribe(y, word_timestamps=True, language="en", initial_prompt=PROMPT, condition_on_previous_text=False)
    for s in segs:
        for w in s.words:
            if w.start + t < e - 0.3 or e == B: words.append((w.start + t, w.end + t, w.word.strip()))
    t = words[-1][1] if words and words[-1][1] > t + 5 else e
with open(f"work/{name}_verb.txt", "w", encoding="utf-8") as f:
    line = []
    for w in words:
        line.append(f"{w[2]}[{w[0]:.2f}]")
        if len(line) == 12: f.write(" ".join(line) + "\n"); line = []
    f.write(" ".join(line) + "\n")
norm = lambda s: re.sub(r"[^a-z']", "", s.lower())
for i in range(1, len(words)):
    a, b = norm(words[i - 1][2]), norm(words[i][2])
    if (a and a == b) or b in ("uh", "um", "umm", "uhm"):
        ctx = " ".join(w[2] for w in words[max(0, i - 4):i + 5])
        print(f"{words[i-1][0]:8.2f}-{words[i][1]:8.2f}  {ctx}")
