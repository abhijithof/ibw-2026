"""Edul Patel (Mudrex / Saber) episode: ordered source ranges -> frame-accurate pieces with a layout each (A / N / B=both).
Nothing about IBW/Mumbai goes in (kept for the compilations): the November / IBW question, the "last question" about
IBW plans and the bonus IBW + Mumbai Q&A after the sign-off are out. Fumble cuts were snapped to the quietest point
and re-heard with scripts/cutcheck.py (cuts_v1.py has the candidates that were tried)."""
import json
FPS = 24
v = json.load(open("work/vad.json"))
FORCE = {"A": [], "N": []}
for k, iv in FORCE.items(): v[k] = sorted(v[k] + [list(x) for x in iv])

# backchannels said over the other person's speech -> muted everywhere (source seconds)
MUTE = {"A": [(483.7, 484.9), (486.3, 487.6), (567.6, 568.3), (569.4, 571.1), (574.6, 576.0),   # "yes" / "correct" under questions
              (780.2, 780.9), (1126.9, 1127.55)],
        "N": [(36.3, 36.95), (495.95, 496.65)]}                                                 # her stray "I" before his answers
# host murmurs ("mm-hmm") under the guest's answers: short N blips fully inside a guest turn
MUTE["N"] += [(a - 0.1, b + 0.1) for a, b in v["N"] if b - a < 1.1 and any(c <= a and b <= d for c, d in v["A"])]
RANGES = [
    dict(a=0.6, b=1321.6,                          # intro -> end of the North Star answer
         cut=[(36.805, 39.005),                    # "Yeah, so, uh, we, so as you, as you mentioned" -> "As you mentioned"
              (172.815, 173.665),                  # "crypto and, and although" -> "crypto and although"
              (182.805, 183.505),                  # "many, many, uh, millions"
              (235.715, 238.075),                  # "global problem. Um, so, and, and for us" -> "global problem, and for us"
              (285.215, 287.315),                  # "outside India, uh, and it, and, and this was" -> "outside India, and this was"
              (329.005, 329.765),                  # "countries. Um, so we started" -> "countries, so we started"
              (424.995, 426.055),                  # "effectively, effectively were"
              (431.925, 432.475),                  # "So, now that, once that demonstration" -> "Once that demonstration"
              (454.125, 455.645),                  # "phase where, uh, uh, crypto" -> "phase, crypto"
              (502.675, 503.685),                  # "to use their, use their infrastructure"
              (546.675, 548.185),                  # "but really the, the, it's, it's effectively" -> "but really it's effectively"
              (594.685, 597.185),                  # "every single year. And, uh, uh, India's" -> "every single year. India's"
              (598.605, 599.025),                  # "remittance company, uh, country" -> "remittance country"
              (618.985, 619.175),                  # "two, two weeks"
              (799.375, 803.075),                  # "like India, uh, stablecoins are... So private" -> "like India, private"
              (810.435, 811.255),                  # "sovereign, uh, CBDC"
              (813.175, 815.265),                  # "product, um, and, uh, we actually" -> "product. We actually"
              (821.605, 821.965),                  # "values is, is the eRupee"
              (826.825, 827.225),                  # "say that, uh, just help us"
              (828.265, 829.055),                  # "use, uh, eRupee"
              (835.885, 837.085),                  # "working with, uh, uh, the ADI chain"
              (888.645, 890.335),                  # "I think, the, uh, our, we, so India" -> "I think, so India"
              (898.105, 899.385),                  # "follow and, uh, the difference" -> "follow. The difference"
              (905.625, 906.945),                  # "now that the, the, the local" -> "now the local"
              (956.255, 958.255),                  # "someone who's, uh, someone who's, you know" -> "someone who's, you know"
              (1070.805, 1072.615),                # "rules and, uh, and, and both" -> "rules and both"
              (1128.725, 1129.265),                # "let's, let's imagine"
              (1129.905, 1133.635)],               # "right? Like, uh, my house, like, I, I, I, as, my housemate's" -> "right? My housemate's"
         both=[(0.6, 14.8)]),                      # introduction stacked
    # (1321.6 - 1416.8: the IBW-this-November and IBW-plans questions are left out)
    dict(a=1416.8, b=1422.45, both=[(1416.8, 1422.45)]),  # outro ("Thank you so much Edul ... episode of Offstage" / "Thank you Nidhi. Bye.")
    # (1422.6 - end: bonus IBW + Mumbai Q&A, saved for the compilations)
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
