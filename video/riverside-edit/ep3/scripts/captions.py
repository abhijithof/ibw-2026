"""Transcribe the final mix and write an .srt next to the video.
Clean verbatim (fillers dropped), <=2 lines x 42 chars, <=6 s per cue, new cue on every speaker change.
Usage: python scripts/captions.py [--retranscribe] [out.srt]"""
import sys, json, re, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "out/offstage_tajinder_virk_greenscreen.srt"
FPS = 24
PROMPT = ("Offstage by IBW. Host Nidhi with Tajinder Virk, CEO and founder of BlockMaze, co-founder of Finvasia. "
          "Shoonya, Dealing.com, Fortis Bank, Wall Street, Chandigarh, Guinness World Record, MiFID II, LRS, RBI, SEBI, "
          "UPI, eKYC, KYC, CBDC, PSU bond, tokenization, tokenized stocks, Nasdaq, IPO, VCs, Web3, Dubai, UAE, "
          "IBW, Devcon, Solana Summit, Mumbai, crore, lakh.")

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
    for k, n in (("A", "tajinder"), ("N", "nidhi")):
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
MANUAL = [(1173.20, 1175.30, "Yeah, that was like an insane answer.")]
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
SEQFIX = [("market we believe", ["market.", "We", "believe"]),
          ("assets so that's the part", ["assets.", "So", "that's", "the", "part"]),
          ("people owning bonds", ["people", "owning", "bonds"]),
          ("on that distribution is the key", ["on", "that.", "Distribution", "is", "the", "key"]),
          ("or you know i don't know taxes", ["or,", "you", "know,", "taxes"]),
          ("wildfire if done right with", ["wildfire", "if", "done", "right.", "With"]),
          ("intelligent they would pick up", ["intelligent.", "They", "would", "pick", "up."]),
          ("by design so is the plan", ["by", "design.", "So", "is", "the", "plan"]),
          ("company so in dubai", ["company.", "So", "in", "Dubai"]),
          ("as well so these are", ["as", "well.", "So", "these", "are"]),
          ("together really is if you are let's say", ["together?", "Reality", "is,", "if", "you", "are,", "let's", "say,"]),
          ("blockmaze is for so", ["BlockMaze", "is", "for", "the", "next", "few", "years."]),
          ("same time so they have", ["same", "time.", "So", "they", "have"]),
          ("ipo so the capital market", ["IPO.", "So", "the", "capital", "market"]),
          ("together so companies", ["together.", "So", "companies"]),
          ("is we are the largest", ["is.", "We", "are", "the", "largest"]),
          ("ipo product and the whole", ["IPO", "process,", "and", "the", "whole"]),
          ("markets thank you that's the reason", ["markets.", "That's", "the", "reason"]),
          ("five minutes so having", ["five", "minutes.", "So", "having"]),
          ("successfully successfully producing", ["successfully", "producing"]),
          ("start with they start with", ["start", "with.", "They", "start", "with"]),
          ("that they have so when you think", ["that", "they", "have.", "So", "when", "you", "think"]),
          ("streamlined benefits", ["streamlined", "benefits"]),
          ("book of world record", ["Book", "of", "World", "Records."]),
          ("check check and", ["check.", "And"]),
          ("going to ovc see and", ["going", "to", "a", "VC.", "And"]),
          ("transaction the mode of transactions", ["transaction.", "The", "mode", "of", "transactions"]),
          ("finvasia global holdings", ["Finvasia", "Global", "Holdings."]),
          ("finvasia international holdings", ["Finvasia", "International", "Holdings"]),
          ("they offer to them", ["they", "offer", "to", "them."]),
          ("we are very we are very encouraged", ["we", "are", "very", "encouraged"]),
          ("streamlined you know benefits", ["streamlined", "benefits"]),
          ("start selling that also", ["start", "selling", "them.", "Also,"]),
          ("thank you it was great talking to you", ["Thank", "you.", "Thanks,", "Nidhi.", "It", "was", "great", "talking", "to", "you."])]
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

# ---- speaker per word: map output time -> source time via the EDL, compare the two isolated mics ----
edl = json.load(open("work/edl.json"))
starts = np.cumsum([0] + [p["frames"] / FPS for p in edl])
db = {"A": np.load("work/db_tajinder.npy"), "N": np.load("work/db_nidhi.npy")}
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
       (r"\b(?:[Cc]loud|Claude),? or [Bb]rock\b", "Claude or Grok"), (r"\bone of those cursor and\b", "one of those, Cursor, and"),
       (r"\ban IPO product and\b", "an IPO process, and"), (r"\bFinvasia international holdings\b", "Finvasia International Holdings"),
       (r"\bFinvasia global holdings\b", "Finvasia Global Holdings"), (r"\bseries C\b", "Series C"),
       (r"\bfund of fund\b(?!s)", "fund of funds"), (r"([a-z]) you know,", r"\1, you know,"),
       (r"\bfive brands, region headquarters\b", "five brands' regional headquarters"),
       (r"\b[Bb]lock ?[Mm](?:aze|ays|aize|iss|eans|ix|e)\b", "BlockMaze"),
       (r"\b(?:Phoenicia|Phinveshia|Finveshia|Inveshia|Vinveshia|Finvazia|FinRazia|Fin[Vv]asia)\b", "Finvasia"),
       (r"\b[Ss]hunya\b", "Shoonya"), (r"\bwall garden\b", "walled garden"), (r"\bfund up funds\b", "fund of funds"),
       (r"\bremittance gain\b", "remittance scheme"), (r"\bevident in our piece\b", "evident and obvious"),
       (r"\bcan't where you build\b", "can't really build"), (r"\brepresent with your stocks\b", "represent, let's say, stocks"),
       (r"\bhave approved business case\b", "have a proven business case"), (r"\bknow [Ww]e'll be\b", "know who'll be"),
       (r"\b[Cc]loud,? or [Bb]rock\b", "Claude or Grok"), (r"\bthings on so forth\b", "so on and so forth"),
       (r"\bWe are, speaking\b", "We are speaking"), (r"\bBook of World Record\b", "Book of World Records"),
       (r"\b(?:[Nn]ot|[Nn]od|north) [Ss]tar\b", "North Star"), (r"\b[Dd]ealing\.com\b", "Dealing.com"),
       (r"\ba sense (?:of )?(?:touches|patches) of\b", "essentially touches on"),
       (r"(\w) -(\w)", r"\1-\2"), (r"(\w) &(\w)", r"\1&\2"), (r"(\d) %", r"\1%"),
       (r"\bof offstage\b", "of Offstage"), (r"\s+([,.?!])", r"\1")]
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
PROPER = set("""I I'm I'll I've I'd India Indian Indians Dubai UAE UK Apple Bitcoin Nidhi Tajinder Finvasia Shoonya
    BlockMaze BlockMaze's Wall Street Fortis Bank Chandigarh Guinness Book World Record Records Canada Australia Minister
    Foreign Trade Nasdaq Tokyo London Mumbai November July Paytm RuPay Aadhaar Web3 AI Series North Star Devcon Solana
    Summit Offstage IBW Dealing Dealing.com Claude Grok Cursor Ethereum Bandstand God Web""".split())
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
