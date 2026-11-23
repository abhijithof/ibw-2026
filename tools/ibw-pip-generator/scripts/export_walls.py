"""Render every session wall and package it for hand-off.

    python scripts/export_walls.py [<package dir>] [--only <text>]

Writes out/Sessions/<group>/NN - <title> - No screen.png / - With screen.png (IBW and FAF 4608x1536, IIF 2304x960,
transparent), copies them into the package dir as Day N/<Stage>/..., FAF sessions under "FAF (Future Asset Forum)/" and
title-only walls under "No speakers (title only)/" (default ~/Downloads/IBW2026_PIP_Sessions; old PNGs there and in
out/Sessions are replaced, so no stale duplicates survive) and rebuilds _Overview.jpg.
--only renders just the sessions whose title contains <text> (no copy, no overview) for a quick look.
"""
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import render  # noqa: E402
import server as S  # noqa: E402
import template as T  # noqa: E402

THUMB = (768, 256)


def main():
    args = sys.argv[1:]
    only = args[args.index("--only") + 1].lower() if "--only" in args else None
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--only")]
    pkg = Path(pos[0]) if pos else Path.home() / "Downloads" / "IBW2026_PIP_Sessions"
    by_id = {s["id"]: s for s in S.load()}
    hold = S.hold_events()
    held = [s for s in S.load_sessions() if s.get("event") in hold]
    sessions = [s for s in S.load_sessions() if s.get("event") not in hold
                and (not only or only in (s.get("title") or "").lower())]
    if not only:  # a full run renders every session afresh: renders of removed or renamed sessions go too
        for old in (render.OUT / "Sessions").rglob("*.png"):
            old.unlink()
    r = render.Renderer()
    files = []
    try:
        for i, se in enumerate(sessions, 1):
            for v, f in r.export_session(se, S.session_speakers(se, by_id), i):
                files.append((v, f))
                print(f"{i}/{len(sessions)} {f.relative_to(render.OUT)}", flush=True)
    finally:
        r.close()
    if only:
        return
    for old in pkg.rglob("*.png"):
        old.unlink()
    for d in sorted((d for d in pkg.rglob("*") if d.is_dir()), key=lambda d: -len(d.parts)):
        if not any(d.iterdir()):
            d.rmdir()
    packaged = []
    for se, f in files:
        dst = pkg / package_folder(se) / f.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
        packaged.append((se, dst))
    # overview order: the Day folders, then FAF, then the title-only walls
    packaged.sort(key=lambda p: {FAF: 1, NO_SPEAKERS: 2}.get((package_folder(p[0]).parts or ("",))[0], 0))
    overview(packaged, pkg / "_Overview.jpg")
    report(packaged, held, by_id, pkg)
    print(f"packaged {len(files)} walls ({len(sessions)} sessions) in {pkg}; held back (design pending): {len(held)}")


NO_SPEAKERS = "No speakers (title only)"
FAF = "FAF (Future Asset Forum)"


def package_folder(se):
    """Hand-off folder of a session: "Day 1/Infinity Stage" from its stage "Infinity Stage, Day 1"; sessions
    without a day go in their group folder (or the package root). FAF sessions go under FAF, walls without speakers
    (breaks, registration, TBA keynotes) under NO_SPEAKERS, each in the same Day/Stage folders."""
    stage, sep, day = (se.get("stage") or "").rpartition(", Day ")
    if sep and day.strip():
        folder = Path(f"Day {day.strip()}") / render.safe(stage.strip())
    else:
        folder = Path(render.safe(se["group"])) if se.get("group") else Path()
    if not se.get("speakers"):
        return NO_SPEAKERS / folder
    return FAF / folder if se.get("event") == "FAF" else folder


def report(files, held, by_id, pkg):
    """PIP_Sessions_Review.csv (every session, exported or held) and Photos_Needed.csv (exported walls only)."""
    import csv
    import layouts as L
    rows, need = [], {}
    for se, f in [(se, f) for se, f in files] + [(se, None) for se in held]:
        people = S.session_speakers(se, by_id)
        n = len(people)
        missing = [p["name"] for p in people if not p.get("photo_ready")]
        label = L.session_label(se, n)
        rows.append({"File": f.relative_to(pkg).as_posix() if f else f"HELD: {se.get('event')} design pending",
                     "Stage": se.get("stage", ""), "Time": se.get("time", ""), "Format": se.get("format", ""),
                     "Session name": se.get("title", ""), "Layout": label,
                     "PIPs (in order)": "; ".join(" | ".join(x for x in (p["name"], p.get("designation"), p.get("company")) if x) for p in people),
                     "Missing photos": "; ".join(missing), "Check": "; ".join(se.get("flags") or [])})
        if f:
            for p in people:
                where = f"{se.get('group', '')} #{se.get('seq', '')}"
                if not p.get("photo_ready") and where not in need.get(p["id"], (p, []))[1]:  # once per session, not per wall
                    need.setdefault(p["id"], (p, []))[1].append(where)
    with open(pkg / "PIP_Sessions_Review.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(pkg / "Photos_Needed.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["Name", "Designation", "Company", "Sessions"])
        for p, where in need.values():
            w.writerow([p["name"], p.get("designation", ""), p.get("company", ""), "; ".join(where)])


def overview(files, path):
    """Two thumbnails per row on black, a header per stage/day, the file name under each wall."""
    font = ImageFont.truetype(str(T.FONT_FILE), 22)
    head = ImageFont.truetype(str(T.FONT_FILE), 34)
    head.set_variation_by_axes([600])
    rows, group, col = [], None, 0
    for se, f in files:
        if package_folder(se) != group:
            group, col = package_folder(se), 0
            rows.append(("head", " · ".join(group.parts) or "Sessions"))
        if col == 0:
            rows.append(("walls", []))
        rows[-1][1].append(f)
        col = (col + 1) % 2
    cell_h = THUMB[1] + 34
    h = sum(60 if kind == "head" else cell_h for kind, _ in rows)
    sheet = Image.new("RGB", (THUMB[0] * 2, h), "black")
    d = ImageDraw.Draw(sheet)
    y = 0
    for kind, item in rows:
        if kind == "head":
            d.text((12, y + 14), item, font=head, fill="white")
            y += 60
            continue
        for c, f in enumerate(item):
            im = Image.open(f).convert("RGBA")
            im.thumbnail(THUMB, Image.LANCZOS)
            sheet.paste(im, (c * THUMB[0], y), im)
            d.text((c * THUMB[0] + 10, y + THUMB[1] + 4), f.stem[:60], font=font, fill=(170, 170, 170))
        y += cell_h
    sheet.save(path, quality=88)


if __name__ == "__main__":
    main()
