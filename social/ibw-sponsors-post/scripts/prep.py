"""Collect the best source for every IBW 2026 sponsor (platinum..bronze, website order as of 2026-10-29)
and rasterise each to a tight-trimmed, high-res PNG in logos/ (SVGs via Chromium at 6x).
usage: python scripts/prep.py   -> logos/<tier>_<nn>_<name>.png + logos/manifest.json + logos/sheet.png"""
import base64, json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LIB = Path.home() / "Downloads" / "IBW2026_Sponsors_Partners_Logos"

# logos whose wordmark is too dark for the dark post: recolour everything right of this x-fraction to white
WHITEN = {"Mudrex": 0.28}

# best source per logo: HQ_SVG (official) > HQ_PNG (upscale) > site file
TIERS = {
    "platinum": ["2_Platinum_Sponsors", ["01_CoinDCX.svg", "02_CoinSwitch.svg", "HQ_PNG:03_BINGOLD.png"]],
    "gold": ["3_Gold_Sponsors", ["HQ_PNG:01_Blockmaze.png", "HQ_PNG:02_Mudrex.png"]],
    "silver": ["4_Silver_Sponsors", ["01_Tangem.svg", "02_Pi42.svg", "03_Bybit.svg", "05_Verem.png", "HQ_SVG:04_Liminal.svg"]],
    "bronze": ["5_Bronze_Sponsors", ["01_rns.id.svg", "HQ_SVG:02_WazirX.svg", "HQ_PNG:03_Limocoin.png", "HQ_PNG:04_Cosmic.png",
                                     "05_Mochatrade.svg", "06_Fuel.svg", "07_BORN.LIVE.png"]],
}


def src_path(folder, spec):
    if ":" in spec:
        hq, name = spec.split(":")
        return LIB / hq / folder / name
    return LIB / folder / spec


def trim(im):
    im = im.convert("RGBA")
    a = im.getchannel("A").point(lambda v: 255 if v > 8 else 0)
    return im.crop(a.getbbox())


def svg_png(pg, svg, out, height=600):
    pg.set_content(f"""<html><body style="margin:0;background:transparent">
<img id="l" src="data:image/svg+xml;base64,{base64.b64encode(svg.read_bytes()).decode()}" style="height:{height}px;display:block"></body></html>""")
    pg.wait_for_function("document.getElementById('l').complete")
    pg.locator("#l").screenshot(path=str(out), omit_background=True)


def main():
    out = ROOT / "logos"
    out.mkdir(exist_ok=True)
    manifest = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(device_scale_factor=2)
        for tier, (folder, specs) in TIERS.items():
            for i, spec in enumerate(specs, 1):
                src = src_path(folder, spec)
                name = src.stem.split("_", 1)[1]
                dst = out / f"{tier}_{i:02d}_{name}.png"
                if src.suffix == ".svg":
                    svg_png(pg, src, dst)
                    im = Image.open(dst)
                else:
                    im = Image.open(src)
                im = trim(im)
                if name in WHITEN:
                    px = im.load()
                    for y in range(im.height):
                        for x in range(int(im.width * WHITEN[name]), im.width):
                            px[x, y] = (255, 255, 255, px[x, y][3])
                im.save(dst)
                manifest.append(dict(tier=tier, name=name, file=dst.name, src=str(src), size=im.size))
                print(f"{tier:9s} {name:12s} {im.size}  <- {src.relative_to(LIB)}")
        b.close()
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    # contact sheet on dark grey
    sheet = Image.new("RGBA", (1800, 120 * len(manifest)), (30, 30, 30, 255))
    for k, m in enumerate(manifest):
        im = Image.open(out / m["file"])
        im.thumbnail((1700, 100))
        sheet.alpha_composite(im, (50, 120 * k + 10))
    sheet.convert("RGB").save(out / "sheet.png")


if __name__ == "__main__":
    main()
