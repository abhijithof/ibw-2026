exec(open(r"C:/Users/USER/multilang-edit/scripts/cuda.py").read())
import sys, subprocess; sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cuda", compute_type="float16")
for trk, a, b, lang, prompt in [("sumit", 249.4, 254.0, "en", "Crypto is a very, very, very dynamic, volatile industry."),
                                ("sumit", 764.0, 769.5, "en", "Hinglish. The idea to build business is not just about ek app bana li."),
                                ("sumit", 764.0, 769.5, "hi", None),
                                ("nidhi", 249.0, 259.0, "en", None), ("nidhi", 1221.0, 1227.5, "en", None)]:
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(a),"-to",str(b),"-i",f"work/{trk}48.wav","-ar","16000","work/c.wav"],check=True)
    segs,_ = m.transcribe("work/c.wav", language=lang, word_timestamps=True, initial_prompt=prompt, vad_filter=False)
    print(trk, a, lang, "|", " ".join(f"{a+w.start:.2f}{w.word}" for s in segs for w in s.words))
