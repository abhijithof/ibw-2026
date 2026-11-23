"""Title-card wall for one speaker (PIP generator read-only).
usage: python wall2.py "<title>" <speaker_id> out.png [company_override]"""
import sys, json, pathlib, os
PG = pathlib.Path(r"C:/Users/USER/ibw-pip-generator")
sys.path.insert(0, str(PG / "generator"))
title, sid, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]).resolve()
os.chdir(PG)
import render as R
sp = {s["id"]: s for s in json.load(open(PG / "data/speakers.json", encoding="utf-8"))}
person = dict(sp[sid])
if len(sys.argv) > 4:
    person["company"] = sys.argv[4]
ss = json.load(open(PG / "data/sessions.json", encoding="utf-8"))
ss = ss["sessions"] if isinstance(ss, dict) else ss
base = next(x for x in ss if x["id"] == "0045bf0080")
se = dict(base, id="interview_" + sid, title=title, speakers=[sid], screen=False, format="KEYNOTE")
se.pop("speaker_text", None)
lay, svg = R.wall_svg(se, [person], 1)
out.write_bytes(R.Renderer()._shot(svg, lay.w, lay.h, 1))
print(out)
