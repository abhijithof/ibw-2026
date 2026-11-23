"""Tracked surfaces. Coordinates are pixels in the anchor frame of the original 848x464 plate.
poly    : where the surface's features live (one polygon or a list)
exclude : regions in anchor coords to ignore (moving content, near objects), re-projected per frame
model   : homography (real planes) or similarity (floating graphics, steadier)
"""

TRACKS = [
    # opening: background behind her (portal + title float here)
    dict(name="open", anchor=110, start=1, end=215, model="similarity", thresh=1.5,
         poly=[(0, 0), (848, 0), (848, 300), (0, 300)],
         exclude=[[(0, 130), (110, 130), (110, 300), (0, 300)]]),
    # building facade across the road (date / venue)
    dict(name="facadeA", anchor=300, start=225, end=432, thresh=1.5,
         poly=[(-450, -80), (1300, -80), (1300, 215), (-450, 215)]),
    # same street, further along (institutional forum)
    dict(name="facadeB", anchor=490, start=462, end=560, model="affine", thresh=1.5,
         poly=[(-250, -60), (440, -60), (440, 150), (-250, 150)],
         exclude=[[(140, -60), (172, -60), (172, 160), (140, 160)]]),
    # skyline behind her while the camera arcs (future asset forum)
    dict(name="sky", anchor=620, start=552, end=728, model="similarity", thresh=1.5,
         poly=[(-200, -60), (1100, -60), (1100, 200), (-200, 200)],
         exclude=[[(740, -60), (848, -60), (848, 260), (740, 260)]]),
    # plaza (side events)
    dict(name="plaza", anchor=790, start=732, end=880, model="similarity", thresh=1.5,
         poly=[(-200, -60), (1000, -60), (1000, 230), (-200, 230)],
         exclude=[[(690, 150), (848, 150), (848, 400), (690, 400)]]),
    # storefront with the LED screen (title sponsor)
    dict(name="led", anchor=960, start=892, end=1072, model="affine", thresh=1.5,
         poly=[(-300, -60), (1200, -60), (1200, 400), (-300, 400)],
         exclude=[[(186, -400), (476, -400), (476, 368), (186, 368)]]),
    # shop window display (platinum + gold)
    dict(name="window", anchor=1080, start=968, end=1165, model="affine", thresh=1.5,
         poly=[(-300, -60), (1200, -60), (1200, 380), (-300, 380)]),
    # red store + marble pillar (silver + bronze)
    dict(name="pillar", anchor=1230, start=1176, end=1312, thresh=1.5,
         poly=[(250, -60), (1100, -60), (1100, 330), (250, 330)]),
    # floor tiles (wayfinding)
    dict(name="floor", anchor=1420, start=1296, end=1505, thresh=1.2,
         poly=[(0, 290), (848, 285), (848, 464), (0, 464)]),
    # far end of the plaza (closing portal)
    dict(name="end", anchor=1460, start=1396, end=1549, thresh=1.5,
         poly=[(0, 0), (848, 0), (848, 290), (0, 290)]),
]
