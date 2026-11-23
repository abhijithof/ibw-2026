"""Write YouTube titles + descriptions for a day's rendered sessions."""
import json, sys, pathlib, re
P = pathlib.Path(r"C:/Users/USER/ibw-pip-generator/data")
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
sp = {s["id"]: s for s in json.load(open(P / "speakers.json", encoding="utf-8"))}
ss = json.load(open(P / "sessions.json", encoding="utf-8"))
ss = ss["sessions"] if isinstance(ss, dict) else ss
day = [s for s in ss if s.get("stage", "").startswith("Infinity Stage, Day %d" % cfg["day"])]
out = []
for c in cfg["sessions"]:
    s = next(x for x in day if int(x["seq"]) == c["seq"])
    wording = s.get("speaker_text") or {}
    people = []
    ids = [i for i in s["speakers"] if i not in c.get("drop", [])] + c.get("add", [])  # on-stage lineup
    for i in ids:
        p = sp[i]; w = wording.get(i, {})
        d = (w.get("designation") or p.get("designation") or "").strip()
        co = (w.get("company") or p.get("company") or "").strip()
        nm = ' '.join(w[:1].upper() + w[1:] for w in p['name'].split())
        people.append(f"- {nm}, {d}, {co}".replace(", ,", ","))
    forum = "Future Asset Forum, " if c.get("theme") == "faf" else ""
    for x in c.get("extra_people", []):  # panellists not in the PIP data, placed before the moderator
        people.insert(len(people) - 1, f"- {x['name']}, {x['designation']}, {x['company']}")
    title = c["title"].replace("'", "'")
    out.append(f"#{c['seq']:02d}\nTITLE: {title} | IBW 2026 Conference\n"
               f"DESCRIPTION:\n{title} at India Blockchain Week 2026, {forum}Infinity Stage, Day {cfg['day']} (Mumbai, 1-2 November 2026).\n\n"
               f"Speakers:\n" + "\n".join(people) + "\n\nIBW 2026 is hosted by Hashed Emergent.\n")
pathlib.Path(cfg["out"], f"_YouTube titles and descriptions - Day {cfg['day']}.txt").write_text(
    "\n".join(out), encoding="utf-8")
print("\n".join(out))
