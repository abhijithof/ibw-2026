"""Edge tracker for the shop's LED screen (frames 892-1072).

The screen is far brighter than the dark pillars around it, so each frame its left and right
edges (dark->bright / bright->dark columns) and bottom edge (bright->dark rows) are found near
the previous position and fitted as lines. The top is never in frame: it sits at a fixed
aspect above the bottom. Writes work/tracks/led.npz in the same format as track.py, with
H mapping the anchor-frame quad (frame 960) to each frame's fitted quad.
"""
from pathlib import Path

import cv2
import numpy as np
from scipy.signal import savgol_filter

WORK = Path(__file__).resolve().parent.parent / "work"
A, S, E = 960, 892, 1072
Q0 = np.float32([[190, -120], [472, -120], [472, 366], [190, 366]])  # anchor quad (also in render.py)
ASPECT = (366 + 120) / (472 - 190)
motion = np.load(WORK / "motion.npy")


def load(n):
    g = cv2.cvtColor(cv2.imread(str(WORK / "frames" / f"{n:05d}.png")), cv2.COLOR_BGR2GRAY).astype(np.float32)
    m = cv2.imread(str(WORK / "matte_lo" / f"{n:05d}.png"), 0)
    occ = cv2.dilate((m > 60).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    return cv2.GaussianBlur(g, (0, 0), 0.8), occ


def fit_vertical(g, occ, x_pred, sign, y0, y1, half=22):
    """Line x = a + b*y through the strongest signed horizontal gradient near x_pred(y)."""
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) * sign
    h, w = g.shape
    ys, xs, ws = [], [], []
    for y in range(max(2, int(y0)), min(h - 2, int(y1))):
        xp = x_pred(y)
        lo, hi = int(xp - half), int(xp + half)
        if lo < 2 or hi > w - 3:
            continue
        row = gx[y, lo:hi]
        k = int(np.argmax(row))
        if row[k] < 60 or occ[y, lo + k]:
            continue
        xe = lo + k
        outside = g[y, int(np.clip(xe - sign * 7, 0, w - 1))]
        inside = g[y, int(np.clip(xe + sign * 5, 0, w - 1))]
        if outside > 75 or inside < 110:  # the frame around the screen is near black
            continue
        # sub-pixel parabola
        if 0 < k < len(row) - 1:
            d = row[k - 1] - 2 * row[k] + row[k + 1]
            off = 0.5 * (row[k - 1] - row[k + 1]) / d if d != 0 else 0
        else:
            off = 0
        ys.append(y); xs.append(lo + k + off); ws.append(row[k])
    if len(ys) < 25:
        return None
    ys, xs = np.array(ys, float), np.array(xs, float)
    best = None
    rng = np.random.default_rng(0)
    for _ in range(200):
        i, j = rng.choice(len(ys), 2, replace=False)
        if abs(ys[i] - ys[j]) < 30:
            continue
        b = (xs[j] - xs[i]) / (ys[j] - ys[i])
        a = xs[i] - b * ys[i]
        inl = np.abs(xs - (a + b * ys)) < 1.0
        if best is None or inl.sum() > best.sum():
            best = inl
    if best is None or best.sum() < 20:
        return None
    b, a = np.polyfit(ys[best], xs[best], 1)
    return a, b


def fit_bottom(g, occ, xl, xr, y_pred, half=14):
    gy = -cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)  # bright above, dark below
    h, w = g.shape
    xs, ys = [], []
    for x in range(max(2, int(xl) + 6), min(w - 2, int(xr) - 6)):
        yp = y_pred(x)
        lo, hi = int(yp - half), int(yp + half)
        if lo < 2 or hi > h - 2:
            continue
        col = gy[lo:hi, x]
        k = int(np.argmax(col))
        if col[k] < 60 or occ[lo + k, x]:
            continue
        xs.append(x); ys.append(lo + k)
    if len(xs) < 20:
        return None
    xs, ys = np.array(xs, float), np.array(ys, float)
    med = np.median(ys)
    keep = np.abs(ys - med) < 3
    c1, c0 = np.polyfit(xs[keep], ys[keep], 1)
    return c0, c1


def pick_edges(g, occ, L, R, width, y1):
    """Column gradient profiles over unoccluded rows; choose the (left, right) pair that looks
    most like the screen: strong dark->bright / bright->dark columns with dark frame outside,
    separated by the known width. Returns predicted x positions (at y=300) or None."""
    h, w = g.shape
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    rows = np.arange(40, int(min(y1, h - 2)))
    valid = ~occ[rows]
    prof = (gx[rows] * valid).sum(0) / np.maximum(valid.sum(0), 1)
    cm = (g[rows] * valid).sum(0) / np.maximum(valid.sum(0), 1)
    cnt = valid.sum(0)
    xl0, xr0 = L[0] + L[1] * 300, R[0] + R[1] * 300

    def cands(x0, sign):
        out = []
        for x in range(int(x0 - 45), int(x0 + 46)):
            if 8 <= x < w - 8 and cnt[x] > 40:
                v = prof[x] * sign
                if v > 25 and v >= prof[x - 1] * sign and v >= prof[x + 1] * sign:
                    dark = cm[x - 7] if sign > 0 else cm[x + 7]
                    lit = cm[x + 5] if sign > 0 else cm[x - 5]
                    if dark < 80 and lit > 100:
                        out.append((x, v))
        return out

    lc, rc = cands(xl0, 1), cands(xr0, -1)
    best, bs = None, -1e9
    for xl, vl in lc + [(None, 0)]:
        for xr, vr in rc + [(None, 0)]:
            if xl is None and xr is None:
                continue
            if xl is not None and xr is not None:
                sc = vl + vr - 6 * abs((xr - xl) - width)
            else:
                x = xl if xl is not None else xr
                pred = xl0 if xl is not None else xr0
                sc = (vl + vr) * 0.6 - 3 * abs(x - pred)
            if sc > bs:
                bs, best = sc, (xl, xr)
    return best


def run():
    res = {}
    for direction in (1, -1):
        L = (190.0, 0.0); R = (472.0, 0.0); B = (366.0, 0.0)
        width = 282.0
        seq = range(A, E + 1) if direction > 0 else range(A, S - 1, -1)
        prev = None
        for n in seq:
            g, occ = load(n)
            if prev is not None:
                # global motion between frames as the prediction step
                k = max(n, prev)
                dx, dy = motion[k - 1][:2] * (1 if n > prev else -1)
                L = (L[0] + dx, L[1]); R = (R[0] + dx, R[1]); B = (B[0] + dy, B[1])
            yb = lambda x: B[0] + B[1] * x
            y1 = min(yb(L[0]), yb(R[0])) - 4
            pk = pick_edges(g, occ, L, R, width, y1)
            nl = nr = None
            if pk and pk[0] is not None:
                xl = pk[0]
                nl = fit_vertical(g, occ, lambda y, b=L[1], x=xl: x + b * (y - 300), +1, 0, y1, half=5)
            if pk and pk[1] is not None:
                xr = pk[1]
                nr = fit_vertical(g, occ, lambda y, b=R[1], x=xr: x + b * (y - 300), -1, 0, y1, half=5)
            at = lambda ln, y=300: ln[0] + ln[1] * y
            if nl and nr:
                wnew = at(nr) - at(nl)
                if abs(wnew - width) > 6:  # one edge latched onto screen content: trust the one nearer prediction
                    if abs(at(nl) - at(L)) <= abs(at(nr) - at(R)):
                        nr = None
                    else:
                        nl = None
            if nl: L = nl
            if nr: R = nr
            if nl and nr:
                width = 0.8 * width + 0.2 * (at(R) - at(L))
            elif nl and not nr:
                R = (L[0] + width, L[1])
            elif nr and not nl:
                L = (R[0] - width, R[1])
            xl, xr = L[0] + L[1] * 360, R[0] + R[1] * 360
            nb = fit_bottom(g, occ, max(xl, 0), min(xr, 847), yb)
            if nb:
                B = nb
            res[n] = (L, R, B, bool(nl), bool(nr), bool(nb))
            prev = n
    frames = np.arange(S, E + 1)
    from scipy.ndimage import gaussian_filter1d
    sl = []
    for n in frames:
        L, R, B, a_, b_, c_ = res[n]
        v = [x[1] for x, ok in ((L, a_), (R, b_)) if ok]
        sl.append(np.mean(v) if v else np.nan)
    sl = np.array(sl)
    idx = np.arange(len(sl))
    good = ~np.isnan(sl)
    sl = np.interp(idx, idx[good], sl[good])
    sl = gaussian_filter1d(sl, 8, mode="nearest")
    quads = []
    for k, n in enumerate(frames):
        L, R, B, *_ = res[n]
        L = (L[0] + L[1] * 300 - sl[k] * 300, sl[k])
        R = (R[0] + R[1] * 300 - sl[k] * 300, sl[k])
        yb_l = B[0] + B[1] * (L[0] + L[1] * 366)
        yb_r = B[0] + B[1] * (R[0] + R[1] * 366)
        xbl, xbr = L[0] + L[1] * yb_l, R[0] + R[1] * yb_r
        hgt = (xbr - xbl) * ASPECT
        ytl, ytr = yb_l - hgt, yb_r - hgt
        quads.append([[L[0] + L[1] * ytl, ytl], [R[0] + R[1] * ytr, ytr], [xbr, yb_r], [xbl, yb_l]])
    quads = np.array(quads, np.float32)
    qs = savgol_filter(quads, 5, 2, axis=0, mode="interp").astype(np.float32)
    H = np.stack([cv2.getPerspectiveTransform(Q0, q) for q in qs])
    Hr = np.stack([cv2.getPerspectiveTransform(Q0, q) for q in quads])
    np.savez(WORK / "tracks" / "led.npz", frames=frames, H=H, H_raw=Hr, box=Q0, anchor=A)
    for n in frames[::10]:
        L, R, B, a, b, c = res[n]
        print(n, np.round(quads[n - S]).astype(int).tolist(), "edges L/R/B:", a, b, c)


if __name__ == "__main__":
    run()
