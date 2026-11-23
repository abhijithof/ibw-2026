"""2026-11-01 evening: Day 2 from "IBW 2026 _ Final Agenda (3).xlsx" (18:57), plus a repair of Sharanya Sahai's record.

    python scripts/agenda_v5.py            print what would change
    python scripts/agenda_v5.py --apply    write it (backup in work/backup_agenda_v5)

Repair: at 15:33 Sharanya Sahai's record (14f5ec6dfa) was overwritten in the dashboard with Kanishka Sarkar (name,
title, photo), while Kanishka was being added as moderator of Policing the Invisible (Eon D1) and Trusting the Machine
(Eon D2). Kanishka gets her own record (bf069f952d) with that photo and its finished cut-out; Sharanya gets back his
photo (photos/14f5ec6dfa/prev-*) and his 2026-10-29 ChatGPT result, so neither needs a new ChatGPT run.

Day 2: only the cells that changed between sheet (2) and (3): titles, times, Aritra Sarkhel for Aishwary Gupta on
Invisible Stack, Claire McCafferty and Aishwary off their panels, Harsh Bajpai and Kanhaiya Singh as moderators, the
last two FAF sessions dropped. Speakers already on the walls keep the wording the user approved.
"""
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import server as S  # noqa: E402

APPLY = "--apply" in sys.argv
BACKUP = ROOT / "work" / "backup_agenda_v5"
SHARANYA, KANISHKA = "14f5ec6dfa", "bf069f952d"
SHARANYA_PHOTO = ROOT / "photos" / SHARANYA / "prev-20261029-180948.png"
SHARANYA_CHATGPT = Path.home() / ".codex/generated_images/01a187ac-791d-7961-a7ec-6db86047d81e/exec-93fff505-ae94-4a5c-b2a8-80d4f7480f52.png"

# session id -> fields; "speakers" lists ids (None = unchanged)
SESSIONS = {
    # ---------- Infinity Stage, Day 2 ----------
    "238b829c14": {"time": "10:45 – 11:30", "title": "Invisible Stack: Fast, Private and Connected On-Chain Finance",
                   "speakers": ["24c3f4d87c", "5bd5f2ef05", "NEW:Aritra Sarkhel", "56084b4920"],
                   "flags": ["10:45 – 11:30 in sheet (3) overlaps the 11:10 slot", "Adithya: the sheet says 'Ecosystem Manager'; kept 'Ecosystem & Growth' (the user's correction)"]},
    "f101d0e054": {"title": "India at the Edge: Technology, Power and the Future"},
    "6c05b266f0": {"title": "Gift City Opportunities"},
    "d438eb05cf": {"title": "Your Money, Your Custody: Hardware, Institutions and Wallets",
                   "speakers": ["dfb224d64f", "165495c274", "4dfc5f3781"],
                   "flags": ["Claire McCafferty is off this panel in sheet (3)", "Alvin Kan: the sheet says 'Chief Operating Office' (kept Officer)"]},
    "f90c16cb74": {"title": "Futures, Perps and the Indian Trader: Crypto Derivatives"},
    "21f0ab3488": {"title": "The Future of Crypto Exchanges: Mainstream Financial Infrastructure"},
    "cbae1fa7b6": {"title": "Growing Under the Rulebook: Winning Users in India’s Compliance Era",
                   "speakers": ["b915a1fa8c", "9141139bcc", "59a8a930d4", "4dfc5f3781"],
                   "flags": ["moderator Harsh Bajpai: this row says 'Lead, Zcash Labs', the custody panel 'Ecosystem Manager, ZCash'; kept Ecosystem Manager, Zcash"]},
    "f476bcba4b": {"time": "03:20 – 04:00", "title": "When Agents Can Pay: The Rails for AI-Powered Utility"},
    "85f820c316": {"time": "04:00 – 04:40", "title": "The Great Reallocation: From Utility to Culture"},
    "0191fcec17": {"time": "04:40 – 05:20", "title": "What AI Cannot Replicate: The Scarcity of Physical Experiences"},
    "dc2f7a61d5": {"time": "05:20 – 05:30"},
    # ---------- Eon Stage (Institutional Forum), Day 2 ----------
    "0f36d17764": {"title": "Tokenisation"},
    "fb8d98762d": {"speakers": ["16274df4ed", "b48631a7c8", "bee003b7d6"], "flags": ["Aishwary Gupta is off this panel in sheet (3)"]},
    "b044755c4b": {"title": "Building Trust: Security, Resilience and Investor Protection"},
    "7da0c0eef7": {"title": "Global Markets: Institutional Tokenisation Across Borders"},
    "599d0df4d2": {"title": "Reimagining Fixed Income: Tokenised Bonds for India",
                   "speakers": ["54adeceb4a", "9b0acafdc6", "2ea4b7f86a", "6a28bd10d2"], "flags": []},
    "b5af0c3d5e": {"title": "Trusting the Machine: AI and India’s Financial Future"},
}
DROP = {"ab826ceca3": "The New Economics of Shows & IPs in the Age of AI Content",
        "3a430ddfcb": "From Fans to Owners: Building the Ownership Layer of Culture"}
NEW_SPEAKERS = {"Aritra Sarkhel": ("Head of Sales, India & Africa", "Polygon Labs")}
# Kanhaiya Singh: both Eon sheets now say "Kanhaiya Singh, E-Sutra"; the IBW site lists him as Co-Founder, E-Sutra
SPEAKER_FIELDS = {"6a28bd10d2": {"designation": "Co-Founder", "company": "E-Sutra"}}


def repair_sharanya():
    """Kanishka -> her own record (copying the 15:34 cut-out), Sharanya -> his own photo and 10-29 ChatGPT result."""
    import photo
    sh, ka = S.get(SHARANYA), S.get(KANISHKA)
    assert sh["name"] == "Kanishka Sarkar" and not ka.get("photo"), "already repaired?"
    for d in (ROOT / "photos" / KANISHKA, ROOT / "work" / KANISHKA):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "photos" / SHARANYA / "original.jpg", ROOT / "photos" / KANISHKA / "original.jpg")
    shutil.copy2(ROOT / "work" / SHARANYA / "enhanced.png", ROOT / "work" / KANISHKA / "enhanced.png")
    for suf in (".png", ".json", "_view.png"):
        shutil.copy2(ROOT / "cutouts" / f"{SHARANYA}{suf}", ROOT / "cutouts" / f"{KANISHKA}{suf}")
    S.update(KANISHKA, name="Kanishka Sarkar", designation="Anchor", company="WION", photo=f"photos/{KANISHKA}/original.jpg",
             mode=sh["mode"], bw=sh["bw"], extra=sh.get("extra", ""), adjust=sh.get("adjust") or {}, source="dashboard",
             photo_ready=True, status="ready", busy=False, retry=False, photo_v=time.time())

    d = ROOT / "photos" / SHARANYA
    (d / "original.jpg").unlink()  # Kanishka's, now hers
    SHARANYA_PHOTO.rename(d / "original.png")
    enh = ROOT / "work" / SHARANYA / "enhanced.png"
    shutil.copy2(SHARANYA_CHATGPT, enh)
    S.update(SHARANYA, name="Sharanya Sahai", designation="Investments", company="Hashed Emergent",
             photo=f"photos/{SHARANYA}/original.png", mode="chatgpt", bw=True, extra="", adjust={},
             busy=True, status="Restoring his photo...")
    # the ChatGPT result must be newer than the photo for process() to reuse it
    now = time.time()
    import os
    os.utime(d / "original.png", (now - 60, now - 60))
    os.utime(enh, (now, now))
    photo.process(SHARANYA, d / "original.png", "chatgpt", True, "", S.settings(), log=print, reuse=True)
    S.update(SHARANYA, busy=False, photo_ready=True, status="ready", photo_v=time.time(), retry=False)


def main():
    sessions, by_id = S.load_sessions(), {p["id"]: p for p in S.load()}
    name = lambda i: by_id[i]["name"] if i in by_id else i  # noqa: E731
    print("REPAIR  14f5ec6dfa back to Sharanya Sahai (Investments, Hashed Emergent) on:",
          [s["title"][:30] for s in sessions if SHARANYA in s["speakers"] and s["id"] not in ("b5af0c3d5e",)])
    print("        Kanishka Sarkar (Anchor, WION, 15:33 photo) on Policing the Invisible + Trusting the Machine")
    for s in sessions:
        ch = SESSIONS.get(s["id"])
        if ch:
            for k, v in ch.items():
                if k == "speakers":
                    old, new = [name(i) for i in s["speakers"]], [x[4:] if x.startswith("NEW:") else name(x) for x in v]
                    if old != new:
                        print(f"{s['group']} #{s['seq']} speakers\n    {old}\n -> {new}")
                elif k != "flags" and s.get(k) != v:
                    print(f"{s['group']} #{s['seq']} {k}: {s.get(k)!r}\n -> {v!r}")
        if s["id"] in DROP:
            print(f"DROP {s['group']} #{s['seq']} {s['title']}")
    for sid, f in SPEAKER_FIELDS.items():
        print(f"SPEAKER {name(sid)}: {by_id[sid]['designation']}, {by_id[sid]['company']} -> {f['designation']}, {f['company']}")
    if not APPLY:
        return

    BACKUP.mkdir(exist_ok=True)
    for f in ("sessions.json", "speakers.json"):
        shutil.copy2(ROOT / "data" / f, BACKUP / f)
    shutil.copytree(ROOT / "photos" / SHARANYA, BACKUP / "photos", dirs_exist_ok=True)
    for suf in (".png", ".json", "_view.png"):
        shutil.copy2(ROOT / "cutouts" / f"{SHARANYA}{suf}", BACKUP / f"{SHARANYA}{suf}")
    shutil.copy2(ROOT / "work" / SHARANYA / "enhanced.png", BACKUP / "enhanced.png")

    with S.LOCK:
        new_ids = {n: S.new_speaker(n, *dc)["id"] for n, dc in NEW_SPEAKERS.items()}
        for sid, f in SPEAKER_FIELDS.items():
            S.update(sid, **f)
        sessions = [s for s in S.load_sessions() if s["id"] not in DROP]
        for s in sessions:
            ch = SESSIONS.get(s["id"], {})
            for k, v in ch.items():
                s[k] = [new_ids[x[4:]] if x.startswith("NEW:") else x for x in v] if k == "speakers" else v
            if s["id"] == "cbae1fa7b6":
                s["flags"] = [f for f in s.get("flags", []) if "TBA" not in f] + ch["flags"]
            # Kanishka Sarkar (Eon D1 #9, added 15:35) on her own record
            if s["title"].startswith("Policing the Invisible"):
                s["speakers"] = [KANISHKA if i == SHARANYA else i for i in s["speakers"]]
        d2 = [s for s in sessions if s.get("group") == "Infinity D2"]
        for n, s in enumerate(sorted(d2, key=lambda x: x["seq"]), 1):
            s["seq"] = n
        S.save_sessions(sessions)
    repair_sharanya()
    print("applied; backup in", BACKUP)


if __name__ == "__main__":
    main()
