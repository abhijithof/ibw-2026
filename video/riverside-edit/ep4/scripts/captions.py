"""Transcribe the final mix and write an .srt next to the video.
Clean verbatim (fillers dropped), <=2 lines x 42 chars, <=6 s per cue, new cue on every speaker change.
Usage: python scripts/captions.py [--retranscribe] [out.srt]"""
import sys, json, re, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "out/offstage_sb_seker_greenscreen.srt"
FPS = 24
PROMPT = ("Offstage by IBW. Host Nidhi with SB Seker, head of APAC at Binance. Binance Academy, Binance OS, "
          "Binance Intelligence, B-Stocks, TradFi, ETFs, FX perps, pre-IPO perpetuals, Circle, USDC, USDT, stablecoins, "
          "CBDC, digital rupee, INR stablecoin, MiCA, GENIUS Act, ADGM, FATF, VDA, I4C, Sahyog, Kodex, Chainalysis, KYC, "
          "UPI, Visa, APAC, Singapore, South Korea, Web3, IBW, Devcon, Solana Summit, Mumbai, crore, lakh.")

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
    def tx(a, b, prompt):
        segs, _ = m.transcribe(x[a:b], language="en", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, initial_prompt=prompt)
        return [[w.start + a / 16000, w.end + a / 16000, w.word.strip(), a] for s in segs for w in s.words]
    def run_len(ws):                                         # longest stretch of words with no punctuation at all
        best = cur = 0
        for w in ws: cur = 0 if re.search(r"[.,?!]$", w[2]) else cur + 1; best = max(best, cur)
        return best
    prev = ""
    for a, b in zip(bounds, bounds[1:]):
        ws = tx(a, b, PROMPT)
        if run_len(ws) > 25:                                 # whisper sometimes drops into lower-case, unpunctuated mode:
            alt = tx(a, b, PROMPT + " " + prev[-300:])       # retry primed with the (punctuated) text before it
            print(f"chunk {a / 16000:7.1f}: unpunctuated run {run_len(ws)} -> {run_len(alt)} on retry")
            if run_len(alt) < run_len(ws): ws = alt
        words += ws; prev = " ".join(w[2] for w in ws)
    # a join that falls mid-sentence makes whisper end the chunk with "." and capitalise the next word:
    # re-hear 16 s centred on each join and take the punctuation / case of the words either side from that pass
    norm = lambda t: re.sub(r"[^\w']", "", t.lower())
    for b in bounds[1:-1]:
        c0, c1 = max(0, b - 8 * 16000), min(len(x), b + 8 * 16000)
        segs, _ = m.transcribe(x[c0:c1], language="en", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, initial_prompt=PROMPT)
        ctx = [(w.start + c0 / 16000, w.word.strip()) for s in segs for w in s.words]
        near = [i for i, w in enumerate(words) if abs(w[0] - b / 16000) < 2.5]
        for i in near:
            hit = [t for s, t in ctx if abs(s - words[i][0]) < 0.35 and norm(t) == norm(words[i][2])]
            if hit and hit[0] != words[i][2]: print(f"join {b / 16000:7.1f}: {words[i][2]!r} -> {hit[0]!r}"); words[i][2] = hit[0]
    # whisper sometimes skips a phrase outright. Re-hear 16 s around a suspect stretch and merge the two passes by
    # word alignment: words only the re-hearing has are inserted, but only between two stretches both passes agree on
    import bisect, difflib
    def repair(a, b, why):
        global words
        c0, c1 = max(0, int((a - 8) * 16000)), min(len(x), int((b + 8) * 16000))
        segs, _ = m.transcribe(x[c0:c1], language="en", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, initial_prompt=PROMPT)
        new = [[w.start + c0 / 16000, w.end + c0 / 16000, w.word.strip(), c0] for s in segs for w in s.words]
        lo, hi = a - 5, b + 5
        i0 = next((i for i, w in enumerate(words) if w[0] >= lo), len(words)); i1 = next((i for i, w in enumerate(words) if w[0] >= hi), len(words))
        old = words[i0:i1]; new = [w for w in new if lo <= w[0] < hi]
        ops = difflib.SequenceMatcher(None, [norm(w[2]) for w in old], [norm(w[2]) for w in new], autojunk=False).get_opcodes()
        eq = [k for k, o in enumerate(ops) if o[0] == "equal" and o[2] - o[1] >= 2]
        out, added = [], []
        for k, (op, p1, p2, q1, q2) in enumerate(ops):
            inside = eq and eq[0] < k < eq[-1]
            if op in ("insert", "replace") and inside and (q2 - q1) > (p2 - p1):
                out += new[q1:q2]; added.append(" ".join(w[2] for w in new[q1:q2]) + (f" (was {' '.join(w[2] for w in old[p1:p2])})" if p2 > p1 else ""))
            else: out += old[p1:p2]
        for k in range(1, len(out)):                         # keep times monotonic after the merge
            if out[k][0] < out[k - 1][0]: out[k] = [out[k - 1][0] + 0.01, max(out[k][1], out[k - 1][0] + 0.02)] + out[k][2:]
        print(f"{why} {a:7.1f}-{b:7.1f}: " + ("; ".join(f"+{t!r}" for t in added) or "nothing to add"))
        words = words[:i0] + out + words[i1:]
    # (1) speech in the mix with no words on it for > 1.2 s
    cov = np.zeros(len(e), bool)
    for w in words: cov[int(w[0] / 0.05):int(w[1] / 0.05) + 1] = True
    hole, holes = [], []
    for i in np.flatnonzero((e > -40) & ~cov):
        if hole and i - hole[-1] <= 6: hole.append(i)
        else:
            if hole: holes.append(hole)
            hole = [i]
    if hole: holes.append(hole)
    for hl in holes:
        if (hl[-1] + 1 - hl[0]) * 0.05 >= 1.2: repair(hl[0] * 0.05, (hl[-1] + 1) * 0.05, "hole")
    # (2) a run of >= 3 words a mic's own transcript has that the mix transcript lacks
    edl = json.load(open("work/edl.json")); st = np.cumsum([0] + [p["frames"] / FPS for p in edl])
    src = []
    for k, n in (("A", "seker"), ("N", "nidhi")):
        for sg in json.load(open(f"work/{n}.json", encoding="utf-8")):
            for w in sg["w"]:
                mid = (w[0] + w[1]) / 2
                for i, p in enumerate(edl):
                    if p["s"] <= mid < p["e"]:
                        if not any(c <= mid < d for c, d in p["mute"].get(k, [])) and norm(w[2]):
                            src.append((st[i] + w[0] - p["s"], st[i] + w[1] - p["s"], norm(w[2]), k))
                        break
    src.sort()
    def found(ws, t, tok, tol=1.5):
        starts = [v[0] for v in ws]; i = bisect.bisect_left(starts, t - tol)
        while i < len(ws) and ws[i][0] <= t + tol:
            if norm(ws[i][2]) == tok: return True
            i += 1
        return False
    runs, cur = [], []
    for w in src:
        if found(words, w[0], w[2]):
            if len(cur) >= 3: runs.append(cur)
            cur = []
        elif cur and (w[3] != cur[-1][3] or w[0] - cur[-1][1] > 1.0):
            if len(cur) >= 3: runs.append(cur)
            cur = [w]
        else: cur.append(w)
    if len(cur) >= 3: runs.append(cur)
    for run in runs: repair(run[0][0], run[-1][1], "missing " + repr(" ".join(w[2] for w in run)))
    json.dump(words, open("work/final_words.json", "w", encoding="utf-8"), ensure_ascii=False)
words = json.load(open("work/final_words.json", encoding="utf-8"))
norm = lambda t: re.sub(r"[^\w']", "", t.lower())
# lines too quiet for whisper to pick out of the mix, typed in from the isolated mic (source seconds)
MANUAL = []
_edl = json.load(open("work/edl.json")); _st = np.cumsum([0] + [p["frames"] / FPS for p in _edl])
for a, b, text in MANUAL:
    for i, p in enumerate(_edl):
        if p["s"] <= a < p["e"]:
            oa, ob = _st[i] + a - p["s"], _st[i] + min(b, p["e"]) - p["s"]
            if not any(oa - 0.2 < w[0] < ob for w in words):
                tk = text.split(); d = (ob - oa) / len(tk)
                words = sorted(words + [[oa + j * d, oa + (j + 1) * d, t, -1] for j, t in enumerate(tk)], key=lambda w: w[0])
            break
# whisper's silence hallucinations
toks = [norm(w[2]) for w in words]
for i in range(len(words) - 3, -1, -1):
    if toks[i:i + 3] == ["thanks", "for", "watching"] or toks[i:i + 4] == ["thank", "you", "for", "watching"]:
        n = 3 if toks[i] == "thanks" else 4; print("dropped hallucination at", round(words[i][0], 1)); del words[i:i + n]
# "next" "-gen" -> "next-gen"
for i in range(len(words) - 1, 0, -1):
    if words[i][2].startswith("-"): words[i - 1][1] = words[i][1]; words[i - 1][2] += words[i][2]; del words[i]
# word-sequence fixes (whisper's sentence breaks in the wrong place, misheard bits); matched on bare lower-case words
SEQFIX = [("licensing has led me", ["licensing,", "has", "led", "me"]),
          ("globally two three billion users", ["globally,", "to", "3", "billion", "users,"]),
          ("corporate goal is we have to tap", ["corporate", "goal", "is,", "we", "have", "to", "tap"]),
          ("find an access to us equities", ["find", "an", "access", "to", "US", "equities,"]),
          ("ecosystem in build up you already have the labor pool in india for example",
           ["ecosystem", "buildup.", "You", "already", "have", "the", "labor", "pool", "in", "India.", "For", "example,"]),
          ("choose issues you can", ["choose.", "You", "can"]),
          ("with legalists legal enforcement agencies", ["with", "law", "enforcement", "agencies"]),
          ("i think the question is what does it mean for them",
           ["I", "don't", "think", "the", "question", "is", "what", "does", "it", "mean", "for", "them."]),
          ("in india right the fact", ["in", "India,", "right?", "The", "fact"]),
          ("weeks weeks", ["weeks."]),
          ("builders right and providing", ["builders,", "right,", "and", "providing"]),
          ("others cover less around", ["others", "coalesce", "around"]),
          ("happening and you know i think over time they", ["happening,", "and,", "you", "know,", "I", "think", "over", "time,", "they"]),
          ("it's just recalling from memory right so because", ["Just", "recalling", "from", "memory,", "right,", "because"])]
toks = [norm(w[2]) for w in words]
for pat, rep in SEQFIX:
    pt = pat.split(); hit = False
    for i in range(len(words) - len(pt), -1, -1):
        if toks[i:i + len(pt)] == pt:
            old = words[i:i + len(pt)]
            new = [[old[min(k, len(old) - 1)][0], old[min(k, len(old) - 1)][1], t] + old[0][3:] for k, t in enumerate(rep)]
            new[-1][1] = old[-1][1]
            words[i:i + len(pt)] = new; toks[i:i + len(pt)] = [norm(t) for t in rep]; hit = True
    if not hit: print("SEQFIX unused:", pat)

# whisper's stand-alone "Right." after a full stop is the tag question on the sentence before: "somewhere. Right." -> "somewhere, right?"
for i in range(1, len(words)):
    if norm(words[i][2]) == "right" and words[i][2][:1] == "R" and words[i - 1][2].endswith(".") and not words[i - 1][2].endswith(".."):
        words[i - 1][2] = words[i - 1][2][:-1] + ","; words[i][2] = "right?"

# ---- speaker per word: map output time -> source time via the EDL, compare the two isolated mics ----
edl = json.load(open("work/edl.json"))
starts = np.cumsum([0] + [p["frames"] / FPS for p in edl])
db = {"A": np.load("work/db_seker.npy"), "N": np.load("work/db_nidhi.npy")}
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
words = [w[:3] for w in words]
FIX = [(r"\b[Oo]ff ?s(?:ets|age|tage)\b", "Offstage"), (r"\bIVW\b", "IBW"), (r"\bDEF ?CON\b", "Devcon"),
       (r"\b(?:Bannas|Panas|Banas|Bonnets|Finance)(?='s|\b)", "Binance"), (r"\bEDGM\b", "ADGM"), (r"\bMECA\b", "MiCA"),
       (r"\b[Gg]enius [Aa]ct\b", "GENIUS Act"), (r"\b[Cc]hain [Aa]nalysis\b", "Chainalysis"), (r"\bFedAff\b", "FATF"),
       (r"\b[Tt]rad-?[Ff]i\b", "TradFi"), (r"\b[Bb] ?-?[Ss]tocks\b", "B-Stocks"), (r"\bAPEC\b", "APAC"),
       (r"\bSekhar\b", "Seker"), (r"\b[Mm]r\.? (?=Seker)", "Mr. "), (r"\bHello Mr\.", "Hello, Mr."),
       (r"\bThank you, so much\b", "Thank you so much"), (r"\bindia(?='s|\b)", "India"),
       (r"\bon-RAM, off-RAM\b", "on-ramp, off-ramp"), (r"\bon-RAM\b", "on-ramp"),
       # misheard words and numbers (checked against the isolated mics)
       (r"\ba huge trade (?:fire|for you)\b", "a huge TradFi year"), (r"\bspecifically settled\b", "physically settled"),
       (r"\b45 billion to about 28\b", "4.5 billion to about 28"), (r"\babout 4% week on week\b", "about 40% week on week"),
       (r"\b9% of our direct\b", "90% of our direct"), (r"\bover 6% of the trading\b", "over 60% of the trading"),
       (r"\b29 to 3%", "29.9, 29 to 30%"), (r"\babout 83 to \$84\b", "about $83 to $84"), (r"\$46 billion\b", "$4.6 billion"),
       (r"\b70,? ?000 ?-75,? ?000\b", "70,000 to 75,000"), (r"\b70000-75000\b", "70,000 to 75,000"),
       (r"\bsquad volume\b", "spot volume"), (r"\bcurrency-begging\b", "currency-pegging"),
       (r"\bpremise is expect to a single\b", "premise is pegged to a single"), (r"\blegal guarantee right\b", "legally guaranteed right"),
       (r"\bwhere, an, you know,", "where, and, you know,"), (r"\ball of class instruments\b", "all asset class instruments"),
       (r"\bprivate markets, stablecoins\b", "private market stablecoins"),
       (r"\bAnd then they can do the same, in my view\b", "And India can do the same, in my view"),
       (r"\bnortheast, south, and west\b", "north, east, south, and west"),
       (r"\bAnd we have obviously we have\b", "And we have, obviously, we have"),
       (r"\bSecondly they\b", "Secondly, they"), (r"\bat all times, thirdly they\b", "at all times. Thirdly, they"),
       (r"\bcrypto to fiat, servicing\b", "crypto to fiat servicing"),
       (r"\bwhat is the, then, you know, the, net\b", "what is then, you know, the net"), (r"\bnext tax impact\b", "net tax impact"),
       (r"\boutcomes, not what they're doing\b", "outcomes not of their doing"),
       (r"\bothers cover less around\b", "others coalesce around"), (r"\bhappened in UDPI\b", "happened with UPI"),
       (r"\bthe entire I'm not going to like break\b", "the entire, I'm not going to, like, break"),
       (r"\bthat we, Binance, we don't we don't do optics\b", "that we, by any means, we don't do optics"),
       (r"\bbuilding up the builders right\? And providing\b", "building up the builders, right, and providing"),
       (r"\band you know I think over time they\b", "and, you know, I think over time, they"),
       (r"\bfor this to scale (?:in India|immediately)\.", "for this to scale up."), (r"\b12-24 months\b", "12 to 24 months"),
       (r"([a-z]) you know,", r"\1, you know,"), (r"\b(?:[Nn]ot|[Nn]od|north) [Ss]tar\b", "North Star"),
       (r"(\w) -(\w)", r"\1-\2"), (r"(\w) &(\w)", r"\1&\2"), (r"(\d) %", r"\1%"), (r"(\d) ,(\d)", r"\1,\2"),
       (r"\b70,000-75,000\b", "70,000 to 75,000"), (r"\bof offstage\b", "of Offstage"), (r"\s+([,.?!])", r"\1")]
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
# ---- sentence case: capital after a full stop / speaker change, lower-case for capitals stranded mid-sentence ----
PROPER = set("""I I'm I'll I've I'd India Indian Indians Dubai UAE UK US USD Apple Bitcoin Nidhi Seker SB Binance Binance's
    Academy OS Intelligence B-Stocks TradFi Circle Circle's Visa Visa's Singapore Korea Korean Taiwanese South Southeast
    Asia Asian Oceania Northeast West APAC ADGM MiCA GENIUS Act Chainalysis Sahyog Kodex Mumbai November June September
    Web3 Web2 AI North Star Devcon Solana Summit Offstage IBW Central Bank Ethereum Web""""".split())
def proper(t):
    c = t.strip(",.?!\"'")
    return c in PROPER or c.isupper() or any(ch.isupper() for ch in c[1:]) or c[:1].isdigit()
STRAY = r"(?:to|the|a|an|of|my|your|their|our|its|very|being|and|or)\."
for i in range(1, len(W)):
    t0, t1, turn = W[i - 1][2], W[i][2], W[i - 1][3] != W[i][3]
    if not turn and re.fullmatch(STRAY, t0.lower()): t0 = W[i - 1][2] = t0[:-1]
    if turn and not re.search(r"[.?!]$", t0): t0 = W[i - 1][2] = t0.rstrip(",") + "."
    ends = (re.search(r"[.?!]$", t0) and not t0.endswith("...")) or turn
    if ends and t1[:1].islower(): W[i][2] = t1[0].upper() + t1[1:]
    elif not ends and t1[:1].isupper() and t1[1:2].islower() and not proper(t1): W[i][2] = t1[0].lower() + t1[1:]
if W and W[0][2][:1].islower(): W[0][2] = W[0][2][0].upper() + W[0][2][1:]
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
        if i + 1 < len(cues): b = max(min(b, cues[i + 1][0][0] - 0.05), a + 0.6)   # overlapping talk: let cues overlap
        n += 1
        f.write(f"{n}\n{ts(a)} --> {ts(b)}\n{wrap(t)}\n\n")
print("cues", n, "->", OUT)
