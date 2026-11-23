"""Extra image search with a custom query into photos/cand/<dir>/ (smaller min size, no large-size filter).
usage: python scripts/find_more.py <dir> "<query>" [n] [min_side]"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import find_photos as fp

def bing_any(query, n):
    import urllib.parse, urllib.request, re, html
    out, seen = [], set()
    for first in (0, 35):
        q = urllib.parse.urlencode({"q": query, "first": first, "count": 35, "mmasync": 1})
        req = urllib.request.Request("https://www.bing.com/images/async?" + q,
                                     headers={"User-Agent": fp.UA, "Accept-Language": "en-US,en;q=0.9"})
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

def main(dirname, query, n=16, min_side=300):
    d = fp.ROOT / "photos" / "cand" / dirname
    d.mkdir(parents=True, exist_ok=True)
    got = []
    for r in bing_any(query, 70):
        if len(got) >= n:
            break
        try:
            data, im = fp.fetch(r["url"])
        except Exception:
            continue
        if min(im.size) < min_side:
            continue
        ext = (im.format or "jpg").lower().replace("jpeg", "jpg")
        f = d / f"{len(got):02d}.{ext}"
        f.write_bytes(data)
        got.append({**r, "file": f.name, "size": im.size})
    (d / "candidates.json").write_text(json.dumps(got, indent=1))
    print("ok", dirname, len(got))

if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], int(a[3]) if len(a) > 3 else 16, int(a[4]) if len(a) > 4 else 300)
