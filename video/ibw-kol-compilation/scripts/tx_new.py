import os, sys, torch
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), "lib"))
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
for c in sys.argv[1:]:
    segs, info = m.transcribe(f"work/n_{c}.wav", word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    print("==", c, info.language)
    for s in segs:
        print(f"  {s.start:6.2f}-{s.end:6.2f} {s.text}")
        print("     " + " ".join(f"{w.word.strip()}[{w.start:.2f}-{w.end:.2f}]" for w in s.words))
    if info.language != "en":
        tr, _ = m.transcribe(f"work/n_{c}.wav", task="translate", vad_filter=True)
        for s in tr: print(f"   EN {s.start:6.2f}-{s.end:6.2f} {s.text}")
