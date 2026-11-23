"""Web photos for speakers who have none, using the speaker-posts search tools (C:/Users/USER/ibw-speaker-posts/scripts).

    python scripts/web_photos.py fetch [--groups "Infinity D1,Infinity D2"]   Bing candidates -> photos/cand/<slug>/
    python scripts/web_photos.py pick                                         auto-pick + review sheets work/web_picks_N.jpg
Candidates and picks live in this project (photos/cand, photos/web_picks.json), not in ibw-speaker-posts.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, r"C:\Users\USER\ibw-speaker-posts\scripts")
import find_photos as fp  # noqa: E402
import pick_photos as pp  # noqa: E402

fp.ROOT = pp.ROOT = ROOT  # photos/cand/<slug> and models/ of this project
PICKS = ROOT / "photos" / "web_picks.json"


def missing(groups):
    sessions = json.loads((ROOT / "data" / "sessions.json").read_text(encoding="utf-8"))
    sps = {s["id"]: s for s in json.loads((ROOT / "data" / "speakers.json").read_text(encoding="utf-8"))}
    out = {}
    for se in sessions:
        if se.get("group") in groups:
            for i in se["speakers"]:
                if not sps[i].get("photo_ready"):
                    out[i] = sps[i]
    return out


def main():
    args = sys.argv[1:]
    groups = args[args.index("--groups") + 1].split(",") if "--groups" in args else ["Infinity D1", "Infinity D2"]
    people = missing(groups)
    if args[0] == "fetch":
        def one(sp):
            if (ROOT / "photos" / "cand" / fp.slug(sp["name"]) / "sheet.jpg").exists():
                return f"skip {sp['name']}"
            try:
                fp.main(sp["name"], sp.get("company") or sp.get("designation") or "", 14)
                return f"ok {sp['name']}"
            except Exception as e:
                return f"FAIL {sp['name']}: {e}"
        with ThreadPoolExecutor(8) as ex:
            for msg in ex.map(one, people.values()):
                print(msg, flush=True)
    elif args[0] == "pick":
        picks = json.loads(PICKS.read_text()) if PICKS.exists() else {}
        rows = []
        for sid, sp in people.items():
            sl = fp.slug(sp["name"])
            if not picks.get(sl, {}).get("manual"):
                p = pp.pick(sl)
                if not p:
                    print("NO CANDIDATES", sp["name"])
                    continue
                picks[sl] = {**p, "id": sid}
            rows.append(picks[sl])
            print(sl, picks[sl]["file"], "support", picks[sl].get("support"), "/", picks[sl].get("n"), "face", picks[sl].get("face_w"))
        PICKS.write_text(json.dumps(picks, indent=1))
        for n in range(0, len(rows), 10):
            pp.sheet(rows[n:n + 10], ROOT / "work" / f"web_picks_{n // 10 + 1}.jpg")


if __name__ == "__main__":
    main()
