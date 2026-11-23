import os, torch, sys
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), "lib"))
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
for i, a, b in [(2, 7.0, 29.5), (4, 36.0, 56.5)]:
    au = decode_audio(f"work/audio/a{i}.wav", 16000)[int(a*16000):int(b*16000)]
    segs, _ = m.transcribe(au, language="hi", word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    print("==", i)
    for s in segs:
        print(f"  {s.start+a:6.2f}-{s.end+a:6.2f} {s.text}")
        print("    " + " ".join(f"{w.word.strip()}[{w.start+a:.2f}]" for w in s.words))
