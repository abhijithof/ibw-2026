"""Render a 'No screen' IBW PIP wall for the interview title card (reads the PIP generator read-only).
usage: python wall.py "<title>" out.png"""
import sys, json, pathlib, os
PG = pathlib.Path(r"C:/Users/USER/ibw-pip-generator")
sys.path.insert(0, str(PG / "generator"))
out = pathlib.Path(sys.argv[2]).resolve()
os.chdir(PG)
import render as R
sp = {s["id"]: s for s in json.load(open(PG / "data/speakers.json", encoding="utf-8"))}
ss = json.load(open(PG / "data/sessions.json", encoding="utf-8"))
ss = ss["sessions"] if isinstance(ss, dict) else ss
base = next(x for x in ss if x["id"] == "0045bf0080")  # an Infinity Stage IBW session (for layout keys)
se = dict(base, id="interview_sekar", title=sys.argv[1], speakers=["671d186226"], screen=False, format="KEYNOTE")
lay, svg = R.wall_svg(se, [sp["671d186226"]], 1)
out.write_bytes(R.Renderer()._shot(svg, lay.w, lay.h, 1))
print(out)
