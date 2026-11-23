# Render only the COMMUNITY PARTNERS layer of the master .ai on a transparent background.
# The aurora (MC0 marked-content section) isn't hidden by OCG toggling in MuPDF, so its paint ops are stripped.
import pymupdf, re
d = pymupdf.open(r'C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai')
p = d[0]
x = p.get_contents()[0]
s = d.xref_stream(x)
i0 = s.index(b'/OC /MC0 BDC'); i1 = s.index(b'EMC', i0)
sec = s[i0:i1]
sec = re.sub(rb'BX /Sh\d+ sh EX', b'', sec)
sec = re.sub(rb'/Fm\d+ Do', b'', sec)
d.update_stream(x, s[:i0] + sec + s[i1:])
ocgs = d.get_ocgs()
on = [k for k, v in ocgs.items() if 'Community' in v['name']]
d.set_layer(-1, on=on, off=[k for k in ocgs if k not in on])
clip = pymupdf.Rect(100*72, 40*72, 166*72, 92*72)
p.get_pixmap(matrix=pymupdf.Matrix(2, 2), clip=clip, alpha=True).save('work/community_layer.png')
print('ok')
