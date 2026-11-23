"""Ashish Singhal episode: ordered source ranges -> frame-accurate pieces with a layout each (A / N / B=both)."""
import json
FPS = 24
v = json.load(open("work/vad.json"))

# backchannels said over the other person's speech -> muted everywhere (source seconds)
MUTE = {"A": [(287.4, 289.45), (426.1, 427.9), (428.85, 431.6), (540.65, 541.75), (544.3, 544.95),
              (545.8, 546.85), (673.1, 674.75), (675.5, 676.2), (795.1, 795.85), (796.3, 797.05), (799.9, 800.6),
              (803.1, 803.85), (1027.25, 1027.95), (1350.5, 1354.7), (1668.3, 1669.3), (1846.2, 1846.85)],
        "N": [(518.95, 519.6), (779.45, 780.05), (900.0, 900.65), (1180.05, 1180.7), (1693.5, 1694.15)]}
# host murmurs ("mm-hmm") under the guest's answers: short N blips fully inside a guest turn
MUTE["N"] += [(a - 0.1, b + 0.1) for a, b in v["N"] if b - a < 1.1 and any(c <= a and b <= d for c, d in v["A"])]
RANGES = [
    dict(a=4.15, b=1652.6,                         # intro -> end of main interview
         cut=[(259.66, 261.72),                    # false start "So it felt like a natural,"
              (351.20, 352.62),                    # "make it make it make it" -> "make it"
              (765.52, 767.62),                    # "it helps, it helps, it needs to help" -> "it needs to help"
              (987.90, 988.17),                    # "depository separate separately" -> "depository separately"
              (1475.80, 1476.86)],                 # "I used to I I observe" -> "I observe"
         both=[(4.15, 18.55)]),                    # introduction stacked
    dict(a=1668.62, b=1762.75),                     # bonus IBW questions (Mumbai / food-spot chat removed)
    dict(a=1654.25, b=1661.75, both=[(1654.25, 1661.75)]),   # outro moved to the very end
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
