"""Manual edits from the dashboard's edit mode, kept apart from the design: for each element an offset
(dx, dy, design px) and a scale (k, about the element's centre), and for each editable text its words.
Stored per stage in <logo dir>/layout.json. A missing file or element is the layout as designed, so
with nothing edited every video renders exactly as before.

Text is written as plain words; *word* sets a word in italic (the accent style of each title).
"""
import json
import os
import re
import subprocess
import sys

K_MIN, K_MAX = 0.3, 3.0
SHIFT_MAX = 5000            # design px


def path(logo_dir):
    return os.path.join(logo_dir, "layout.json")


def load(logo_dir):
    try:
        with open(path(logo_dir), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return {"elements": dict(d.get("elements") or {}), "text": dict(d.get("text") or {})}


def save(logo_dir, d):
    os.makedirs(logo_dir, exist_ok=True)
    tmp = path(logo_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path(logo_dir))


def get(lay, eid):
    """(dx, dy, k) of an element; (0, 0, 1) when it was never moved."""
    e = lay["elements"].get(eid) or {}
    return float(e.get("dx", 0.0)), float(e.get("dy", 0.0)), float(e.get("k", 1.0))


def set_element(logo_dir, eid, dx=None, dy=None, k=None):
    lay = load(logo_dir)
    e = dict(lay["elements"].get(eid) or {})
    if dx is not None:
        e["dx"] = round(max(-SHIFT_MAX, min(SHIFT_MAX, float(dx))), 1)
    if dy is not None:
        e["dy"] = round(max(-SHIFT_MAX, min(SHIFT_MAX, float(dy))), 1)
    if k is not None:
        e["k"] = round(max(K_MIN, min(K_MAX, float(k))), 4)
    if e.get("dx", 0) == 0 and e.get("dy", 0) == 0 and e.get("k", 1) == 1:
        lay["elements"].pop(eid, None)          # back to the design: no entry at all
    else:
        lay["elements"][eid] = e
    save(logo_dir, lay)


def reset(logo_dir, eid=None):
    """One element back to the design, or every element (eid None). Text is kept."""
    lay = load(logo_dir)
    if eid is None:
        lay["elements"] = {}
    else:
        lay["elements"].pop(eid, None)
    save(logo_dir, lay)


def set_text(logo_dir, values, defaults):
    """Save edited text; a value equal to the design's default is stored as no edit."""
    lay = load(logo_dir)
    for tid, v in values.items():
        v = " ".join(str(v).split())
        if tid not in defaults:
            raise ValueError(f"unknown text {tid}")
        if not v.replace("*", "").strip():
            raise ValueError("Text can't be empty.")
        if v == defaults[tid]:
            lay["text"].pop(tid, None)
        else:
            lay["text"][tid] = v
    save(logo_dir, lay)


def apply_text(logo_dir, values, defaults, script):
    """Save edited text and render it again (the prep script, --text-only). If that fails, the text
    goes back to what it was, rendered again, and the error is raised."""
    before = load(logo_dir)
    set_text(logo_dir, values, defaults)
    try:
        run_prep(script)
    except Exception:
        lay = load(logo_dir)
        lay["text"] = before["text"]
        save(logo_dir, lay)
        try:
            run_prep(script)
        except Exception:
            pass
        raise


def run_prep(script):
    r = subprocess.run([sys.executable, "-I", script, "--text-only"], capture_output=True, text=True,
                       timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        raise RuntimeError("Rendering the text failed: " + " ".join(tail))


def words(markup):
    """'IBW *Institutional* Forum 2026' -> [('IBW', False), ('Institutional', True), ...]; a starred
    span may cover several words."""
    out, italic = [], False
    for tok in markup.split():
        start = tok.startswith("*")
        if start:
            italic = True
        word = tok.strip("*")
        if word:
            out.append((word, italic))
        if tok.endswith("*") and (len(tok) > 1 or not start):
            italic = False
    return out


def to_markup(items):
    """[(word, italic)] -> markup."""
    return " ".join(f"*{w}*" if it else w for w, it in items)


def phrases(markup, sep="•"):
    """'1–2 November 2026 • Fairmont Mumbai' -> ['1–2 November 2026', '•', 'Fairmont Mumbai']."""
    parts = [p.strip() for p in re.split(f"\\s*{re.escape(sep)}\\s*", markup)]
    out = []
    for i, p in enumerate(parts):
        if i:
            out.append(sep)
        if p:
            out.append(p)
    return out
