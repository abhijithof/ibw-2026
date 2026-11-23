"""Record human photo choices: python scripts/set_pick.py slug=file [slug=file ...]  (file may be dir/file for extra searches)"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
p = ROOT / "photos" / "picks.json"
picks = json.loads(p.read_text()) if p.exists() else {}
for a in sys.argv[1:]:
    slug, f = a.split("=", 1)
    src_dir = slug if "/" not in f else f.split("/")[0]
    f = f.split("/")[-1]
    assert (ROOT / "photos" / "cand" / src_dir / f).exists(), a
    picks[slug] = {"slug": slug, "file": f, "dir": src_dir, "manual": True}
p.write_text(json.dumps(picks, indent=1))
print(len([v for v in picks.values() if v.get("manual")]), "manual picks")
