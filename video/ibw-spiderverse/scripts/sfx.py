"""Final soundtrack: original music delayed by the portal pre-roll, plus synthesized
Spider-Verse SFX (portal ignite/whoosh, glitch zaps on card hits, closing impact) and a
reverb tail so the music doesn't cut dead under the end card. -> work/mix.wav"""
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
SR = 44100
FPS = 30
PRE, NSRC, POST = 14, 1549, 72
DUR = (PRE + NSRC + POST) / FPS
rng = np.random.default_rng(7)


def read(p):
    w = wave.open(str(p))
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
    return a


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x, axis=0)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x, axis=0)


def env(n, a, d, shape=2.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.clip(t - a, 0, None) / d * shape)
    return e


def stereo(m, width=0.3):
    l = m
    r = np.roll(m, int(SR * 0.0013))
    return np.stack([l * (1 - width / 2) + r * width / 2, r * (1 - width / 2) + l * width / 2], 1)


def whoosh(dur, rise=True, lo=200, hi=6000):
    n = int(dur * SR)
    noise = rng.normal(0, 1, n)
    out = np.zeros(n)
    steps = 24
    for k in range(steps):
        a, b = k * n // steps, (k + 1) * n // steps
        f = k / (steps - 1)
        f = f if rise else 1 - f
        c = lo * (hi / lo) ** f
        out[a:b] = bp(noise[max(0, a - 2000):b], c * 0.7, min(c * 1.4, SR / 2 - 100))[-(b - a):]
    t = np.linspace(0, 1, n)
    amp = (np.sin(np.pi * t) ** 1.5) if True else 1
    return out * amp


def boom(dur=1.4, f0=58):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 1.6 * np.exp(-t * 18))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(n, 0.004, dur * 0.5, 2.5)
    click = lp(rng.normal(0, 1, n), 3000) * env(n, 0.001, 0.05, 3)
    return np.tanh((s + 0.35 * click) * 1.6)


def zap(dur=0.16):
    """digital glitch: bit-crushed squarey blips + noise grains."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    k = 0
    while k < n:
        seg = int(rng.uniform(0.008, 0.03) * SR)
        f = rng.choice([220, 440, 880, 1320, 1760, 2640])
        s = np.sign(np.sin(2 * np.pi * f * t[: min(seg, n - k)]))
        if rng.random() < 0.4:
            s = rng.normal(0, 1, len(s))
        out[k:k + len(s)] = s * rng.uniform(0.3, 1)
        k += seg
    q = 2 ** 4
    out = np.round(out * q) / q
    return bp(out, 300, 9000) * env(n, 0.002, dur, 1.5)


def place(buf, x, t, gain):
    i = int(t * SR)
    if x.ndim == 1:
        x = stereo(x)
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[: j - i] * gain


def reverb_tail(x, dur=2.6):
    """cheap stereo reverb: a few decaying comb taps on a lowpassed copy."""
    out = np.zeros((len(x) + int(dur * SR), 2))
    src = lp(x, 5000)
    for d, g in [(0.031, 0.5), (0.047, 0.45), (0.071, 0.4), (0.113, 0.35), (0.161, 0.3), (0.229, 0.25), (0.31, 0.2),
                 (0.43, 0.15), (0.6, 0.1), (0.85, 0.07)]:
        i = int(d * SR)
        out[i:i + len(x)] += src * g * np.array([1.0, 0.9]) if int(d * 1000) % 2 else src * g * np.array([0.9, 1.0])
    return out


def main():
    music = read(WORK / "audio.wav")
    if music.shape[1] == 1:
        music = np.repeat(music, 2, 1)
    N = int(DUR * SR)
    buf = np.zeros((N, 2))
    off = int(PRE / FPS * SR)
    m = music[: N - off].copy()
    # gentle fade on the last 0.25s of the music, plus a reverb tail from its final second
    fl = int(0.25 * SR)
    m[-fl:] *= np.linspace(1, 0, fl)[:, None]
    buf[off:off + len(m)] += m * 0.92
    last = music[-int(1.2 * SR):] * np.linspace(0.3, 1, int(1.2 * SR))[:, None]
    tail = reverb_tail(last)
    place(buf, tail, (off + len(music) - len(last)) / SR, 0.5)

    def at_src(n):  # source frame -> seconds on the output timeline
        return (PRE + n - 1) / FPS

    # intro portal: ignite + swell + pass-through
    place(buf, whoosh(0.5, True, 300, 8000), 0.0, 0.35)
    place(buf, boom(1.6, 52), 0.02, 0.55)
    place(buf, whoosh(1.4, True, 120, 5000), at_src(20) , 0.45)
    place(buf, boom(1.2, 64), at_src(55), 0.5)
    place(buf, zap(0.22), at_src(54), 0.35)
    # card entries
    for n in [67, 240, 470, 578, 745, 898, 1069, 1185, 1318]:
        place(buf, zap(rng.uniform(0.12, 0.2)), at_src(n), 0.22)
    # glitch hits
    for n in [196, 1452]:
        place(buf, zap(0.25), at_src(n), 0.3)
    # closing portal opens, then swallows the frame
    place(buf, boom(1.3, 60), at_src(1452), 0.45)
    place(buf, whoosh(0.9, True, 100, 7000), at_src(1520), 0.5)
    place(buf, boom(2.2, 46), at_src(1544), 0.7)
    place(buf, zap(0.3), at_src(1544), 0.3)

    peak = np.abs(buf).max()
    buf = np.tanh(buf / max(peak, 1) * 1.05) * 0.95
    fo = int(0.6 * SR)
    buf[-fo:] *= np.linspace(1, 0, fo)[:, None]
    w = wave.open(str(WORK / "mix.wav"), "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()
    print("mix", round(len(buf) / SR, 2), "s, peak", round(float(peak), 2))


if __name__ == "__main__":
    main()
