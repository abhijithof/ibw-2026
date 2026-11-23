"""The IBW 2026 cards, designed in card pixels. Each builder returns a gfx.Card."""
import math

import numpy as np

from gfx import (BNB, CYAN, INK, MAGENTA, PAPER, VIOLET, YELLOW, Card, arrow, blank, caption,
                 fill_mask, font, halftone, ink_text, lin_grad, logo, marker_line, over, panel,
                 star_burst, text_mask, text_size, twos)


def dims_tag(w, h, x, y, text, col=YELLOW, size=30):
    """Small mono 'EARTH-2026 //' dimension label on an ink strip."""
    f = font("mono", size)
    tw, th = text_size(text, f)
    out = panel(w, h, [(x, y), (x + tw + 36, y), (x + tw + 28, y + size * 1.55), (x - 8, y + size * 1.55)],
                fill=INK, border=col, bw=3, shadow=None)
    over(out, fill_mask(text_mask(w, h, (x + 14, y + size * 0.2), text, f), col))
    return out


def grad_fill(w, h, c0, c1, angle=math.pi / 2, dots=None):
    g = lin_grad(w, h, angle)[..., None]
    a = np.array([*c0, 255], np.float32) / 255
    b = np.array([*c1, 255], np.float32) / 255
    out = (a * (1 - g) + b * g).astype(np.float32)
    if dots:
        col, cell, lo, hi = dots
        ht = halftone(w, h, lin_grad(w, h, angle + math.pi, lo, hi), cell)
        over(out, fill_mask(ht, col))
    return out


# ------------------------------------------------------------------ 1. title

def title_card():
    W, H = 1500, 860
    c = Card(W, H, seed=1, hold_glitch_every=40)
    c.add(dims_tag(W, H, 30, 20, "EARTH-2026 // HASHED EMERGENT PRESENTS", YELLOW, 28), 0)
    c.add(ink_text(W, H, (40, 80), "INDIA BLOCKCHAIN", font("anton", 172), PAPER, 9,
                   skew=0.12, shadow=(12, 12, MAGENTA)), 2)
    fill26 = grad_fill(W, H, YELLOW, MAGENTA, math.pi / 2.3, dots=(INK, 15, 0.0, 0.55))
    c.add(ink_text(W, H, (30, 300), "WEEK", font("anton", 300), PAPER, 11, skew=0.12,
                   shadow=(16, 16, CYAN)), 4)
    c.add(ink_text(W, H, (690, 268), "2026", font("anton", 360), YELLOW, 12, skew=0.12,
                   fill_layer=fill26, shadow=(18, 18, CYAN)), 6)
    cap, bb = caption(W, H, 70, 700, "INDIA'S WEB3 SHOWCASE TO THE WORLD", font("anton", 50), skew=0.12)
    c.add(cap, 10)
    note = blank(W, H)
    over(note, text_mask_fill(W, H, (1060, 735), "4th edition!", font("marker", 50), CYAN, -0.1))
    over(note, arrow(W, H, (1190, 720), (1250, 650), CYAN, 6, 20, -0.4, seed=3))
    c.add(note, 14, pop=False)
    return c


def text_mask_fill(w, h, xy, text, fnt, col, rot=0.0):
    import cv2
    m = text_mask(w, h, xy, text, fnt)
    if rot:
        tw, th = text_size(text, fnt)
        M = cv2.getRotationMatrix2D((xy[0] + tw / 2, xy[1] + th / 2), math.degrees(rot), 1)
        m = cv2.warpAffine(m, M, (w, h))
    return fill_mask(m, col)


# ------------------------------------------------------------------ 2. date / venue

def date_card():
    W, H = 1300, 760
    c = Card(W, H, seed=2, hold_glitch_every=46)
    pts = [(60, 70), (1240, 40), (1220, 690), (40, 720)]
    c.add(panel(W, H, pts, INK, PAPER, 8, (18, 18, MAGENTA), dots=(VIOLET, 11, 0.4, math.pi / 2, 0.0, 0.42)), 0)
    c.add(dims_tag(W, H, 110, 100, "EARTH-2026 // THIS TIME IN MUMBAI", CYAN, 28), 2)
    c.add(ink_text(W, H, (100, 150), "NOV 1–2", font("anton", 300), PAPER, 10, skew=0.1,
                   shadow=(14, 14, MAGENTA)), 4)
    c.add(ink_text(W, H, (110, 520), "FAIRMONT MUMBAI", font("anton", 118), YELLOW, 8, skew=0.1,
                   shadow=(10, 10, INK)), 7)
    note = blank(W, H)
    over(note, text_mask_fill(W, H, (880, 210), "India's financial", font("marker", 40), CYAN, -0.1))
    over(note, text_mask_fill(W, H, (900, 262), "capital", font("marker", 40), CYAN, -0.1))
    c.add(note, 12, pop=False)
    return c


# ------------------------------------------------------------------ 3. institutional forum

def inst_card():
    W, H = 1400, 760
    c = Card(W, H, seed=3, hold_glitch_every=50)
    pts = [(50, 90), (1350, 60), (1330, 700), (30, 720)]
    c.add(panel(W, H, pts, PAPER, INK, 9, (18, 18, CYAN), dots=(CYAN, 14, 0.5, 0.0, 0.05, 0.5)), 0)
    c.add(star_burst(W, H, 1250, 105, 70, 108, 12, YELLOW, seed=4), 6)
    c.add(ink_text(W, H, (1250, 105), "NEW", font("anton", 64), INK, 0, anchor="mm"), 6)
    c.add(dims_tag(W, H, 100, 120, "EARTH-2026 // INVITE-ONLY", MAGENTA, 28), 2)
    c.add(ink_text(W, H, (90, 170), "INSTITUTIONAL", font("anton", 190), INK, 0, skew=0.1,
                   shadow=(10, 10, MAGENTA)), 3)
    c.add(ink_text(W, H, (90, 380), "FORUM", font("anton", 190), CYAN, 9, skew=0.1,
                   shadow=(12, 12, INK)), 5)
    stat = blank(W, H)
    over(stat, ink_text(W, H, (720, 400), "120", font("anton", 170), MAGENTA, 8, skew=0.1, shadow=(10, 10, INK)))
    over(stat, fill_mask(text_mask(W, H, (1020, 430), "SENIOR", font("anton", 62)), INK))
    over(stat, fill_mask(text_mask(W, H, (1020, 495), "LEADERS", font("anton", 62)), INK))
    c.add(stat, 8)
    c.add(fill_mask(text_mask(W, H, (96, 640), "CLOSED-DOOR · CHATHAM HOUSE RULE · BANKS · REGULATORS · FINTECH",
                              font("mono", 26)), INK), 11)
    return c


# ------------------------------------------------------------------ 4. future asset forum

def faf_card():
    W, H = 1640, 900
    c = Card(W, H, seed=4, hold_glitch_every=44)
    # thought balloon with the forum's question
    import cv2
    m = np.zeros((H, W), np.float32)
    cv2.ellipse(m, (820, 210), (700, 170), -2, 0, 360, 1.0, -1, cv2.LINE_AA)
    for (x, y, r) in [(480, 420, 34), (420, 480, 20)]:
        cv2.circle(m, (x, y), r, 1.0, -1, cv2.LINE_AA)
    st = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    bal = blank(W, H)
    over(bal, fill_mask(np.roll(np.roll(st, 14, 0), 14, 1), MAGENTA))
    over(bal, fill_mask(st, INK))
    over(bal, fill_mask(m, PAPER))
    over(bal, fill_mask(text_mask(W, H, (820, 160), "WHAT BECOMES VALUABLE WHEN", font("bangers", 76), "mm"), INK))
    over(bal, fill_mask(text_mask(W, H, (820, 250), "INTELLIGENCE BECOMES ABUNDANT?", font("bangers", 76), "mm"), INK))
    c.add(bal, 0)
    c.add(dims_tag(W, H, 240, 520, "EARTH-2026 // MAIN STAGE · MON 2 NOV", YELLOW, 28), 4)
    c.add(ink_text(W, H, (230, 560), "FUTURE ASSET", font("anton", 150), YELLOW, 10, skew=0.12,
                   shadow=(14, 14, MAGENTA)), 6)
    fx = 230 + text_size("FUTURE ASSET ", font("anton", 150))[0] + 30
    c.add(ink_text(W, H, (fx, 560), "FORUM", font("anton", 150), PAPER, 10, skew=0.12,
                   shadow=(14, 14, CYAN)), 8)
    s1, _ = caption(W, H, 250, 790, "280x CHEAPER INTELLIGENCE", font("anton", 44), CYAN, INK, skew=0.12)
    s2, _ = caption(W, H, 820, 790, "$310B IN STABLECOINS", font("anton", 44), YELLOW, INK, skew=0.12)
    c.add(s1, 12)
    c.add(s2, 15)
    return c


# ------------------------------------------------------------------ 5. side events

def side_card():
    W, H = 1200, 720
    c = Card(W, H, seed=5, hold_glitch_every=42)
    pts = [(40, 60), (1160, 90), (1140, 660), (60, 640)]
    c.add(panel(W, H, pts, INK, YELLOW, 8, (16, 16, MAGENTA), dots=(MAGENTA, 11, 0.3, -math.pi / 2, 0.0, 0.4)), 0)
    c.add(dims_tag(W, H, 90, 105, "EARTH-2026 // IBW WEEK · NOVEMBER", YELLOW, 27), 2)
    c.add(ink_text(W, H, (80, 150), "90+", font("anton", 330), YELLOW, 11, skew=0.1, shadow=(16, 16, CYAN)), 4)
    c.add(ink_text(W, H, (590, 185), "SIDE", font("anton", 150), PAPER, 8, skew=0.1, shadow=(10, 10, MAGENTA)), 6)
    c.add(ink_text(W, H, (590, 335), "EVENTS", font("anton", 150), PAPER, 8, skew=0.1, shadow=(10, 10, MAGENTA)), 7)
    items = ["HACKATHONS", "WORKSHOPS", "INVESTOR DINNERS", "AFTER-PARTIES"]
    x = 100
    for k, it in enumerate(items):
        f = font("anton", 38)
        cap, bb = caption(W, H, x, 548, it, f, [CYAN, YELLOW, PAPER, MAGENTA][k], INK, pad=(14, 8), bw=4,
                          skew=0.1, shadow=(6, 6, INK))
        c.add(cap, 10 + k * 2)
        x = int(bb[2]) + 14
    return c


# ------------------------------------------------------------------ 6. LED screen: Binance

def binance_screen(W=900, H=1600):
    """Content for the shop's LED screen (portrait). Not a pop card: it is a screen that
    boots up, so the compositor drives it directly via render(t, life)."""
    lg = logo("Binance", 150)
    base = np.zeros((H, W, 4), np.float32)
    base[..., :3] = np.array(INK) / 255
    base[..., 3] = 1
    over(base, fill_mask(halftone(W, H, lin_grad(W, H, math.pi / 2, 0.0, 0.42), 20, 0.4), BNB))

    def screen(t, life):
        out = base.copy()
        tq = twos(t)
        # moving halftone wave
        wave = 0.5 + 0.5 * np.sin(np.linspace(0, 6 * math.pi, H)[:, None] - tq * 0.18)
        over(out, fill_mask(halftone(W, H, wave * 0.16, 20, 0.4, 0, tq * 2.0) * 0.45, YELLOW))
        if t >= 6:
            over(out, ink_text(W, H, (W / 2, 650), "TITLE", font("anton", 230), BNB, 10, anchor="mm",
                               shadow=(14, 14, MAGENTA)))
            over(out, ink_text(W, H, (W / 2, 830), "SPONSOR", font("anton", 196), PAPER, 10, anchor="mm",
                               shadow=(14, 14, CYAN)))
        if t >= 12:
            lw = lg.shape[1]
            s = min(1.0, (W - 80) / lw)
            import cv2
            l2 = cv2.resize(lg, (int(lw * s), int(lg.shape[0] * s)), interpolation=cv2.INTER_AREA)
            ph = twos(t - 12)
            if ph < 6:
                l2 = l2 * {0: 0.0, 2: 1.0, 4: 1.0}.get(ph, 1.0)
            over(out, l2, (W - l2.shape[1]) // 2, 990)
        if t >= 18:
            over(out, dims_tag(W, H, 150, 1205, "EARTH-2026 // IBW2026", BNB, 34))
            over(out, fill_mask(text_mask(W, H, (W / 2, 1360), "NOV 1–2", font("anton", 150), "mm"), PAPER))
            over(out, fill_mask(text_mask(W, H, (W / 2, 1480), "FAIRMONT MUMBAI", font("anton", 80), "mm"), BNB))
        return out
    return screen


# ------------------------------------------------------------------ 7. sponsor decals

def tier_strip(tiers, W, H, label_col=YELLOW, seed=7, row_h=None):
    """Rows of 'TIER' label + white logos on an ink band with halftone."""
    c = Card(W, H, seed=seed, hold_glitch_every=0, misreg_hold=2.0)
    n = len(tiers)
    row_h = row_h or (H - 40) // n
    pts = [(10, 10), (W - 10, 10), (W - 10, H - 10), (10, H - 10)]
    c.add(panel(W, H, pts, INK, label_col, 6, (12, 12, MAGENTA), dots=(VIOLET, 12, 0.4, 0.0, 0.0, 0.42)), 0)
    off = 3
    for r, (label, names, lh) in enumerate(tiers):
        y0 = 20 + r * row_h
        f = font("anton", int(row_h * 0.34))
        cap, bb = caption(W, H, 40, int(y0 + row_h * 0.28), label, f, label_col, INK, pad=(14, 6), bw=4,
                          skew=0.1, shadow=(5, 5, MAGENTA))
        c.add(cap, off)
        off += 2
        x = int(bb[2]) + 50
        avail = W - x - 40
        logos = [logo(nm, int(row_h * lh)) for nm in names]
        gap = (avail - sum(l.shape[1] for l in logos)) / max(1, len(logos))
        x += gap / 2
        for lgi in logos:
            over_l = blank(W, H)
            over(over_l, lgi, int(x), int(y0 + (row_h - lgi.shape[0]) / 2))
            c.add(over_l, off)
            off += 2
            x += lgi.shape[1] + gap
    return c


def gold_card():
    return tier_strip([("PLATINUM", ["CoinDCX"], 0.5), ("GOLD", ["CoinSwitch", "Bitget", "Blockmaze", "Mudrex"], 0.36)],
                      2600, 368, YELLOW, seed=7)


def silver_card():
    """Vertical stack for the black pillar."""
    W, H = 760, 1500
    c = Card(W, H, seed=8, misreg_hold=2.0)
    c.add(panel(W, H, [(14, 14), (W - 14, 30), (W - 14, H - 14), (14, H - 30)], INK, PAPER, 6, (12, 12, CYAN),
                dots=(VIOLET, 12, 0.4, math.pi / 2, 0.0, 0.42)), 0)
    off = 2
    y = 60
    for label, names, col in [("SILVER", ["Tangem", "Pi42", "Bybit"], PAPER), ("BRONZE", ["RNS.ID", "WazirX", "Limocoin", "Cosmic"], YELLOW)]:
        cap, bb = caption(W, H, 60, y, label, font("anton", 70), col, INK, pad=(16, 6), bw=4, skew=0.1,
                          shadow=(6, 6, MAGENTA))
        c.add(cap, off)
        off += 2
        y = int(bb[3]) + 40
        for nm in names:
            lg = logo(nm, 88 if nm != "Limocoin" else 130, white=nm != "Limocoin")
            if nm == "WazirX":
                lg = fill_mask(lg[..., 3], PAPER)
            if lg.shape[1] > W - 160:
                import cv2
                s = (W - 160) / lg.shape[1]
                lg = cv2.resize(lg, (int(lg.shape[1] * s), int(lg.shape[0] * s)), interpolation=cv2.INTER_AREA)
            L = blank(W, H)
            over(L, lg, (W - lg.shape[1]) // 2, y)
            c.add(L, off)
            off += 2
            y += lg.shape[0] + 44
        y += 30
    return c


# ------------------------------------------------------------------ 8. floor wayfinding

def floor_card():
    """Painted-on-the-floor AR chevrons + text, laid out in a top-down floor rectangle."""
    W, H = 900, 2400
    c = Card(W, H, seed=9, misreg_hold=2.5)
    for k in range(6):
        y = H - 200 - k * 330
        pts = [(W / 2 - 300, y), (W / 2, y - 220), (W / 2 + 300, y), (W / 2 + 300, y + 90), (W / 2, y - 130),
               (W / 2 - 300, y + 90)]
        col = [YELLOW, MAGENTA, CYAN][k % 3]
        c.add(panel(W, H, pts, col, INK, 6, None, dots=None), k * 3)
    return c
