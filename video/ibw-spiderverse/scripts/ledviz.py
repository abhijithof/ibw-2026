import numpy as np, cv2, sys
d=np.load("../work/tracks/led.npz"); Q0=d["box"]
fs=[int(a) for a in sys.argv[1:]]
tiles=[]
for f in fs:
    H=d["H"][list(d["frames"]).index(f)]
    im=cv2.imread(f"../work/frames/{f:05d}.png")
    q=cv2.perspectiveTransform(Q0.reshape(-1,1,2),H).reshape(-1,2)
    cv2.polylines(im,[np.int32(q)],True,(0,255,0),1,cv2.LINE_AA)
    cv2.putText(im,str(f),(8,24),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,255),2)
    tiles.append(im)
rows=[np.hstack(tiles[i:i+3]) for i in range(0,len(tiles),3)]
cv2.imwrite("../work/ledviz.png",cv2.resize(np.vstack(rows),None,fx=0.66,fy=0.66))
