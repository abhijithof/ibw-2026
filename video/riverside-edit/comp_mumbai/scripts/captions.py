"""Stage 2: word timings for every clip's caption text, taken from whisper on the assembled voice stem.
The text in clips.py is the truth; whisper only supplies timing (difflib alignment, gaps interpolated).
Writes work/words.json (per clip: [[word, start, end], ...] in video seconds), work/cues.json and out/offstage_ibw_compilation.srt."""
exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import json, re, sys, difflib, numpy as np, soundfile as sf; sys.stdout.reconfigure(encoding="utf-8")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel

tl = json.load(open("work/timeline.json"))
voice = sf.read("work/voice.wav", dtype="float32")[0]
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())

# one pass over the whole stem (per-clip passes hallucinate on short, abruptly-cut audio); words are then sliced per clip
segs, _ = m.transcribe(resample_poly(voice, 1, 3).astype(np.float32), word_timestamps=True, language="en",
                       condition_on_previous_text=False, vad_filter=True, vad_parameters=dict(min_silence_duration_ms=300))
ALL = [(norm(w.word), w.start, w.end) for s in segs for w in s.words if norm(w.word)]
words_out = []
for c in tl["clips"]:
    a, b = c["t0"], c["t1"]
    hyp = [h for h in ALL if a - 0.02 <= (h[1] + h[2]) / 2 < b]
    ref = c["text"].split()
    rn = [norm(w) for w in ref]
    st = [None] * len(ref); en = [None] * len(ref)
    sm = difflib.SequenceMatcher(None, rn, [h[0] for h in hyp], autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            st[blk.a + k], en[blk.a + k] = hyp[blk.b + k][1], hyp[blk.b + k][2]
    exact = sum(x is not None for x in st)
    for op, i1, i2, j1, j2 in sm.get_opcodes():                       # replaced spans: spread whisper's span over the ref words
        if op == "replace" and j2 > j1:
            s0, e0 = hyp[j1][1], hyp[j2 - 1][2]
            L = [len(w) + 1 for w in ref[i1:i2]]; cum = np.concatenate([[0], np.cumsum(L)]) / sum(L)
            for k in range(i2 - i1):
                st[i1 + k], en[i1 + k] = s0 + cum[k] * (e0 - s0), s0 + cum[k + 1] * (e0 - s0)
    # anything still unknown: interpolate by characters between known neighbours (clip edges as fallback)
    known = [i for i in range(len(ref)) if st[i] is not None]
    miss = len(ref) - len(known)
    for i in range(len(ref)):
        if st[i] is not None: continue
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        t_lo = en[lo] if lo is not None else a + 0.05; t_hi = st[hi] if hi is not None else b - 0.05
        i_lo = lo + 1 if lo is not None else 0; i_hi = hi if hi is not None else len(ref)
        L = [len(w) + 1 for w in ref[i_lo:i_hi]]; cum = np.concatenate([[0], np.cumsum(L)]) / sum(L)
        for k in range(i_hi - i_lo):
            st[i_lo + k], en[i_lo + k] = t_lo + cum[k] * (t_hi - t_lo), t_lo + cum[k + 1] * (t_hi - t_lo)
    for i in range(1, len(ref)):                                       # monotonic
        st[i] = max(st[i], st[i - 1]); en[i] = max(en[i], st[i] + 0.05)
    words_out.append(dict(kind=c["kind"], g=c["g"], t0=a, t1=b, words=[[w, round(s, 3), round(e, 3)] for w, s, e in zip(ref, st, en)]))
    print(f"{c['g']:9s} {c['kind']:4s} {a:7.2f}-{b:7.2f} exact {exact}/{len(ref)} | whisper: {' '.join(h[0] for h in hyp)[:110]}")

# ---------- cues for the main sections: <= 2 lines of <= 42 chars, broken at punctuation where possible ----------
MAXC = 42
def lines_of(ws):
    out, cur = [], ""
    for w in ws:
        if cur and len(cur) + 1 + len(w) > MAXC: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])
def balance(ws):
    """the same words in 1 line if they fit, else 2 lines split as evenly as possible (a split after punctuation wins ties)"""
    if len(" ".join(ws)) <= MAXC: return [" ".join(ws)]
    best = min(range(1, len(ws)), key=lambda k: (max(len(" ".join(ws[:k])), len(" ".join(ws[k:]))) - (6 if ws[k - 1][-1] in ",.;:?!" else 0)))
    return [" ".join(ws[:best]), " ".join(ws[best:])]
cues = []
for c in words_out:
    # cues for every clip (the SRT); on screen only the section layout draws them, hook-style clips use word-pop
    W = c["words"]; i = 0
    while i < len(W):
        best = None
        for j in range(i + 1, len(W) + 1):                             # longest run that still fits in 2 lines
            if len(lines_of([w[0] for w in W[i:j]])) > 2: break
            best = j
            if W[j - 1][0][-1] in ".?!" and j - i >= 3: break          # end cue at a sentence end
        j = best
        if j < len(W):                                                 # prefer a comma break in the last third
            for k in range(j, i + max(2, (j - i) * 2 // 3), -1):
                if W[k - 1][0][-1] in ",;:": j = k; break
        cues.append(dict(t0=W[i][1], t1=W[j - 1][2], lines=balance([w[0] for w in W[i:j]]), clip_t1=c["t1"]))
        i = j
for k, q in enumerate(cues):                                           # hold each cue until the next one (or its clip ends)
    nxt = cues[k + 1]["t0"] if k + 1 < len(cues) else 1e9
    q["t1"] = min(max(q["t1"] + 0.35, q["t1"]), nxt, q["clip_t1"]) if nxt - q["t1"] > 0.6 else nxt
json.dump(words_out, open("work/words.json", "w", encoding="utf-8"), indent=0, ensure_ascii=False)
json.dump(cues, open("work/cues.json", "w", encoding="utf-8"), indent=0, ensure_ascii=False)

def ts(t): return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)) % 1000:03d}"
srt = [(q["t0"], q["t1"], "\n".join(q["lines"])) for q in cues]
srt.sort()
with open(tl.get("out", "out/offstage_ibw_compilation") + ".srt", "w", encoding="utf-8") as f:
    for n, (a, b, t) in enumerate(srt, 1): f.write(f"{n}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
print(len(cues), "cues")
