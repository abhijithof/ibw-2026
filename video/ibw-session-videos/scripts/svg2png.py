import sys, pathlib
from playwright.sync_api import sync_playwright
# usage: svg2png.py out_height in.svg out.png [in.svg out.png ...]
h=int(sys.argv[1]); a=sys.argv[2:]
with sync_playwright() as p:
    b=p.chromium.launch()
    for src,dst in zip(a[::2],a[1::2]):
        svg=pathlib.Path(src).read_text(encoding='utf-8')
        pg=b.new_page()
        pg.set_content(f"<html><body style='margin:0;background:transparent'><div id=w style='display:inline-block;height:{h}px'>{svg}</div></body></html>")
        pg.evaluate(f"""()=>{{const s=document.querySelector('svg');const vb=s.viewBox.baseVal;s.setAttribute('height',{h});s.setAttribute('width',{h}*vb.width/vb.height);s.style.display='block';}}""")
        pg.locator('svg').screenshot(path=dst, omit_background=True); pg.close()
        print(dst)
    b.close()
