"""The 60-second cut of the IBW compilation: only the catchiest complete sentences, all word-pop style.
HOOK plays before the title slam, POST after it. Every bite starts and ends on a sentence boundary
(edges snapped to energy dips with snap.py and checked with peek.py)."""

HOOK = [
    ("adithya", [(1192.22, 1196.75)], "Every single person that you see out on the internet, all of their Twitter PFPs has now suddenly come to life."),
    ("edul",    [(1366.46, 1370.62)], "Fun fact, Saber actually was launched in IBW '23."),
]

POST = [
    ("edul",     [(1373.16, 1375.02), (1375.73, 1378.24)], "So we owe a lot of our growth to that platform that IBW offered us a few years ago."),
    ("sumit",    [(1480.53, 1483.65)], "The best part about IBW conference is, like, you get to meet your customers."),
    ("seker",    [(1738.08, 1739.36), (1739.64, 1740.58)], "It was energetic. It was well-organized."),
    ("denver",   [(2275.99, 2280.35), (2280.66, 2281.66)], "Super high-value people, high-value production, and, you know, just great conversations."),
    ("tajinder", [(2005.48, 2010.66)], "But I believe IBW is a great platform, and we are excited to see what IBW is building."),
    ("ashish",   [(1753.36, 1754.53), (1754.93, 1761.22)], "While there were hundreds and thousands of people there, but it was flawlessly organized. "
                                                          "I think kudos to the entire team."),
    ("seker",    [(1755.15, 1758.95)], "The speakers were all, you know, the people who are moving and shipping things in the industry."),
    ("edul",     [(1442.69, 1447.34), (1453.15, 1455.00), (1455.31, 1463.95)],
     "When you're sitting in your room and building this alone in a bear market, it can feel very depressing. "
     "But then when you go to IBW and see the thousands, if not tens of thousands of people committed to doing the same, you feel hope."),
]

SECTIONS = []
TITLE_LEN = 1.6                   # quick logo slam on the drop
OUTRO_LEN = 4.0                   # end card (the song's last hit lands 1.5 s in); keeps the cut under 60 s
KEEP, LONGEST = 0.09, 0.26        # tighter pauses than the long cut
SWITCH = 1.9                      # re-frame (punch in / out) about this often inside a bite
OUT = "out/offstage_ibw_60s"
