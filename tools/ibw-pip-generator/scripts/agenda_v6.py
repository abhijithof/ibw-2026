"""2026-11-01 evening, after agenda_v5.py: the user said "everything based on the sheet" (Final Agenda (3).xlsx).

    python scripts/agenda_v6.py            print what would change
    python scripts/agenda_v6.py --apply    write it (backup in work/backup_agenda_v6)

Every Day 2 speaker line is now worded as in the sheet. Where the sheet words one person the same way in every row, the
speaker's own fields change. Where its rows differ (Harsh Bajpai, Sharanya Sahai, Tajinder Virk, Akshaye Rathi, Adithya
Dinesh), that session gets its own wording (session "speaker_text") and the other walls keep theirs.
Not copied: the sheet's typos (Alvin Kan "Chief Operating Office", Rohit Jain "Stratergy"), "Vipul Agarwal" (his own
form says Agrawal), and splits that only move a comma (Zoina Shaikh, Amit Sharma, Sudeep Chowdhary, Devraj Sanyal).
Policing the Invisible (Eon D1 #9): moderator Kanhaiya Singh, as in the sheet (Kanishka Sarkar was added at 15:35).
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import server as S  # noqa: E402

APPLY = "--apply" in sys.argv
BACKUP = ROOT / "work" / "backup_agenda_v6"
KANHAIYA, KANISHKA = "6a28bd10d2", "bf069f952d"

SPEAKERS = {
    "6b98e6e1fd": {"designation": ""},  # Abhinav Gupta: "Abhinav Gupta, Hashed Emergent" on both days
    KANHAIYA: {"designation": ""},  # "Kanhaiya Singh, E-Sutra" on both Eon sheets
    "0c0bb1a1f2": {"designation": "CEO and Founder"},  # Vipul Agrawal
    "ec1845ec15": {"company": "Consensys (MetaMask)"},  # Francesco Andreoli
    "53c6342fa8": {"designation": "Former Additional Chief Secretary (Sports and Tourism)", "company": "Govt of Assam"},
    "6ef6aa1e10": {"designation": "Head of Film Programming and Distribution"},  # Mayank Shroff
    "16274df4ed": {"company": "MCX Clearing Corporation (MCXCCL)"},  # Rishi Nathany
}
# session id -> {speaker id: wording on that wall}
OWN_TEXT = {
    "238b829c14": {"56084b4920": {"designation": "Ecosystem Manager", "company": "Starkware"}},  # Invisible Stack: Adithya
    "cbae1fa7b6": {"4dfc5f3781": {"designation": "Lead", "company": "Zcash Labs"}},  # Rulebook: Harsh Bajpai
    "85f820c316": {"14f5ec6dfa": {"designation": "", "company": "Hashed Emergent"}},  # Great Reallocation: Sharanya
    "b044755c4b": {"14f5ec6dfa": {"designation": "Investment", "company": "Hashed Emergent"}},  # Building Trust: Sharanya
    "7da0c0eef7": {"5daee5cd89": {"designation": "Co-Founder & CEO", "company": "Blockmaze and Finvasia Group"}},  # Tajinder
    "0191fcec17": {"1ec790a3fb": {"designation": "Director", "company": "Aashirvad Theatres"}},  # Akshaye Rathi
}


def main():
    by_id, sessions = {p["id"]: p for p in S.load()}, S.load_sessions()
    for sid, f in SPEAKERS.items():
        sp = by_id[sid]
        print(f"SPEAKER {sp['name']}: " + "; ".join(f"{k} {sp[k]!r} -> {v!r}" for k, v in f.items()))
    for se in sessions:
        for sid, t in OWN_TEXT.get(se["id"], {}).items():
            sp = by_id[sid]
            print(f"{se['group']} #{se['seq']} {sp['name']}: {sp['designation']}, {sp['company']}  ->  this wall: {t['designation']}, {t['company']}")
        if se["title"].startswith("Policing the Invisible"):
            print(f"{se['group']} #{se['seq']} moderator: {[by_id[i]['name'] for i in se['speakers']][-1]} -> Kanhaiya Singh")
    if not APPLY:
        return
    BACKUP.mkdir(exist_ok=True)
    for f in ("sessions.json", "speakers.json"):
        shutil.copy2(ROOT / "data" / f, BACKUP / f)
    with S.LOCK:
        for sid, f in SPEAKERS.items():
            S.update(sid, **f)
        sessions = S.load_sessions()
        for se in sessions:
            if se["id"] in OWN_TEXT:
                se["speaker_text"] = {**se.get("speaker_text", {}), **OWN_TEXT[se["id"]]}
            if se["title"].startswith("Policing the Invisible"):
                se["speakers"] = [KANHAIYA if i == KANISHKA else i for i in se["speakers"]]
        S.save_sessions(sessions)
    print("applied; backup in", BACKUP)


if __name__ == "__main__":
    main()
