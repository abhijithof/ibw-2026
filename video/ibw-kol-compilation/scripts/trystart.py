"""Transcribe candidate (in, out) windows of a prepped clip to find clean cut points.
Edit CASES and run: python -I scripts/trystart.py"""
import os, sys, torch
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), "lib"))
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
CASES = [  # clip, language, [(in, out), ...]
    ("kol5756", "hi", [(8.56, 11.56), (8.80, 11.56)]),
    ("kol0483", "hi", [(9.66, 12.84), (9.98, 12.84), (9.98, 12.70)]),
    ("abhijit", "en", [(5.94, 10.08), (6.02, 10.08)]),
    ("shyam", "en", [(30.66, 31.88), (30.80, 31.88)]),
]
for clip, lang, wins in CASES:
    au = decode_audio(f"work/n_{clip}.wav", 16000)
    for a, b in wins:
        segs, _ = m.transcribe(au[int(a*16000):int(b*16000)], language=lang, beam_size=5)
        print(clip, a, b, "|", " ".join(s.text.strip() for s in segs))
