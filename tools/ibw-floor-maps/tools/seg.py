import sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
src=sys.argv[1]; out=sys.argv[2]
img=Image.open(src).convert('RGB')
im=np.array(img).astype(int)
R,G,B=im[...,0],im[...,1],im[...,2]
def near(c,t): return (abs(R-c[0])<=t)&(abs(G-c[1])<=t)&(abs(B-c[2])<=t)
classes={
 'purple':near((118,8,240),45)|near((180,0,240),30),
 'cyan':near((0,245,245),30),
 'green':near((165,210,95),30),
 'magenta':near((245,0,245),30),
 'tan':near((245,215,125),28)|near((248,228,160),14),
 'mint':near((150,245,180),25),
 'flag':near((0,245,0),40),
}
res=[]
dbg=img.copy(); d=ImageDraw.Draw(dbg)
pal={'purple':'#7000f0','cyan':'#00a0a0','green':'#408000','magenta':'#f000f0','tan':'#b08000','mint':'#008040','flag':'#00c000'}
for name,m in classes.items():
    m=ndimage.binary_closing(m,iterations=2)
    lab,n=ndimage.label(m)
    for i,sl in enumerate(ndimage.find_objects(lab)):
        y0,y1=sl[0].start,sl[0].stop; x0,x1=sl[1].start,sl[1].stop
        area=(lab[sl]==i+1).sum()
        if area<20: continue
        fill=area/((x1-x0)*(y1-y0))
        res.append(dict(c=name,x=x0,y=y0,w=x1-x0,h=y1-y0,fill=round(fill,2)))
        d.rectangle([x0,y0,x1,y1],outline=pal[name],width=1)
        d.text((x0,y0-9),f'{len(res)-1}',fill='red')
json.dump(res,open(out,'w'))
for k,r in enumerate(res): print(k,r)
dbg.save(out.replace('.json','_dbg.png'))
