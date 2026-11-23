p='scripts/render2.py'; s=open(p,encoding='utf-8').read()

# 1) question card graphic
s=s.replace('''# ------------------------------------------------------------------ face tracking''','''QUESTIONS = json.load(open(ROOT / "configs/questions.json", encoding="utf-8"))
_qcache = {}


def question_card(num):
    """Interviewer has no mic: the question is shown as text on a semi-transparent panel (same card in every video)."""
    if num in _qcache:
        return _qcache[num]
    from PIL import ImageDraw, ImageFilter
    text = QUESTIONS[str(num)]
    f = G.font(46, 520)
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if f.getlength(t) > 1120 and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    lab = R.text_img(f"QUESTION {num:02d}", 20, 560, fill=(255, 255, 255, 190), track=4)
    lab = lab.crop(lab.getbbox())
    lh = 60
    tw = int(max(f.getlength(l) for l in lines))
    px, py = 56, 38
    w = max(tw, lab.width) + 2 * px
    h = py + lab.height + 22 + lh * len(lines) - 8 + py
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], 20, fill=255)
    panel = np.zeros((h, w, 4), np.uint8); panel[..., :3] = (10, 8, 24)
    panel[..., 3] = (np.array(m) * 0.62).astype(np.uint8)
    card.alpha_composite(Image.fromarray(panel))
    card.alpha_composite(lab, ((w - lab.width) // 2, py))
    d = ImageDraw.Draw(card)
    y0 = py + lab.height + 22
    for i, l in enumerate(lines):
        d.text((w / 2, y0 + i * lh), l, font=f, fill=(255, 255, 255, 255), anchor="ma")
    _qcache[num] = card
    return card


# ------------------------------------------------------------------ face tracking''')

# 2) audio: Q segments get room tone instead of the (mic-less) interviewer
s=s.replace('''def build_audio(cfg, edl, out_wav):
    sr = 48000''','''def room_tone(x, sr, a, b, n):
    """n samples of looped room tone from x[a:b] with 80 ms crossfades."""
    src = x[int(a * sr):int(b * sr)].copy()
    xf = int(0.08 * sr)
    out = np.zeros(n + len(src), np.float32)
    pos = 0
    r = np.linspace(0, 1, xf, dtype=np.float32)
    while pos < n:
        piece = src.copy()
        piece[:xf] *= r; piece[-xf:] *= r[::-1]
        out[pos:pos + len(piece)] += piece
        pos += len(piece) - xf
    return out[:n]


def build_audio(cfg, edl, out_wav):
    sr = 48000''')
s=s.replace('''        sp = srcs[key]
        s0 = int(a * sr) - xf // 2
        seg = sp[max(0, s0):s0 + n + xf].copy()
        if s0 < 0:
            seg = np.concatenate([np.zeros(-s0, np.float32), seg])
        seg = np.pad(seg, (0, n + xf - len(seg))) * (10 ** (gain / 20))''','''        sp = srcs[key]
        mode = edl[i][3]
        if mode == "Q":
            ra, rb = cfg["roomtone"][key]
            seg = room_tone(sp, sr, ra, rb, n + xf)
        else:
            s0 = int(a * sr) - xf // 2
            seg = sp[max(0, s0):s0 + n + xf].copy()
            if s0 < 0:
                seg = np.concatenate([np.zeros(-s0, np.float32), seg])
            seg = np.pad(seg, (0, n + xf - len(seg))) * (10 ** (gain / 20))''')

# 3) video: card on Q segments
s=s.replace('''    def body(frame, key, ts, mode):
        if mode == "P":''','''    def body(frame, key, ts, mode, seg=None):
        if mode == "Q" and seg:
            qa, qb, qn = seg
            qc = question_card(int(qn))
            k = G.ramp(ts, qa + 0.15, qa + 0.5)
            fo = 1 - G.ramp(ts, qb - 0.3, qb)
            R.over(frame, bug, 58, 46, 0.95)
            R.over(frame, qc, (W - qc.width) / 2, H - R.NC_MARGIN - qc.height + 14 * (1 - k), k * fo)
            return frame
        if mode == "P":''')
s=s.replace('''            last = body(fr, key, ts, mode)''','''            last = body(fr, key, ts, mode, (a, b, _g) if mode == "Q" else None)''')
s=s.replace('''    for key, a, b, mode, _ in edl:
        n = int(round((b - a) * FPS))''','''    for key, a, b, mode, _g in edl:
        n = int(round((b - a) * FPS))''')
open(p,'w',encoding='utf-8').write(s)
print(s.count('mode == "Q"'))

import json
QS = {"mahalakshmi": {0: ["A", 2.30, 6.00, "Q", 1], 3: ["A", 33.20, 38.20, "Q", 2], 6: ["B", 34.50, 38.55, "Q", 3], 8: ["B", 44.30, 47.30, "Q", 4]},
      "adithya": {0: ["C", 7.60, 11.35, "Q", 1], 2: ["C", 25.40, 30.50, "Q", 2], 5: ["C", 57.55, 62.15, "Q", 3], 8: ["C", 80.60, 83.90, "Q", 4]}}
RT = {"mahalakshmi": {"A": [29.1, 30.3], "B": [29.7, 32.2]}, "adithya": {"C": [56.5, 57.65]}}
for n, qs in QS.items():
    f = f"configs/{n}.json"; c = json.load(open(f, encoding="utf-8"))
    for i, e in qs.items():
        assert c["edl"][i][3] == "W" and c["edl"][i][4] != 0, (n, i, c["edl"][i])
        c["edl"][i] = e
    c["captions"] = [x for x in c["captions"] if x[4] != "q"]
    c["roomtone"] = RT[n]
    if n == "adithya":
        c["logo"] = "C:/Users/USER/ibw-interview-sekar/assets/starkware.png"; c["logo_h"] = 34
        c["out"] = "C:/Users/USER/Downloads/IBW2026_Adithya_Starkware_Interview.mp4"
    json.dump(c, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(n, [e for e in c["edl"] if e[3] == "Q"])
