"""Run find_photos for every name in names.txt, 8 at a time, skipping people already fetched."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from find_photos import slug, ROOT

def run(line):
    name, hint = (line.split("|") + [""])[:2]
    if (ROOT / "photos" / "cand" / slug(name) / "sheet.jpg").exists():
        return f"skip {name}"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "find_photos.py"), name, hint, "14"],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    return f"{'ok' if r.returncode == 0 else 'FAIL'} {name}"

lines = [l.strip() for l in (ROOT / "scripts" / "names.txt").read_text().splitlines() if l.strip()]
with ThreadPoolExecutor(8) as ex:
    for msg in ex.map(run, lines):
        print(msg, flush=True)
print("DONE")
