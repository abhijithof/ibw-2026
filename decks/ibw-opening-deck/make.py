"""Full build: marker deck -> PowerPoint render -> measure gradient text -> final deck.
python -X utf8 make.py"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(ROOT, 'work')
py = [sys.executable, '-X', 'utf8']
subprocess.run(py + ['build.py', 'marker'], cwd=ROOT, check=True)
items = json.load(open(os.path.join(W, 'grad_items.json'), encoding='utf8'))
need = sorted({i['slide'] for i in items})
mk = os.path.join(W, 'marker'); os.makedirs(mk, exist_ok=True)
ps = f'''$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open("{os.path.join(ROOT, 'out', '_marker.pptx')}", $true, $false, $false)
foreach($i in @({",".join(map(str, need))})){{ $p.Slides.Item($i).Export("{mk}\m-$i.png","PNG",3840,2160) }}
$p.Close()'''
subprocess.run(['powershell', '-NoProfile', '-Command', ps], check=True)
boxes = {}
from scipy import ndimage
by_slide = {}
for it in items: by_slide.setdefault(it['slide'], []).append(it)
for sl, its in by_slide.items():
    a = np.array(Image.open(os.path.join(mk, f"m-{sl}.png")).convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (r - g > 70) & (b - g > 70) & (r > 110) & (b > 110) & (abs(r - b) < 70)
    m[:320, :] = False                      # header: the IBW gem has magenta facets
    sz = max(i['size'] for i in its)
    # merge letters/words of one line: wide horizontal, small vertical dilation
    grown = ndimage.maximum_filter(m, size=(max(3, int(sz * 0.3)), int(sz * 1.6)))
    lab, n = ndimage.label(grown)
    blobs = []
    for sl_ in ndimage.find_objects(lab):
        sub = m[sl_]
        if sub.sum() < 300 or (sl_[0].stop - sl_[0].start) < sz * 0.6: continue   # thin = frame outline, not text
        ys, xs = np.nonzero(sub)
        blobs.append((sl_[1].start + xs.min(), sl_[0].start + ys.min(), sl_[1].start + xs.max() + 1, sl_[0].start + ys.max() + 1))
    blobs.sort(key=lambda q: (round(q[1] / 120), q[0]))
    assert len(blobs) == len(its), (sl, blobs, [i['key'] for i in its])
    for it, (X0, Y0, X1, Y1) in zip(its, blobs):
        k = 2.0                                                      # 3840 px / 1920 pt
        boxes[it['key']] = [X0 / k, Y0 / k, (X1 - X0) / k, (Y1 - Y0) / k]
        print(sl, it['key'], [round(v, 1) for v in boxes[it['key']]])
json.dump(boxes, open(os.path.join(W, 'grad_boxes.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
subprocess.run(py + ['build.py', 'final'], cwd=ROOT, check=True)
os.remove(os.path.join(ROOT, 'out', '_marker.pptx'))
