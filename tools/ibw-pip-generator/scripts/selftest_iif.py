"""IIF walls with the Figma sample text vs the Figma file itself: the live text should land on the outlines.

    python scripts/selftest_iif.py [out dir]

Prints the mean pixel difference over the text areas per layout and writes side-by-side crops (Figma above,
generator below) to the out dir (default work/selftest_iif)."""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import layouts as L  # noqa: E402
import template as T  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "selftest_iif"
OUT.mkdir(parents=True, exist_ok=True)
KEYS = [f"iif/{b}{s}" for b in ("one", "two", "three", "four") for s in ("", "_screen")]
SAMPLE = {"id": "sample", "name": "Speaker Name", "designation": "Designation", "company": "Monad Labs"}


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2304, "height": 960})

        def shot(svg):
            pg.set_content(f"<style>@font-face{{font-family:'{T.FONT_FAMILY}';src:url(data:font/ttf;base64,"
                           f"{__import__('base64').b64encode(T.FONT_FILE.read_bytes()).decode()})}}html,body{{margin:0;background:#000}}"
                           f"svg{{display:block}}</style>{svg}")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            return np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert("L")).astype(int)

        for key in KEYS:
            lay = L.layout(key)
            n = len(lay.slots)
            ref = shot((L.LAYOUT_DIR / f"{key}.svg").read_text(encoding="utf-8"))
            ours = shot(lay.svg({"title": L.SAMPLE_TITLE}, [SAMPLE] * n, {}))
            diffs = []
            regions = [tuple(int(v) for v in lay.session_layout(L.SAMPLE_TITLE)[2])]
            for _, _, _, _, t in lay.card_slots(n):
                regions.append((int(t.fit["name"]["x"]) - 4, int(t.oy), int(t.x + t.max_w), int(t.oy + t.h)))
            for x1, y1, x2, y2 in regions:
                diffs.append(np.abs(ref[y1:y2, x1:x2] - ours[y1:y2, x1:x2]).mean())
            print(f"{key:18} title {diffs[0]:5.2f}  cards " + " ".join(f"{d:5.2f}" for d in diffs[1:]), flush=True)
            Image.fromarray(np.vstack([ref, ours]).astype(np.uint8)).resize((1152, 960)).save(OUT / f"{key.replace('/', '_')}.png")
        b.close()


if __name__ == "__main__":
    main()
