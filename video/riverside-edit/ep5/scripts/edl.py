"""Kashif Raza (Bitinning) episode: ordered source ranges -> frame-accurate pieces with a layout each (A / N / B=both).
Nothing about IBW/Mumbai goes in (kept for the compilations): his IBW aside in the intro, the November/IBW questions and the bonus Q&A are out."""
import json
FPS = 24
v = json.load(open("work/vad.json"))
FORCE = {"A": [], "N": [(29.3, 30.0)]}   # short "So" before "glad to have this conversation"
for k, iv in FORCE.items(): v[k] = sorted(v[k] + [list(x) for x in iv])

# backchannels said over the other person's speech -> muted everywhere (source seconds)
MUTE = {"A": [], "N": []}
# host murmurs ("mm-hmm") under the guest's answers: short N blips fully inside a guest turn
MUTE["N"] += [(a - 0.1, b + 0.1) for a, b in v["N"] if b - a < 1.1 and any(c <= a and b <= d for c, d in v["A"])]
RANGES = [
    dict(a=0.6, b=754.6,                           # intro -> end of the North Star answer
         cut=[(12.74, 28.9),                       # IBW aside ("Looking forward to. It's one of those events ... November or December")
              (89.47, 89.98),                      # "this industry, lot of... a lot of other people" -> "this industry, lot of other people"
              (259.20, 259.60),                    # "Where should I go? Okay. All I'm saying" -> "Where should I go? All I'm saying"
              (289.45, 291.85),                    # "these years. I have cleared doubts. I've tried to clear doubts." -> "these years. I've tried..."
              (370.10, 371.25),    # "like this. So... so that part" -> "like this. So that part"
              (449.88, 450.40),    # "that India, um, imports" -> "that India imports"
              (479.95, 480.95),                    # "All I am saying, okay. So, why don't you" -> "All I am saying, so, why don't you"
              (503.20, 504.15),                    # "unfortunately. So, okay. Why can't we" -> "unfortunately. Why can't we"
              (738.74, 739.46)],                   # "And recently. I have also. I am also coming up" -> "And recently, I am also coming up"
         both=[(0.6, 12.8)]),                      # introduction stacked
    # (754.6 - 869.9: the November / IBW questions are left out)
    dict(a=869.9, b=958.7,                         # last question: gold first, then Bitcoin
         cut=[(889.80, 891.20),                    # "My, my, every time" -> "Every time"
              (934.30, 936.75),                    # "So. So." -> "It's very easy"
              (937.95, 938.30)]),                  # "It's very easy. So. That's the reason" -> "It's very easy. That's the reason"
    dict(a=961.2, b=968.34, both=[(961.2, 968.34)]),      # outro ("Thank you so much Kashif ... that is it for today's episode")
]
PRE, POST, MERGE = 0.25, 0.25, 0.35   # pauses > PRE+POST+MERGE collapse to PRE+POST
BOTH_MIN_OVERLAP, BACKCHANNEL = 0.6, 0.8

def q(t): return round(t * FPS) / FPS

def subtract(iv, cuts):
    out = []
    for a, b in iv:
        segs = [(a, b)]
        for c, d in cuts:
            segs = [x for s, e in segs for x in ((s, min(e, c)), (max(s, d), e)) if x[1] - x[0] > 1e-6]
        out += segs
    return out

SP = sorted([(a, b, k) for k in ("A", "N") for a, b in subtract(v[k], MUTE[k])])

def turns():
    """Speech intervals that can take the floor (drop short backchannels inside the other's speech)."""
    keep = []
    for a, b, w in SP:
        inside = any(w2 != w and a2 <= a and b <= b2 for a2, b2, w2 in SP)
        if (b - a) < BACKCHANNEL and inside: continue
        if (b - a) < 0.5: continue
        keep.append((a, b, w))
    return sorted(keep)

TURNS = turns()
def floor_at(t, last):
    cur = last
    for a, b, w in TURNS:
        if a - 0.15 <= t: cur = w if (b - a) >= 0.7 or cur is None else cur
        else: break
    return cur

def both_spans():
    out = []
    for a, b, w in SP:
        if w != "A": continue
        for c, d, w2 in SP:
            if w2 == "N" and min(b, d) - max(a, c) >= BOTH_MIN_OVERLAP:
                out.append([max(a, c) - 0.6, min(b, d) + 0.8])
    out.sort(); m = []
    for x in out:
        if m and x[0] - m[-1][1] < 2.5: m[-1][1] = max(m[-1][1], x[1])
        else: m.append(x)
    return m
AUTO_BOTH = both_spans()

pieces = []
for R in RANGES:
    a, b = R["a"], R["b"]
    sp = [(max(x, a), min(y, b)) for x, y, _ in SP if y > a and x < b]
    sp = subtract(sp, R.get("cut", []))
    padded = sorted((x - PRE, y + POST) for x, y in sp)
    keep = []
    for x, y in padded:
        if keep and x - keep[-1][1] < MERGE: keep[-1][1] = max(keep[-1][1], y)
        else: keep.append([x, y])
    keep = subtract([(max(x, a), min(y, b)) for x, y in keep], R.get("cut", []))
    bothz = R.get("both", []) + [tuple(x) for x in AUTO_BOTH]
    for x, y in keep:
        x, y = q(x), q(y)
        if y - x < 1 / FPS: continue
        t, cur_start, cur = x, x, None
        while t < y - 1e-9:
            lay = "B" if any(c <= t < d for c, d in bothz) else floor_at(t, pieces[-1]["lay"] if pieces and pieces[-1]["lay"] != "B" else None) or "N"
            if cur is None: cur = lay
            if lay != cur:
                pieces.append(dict(s=cur_start, e=t, lay=cur))
                cur_start, cur = t, lay
            t = q(t + 1 / FPS)
        pieces.append(dict(s=cur_start, e=y, lay=cur))

clean = []
for p in pieces:
    if clean and p["e"] - p["s"] < 1.0 and abs(clean[-1]["e"] - p["s"]) < 1e-6 and p["lay"] != "B":
        clean[-1]["e"] = p["e"]
    else: clean.append(p)
# a sliver left at the head of a jump (e.g. 3 frames of the host before the guest answers) joins the next shot
fwd = []
for i, p in enumerate(clean):
    nx = clean[i + 1] if i + 1 < len(clean) else None
    if (nx and p["e"] - p["s"] < 1.0 and abs(nx["s"] - p["e"]) < 1e-6 and p["lay"] != "B" and nx["lay"] != "B"
            and (not fwd or abs(fwd[-1]["e"] - p["s"]) > 1e-6)):
        nx["s"] = p["s"]; continue
    fwd.append(p)
clean = fwd
final = []
for p in clean:
    if final and final[-1]["lay"] == p["lay"] and abs(final[-1]["e"] - p["s"]) < 1e-6:
        final[-1]["e"] = p["e"]
    else: final.append(p)
for p in final:
    p["frames"] = round((p["e"] - p["s"]) * FPS)
    p["mute"] = {k: [m for m in MUTE[k] if m[1] > p["s"] and m[0] < p["e"]] for k in MUTE}
json.dump(final, open("work/edl.json", "w"), indent=0)
tot = sum(p["frames"] for p in final) / FPS
from collections import Counter
c = Counter(); [c.update({p["lay"]: p["frames"] / FPS}) for p in final]
print(f"pieces={len(final)} duration={tot/60:.1f} min  by layout: " + ", ".join(f"{k}={v/60:.1f}m" for k, v in c.items()))
print("auto BOTH spans:", [(round(a,1), round(b,1)) for a, b in AUTO_BOTH])
