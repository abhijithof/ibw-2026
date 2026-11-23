import json, time, urllib.request, zipfile, io
from playwright.sync_api import sync_playwright
U = "http://localhost:5330"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1600, "height": 1000})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(U); pg.wait_for_timeout(2000)
    print("scale", pg.locator("#scale").input_value())
    pg.click("#exportAll")
    for _ in range(120):
        t = pg.locator("#exportinfo").inner_text()
        if "download" in t or "rror" in t: break
        time.sleep(1)
    print("info:", t)
    pg.screenshot(path="work/ui_3.png")
    href = pg.locator("#exportinfo a").get_attribute("href")
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(U + href).read()))
    print(z.namelist()); print("errors", errs)
    b.close()
