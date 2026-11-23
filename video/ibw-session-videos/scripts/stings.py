"""Original synthesized audio stings for the session-video intro/outro (no samples, nothing licensed).

intro  (8.0 s): airy riser -> soft hit + bell strum as the title wipes in (1.0 s), warm pad,
                a lighter shimmer + pluck run as the speaker cards land (4.3 s), pad fades under the
                crossfade into the stage audio (7.2-8.0 s).
outro  (4.0 s): whoosh -> hit + open chord as the logo lands (0.6 s), rings out with the fade to black.
logo   (N s)  : for the IBW logo-animation opener (Closing video): hits at given times.

usage: python stings.py intro out.wav | outro out.wav | logo out.wav <dur> <t_hit1> [t_hit2 ...]
"""
import sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
rng = np.random.default_rng(2026)


def t_(d):
    return np.arange(int(SR * d)) / SR


def lp(x, f, o=2):
    return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x, axis=-1)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x, axis=-1)


def place(buf, sig, t0, g=1.0):
    i = int(round(t0 * SR))
    if sig.ndim == 1:
        sig = np.stack([sig, sig])
    k = min(sig.shape[1], buf.shape[1] - i)
    if k > 0:
        buf[:, i:i + k] += g * sig[:, :k]


def hz(note):  # MIDI -> Hz
    return 440.0 * 2 ** ((note - 69) / 12)


# A major add9 voicing (A2 E3 A3 C#4 E4 B4)
PAD = [45, 52, 57, 61, 64, 71]
BELL = [69, 73, 76, 83, 81]       # A4 C#5 E5 B5 A5 (strum)
RUN = [76, 81, 83, 85, 88]        # E5 A5 B5 C#6 E6 (cards)


def pad(dur, att=1.2, rel=1.5, bright=2200):
    t = t_(dur)
    out = np.zeros((2, len(t)))
    for n in PAD:
        f = hz(n)
        for ch, det in ((0, -5), (1, 5)):
            for d2 in (0, det):
                ff = f * 2 ** (d2 / 1200)
                ph = rng.uniform(0, 2 * np.pi)
                v = sum((1 / k ** 1.6) * np.sin(2 * np.pi * ff * k * t + ph * k) for k in range(1, 7))
                out[ch] += v * (0.5 if n > 60 else 0.8)
    out = lp(out, bright, 2)
    env = np.minimum(1, t / att) * np.clip((dur - t) / rel, 0, 1)
    env = env ** 1.5
    return out * env / np.abs(out).max()


def bell(f, dur=2.6, idx=2.2):
    t = t_(dur)
    e = np.exp(-t / 0.9)
    x = np.sin(2 * np.pi * f * t + idx * np.exp(-t / 0.25) * np.sin(2 * np.pi * 3.5 * f * t))
    x += 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.4)
    a = np.minimum(1, t / 0.004)
    return x * e * a


def pluck(f, dur=1.4):
    t = t_(dur)
    x = sum((1 / k ** 1.2) * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (3 + 2.5 * k)) for k in range(1, 6))
    return x * np.minimum(1, t / 0.003)


def thump(dur=0.9, f0=95, f1=42):
    t = t_(dur)
    f = f1 + (f0 - f1) * np.exp(-t / 0.06)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.22) * np.minimum(1, t / 0.002)


def noise_sweep(dur, f0, f1, rise=True, q=1.4):
    """Band-limited noise with a gliding centre: a whoosh / riser."""
    n = int(SR * dur)
    x = rng.standard_normal((2, n))
    out = np.zeros_like(x)
    blk = 512
    zi = None
    for b in range(0, n, blk):
        fc = f0 * (f1 / f0) ** (b / max(1, n - 1))
        bw = fc / q
        sos = butter(1, [max(30, fc - bw / 2), min(SR / 2 - 200, fc + bw / 2)], "band", fs=SR, output="sos")
        if zi is None:
            zi = np.zeros((sos.shape[0], 2, 2))
        for ch in range(2):
            out[ch, b:b + blk], zi[:, ch] = sosfilt(sos, x[ch, b:b + blk], zi=zi[:, ch])
    t = np.arange(n) / n
    env = (t ** 2.2) if rise else ((1 - t) ** 2)
    return out * env / (np.abs(out).max() + 1e-9)


def shimmer(dur=2.0):
    t = t_(dur)
    x = hp(rng.standard_normal((2, len(t))), 6000, 2)
    return x * np.exp(-t / 0.35)[None] * 0.5


def reverb(x, rt=2.2, mix=0.28):
    n = int(SR * rt)
    t = np.arange(n) / SR
    ir = rng.standard_normal((2, n)) * np.exp(-t * 6.9 / rt)[None]
    ir = lp(ir, 5000, 1)
    ir[:, : int(0.012 * SR)] = 0
    wet = np.stack([fftconvolve(x[c], ir[c])[: x.shape[1]] for c in range(2)])
    wet *= np.abs(x).max() / (np.abs(wet).max() + 1e-9)
    return (1 - mix) * x + mix * wet


def hit(buf, t0, g=1.0, strum=BELL):
    place(buf, thump(), t0, 0.55 * g)
    for i, n in enumerate(strum):
        place(buf, bell(hz(n)), t0 + 0.035 * i, 0.16 * g)
    place(buf, shimmer(), t0, 0.12 * g)


def fade(buf, t0, t1):
    i0, i1 = int(t0 * SR), int(t1 * SR)
    r = np.linspace(1, 0, i1 - i0)
    buf[:, i0:i1] *= (r * r * (3 - 2 * r))[None]
    buf[:, i1:] = 0


def finish(buf, peak_db=-4.0):
    buf = reverb(buf)
    buf = hp(buf, 30, 2)
    return buf * (10 ** (peak_db / 20) / np.abs(buf).max())


def intro():
    D = 8.0
    buf = np.zeros((2, int(SR * D)))
    place(buf, noise_sweep(1.05, 300, 5000), 0.0, 0.35)          # riser into the title
    hit(buf, 1.0)
    place(buf, pad(7.0, att=0.6, rel=2.4), 1.0, 0.22)
    place(buf, noise_sweep(0.6, 1200, 9000), 3.75, 0.12)          # air into the cards
    for i, n in enumerate(RUN):
        place(buf, pluck(hz(n)), 4.3 + 0.09 * i, 0.10)
    place(buf, shimmer(1.6), 4.3, 0.07)
    buf = finish(buf)
    fade(buf, 6.6, 8.0)
    return buf


def outro():
    D = 4.0
    buf = np.zeros((2, int(SR * D)))
    place(buf, noise_sweep(0.6, 400, 6000), 0.0, 0.3)
    hit(buf, 0.6, 1.1, strum=[57, 64, 69, 73, 76, 83])
    place(buf, pad(3.4, att=0.15, rel=1.8), 0.6, 0.2)
    buf = finish(buf)
    fade(buf, 3.0, 4.0)
    return buf


def logo(D, hits):
    buf = np.zeros((2, int(SR * D)))
    place(buf, noise_sweep(min(hits[0], 2.0), 250, 5000), max(0, hits[0] - 2.0), 0.35)
    for k, h in enumerate(hits):
        hit(buf, h, 1.0 if k == 0 else 1.15, strum=BELL if k == 0 else [57, 64, 69, 73, 76, 83])
        if k + 1 < len(hits):
            nxt = hits[k + 1]
            place(buf, pad(nxt - h + 0.6, att=0.8, rel=0.9), h, 0.2)
            place(buf, noise_sweep(1.2, 400, 7000), nxt - 1.2, 0.25)
        else:
            place(buf, pad(D - h, att=0.4, rel=2.0), h, 0.22)
    buf = finish(buf)
    fade(buf, D - 1.4, D)
    return buf


if __name__ == "__main__":
    kind, out = sys.argv[1], sys.argv[2]
    if kind == "intro":
        b = intro()
    elif kind == "outro":
        b = outro()
    else:
        b = logo(float(sys.argv[3]), [float(x) for x in sys.argv[4:]])
    sf.write(out, b.T.astype(np.float32), SR, subtype="FLOAT")
    print(out, b.shape[1] / SR, "s")
