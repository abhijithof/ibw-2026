import sys
from PIL import Image, ImageDraw
src,out,x0,y0,x1,y1,z=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:8])
im=Image.open(src).convert('RGB').crop((x0,y0,x1,y1))
im=im.resize((im.width*z,im.height*z),Image.LANCZOS)
d=ImageDraw.Draw(im,'RGBA')
for x in range((x0//20+1)*20,x1,20):
    X=(x-x0)*z; d.line([(X,0),(X,im.height)],fill=(255,0,0,70 if x%100 else 160))
    if x%100==0: d.text((X+2,2),str(x),fill=(255,0,0,255))
for y in range((y0//20+1)*20,y1,20):
    Y=(y-y0)*z; d.line([(0,Y),(im.width,Y)],fill=(0,0,255,70 if y%100 else 160))
    if y%100==0: d.text((2,Y+2),str(y),fill=(0,0,255,255))
im.save(out)
