"""Planar tracker (Mocha-style) on the original 848x464 frames.

A track is a surface in the scene, defined by a polygon in its anchor frame. Features inside
the polygon (minus the subject matte) are followed with pyramidal KLT both ways from the anchor;
each frame gets a homography H[t] mapping anchor-frame pixels -> frame-t pixels, solved
directly against the features' anchor positions (no frame-to-frame chaining, so no drift
while a feature lives). Lost features are replaced inside the re-projected polygon.
Corner trajectories are then lightly smoothed to kill solver jitter without lag.

python track.py            -> tracks every spec in TRACKS, writes work/tracks/<name>.npz
python track.py name ...   -> only those
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.signal import savgol_filter

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
OUT = WORK / "tracks"
OUT.mkdir(exist_ok=True)
N_FRAMES = len(list((WORK / "frames").glob("*.png")))

# name: anchor frame, first, last (1-based frame numbers), surface polygon in anchor frame,
# optional extra polygons to exclude (other moving people etc.)
from tracks_spec import TRACKS  # noqa: E402

_gray, _mask = {}, {}


def gray(n):
    if n not in _gray:
        _gray[n] = cv2.cvtColor(cv2.imread(str(WORK / "frames" / f"{n:05d}.png")), cv2.COLOR_BGR2GRAY)
    return _gray[n]


def subject_mask(n):
    """255 where features are allowed (not on the subject)."""
    if n not in _mask:
        m = cv2.imread(str(WORK / "matte_lo" / f"{n:05d}.png"), 0)
        if m is None:
            ok = np.full(gray(n).shape, 255, np.uint8)
        else:
            ok = np.where(cv2.dilate(m, np.ones((15, 15), np.uint8)) > 30, 0, 255).astype(np.uint8)
        _mask[n] = ok
    return _mask[n]


def poly_mask(shape, poly, excl=()):
    m = np.zeros(shape, np.uint8)
    for p in poly:
        cv2.fillPoly(m, [np.round(p).astype(np.int32)], 255)
    for e in excl:
        cv2.fillPoly(m, [np.round(e).astype(np.int32)], 0)
    return m


def detect(n, poly, existing, excl=(), want=400):
    h, w = gray(n).shape
    m = cv2.bitwise_and(poly_mask((h, w), poly, excl), subject_mask(n))
    m[:4], m[-4:], m[:, :4], m[:, -4:] = 0, 0, 0, 0
    for p in existing:
        cv2.circle(m, (int(p[0]), int(p[1])), 7, 0, -1)
    pts = cv2.goodFeaturesToTrack(gray(n), want, 0.004, 7, mask=m, blockSize=7)
    if pts is None:
        return np.zeros((0, 2), np.float32)
    pts = cv2.cornerSubPix(gray(n), pts, (5, 5), (-1, -1),
                           (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    return pts.reshape(-1, 2)


def polys(p):
    """Accept one polygon or a list of polygons."""
    if len(p) and np.ndim(p[0]) == 1:
        p = [p]
    return [np.array(q, np.float32) for q in p]


LK = dict(winSize=(25, 25), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))


def run_dir(spec, frames):
    a = spec["anchor"]
    poly = polys(spec["poly"])
    excl = polys(spec.get("exclude", []))

    def warp(ps, H):
        return [cv2.perspectiveTransform(p.reshape(-1, 1, 2), H).reshape(-1, 2) for p in ps]

    def excl_at(n, H):
        return warp(excl, H) if H is not None else excl

    ref = detect(a, poly, [], excl_at(a, None))
    cur = ref.copy()
    H = np.eye(3)
    Hs = {a: H.copy()}
    prev = a
    for n in frames:
        if len(cur) < 8:
            raise RuntimeError(f"{spec['name']}: lost track at {n}")
        p1, st, _ = cv2.calcOpticalFlowPyrLK(gray(prev), gray(n), cur.reshape(-1, 1, 2), None, **LK)
        p0b, stb, _ = cv2.calcOpticalFlowPyrLK(gray(n), gray(prev), p1, None, **LK)
        p1, p0b = p1.reshape(-1, 2), p0b.reshape(-1, 2)
        fb = np.linalg.norm(p0b - cur, axis=1)
        h, w = gray(n).shape
        inside = (p1[:, 0] > 2) & (p1[:, 0] < w - 3) & (p1[:, 1] > 2) & (p1[:, 1] < h - 3)
        ok = (st[:, 0] == 1) & (stb[:, 0] == 1) & (fb < 0.6) & inside
        # drop features that slid onto the subject
        sm = subject_mask(n)
        ix = np.clip(p1[:, 0].round().astype(int), 0, w - 1)
        iy = np.clip(p1[:, 1].round().astype(int), 0, h - 1)
        ok &= sm[iy, ix] > 0
        ref, cur = ref[ok], p1[ok]
        model = spec.get("model", "homography")
        if model == "homography":
            Hn, inl = cv2.findHomography(ref, cur, cv2.USAC_MAGSAC, spec.get("thresh", 1.2), maxIters=5000, confidence=0.9999)
        else:
            fn = cv2.estimateAffinePartial2D if model == "similarity" else cv2.estimateAffine2D
            A, inl = fn(ref, cur, method=cv2.RANSAC, ransacReprojThreshold=spec.get("thresh", 1.5), maxIters=5000)
            Hn = None if A is None else np.vstack([A, [0, 0, 1]])
        if Hn is None:
            raise RuntimeError(f"{spec['name']}: model failed at {n}")
        inl = inl.ravel().astype(bool)
        ref, cur = ref[inl], cur[inl]
        if model == "homography":  # least-squares polish on inliers
            Hn, _ = cv2.findHomography(ref, cur, 0)
        else:
            A, _ = fn(ref, cur, method=cv2.LMEDS)
            if A is not None:
                Hn = np.vstack([A, [0, 0, 1]])
        H = Hn / Hn[2, 2]
        if n % 10 == 0:
            print(f"  {spec['name']} {n}: {len(cur)} pts", flush=True)
        Hs[n] = H.copy()
        if len(cur) < spec.get("min_pts", 150):
            wp = warp(poly, H)
            new = detect(n, wp, cur, excl_at(n, H), want=400 - len(cur))
            if len(new):
                back = cv2.perspectiveTransform(new.reshape(-1, 1, 2), np.linalg.inv(H)).reshape(-1, 2)
                ref = np.vstack([ref, back]).astype(np.float32)
                cur = np.vstack([cur, new]).astype(np.float32)
        prev = n
    return Hs


def refine(spec, Hs, frames):
    """Direct-alignment polish (ECC) of each KLT homography against a rectified keyframe of the
    surface. Uses every surface pixel instead of a few corners, which removes slow slip.
    Keyframes hop outward from the anchor when the visible overlap gets small."""
    a = spec["anchor"]
    allp = np.vstack(polys(spec["poly"]))
    bx0, by0 = np.floor(allp.min(0)).astype(int)
    bx1, by1 = np.ceil(allp.max(0)).astype(int)
    bw, bh = bx1 - bx0, by1 - by0
    Tb = np.array([[1, 0, bx0], [0, 1, by0], [0, 0, 1]], np.float64)
    region = poly_mask((bh, bw), [p - [bx0, by0] for p in polys(spec["poly"])],
                       [p - [bx0, by0] for p in polys(spec.get("exclude", []))]).astype(np.float32) / 255
    affine = spec.get("model", "homography") != "homography"
    motion = cv2.MOTION_AFFINE if affine else cv2.MOTION_HOMOGRAPHY
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-5)

    def template(k, Hk):
        W = Hk @ Tb
        g = cv2.warpPerspective(gray(k).astype(np.float32), W, (bw, bh), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
        vis = cv2.warpPerspective(subject_mask(k).astype(np.float32) / 255, W, (bw, bh),
                                  flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR, borderValue=0)
        valid = (vis > 0.99) & (region > 0.5)
        g = np.where(valid, g, g[valid].mean() if valid.any() else 0).astype(np.float32)
        return g, valid

    out = dict(Hs)
    stats = []
    for direction in (1, -1):
        seq = [n for n in frames if (n - a) * direction > 0]
        seq.sort(key=lambda n: abs(n - a))
        k, Hk = a, Hs[a]
        tmpl, valid = template(k, Hk)
        prev = a
        for n in seq:
            W0 = out[n] @ Tb  # KLT estimate (template px -> frame px)
            # overlap of the keyframe template with this frame
            vis = cv2.warpPerspective(np.ones(gray(n).shape, np.float32), W0, (bw, bh),
                                      flags=cv2.WARP_INVERSE_MAP | cv2.INTER_NEAREST, borderValue=0)
            ov = (vis[valid] > 0).mean() if valid.any() else 0
            if ov < 0.55 and prev != k:
                k, Hk = prev, out[prev]
                tmpl, valid = template(k, Hk)
            init = (W0[:2] if affine else W0 / W0[2, 2]).astype(np.float32)
            try:
                _, Wr = cv2.findTransformECC(tmpl, gray(n).astype(np.float32), init.copy(), motion, crit,
                                             subject_mask(n), 5)
                Wr = np.vstack([Wr, [0, 0, 1]]) if affine else Wr.astype(np.float64)
                Hr = Wr.astype(np.float64) @ np.linalg.inv(Tb)
                # sanity: refinement should be a nudge, not a jump
                c = np.float32([[bx0, by0], [bx1, by0], [bx1, by1], [bx0, by1]]).reshape(-1, 1, 2)
                d = np.abs(cv2.perspectiveTransform(c, Hr) - cv2.perspectiveTransform(c, out[n])).max()
                if d < spec.get("ecc_max", 25):
                    out[n] = Hr / Hr[2, 2]
                    stats.append(d)
            except cv2.error:
                pass
            prev = n
    if stats:
        print(f"  {spec['name']}: ECC refined {len(stats)}/{len(frames) - 1} frames, mean nudge {np.mean(stats):.2f}px",
              flush=True)
    return out


def refine_direct(spec, Hs, frames):
    """Keyframe-direct KLT: features from a keyframe are matched straight into each frame
    (initialised by the chained estimate), so error doesn't accumulate frame by frame.
    Keyframes hop outward when too few features survive."""
    a = spec["anchor"]
    model = spec.get("model", "homography")
    LKd = dict(winSize=(31, 31), maxLevel=2, flags=cv2.OPTFLOW_USE_INITIAL_FLOW,
               criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 50, 0.005))
    poly = polys(spec["poly"])
    excl = polys(spec.get("exclude", []))

    def warp(ps, H):
        return [cv2.perspectiveTransform(p.reshape(-1, 1, 2), H).reshape(-1, 2) for p in ps]

    def keyframe(k, Hk):
        pk = detect(k, warp(poly, Hk), [], warp(excl, Hk), want=600)
        anc = cv2.perspectiveTransform(pk.reshape(-1, 1, 2), np.linalg.inv(Hk)).reshape(-1, 2)
        return pk.astype(np.float32), anc.astype(np.float32)

    def fit(src, dst):
        if model == "homography":
            Hm, inl = cv2.findHomography(src, dst, cv2.USAC_MAGSAC, spec.get("thresh", 1.2), maxIters=5000,
                                         confidence=0.9999)
            if Hm is None:
                return None, None
            inl = inl.ravel().astype(bool)
            Hm, _ = cv2.findHomography(src[inl], dst[inl], 0)
        else:
            fn = cv2.estimateAffinePartial2D if model == "similarity" else cv2.estimateAffine2D
            A, inl = fn(src, dst, method=cv2.RANSAC, ransacReprojThreshold=spec.get("thresh", 1.5), maxIters=5000)
            if A is None:
                return None, None
            inl = inl.ravel().astype(bool)
            A, _ = fn(src[inl], dst[inl], method=cv2.LMEDS)
            Hm = np.vstack([A, [0, 0, 1]])
        return Hm / Hm[2, 2], inl

    out = dict(Hs)
    hops = 0
    for direction in (1, -1):
        seq = sorted([n for n in frames if (n - a) * direction > 0], key=lambda n: abs(n - a))
        k = a
        pk, anc = keyframe(k, out[k])
        n_key = len(pk)
        prev = a
        for n in seq:
            for attempt in range(2):
                guess = cv2.perspectiveTransform(anc.reshape(-1, 1, 2), out[n]).astype(np.float32)
                p1, st, _ = cv2.calcOpticalFlowPyrLK(gray(k), gray(n), pk.reshape(-1, 1, 2), guess.copy(), **LKd)
                pb, stb, _ = cv2.calcOpticalFlowPyrLK(gray(n), gray(k), p1, pk.reshape(-1, 1, 2).copy(), **LKd)
                p1, pb = p1.reshape(-1, 2), pb.reshape(-1, 2)
                h, w = gray(n).shape
                ok = (st[:, 0] == 1) & (stb[:, 0] == 1) & (np.linalg.norm(pb - pk, axis=1) < 0.5)
                ok &= (p1[:, 0] > 2) & (p1[:, 0] < w - 3) & (p1[:, 1] > 2) & (p1[:, 1] < h - 3)
                ix = np.clip(p1[:, 0].round().astype(int), 0, w - 1)
                iy = np.clip(p1[:, 1].round().astype(int), 0, h - 1)
                ok &= subject_mask(n)[iy, ix] > 0
                Hm, inl = (None, None) if ok.sum() < 12 else fit(anc[ok], p1[ok])
                good = Hm is not None and inl.sum() >= max(25, 0.35 * n_key)
                if good or attempt == 1 or prev == k:
                    break
                k = prev  # hop keyframe and retry
                pk, anc = keyframe(k, out[k])
                n_key = len(pk)
                hops += 1
            if Hm is not None and inl.sum() >= 12:
                out[n] = Hm
            prev = n
    print(f"  {spec['name']}: direct refine done, {hops} keyframe hops", flush=True)
    return out


def track(spec):
    a, s, e = spec["anchor"], spec["start"], min(spec["end"], N_FRAMES)
    Hs = {}
    Hs.update(run_dir(spec, range(a + 1, e + 1)))
    Hs.update(run_dir(spec, range(a - 1, s - 1, -1)))
    if spec.get("ecc", False):
        Hs = refine(spec, Hs, list(range(s, e + 1)))
    if spec.get("direct", True):
        Hs = refine_direct(spec, Hs, list(range(s, e + 1)))
    frames = np.arange(s, e + 1)
    H = np.stack([Hs[n] for n in frames])
    # smooth via the polygon bbox corners
    allp = np.vstack(polys(spec["poly"]))
    x0, y0 = np.clip(allp.min(0), 0, None)
    x1, y1 = np.minimum(allp.max(0), [848, 464])
    box = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32)
    C = np.stack([cv2.perspectiveTransform(box.reshape(-1, 1, 2), h).reshape(-1, 2) for h in H])
    win = spec.get("smooth", 5)
    if win >= 3 and len(frames) > win:
        Cs = savgol_filter(C, win, 2, axis=0, mode="interp")
    else:
        Cs = C
    Hsm = np.stack([cv2.getPerspectiveTransform(box, c.astype(np.float32)) for c in Cs])
    jitter = np.abs(C - Cs).max()
    np.savez(OUT / f"{spec['name']}.npz", frames=frames, H=Hsm, H_raw=H, box=box, anchor=a)
    print(f"{spec['name']}: {s}-{e}, max smoothing correction {jitter:.2f}px", flush=True)


if __name__ == "__main__":
    names = sys.argv[1:]
    for spec in TRACKS:
        if not names or spec["name"] in names:
            track(spec)
