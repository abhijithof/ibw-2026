"""2026-11-01 night, after agenda_v6.py: the last Day 2 differences from Final Agenda (3).xlsx.

    python scripts/agenda_v7.py            print what would change
    python scripts/agenda_v7.py --apply    write it (backup in work/backup_agenda_v7)

- India at the Edge (Infinity D2, 11:10): the sheet has one session, Tuhin A. Sinha + Ashima Batra + moderator
  Bhupendra Chaubey. The separate "Inside the FIU" wall (that title is no longer in the sheet) is merged into it.
- Closing: "IBW Closing by Hashed Emergent Team", as in the sheet (was "IBW 2026 Closing ...").
- Registration rows on both Day 2 stages: "Registration and Networking", as in the sheet.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import server as S  # noqa: E402

APPLY = "--apply" in sys.argv
BACKUP = ROOT / "work" / "backup_agenda_v7"
EDGE, FIU = "f101d0e054", "e48051b42c"
TITLES = {"dc2f7a61d5": "IBW Closing by Hashed Emergent Team", "669aff647b": "Registration and Networking",
          "f9c0de5215": "Registration and Networking"}


def main():
    sessions, by_id = S.load_sessions(), {p["id"]: p for p in S.load()}
    get = {s["id"]: s for s in sessions}
    edge, fiu = get[EDGE], get[FIU]
    merged = list(dict.fromkeys(edge["speakers"] + fiu["speakers"]))
    print(f"MERGE {fiu['title']!r} into {edge['title']!r}: {[by_id[i]['name'] for i in merged]}")
    for sid, t in TITLES.items():
        print(f"TITLE {get[sid]['group']} #{get[sid]['seq']}: {get[sid]['title']!r} -> {t!r}")
    if not APPLY:
        return
    BACKUP.mkdir(exist_ok=True)
    shutil.copy2(ROOT / "data" / "sessions.json", BACKUP / "sessions.json")
    with S.LOCK:
        sessions = [s for s in S.load_sessions() if s["id"] != FIU]
        for s in sessions:
            if s["id"] == EDGE:
                s["speakers"] = merged
                s["format"] = "PANEL"
                s["flags"] = ["one session in sheet (3): Tuhin A. Sinha, Ashima Batra, moderator Bhupendra Chaubey "
                              "(the separate 'Inside the FIU' wall is merged in)"]
            if s["id"] in TITLES:
                s["title"] = TITLES[s["id"]]
        d2 = sorted([s for s in sessions if s.get("group") == "Infinity D2"], key=lambda x: x["seq"])
        for n, s in enumerate(d2, 1):
            s["seq"] = n
        S.save_sessions(sessions)
    print("applied; backup in", BACKUP)


if __name__ == "__main__":
    main()
