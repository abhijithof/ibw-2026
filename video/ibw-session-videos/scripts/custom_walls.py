"""Render 'No screen' PIP walls for sessions whose on-stage lineup differed from the agenda.
Reads the PIP generator's data read-only (never writes to it).
usage: python custom_walls.py  -> walls_custom/D<day>-<seq>.png
"""
import sys, json, pathlib
PG = pathlib.Path(r"C:/Users/USER/ibw-pip-generator")
sys.path.insert(0, str(PG / "generator"))
import os
os.chdir(PG)  # generator modules resolve assets/photos relative to the project
import render as R, layouts as L

OUT = pathlib.Path(__file__).resolve().parent.parent / "walls_custom"
OUT.mkdir(exist_ok=True)

# (day, seq): (drop ids, add ids)   -- add goes to the end (moderator slot)
CHANGES = {
    (2, 2): (["24c3f4d87c"], []),                    # Zachary Williamson absent
    (2, 5): (["4dfc5f3781"], ["56084b4920"]),        # Harsh Bajpai absent; Adithya Dinesh moderated
    (2, 15): (["6ef6aa1e10"], ["x_manish"]),         # Mayank Shroff not on stage; Manish (Paradise Cinemas) was
}

# Speakers not in the PIP generator: cut-outs made by extra_cutout.py into pip_extra/ (moderator stays last)
X = pathlib.Path(__file__).resolve().parent.parent / "pip_extra"
EXTRA = {
    "x_manish": {"id": "x_manish", "name": "Manish Vashisht", "designation": "Co-founder",
                 "company": "Paradise Cinemas", "sizes": ["small", "medium", "large"], "mode": "asis",
                 "bw": True, "extra": "", "adjust": {"all": {"zoom": 1.4, "dx": 0.0, "dy": 0.0}}, "photo_ready": True},
}
INSERT_BEFORE_LAST = {"x_manish"}  # panellists go before the moderator

sp = {s["id"]: s for s in json.load(open(PG / "data/speakers.json", encoding="utf-8"))}
sp.update(EXTRA)
_meta, _uri = R.photo_meta, R.photo_data_uri
R.photo_meta = lambda sid: json.loads((X / "cutouts" / f"{sid}.json").read_text()) if sid in EXTRA else _meta(sid)


def _extra_uri(s, box, scale):
    if s["id"] not in EXTRA:
        return _uri(s, box, scale)
    old, R.ROOT = R.ROOT, X
    try:
        return _uri(s, box, scale)
    finally:
        R.ROOT = old
R.photo_data_uri = _extra_uri
ss = json.load(open(PG / "data/sessions.json", encoding="utf-8"))
ss = ss["sessions"] if isinstance(ss, dict) else ss
r = R.Renderer()
for (day, seq), (drop, add) in CHANGES.items():
    s = next(x for x in ss if f"Day {day}" in x.get("stage", "") and x.get("stage", "").startswith("Infinity")
             and int(x["seq"]) == seq)
    ids = [i for i in s["speakers"] if i not in drop]
    for a in add:
        ids = ids[:-1] + [a] + ids[-1:] if a in INSERT_BEFORE_LAST else ids + [a]
    se = dict(s, speakers=ids, screen=False)
    people = [sp[i] for i in ids]
    lay, svg = R.wall_svg(se, people, 1)
    p = OUT / f"D{day}-{seq:02d}.png"
    p.write_bytes(r._shot(svg, lay.w, lay.h, 1))
    print(p, [x["name"] for x in people])
r.close()
