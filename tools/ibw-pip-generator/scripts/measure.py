import re, base64, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    for size in ["small", "medium", "large"]:
        s = Path(f"assets/{size}.svg").read_text(encoding="utf-8")
        m = re.search(r'xlink:href="data:image/png;base64,([^"]+)"', s)
        Path(f"work/sample_{size}.png").write_bytes(base64.b64decode(m.group(1)))
        pg.set_content(f"<body style='margin:0'>{s}</body>")
        info = pg.evaluate("""() => {
          const svg=document.querySelector('svg');
          const top=[...svg.children].filter(e=>e.tagName==='path'||e.tagName==='foreignObject');
          return {w:svg.getAttribute('width'),h:svg.getAttribute('height'),
            top: top.map(e=>{const bb=e.getBBox?e.getBBox():null;return {tag:e.tagName,fill:e.getAttribute('fill'),bb:bb&&[bb.x,bb.y,bb.width,bb.height].map(v=>+v.toFixed(2))}}),
            rect: (()=>{const r=svg.querySelector('rect');return [r.getAttribute('x'),r.getAttribute('y'),r.getAttribute('width'),r.getAttribute('height')]})(),
            use: svg.querySelector('pattern use').getAttribute('transform'),
            mask: svg.querySelector('mask path').getAttribute('d')}
        }""")
        res[size] = info
    b.close()
print(json.dumps(res, indent=1))
