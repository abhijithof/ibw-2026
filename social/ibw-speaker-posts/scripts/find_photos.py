"""Image search (Bing) -> download top candidates for a person -> contact sheet for picking.
usage: python scripts/find_photos.py "Vitalik Buterin" "Ethereum" [n]"""
import sys, re, json, html, hashlib, urllib.request, urllib.parse, io
from pathlib import Path
from PIL import Image, ImageDraw

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
ROOT = Path(__file__).resolve().parent.parent


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def bing(query, n=40):
    out, seen = [], set()
    for first in (0, 35):
        q = urllib.parse.urlencode({"q": query, "first": first, "count": 35, "mmasync": 1,
                                    "qft": "+filterui:imagesize-large"})
        req = urllib.request.Request("https://www.bing.com/images/async?" + q,
                                     headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
        page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        for m in re.finditer(r'\bm="(\{[^"]+)"', page):
            try:
                d = json.loads(html.unescape(m.group(1)))
            except ValueError:
                continue
            if d.get("murl") and d["murl"] not in seen:
                seen.add(d["murl"])
                out.append({"url": d["murl"], "page": d.get("purl", ""), "title": d.get("t", "")})
    return out[:n]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://www.bing.com/"})
    data = urllib.request.urlopen(req, timeout=10).read()
    im = Image.open(io.BytesIO(data))
    im.load()
    return data, im


def main(name, org="", n=12):
    d = ROOT / "photos" / "cand" / slug(name)
    d.mkdir(parents=True, exist_ok=True)
    results = bing(f"{name} {org}".strip(), 70)
    got = []
    for r in results:
        if len(got) >= n:
            break
        try:
            data, im = fetch(r["url"])
        except Exception:
            continue
        if min(im.size) < 500:
            continue
        ext = (im.format or "jpg").lower().replace("jpeg", "jpg")
        f = d / f"{len(got):02d}.{ext}"
        f.write_bytes(data)
        got.append({**r, "file": f.name, "size": im.size})
    (d / "candidates.json").write_text(json.dumps(got, indent=1))
    # contact sheet
    th = 360
    tiles = []
    for i, g in enumerate(got):
        im = Image.open(d / g["file"]).convert("RGB")
        im.thumbnail((th, th))
        t = Image.new("RGB", (th, th + 24), "white")
        t.paste(im, ((th - im.width) // 2, 0))
        ImageDraw.Draw(t).text((6, th + 4), f"#{i}  {g['size'][0]}x{g['size'][1]}", fill="black")
        tiles.append(t)
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * th, max(1, rows) * (th + 24)), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * th, (i // cols) * (th + 24)))
    sheet.save(d / "sheet.jpg", quality=85)
    for i, g in enumerate(got):
        print(i, g["size"], g["url"][:110])
    print("SHEET", d / "sheet.jpg")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "", int(sys.argv[3]) if len(sys.argv) > 3 else 12)
