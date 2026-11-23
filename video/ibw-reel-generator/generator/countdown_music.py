"""IBW 2026 music countdown (user 11-01): black -> pulsing horizontal IBW logo from the 20 s drop ->
10..0 countdown from the 41.6 s drop (beat matched, last three on half the spacing) -> the IBW logo
animation (plate 0..227) on the final drop. Times measured from the track (librosa beats + band onsets).

    python generator/countdown_music.py stills [n,n,..]   # preview frames at 1/4 size (cwd)
    python generator/countdown_music.py final OUT.mov     # full-size ProRes 422 HQ with the track
"""
import math
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, r"C:\Users\USER\ibw-reel-generator\generator")
import engine as E  # noqa: E402

FPS = 25
TRACK = r"C:\Users\USER\Downloads\lnplusmusic-suspense-tension-suspenseful-tense-323181.mp3"
LOGO = r"C:\Users\USER\ibw-reel-generator\assets\forum\logo-colored.png"

T1 = 20.48                      # first drop: the logo comes in
BREAK = 39.69                   # the music falls away to silence
D = 41.64                       # the drop: 10
B0, BEAT = 42.044, 0.6          # grid of the last section (hats/kicks), 100 bpm
END = B0 + 16 * BEAT            # 51.644: the final drop -> 0 + logo animation
# kicks in the pulse section (time, strength), detected from the 20-150 Hz band
KICKS = [(20.47, 0.97), (20.8, 0.48), (21.06, 0.19), (21.69, 0.42), (22.0, 0.15), (22.88, 0.2), (23.16, 0.19),
         (24.07, 0.19), (24.37, 0.41), (24.68, 0.31), (24.98, 0.48), (25.3, 0.45), (25.56, 0.49), (25.94, 0.46),
         (26.48, 0.5), (26.79, 0.16), (27.07, 0.21), (27.38, 0.5), (27.68, 0.51), (28.01, 0.36), (28.29, 1.0),
         (28.6, 0.22), (29.08, 0.52), (29.39, 0.45), (30.11, 0.56), (30.37, 0.25), (30.74, 0.46), (31.3, 0.5),
         (31.56, 0.11), (31.87, 0.19), (32.21, 0.14), (32.48, 0.41), (32.79, 0.43), (33.09, 0.43), (33.39, 0.18),
         (33.68, 0.7), (34.0, 0.23), (34.28, 0.49), (34.57, 0.42), (34.89, 0.6), (35.18, 0.42), (35.54, 0.31),
         (35.79, 0.13), (36.09, 0.55), (36.35, 0.29), (36.68, 0.3), (36.99, 0.35), (37.28, 0.31), (37.58, 0.63),
         (37.87, 0.9), (38.28, 0.3), (38.78, 0.58), (39.29, 0.72), (39.55, 0.29)]
SWEEPS = [T1 + 8 * 0.6 * i for i in range(4)]          # a light sweep across the logo each 8-beat phrase

# countdown: (number, start time); 10 on the drop, 9..4 every two beats, 3 2 1 every beat, 0 on the final drop
COUNTS = [(10, D)] + [(9 - i, B0 + BEAT * (1 + 2 * i)) for i in range(6)] + \
         [(3, B0 + 13 * BEAT), (2, B0 + 14 * BEAT), (1, B0 + 15 * BEAT), (0, END)]
PLATE_LEN = 228
N_END = round(END * FPS)
FRAMES = N_END + PLATE_LEN
OUT_FADE = 22


def fr(t):
    return int(round(t * FPS))


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def add(frame, rgb, cx, cy, s, gain):
    """Additive premultiplied rgb (float 0..1) into a float frame (0..255), centred, scaled by s."""
    if gain <= 0.002:
        return
    Hh, Ww = frame.shape[:2]
    h, w = rgb.shape[:2]
    ox, oy = cx - s * w / 2, cy - s * h / 2
    x0, y0 = max(0, int(ox) - 2), max(0, int(oy) - 2)
    x1, y1 = min(Ww, int(ox + s * w) + 3), min(Hh, int(oy + s * h) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    M = np.float32([[s, 0, ox - x0], [0, s, oy - y0]])
    lay = cv2.warpAffine(rgb, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    frame[y0:y1, x0:x1] += lay * (255 * gain)


def over_f(frame, spr, cx, cy, s, op, bright=1.0):
    """Premultiplied RGBA over a float frame (0..255)."""
    Hh, Ww = frame.shape[:2]
    h, w = spr.shape[:2]
    ox, oy = cx - s * w / 2, cy - s * h / 2
    x0, y0 = max(0, int(ox) - 2), max(0, int(oy) - 2)
    x1, y1 = min(Ww, int(ox + s * w) + 3), min(Hh, int(oy + s * h) + 3)
    M = np.float32([[s, 0, ox - x0], [0, s, oy - y0]])
    lay = cv2.warpAffine(spr, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC).clip(0, 1)
    reg = frame[y0:y1, x0:x1]
    reg *= 1 - lay[..., 3:4] * op
    reg += lay[..., :3] * (255 * op * bright)


class Film:
    def __init__(self, scale):
        self.scale = scale
        self.w, self.h = round(E.W * scale), round(E.H * scale)
        sp = E.premul_sprite(LOGO, 1.0)
        k = 0.42 * E.W * scale / sp.shape[1]
        sp = cv2.resize(sp, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        pad = int(max(0.35 * sp.shape[0], 270 * scale))    # room for the widest blur (3 sigma)
        self.logo = cv2.copyMakeBorder(sp, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
        a = self.logo[..., 3]
        # glow: the logo's colours (and a white core) blurred wide
        g = self.logo[..., :3] * 0.6 + a[..., None] * 0.4
        self.glow = cv2.GaussianBlur(g, (0, 0), max(1.0, 46 * scale))
        # a light wave: the logo's colours blurred past any letter shape, swelling out on the kicks
        self.wave = cv2.GaussianBlur(g, (0, 0), max(1.0, 80 * scale))
        self.wave *= 1.0 / max(1e-6, self.wave.max())
        self.alpha = a
        self.xs = np.arange(self.logo.shape[1], dtype=np.float32)[None, :]
        self.ys = np.arange(self.logo.shape[0], dtype=np.float32)[:, None]
        self.nums = {k: E.number_sprite(str(k), scale) for k in range(11)}
        self.bands = E.LoopScene({"pattern": True}, scale)

    # ------------------------------------------------------------ envelopes (time in s)
    @staticmethod
    def pulse(t, decay=0.24, strong_only=False):
        p = 0.0
        for tk, a in KICKS:
            if tk - 0.5 / FPS <= t < tk + 6 * decay:
                if strong_only and a < 0.4:
                    continue
                p += min(1.0, 0.25 + 1.1 * a) * math.exp(-max(0.0, t - tk) / decay)
        return min(1.4, p)

    @staticmethod
    def base(t):
        """The logo's resting strength: faint at the first drop, full by the build's peak."""
        u = (t - T1) / (37.9 - T1)
        return 0.16 + 0.84 * ease(u) ** 0.8

    @staticmethod
    def breakdown(t):
        """1 until the break, then down to 0 with the music by 41.45."""
        return 1 - ease((t - BREAK) / (41.45 - BREAK))

    # ------------------------------------------------------------ sections
    def pulse_frame(self, n, bands):
        t = n / FPS
        f = np.zeros((self.h, self.w, 3), np.float32)
        brk = self.breakdown(t)
        p = self.pulse(t)
        # bands creep in under the logo as the music builds, and breathe on the kicks
        bop = (0.05 + 0.25 * ease((t - T1) / (39.0 - T1))) * (1 + 0.9 * p) * brk
        bop *= ease((t - T1) / 0.6) if t < T1 + 0.6 else 1
        f += bands.astype(np.float32) * bop
        cx, cy = self.w / 2, self.h / 2
        b = self.base(t) * brk
        zoom = 1 + 0.06 * ease((t - BREAK) / (41.45 - BREAK))     # drifts closer in the break
        # entry: on the drop the logo flashes in faint
        if t < T1 + 0.08:
            b *= 0
        s = zoom * (1 + 0.022 * min(1.0, p))
        # echoes: a copy grows out of the logo on each strong kick and fades
        for tk, a in KICKS:
            u = (t - tk) / 0.95
            if 0 <= u < 1 and a >= 0.4:
                add(f, self.wave, cx, cy, s * (1 + 0.35 * (1 - (1 - u) ** 2)), 0.45 * min(1, a + 0.2) * (1 - u) ** 2 * brk
                    * (0.4 + 0.6 * self.base(t)))
        add(f, self.glow, cx, cy, s, (0.16 * b + 0.55 * p * (0.35 + 0.65 * self.base(t))) * brk)
        over_f(f, self.logo, cx, cy, s, min(1.0, b * (1 + 0.55 * p)), 1 + 0.35 * p * brk)
        # light sweep across the logo
        for t0 in SWEEPS:
            u = (t - t0) / 1.3
            if 0 <= u < 1:
                lw = self.logo.shape[1]
                xc = -0.15 * lw + u * 1.3 * lw
                band = np.exp(-((self.xs + 0.35 * self.ys - xc) / (0.05 * lw)) ** 2)
                spr = (self.alpha * band)[..., None] * np.float32([1, 1, 1])
                add(f, spr, cx, cy, s, 0.9 * math.sin(math.pi * u) * max(0.35, self.base(t)) * brk)
        return f

    def count_at(self, n):
        cur = None
        for i, (k, t0) in enumerate(COUNTS[:-1]):
            if fr(t0) <= n:
                cur = (k, fr(t0), fr(COUNTS[i + 1][1]))
        return cur

    def countdown_frame(self, n, bands):
        f = bands.astype(np.float32)
        k, s0, s1 = self.count_at(n)
        t, dur = n - s0, s1 - s0
        # every beat of the last section lifts the bands a touch
        tb = (n - fr(B0)) % 15 if n >= fr(B0) else n - fr(D)
        lift = 1 + 0.14 * math.exp(-tb / 3) + 0.35 * math.exp(-t / 2.5)
        f *= lift
        if k == 10:                                            # the drop: a white flash
            f += 255 * 0.45 * math.exp(-t / 2.4)
        half = dur <= 15
        pop = 0.24 if (k == 10 or half) else 0.14
        settle = 5 if half else 8
        sc = 1 + pop * (1 - min(1.0, t / settle)) ** 3
        op = 0.85 if t == 0 else 1.0
        out = 2 if half else 4
        if t > dur - 1 - out:
            o = ease((t - (dur - 1 - out)) / out)
            op *= 1 - o
            sc *= 1 - 0.07 * o
        # the off-beat between two numbers nudges the number
        if not half and k != 10 and t >= 15:
            sc *= 1 + 0.025 * math.exp(-(t - 15) / 3)
        if k == 10 and n >= fr(B0):                         # the first beat after the drop
            sc *= 1 + 0.025 * math.exp(-(n - fr(B0)) / 3)
        # 3 2 1: the frame closes in a little each time
        if half:
            f *= 1 + 0.06 * (3 - k)
        over_f(f, self.nums[k], self.w / 2, self.h / 2, sc / (1 + E.CD_POP), op)
        return f

    def plate_frame(self, n, plate):
        f = plate.astype(np.float32)
        t = n - N_END
        if t < 14:                                            # 0 bursts out as the animation starts
            u = t / 14
            over_f(f, self.nums[0], self.w / 2, self.h / 2, (1.0 + 0.5 * u ** 0.7) / (1 + E.CD_POP),
                   (1 - u) ** 1.5)
            f += 255 * 0.35 * math.exp(-t / 2.5)
        fade = 1 - ease((n - (FRAMES - OUT_FADE)) / (OUT_FADE - 1))
        return f * fade

    # ------------------------------------------------------------ stream
    def band_stream(self):
        while True:
            yield from self.bands.stream(self.w, self.h)

    def stream(self, only=None):
        bands = self.band_stream()
        plates = None
        n_t1, n_d = fr(T1), fr(D)
        black = np.zeros((self.h, self.w, 3), np.uint8)
        for n in range(FRAMES):
            if n < n_t1:
                yield n, black
                continue
            if n < N_END:
                bg = next(bands)
                if only is not None and n not in only:
                    continue
                f = self.pulse_frame(n, bg) if n < n_d else self.countdown_frame(n, bg)
            else:
                plates = plates or E.decode(E.PLATES["standard"], 0, PLATE_LEN, self.w, self.h)
                f = self.plate_frame(n, next(plates))
            if only is not None and n not in only:
                continue
            yield n, np.clip(f + 0.5, 0, 255).astype(np.uint8)


def stills():
    film = Film(0.25)
    want = {int(x) for x in sys.argv[2].split(",")} if len(sys.argv) > 2 else {fr(T1) + 1, fr(T1) + 6, fr(23.0), fr(28.29), fr(28.29) + 8, fr(30.11), fr(34.89) + 15, fr(37.87),
            fr(40.6), fr(D), fr(D) + 6, fr(44.5), fr(B0 + 13 * BEAT) + 1, fr(B0 + 15 * BEAT) + 3, N_END, N_END + 5,
            N_END + 80, N_END + 180}
    for n, f in film.stream(only=want):
        if n in want:
            cv2.imwrite(f"still_{n:04d}.png", cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
            print("still", n, f"{n / FPS:.2f}s", flush=True)
        if n >= max(want):
            break


def final(out):
    film = Film(1.0)
    dur = FRAMES / FPS
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{film.w}x{film.h}", "-r", str(FPS), "-i", "-", "-i", TRACK,
                            "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{dur:.3f}",
                            *E.FORMATS["prores"]["v"], "-c:a", "pcm_s24le", "-ar", "48000", out],
                           stdin=subprocess.PIPE)
    for n, f in film.stream():
        enc.stdin.write(f.tobytes())
        if n % 100 == 0:
            print("frame", n, "/", FRAMES, flush=True)
    enc.stdin.close()
    enc.wait()
    print("done", enc.returncode, out)


if __name__ == "__main__":
    if sys.argv[1] == "stills":
        stills()
    else:
        final(sys.argv[2])
