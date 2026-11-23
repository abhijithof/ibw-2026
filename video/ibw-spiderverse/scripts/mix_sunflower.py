"""Soundtrack v2: Sunflower (Post Malone & Swae Lee), cut and mixed to the edit, with SFX.

Song placement: song 28.05s (downbeat where Swae's "Needless to say" + bass drop in) lands on
output 2.267s, the moment the intro portal sweeps past the lens. One continuous take of the
song from there, which puts the drum break under the sponsor windows and
"you're the sunflower" on her turn in front of the closing portal.

Stem tricks (Demucs htdemucs_ft stems in work/music/stems):
  intro   : only synth + vocals, through a low-pass that opens up into the drop
  end card: drums + bass cut on the beat, vocals + synth drift off through reverb and a closing filter
-> work/mix_sunflower.wav (loudness-normalised in encode)
"""
import wave
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import istft, stft

import sfx  # reuse the synth SFX (whoosh, boom, zap, reverb_tail)

WORK = Path(__file__).resolve().parent.parent / "work"
STEMS = WORK / "music/stems/htdemucs_ft/sunflower"
SR = 44100
FPS, PRE = 30, 14
DUR = (PRE + 1549 + 72) / FPS
DROP_SONG, DROP_OUT = 28.05, (PRE + 54) / FPS
OFF = DROP_SONG - DROP_OUT
END_CARD = 1559 / FPS
SWALLOW = (PRE + 1526 - 1) / FPS
N = int(DUR * SR)


def out_t(src_frame):
    return (PRE + src_frame - 1) / FPS


def seg(name):
    a, sr = sf.read(STEMS / f"{name}.wav", dtype="float32")
    assert sr == SR
    i = int(OFF * SR)
    x = a[i:i + N]
    if len(x) < N:
        x = np.vstack([x, np.zeros((N - len(x), 2), np.float32)])
    return x.astype(np.float64)


def sweep_lowpass(x, t0, t1, f0, f1, curve=2.0):
    """Time-varying low-pass (STFT mask) between t0..t1, cutoff f0 -> f1 (exponential).
    Outside the window the signal is untouched after t1 if f1 is high, or held at f1."""
    nper = 2048
    out = np.zeros_like(x)
    for ch in range(2):
        f, t, Z = stft(x[:, ch], SR, nperseg=nper, noverlap=nper * 3 // 4)
        k = np.clip((t - t0) / max(t1 - t0, 1e-6), 0, 1) ** curve
        fc = f0 * (f1 / f0) ** k
        mask = 1 / (1 + (f[:, None] / fc[None, :]) ** 6)
        _, y = istft(Z * mask, SR, nperseg=nper, noverlap=nper * 3 // 4)
        out[:, ch] = y[: len(x)]
    return out


def ramp(n, a, b):
    return np.linspace(a, b, n)[:, None]


def pan(x, p):
    """mono -> stereo, p in -1..1"""
    return np.stack([x * np.sqrt((1 - p) / 2), x * np.sqrt((1 + p) / 2)], 1) * 1.41


def buzz(dur=0.3):
    """LED screen power-on: mains hum harmonics + crackle."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    h = sum(np.sin(2 * np.pi * 50 * k * t) / k for k in range(1, 12))
    crackle = (np.random.default_rng(3).random(n) > 0.985) * np.random.default_rng(4).normal(0, 1, n)
    gate = (np.sin(2 * np.pi * 14 * t) > -0.3).astype(float)
    return (0.5 * h * gate + crackle) * sfx.env(n, 0.005, dur, 1.5)


def drone(dur):
    """portal hum: filtered noise with a slow wobble."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sfx.bp(np.random.default_rng(9).normal(0, 1, n), 80, 600)
    wob = 0.6 + 0.4 * np.sin(2 * np.pi * 3.3 * t)
    sub = np.sin(2 * np.pi * 41 * t)
    return (x * wob + 0.6 * sub) * np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.3)


def main():
    drums, bass, vocals, other = (seg(s) for s in ("drums", "bass", "vocals", "other"))
    i_drop = int(DROP_OUT * SR)
    i_card = int(END_CARD * SR)

    # ---- intro: synth + vocals only, muffled -> opening into the drop
    intro = other + vocals
    intro = sweep_lowpass(intro, 0.0, DROP_OUT, 350, 9000, curve=2.2)
    full = drums + bass + vocals + other
    music = full.copy()
    music[:i_drop] = intro[:i_drop] * ramp(i_drop, 0.35, 0.95)
    # tiny crossfade at the drop
    xf = int(0.012 * SR)
    music[i_drop:i_drop + xf] = intro[i_drop:i_drop + xf] * ramp(xf, 0.95, 0) + full[i_drop:i_drop + xf] * ramp(xf, 0, 1)

    # ---- end card: kill drums + bass on the beat, let the rest float away
    k = int(0.04 * SR)
    rhythm = drums + bass
    rhythm[i_card:i_card + k] *= ramp(k, 1, 0)
    rhythm[i_card + k:] = 0
    melodic = vocals + other
    melodic_tail = sweep_lowpass(melodic, END_CARD, DUR - 0.2, 16000, 900, curve=1.0)
    melodic[i_card:] = melodic_tail[i_card:]
    end_part = rhythm + melodic
    music[i_card:] = end_part[i_card:]
    verb = sfx.reverb_tail(vocals[i_card - int(1.3 * SR):i_card + int(1.2 * SR)] + other[i_card - int(1.3 * SR):i_card + int(1.2 * SR)] * 0.5, 2.5)
    j = i_card - int(1.3 * SR)
    music[j:j + len(verb)] += verb[: N - j] * 0.35
    fo = int(1.1 * SR)
    music[-fo:] *= ramp(fo, 1, 0) ** 2

    # ---- SFX bus
    fx = np.zeros((N, 2))
    duck = np.ones(N)

    def put(x, t, gain, p=0.0, duck_db=0.0, duck_len=0.35):
        i = int(t * SR)
        y = pan(x, p) if x.ndim == 1 else x
        j2 = min(N, i + len(y))
        if j2 > i:
            fx[i:j2] += y[: j2 - i] * gain
        if duck_db:
            dl = int(duck_len * SR)
            g = 10 ** (-duck_db / 20)
            env_ = 1 - (1 - g) * np.exp(-np.arange(dl) / (dl / 3))
            duck[i:i + dl] = np.minimum(duck[i:i + dl], env_[: max(0, min(dl, N - i))])

    # portal ignition + expansion + pass-through on the drop
    put(sfx.whoosh(0.55, True, 300, 9000), 0.0, 0.30)
    put(sfx.boom(1.4, 50), 0.0, 0.45)
    put(sfx.whoosh(1.5, True, 120, 6000), DROP_OUT - 1.45, 0.42)
    put(sfx.boom(1.6, 56), DROP_OUT, 0.55, duck_db=4, duck_len=0.5)
    put(sfx.zap(0.22), DROP_OUT + 0.02, 0.22, 0.3)
    # card entries, alternating sides; zaps sit under the music
    for k_, s in enumerate([75, 235, 475, 575, 736, 1062, 1186, 1348]):
        put(sfx.zap(0.14 + 0.03 * (k_ % 3)), out_t(s), 0.16, [-0.5, 0.5][k_ % 2])
    put(sfx.zap(0.2), out_t(195), 0.18, -0.3)  # title glitches out
    put(buzz(0.32), out_t(895), 0.10, -0.4)    # LED screen powers on
    put(sfx.zap(0.18), out_t(895) + 0.05, 0.14, -0.4)
    # closing portal
    put(sfx.boom(1.2, 62), out_t(1429), 0.35, duck_db=2.5)
    put(sfx.zap(0.25), out_t(1429), 0.2)
    put(drone(SWALLOW - out_t(1429) + 0.3), out_t(1429), 0.10)
    put(sfx.whoosh(1.1, True, 90, 8000), SWALLOW - 0.85, 0.48)
    put(sfx.boom(2.4, 44), END_CARD, 0.65, duck_db=3, duck_len=0.6)
    put(sfx.zap(0.3), END_CARD, 0.18)
    tail = sfx.reverb_tail(fx[int(END_CARD * SR):int((END_CARD + 0.5) * SR)], 2.0)
    j = int(END_CARD * SR)
    fx[j:j + len(tail)] += tail[: N - j] * 0.25

    mix = music * duck[:, None] * 0.82 + fx
    peak = np.abs(mix).max()
    mix = np.tanh(mix / max(peak, 1e-6) * 1.15) * 0.97
    w = wave.open(str(WORK / "mix_sunflower.wav"), "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()
    print(f"song {OFF:.3f}s -> {OFF + DUR:.3f}s | drop at {DROP_OUT:.3f}s | end card {END_CARD:.3f}s | peak {peak:.2f}")


if __name__ == "__main__":
    main()
