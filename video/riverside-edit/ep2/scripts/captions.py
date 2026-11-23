"""Transcribe the final mix and write an .srt next to the video.
Clean verbatim (fillers dropped), <=2 lines x 42 chars, <=6 s per cue, new cue on every speaker change.
Usage: python scripts/captions.py [--retranscribe] [out.srt]"""
import sys, json, re, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "out/offstage_ashish_singhal_greenscreen.srt"
FPS = 24
PROMPT = ("Offstage by IBW. Host Nidhi with Ashish Singhal, founder of CoinSwitch and Lemon. Govind, Vimal, "
          "Amazon, Microsoft, Zynga, AIEEE, SBI, Swiggy, Ola, Uber, RBI, Supreme Court, a16z, Coinbase Ventures, HNIs, "
          "DigiVault, Ribbit, Micky Malka, Groww, Razorpay, wealth-tech, ULIPs, F&O, SEBI, KYC, FIU, PMLA, AML, "
          "Devcon, Solana Summit, ETHIndia, IBW, Kashif, crore, INR.")

if not os.path.exists("work/final_words.json") or "--retranscribe" in sys.argv:
    exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
    import soundfile as sf
    from scipy.signal import resample_poly
    from faster_whisper import WhisperModel
    m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    x, sr = sf.read("work/mix.wav", dtype="float32")
    x = resample_poly(x, 1, 3).astype(np.float32)          # whisper wants 16 kHz
    # transcribe in <=28 s chunks split at the quietest moment: one whisper window per chunk keeps punctuation reliable
    h = 800; e = 20 * np.log10(np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-9)   # 50 ms frames
    bounds, a = [0], 0
    while (len(x) - a) / 16000 > 28:
        lo, hi = a // h + 300, a // h + 560
        a = (lo + int(np.argmin(e[lo:hi]))) * h; bounds.append(a)
    bounds.append(len(x)); words = []
    for a, b in zip(bounds, bounds[1:]):
        segs, _ = m.transcribe(x[a:b], language="en", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, initial_prompt=PROMPT)
        words += [(w.start + a / 16000, w.end + a / 16000, w.word.strip(), a) for s in segs for w in s.words]
    json.dump(words, open("work/final_words.json", "w", encoding="utf-8"), ensure_ascii=False)
words = json.load(open("work/final_words.json", encoding="utf-8"))

# ---- speaker per word: map output time -> source time via the EDL, compare the two isolated mics ----
edl = json.load(open("work/edl.json"))
starts = np.cumsum([0] + [p["frames"] / FPS for p in edl])
db = {"A": np.load("work/db_ashish.npy"), "N": np.load("work/db_nidhi.npy")}
vad = json.load(open("work/vad.json"))
def speech_level(k):
    m = np.zeros(len(db[k]), bool)
    for a, b in vad[k]: m[int(a / 0.05):int(b / 0.05)] = True
    return float(np.median(db[k][m]))
level = {k: speech_level(k) for k in db}                    # each mic's typical speech level
def speaker(a, b):
    """loudest mic relative to its own speech level, ignoring audio that the edit muted"""
    score = {"A": -200.0, "N": -200.0}
    for t in np.linspace(a, b, 9):
        i = min(np.searchsorted(starts, t, "right") - 1, len(edl) - 1)
        src = edl[i]["s"] + (t - starts[i])
        for s in score:
            if any(c <= src < d for c, d in edl[i]["mute"].get(s, [])): continue
            score[s] = max(score[s], db[s][min(int(src / 0.05), len(db[s]) - 1)] - level[s])
    return max(score, key=score.get)

# ---- text clean-up ----
FILLER = {"uh", "um", "uhh", "umm", "hmm", "mm", "erm", "ah"}
words = [w for w in words if w[2] and re.sub(r"[^\w]", "", w[2].lower()) not in FILLER]
# a chunk boundary that falls mid-sentence makes whisper end the chunk with "." / "..." and capitalise the next word
COMMON = set("a all and any as at be because but by do every everyone for forget from have how in is it like listen "
             "lose market millions more most of on or our quote so take that the their them these they this to tomorrow "
             "typical we what when where whether which who will with you your".split())
for i in range(1, len(words)):
    (a0, b0, t0, c0), (a1, b1, t1, c1) = words[i - 1][:4], words[i][:4]
    if c0 != c1 and a1 - b0 < 0.5 and not t0.endswith("?") and t1.lower().strip(",.?!") in COMMON and t1[:1].isupper():
        words[i - 1] = [a0, b0, re.sub(r"(\.\.\.|\.)$", "", t0), c0]
        words[i] = [a1, b1, t1[0].lower() + t1[1:], c1]
words = [w[:3] for w in words]
FIX = [(r"\b[Cc]oin ?[Ss]witch\b", "CoinSwitch"), (r"\bIVW\b", "IBW"),
       (r"\b(?:Lebanon|Lemmon|11)\b(?= (?:as well|office|for stocks|together|has proven))", "Lemon"),
       (r"\bDEF ?CON\b", "Devcon"), (r"\bETH India\b", "ETHIndia"), (r"\b816Z\b", "a16z"), (r"\bA16Z\b", "a16z"),
       (r"\bAIEE\b", "AIEEE"), (r"\b(?:AI|ai) [Tt]riple [Ee]\b", "AIEEE"),
       (r"\b(?:INA|[Ii]n our) denominat(?:ed|or)\b", "INR denominated"),
       (r"\b(?:[Ww]ell|[Ww]ealth)[ -]?(?:[Tt]ech|taught)\b|\b[Vv]il ?tek\b|\b[Vv]eltech\b", "wealth-tech"),
       (r"\bH&M\b", "HNIs"), (r"\b[Mm]ickey\b", "Micky"), (r"\ba rebate\b", "Ribbit"), (r"\bribbit\b", "Ribbit"),
       (r"\b[Gg]row,? [Rr]aise ?a ?[Pp]ay\b", "Groww, Razorpay"), (r"\b[Rr]azor ?[Pp]ay\b", "Razorpay"),
       (r"\bGrow\b(?=, Razorpay)", "Groww"), (r"\bnot stuck\b", "North Star"), (r"\bnorth star\b", "North Star"),
       (r"\bnational inclination\b", "natural inclination"), (r"\b[Ff] ?(?:N|n|&) ?[Oo] trading\b", "F&O trading"),
       (r"\b[Dd]igi ?[Vv]ault\b", "DigiVault"), (r"\b[Cc]oins? just\b", "CoinSwitch"), (r"\b[Kk]asha\b", "Kashif"),
       (r"\breinvention of coins,? which\b", "reinvention of CoinSwitch"), (r"\bbuild coin as\b", "build CoinSwitch as"),
       (r"\b[Uu]lips\b", "ULIPs"), (r"\bMicky,? I'm\b", "Micky, I'm"), (r"\bMicky,? I\b(?!')", "Micky"),
       (r"\bupmarket\b", "up market"), (r"\bGovind is going\b", "government's going"),
       (r"\bsolving\. Millions\b", "solving millions"), (r"\bequality to\?$", "equality to"),
       (r"^Everyone who wants to invest\b", "everyone who wants to invest"),
       (r"\b[Ss]equoia [Hh]ack\b", "Sequoia Hack"), (r"\bCryptoKio\b", "crypto"), (r"\bA16[Zz]\b", "a16z"),
       (r"\bfingertrip\b", "fingertips"), (r"\bbullrun\b", "bull run"), (r"(\w) -(\w)", r"\1-\2"),
       (r"(\w) &(\w)", r"\1&\2"), (r"(\d) %", r"\1%"),
       (r"\bGovind Vimal\b", "Govind, Vimal"), (r"\bof offstage\b", "of Offstage"), (r"\s+([,.?!])", r"\1")]
def fix(t):
    for a, b in FIX: t = re.sub(a, b, t)
    return t.strip()

# ---- cue building ----
MAXL, MAXC, MAXDUR, GAP = 42, 76, 6.0, 0.7
W = [[a, b, t, speaker(a, b)] for a, b, t in words]
# a 1-2 word speaker run that isn't a complete utterance ("Sure.", "Yeah.") belongs to the nearer neighbouring run
runs = []
for i, w in enumerate(W):
    if runs and W[runs[-1][-1]][3] == w[3]: runs[-1].append(i)
    else: runs.append([i])
for r, run in enumerate(runs):
    if len(run) > 2 or re.search(r"[.?!]$", W[run[-1]][2]): continue
    gp = W[run[0]][0] - W[runs[r - 1][-1]][1] if r > 0 else 1e9
    gn = W[runs[r + 1][0]][0] - W[run[-1]][1] if r + 1 < len(runs) else 1e9
    if min(gp, gn) == 1e9: continue
    after_stop = r > 0 and re.search(r"[.?!]$", W[runs[r - 1][-1]][2])   # a sentence start joins what follows
    to = W[runs[r - 1][-1]][3] if gp <= gn and not after_stop else W[runs[r + 1][0]][3]
    for i in run: W[i][3] = to
# words after a run's last full stop (1-2 of them) are the next speaker starting early: "...ecosystem? I" | "think..."
for r in range(len(runs) - 1):
    run = [i for i in runs[r] if W[i][3] == W[runs[r][0]][3]]
    stops = [k for k, i in enumerate(run) if re.search(r"[.?!]$", W[i][2])]
    if stops and 1 <= len(run) - 1 - stops[-1] <= 2:
        for i in run[stops[-1] + 1:]: W[i][3] = W[runs[r + 1][0]][3]
cues, cur = [], []
def ctext(ws): return fix(" ".join(x[2] for x in ws))
for w in W:
    if cur:
        txt = ctext(cur)
        nxt = ctext(cur + [w])
        if (w[3] != cur[-1][3]                                                                      # speaker change
                or (w[0] - cur[-1][1] > GAP and (len(cur) > 1 or re.search(r"[.?!,]$", cur[-1][2])))
                or len(nxt) > MAXC or w[1] - cur[0][0] > MAXDUR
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
