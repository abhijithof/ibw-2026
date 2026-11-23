"""Build dist/index.html from src/app.html + src/data.js + fonts/. Usage: python -I tools/build.py"""
import base64, json, pathlib, shutil
root = pathlib.Path(__file__).resolve().parent.parent
fonts = {
    'Jost|100 900|normal': 'jost.woff2', 'Jost|100 900|italic': 'jostitalic.woff2',
    'IBM Plex Mono|400|normal': 'plexmono-400.woff2', 'IBM Plex Mono|600|normal': 'plexmono-600.woff2',
}
b64 = {k: base64.b64encode((root / 'fonts' / f).read_bytes()).decode() for k, f in fonts.items()}
faces = ''.join(f"@font-face{{font-family:'{k.split('|')[0]}';font-weight:{k.split('|')[1]};font-style:{k.split('|')[2]};font-display:swap;src:url(data:font/woff2;base64,{v}) format('woff2');}}" for k, v in b64.items())
html = (root / 'src' / 'app.html').read_text(encoding='utf-8')
html = html.replace('/*FONTFACES*/', faces).replace('/*FONTDATA*/', 'const FONTS = ' + json.dumps(b64) + ';')
# IBW logo: the colour mark and the white wordmark from the brand files, embedded for the header and posters.
uri = lambda f: 'data:image/webp;base64,' + base64.b64encode((root / 'brand' / f).read_bytes()).decode()
logo = {'mark': uri('mark-colour.webp'), 'word': uri('wordmark.webp')}
html = html.replace('/*BRANDDATA*/', 'const LOGO = ' + json.dumps(logo) + ';').replace('__MARK__', logo['mark']).replace('__WORD__', logo['word'])
# Sponsor logos (brand/sponsors/<id>.svg|png, cropped tight and single-colour): drawn tinted to the label ink.
sponsors = {}
for f in sorted((root / 'brand' / 'sponsors').iterdir()):
    mime = 'image/svg+xml' if f.suffix == '.svg' else 'image/png'
    if f.suffix == '.svg':
        import re
        w, h = (float(v) for v in re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', f.read_text(encoding='utf-8')).groups())
    else:
        import struct
        w, h = struct.unpack('>II', f.read_bytes()[16:24])
    sponsors[f.stem] = {'src': f'data:{mime};base64,' + base64.b64encode(f.read_bytes()).decode(), 'ar': round(w / h, 4)}
html = html.replace('/*SPONSORDATA*/', 'const SPONSORS = ' + json.dumps(sponsors) + ';')
html = html.replace('/*DATA*/',(root / 'src' / 'data.js').read_text(encoding='utf-8'))
# Version history: src/history.json is the timeline; src/history/vNN.js are saved copies of data.js. Each copy runs in
# its own scope and hands back its MAPS, so an old version can be opened on today's renderer.
hist = json.loads((root / 'src' / 'history.json').read_text(encoding='utf-8'))
snaps = ''.join(f"HISTORY.snaps[{json.dumps(f.stem)}] = (() => {{\n{f.read_text(encoding='utf-8')}\nreturn {{TYPES, ZONE_KINDS, MAPS}};\n}})();\n"
                for f in sorted((root / 'src' / 'history').glob('v*.js')))
html = html.replace('/*HISTORYDATA*/', 'const HISTORY = {log: ' + json.dumps(hist, ensure_ascii=False) + ', snaps: {}};\n' + snaps)
dist = root / 'dist'; dist.mkdir(exist_ok=True)
(dist / 'index.html').write_text(html, encoding='utf-8')
shutil.copytree(root / 'renders', dist / 'renders', dirs_exist_ok=True)
print('built', len(html) // 1024, 'KB')
