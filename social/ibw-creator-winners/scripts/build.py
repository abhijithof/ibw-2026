"""IBW 2026 Creator Program winners - X post (1600x900 @2x), podium layout (2 - 1 - 3).
Same look as ibw-podcast-hosts (aurora BG, IBW logo); cut-outs from ibw-speaker-posts/cutouts/cw-*.png
usage: python scripts/build.py  -> out/IBW2026_Creator_Winners_X.png (+ 1600x900 jpg, + 1080x1350 portrait)"""
import base64, json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
POD = Path(r"C:/Users/USER/ibw-podcast-hosts")
CUT = Path(r"C:/Users/USER/ibw-speaker-posts/cutouts")
JOST = Path(r"C:/Users/USER/ibw-speaker-posts/assets/Jost-VariableFont_wght.ttf")
MONT = Path(r"C:/Windows/Fonts/Montserrat-ExtraBold.ttf")

# rank, slug, name, handle, x-centre, radius, metal colours
WINNERS = [
    dict(rank=2, slug="bunt", name="BUNT", handle="@BUNT10", zoom=1.0, dx=0, dy=0),
    dict(rank=1, slug="jasneet", name="Jasneet Singh Saini", handle="@jasneet2003", zoom=1.0, dx=0, dy=0),
    dict(rank=3, slug="jigyasa", name="Jigyasa", handle="@jigyasa_0203", zoom=0.86, dx=0, dy=14),
]
METAL = {
    1: ("#ffe27a", "#f2a51a", "#7a4b00", "1ST"),
    2: ("#f4f6fa", "#9aa5b8", "#3b4250", "2ND"),
    3: ("#ffb27a", "#c0662c", "#4d2208", "3RD"),
}
X_ICON = '<svg viewBox="0 0 24 24"><path fill="#fff" d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>'

LAYOUTS = {
    # name: canvas, per-rank (cx, cy, R), logo/headline geometry
    "landscape": dict(W=1600, H=900, slots={1: (800, 520, 172), 2: (400, 556, 142), 3: (1200, 556, 142)},
                      logo=(40, 230), head_top=138, head_size=52),
    "portrait": dict(W=1080, H=1350, slots={1: (540, 545, 172), 2: (262, 1040, 135), 3: (818, 1040, 135)},
                     logo=(46, 250), head_top=152, head_size=58),
}


def uri(p):
    p = Path(p)
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".ttf": "font/ttf"}[p.suffix.lower()]
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def background(W, H, name):
    out = ROOT / "out" / f"_bg_{name}.jpg"
    bg = Image.open(POD / "ref" / "img_p0_51.png").convert("RGB")
    if W > H:
        bg = bg.rotate(90, expand=True)
    k = max(W * 2 / bg.width, H * 2 / bg.height)
    bg = bg.resize((round(bg.width * k), round(bg.height * k)), Image.LANCZOS)
    x0, y0 = (bg.width - W * 2) // 2, (bg.height - H * 2) // 2
    bg.crop((x0, y0, x0 + W * 2, y0 + H * 2)).save(out, quality=95)
    return out


def winner_html(w, cx, cy, R):
    meta = json.loads((CUT / f"cw-{w['slug']}.json").read_text())
    iw, ih = meta["size"]
    fx, fy, fw, fh = meta["face"]
    s = R * 0.86 / fw * w["zoom"]
    left = cx - (fx + fw / 2) * s + w["dx"]
    top = (cy - R * 0.37) - (fy + fh / 2) * s + w["dy"]
    clip = f"path('M {cx-R} -400 L {cx+R} -400 L {cx+R} {cy} A {R} {R} 0 0 1 {cx-R} {cy} Z')"
    hi, mid, dark, label = METAL[w["rank"]]
    big = w["rank"] == 1
    return f"""
  <div class="disc" style="left:{cx-R}px;top:{cy-R}px;width:{2*R}px;height:{2*R}px;--hi:{hi};--mid:{mid}"></div>
  <div class="photo" style="clip-path:{clip}">
    <img src="{uri(CUT / f"cw-{w['slug']}.png")}" style="left:{left:.1f}px;top:{top:.1f}px;width:{iw*s:.1f}px;height:{ih*s:.1f}px">
  </div>
  <div class="ring" style="left:{cx-R}px;top:{cy-R}px;width:{2*R}px;height:{2*R}px;--hi:{hi};--mid:{mid}"></div>
  <div class="medal {'big' if big else ''}" style="left:{cx}px;top:{cy+R}px;--hi:{hi};--mid:{mid};--dark:{dark}">{label}</div>
  <div class="meta {'big' if big else ''}" style="left:{cx-220}px;top:{cy+R+(40 if big else 34)}px">
    <div class="name">{w['name']}</div>
    <div class="pill"><span class="ic">{X_ICON}</span>{w['handle']}</div>
  </div>"""


def page(L, name):
    W, H = L["W"], L["H"]
    ppl = "".join(winner_html(w, *L["slots"][w["rank"]]) for w in WINNERS)
    ltop, lw = L["logo"]
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Jost; src: url({uri(JOST)}); font-weight: 100 900; }}
@font-face {{ font-family: Mont; src: url({uri(MONT)}); font-weight: 800; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{W}px; height:{H}px; overflow:hidden; background:#050505; font-family:Jost, sans-serif; }}
.stage {{ position:relative; width:{W}px; height:{H}px; background:url({uri(background(W, H, name))}) center/cover; }}
.vignette {{ position:absolute; inset:0; background:radial-gradient(ellipse 62% 70% at 50% 55%, rgba(0,0,0,.6), rgba(0,0,0,0) 75%); }}
.logo {{ position:absolute; left:50%; top:{ltop}px; width:{lw}px; transform:translateX(-50%); }}
.head {{ position:absolute; left:0; right:0; top:{L['head_top']}px; text-align:center; color:#fff; font-family:Mont; font-weight:800;
  font-size:{L['head_size']}px; line-height:.98; letter-spacing:.5px; text-transform:uppercase; }}
.head .gold {{ background:linear-gradient(180deg,#fff3b8 0%,#ffd34d 45%,#f0a31a 100%); -webkit-background-clip:text; background-clip:text; color:transparent; }}
.disc {{ position:absolute; border-radius:50%;
  background: radial-gradient(circle at 50% 28%, color-mix(in srgb, var(--mid) 50%, #121212) 0%, color-mix(in srgb, var(--mid) 22%, #0a0a0a) 58%, #0b0b0b 100%); }}
.ring {{ position:absolute; border-radius:50%; padding:4px;
  background: conic-gradient(from 200deg, var(--hi), var(--mid), rgba(255,255,255,0) 55%, var(--hi));
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;
  clip-path: inset(50% -10px -10px -10px); }}
.photo {{ position:absolute; inset:0; }}
.photo img {{ position:absolute; }}
.medal {{ position:absolute; transform:translate(-50%,-50%); padding:7px 20px 6px; border-radius:999px;
  font-family:Mont; font-weight:800; font-size:21px; letter-spacing:1.5px; color:var(--dark);
  background:linear-gradient(180deg, var(--hi), var(--mid)); box-shadow:0 0 0 3px rgba(0,0,0,.55), 0 6px 22px rgba(0,0,0,.5); }}
.medal.big {{ font-size:25px; padding:8px 26px 7px; }}
.meta {{ position:absolute; width:440px; text-align:center; color:#fff; }}
.name {{ font-weight:600; font-size:33px; line-height:1.05; letter-spacing:-.2px; }}
.meta.big .name {{ font-size:38px; }}
.pill {{ display:inline-flex; align-items:center; gap:9px; margin-top:12px; padding:7px 16px 8px 12px; border-radius:999px;
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.22); font-size:19px; font-weight:500; }}
.ic svg {{ display:block; width:20px; height:20px; }}
.ic {{ display:inline-flex; }}
</style></head><body><div class="stage">
  <div class="vignette"></div>
  <img class="logo" src="{uri(POD / 'ref' / 'el_ibw_logo.png')}">
  <div class="head">Creator Program<br><span class="gold">Winners</span></div>
  {ppl}
</div></body></html>"""


def main():
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, L in LAYOUTS.items():
            pg = b.new_page(viewport={"width": L["W"], "height": L["H"]}, device_scale_factor=2)
            html = out / f"post_{name}.html"
            html.write_text(page(L, name), encoding="utf-8")
            pg.goto(html.as_uri())
            pg.wait_for_timeout(400)
            png = out / f"IBW2026_Creator_Winners_{name}.png"
            pg.screenshot(path=str(png))
            Image.open(png).convert("RGB").resize((L["W"], L["H"]), Image.LANCZOS).save(
                out / f"IBW2026_Creator_Winners_{name}_{L['W']}x{L['H']}.jpg", quality=93)
            print(png)
        b.close()


if __name__ == "__main__":
    main()
