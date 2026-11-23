"""What goes in the IBW compilation, in order. Each clip: guest, source ranges (seconds, raw Riverside track), caption text.
Nidhi's questions are left out; only the guests' own words about IBW (the Mumbai answers are saved for a later compilation).
Inside a clip, pauses longer than 0.4 s are tightened automatically; ranges only need to drop fumbles."""

# fast cold open: one line per guest, word-pop captions
HOOK = [
    ("adithya",  [(1192.22, 1196.75)], "Every single person that you see out on the internet, all of their Twitter PFPs has now suddenly come to life."),
    ("sumit",    [(1511.80, 1513.62)], "I would say builder energy, right?"),
    ("denver",   [(2276.00, 2279.80)], "Super high-value people, high-value production."),
    ("seker",    [(1738.08, 1739.36), (1739.64, 1740.58)], "It was energetic. It was well-organized."),
    ("tajinder", [(2005.48, 2007.30)], "But I believe IBW is a great platform."),
    ("ashish",   [(1756.95, 1761.22)], "It was flawlessly organized. I think kudos to the entire team."),
]

# one section per guest, in this order
SECTIONS = [
    ("sumit", [
        ([(1452.95, 1454.75)], "I have attended in the last two years."),
        ([(1472.55, 1503.40)], "Last year, the experience was good. I got to see a lot of friends, a lot of builders, a lot of community people, "
                               "a lot of our customers as well. And I think the best part about IBW conference is you get to meet your customers. "
                               "They tell you their stories of how they came into crypto, and a lot of people show their apps, their portfolio "
                               "and their thesis, and a lot of builders come up and show, this is what they are building. So it's good to see "
                               "all of that on the ground and interact with those fellow builders who will, in future, maybe create "
                               "billion-dollar companies in this space."),
        ([(1510.95, 1518.05)], "I think I would say builder energy, right? There's a lot of builder energy that I experience whenever I come "
                               "to IBW conferences."),
    ]),
    ("ashish", [
        ([(1687.15, 1695.50)], "Last year, I think it was very fun. I think, like I said, right, interacting with like-minded people, "
                               "getting different opinions as well."),
        ([(1695.70, 1699.58), (1705.40, 1710.70)], "You know, Kashiv was there, Addy was there, talking to them. And I think meeting them, "
                               "a lot of people for the very first time, was very helpful to know them personally."),
        ([(1710.80, 1714.62)], "So I think IBW, for me, has always been about learning."),
        ([(1726.10, 1733.50)], "I think IBW has been a great place, at least for me, to build good connections in crypto."),
        ([(1741.20, 1761.22)], "The right crypto community that IBW is forming, I think it's fabulous. Bringing different stakeholders "
                               "in the same platform, and how you guys have organized it is superb. While there were hundreds and thousands "
                               "of people there, but it was flawlessly organized. I think kudos to the entire team."),
    ]),
    ("adithya", [
        ([(1143.85, 1146.85)], "It was very exhilarating. Saw a lot of my friends there."),
        ([(1147.00, 1158.70)], "So all of these internet people that I used to comment on, that I used to talk to on the internet, but now "
                               "suddenly right in front of me. So definitely that was a huge game changer for me. Met a lot of cool people, "
                               "and met a lot of existing friends."),
        ([(1160.68, 1163.62)], "I think it was an amazing event, organized extremely well."),
        ([(1165.10, 1174.95)], "I did see that there were a lot of developers also come in. So I would say this year, particularly as an "
                               "ecosystem that is looking for more people to build on, I think it's extremely good for us as well."),
        ([(1175.00, 1177.00), (1181.10, 1181.80)], "So we're very pumped up as an ecosystem. "
                               "So, very excited."),
        ([(1188.95, 1205.45)], "People. That is the first thing that comes to my mind. Every single person that you see out on the internet, "
                               "all of their Twitter PFPs has now suddenly come to life. And it's so nice to finally be able to talk to these "
                               "people, jam on a couple of ideas and actually talk about where the industry is going to be headed, "
                               "have dinner with them."),
    ]),
    ("denver", [
        ([(2194.40, 2196.32), (2196.76, 2198.44)], "I think it was the first one, at '23 IBW."),
        ([(2202.85, 2204.25), (2204.60, 2206.95)], "It was an amazing experience back then. It was just starting out."),
        ([(2215.30, 2219.68), (2221.30, 2223.36)], "It made a lot of sense that, you know, that there's a whole conference to talk about, "
                               "which aren't usually taken up."),
        ([(2251.10, 2253.14), (2253.74, 2254.50)], "Overall, the scale of IBW and all was great."),
        ([(2268.39, 2270.76), (2271.22, 2271.56), (2272.14, 2273.01), (2275.99, 2280.35), (2280.66, 2281.66)],
         "The more glitzy and glamour part of crypto, for sure. Super high-value people, high-value production, "
         "and, you know, just great conversations."),
    ]),
    ("tajinder", [
        ([(1990.85, 1998.00)], "This is the first IBW that personally I am, you know, or we as Finvasia, are participating in."),
        ([(1999.30, 2004.17), (2005.48, 2010.45)], "We participate in a lot of expos and forums across the world. It's a regular thing. But I believe IBW is a "
                               "great platform, and we are excited to see what IBW is building."),
        ([(2010.95, 2015.75)], "So this is the first time. Hopefully, we'll do a lot more with IBW going forward."),
        ([(2015.95, 2028.13)], "I hope to see a lot of founders coming together. I hope to see a lot of people, you know, looking to build "
                               "regulated products on blockchain and building that ecosystem."),
    ]),
    ("seker", [
        ([(1738.08, 1739.36), (1739.64, 1740.98), (1741.60, 1750.35)],
         "It was energetic. It was well-organized. It was, you know, everybody you needed to meet, everything you needed to do was "
         "in like one location and easily accessible too. So there was none of the traffic nightmares that sometimes plague other events."),
        ([(1750.85, 1753.78)], "The events lineup itself was very carefully curated."),
        ([(1754.90, 1758.95)], "The speakers were all, you know, the people who are moving and shipping things in the industry."),
        ([(1759.85, 1762.20)], "So, yeah, it was overall a very positive experience."),
    ]),
]
