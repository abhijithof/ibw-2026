"""2026-11-01 23:39 sheet: "IBW 2026 _ Final Agenda (4).xlsx". Only Infinity Day 2 changed since (3):
new times; Growing Under the Rulebook's moderator is Rohit Aggarwal (CTO, Bharatliquid) instead of Harsh Bajpai;
new 02:45 keynote '"THE VAULTS": Bridging Technology and Commerce' (Mahek Kewlani, Regional Director MENA, BIGOD,
as on her own form); new 03:00 'Future Asset Forum Introduction' (EMCEE: a title-only FAF wall); Abhinav's keynote
moves to 03:05. Ashima Batra is off India at the Edge in the sheet too (done earlier at the user's word).

    python scripts/agenda_v8.py            print what would change
    python scripts/agenda_v8.py --apply    write it (backup in work/backup_agenda_v8)

Rohit's photo is his speaker-form upload; the script prints its link, which goes to the dashboard's photo-url action.
"""
import csv
import shutil
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import server as S  # noqa: E402

APPLY = "--apply" in sys.argv
BACKUP = ROOT / "work" / "backup_agenda_v8"
STAGE, GROUP = "Infinity Stage, Day 2", "Infinity D2"
HARSH, MAHEK = "4dfc5f3781", "4e933c17b0"
FORMS = Path.home() / "Downloads" / "Forms Recieved-Grid 2.csv"
VAULTS, FAF_INTRO = "“THE VAULTS”: Bridging Technology and Commerce", "Future Asset Forum Introduction"
# the sheet's order, with its times
ORDER = [("669aff647b", "08:30 – 10:30"), ("238b829c14", "10:00 – 10:45"), ("f101d0e054", "10:45 – 11:15"),
         ("6c05b266f0", "11:15 – 11:30"), ("d438eb05cf", "11:30 – 12:00"), ("f90c16cb74", "12:00 – 12:45"),
         ("21f0ab3488", "12:45 – 01:05"), ("cbae1fa7b6", "01:05 – 01:35"), ("7643a3c4fe", "01:30 – 02:45"),
         (VAULTS, "02:45 – 03:00"), (FAF_INTRO, "03:00 – 03:05"), ("56a572d3e6", "03:05 – 03:20"),
         ("f476bcba4b", "03:20 – 04:00"), ("85f820c316", "04:00 – 04:40"), ("0191fcec17", "04:40 – 05:20"),
         ("dc2f7a61d5", "05:20 – 05:30")]


def form_photo(first, last, org):
    for r in csv.DictReader(open(FORMS, encoding="utf-8-sig")):
        vals = list(r.values())
        if vals[1:3] == [first, last] and any(org.lower() in (v or "").lower() for v in vals):
            for k, v in r.items():
                if k.startswith("Colourized") and "(https://" in (v or ""):
                    return v[v.index("(https://") + 1:-1]


def main():
    sessions = {s["id"]: s for s in S.load_sessions()}
    for sid, t in ORDER:
        se = sessions.get(sid)
        print(f"{(se or {}).get('title', sid)[:60]:62} {(se or {}).get('time', 'NEW')!s:15} -> {t}")
    print("Rulebook moderator: Harsh Bajpai -> Rohit Aggarwal (CTO, Bharatliquid)")
    print("Mahek Kewlani: Director MENA, BinGold -> Regional Director MENA, BIGOD")
    url = form_photo("Rohit", "Aggarwal", "Bharatliquid")
    print("Rohit's form photo:", url[:70] if url else None)
    if not APPLY:
        return
    BACKUP.mkdir(exist_ok=True)
    for f in ("sessions.json", "speakers.json"):
        shutil.copy2(ROOT / "data" / f, BACKUP / f)
    with S.LOCK:
        rohit = S.new_speaker("Rohit Aggarwal", "CTO", "Bharatliquid")["id"]
        S.update(MAHEK, designation="Regional Director MENA", company="BIGOD")
        all_ = S.load_sessions()
        new = {VAULTS: {"title": VAULTS, "speakers": [MAHEK], "format": "KEYNOTE"},
               FAF_INTRO: {"title": FAF_INTRO, "speakers": [], "format": "EMCEE", "event": "FAF"}}
        for key, se in new.items():
            se.update(id=uuid.uuid4().hex[:10], stage=STAGE, group=GROUP, created=time.time(), flags=[])
            all_.append(se)
        by = {s["id"]: s for s in all_} | {k: v for k, v in new.items()}
        for n, (sid, t) in enumerate(ORDER, 1):
            by[sid]["seq"], by[sid]["time"] = n, t
        rb = by["cbae1fa7b6"]
        rb["speakers"] = [rohit if i == HARSH else i for i in rb["speakers"]]
        rb.get("speaker_text", {}).pop(HARSH, None)
        rb["flags"] = ["moderator Rohit Aggarwal (CTO, Bharatliquid) in sheet (4), was Harsh Bajpai"]
        S.save_sessions(all_)
    print("applied; Rohit Aggarwal =", rohit, "; backup in", BACKUP)
    print("PHOTO_URL", rohit, url or "")


if __name__ == "__main__":
    main()
