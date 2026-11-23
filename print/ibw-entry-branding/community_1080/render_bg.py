# Render only the aurora background (MC0 section) of the master .ai.
import pymupdf
d = pymupdf.open(r'C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai')
p = d[0]; x = p.get_contents()[0]; s = d.xref_stream(x)
i0 = s.index(b'/OC /MC0 BDC'); i1 = s.index(b'EMC', i0) + 3
head = s[:i1]
bal = head.count(b'\nq\n') + head.count(b'\nq ') - head.count(b'\nQ\n') - head.count(b'\nQ ')
print('open q', bal)
d.update_stream(x, head + b'\nQ' * max(bal, 0) + b'\n')
z = 2400 / 12528
p.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False).save('work/aurora_2400.png')
