"""Build the FAF walls: assets/layouts/faf/{keynote,two,three,four}[_screen].svg (4608x1536, like IBW).

    python scripts/build_faf_layouts.py [<dir with the Figma exports>]

The user's FAF design is the 1-speaker wall, with and without the side screens ("PIP-Fireside-1 Speaker FAF.svg",
"... FAF WO Screen.svg"), plus the red card frame ("PIP Frame.svg"); the layouts are the IBW ones. So:
- keynote[_screen] are the user's files as they are;
- two / three / four take the FAF keynote's wall art (lines, logos, screens, session box) and swap its sample card for
  the IBW layout's sample cards, recoloured with faf_cards() (the IBW conic diamond fill -> FAF solid red).
work/faf_selftest.png: the keynote rebuilt the same way from the IBW keynote, against the user's file.
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import layouts as L  # noqa: E402

SRC = {"keynote_screen": "PIP-Fireside-1 Speaker FAF.svg", "keynote": "PIP-Fireside-1 Speaker FAF WO Screen.svg",
       "frame": "PIP Frame.svg"}
OUT = L.LAYOUT_DIR / "faf"
REF = re.compile(r'url\(#([^)]+)\)|href="#([^"]+)"')


def blocks(svg):
    """-> (main group start-tag end, [(a, b)] its children, defs string)."""
    g = re.search(r'<g clip-path="url\(#clip0_[^"]*\)">', svg)
    spans, close = L.children(svg, g.end())
    return g.end(), spans, svg[close:]


def card_block(svg, spans):
    """Index range [i, j) of the sample cards: from the first card diamond group up to the logo mask after them."""
    heads = [svg[a:a + 200] for a, b in spans]
    i = next(k for k, h in enumerate(heads) if re.match(r'<g filter="url\(#filter\d+_ii_', h))
    j = next(k for k in range(i, len(heads)) if heads[k].startswith("<mask"))
    return i, j


def def_index(defs):
    """id -> full element text for every top-level element inside <defs>."""
    start = defs.index("<defs>") + len("<defs>")
    spans, _ = L.children(defs, start)
    out = {}
    for a, b in spans:
        m = re.match(r'<\w+[^>]*?\sid="([^"]+)"', defs[a:b])
        if m:
            out[m.group(1)] = defs[a:b]
    return out


def needed_defs(frag, index):
    """Every def the fragment references, following references inside defs (pattern -> image ...)."""
    seen, todo = {}, [frag]
    while todo:
        for m in REF.finditer(todo.pop()):
            i = m.group(1) or m.group(2)
            if i in index and i not in seen:
                seen[i] = index[i]
                todo.append(index[i])
    return seen


def build(base_svg, ibw_svg):
    """FAF wall art from base_svg with ibw_svg's sample cards (recoloured red)."""
    _, bspans, _ = blocks(base_svg)
    bi, bj = card_block(base_svg, bspans)
    _, ispans, idefs = blocks(ibw_svg)
    ii, ij = card_block(ibw_svg, ispans)
    cards = L.faf_cards(ibw_svg[ispans[ii][0]:ispans[ij - 1][1]])
    extra = "".join(needed_defs(cards, def_index(idefs)).values())
    out = base_svg[:bspans[bi][0]] + cards + base_svg[bspans[bj - 1][1]:]
    return out.replace("<defs>", "<defs>" + extra, 1)


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads"
    OUT.mkdir(parents=True, exist_ok=True)
    for key, name in SRC.items():
        shutil.copy2(src / name, OUT / f"{key}.svg")
    for screen in ("", "_screen"):
        base = (OUT / f"keynote{screen}.svg").read_text(encoding="utf-8")
        for n in ("two", "three", "four"):
            ibw = (L.LAYOUT_DIR / f"{n}.svg").read_text(encoding="utf-8")
            (OUT / f"{n}{screen}.svg").write_text(build(base, ibw), encoding="utf-8")
            print("built", f"faf/{n}{screen}.svg")
    selftest()


def selftest():
    """The FAF keynote rebuilt from the IBW keynote's card vs the user's own file (both at 1/4 size)."""
    import render
    from PIL import Image, ImageChops
    base = (OUT / "keynote_screen.svg").read_text(encoding="utf-8")
    rebuilt = build(base, (L.LAYOUT_DIR / "keynote.svg").read_text(encoding="utf-8"))
    r = render.Renderer()
    try:
        ims = [Image.open(__import__("io").BytesIO(r._shot(s, 4608, 1536, 0.25))).convert("RGB") for s in (base, rebuilt)]
    finally:
        r.close()
    d = ImageChops.difference(*ims)
    print("selftest: max diff", max(d.getextrema(), key=lambda e: e[1])[1],
          "px>24:", sum(1 for v in d.convert("L").point(lambda v: 255 if v > 24 else 0).getdata() if v))
    sheet = Image.new("RGB", (ims[0].width, ims[0].height * 3))
    for i, im in enumerate(ims + [d.point(lambda v: min(255, v * 4))]):
        sheet.paste(im, (0, i * ims[0].height))
    sheet.save(ROOT / "work" / "faf_selftest.png")


if __name__ == "__main__":
    main()
