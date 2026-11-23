import os, sys, json, torch
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), "lib"))
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
e = json.load(open("video/src/edl.json"))
au = decode_audio("work/v2_final.wav", 16000)
for s in e["segs"]:
    if s["kind"] != "clip": continue
    a, b = s["start"] / 30, (s["start"] + s["dur"]) / 30
    segs, info = m.transcribe(au[int(a*16000):int(b*16000)], beam_size=5)
    print(f"{a:5.2f}-{b:5.2f} {s['clip']:9} [{info.language}] {' '.join(x.text.strip() for x in segs)}")
