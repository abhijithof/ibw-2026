# Read-only pre-press audit of .ai files (via their PDF-compatible part + XMP): artboards, live fonts, linked images, image PPI, lone letters.
import sys, os, re, json
import pymupdf as fitz
def xmp_of(path):
    raw = open(path, 'rb').read()
    m = re.search(rb'<x:xmpmeta.*?</x:xmpmeta>', raw, re.S)
    return (m.group(0).decode('utf8', 'ignore') if m else ''), raw
def audit(path):
    r = {'file': os.path.basename(path), 'mb': round(os.path.getsize(path) / 1e6, 1)}
    x, raw = xmp_of(path)
    r['xmp_fonts'] = sorted(set(re.findall(r'stFnt:fontName="([^"]+)"', x)))
    man = x[x.find('<xmpMM:Manifest'):x.find('</xmpMM:Manifest>')]
    # EmbedByReference = placed as a LINK (file must travel with the .ai); ReferenceStream = embedded
    links = [(f, p, os.path.exists(p)) for f, p in re.findall(r'stMfs:linkForm="([^"]+)"\s*>\s*<stMfs:reference\s+stRef:filePath="([^"]+)"', man)]
    r['links'] = sorted(set(links))
    ms = re.search(r'<xmpTPg:MaxPageSize\s+stDim:w="([\d.]+)"\s+stDim:h="([\d.]+)"\s+stDim:unit="(\w+)"', x)
    r['max_page'] = '%s x %s %s' % ms.groups() if ms else '?'
    r['created_with'] = (re.search(r'<xmp:CreatorTool>([^<]+)', x) or [None, ''])[1]
    try: d = fitz.open(path)
    except Exception as e: r['pdf'] = 'cannot open: %s' % e; return r
    if d.page_count == 0: r['pdf'] = 'no PDF-compatible content'; return r
    pages = []
    for i, p in enumerate(d):
        tb = p.trimbox; pg = {'n': i + 1, 'w_in': round(tb.width / 72, 2), 'h_in': round(tb.height / 72, 2), 'bleed_in': round((p.rect.width - tb.width) / 144, 2)}
        pg['fonts'] = sorted(set(f[3] for f in p.get_fonts()))
        imgs = []
        for info in p.get_image_info(xrefs=True):
            bw, bh = (info['bbox'][2] - info['bbox'][0]) / 72, (info['bbox'][3] - info['bbox'][1]) / 72
            if bw < 0.5 or bh < 0.5: continue
            ppi = min(info['width'] / bw, info['height'] / bh)
            imgs.append({'px': '%dx%d' % (info['width'], info['height']), 'in': '%.1fx%.1f' % (bw, bh), 'ppi_doc': round(ppi), 'at': '%.1f,%.1f' % (info['bbox'][0] / 72, info['bbox'][1] / 72)})
        pg['images'] = imgs
        lone = []
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                for s in l['spans']:
                    t = s['text'].strip()
                    if len(t) == 1 and t.isalpha(): lone.append('%r @%.1f,%.1f in, %s %.0fpt' % (t, s['bbox'][0] / 72, s['bbox'][1] / 72, s['font'], s['size']))
        pg['lone_letters'] = lone
        pg['text_sample'] = p.get_text()[:160].replace('\n', ' | ')
        pages.append(pg)
    r['pages'] = pages
    return r
def resolve(f):   # file names from Telegram carry zero-width spaces
    if os.path.exists(f): return f
    d = os.path.dirname(f) or '.'
    for n in os.listdir(d):
        if n.replace('​', '') == os.path.basename(f): return os.path.join(d, n)
    raise FileNotFoundError(f)
out = [audit(resolve(f)) for f in sys.argv[1:]]
json.dump(out, open('C:/Users/USER/print-audit/audit.json', 'w'), indent=1)
for r in out:
    print('=' * 100); print(r['file'], r['mb'], 'MB', '|', r.get('created_with'))
    print('  live fonts:', r['xmp_fonts'] or 'none', '| largest artboard:', r.get('max_page'))
    for l in r['links']: print('  LINK', l)
    if 'pdf' in r: print('  ', r['pdf']); continue
    for pg in r['pages']:
        print('  artboard %d: %.2f x %.2f in (%.2f x %.2f ft) bleed %.2f in' % (pg['n'], pg['w_in'], pg['h_in'], pg['w_in'] / 12, pg['h_in'] / 12, pg['bleed_in']), '| pdf fonts:', pg['fonts'] or 'none')
        for im in pg['images']: print('     img', im)
        for t in pg['lone_letters']: print('     LONE', t)
        print('     text:', pg['text_sample'][:120])
