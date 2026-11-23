"""Render every session in a day file that has in/out and isn't rendered yet.
usage: python batch.py day1.json [seq ...]
"""
import sys, json, glob, subprocess, pathlib, re, os

ROOT = pathlib.Path(__file__).resolve().parent.parent
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
only = set(map(int, sys.argv[2:]))
out_dir = pathlib.Path(cfg["out"]); out_dir.mkdir(parents=True, exist_ok=True)


def safe(t):
    return re.sub(r'[\/:*?"<>|]', " -", t).replace("  ", " ").strip()


def loudness(rec, t0, t1):
    wav = ROOT / "work" / f"d{cfg['day']}{rec}.wav"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(t0), "-t", str(t1 - t0), "-i", str(wav),
                        "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) + 2.2  # mono 16k sum -> stereo estimate


for s in cfg["sessions"]:
    if only and s["seq"] not in only:
        continue
    if s.get("in") is None or s.get("intro_mov"):  # hand-made sessions (see note in the day file)
        continue
    wdir = cfg["walls"] if not s.get("walls") else cfg[s["walls"]]
    walls = [s["wall"]] if s.get("wall") else glob.glob(os.path.join(wdir, f"{s['seq']:02d} - *No screen.png"))
    assert len(walls) == 1, (s, walls)
    od = out_dir / s["subdir"] if s.get("subdir") else out_dir; od.mkdir(parents=True, exist_ok=True)
    out = od / f"{s['seq']:02d} - {safe(s['title'])}.mp4"
    if out.exists() and not only:
        print("skip", out.name); continue
    I = loudness(s["rec"], s["in"], s["out"])
    gain = max(0.0, min(14.0, -16.0 - I))
    print(f"== {out.name}  {(s['out'] - s['in']) / 60:.1f} min  I={I:.1f} gain={gain:.1f}", flush=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_session.py"), str(cfg["day"]), s["rec"],
                    str(s["in"]), str(s["out"]), walls[0], str(out), "--gain", f"{gain:.1f}", "--theme", s.get("theme", "ibw")], check=True)
    print("DONE", out.name, flush=True)
