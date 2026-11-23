"""Render each interview question as an IBW title box (PIP generator, title-only wall) -> gfx/q<N>.png (4608x1536 wall)."""
import sys, json, pathlib, os
PG = pathlib.Path(r"C:/Users/USER/ibw-pip-generator")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PG / "generator"))
Q = json.load(open(ROOT / "configs/questions.json", encoding="utf-8"))
os.chdir(PG)
import render as R
ss = json.load(open(PG / "data/sessions.json", encoding="utf-8"))
ss = ss["sessions"] if isinstance(ss, dict) else ss
base = next(x for x in ss if x["id"] == "0045bf0080")
r = R.Renderer()
for n, text in Q.items():
    se = dict(base, id=f"q{n}", title=text.replace("\n", " "), speakers=[], screen=False, format="KEYNOTE")
    se.pop("speaker_text", None)
    lay, svg = R.wall_svg(se, [], 1)
    out = ROOT / f"gfx/q{n}.png"
    out.write_bytes(r._shot(svg, lay.w, lay.h, 1))
    print(out)
