"""Design Final Agenda.xlsx -> PIP sessions + speakers.

    python scripts/import_agenda.py "<agenda.xlsx>"           parse and print the plan (writes work/agenda_plan.json)
    python scripts/import_agenda.py "<agenda.xlsx>" --apply   also write data/sessions.json + data/speakers.json

Reads the four stage sheets. Every row becomes a session in agenda order; break rows (registration, lunch, ...)
become title-only walls. Cards are the speakers, then the moderator (firesides are speaker + moderator = the
2-PIP layout). Unnamed placeholders (TBC seats, "Leadership, X", "Moderator TBA") are skipped; named people
marked TBC / proposed / invited are kept. Every guess is listed under "flags" for review.
"""
import json
import re
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
SHEETS = [  # sheet, group (output folder / file prefix), stage label
    ("IBW Stage Infinity Day 1", "Infinity D1", "Infinity Stage, Day 1"),
    ("IBW Stage Infinity Day 2", "Infinity D2", "Infinity Stage, Day 2"),
    ("IF Stage Eon Day 1", "Eon D1", "Eon Stage (Institutional Forum), Day 1"),
    ("IF Stage Eon Day 2", "Eon D2", "Eon Stage (Institutional Forum), Day 2"),
]
PLACEHOLDER = re.compile(
    r"^(TBC|TBA|TBD|NA|N/A)$|\b(TBC|TBA|TBD)\b|seat\b|leadership\b|association\b|^global player|^chief guest|"
    r"team$|^e-sutra|^hashed emergent and|^moderator|^\+\+|^-+$|^or\s", re.I)
BREAKS = [  # break-row text -> wall title
    (r"^registration", "Registration & Networking"),
    (r"^lunch", "Lunch Break"),
    (r"^tea break", "Tea Break"),
]
# Entries the sheet writes loosely: agenda name -> (name, designation, company). Checked by hand.
FIX = {
    "Adithya": ("Adithya Dinesh", "Ecosystem Manager", "Starkware"),
    "Abhinav Gupta": ("Abhinav Gupta", "Platform", "Hashed Emergent"),
    "Alvin Kan": ("Alvin Kan", "Chief Operating Officer", "Bitget Wallet"),
    "Raquel Gonzalez": ("Raquel Gonzalez", "WDK Evangelist", "Tether"),
    "Satish Mishtra": ("Satish Mishra", "CTO", "Pi42"),
    "Deepesh Shah": ("Dipesh Shah", "Executive Director", "IFSCA"),
    "Pramod Mishra": ("Pramod Mishra", "", "PwC"),
    "Kanhaiya": ("Kanhaiya", "", "E-Sutra"),
    "Tanvi Ratna": ("Tanvi Ratna", "CEO", "Policy 4.0"),
    "Subodh Sharma": ("Subodh Sharma", "Faculty", "IIT Delhi"),
    "Chandan Goswami": ("Chandan Goswami", "Partner", "AT&Partners"),
    "Akshaya Parthasarathy - TMT Counsel": ("Akshaya Parthasarathy", "TMT Counsel", "Trilegal"),
    "Shreyansh Pandey": ("Shreyansh Pandey", "Former Head of TVF Originals", ""),
    "Madhukar Pandey": ("Madhukar Pandey", "IPS, Additional Director General of Police", "Maharashtra Police"),
    "Vinod Tanwani": ("Vinod Tanwani", "Principal Commissioner of Income Tax", "Income Tax Department, Mumbai"),
    "Swati Mhase Patil": ("Swati Mhase Patil", "IAS, Managing Director", "Film City, Mumbai"),
    "Sanju Yadav": ("Sanju Yadav", "Joint Director, Department of Economic Affairs", "Ministry of Finance, Government of India"),
    "Tuhin A. Sinha": ("Tuhin A. Sinha", "National Spokesperson", "Bharatiya Janata Party"),
    "Sudeep Chowdhary": ("Sudeep Chowdhary", "Founder, Nodalera", "Former Head of Blockchain, NPCI"),
    "Rahul Puri": ("Rahul Puri", "Managing Director, Mukta Arts", "Whistling Woods International"),
    "DC Patwari": ("DC Patwari", "", ""),
}
NO_COMPANY_OK = {"Shreyansh Pandey"}


def clean(s):
    return re.sub(r"[ \t ⁠]+", " ", str(s or "")).strip()


def title_of(cell):
    """First real line of the SESSIONS cell (the rest is the abstract); 'Reserved' markers are skipped."""
    lines = [clean(l) for l in str(cell or "").split("\n")]
    lines = [l for l in lines if l and l.lower() != "reserved"]
    return lines[0] if lines else ""


def parse_person(line, flags):
    """'1. Name, Designation, Company' -> dict, or None for a placeholder."""
    s = re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", clean(line))
    note = []
    m = re.search(r"\s*\((invited|tbc|confirmed)\)\s*$", s, re.I)
    if m:  # a named person marked TBC is kept (and flagged); unnamed TBC seats are skipped below
        note.append(m.group(1).lower())
        s = s[:m.start()].strip()
    if not s or PLACEHOLDER.search(s):
        if s and s.upper() != "NA":
            flags.append(f"skipped placeholder: {s}")
        return None
    if s.lower().startswith("[proposed]"):
        s = s[len("[proposed]"):].strip()
        note.append("proposed")
    s = re.sub(r"\s*,\s*", ", ", s)
    parts = [p.strip() for p in s.split(", ") if p.strip()]
    name, desig, company = parts[0], "", ""
    if len(parts) == 2:
        desig = parts[1]
    elif len(parts) >= 3:
        company = parts[-1]
        desig = ", ".join(parts[1:-1])
    if not company and " at " in desig:  # "Senior VP ... at Liminal Custody Solutions"
        desig, company = (x.strip() for x in desig.rsplit(" at ", 1))
    if name in FIX:
        name, desig, company = FIX[name]
    for label, v in (("company", company), ("designation", desig)):
        if re.search(r"\(.*\)", v):
            flags.append(f"{name}: {label} note trimmed: {v}")
    company = re.sub(r"\s*\(.*?\)", "", company).strip()
    desig = re.sub(r"\s*\(.*?\)", "", desig).strip()
    p = {"name": name, "designation": desig, "company": company}
    if note:
        p["note"] = note
        flags.append(f"{name}: {', '.join(note)} in the agenda")
    if not company and name not in NO_COMPANY_OK:
        flags.append(f"{name}: no company in the sheet")
    return p


def parse(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    sessions = []
    for sheet, group, stage in SHEETS:
        rows = list(wb[sheet].iter_rows(values_only=True))
        hdr_i = next(i for i, r in enumerate(rows) if r and clean(r[0]).upper().startswith("TIME"))
        for r in rows[hdr_i + 1:]:
            time_, fmt, ses, spk, mod = (list(r) + [None] * 5)[:5]
            if not any(clean(x) for x in (time_, fmt, ses, spk)):
                continue
            flags, t = [], clean(time_)
            if not clean(ses) and not clean(spk):  # break / housekeeping row: the text sits in FORMAT
                text = clean(fmt)
                title = next((tt for pat, tt in BREAKS if re.search(pat, text, re.I)), None) or text.split(".")[0].strip()
                prev = sessions[-1] if sessions else None
                if prev and prev["group"] == group and "closing" in title.lower() and "closing" in prev["title"].lower():
                    prev["flags"].append(f"dropped a second closing row: {t} {title}")
                    continue
                sessions.append({"stage": stage, "group": group, "time": t, "format": "BREAK", "title": title,
                                 "people": [], "flags": flags})
                continue
            title = title_of(ses)
            if clean(str(ses or "").split("\n")[0]).lower() == "reserved":
                flags.append("slot marked Reserved in the agenda")
            people = []
            for role, cell in (("speaker", spk), ("moderator", mod)):
                for line in str(cell or "").split("\n"):
                    line = re.sub(r"\(backup:.*?\)", "", line, flags=re.I)
                    if clean(line):
                        p = parse_person(line, flags)
                        if p:
                            p["role"] = role
                            people.append(p)
            if not any(p["role"] == "speaker" for p in people):
                flags.append("no named speakers yet")
            sessions.append({"stage": stage, "group": group, "time": t, "format": clean(fmt).upper(),
                             "title": title, "people": people, "flags": flags})
    return sessions


def main():
    plan = parse(sys.argv[1])
    (ROOT / "work").mkdir(exist_ok=True)
    (ROOT / "work" / "agenda_plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
    for s in plan:
        print(f"[{s['group']} {s['time']}] {s['format']:<9} {len(s['people'])}  {s['title'][:90]}")
        for p in s["people"]:
            print(f"      {'M' if p['role'] == 'moderator' else '-'} {p['name']} | {p['designation']} | {p['company']}")
        for f in s["flags"]:
            print(f"      ! {f}")
    if "--apply" in sys.argv:
        apply(plan)


def apply(plan):
    sys.path.insert(0, str(ROOT / "generator"))
    import server as S
    sessions, count, people = [], {}, {}  # people: name -> [(company, speaker id)]

    def same_org(a, b):
        a, b = a.lower(), b.lower()
        return not a or not b or a in b or b in a

    def speaker_id(p):
        """Same name + same (or blank) company = same person; same name at another company = someone else."""
        for org, sid in people.get(p["name"].lower(), []):
            if same_org(org, p["company"]):
                return sid
        existing = [x for x in S.load() if x["name"].strip().lower() == p["name"].lower() and same_org(x.get("company", ""), p["company"])]
        sid = existing[0]["id"] if existing else S.new_speaker(p["name"], p["designation"], p["company"])["id"]
        people.setdefault(p["name"].lower(), []).append((p["company"], sid))
        return sid

    for s in plan:
        count[s["group"]] = count.get(s["group"], 0) + 1
        ids = []
        for p in s["people"]:
            sid = speaker_id(p)
            if sid not in ids:
                ids.append(sid)
        sessions.append({"id": S.uuid.uuid4().hex[:10], "title": s["title"], "speakers": ids, "group": s["group"],
                         "seq": count[s["group"]], "stage": s["stage"], "time": s["time"], "format": s["format"],
                         "flags": s["flags"], "created": S.time.time()})
    S.save_sessions(sessions)
    print(f"wrote {len(sessions)} sessions, {len(S.load())} speakers")


if __name__ == "__main__":
    main()
