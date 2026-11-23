"""
IBW 2026 KOL compilation: edit decision list + music stem.

Writes:
  video/src/edl.json          timeline the Remotion comp reads (cuts, captions, name cards, sting, end card)
  video/public/audio/music.wav  "Feels Good" (David Fesliyan, fesliyanstudios.com) cut to picture:
                                build under the hook, drop on the IBW sting, ducked bed under voices,
                                the track's own outro phase-locked onto the end card.

Bite times are SOURCE seconds in the prepped clips (video/public/clips/<id>.mp4).
Cut points are snapped to the quietest 10 ms within +/-70 ms so words don't clip.
Captions: "*word*" = gradient highlight. Hindi bites carry hand-written English.

Run:  python scripts/edl.py
"""
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
CLIPS = ROOT / "video" / "public" / "clips"
WORK = ROOT / "work"
FPS = 30

# Name cards appear on each person's first bite. Leave name "" to skip the card.
PEOPLE = {
    "pratik":   {"name": "Pratik Gaikwad", "role": "Founder, Decrypt Zero · KOL Hack with Pratik"},
    "abhishek": {"name": "Abhishek", "role": "Share Vidya"},
    "abhijit":  {"name": "Abhijit Suryavanshi", "role": "Founder, CryptoKranti Academy"},
    "shyam":    {"name": "Shyam Sen", "role": "Crypto Shyam · Content Creator"},
    "kol491":   {"name": "", "role": ""},   # white tee, blinds background — name TBD
    "kol4274":  {"name": "", "role": ""},   # grey beard, "brooklyn" tee — name TBD
    "kol0354":  {"name": "", "role": ""},   # USPA striped tee, blue wall — name TBD
}

# (clip, from, to, [(t, caption), ...], extra)
BITES = [
    # ---- hook
    ("kol4274", 0.00, 4.56, [(0.00, "*India Blockchain Week*"), (1.10, "the event we wait for"), (3.40, "*all year long.*")], {"act": "hook"}),
    "STING",
    # ---- roll call
    ("pratik", 0.00, 5.24, [(0.00, "Hey everyone, this is *Pratik Gaikwad*,"), (2.60, "founder of Decrypt Zero"), (3.66, "and KOL Hack with Pratik.")], {}),
    ("abhishek", 0.00, 2.36, [(0.00, "Hey guys, *Abhishek* here"), (1.52, "from Share Vidya.")], {}),
    ("abhijit", 0.92, 9.84, [(0.92, "I'm *Abhijit Suryavanshi*,"), (2.24, "founder of CryptoKranti Academy."),
                             (4.00, "Super excited to be an"), (5.82, "*official KOL partner*"), (7.40, "at India Blockchain Week 2026.")], {}),
    ("shyam", 0.74, 5.12, [(0.74, "I'm *Shyam Sen*,"), (1.46, "also known as Crypto Shyam,"), (2.80, "a crypto content creator"), (3.94, "from Chhattisgarh, India.")], {}),
    ("shyam", 12.46, 14.12, [(12.46, "My mantra:"), (12.98, "first *learning*,"), (13.68, "then *earning*.")], {"punch": True}),
    ("kol0354", 0.62, 6.36, [(0.62, "Hello guys, I'm coming to"), (2.08, "*India's biggest* blockchain event,"), (4.36, "it's called"), (5.12, "*India Blockchain Week!*")], {}),
    # ---- why
    ("kol491", 0.00, 9.72, [(0.00, "In crypto and Web3,"), (1.06, "something new happens *every day*."), (3.66, "And I believe the easiest way"),
                            (5.86, "to understand it"), (7.00, "is to meet the people *building it*.")], {}),
    ("kol0354", 12.92, 15.54, [(12.92, "Here you'll meet"), (13.56, "*India's biggest* Web3 creators,")], {}),
    ("kol0354", 20.88, 23.58, [(20.88, "and your *favourite exchanges*"), (22.96, "will be here too!")], {"punch": True}),
    ("kol4274", 49.24, 57.04, [(49.24, "So if you want to build"), (50.56, "*something crazy* in blockchain,"), (52.64, "you should join"), (53.82, "*IBW 2026 Mumbai.*")], {}),
    ("kol491", 18.30, 20.26, [(18.30, "So *don't miss* this event!")], {}),
    # ---- see you there
    ("shyam", 29.24, 31.62, [(29.24, "Can't wait to be there."), (30.62, "See you in *Mumbai*.")], {}),
    ("abhijit", 15.28, 17.64, [(15.28, "See you in Mumbai on"), (16.42, "*November 1st and 2nd*.")], {}),
    ("kol4274", 62.14, 63.94, [(62.14, "I'm coming too."), (63.34, "*See you there!*")], {}),
    ("kol0354", 27.70, 29.44, [(27.70, "I'm so excited,"), (28.82, "*let's go!*")], {}),
    ("abhishek", 16.54, 20.08, [(16.54, "See you on"), (17.62, "*1st & 2nd November*"), (19.10, "at Fairmont Mumbai.")], {}),
    ("pratik", 17.06, 21.02, [(17.06, "See you all at *IBW 2026*."), (19.44, "Let's build the future *together*.")], {}),
    "END",
]

STING_S = 1.70
END_TAIL_S = 3.4          # end card keeps going this long after the music's final hit

# ---- music
TRACK = WORK / "music" / "417.mp3"
DROP = 21.39              # downbeat where the track drops
BAR = 4 * 60 / 107.666    # 2.229 s
OUTRO_HIT = 151.93        # last hit before the decay
SR = 48000
BED = 0.20                # gain under voices
LIFT = 0.80               # gain on sting / end card


def snap(clip, t, audio_cache={}):
    """Move a cut to the quietest 10 ms window within +/-70 ms."""
    if clip not in audio_cache:
        wav = WORK / f"n_{clip}.wav"
        if not wav.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(CLIPS / f"{clip}.mp4"), "-ac", "1", "-ar", "16000", str(wav)], check=True)
        audio_cache[clip] = sf.read(wav)[0]
    y = audio_cache[clip]
    sr, w = 16000, 160
    best, bt = 1e9, t
    for c in np.arange(t - 0.07, t + 0.0701, 0.01):
        i = int(c * sr)
        if i < 0 or i + w > len(y):
            continue
        e = float(np.mean(y[i:i + w] ** 2))
        if e < best:
            best, bt = e, c
    return round(float(bt), 3)


def cut(i, clip, a, dur):
    """Each bite gets its own file starting at 0 (Remotion's compositor stumbles seeking long sources under memory pressure)."""
    name = f"seg{i:02d}_{clip}.mp4"
    out = ROOT / "video" / "public" / "segs" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", str(CLIPS / f"{clip}.mp4"), "-frames:v", str(dur + 2),
                    "-t", f"{(dur + 2) / FPS:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-bf", "0", "-g", "15",
                    "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", str(out.with_suffix(".mov"))], check=True)
    return "segs/" + out.with_suffix(".mov").name


def build():
    segs, t = [], 0.0
    seen = set()
    sting_at = end_at = None
    for b in BITES:
        if b == "STING":
            sting_at = t
            segs.append({"kind": "sting", "start": round(t * FPS), "dur": round(STING_S * FPS)})
            t += STING_S
            continue
        if b == "END":
            end_at = t
            continue
        clip, a, z, caps, extra = b
        a, z = snap(clip, a), snap(clip, z)
        dur = round((z - a) * FPS)
        p = PEOPLE[clip]
        seg = {
            "kind": "clip", "clip": clip, "from": a, "to": z, "start": round(t * FPS), "dur": dur,
            "caps": [{"f": max(0, round((ct - a) * FPS)), "text": tx} for ct, tx in caps],
            "punch": bool(extra.get("punch")), "act": extra.get("act", ""),
        }
        seg["src"] = cut(len(segs), clip, a, dur)
        if clip not in seen and p["name"]:
            seg["card"] = p
        if p["name"]:
            seen.add(clip)
        segs.append(seg)
        t = (seg["start"] + dur) / FPS

    # music: main bed is phase-locked so DROP hits the sting; the outro copy is shifted by whole bars
    off1 = DROP - sting_at
    want_hit = end_at
    k = round(((OUTRO_HIT - want_hit) - off1) / BAR)
    off2 = off1 + k * BAR
    hit_at = OUTRO_HIT - off2
    total = hit_at + END_TAIL_S
    segs.append({"kind": "end", "start": round(end_at * FPS), "dur": round((total - end_at) * FPS), "hitF": round((hit_at - end_at) * FPS)})
    make_music(off1, off2, sting_at, end_at, total)

    out = {"fps": FPS, "duration": round(total * FPS), "segs": segs, "people": PEOPLE}
    (ROOT / "video" / "src" / "edl.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(f"timeline {total:.2f}s, sting @ {sting_at:.2f}s, end card @ {end_at:.2f}s, outro hit @ {hit_at:.2f}s")
    for s in segs:
        print(f"  {s['start']/FPS:6.2f} {s['dur']/FPS:5.2f}  {s['kind']:5} {s.get('clip','')} {s.get('from','')}-{s.get('to','')}")


def make_music(off1, off2, sting_at, end_at, total):
    wav = WORK / "music" / "417_48k.wav"
    if not wav.exists():
        # carve 1.5-3.5 kHz a little so voices sit on top
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(TRACK), "-af", "equalizer=f=2400:t=q:w=1.0:g=-4", "-ar", str(SR), "-ac", "2", str(wav)], check=True)
    y, _ = sf.read(wav)
    n = int(total * SR)
    tv = np.arange(n) / SR

    def take(off):
        idx = (tv + off) * SR
        i = np.clip(idx.astype(int), 0, len(y) - 1)
        seg = y[i]
        seg[(idx < 0) | (idx >= len(y))] = 0
        return seg

    a, b = take(off1), take(off2)
    xf_at = end_at - 4 * BAR          # switch to the outro copy a few bars before the end card
    xf = np.clip((tv - xf_at) / (BAR / 2), 0, 1)[:, None]
    m = a * (1 - xf) + b * xf

    # gain: bed under voices, lifted on the sting and the end card, smoothed
    g = np.full(n, BED)
    g[(tv >= sting_at - 0.05) & (tv < sting_at + STING_S)] = LIFT
    g[tv >= end_at - 0.1] = LIFT
    k = int(0.12 * SR)
    g = np.convolve(g, np.ones(k) / k, mode="same")
    g[: int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))
    fade = int(0.6 * SR)
    g[-fade:] *= np.linspace(1, 0, fade) ** 2
    m = m * g[:, None]
    out = ROOT / "video" / "public" / "audio" / "music.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, m.astype(np.float32), SR, subtype="FLOAT")


if __name__ == "__main__":
    build()
