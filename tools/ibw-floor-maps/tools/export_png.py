"""Headless PNG export, same path as the Export dialog. Usage: python -I tools/export_png.py <map-id> <turn> <W> <out.png> [style]"""
import base64, pathlib, sys
from playwright.sync_api import sync_playwright
mid, turn, want_w, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
style = sys.argv[5] if len(sys.argv) > 5 else 'navigate'
url = (pathlib.Path(__file__).resolve().parent.parent / 'dist' / 'index.html').as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge'); pg = b.new_page(); pg.goto(url); pg.wait_for_timeout(1500)
    r = pg.evaluate("""async ([mid, turn, wantW, style]) => {
      const D = window.ibwDebug, idx = D.maps.findIndex(m => m.id === mid);
      // Start from the dialog's own options for this map + turn, then force the work-file settings.
      document.querySelector('#ex-map').innerHTML = D.maps.map((m, i) => `<option value="${i}">${i}</option>`).join('');
      document.querySelector('#ex-map').value = String(idx); document.querySelector('#ex-turn').value = String(turn);
      document.querySelector('#ex-layout').value = 'map'; document.querySelector('#ex-style').value = style;
      document.querySelector('#ex-print').checked = true; document.querySelector('#ex-transparent').checked = true; document.querySelector('#ex-scalebar').checked = false;
      const o = D.exportOpts();
      for (const s of [...document.querySelectorAll('#ex-scale option')].map(x => +x.value)) {
        o.scale = s; const {W, H, svg} = D.buildExportSVG(o);
        if (W === wantW) { await document.fonts.ready; const img = new Image(); img.src = URL.createObjectURL(new Blob([svg], {type: 'image/svg+xml'})); await img.decode();
          const c = document.createElement('canvas'); c.width = W; c.height = H; c.getContext('2d').drawImage(img, 0, 0, W, H);
          const blob = await new Promise(r => c.toBlob(r, 'image/png'));
          const buf = new Uint8Array(await blob.arrayBuffer()); let bin = ''; for (let i = 0; i < buf.length; i += 32768) bin += String.fromCharCode(...buf.subarray(i, i + 32768));
          return {W, H, scale: s, b64: btoa(bin)}; } }
      return {err: 'no scale gives width ' + wantW};
    }""", [mid, turn, want_w, style])
    b.close()
if 'err' in r: sys.exit(r['err'])
pathlib.Path(out).write_bytes(base64.b64decode(r['b64'])); print('saved', out, r['W'], 'x', r['H'], 'scale', r['scale'])
