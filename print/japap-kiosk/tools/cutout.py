# LIMO mascot cut-out with BiRefNet HR-matting (from ~/bg_remover.py) -> RGBA PNG trimmed to the subject
import sys; sys.path.insert(0, 'C:/Users/USER')
from PIL import Image
import bg_remover as br
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
sess = {}
def get(n):
    if n not in sess: sess[n] = br.BiRefNetSession(n)
    return sess[n]
raw, alpha, fg = br.cut_out(im, "Best - HR Matting (2K)", get)
out = fg.convert('RGBA'); out.putalpha(alpha)
bb = alpha.point(lambda v: 255 if v > 8 else 0).getbbox(); out = out.crop(bb)
out.save(dst); print(out.size)
