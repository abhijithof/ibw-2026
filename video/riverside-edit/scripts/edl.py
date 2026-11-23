"""Build the edit decision list: ordered source ranges -> frame-accurate pieces with a layout each."""
import json
FPS = 24
v = json.load(open("work/vad.json"))
SP = [(a, b, "S") for a, b in v["S"]] + [(a, b, "N") for a, b in v["N"]]

# (start, end, removals, forced-BOTH spans, per-track mutes)  -- all in source seconds
RANGES = [
    dict(a=4.15, b=1408.3,                         # intro -> end of main interview
         cut=[(1216.9, 1227.05),                   # first (unheard) IBW ask + "sorry, can you say that again?"
              (1348.15, 1351.22)],                 # false start "I would not suggest anyone to be-"
         both=[(4.15, 23.2)]),                     # introduction stacked
    dict(a=1420.2, b=1518.9,                       # bonus IBW questions (Mumbai / food-spot chat removed)
         cut=[(1446.1, 1461.65)],                  # "I don't know. When was the last time IBW happened?..."
         mute={"S": [(1421.3, 1422.5)]}),          # Sumit's "Take care" under Nidhi's line
    dict(a=1410.85, b=1419.6, both=[(1410.85, 1419.6)]),   # outro moved to the very end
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
        if w != "S": continue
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
        # split this kept piece at layout changes (evaluated on a 1-frame grid)
        x, y = q(x), q(y)
        if y - x < 1 / FPS: continue
        t, cur_start, cur = x, x, None
        while t < y - 1e-9:
            lay = "B" if any(c <= t < d for c, d in bothz) else floor_at(t, pieces[-1]["lay"] if pieces and pieces[-1]["lay"] != "B" else None) or "N"
            if cur is None: cur = lay
            if lay != cur:
                pieces.append(dict(s=cur_start, e=t, lay=cur, mute=R.get("mute", {})))
                cur_start, cur = t, lay
            t = q(t + 1 / FPS)
        pieces.append(dict(s=cur_start, e=y, lay=cur, mute=R.get("mute", {})))

# absorb camera shots shorter than 1s into the previous shot (only within contiguous source)
clean = []
for p in pieces:
    if clean and p["e"] - p["s"] < 1.0 and abs(clean[-1]["e"] - p["s"]) < 1e-6 and p["lay"] != "B":
        clean[-1]["e"] = p["e"]
    else: clean.append(p)
# merge contiguous same-layout pieces
final = []
for p in clean:
    if final and final[-1]["lay"] == p["lay"] and abs(final[-1]["e"] - p["s"]) < 1e-6 and final[-1]["mute"] == p["mute"]:
        final[-1]["e"] = p["e"]
    else: final.append(p)
for p in final: p["frames"] = round((p["e"] - p["s"]) * FPS)
json.dump(final, open("work/edl.json", "w"), indent=0)
tot = sum(p["frames"] for p in final) / FPS
from collections import Counter
c = Counter(); [c.update({p["lay"]: p["frames"] / FPS}) for p in final]
print(f"pieces={len(final)} duration={tot/60:.1f} min  by layout: " + ", ".join(f"{k}={v/60:.1f}m" for k, v in c.items()))
print("auto BOTH spans:", [(round(a,1), round(b,1)) for a, b in AUTO_BOTH])
