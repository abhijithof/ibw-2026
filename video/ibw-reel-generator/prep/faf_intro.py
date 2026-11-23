"""Layers for the Future Asset Forum screensaver's opening: the IBW 2026 Conference logo
(assets/faf/src/ibw-conference.svg) building in the way it does in the IBW Main Day screensaver (plate
frames 129-147): the lotus assembles piece by piece while it turns upright, "IBW 2026" slides in from the
right, the white tag grows out to the right and CONFERENCE is uncovered with it. faf.py animates them.

The SVG is rendered in Chromium one part at a time, all in the same box, at the size the logo first
holds on screen (LOGO_H). The lotus is a single gradient under white facet lines, so its pieces are
cut along those lines: each facet's interior is a connected region, and every lotus pixel belongs to
the nearest one.

    python -I prep/faf_intro.py      -> assets/faf/intro/*.png + intro.json   (needs playwright + chromium)
"""
import json
import os
import xml.etree.ElementTree as ET

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "assets", "faf")
OUT = os.path.join(DIR, "intro")
SVG = os.path.join(DIR, "src", "ibw-conference.svg")
LOGO_H = 640                 # wall px: the image box's height while the logo holds big (as large as in IBW's)
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)

# top-level children of the SVG (document order): 0 lotus mask, 1 lotus group, 2-4 + 16 "IBW 2026",
# 5 the tag, 6-15 the CONFERENCE letters, 17 defs
PARTS = {"lotus": [0, 1, 17], "text": [2, 3, 4, 16], "tag": [5], "letters": list(range(6, 16))}
LOTUS_FILL, LOTUS_LINES = [1], [2, 18]       # inside the lotus group: the gradient; the white facet lines


def part_svg(keep, lotus_keep=None):
    root = ET.parse(SVG).getroot()
    kids = list(root)
    for i, c in enumerate(kids):
        if i not in keep:
            root.remove(c)
        elif i == 1 and lotus_keep is not None:
            for j, g in enumerate(list(c)):
                if j not in lotus_keep:
                    c.remove(g)
    return ET.tostring(root, encoding="unicode")


def render(svgs, height):
    """Each SVG string -> straight RGBA float, all at the same image-box size."""
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 4000, "height": 1600})
        for s in svgs:
            path = os.path.join(DIR, "_part.svg")
            with open(path, "w", encoding="utf8") as f:
                f.write(s)
            html = os.path.join(DIR, "_part.html")
            with open(html, "w", encoding="utf8") as f:
                f.write("<!doctype html><html><body style='margin:0;background:transparent'>"
                        f"<img id='l' src='_part.svg' style='height:{height}px;display:block'></body></html>")
            pg.goto("file:///" + html.replace("\\", "/"))
            pg.wait_for_timeout(250)
            png = os.path.join(DIR, "_part.png")
            pg.screenshot(path=png, clip=pg.locator("#l").bounding_box(), omit_background=True)
            im = cv2.imread(png, cv2.IMREAD_UNCHANGED)
            out.append(cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255)
            for f in (path, html, png):
                os.remove(f)
        b.close()
    return out


def save16(path, rgba):
    cv2.imwrite(path, cv2.cvtColor((rgba * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGBA2BGRA))


def facets(fill, lines, lotus_a):
    """Label image of the lotus pieces (0 = not lotus), ordered clockwise from the top left."""
    inner = ((fill > 0.5) & (lines < 0.25)).astype(np.uint8)
    inner = cv2.erode(inner, np.ones((3, 3), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(inner, connectivity=4)
    keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 400]
    # every lotus pixel joins the nearest interior
    seeds = np.isin(lab, keep)
    _, near = cv2.distanceTransformWithLabels((~seeds).astype(np.uint8), cv2.DIST_L2, 5,
                                              labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(seeds)
    lut = np.zeros(near.max() + 1, np.int32)
    lut[near[ys, xs]] = lab[ys, xs]
    full = lut[near]
    full[lotus_a < 0.004] = 0
    # order: clockwise around the lotus centre, starting at the top left (as the plate builds it)
    a = lotus_a > 0.5
    cy, cx = np.argwhere(a).mean(axis=0)
    ang = {i: (np.degrees(np.arctan2(cent[i][1] - cy, cent[i][0] - cx)) + 135) % 360 for i in keep}
    order = sorted(keep, key=lambda i: ang[i])
    out = np.zeros_like(full, np.uint8)
    for k, i in enumerate(order, 1):
        out[full == i] = k
    return out, (float(cx), float(cy))


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    names = list(PARTS)
    svgs = [part_svg(PARTS[k]) for k in names]
    svgs += [part_svg([0, 1, 17], LOTUS_FILL), part_svg([0, 1, 17], LOTUS_LINES), part_svg(list(range(18)))]
    ims = render(svgs, LOGO_H)
    layers = dict(zip(names, ims[:4]))
    fill, lines, whole = ims[4][..., 3], ims[5][..., 3], ims[6]
    meta = {"h": whole.shape[0], "w": whole.shape[1], "layers": {}}
    for k, im in layers.items():
        save16(os.path.join(OUT, f"{k}.png"), im)
        meta["layers"][k] = f"intro/{k}.png"
    save16(os.path.join(OUT, "logo.png"), whole)
    meta["logo"] = "intro/logo.png"

    lab, centre = facets(fill, lines, layers["lotus"][..., 3])
    cv2.imwrite(os.path.join(OUT, "facets.png"), lab)
    meta["facets"], meta["n_facets"], meta["lotus_c"] = "intro/facets.png", int(lab.max()), centre

    # the tag's slant (for the edge that uncovers it): its left side at the top and bottom rows
    ta = layers["tag"][..., 3] > 0.5
    rows = np.where(ta.any(axis=1))[0]
    y0, y1 = rows[0] + 2, rows[-1] - 2
    xl0, xl1 = np.where(ta[y0])[0][0], np.where(ta[y1])[0][0]
    xr0 = np.where(ta[y0])[0][-1]
    meta["tag"] = {"y0": int(y0), "y1": int(y1), "x_top": int(xl0), "x_bot": int(xl1), "x_right_top": int(xr0)}
    # the composite of the parts must equal the whole logo
    comp = np.zeros_like(whole)
    for k in names:
        a = layers[k][..., 3:4]
        comp[..., :3] = comp[..., :3] * (1 - a) + layers[k][..., :3] * a
        comp[..., 3:4] = comp[..., 3:4] * (1 - a) + a
    d = np.abs(comp[..., :3] * comp[..., 3:4] - whole[..., :3] * whole[..., 3:4]) * 255
    print(f"logo {whole.shape[1]}x{whole.shape[0]}; {meta['n_facets']} lotus pieces; tag {meta['tag']}; "
          f"parts vs whole: mean {d.mean():.3f}, max {d.max():.0f}")
    with open(os.path.join(DIR, "intro.json"), "w") as f:
        json.dump(meta, f, indent=1)


if __name__ == "__main__":
    main()
