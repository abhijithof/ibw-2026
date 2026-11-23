"""One-off: derive scripts/coldopen.py (Ashish episode) from the Sumit v3 cold open."""
s = open("../scripts/coldopen3.py", encoding="utf-8").read()
head_end = s.index("db = {")
new_head = '''"""Cold open for the Ashish Singhal (CoinSwitch) episode, same look as the Sumit v3 cold open: Nidhi's questions ->
Ashish's answers, animated push-in / push-back zooms, snap zooms with motion blur on every bite, impact punches on key
words, a crash zoom on the punchline, animated word-by-word captions, SFX from the Botanica pack / Downloads.
Voice = DeepFilterNet-denoised mics, levelled like the episode. Outputs out/coldopen_ashish*.mp4 + voice / SFX stems."""
import json, subprocess, os, re, math, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS, SR, W, H = 24, 48000, 1920, 1080
D = "C:/Users/USER/Downloads/Telegram Desktop/"
SRC = {"A": D + "riverside_ashish_singhal_co_raw_video_cfr_nidhi_tripathi's_st_0024.mp4",
       "N": D + "riverside_nidhi_raw-video-cfr_nidhi_tripathi's st_0025.mp4"}
FACE = {"A": (670, 330), "N": (650, 300)}          # zoom anchors in the 1280x720 source
FONT = ImageFont.truetype(os.path.expandvars(r"%LOCALAPPDATA%\\Microsoft\\Windows\\Fonts\\HelveticaNeueBold.otf"), 64)
RED = (211, 42, 48)
OUT = "out/coldopen_ashish"
CO = "work/co"
os.makedirs(CO, exist_ok=True)

# a/b: source range; who: whose mic/camera (other mic muted unless 'mute' given); cut: removed spans;
# video: [(from, to, track)] camera overrides; words: caption override [(text, src_t)]; hits: src times to punch;
# pop: cartoon pop; crash: crash zoom + vine boom (rewind=True adds a spinback into the bite)
BITES = [
    dict(a=817.20, b=823.92, who="A", cut=[(818.24, 818.90)], hits=[820.22],                   # father almost lost the house
         words=[("My", 817.30), ("father", 817.84), ("ended", 818.92), ("up", 819.12), ("almost", 819.38), ("losing", 819.64),
                ("our", 820.00), ("house", 820.22), ("because", 820.50), ("somebody", 820.82), ("advised", 821.50),
                ("him", 821.82), ("to", 822.12), ("invest", 822.56), ("in", 823.12), ("ULIPs.", 823.36)]),
    dict(a=1405.52, b=1411.80, who="A", cut=[(1406.60, 1407.50)], hits=[1408.16],             # crypto is very lonely
         words=[("Crypto", 1405.54), ("is", 1405.84), ("very", 1406.04), ("lonely.", 1406.18), ("You", 1407.56),
                ("get", 1407.92), ("beaten", 1408.16), ("down", 1408.42), ("every", 1408.74), ("single", 1409.00),
                ("day", 1409.38), ("by", 1409.66), ("one", 1409.90), ("thing", 1410.12), ("or", 1410.70), ("the", 1411.30),
                ("other.", 1411.46)]),
    dict(a=428.80, b=431.78, who="N", pop=[429.58]),                                           # what did the bad years teach you
    dict(a=472.42, b=477.04, who="A", hits=[475.90]),                                          # blaming the market / adapt
    dict(a=747.30, b=750.82, who="A", pop=[748.38]),                                           # 10x more products failed
    dict(a=1232.98, b=1240.06, who="A", cut=[(1235.68, 1236.20)], hits=[1239.04],             # the 10 crore figure
         words=[("Crypto", 1233.00), ("is", 1233.50), ("not", 1233.88), ("that", 1234.10), ("big", 1234.36), ("in", 1234.68),
                ("India,", 1234.80), ("although", 1235.10), ("people", 1235.32), ("quote", 1236.22), ("the", 1236.60),
                ("10", 1236.90), ("crore", 1237.42), ("figure,", 1237.86), ("which", 1238.26), ("I", 1238.82),
                ("don't", 1239.04), ("believe", 1239.34), ("are", 1239.48), ("correct.", 1239.68)]),
    dict(a=1157.42, b=1166.40, who="N", cut=[(1159.04, 1162.62)], pop=[1164.56],              # regulation question
         words=[("You've", 1157.48), ("also", 1157.92), ("said", 1158.14), ("that", 1158.36), ("India", 1158.52),
                ("needs", 1158.74), ("regulation", 1162.64), ("of", 1163.04), ("exchanges.", 1163.44), ("So", 1164.04),
                ("how", 1164.40), ("close", 1164.56), ("do", 1164.90), ("you", 1165.04), ("think", 1165.08), ("we", 1165.30),
                ("actually", 1165.46), ("are", 1165.72), ("to", 1165.96), ("this?", 1166.14)]),
    dict(a=1167.58, b=1172.80, who="AN", mute={"A": [(1172.42, 1173.0)], "N": [(1167.0, 1171.50)]},  # "say that again" + Nidhi laughs
         crash=1170.74, video=[(1172.34, 1172.80, "N")],
         words=[("So", 1167.64), ("I", 1167.84), ("think", 1168.34), ("every", 1168.64), ("year", 1168.92), ("I", 1169.28),
                ("say", 1169.46), ("one", 1169.66), ("and", 1169.90), ("a", 1170.06), ("half", 1170.16), ("years.", 1170.30),
                ("I", 1170.74), ("think", 1171.04), ("I'm", 1171.24), ("going", 1171.54), ("to", 1171.64), ("say", 1171.76),
                ("that", 1171.90), ("again.", 1172.06)]),
    dict(a=839.90, b=842.74, who="A",                                                          # ender / cliffhanger
         words=[("I'll", 839.95), ("tell", 840.43), ("you", 840.57), ("a", 840.67), ("story.", 840.75), ("I", 841.11),
                ("think", 841.23), ("I", 841.39), ("haven't", 841.61), ("told", 841.85), ("anyone", 842.03), ("that...", 842.37)]),
]

'''
body = s[head_end:]
R = [
    ('db = {"S": np.load("work/db_sumit.npy"), "N": np.load("work/db_nidhi.npy")}',
     'db = {"A": np.load("work/db_ashish.npy"), "N": np.load("work/db_nidhi.npy")}'),
    ('QUIET = {"S": -45, "N": -50}', 'QUIET = {"A": -42, "N": -44}'),
    ('for k, n in (("S", "sumit"), ("N", "nidhi"))}', 'for k, n in (("A", "ashish"), ("N", "nidhi"))}'),
    ('for k in "SN":', 'for k in "AN":'), ('for x in "SN")', 'for x in "AN")'), ('for trk in "SN"', 'for trk in "AN"'),
    ('# camera move per shot: Sumit alternates', '# camera move per shot: Ashish alternates'),
    ('print(f"cold open v3:', 'print(f"cold open:'),
    ('tr = {"S": sf.read("work/sumit48.wav", dtype="float32")[0], "N": sf.read("work/nidhi48.wav", dtype="float32")[0]}',
     'GAIN = {"A": 0.0, "N": 9.1}                               # dB, matches the episode\'s speaker levelling\n'
     'tr = {k: sf.read(f"work/{n}48_dn.wav", dtype="float32")[0] * np.float32(10 ** (GAIN[k] / 20)) for k, n in (("A", "ashish"), ("N", "nidhi"))}'),
    ('voice = np.concatenate(out) * 10 ** (11.9 / 20)          # same gain as the first cold open / episode (-17 LUFS)',
     '''voice = np.concatenate(out)
sf.write(f"{CO}/voice_raw.wav", voice, SR, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{CO}/voice_raw.wav", "-af",            # same chain as the episode
                "highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=15:release=250:knee=6", "-c:a", "pcm_f32le",
                f"{CO}/voice_comp.wav"], check=True)
_r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{CO}/voice_comp.wav", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_i = float(json.loads(_r[_r.rindex("{"):_r.rindex("}") + 1])["input_i"])
voice = sf.read(f"{CO}/voice_comp.wav", dtype="float32")[0] * np.float32(10 ** ((-16.5 - _i) / 20))
print(f"voice {_i:.1f} LUFS -> {-16.5 - _i:+.1f} dB")'''),
    ('    if "crash" in B: place(BOT', '    if B.get("rewind"): place(BOT'),
    ('p["trk"] == "S"', 'p["trk"] == "A"'),
    ('"work/co3/coldopen3.json"', 'f"{CO}/coldopen.json"'),
    ('f"work/co3/', 'f"{CO}/'), ('"work/co3/', 'f"{CO}/'),
]
for a, b in R:
    assert a in body, a
    body = body.replace(a, b)
open("scripts/coldopen.py", "w", encoding="utf-8").write(new_head + body)
