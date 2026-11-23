# Render the Binance (zeroheight) roll-up banner guide page: full screenshot, text, and image URLs.
import json, sys, pathlib
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge'); pg = b.new_page(viewport={'width': 1400, 'height': 1000})
    pg.goto(sys.argv[1], wait_until='networkidle', timeout=90000); pg.wait_for_timeout(4000)
    for _ in range(30): pg.mouse.wheel(0, 1500); pg.wait_for_timeout(250)
    pg.wait_for_timeout(2000)
    pg.screenshot(path=str(out / 'page.png'), full_page=True)
    (out / 'text.txt').write_text(pg.inner_text('body'), encoding='utf-8')
    imgs = pg.evaluate("[...document.images].map(i => [i.currentSrc || i.src, i.naturalWidth, i.naturalHeight, i.alt])")
    links = pg.evaluate("[...document.querySelectorAll('a')].map(a => [a.textContent.trim().slice(0,60), a.href]).filter(x => /download|zip|pdf|ai|svg|asset|drive|figma/i.test(x.join(' ')))")
    (out / 'assets.json').write_text(json.dumps({'imgs': imgs, 'links': links}, indent=1), encoding='utf-8')
    b.close()
