"""Rank every candidate photo of a person by face similarity to a known-good reference photo.
usage: python scripts/match_ref.py <reference image> <cand dir> [<cand dir> ...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pick_photos as pp

ROOT = pp.ROOT
ref = pp.analyse(Path(sys.argv[1]))
assert ref, "no face in reference"
rows = []
for d in sys.argv[2:]:
    titles = {c["file"]: c.get("title", "") for c in json.loads((ROOT / "photos" / "cand" / d / "candidates.json").read_text(encoding="utf-8"))}
    for p in sorted((ROOT / "photos" / "cand" / d).glob("[0-9][0-9].*")):
        c = pp.analyse(p)
        if c:
            rows.append((float(ref["emb"] @ c["emb"]), f"{d}/{p.name}", c["W"], c["H"], round(c["face"][2]), titles.get(p.name, "")[:60]))
for r in sorted(rows, reverse=True)[:10]:
    print(f"{r[0]:.3f}  {r[1]}  {r[2]}x{r[3]} face {r[4]}  {r[5]}")
