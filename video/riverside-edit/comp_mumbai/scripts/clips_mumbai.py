"""The Mumbai compilation (60-second cut): every guest's catchiest Mumbai line, all word-pop style.
v2 after "the audio is being cut off many times": every bite is ONE continuous take, from silence to silence (or the
deepest dip between two words for guests who never pause), whole sentences only, no words spliced out. Only dead air
longer than 0.7 s is shortened, cut in the middle of the silence with 0.22 s kept each side.
HOOK plays before the title slam, POST after it. Edges picked with gaps.py and checked with verify_clips.py.
Aishwary's recording hasn't been shared yet, so they're not in this cut.
v3: Edul added; Seker, Sumit, Edul moved after the others; Adithya ends at 'finest.' (no pause before 'banger') to stay under 60 s."""

HOOK = [
    ("kashif",   [(1021.75, 1028.12)], "Gateway of India is my favourite place. There is a different vibe altogether."),
]

POST = [   # v3: Seker, Sumit and Edul go after the other speakers
    ("adithya",  [(1230.28, 1233.10)], "Mumbai has done nothing but treat me with its finest."),
    ("ashish",   [(1828.05, 1833.46)], "So usually I stop my cab on a roadside, grab a couple of vada pavs, and that's my breakfast."),
    ("tajinder", [(2077.55, 2079.95)], "But I love the city. I love the vibe of the city."),
    ("denver",   [(2543.95, 2559.40)],
     "Very interestingly, fun fact, I think the first meal that the Devcon lead had, Nathan had in India, was Bade Miya. "
     "And I think maybe that's why Devcon is happening in Mumbai. At least that's my theory."),
    ("seker",    [(1781.95, 1787.62)], "It's always a joy coming to Mumbai. "
                                       "It's got a different energy and feel to it than any other city I've been to in my life."),
    ("sumit",    [(1532.72, 1539.67)], "I did my study in Mumbai. I was in IIT Bombay for five years, "
                                       "and then after that I lived in Mumbai for another four or five years."),
    ("edul",     [(1501.40, 1508.00)], "There's a running joke in the family that if you go from Churchgate to Virar, "
                                       "every other station has a relative somewhere staying there."),
]

SECTIONS = []
TITLE_LEN = 1.6                   # quick logo slam on the drop
OUTRO_LEN = 4.0
KEEP, LONGEST = 0.22, 0.70        # only real dead air (> 0.7 s) is shortened, and never closer than 0.22 s to a word
QUIET_DB = 30                     # 'silence' = 30 dB under the guest's speech level
SWITCH = 1.9                      # re-frame (punch in / out) about this often inside a bite: video only, the audio runs on
OUT = "out/offstage_mumbai_60s"
