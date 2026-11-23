import pymupdf, sys
d = pymupdf.open(r'C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai')
ocgs = d.get_ocgs()
def only(name_part):
    on = [x for x, v in ocgs.items() if name_part in v['name']]
    off = [x for x in ocgs if x not in on]
    d.set_layer(-1, on=on, off=off)
p = d[0]
only('Community Partners')
clip = pymupdf.Rect(100*72, 40*72, 166*72, 92*72)
p.get_pixmap(matrix=pymupdf.Matrix(2, 2), clip=clip, alpha=True).save('work/community_layer.png')
only('Background')
p.get_pixmap(matrix=pymupdf.Matrix(1920/12528*1.0, 1920/12528), alpha=False).save('work/bg_1920.png')
print('ok')
