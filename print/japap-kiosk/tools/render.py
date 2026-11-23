import sys, pymupdf as fitz
d = fitz.open(sys.argv[1]); p = d[0]; pm = p.get_pixmap(dpi=int(sys.argv[3]) if len(sys.argv) > 3 else 30); pm.save(sys.argv[2]); print(pm.width, pm.height)
