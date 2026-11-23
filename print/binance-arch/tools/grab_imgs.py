# List the large images a page loads (to find official Binance app/phone visuals).
import json, sys
from playwright.sync_api import sync_playwright
seen = {}
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge'); pg = b.new_page(viewport={'width': 1600, 'height': 1000})
    def on(r):
        ct = r.headers.get('content-type', '')
        if 'image' in ct:
            try: seen[r.url] = len(r.body())
            except Exception: pass
    pg.on('response', on)
    for u in sys.argv[1:]:
        try: pg.goto(u, wait_until='networkidle', timeout=60000)
        except Exception as e: print('ERR', u, e)
        for _ in range(12): pg.mouse.wheel(0, 1200); pg.wait_for_timeout(300)
    b.close()
for u, n in sorted(seen.items(), key=lambda x: -x[1])[:25]: print(n, u)
