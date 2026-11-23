import sys,asyncio,base64,pathlib
from playwright.sync_api import sync_playwright
# usage: python tools_render_svg.py out.png width in.svg [bg]
pairs=[]
args=sys.argv[1:]
with sync_playwright() as p:
    b=p.chromium.launch()
    for i in range(0,len(args),3):
        out,w,src=args[i],int(args[i+1]),args[i+2]
        svg=pathlib.Path(src).read_text(encoding='utf8')
        uri='data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
        pg=b.new_page(device_scale_factor=1)
        pg.set_content(f'<html><body style="margin:0;background:transparent"><img id=i src="{uri}" style="width:{w}px;display:block"></body></html>')
        pg.wait_for_function('document.getElementById("i").complete')
        pg.locator('#i').screenshot(path=out,omit_background=True)
        print(out)
    b.close()
