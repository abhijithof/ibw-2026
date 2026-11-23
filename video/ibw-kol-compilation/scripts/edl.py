"""
IBW 2026 KOL compilation v2: short cut (<30 s), 3:4, techno bed, beat-locked cuts.
(v1, the 78 s 9:16 cut, lives in scripts/edl_v1_long.py)

Writes:
  video/public/segs/v2_*.mov     each bite pre-cut and cropped to the picture area (1080x1240), face kept in frame
  video/src/edl.json             timeline the Remotion comp reads
  video/public/audio/music.wav   "Paranoia Dance" (Steve Oxen, fesliyanstudios.com): low-passed under the hook,
                                 opens on the first cut, low-passes out under the logo

Bite times are SOURCE seconds in the prepped clips. Only whole sentences, so no line ends mid-thought.
Each bite's tail runs a little past the last word, then out to the next beat of the music if the speaker
stays quiet that long.

Run:  python scripts/edl.py
"""
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parent.parent
CLIPS = ROOT / "video" / "public" / "clips"
WORK = ROOT / "work"
FPS = 30
W, PIC_H = 1080, 1240          # picture area; the caption band sits under it (canvas 1080x1440)
FACE_Y = 0.42                  # face centre lands at this fraction of the picture height

# (clip, in, out, limit, [(t, caption), ...], {optional: y0 crop override})   all source seconds.
# in/out were read off the voice energy envelope (Whisper word times run up to 0.3 s off on these clips);
# out = last word's real end + a short tail, limit = just before the next word (beat holds never pass it).
BITES = [
    ("kol4274", 0.00, 4.66, 4.76, [(0.00, "India Blockchain Week,"), (1.10, "the event we wait for"), (3.40, "all year long.")]),
    ("kol0354", 1.30, 4.25, 4.27, [(1.30, "I'm coming to India's"), (2.74, "biggest blockchain event.")]),
    ("abhijit", 6.02, 10.08, 10.15, [(6.02, "Official KOL partner"), (7.40, "at India Blockchain Week 2026.")]),
    # her own IBW banner overlay fades out low in frame until ~9.9 s: crop high + zoom so it never shows
    ("kol5756", 8.80, 11.56, 11.74, [(8.80, "I'm super excited,"), (10.10, "and I'm coming to meet you all!")], {"y0": 0, "zoom": 1.12}),
    ("kol0483", 9.98, 12.84, 12.88, [(9.98, "I'll be there, you'll be there,"), (11.55, "it's going to be a lot of fun!")]),
    ("kol491", 27.45, 29.30, 29.32, [(27.45, "And you must come too!")]),
    ("abhishek", 17.06, 20.38, 20.49, [(17.06, "See you on 1st & 2nd November"), (19.10, "at Fairmont Mumbai.")]),
    ("shyam", 30.80, 31.88, 31.94, [(30.80, "See you in Mumbai.")]),
    ("pratik", 19.40, 21.45, 22.10, [(19.40, "Let's build the future together.")]),
]
END_S = 1.6

# ---- music
TRACK = WORK / "music" / "2909.mp3"
SECTION = 34.5             # full-energy section; lands on the first cut
SR = 48000
BED = 0.21
LIFT = 0.75
MAX_BEAT_HOLD = 0.42


def beat_grid():
    import librosa
    y, sr = sf.read(WORK / "music" / "2909.wav")
    _, b = librosa.beat.beat_track(y=y, sr=sr, units="time")
    d = b[np.argmin(np.abs(b - SECTION))]
    period = float(np.median(np.diff(b)))
    return float(d), period


_det = None
def face_crop_y(clip, t):
    global _det
    if _det is None:
        _det = cv2.FaceDetectorYN.create(str(ROOT / "models" / "yunet.onnx"), "", (1080, 1920), 0.4)
    tmp = WORK / "facecheck.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(CLIPS / f"{clip}.mp4"), "-frames:v", "1", str(tmp)], check=True)
    _, faces = _det.detect(cv2.imread(str(tmp)))
    cy = faces[0][1] + faces[0][3] / 2 if faces is not None else 760
    return int(np.clip(cy - FACE_Y * PIC_H, 0, 1920 - PIC_H))


def cut(i, clip, a, dur, y0):
    out = ROOT / "video" / "public" / "segs" / f"v2_{i:02d}_{clip}.mov"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", str(CLIPS / f"{clip}.mp4"), "-frames:v", str(dur + 2),
                    "-t", f"{(dur + 2) / FPS:.3f}", "-vf", f"crop={W}:{PIC_H}:0:{y0}", "-c:v", "libx264", "-crf", "14", "-preset", "medium",
                    "-bf", "0", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", str(out)], check=True)
    return "segs/" + out.name


def build():
    downbeat, period = beat_grid()
    segs, t = [], 0.0
    grid0 = None
    for i, bite in enumerate(BITES):
        clip, a, end, cap, caps = bite[:5]
        opt = bite[5] if len(bite) > 5 else {}
        length = end - a
        if grid0 is not None:
            cut_t = t + length
            nb = grid0 + np.ceil((cut_t - grid0) / period - 1e-6) * period
            if nb - cut_t <= MAX_BEAT_HOLD and a + (nb - t) <= cap:
                length = nb - t
        dur = round(length * FPS)
        if grid0 is None:                              # first cut defines the beat grid (the drop lands on it)
            grid0 = dur / FPS
        y0 = opt.get("y0", face_crop_y(clip, a + length / 2))
        segs.append({
            "kind": "clip", "clip": clip, "from": round(a, 3), "start": round(t * FPS), "dur": dur, "src": cut(i, clip, a, dur, y0),
            "caps": [{"f": max(0, round((ct - a) * FPS)), "text": tx} for ct, tx in caps],
            "zoom": opt.get("zoom", 1.0),
        })
        t = (round(t * FPS) + dur) / FPS
    end_at = t
    total = grid0 + np.ceil((end_at + END_S - grid0) / period) * period
    segs.append({"kind": "end", "start": round(end_at * FPS), "dur": round((total - end_at) * FPS)})
    make_music(downbeat - grid0, grid0, end_at, total)
    out = {"fps": FPS, "duration": round(total * FPS), "picH": PIC_H, "segs": segs}
    (ROOT / "video" / "src" / "edl.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(f"timeline {total:.2f}s  drop @ {grid0:.2f}s  logo @ {end_at:.2f}s  beat {period:.4f}s")
    for s in segs:
        print(f"  {s['start']/FPS:6.2f} {s['dur']/FPS:5.2f}  {s['kind']:4} {s.get('clip','')} {s.get('from','')}")


def make_music(off, drop_at, end_at, total):
    wav = WORK / "music" / "2909_48k.wav"
    if not wav.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(TRACK), "-af", "equalizer=f=2400:t=q:w=1.0:g=-4", "-ar", str(SR), "-ac", "2", str(wav)], check=True)
    y, _ = sf.read(wav)
    n = int(total * SR)
    tv = np.arange(n) / SR
    idx = np.clip(((tv + off) * SR).astype(int), 0, len(y) - 1)
    dry = y[idx]
    wet = sosfiltfilt(butter(4, 380, "low", fs=SR, output="sos"), dry, axis=0) * 1.6
    # filtered under the hook -> snaps open on the drop; filters back down under the logo
    mixw = np.where(tv < drop_at, 1.0, 0.0)
    mixw = np.maximum(mixw, np.clip((tv - end_at) / 0.9, 0, 1))
    k = int(0.03 * SR)
    mixw = np.convolve(mixw, np.ones(k) / k, mode="same")
    m = dry * (1 - mixw)[:, None] + wet * mixw[:, None]
    g = np.full(n, BED)
    g[tv < drop_at] = 0.30            # the filtered intro carries less energy, keep it audible
    g[tv >= end_at] = LIFT
    k = int(0.06 * SR)
    g = np.convolve(g, np.ones(k) / k, mode="same")
    g[: int(0.03 * SR)] *= np.linspace(0, 1, int(0.03 * SR))
    fade = int(0.7 * SR)
    g[-fade:] *= np.linspace(1, 0, fade) ** 2
    out = ROOT / "video" / "public" / "audio" / "music.wav"
    sf.write(out, (m * g[:, None]).astype(np.float32), SR, subtype="FLOAT")


if __name__ == "__main__":
    build()
