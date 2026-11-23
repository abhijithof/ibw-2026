"""Bake everything Google Slides can't import (gradient text, gradient outlines,
transparent gradient overlays, rounded picture masks) into PNGs.

Google Slides imports a gradient text fill as its first stop (all blue) and
drops gradient lines, so these become images placed exactly where PowerPoint
draws them (positions measured from a PowerPoint render, see make.py)."""
import os, base64, hashlib
from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(ROOT, 'assets', 'baked'); os.makedirs(CACHE, exist_ok=True)
S = 4                                    # px per pt in baked images

_pw = _browser = _page = None
def _pg():
    global _pw, _browser, _page
    if _page is None:
        from playwright.sync_api import sync_playwright
        _pw = sync_playwright().start(); _browser = _pw.chromium.launch(); _page = _browser.new_page()
    return _page

def close():
    if _browser: _browser.close(); _pw.stop()

def _name(*parts, ext='png'):
    return os.path.join(CACHE, hashlib.md5(repr(parts).encode()).hexdigest()[:12] + '.' + ext)

def _trim(path):
    im = Image.open(path).convert('RGBA')
    bb = im.getchannel('A').point(lambda a: 255 if a > 6 else 0).getbbox()
    im.crop(bb).save(path)

def grad_text(t, size_pt, colors, weight=600):
    """Tight-cropped PNG of t in Jost with a left-to-right gradient fill."""
    out = _name('t', t, size_pt, tuple(colors), weight)
    if os.path.exists(out): return out
    stops = ', '.join('#' + c for c in colors)
    pg = _pg()
    pg.set_content(f'''<html><body style="margin:0;background:transparent">
      <span id=t style="display:inline-block;font-family:'Jost';font-weight:{weight};
        font-size:{size_pt * S}px;line-height:1.6;white-space:nowrap;padding:0 2px;
        background:linear-gradient(90deg,{stops});-webkit-background-clip:text;background-clip:text;
        color:transparent">{t}</span></body></html>''')
    pg.evaluate('document.fonts.ready')
    pg.locator('#t').screenshot(path=out, omit_background=True)
    _trim(out)
    return out

def grad_frame(w, h, radius, lw, colors):
    """Rounded-rect outline, gradient stroke centred on the edge (like PowerPoint).
    Returns (png, pad_pt): place at (x-pad, y-pad, w+2pad, h+2pad)."""
    out = _name('f', w, h, radius, lw, tuple(colors))
    pad = lw / 2 + 1
    if not os.path.exists(out):
        stops = ''.join(f'<stop offset="{i / (len(colors) - 1)}" stop-color="#{c}"/>' for i, c in enumerate(colors))
        W, H = (w + 2 * pad) * S, (h + 2 * pad) * S
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {w + 2 * pad} {h + 2 * pad}">'
               f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient></defs>'
               f'<rect x="{pad}" y="{pad}" width="{w}" height="{h}" rx="{radius}" ry="{radius}" fill="none" '
               f'stroke="url(#g)" stroke-width="{lw}"/></svg>')
        pg = _pg()
        uri = 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()
        pg.set_viewport_size({'width': int(W) + 10, 'height': int(H) + 10})
        pg.set_content(f'<html><body style="margin:0;background:transparent"><img id=i src="{uri}" style="display:block"></body></html>')
        pg.wait_for_function('document.getElementById("i").complete')
        pg.locator('#i').screenshot(path=out, omit_background=True)
    return out, pad

def photo(src, w, h, radius=0, shade=None, fade_top=None, bias=0.3, k=2):
    """Cover-crop src to w x h pt (k px/pt), optional black shade
    (alphas at top/middle/bottom, 0-1), optional top fade to transparent
    (fraction of height), rounded corners baked into alpha."""
    out = _name('p', src, w, h, radius, shade, fade_top, bias, k)
    if os.path.exists(out): return out
    W, H = int(w * k), int(h * k)
    im = Image.open(src).convert('RGB')
    sc = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    ox = (im.width - W) // 2; oy = int((im.height - H) * bias)
    im = im.crop((ox, oy, ox + W, oy + H))
    a = np.array(im).astype(np.float32)
    if shade:
        t = np.linspace(0, 1, H)[:, None]
        top, mid, bot = shade
        al = np.where(t < .5, top + (mid - top) * t / .5, mid + (bot - mid) * (t - .5) / .5)
        a = a * (1 - al[..., None])
    alpha = np.full((H, W), 255.0)
    if fade_top:
        t = np.clip(np.linspace(0, 1, H) / fade_top, 0, 1)
        alpha *= (t * t * (3 - 2 * t))[:, None]
    img = Image.fromarray(np.dstack([a.clip(0, 255), alpha]).astype(np.uint8), 'RGBA')
    if radius:
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius=radius * k, fill=255)
        img.putalpha(Image.fromarray((np.array(img.getchannel('A')) * (np.array(m) / 255)).astype(np.uint8)))
    img.save(out, optimize=True)
    return out
