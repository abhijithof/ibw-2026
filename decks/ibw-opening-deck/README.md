# IBW2026 opening deck (Karthik, 10:30 Day 1, Binance Stage)

Rebuild: `python -X utf8 build.py`. Headline text is live WHITE (user choice: Google Slides turns gradient text blue). Rainbow card outlines + photo shades are baked PNGs via bake.py (Google drops gradient lines). make.py (baked rainbow text) is kept but unused.
Render check: `powershell -File render.ps1 -deck <pptx> -prefix n`, which exports PNGs to render/ through PowerPoint COM.

Inputs:
- Logos: assets/png/roster.json. It was pulled from the indiablockchainweek.com homepage tiers on 2026-10-30 by prep_logos.py; sponsor PNGs come from ibw-sponsors-post/logos.
- Maps: Downloads/IBW26-ballroom…79x59in (4).png (with the "You are here" pin painted out) and the GT …26.6x34.8in (1).png.
- QR codes: assets/qr/. connect = https://connect.indiablockchainweek.com/, telegram = t.me/ibw_official.
- Numbers: 130+ speakers (134 unique on the site), 43 sessions, 19 sponsors + PwC + 28 media + 39 community = 87, and 90+ side events.
