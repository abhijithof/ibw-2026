# Cut each community logo out of the transparent layer render (rows below the headline), in reading order.
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
im = Image.open('work/community_layer.png'); a = np.array(im)[:, :, 3]
Y0 = 1350                                   # below the COMMUNITY PARTNERS headline (2x render px)
m = a[Y0:] > 8
m[:, :200] = False                           # left-edge tick marks from the sponsor dividers
lab, n = ndi.label(ndi.binary_dilation(m, iterations=45))
boxes = []
for sl in ndi.find_objects(lab):
    y, x = sl; sub = m[sl]
    if sub.sum() < 3000: continue
    ys, xs = np.nonzero(sub)
    boxes.append(tuple(int(v) for v in (y.start + ys.min() + Y0, x.start + xs.min(), y.start + ys.max() + Y0 + 1, x.start + xs.max() + 1)))
boxes.sort(key=lambda b: ((b[0] + b[2]) / 2) // 700 * 100000 + b[1])
import os, json; os.makedirs('work/logos', exist_ok=True)
for i, (t, l, b, r) in enumerate(boxes):
    im.crop((l, t, r, b)).save(f'work/logos/{i:02d}.png')
json.dump(boxes, open('work/boxes.json', 'w'))
print(len(boxes)); [print(i, b, b[3]-b[1], b[2]-b[0]) for i, b in enumerate(boxes)]

# --- regroup: cluster rows by centre-y, then merge pieces of one logo split by a wide gap (HyprEarn, BlocSoc IITR)
bx = sorted(boxes, key=lambda b: (b[0] + b[2]) / 2)
rows, cur = [], [bx[0]]
for b in bx[1:]:
    if (b[0] + b[2]) / 2 - (cur[-1][0] + cur[-1][2]) / 2 > 300: rows.append(cur); cur = [b]
    else: cur.append(b)
rows.append(cur)
final = []
for r in rows:
    r.sort(key=lambda b: b[1]); out = [list(r[0])]
    for b in r[1:]:
        if b[1] - out[-1][3] < 150: o = out[-1]; out[-1] = [min(o[0], b[0]), o[1], max(o[2], b[2]), max(o[3], b[3])]
        else: out.append(list(b))
    final.append(out)
import shutil; shutil.rmtree('work/logos'); os.makedirs('work/logos')
k = 0
for ri, r in enumerate(final):
    for b in r:
        t, l, bt, rt = b; im.crop((l, t, rt, bt)).save(f'work/logos/{k:02d}.png'); k += 1
json.dump(final, open('work/rows.json', 'w'))
print('rows', [len(r) for r in final], 'total', k)
