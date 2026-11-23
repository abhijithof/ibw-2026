"""SB Seker (Binance, head of APAC) episode: ordered source ranges -> frame-accurate pieces with a layout each (A / N / B=both)."""
import json
FPS = 24
v = json.load(open("work/vad.json"))
FORCE = {"A": [(1624.3, 1625.1)], "N": []}   # quiet "...facilitate it." tail
for k, iv in FORCE.items(): v[k] = sorted(v[k] + [list(x) for x in iv])

# backchannels said over the other person's speech -> muted everywhere (source seconds)
MUTE = {"A": [], "N": []}
# host murmurs ("mm-hmm") under the guest's answers: short N blips fully inside a guest turn
MUTE["N"] += [(a - 0.1, b + 0.1) for a, b in v["N"] if b - a < 1.1 and any(c <= a and b <= d for c, d in v["A"])]
RANGES = [
    dict(a=11.3, b=1709.2,                         # intro -> end of main interview
         cut=[(297.75, 299.14),                    # "So these are all, and this is" -> "And this is"
              (538.64, 539.54),                    # "build up, you need to have the, you already have" -> "build up. You already have"
              (563.88, 569.82),                    # "right? Like, I think part of your question, right, was about, you know, or rather maybe the implicit" -> "right? The implicit"
              (1213.6, 1229.30),                   # network drop: "just give me one second ... can you hear me ... so yeah," -> "Earlier this year"
              (1271.56, 1275.86),                  # "offshore. Apologies, that's my, um, yeah, you end up pushing innovation offshore, and" -> "offshore, and"
              (1292.56, 1293.78),                  # "look, you, we need, companies" -> "look, companies"
              (1504.0, 1506.48)],                  # "I think it's not something, so I think I don't think" -> "I don't think"
         both=[(11.3, 27.2)]),                     # introduction stacked
    dict(a=1727.30, b=1762.5, cut=[(1733.0, 1735.66)]),   # bonus IBW question ("wait a few more minutes" setup + Mumbai chat removed); "Um, it was energetic, just" -> "Just recalling"
    dict(a=1710.3, b=1719.9, both=[(1710.3, 1719.9)]),    # outro moved to the very end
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
