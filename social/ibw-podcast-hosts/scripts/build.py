"""IBW 2026 Podcast Station hosts — X post (1600x900 @2x).
usage: python scripts/build.py   -> out/IBW2026_Podcast_Hosts_X.png (+ 1600x900 jpg, + _transparent.png without the aurora BG)"""
import base64, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CUT = Path(r"C:/Users/USER/ibw-speaker-posts/cutouts")
FONT = Path(r"C:/Users/USER/ibw-speaker-posts/assets/Jost-VariableFont_wght.ttf")
W, H, R = 1600, 900, 158  # canvas, circle radius
COLS = [230, 610, 990, 1370]
CY = 534
FACE_W = 136  # target face-box width (css px)
FACE_CY = CY - 58  # face-box centre y

HOSTS = [
    dict(slug="keyur", name="Crypto King Keyur", platform="x", handle="@CryptoKingKeyur",
         glow=("#ff8a00", "#e8177d"), zoom=1.0, dx=0, dy=0, despill=15),
    dict(slug="aditya", name="Aditya Singh", sub="Crypto India", platform="x", handle="@cryptoady",
         glow=("#f5e214", "#2bb673"), zoom=1.0, dx=0, dy=0),
    dict(slug="kashif", name="Kashif Raza", sub="Bitinning", platform="x", handle="@simplykashif",
         glow=("#14b5ea", "#7b3fe4"), zoom=1.0, dx=0, dy=0),
    dict(slug="sujal", name="Sujal Jethwani", sub="The Sujal Show", platform="x", handle="@SujalJethwani",
         glow=("#e8177d", "#ff8a00"), zoom=0.94, dx=0, dy=6),
]

ICONS = {
    "youtube": '<svg viewBox="0 0 28 20"><rect width="28" height="20" rx="5" fill="#ff0000"/><path d="M11 5.5v9l8-4.5z" fill="#fff"/></svg>',
    "x": '<svg viewBox="0 0 24 24"><path fill="#fff" d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>',
    "instagram": '<svg viewBox="0 0 24 24"><defs><radialGradient id="ig" cx="30%" cy="107%" r="150%"><stop offset="0" stop-color="#fdf497"/><stop offset=".1" stop-color="#fdf497"/><stop offset=".5" stop-color="#fd5949"/><stop offset=".68" stop-color="#d6249f"/><stop offset="1" stop-color="#285AEB"/></radialGradient></defs><rect width="24" height="24" rx="6.5" fill="url(#ig)"/><rect x="5" y="5" width="14" height="14" rx="4.2" fill="none" stroke="#fff" stroke-width="1.9"/><circle cx="12" cy="12" r="3.3" fill="none" stroke="#fff" stroke-width="1.9"/><circle cx="16.6" cy="7.4" r="1.05" fill="#fff"/></svg>',
}


def uri(p):
    p = Path(p)
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".ttf": "font/ttf"}[p.suffix.lower()]
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def background():
    out = ROOT / "out" / "_bg.jpg"
    bg = Image.open(ROOT / "ref" / "img_p0_51.png").convert("RGB").rotate(90, expand=True)
    h = H * 2
    bg = bg.resize((round(bg.width * h / bg.height), h), Image.LANCZOS)
    x0 = (bg.width - W * 2) // 2
    bg.crop((x0, 0, x0 + W * 2, h)).save(out, quality=95)
    return out


def cutout(h):
    """Cut-out path, optionally processed:
    fade    - bottom fraction of the photo fades to transparent (hides a hard crop edge)
    despill - strip the old background's colour cast from dark (hair) pixels near the matte edge"""
    src = CUT / f"pod-{h['slug']}.png"
    if not (h.get("fade") or h.get("despill")):
        return src
    im = np.asarray(Image.open(src).convert("RGBA")).astype(np.float32)
    rgb, a = im[..., :3], im[..., 3]
    if h.get("despill"):
        solid = Image.fromarray((a > 250).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(h["despill"]))
        edge = (a > 0) & (np.asarray(solid) == 0) & (rgb.mean(-1) < 120)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        cap = b * 1.15 + 12
        r[edge] = np.minimum(r[edge], cap[edge])
        g[edge] = np.minimum(g[edge], cap[edge])
    if h.get("fade"):
        n = int(a.shape[0] * h["fade"])
        a[-n:] *= np.linspace(1, 0, n)[:, None]
    out = ROOT / "out" / f"_{h['slug']}.png"
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGBA").save(out)
    return out


def host_html(h, cx):
    meta = json.loads((CUT / f"pod-{h['slug']}.json").read_text())
    iw, ih = meta["size"]
    fx, fy, fw, fh = meta["face"]
    s = FACE_W / fw * h["zoom"]
    left = cx - (fx + fw / 2) * s + h["dx"]
    top = FACE_CY - (fy + fh / 2) * s + h["dy"]
    # clip: everything above circle centre within the column, plus the lower half of the circle
    clip = f"path('M {cx-R} -200 L {cx+R} -200 L {cx+R} {CY} A {R} {R} 0 0 1 {cx-R} {CY} Z')"
    g1, g2 = h["glow"]
    sub = f'<div class="sub">{h.get("sub", "")}</div>'
    return f"""
  <div class="disc" style="left:{cx-R}px;top:{CY-R}px;--g1:{g1};--g2:{g2}"></div>
  <div class="photo" style="clip-path:{clip}">
    <img src="{uri(cutout(h))}" style="left:{left:.1f}px;top:{top:.1f}px;width:{iw*s:.1f}px;height:{ih*s:.1f}px">
  </div>
  <div class="ring" style="left:{cx-R}px;top:{CY-R}px;--g1:{g1};--g2:{g2}"></div>
  <div class="meta" style="left:{cx-190}px;top:{CY+R+22}px">
    <div class="name">{h['name']}</div>{sub}
    <div class="pill"><span class="ic">{ICONS[h['platform']]}</span>{h['handle']}</div>
  </div>"""


def page(bg=True):
    hosts = "".join(host_html(h, cx) for h, cx in zip(HOSTS, COLS))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Jost; src: url({uri(FONT)}); font-weight: 100 900; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{W}px; height:{H}px; overflow:hidden; background:{"#050505" if bg else "transparent"}; font-family:Jost, sans-serif; }}
.stage {{ position:relative; width:{W}px; height:{H}px; {f"background:url({uri(background())}) center/cover;" if bg else ""} }}
.vignette {{ position:absolute; inset:0; background:radial-gradient(ellipse 62% 70% at 50% 55%, rgba(0,0,0,.55), rgba(0,0,0,0) 75%); }}
.logo {{ position:absolute; left:50%; top:40px; width:250px; transform:translateX(-50%); }}
.headline {{ position:absolute; left:50%; top:148px; width:430px; transform:translateX(-50%); }}
.disc {{ position:absolute; width:{2*R}px; height:{2*R}px; border-radius:50%;
  background: radial-gradient(circle at 50% 30%, color-mix(in srgb, var(--g1) 55%, #111) 0%, color-mix(in srgb, var(--g2) 35%, #0a0a0a) 55%, #0b0b0b 100%); }}
.ring {{ position:absolute; width:{2*R}px; height:{2*R}px; border-radius:50%; padding:4px;
  background: conic-gradient(from 200deg, var(--g1), var(--g2), rgba(255,255,255,.0) 55%, var(--g1));
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;
  clip-path: inset(50% -10px -10px -10px); }}
.photo {{ position:absolute; inset:0; }}
.photo img {{ position:absolute; }}
.meta {{ position:absolute; width:380px; text-align:center; color:#fff; }}
.name {{ font-weight:600; font-size:35px; line-height:1.05; letter-spacing:-.2px; }}
.sub {{ height:24px; line-height:24px; font-weight:400; font-size:19px; opacity:.72; margin-top:4px; }}
.pill {{ display:inline-flex; align-items:center; gap:9px; margin-top:12px; padding:7px 16px 8px 12px; border-radius:999px;
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.22); font-size:19px; font-weight:500; backdrop-filter:blur(6px); }}
.ic svg {{ display:block; width:22px; height:22px; }}
.ic {{ display:inline-flex; }}
</style></head><body><div class="stage">
  {'<div class="vignette"></div>' if bg else ""}
  <img class="logo" src="{uri(ROOT / 'ref' / 'el_ibw_logo.png')}">
  <img class="headline" src="{uri(ROOT / 'ref' / 'el_headline.png')}">
  {hosts}
</div></body></html>"""


def render(pg, html, png, bg):
    html.write_text(page(bg), encoding="utf-8")
    pg.goto(html.as_uri())
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(png), omit_background=not bg)


def main():
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    png = out / "IBW2026_Podcast_Hosts_X.png"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        render(pg, out / "post.html", png, True)
        render(pg, out / "post_transparent.html", out / "IBW2026_Podcast_Hosts_X_transparent.png", False)
        b.close()
    Image.open(png).convert("RGB").resize((W, H), Image.LANCZOS).save(out / "IBW2026_Podcast_Hosts_X_1600x900.jpg", quality=93)
    print(png)


if __name__ == "__main__":
    main()
