"""Transcribe the final mix and write an .srt next to the video.
Clean verbatim (fillers dropped), <=2 lines x 42 chars, <=6 s per cue, new cue on every speaker change.
Usage: python scripts/captions.py [--retranscribe] [out.srt]"""
import sys, json, re, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "out/offstage_sumit_gupta_v2_greenscreen.srt"
FPS = 24
PROMPT = ("Offstage by IBW. Host Nidhi with Sumit Gupta, co-founder of CoinDCX. Neeraj, IIT Bombay, Kota, "
          "Bittrex, Poloniex, Coinbase, Coinbase Ventures, World Economic Forum, YGL, BitOasis, "
          "Web3, Devcon, Solana Summit, ETHIndia, India Blockchain Week, Mumbai, TDS, SIP, INR, crore.")

if not os.path.exists("work/final_words.json") or "--retranscribe" in sys.argv:
    exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
    from faster_whisper import WhisperModel
    m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    segs, _ = m.transcribe("work/mix.wav", language="en", word_timestamps=True, vad_filter=True,
                           condition_on_previous_text=True, initial_prompt=PROMPT)
    words = [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]
    json.dump(words, open("work/final_words.json", "w", encoding="utf-8"), ensure_ascii=False)
words = json.load(open("work/final_words.json", encoding="utf-8"))

# ---- speaker per word: map output time -> source time via the EDL, compare the two isolated mics ----
edl = json.load(open("work/edl.json"))
starts = np.cumsum([0] + [p["frames"] / FPS for p in edl])
db = {"S": np.load("work/db_sumit.npy"), "N": np.load("work/db_nidhi.npy")}
floor = {k: np.percentile(v, 20) for k, v in db.items()}   # each mic's own noise floor
def speaker(a, b):
    score = {"S": 0.0, "N": 0.0}
    for t in np.linspace(a, b, 5):
        i = min(np.searchsorted(starts, t, "right") - 1, len(edl) - 1)
        src = edl[i]["s"] + (t - starts[i])
        k = int(src / 0.05)
        for s in score: score[s] += db[s][min(k, len(db[s]) - 1)] - floor[s]
    return max(score, key=score.get)

# ---- text clean-up ----
FILLER = {"uh", "um", "uhh", "umm", "hmm", "mm", "erm", "ah"}
words = [w for w in words if w[2] and re.sub(r"[^\w]", "", w[2].lower()) not in FILLER]
FIX = [(r"\bCoinD6\b", "CoinDCX"), (r"\bcoin ?d(?:cx|6|16|c's|cs)\b", "CoinDCX"), (r"\bIVW\b", "IBW"),
       (r"\bBitOSS\b", "BitOasis"), (r"\bBitto SS\b", "BitOasis"), (r"\bDEF CON\b", "Devcon"), (r"\bDEFCON\b", "Devcon"),
       (r"\bETH India\b", "ETHIndia"), (r"\bworld of F3\b", "world of Web3"), (r"\bTVAs paid\b", "TDS paid"),
       (r"\bDigital Seduction Network\b", "Digital Safety Network"), (r"\bCoinExpress\.? ", ""),
       (r"\bof offstage\b", "of Offstage"), (r"\s+([,.?!])", r"\1")]
def fix(t):
    for a, b in FIX: t = re.sub(a, b, t)
    return t.strip()

# ---- cue building ----
MAXL, MAXC, MAXDUR, GAP = 42, 76, 6.0, 0.7
W = [(a, b, t, speaker(a, b)) for a, b, t in words]
cues, cur = [], []
def ctext(ws): return fix(" ".join(x[2] for x in ws))
for w in W:
    if cur:
        txt = ctext(cur)
        nxt = ctext(cur + [w])
        if (w[3] != cur[-1][3] and (w[0] - cur[-1][1] > 0.15 or re.search(r"[.?!,]$", cur[-1][2]))  # speaker change
                or w[0] - cur[-1][1] > GAP or len(nxt) > MAXC or w[1] - cur[0][0] > MAXDUR
                or (re.search(r"[.?!]$", cur[-1][2]) and len(txt) > 25)
                or (re.search(r",$", cur[-1][2]) and len(txt) > 55)):
            cues.append(cur); cur = []
    cur.append(w)
if cur: cues.append(cur)

def wrap(t):
    if len(t) <= MAXL: return t
    sp = [i for i, c in enumerate(t) if c == " "]
    ok = [i for i in sp if i <= MAXL and len(t) - i - 1 <= MAXL]
    ok = ok or [min(sp, key=lambda i: max(i, len(t) - i - 1))]   # no clean split: most balanced
    best = min(ok, key=lambda i: abs(i - len(t) / 2) - (8 if t[i - 1] in ",.?!" else 0))
    return t[:best] + "\n" + t[best + 1:]
def ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
n = 0
with open(OUT, "w", encoding="utf-8") as f:
    for i, c in enumerate(cues):
        t = ctext(c)
        if not t: continue
        a = c[0][0]; b = max(c[-1][1] + 0.2, a + 1.0)
        if i + 1 < len(cues): b = min(b, cues[i + 1][0][0] - 0.05)
        n += 1
        f.write(f"{n}\n{ts(a)} --> {ts(b)}\n{wrap(t)}\n\n")
print("cues", n, "->", OUT)
