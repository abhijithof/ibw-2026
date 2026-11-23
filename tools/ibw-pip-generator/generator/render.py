"""Speaker -> transparent PIP PNGs (Chromium via Playwright renders the template SVG)."""
import base64
import io
import json
import re
from pathlib import Path

from PIL import Image

import template as T

ROOT = T.ROOT
OUT = ROOT / "out"


def safe(name):
    return re.sub(r'[<>:"/\\|?*]+', "", name).strip() or "Speaker"


def file_title(title):
    """Session title -> readable file name text: "A: B" -> "A - B", "w/ X" -> "with X", "A/B" -> "A - B"."""
    title = re.sub(r"\bw/\s*", "with ", title, flags=re.I)
    return re.sub(r"\s*/\s*", " - ", re.sub(r"\s*:\s*", " - ", title))


def photo_meta(sid):
    p = ROOT / "cutouts" / f"{sid}.json"
    return json.loads(p.read_text()) if p.exists() else None


def photo_box(sp, key, meta, tpl=None):
    """Photo (x, y, w, h) on card `key` (or on `tpl`, e.g. a wall's in-place IIF card) with the speaker's framing."""
    adj = (sp.get("adjust") or {}).get(key) or (sp.get("adjust") or {}).get("all") or {}
    return (tpl or T.templates()[key]).place(meta, adj.get("zoom", 1.0), adj.get("dx", 0.0), adj.get("dy", 0.0))


def photo_data_uri(sp, box, scale):
    """Cut-out as a PNG data URI, Lanczos-downsampled to exactly the pixels `box` covers at `scale`."""
    im = Image.open(ROOT / "cutouts" / f"{sp['id']}.png").convert("RGBA")
    tw, th = max(1, round(box[2] * scale)), max(1, round(box[3] * scale))
    if tw < im.width:  # only ever downsample here; upscaling is done with Real-ESRGAN in photo.py
        im = im.resize((tw, th), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def wall_svg(session, speakers, scale=1, preview=False):
    """Full wall SVG for a session. preview=True links the small _view.png cut-outs instead of embedding."""
    import layouts as L
    lay = L.layout(L.layout_key(session, len(speakers)))
    photos = {}
    for (size, _x, _y, k, t), sp in zip(lay.card_slots(len(speakers), session.get("title") or ""), speakers):
        meta = photo_meta(sp["id"]) if sp.get("photo_ready") else None
        if not meta:
            continue
        if preview:
            photos[sp["id"]] = (f"/cutouts/{sp['id']}_view.png?v={int(meta.get('t', 0))}", meta)
        else:
            box = photo_box(sp, size, meta, t)
            photos[sp["id"]] = (photo_data_uri(sp, (0, 0, box[2] * k, box[3] * k), scale), meta)
    return lay, lay.svg(session, speakers, photos, embed_font=not preview)


def export_svg(sp, key, scale):
    """SVG for export: photo pre-resampled (Lanczos) to exactly the pixels it covers at this scale."""
    t = T.templates()[key]
    meta = photo_meta(sp["id"]) if sp.get("photo_ready") else None
    href = box = None
    if meta:
        box = photo_box(sp, key, meta)
        href = photo_data_uri(sp, box, scale)
    return t.svg(sp, href, box, embed_font=True)


class Renderer:
    """Owns one Chromium; use from a single thread."""

    def __init__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch()
        self._pages = {}

    def _page(self, scale):
        if scale not in self._pages:
            self._pages[scale] = self._browser.new_page(device_scale_factor=scale)
        return self._pages[scale]

    def _shot(self, svg, w, h, scale):
        pg = self._page(scale)
        pg.set_viewport_size({"width": w, "height": h})
        pg.set_content(f"<style>html,body{{margin:0;background:transparent}}svg{{display:block}}</style>{svg}")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_function("() => [...document.images].every(i => i.complete) && document.fonts.status === 'loaded'")
        pg.wait_for_timeout(150)
        return pg.screenshot(omit_background=True, clip={"x": 0, "y": 0, "width": w, "height": h})

    def png(self, sp, key, scale=2):
        t = T.templates()[key]
        return self._shot(export_svg(sp, key, scale), t.w, t.h, scale)

    def export_session(self, session, speakers, index, scale=1):
        """-> [(variant session, path)]: out/Sessions/[<group>/]<NN> - <title>[ - No screen| - With screen].png at the
        wall's native size (IBW 4608x1536, IIF 2304x960) x scale. IIF sessions give both screen variants.
        Agenda imports carry group (e.g. "Infinity D1") + seq; hand-made sessions use their list position."""
        import layouts as L
        folder = OUT / "Sessions"
        if session.get("group"):
            folder = folder / safe(session["group"])
            index = session.get("seq") or index
        folder.mkdir(parents=True, exist_ok=True)
        title = safe(file_title(session.get("title") or "Session"))[:90].rstrip(" .,-")
        # earlier renders of this slot (an old title, design or file name) at this scale go, so no stale duplicates
        tag = "" if scale == 1 else f" @{scale}x"
        for old in folder.glob(f"{index:02d} - *.png"):
            if old.stem.endswith(tag) and (tag or not re.search(r" @\d+x$", old.stem)):
                old.unlink()
        out = []
        for se in L.variants(session):
            lay, svg = wall_svg(se, speakers, scale)
            path = folder / f"{index:02d} - {title}{L.variant_suffix(se)}{'' if scale == 1 else f' @{scale}x'}.png"
            path.write_bytes(self._shot(svg, lay.w, lay.h, scale))
            out.append((se, path))
        return out

    def export(self, sp, sizes, scale=2):
        folder = OUT / safe(sp.get("name") or sp["id"])
        folder.mkdir(parents=True, exist_ok=True)
        files = []
        for key in sizes:
            path = folder / f"{safe(sp.get('name') or sp['id'])} - {T.LABELS[key]}{'' if scale == 2 else f' @{scale}x'}.png"
            path.write_bytes(self.png(sp, key, scale))
            files.append(path)
        return files

    def close(self):
        self._browser.close()
        self._pw.stop()
