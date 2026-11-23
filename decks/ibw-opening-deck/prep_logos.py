import json,os,base64,pathlib
from PIL import Image
from playwright.sync_api import sync_playwright
R=json.load(open('assets/site_logos/roster.json'))
os.makedirs('assets/png',exist_ok=True)
def trim(im):
    im=im.convert('RGBA'); bb=im.getchannel('A').point(lambda a:255 if a>10 else 0).getbbox(); return im.crop(bb) if bb else im
# better sources for sponsors (prepared for dark bg in ibw-sponsors-post)
SP='C:/Users/USER/ibw-sponsors-post/logos/'
better={'CoinDCX':'platinum_01_CoinDCX.png','CoinSwitch':'platinum_02_CoinSwitch.png','BINGOLD':'platinum_03_BINGOLD.png','Blockmaze':'gold_01_Blockmaze.png','Mudrex':'gold_02_Mudrex.png','Tangem':'silver_01_Tangem.png','Pi42':'silver_02_Pi42.png','Bybit':'silver_03_Bybit.png','Verem':'silver_04_Verem.png','Liminal':'silver_05_Liminal.png','rns.id':'bronze_01_rns.id.png','WazirX':'bronze_02_WazirX.png','Limocoin':'bronze_03_Limocoin.png','Cosmic':'bronze_04_Cosmic.png','Mochatrade':'bronze_05_Mochatrade.png','Fuel':'bronze_06_Fuel.png','BORN.LIVE':'bronze_07_BORN.LIVE.png'}
local={'Binance':'assets/logos/binance.png','A7 International':'assets/logos/a7.png','PwC':'assets/logos/pwc.png'}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page()
    for k,v in R.items():
        for e in v:
            name,src,fn=e[:3]; out='assets/png/'+pathlib.Path(fn).stem+'.png'
            if name in better: im=Image.open(SP+better[name])
            elif name in local: im=Image.open(local[name])
            elif fn.endswith('.svg'):
                svg=pathlib.Path(fn).read_text(encoding='utf8',errors='ignore')
                uri='data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
                pg.set_content(f'<html><body style="margin:0;background:transparent"><img id=i src="{uri}" style="width:1600px;display:block"></body></html>')
                pg.wait_for_function('document.getElementById("i").complete'); pg.locator('#i').screenshot(path=out,omit_background=True); im=Image.open(out)
            else: im=Image.open(fn)
            im=trim(im); im.save(out); e.append(out); e.append(list(im.size))
    b.close()
json.dump(R,open('assets/png/roster.json','w'),indent=1)
# contact sheet
cells=[(k,e) for k,v in R.items() for e in v]
W,H=300,110; cols=8; rows=(len(cells)+cols-1)//cols
S=Image.new('RGBA',(W*cols,H*rows),(10,10,10,255))
for i,(k,e) in enumerate(cells):
    im=Image.open(e[3]); im.thumbnail((W-30,H-30)); S.alpha_composite(im,((i%cols)*W+15,(i//cols)*H+15))
S.convert('RGB').save('work/logo_sheet.jpg'); print(len(cells))
