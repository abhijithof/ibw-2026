"""Original, fully synthesized SFX bed for the IBW Main Day countdown (no samples, nothing licensed).

Timeline (matches CountdownScene: 25 fps, numbers every 1.0 s, 0 lands at 10.0 s, fade to black 11.12-12 s):
  0-10 s  ticks on every number, growing heavier and brighter; sub pulse fades in from 4 s
  2-10 s  A drone opening up + noise riser + rising tone; ticks go double time on 3, quad time on 1
  9.93 s  a split-second suck-out (silence) so the hit lands harder
  10.0 s  ZERO: sub boom + punch + crash shimmer + bright A-major chord, ringing out into the fade

Usage: python countdown_sfx.py out.wav
"""
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
DUR = 12.0
N = int(SR * DUR)
T = np.arange(N) / SR
ZERO = 10.0
rng = np.random.default_rng(2026)


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def place(buf, sig, t0, gain=1.0):
    i = int(round(t0 * SR))
    if i >= buf.shape[-1]:
        return
    k = min(sig.shape[-1], buf.shape[-1] - i)
    buf[..., i:i + k] += gain * sig[..., :k]


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, f1, f2, order=2):
    return sosfilt(butter(order, [f1, f2], "band", fs=SR, output="sos"), x)


def sweep_bp(x, f_start, f_end, q=1.2, block=256):
    """Band-pass whose centre glides exponentially (block-wise, filter state carried)."""
    out = np.zeros_like(x)
    zi = None
    nb = len(x) // block + 1
    for b in range(nb):
        s = x[b * block:(b + 1) * block]
        if not len(s):
            break
        fc = f_start * (f_end / f_start) ** (b / max(1, nb - 1))
        bw = fc / q
        sos = butter(1, [max(20, fc - bw / 2), min(SR / 2 - 100, fc + bw / 2)], "band", fs=SR, output="sos")
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        y, zi = sosfilt(sos, s, zi=zi)
        out[b * block:b * block + len(y)] = y
    return out


def saw(f, t, harmonics=40):
    """Band-limited saw (additive)."""
    y = np.zeros_like(t)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR
    for h in range(1, harmonics + 1):
        if np.max(f) * h > 16000:
            break
        y += np.sin(h * ph) / h
    return y * 0.55


def tick(intensity, pitch):
    """A clock 'tock': click transient + pitched body + low thump. intensity 0..1."""
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    click = hp(rng.standard_normal(n), 2500) * env_exp(n, 0.004)
    body = np.sin(2 * np.pi * pitch * t) * env_exp(n, 0.035) + 0.5 * np.sin(2 * np.pi * pitch * 2.01 * t) * env_exp(n, 0.02)
    f_th = 95 * np.exp(-t / 0.05) + 52
    thump = np.sin(2 * np.pi * np.cumsum(f_th) / SR) * env_exp(n, 0.09 + 0.08 * intensity)
    return 0.45 * click + 0.35 * body + (0.25 + 0.85 * intensity) * thump


def build():
    L = np.zeros(N)
    R = np.zeros(N)
    mono = np.zeros(N)

    # ---- ticks: on every number (10 .. 1)
    for k in range(10):
        x = k / 9
        s = tick(x ** 1.4, 900 * 2 ** (k / 12))          # creeps up a semitone a number
        place(mono, s, k * 1.0 + 0.005, 0.5 + 0.4 * x ** 1.2)
    # double time on 3 and 2, quad time on 1 (off-beat ticks lighter, panned for width)
    off = [7.5, 8.5] + [9.25, 9.5, 9.75]
    for j, t0 in enumerate(off):
        s = tick(0.25, 1500 + 80 * j)
        g = 0.22 + 0.06 * j
        side = 1 if j % 2 else -1
        place(L, s, t0, g * (1 - 0.35 * side))
        place(R, s, t0, g * (1 + 0.35 * side))

    # ---- sub heartbeat on each second from 4 s (number 6) up to 1
    for k in range(4, 10):
        n = int(0.5 * SR)
        t = np.arange(n) / SR
        f = 60 * np.exp(-t / 0.06) + 40
        beat = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.16)
        place(mono, beat, k + 0.005, 0.25 + 0.35 * (k - 4) / 5)

    # ---- drone: A1 + E2 saws, filter opening, swelling 1.5 -> 10 s
    d0, d1 = 1.5, ZERO
    m = (T >= d0) & (T < d1)
    td = T[m] - d0
    prog = td / (d1 - d0)
    for det, pan in ((-0.12, -0.6), (0.12, 0.6)):
        a = saw(55 * 2 ** (det / 12), td) + 0.6 * saw(82.41 * 2 ** (det / 12), td) + 0.35 * saw(110 * 2 ** (-det / 12), td)
        cut = 180 * (2400 / 180) ** prog                    # block-wise opening low-pass
        y = np.zeros_like(a)
        blk = 512
        zi = np.zeros((1, 2))
        for b in range(0, len(a), blk):
            sos = butter(2, cut[b], "low", fs=SR, output="sos")
            y[b:b + blk], zi = sosfilt(sos, a[b:b + blk], zi=zi)
        g = 0.04 + 0.17 * prog ** 2.2
        L[m] += y * g * (1 - 0.5 * pan)
        R[m] += y * g * (1 + 0.5 * pan)

    # ---- noise riser 4 -> 10 s (stereo-decorrelated), band sweeping up
    r0 = 4.0
    m = (T >= r0) & (T < ZERO)
    prog = (T[m] - r0) / (ZERO - r0)
    for ch in (L, R):
        nz = sweep_bp(rng.standard_normal(m.sum()), 300, 7000, q=1.6)
        ch[m] += nz * 0.62 * prog ** 3.2

    # ---- rising tone 5 -> 10 s: two-octave glide with speeding vibrato
    t0 = 5.0
    m = (T >= t0) & (T < ZERO)
    tt = T[m] - t0
    p = tt / (ZERO - t0)
    f = 220 * 4 ** (p ** 1.6)
    vib = 1 + 0.012 * np.sin(2 * np.pi * np.cumsum(3 + 14 * p) / SR)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    tone = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * 0.12 * p ** 2.5
    L[m] += tone
    R[m] += tone

    # ---- reverse-cymbal swell into zero
    n = int(1.4 * SR)
    sw = hp(rng.standard_normal((2, n)), 4000) * (np.linspace(0, 1, n) ** 3.5)
    place(L, sw[0], ZERO - 1.4, 0.3)
    place(R, sw[1], ZERO - 1.4, 0.3)

    # ---- suck-out: hard dip 70 ms before zero
    gap = np.ones(N)
    g0, g1 = int((ZERO - 0.075) * SR), int(ZERO * SR)
    gap[g0:g1] = 0.0
    ramp = int(0.006 * SR)
    gap[g0 - ramp:g0] = np.linspace(1, 0, ramp)
    for ch in (L, R, mono):
        ch *= gap
    pre_L, pre_R = L + mono, R + mono

    # ================= ZERO =================
    hL = np.zeros(N)
    hR = np.zeros(N)
    n = int(2.0 * SR)
    t = np.arange(n) / SR

    # sub boom: 120 -> 36 Hz drop, saturated
    f = 84 * np.exp(-t / 0.09) + 36
    boom = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * env_exp(n, 0.55)
    # punch
    punch = lp(rng.standard_normal(n), 3500) * env_exp(n, 0.025)
    # crash shimmer (stereo)
    crash = hp(rng.standard_normal((2, n)), 3800) * env_exp(n, 0.7) * (1 - env_exp(n, 0.004))
    # A-major chord: A2 E3 A3 C#4 E4 A4 C#5 E5, detuned saws, filter opening then settling
    notes = [110.0, 164.81, 220.0, 277.18, 329.63, 440.0, 554.37, 659.25]
    chordL = np.zeros(n)
    chordR = np.zeros(n)
    for i, fr in enumerate(notes):
        for det, side in ((-0.09, 0), (0.09, 1), (0.0, 2)):
            w = saw(fr * 2 ** (det / 12), t, harmonics=30)
            if side == 0:
                chordL += w
            elif side == 1:
                chordR += w
            else:
                chordL += 0.6 * w
                chordR += 0.6 * w
    cenv = (1 - env_exp(n, 0.008)) * (0.55 * env_exp(n, 0.35) + 0.45 * env_exp(n, 1.3))
    chordL = lp(chordL, 5200) * cenv / len(notes)
    chordR = lp(chordR, 5200) * cenv / len(notes)
    # sparkle: high bell arpeggio up A5 C#6 E6 A6
    spark = np.zeros(n)
    for j, fr in enumerate([880.0, 1108.73, 1318.51, 1760.0]):
        m2 = int(0.07 * j * SR)
        nn = n - m2
        tt = np.arange(nn) / SR
        b = (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(2 * np.pi * fr * 2.76 * tt)) * env_exp(nn, 0.6)
        spark[m2:] += b * 0.5

    place(hL, boom, ZERO, 1.3)
    place(hR, boom, ZERO, 1.3)
    place(hL, punch, ZERO, 0.6)
    place(hR, punch, ZERO, 0.6)
    place(hL, crash[0], ZERO, 0.42)
    place(hR, crash[1], ZERO, 0.42)
    place(hL, chordL, ZERO, 1.5)
    place(hR, chordR, ZERO, 1.5)
    place(hL, spark, ZERO + 0.02, 0.18)
    place(hR, spark, ZERO + 0.02, 0.18)

    # ---- reverb (synthetic plate IR) on everything, more on the hit
    ir_n = int(2.2 * SR)
    irL = lp(rng.standard_normal(ir_n), 7000) * env_exp(ir_n, 0.45)
    irR = lp(rng.standard_normal(ir_n), 7000) * env_exp(ir_n, 0.45)
    irL /= np.sqrt(np.sum(irL ** 2))
    irR /= np.sqrt(np.sum(irR ** 2))

    def verb(x, ir, amt):
        return x + amt * fftconvolve(hp(x, 200), ir)[:N]

    L = verb(pre_L, irL, 0.22) + verb(hL, irL, 0.45)
    R = verb(pre_R, irR, 0.22) + verb(hR, irR, 0.45)

    out = np.stack([L, R])
    # ride the fade to black: full until 11.0 s, silent by 11.96 s
    fade = np.ones(N)
    a, b = int(11.0 * SR), int(11.96 * SR)
    x = np.linspace(0, 1, b - a)
    fade[a:b] = 0.5 * (1 + np.cos(np.pi * x))
    fade[b:] = 0
    out *= fade
    out = hp(out, 25, order=2)                       # strip DC / rumble

    # soft limiter + normalise to -1 dBFS peak
    out /= np.max(np.abs(out))
    out = np.tanh(1.2 * out) / np.tanh(1.2)
    out *= 10 ** (-1.5 / 20) / np.max(np.abs(out))
    return out.T


if __name__ == "__main__":
    sf.write(sys.argv[1], build(), SR, subtype="PCM_24")
    print("wrote", sys.argv[1])
