"""IBW 2026 sponsors X post (1600x900 @2x): platinum, gold, silver, bronze tiers.
Top slot is left empty for the IBW logo (the user drops it in).
usage: python scripts/prep.py && python scripts/build.py
  -> out/IBW2026_Sponsors_X.png, _1600x900.jpg, _transparent.png (no aurora BG)"""
import base64, json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BG_SRC = Path(r"C:/Users/USER/ibw-podcast-hosts/ref/img_p0_51.png")  # standee aurora (KOLs Podcast Standees_PRINT.ai)
FONTS = Path(r"C:/Users/USER/AppData/Local/Microsoft/Windows/Fonts")
JOST = Path(r"C:/Users/USER/ibw-speaker-posts/assets/Jost-VariableFont_wght.ttf")
W, H = 1600, 900

# per tier: label, accent gradient, logo area (css px^2), max logo height/width, gap between logos
TIERS = {
    "platinum": dict(label="Platinum Sponsors", accent=("#f4f6f8", "#9aa4ad"), area=27000, max_h=96, max_w=400, gap=100),
    "gold": dict(label="Gold Sponsors", accent=("#ffe08a", "#d19a2a"), area=17000, max_h=74, max_w=320, gap=120),
    "silver": dict(label="Silver Sponsors", accent=("#e6eaee", "#8d98a3"), area=6600, max_h=50, max_w=200, gap=62),
    "bronze": dict(label="Bronze Sponsors", accent=("#f2b48a", "#a8613a"), area=4300, max_h=44, max_w=170, gap=48),
}
# per-logo optical tweaks (multiplier on the computed size)
TWEAK = {"Limocoin": 1.0, "Pi42": 0.95, "rns.id": 0.85, "Bybit": 0.9, "BORN.LIVE": 1.15, "Fuel": 0.9, "BINGOLD": 1.05}


def uri(p):
    p = Path(p)
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".ttf": "font/ttf"}[p.suffix.lower()]
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def background():
    out = ROOT / "out" / "_bg.jpg"
    if not out.exists():
        bg = Image.open(BG_SRC).convert("RGB").rotate(90, expand=True)
        h = H * 2
        bg = bg.resize((round(bg.width * h / bg.height), h), Image.LANCZOS)
        x0 = (bg.width - W * 2) // 2
        bg.crop((x0, 0, x0 + W * 2, h)).save(out, quality=95)
    return out


def logo_box(m, t):
    w, h = m["size"]
    ar = w / h
    lh = (t["area"] / ar) ** 0.5
    lh = min(lh, t["max_h"], t["max_w"] / ar)
    lh *= TWEAK.get(m["name"], 1)
    return lh * ar, lh


def tier_html(tier, logos):
    t = TIERS[tier]
    a1, a2 = t["accent"]
    items = []
    for m in logos:
        lw, lh = logo_box(m, t)
        items.append(f'<img title="{m["name"]}" src="{uri(ROOT / "logos" / m["file"])}" style="width:{lw:.1f}px;height:{lh:.1f}px">')
    return f"""
  <section class="tier" style="--a1:{a1};--a2:{a2}">
    <div class="label"><i></i><span>{t['label']}</span><i></i></div>
    <div class="row" style="gap:{t['gap']}px;height:{t['max_h']}px">{''.join(items)}</div>
  </section>"""


def page(bg=True):
    man = json.loads((ROOT / "logos" / "manifest.json").read_text())
    tiers = "".join(tier_html(k, [m for m in man if m["tier"] == k]) for k in TIERS)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Jost; src: url({uri(JOST)}); font-weight: 100 900; }}
@font-face {{ font-family: Mont; src: url({uri(FONTS / 'Montserrat-VariableFont_wght.ttf')}); font-weight: 100 900; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{W}px; height:{H}px; overflow:hidden; background:{"#050505" if bg else "transparent"}; }}
.stage {{ position:relative; width:{W}px; height:{H}px; {f"background:url({uri(background())}) center/cover;" if bg else ""} }}
.vignette {{ position:absolute; inset:0; background:radial-gradient(ellipse 58% 62% at 50% 56%, rgba(0,0,0,.78) 0%, rgba(0,0,0,.6) 55%, rgba(0,0,0,0) 100%); }}
.logo-slot {{ position:absolute; left:50%; top:40px; width:250px; height:86px; transform:translateX(-50%); }}
h1 {{ position:absolute; left:0; right:0; top:146px; text-align:center; color:#fff; font:800 40px/1 Mont; letter-spacing:.6px; text-transform:uppercase; }}
.tiers {{ position:absolute; left:0; right:0; top:226px; bottom:44px; display:flex; flex-direction:column; justify-content:space-between; align-items:center; }}
.tier {{ display:flex; flex-direction:column; align-items:center; gap:18px; }}
.label {{ display:flex; align-items:center; gap:18px; font:600 15px/1 Jost; letter-spacing:4.5px; text-transform:uppercase; }}
.label span {{ background:linear-gradient(180deg, var(--a1), var(--a2)); -webkit-background-clip:text; background-clip:text; color:transparent; padding-left:4.5px; }}
.label i {{ display:block; width:110px; height:1.5px; background:linear-gradient(90deg, transparent, var(--a2)); }}
.label i:last-child {{ background:linear-gradient(270deg, transparent, var(--a2)); }}
.row {{ display:flex; align-items:center; justify-content:center; }}
.row img {{ display:block; object-fit:contain; }}
</style></head><body><div class="stage">
  {'<div class="vignette"></div>' if bg else ""}
  <div class="logo-slot"></div>
  <h1>Our Sponsors</h1>
  <div class="tiers">{tiers}
  </div>
</div></body></html>"""


def render(pg, html, png, bg):
    html.write_text(page(bg), encoding="utf-8")
    pg.goto(html.as_uri())
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(png), omit_background=not bg)


def main():
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    png = out / "IBW2026_Sponsors_X.png"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        render(pg, out / "post.html", png, True)
        render(pg, out / "post_transparent.html", out / "IBW2026_Sponsors_X_transparent.png", False)
        b.close()
    Image.open(png).convert("RGB").resize((W, H), Image.LANCZOS).save(out / "IBW2026_Sponsors_X_1600x900.jpg", quality=93)
    print(png)


if __name__ == "__main__":
    main()
