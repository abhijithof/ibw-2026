"""Open the dashboard, wait for photos, drag the Large photo, export, screenshot."""
import json, sys, time, urllib.request
from playwright.sync_api import sync_playwright
U = "http://localhost:5330"
st = lambda: json.load(urllib.request.urlopen(U + "/api/state"))
for _ in range(180):
    if not any(s["busy"] for s in st()["speakers"]): break
    time.sleep(1)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1600, "height": 1000})
    errs = []; pg.on("console", lambda m: m.type == "error" and errs.append(m.text)); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(U); pg.wait_for_timeout(2500)
    pg.screenshot(path="work/ui_1.png", full_page=False)
    if "--drag" in sys.argv:
        img = pg.locator("#stage-large .pip-photo"); bb = img.bounding_box()
        pg.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + 120); pg.mouse.down(); pg.mouse.move(bb["x"] + bb["width"] / 2 + 40, bb["y"] + 150, steps=6); pg.mouse.up()
        pg.wait_for_timeout(1200)
        print("adjust", st()["speakers"][0]["adjust"])
    pg.locator("#stage-medium").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    pg.screenshot(path="work/ui_2.png")
    print("errors", errs)
    b.close()
