"""Bring sessions + speakers in line with "IBW 2026 _ Final Agenda.xlsx" (2026-10-31 update).

    python scripts/agenda_v2.py            print what would change
    python scripts/agenda_v2.py --apply    write data/sessions.json + data/speakers.json (backup in work/backup_agenda_v2)

The sheet is written loosely (bullets, notes, typos, placeholders, the FAF block twice), so the agenda is transcribed
here by hand, one session per row, from the sheets "IBW Stage Infinity Day 1/2", "FAF Agenda Infinity Day 2" and
"Institutional Forum (Eon) Day 1/2". A person is "Name" (an existing speaker, kept as is) or
("Name", designation, company) (created, or updated to that). "@<id>" picks one of two same-name speakers.
Moderators come last on a session (firesides = speaker + moderator, as in import_agenda.py). Every judgment call is in
the session's flags, which the dashboard and PIP_Sessions_Review.csv show.
"""
import re
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import server as S  # noqa: E402

D1, D2 = "Infinity Stage, Day 1", "Infinity Stage, Day 2"
E1, E2 = "Eon Stage (Institutional Forum), Day 1", "Eon Stage (Institutional Forum), Day 2"
GROUP = {D1: "Infinity D1", D2: "Infinity D2", E1: "Eon D1", E2: "Eon D2"}
IIF = "IIF"

# stage, time, format, title, event, people, flags
AGENDA = [
    # ---------- Infinity Stage, Day 1 ----------
    (D1, "08:30 – 10:30", "BREAK", "Registration & Networking", None, [], []),
    (D1, "10:30 – 10:45", "KEYNOTE", "Welcome to IBW 2026", None, ["Karthik Selvaraj"], []),
    (D1, "10:45 – 11:00", "KEYNOTE", "How India Wins Really Big in the New Economy", None, ["Tak Lee"], []),
    (D1, "11:00 – 11:20", "KEYNOTE", "India Landscape Report Launch 2026", None, ["Sharanya Sahai"], []),
    (D1, "11:20 – 11:45", "FIRESIDE", "TradFi-DeFi Convergence & the Financial Super App Evolution", None, ["SB Sekar", "Debangana Ghosh"],
     ["title from the 2026-10-31 15:02 sheet (was 'Fireside w/ Binance'); its subtitle 'Exploring how crypto exchanges...' is left off the wall"]),
    (D1, "11:45 – 12:30", "PANEL", "Collateral Is the New Bridge: RWAs Merge TradFi and DeFi", None,
     ["@1024b9bdaf", "SB Sekar", ("Mridul Gupta", "Founding Partner", "CoinDCX"),
      ("Nikhil Agarwal", "Assistant Editor", "Times Internet")], []),
    (D1, "12:30 – 01:00", "PANEL", "India’s Balance Sheet On-Chain: Gold, Land and Bonds", None,
     [("Varun Chugh", "External Financial Advisor", "BinGold"), "Tajinder Virk", "Manish Tewari", "Sharanya Sahai"],
     ["Varun Chugh: the sheet writes the company as BINGOLD; set as BinGold, as elsewhere"]),
    (D1, "01:00 – 02:00", "BREAK", "Lunch Break", None, [], []),
    (D1, "02:00 – 02:20", "FIRESIDE", "No Star, No Fee, No Media Plan: The Hanuman Ansh Story", None, ["Vishal Chaturvedi", "Akshaye Rathi"], []),
    (D1, "02:20 – 02:40", "KEYNOTE", "The Next 100 Million Will Never Search for 'Crypto'", None, ["Mridul Gupta"], []),
    (D1, "02:40 – 03:20", "PANEL", "The Stablecoin Stack: Emerging-Market Rails, What Is Missing", None,
     ["Sitashwa Srivastava", "Abdulfatai Suleiman", "Shravya Aggarwal", "Saurabh Kumar"], []),
    (D1, "03:20 – 03:40", "KEYNOTE", "Future of Ownership & the Rise of Third Markets", None, ["Tajinder Virk"], []),
    (D1, "03:40 – 04:00", "KEYNOTE", "Special Address", None,
     [("Adv. Ashish Shelar", "Minister of Electronics, IT, AI and Cultural Affairs", "Government of Maharashtra")],
     ["the sheet titles this slot only 'Reserved'; the wall says SPECIAL ADDRESS, rename it if there is a title"]),
    (D1, "04:00 – 04:40", "PANEL", "A Tale of Two Strategies: Why Liquid and Venture Diverge", None,
     ["Doug Hsu", "Praneeth Srikanti", "Amit Mehra", "Sharanya Sahai"], []),
    (D1, "04:40 – 05:10", "PANEL", "What Happens When AI Can Build a Protocol?", None, ["Nick Dodson", "Harshit Tiwari", "Adithya Dinesh"],
     ["moderator 'Aditya Dinersh, Growth & Ecosystem, Starkware' = Adithya Dinesh (kept his title Ecosystem Manager, as on Day 2)"]),
    (D1, "05:10 – 05:20", "KEYNOTE", "Devcon in India: What It Means for Indian Builders", None, ["Nethan"],
     ["moved from Day 2 to Day 1 in this agenda"]),
    (D1, "05:20 – 05:30", "BREAK", "Day 1 Wrapup and Day 2 Preview by Crypto Addy", None, [], []),

    # ---------- Infinity Stage, Day 2 (FAF block from the "FAF Agenda Infinity Day 2" sheet) ----------
    (D2, "08:30 – 10:30", "BREAK", "Registration & Networking", None, [], []),
    (D2, "10:30 – 11:10", "PANEL", "The Invisible Stack: Making On-Chain Finance Fast, Private and Connected for Everyone", None,
     ["Zachary Williamson", "Prabal Banerjee", "Aishwary Gupta", "Adithya Dinesh"], []),
        (D2, "11:10 – 11:30", "RESERVED", "India at the Edge of Tomorrow: Technology, Power and the Future", None,
     [("Tuhin A. Sinha", "National Spokesperson", "BJP")],
     ["the 19:32 sheet puts this title, Tuhin and the FIU fireside's people in one slot; the user: make both walls, decide later"]),
    (D2, "11:10 – 11:30", "FIRESIDE", "Inside the FIU: Registration, Reporting and What Comes Next for Indian VDA Players", None,
     ["Ashima Batra", ("Bhupendra Chaubey", "Co-founder", "E-Sutra")],
     ["shares the 11:10 slot with Tuhin A. Sinha's talk on the 19:32 sheet (its title is gone there; questions still FIU)"]),
    (D2, "11:30 – 11:45", "KEYNOTE", "IFSCA Presentation", None, ["Dipesh Shah"], []),
    (D2, "11:45 – 12:15", "PANEL", "Your Money, Your Custody: Hardware, Institutions and the Wallet That Grandma Can Use", None,
     ["Claire McCafferty", "Alvin Kan", "Manhar Garegrat", ("Harsh Bajpai", "Ecosystem Manager", "Zcash")],
     ["Alvin Kan: the sheet says 'Chief Operating Office' (kept Officer)"]),
    (D2, "12:15 – 12:45", "PANEL", "Futures, Perps and the Indian Trader: How Crypto Derivatives Work in India", None,
     ["Mahalakshmi P", "Prateek Gupta", "Sudhakar Pradhan", ("Parth Maheshwari", "Co-founder & CTO", "Mochatrade"), "Zoina Shaikh"], []),
    (D2, "12:45 – 01:00", "KEYNOTE", "The Future of Crypto Exchanges: From Early Adoption to Mainstream Financial Infrastructure", None,
     [("Rohit Jain", "Chief Strategy & Investment Officer", "CoinDCX")], ["Rohit Jain: the sheet spells it 'Stratergy'"]),
    (D2, "01:00 – 01:30", "PANEL", "Growing Under the Rulebook: How Indian Exchanges Win Users in the Compliance Era", None,
     ["Rajagopal Menon", "Ritu Sajnani", ("Muthuswamy Iyer", "Chief Compliance Officer", "BitDelta India")],
     ["moderator TBA"]),
    (D2, "01:30 – 03:00", "BREAK", "Lunch Break", None, [], []),
    (D2, "03:00 – 03:20", "KEYNOTE", "What Becomes Valuable When Intelligence Becomes Abundant", "FAF", ["Abhinav Gupta"],
     ["now the first session of the FAF agenda"]),
    (D2, "03:20 – 03:45", "PANEL", "When Agents Can Pay: The Rails That Let AI Take Over Utility", "FAF",
     [("Tobias Bauer", "General Partner & Co-founder", "TBV"), "Francesco Andreoli", "Ashutosh Dubey",
      ("Rachit Agarwal", "Growth Lead", "Wormhole Labs")],
     ["moderator Rachit Agarwal is only on the IBW Day 2 sheet (the FAF sheet leaves it blank)"]),
    (D2, "03:45 – 04:10", "PANEL", "The Great Reallocation: Move from Utility to Culture", "FAF",
     ["Tak Lee", ("Vipul Agrawal", "Founder & CEO", "Ryllo"), "Sameer Pathak", "Sharanya Sahai"],
     ["skipped placeholder: Leadership, Swiggy Dineout and Scenes (optional)"]),
    (D2, "04:10 – 04:35", "PANEL", "What AI Cannot Replicate: The Scarcity Premium of Physical Experiences", "FAF",
     [("Maninder Singh Bains", "Former Additional Chief Secretary, Sports and Tourism", "Government of Assam"),
      ("Amit Sharma", "Founder, Doodles", "Former MD, Miraj Entertainment"), "Mayank Shroff", "Akshaye Rathi"],
     ["Maninder Singh Bains: the FAF sheet says 'Maninder Singh'"]),
    (D2, "04:35 – 05:00", "PANEL", "The New Economics of Shows & IPs in the Age of AI Content", "FAF",
     [("Shreyansh Pandey", "Head of Originals", "TVF"), ("Bharath Laxmipati", "CMO", "Green Gold Animation"),
      ("Gautam Thakker", "CEO", "Everymedia Technologies"), ("Anisha Gaba", "Associate Director", "Warner Music Group"),
      "Akshaye Rathi"],
     ["Anisha Gaba: '(maybe)' in the agenda", "moderator Akshaye Rathi is on the IBW Day 2 sheet; the FAF sheet says TBC"]),
    (D2, "05:00 – 05:25", "PRESENTATION", "From Fans to Owners: Building the Ownership Layer of Culture", "FAF",
     ["Vipul Agrawal", ("Veronica", "Core Team", "Network State"), ("Neera", "COO", "RealX"), "Abhinav Gupta"],
     ["Neera (RealX) is only on the FAF sheet"]),
    (D2, "05:25 – 05:30", "BREAK", "IBW 2026 Closing by Hashed Emergent Team", None, [], []),

    # ---------- Eon Stage (Institutional Forum), Day 1 ----------
    (E1, "08:30 – 10:40", "BREAK", "Registration & Networking", IIF, [], []),
    (E1, "10:40 – 11:00", "KEYNOTE", "Opening note", IIF, ["Nishtha Upadhyay"], []),
    (E1, "11:00 – 11:40", "PANEL", "Banking the Non-Human Client: AI x Payments", IIF,
     ["Amit Das", "Ashutosh Dubey", "Vishal Gupta", "Abhinav Gupta"], []),
    (E1, "11:40 – 12:20", "PANEL", "Code, Capital, Compliance: Indian Law Meets Smart Contracts", IIF,
     ["Jaideep Reddy", "Suril Desai", "Harshil Agarwal", "Chandan Goswami", "Akshaya Parthasarathy"], []),
    (E1, "12:20 – 01:00", "PANEL", "Issue, Hold, Distribute: India’s Tokenisation Value Chain", IIF,
     ["Shaan Zaveri", "Manhar Garegrat",
      ("Vishwas Bajaj", "Vice President of Digital Asset Custody and Tokenization", "State Street"),
      "Pranjal Agarwal", "Pramod Mishra"], []),
    (E1, "01:00 – 02:00", "BREAK", "Lunch Break", IIF, [], []),
    (E1, "03:00 – 03:40", "PANEL", "Digital Assets Without Borders: Tax for Global Investors", IIF,
              ["Vinod Tanwani", ("Abhishek Mundada", "Partner", "Dhruva LLP"), ("Dinesh C Patwari", "", "Retired IRS"),
          ("Johan Castell", "Senior Producer & Host", "WION")], []),
    (E1, "03:45 – 04:15", "BREAK", "Break for Shri Ashish Shelar on IBW Main Stage", IIF, [], []),
    (E1, "04:30 – 05:15", "PANEL", "Policing the Invisible: AI, Cybercrime and Digital Assets", IIF,
     ["Madhukar Pandey", ("Nisha Kant Ojha", "Cyber Security Expert", ""),
      ("Kaushal Bheda", "Director", "Pelorus Technologies"), ("Kanhaiya Singh", "Anchor", "WION")], []),
    (E1, "05:30 – 06:15", "PANEL", "Unlocking Property Liquidity: The Roadmap for Real Estate Tokenisation in India", IIF,
     [("N Sridhar", "Chief Investment and Strategy Officer, Group Director", "Hiranandani Group"), "Tajinder Virk", "Manhar Garegrat"],
     ["N Sridhar: full title shortened (also CEO of Real Estate & Infrastructure, Industrial & Logistics)",
      "Tajinder Virk and Manhar Garegrat: 'TBD jointly' in the agenda", "skipped placeholder: MMRDA representative TBC",
      "skipped moderator: 'Wion Anchor Johan/ Kanishk'"]),
        (E1, "05:15 – 05:30", "CLOSING", "Day 1 Close", IIF, [], []),

    # ---------- Eon Stage (Institutional Forum), Day 2 ----------
    (E2, "08:30 – 10:00", "BREAK", "Registration & Networking", IIF, [], []),
    (E2, "10:30 – 10:50", "KEYNOTE", "Opening Keynote", IIF,
     [("Sanju Yadav", "Joint Director, Digital Economy & FinTech Division, Department of Economic Affairs",
       "Ministry of Finance, Government of India")],
              ["the sheet's title cell is empty (it read 'bn' before); the wall says OPENING KEYNOTE"]),
    (E2, "10:50 – 11:30", "PANEL", "From Policy to Production: What's Live in India", IIF,
     ["@a3e321007c", ("Sanmesh Kalyanpur", "Director", "Finternet"), "Rajesh Dhuddu", ("Darshika Singh", "CMO", "Pi42"),
      "Srinivas Sarkar"], []),
    (E2, "11:30 – 12:00", "PANEL", "Stress-Tested: Can Digital Asset Markets Carry Institutional Capital?", IIF,
     ["Rishi Nathany", "Sean Ballard", "Aishwary Gupta", "Pranjal Agarwal"], []),
    (E2, "12:00 – 12:50", "PANEL", "Building Trust: Security, Resilience and Investor Protection for Digital Assets", IIF,
     ["Ramesh Krishnamoorthy", "SB Sekar", "Vimal Sagar Tiwari", "Sudeep Chowdhary", "Sharanya Sahai"], []),
    (E2, "12:50 – 02:00", "BREAK", "Lunch Break", IIF, [], []),
    (E2, "02:00 – 02:45", "PANEL", "Global Market: Institutional Tokenisation Across Borders", IIF,
     ["Dipesh Shah", "Sanju Yadav", "Tajinder Virk", "Medha Srivastava", "Jaideep Reddy"],
     ["Tajinder Virk: this slot calls him 'Co-Founder & CEO, Blockmaze and Finvasia Group' (one title per person: "
      "kept 'CEO & Founder, Blockmaze')"]),
    (E2, "02:45 – 03:15", "BREAK", "Tea Break", IIF, [], []),
    (E2, "03:15 – 04:00", "PANEL", "Reimagining Fixed Income: How Tokenised Bonds Can Deepen India’s Corporate Bond Market", IIF,
     ["Maninder Cheema", "Amarjeet Singh", "Dinesh C Patwari"], ["moderator TBA"]),
    (E2, "04:30 – 05:15", "FIRESIDE", "Trusting the Machine: AI and the Future of India’s Financial Flows", IIF,
          [("Dr. Devraj Sanyal", "Head, AI & Data Sciences", "Reserve Bank Innovation Hub"), ("Kanishka Sarkar", "", "")],
     ["moderator Kanishka Sarkar: the 19:32 sheet gives no title or company"]),
    (E2, "05:15 – 05:30", "CLOSING", "Institutional Forum Close", IIF, [], []),
]
# existing speakers renamed by this agenda (old name -> new name)
RENAME = {"DC Patwari": "Dinesh C Patwari", "Kanhaiya": "Kanhaiya Singh"}
# sessions renamed by a later sheet (new title -> old title), so they keep their id
RETITLE = {
    'How India Wins Really Big in the New Economy': 'How India Wins Really Big - Why India Matters More in the New Economy',
    'TradFi-DeFi Convergence & the Financial Super App Evolution': 'TradFi - DeFi Convergence and the Financial Super App Evolution',
    'Collateral Is the New Bridge: RWAs Merge TradFi and DeFi': 'Collateral Is the New Bridge: How Tokenised Real-World Assets Are Merging TradFi and DeFi',
    'India’s Balance Sheet On-Chain: Gold, Land and Bonds': 'Tokenizing India’s Balance Sheet: Gold, Land and Bonds On-Chain',
    'A Tale of Two Strategies: Why Liquid and Venture Diverge': 'A tale of two strategies: why is there divergence in liquid crypto and venture opportunities',
    'Devcon in India: What It Means for Indian Builders': "Devcon and India: What Ethereum's Flagship Conference Means for Indian Builders",
    'Code, Capital, Compliance: Indian Law Meets Smart Contracts': 'Code, Capital, Compliance: How Indian Law Reads Smart Contracts and Tokenised Assets',
    'Issue, Hold, Distribute: India’s Tokenisation Value Chain': "Issue, Hold, Distribute: Who Builds India's Tokenisation Value Chain?",
    'Digital Assets Without Borders: Tax for Global Investors': 'Digital Assets Without Borders: Tax, Treaties and the Road Ahead for Global Investors',
    'No Star, No Fee, No Media Plan: The Hanuman Ansh Story': 'No Star, No Fee, No Media Plan, One 400 Crore Blockbuster: What Hanuman Ansh Proves About Attention When AI Makes Content Abundant',
}


def norm(n):
    return re.sub(r"[^a-z ]+", "", re.sub(r"\b(dr|adv|shri)\b\.?", "", n.lower())).split()


def main():
    apply = "--apply" in sys.argv
    with S.LOCK:
        speakers, old_sessions = S.load(), S.load_sessions()
        by_id = {s["id"]: s for s in speakers}
        for s in speakers:  # renames first, so the agenda's names find them
            if s["name"] in RENAME:
                print(f"rename  {s['name']} -> {RENAME[s['name']]}")
                s["name"] = RENAME[s["name"]]
        created, changed = [], []

        def find(name):
            hits = [s for s in speakers if norm(s["name"]) == norm(name)]
            if len(hits) > 1:
                raise SystemExit(f"two speakers called {name}: use @id")
            return hits[0] if hits else None

        def person(p):
            if isinstance(p, str):
                if p.startswith("@"):
                    return by_id[p[1:]]
                s = find(p)
                if not s:
                    raise SystemExit(f"not found: {p}")
                return s
            name, desig, company = p
            s = find(name)
            if s is None:
                s = {"id": uuid.uuid4().hex[:10], "name": name, "designation": desig, "company": company,
                     "sizes": list(S.T.SIZES), "mode": S.settings()["default_mode"], "bw": True, "extra": "", "adjust": {},
                     "photo": None, "photo_ready": False, "status": "no photo", "busy": False, "created": time.time()}
                speakers.append(s)
                by_id[s["id"]] = s
                created.append(s)
            else:
                for f, v in (("name", name), ("designation", desig), ("company", company)):
                    if (s.get(f) or "") != v:
                        changed.append(f"{s['name']}: {f} '{s.get(f) or ''}' -> '{v}'")
                        s[f] = v
            return s

        sessions, seq = [], {}
        old_by_key = {(o.get("stage"), o["title"].strip().lower()): o for o in old_sessions}
        for stage, t, fmt, title, event, people, flags in AGENDA:
            seq[stage] = seq.get(stage, 0) + 1
            ids = []
            for p in people:
                sid = person(p)["id"]
                if sid not in ids:
                    ids.append(sid)
            old = old_by_key.pop((stage, title.strip().lower()), None) or old_by_key.pop((stage, RETITLE.get(title, "").lower()), None)
            se = {"id": old["id"] if old else uuid.uuid4().hex[:10], "title": title, "speakers": ids, "group": GROUP[stage],
                  "seq": seq[stage], "stage": stage, "time": t, "format": fmt, "flags": flags,
                  "created": old["created"] if old else time.time()}
            if event:
                se["event"] = event
            sessions.append(se)
            if not old:
                print(f"new session  [{GROUP[stage]} #{seq[stage]}] {title}")
            elif [by_id[i]["name"] for i in old["speakers"] if i in by_id] != [by_id[i]["name"] for i in ids] \
                    or old.get("event") != event or old.get("seq") != seq[stage] or old["title"] != title:
                print(f"changed      [{GROUP[stage]} #{seq[stage]}] {title}")
        for o in old_by_key.values():
            print(f"dropped      [{o.get('group')} #{o.get('seq')}] {o['title']}")
        for s in created:
            print(f"new speaker  {s['name']} | {s['designation']} | {s['company']}")
        for c in changed:
            print(f"update       {c}")
        used = {i for se in sessions for i in se["speakers"]}
        print("no photo yet:", ", ".join(by_id[i]["name"] for i in used if not by_id[i].get("photo_ready")))
        print("no longer on any session:", ", ".join(sorted(s["name"] for s in speakers if s["id"] not in used)))
        print(f"{len(sessions)} sessions, {len(used)} people on them")
        if apply:
            S.save(speakers)
            S.save_sessions(sessions)
            print("applied")


if __name__ == "__main__":
    main()
