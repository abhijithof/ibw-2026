"""v2 edits on the user's hand-edited (Google Slides round-tripped) deck.
Never rebuild over it with build.py: this file carries the user's manual changes.

python -X utf8 edit_v2.py  ->  out/…(2026 UPDATED v2).pptx
- slide 5: IBW card large + highlighted, event logos, subheading; ETHGlobal = Nov 5–7 (ethglobal.com/events)
- slide 8: Binance centred alone; PwC (Knowledge Partner) + E-Sutra (Strategic Partner) row at the bottom
"""
import copy, os
from PIL import Image
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import bake

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src', 'user_v1.pptx')
OUT = os.path.join(ROOT, 'out', "Welcome to IBW2026 - Karthik's Opening Presentation (2026 UPDATED v2).pptx")
A = lambda *p: os.path.join(ROOT, 'assets', *p)
PX = 12700
def E(v): return Emu(int(round(v * PX)))
SEMI, REG = 'Jost SemiBold', 'Jost'
WHITE, GREY, DIM, CARD, BORDER = 'FFFFFF', 'B5B5B5', '8A8A8A', '111111', '595959'
SPECTRUM = ['47C4F2', 'A77BF3', 'F06BA8', 'F7C84A']
TEXT_BASE = os.path.join(ROOT, 'work', 'orig', 'ppt', 'media', 'image4.png')

prs = Presentation(SRC)

def text(slide, x, y, w, h, t, size=28, font=REG, color=WHITE, align='c', anchor='t', name=None):
    tb = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE}[anchor]
    p = tf.paragraphs[0]; p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER}[align]
    r = p.add_run(); r.text = t
    r.font.size = Pt(size); r.font.name = font; r.font.color.rgb = RGBColor.from_string(color)
    if name: tb.name = name
    return tb

def rrect(slide, x, y, w, h, radius=0.08, fill=CARD, line=BORDER, lw=1.5, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, E(x), E(y), E(w), E(h))
    s.adjustments[0] = radius
    s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line: s.line.color.rgb = RGBColor.from_string(line); s.line.width = Pt(lw)
    else: s.line.fill.background()
    s.shadow.inherit = False
    if name: s.name = name
    return s

def logo(slide, path, cx, cy, max_w, max_h, name=None):
    iw, ih = Image.open(path).size
    k = min(max_w / iw, max_h / ih); w, h = iw * k, ih * k
    p = slide.shapes.add_picture(path, E(cx - w / 2), E(cy - h / 2), E(w), E(h))
    if name: p.name = name
    return p

def trimmed(src, dst):
    out = A('events', dst)
    im = Image.open(src).convert('RGBA')
    im.crop(im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()).save(out)
    return out

def remove(sh): sh._element.getparent().remove(sh._element)

# ================================================================ slide 5
s = prs.slides[4]
shapes = list(s.shapes)
heading = next(sh for sh in shapes if sh.has_text_frame and 'WORLD COMES' in sh.text_frame.text)
side = next(sh for sh in shapes if sh.has_text_frame and 'SIDE EVENTS' in sh.text_frame.text)
for sh in shapes:                       # old 4-card row (y 447–653)
    if 440 <= sh.top / PX <= 600 and sh is not heading:
        remove(sh)

heading.top = E(140)
heading.text_frame.paragraphs[-1].runs[-1].text = 'THE WORLD COMES TO MUMBAI.'
text(s, 160, 335, 1600, 44, 'And it all starts here, with IBW.', size=34, color=GREY, name='Subheading')

# IBW hero card
X, Y, W, H = 75, 420, 620, 330
s.shapes.add_picture(TEXT_BASE, E(X - 60), E(Y + H - 40), E(W + 120), E((W + 120) * 0.148)).name = 'IBW glow'
rrect(s, X, Y, W, H, radius=0.08, fill='161616', line=None, name='IBW card')
png, pad = bake.grad_frame(W, H, round(0.08 * H, 2), 5, SPECTRUM)
s.shapes.add_picture(png, E(X - pad), E(Y - pad), E(W + 2 * pad), E(H + 2 * pad)).name = 'IBW card outline'
rrect(s, X + W / 2 - 100, Y - 22, 200, 44, radius=0.5, fill='FFFFFF', line=None, name='Starts here pill')
text(s, X + W / 2 - 100, Y - 22, 200, 44, 'STARTS HERE', size=20, font=SEMI, color='000000', anchor='m')
logo(s, A('logos', 'ibw2026_full.png'), X + W / 2, Y + 125, 330, 165, name='India Blockchain Week 2026 logo')
text(s, X, Y + 228, W, 46, 'NOV 1–2  ·  FAIRMONT MUMBAI', size=34, font=SEMI)
text(s, X, Y + 278, W, 30, 'IBW2026 Conference', size=22, color=GREY)

# the rest of the week
SOL = trimmed(A('events', 'solana_mark.png'), 'solana_mark_t.png')
DEV = trimmed(A('events', 'devcon8_light.png'), 'devcon8_t.png')
ETH = A('events', 'ethglobal_white.png')
events = [('NOV 2', 'Solana Summit India', SOL, 200, 78),
          ('NOV 3–6', 'Devcon 8 · Jio World Centre', DEV, 250, 100),
          ('NOV 5–7', 'ETHGlobal Mumbai · Hackathon', ETH, 250, 62)]
cw, ch, cy = 360, 260, 455
for i, (d, n, lg, mw, mh) in enumerate(events):
    x = 735 + i * (cw + 30)
    rrect(s, x, cy, cw, ch, radius=0.08, name=f'{n} card')
    logo(s, lg, x + cw / 2, cy + 82, mw, mh, name=f'{n} logo')
    text(s, x, cy + 150, cw, 40, d, size=30, font=SEMI)
    text(s, x, cy + 196, cw, 30, n, size=21, color=GREY)

side.top = E(800)
s.notes_slide.notes_text_frame.text = """This year is special for another reason. This week, the world comes to Mumbai, and it all starts here, with IBW.

We open the week today and tomorrow. Solana Summit India is on the 2nd. Devcon, Ethereum's flagship conference, runs from the 3rd to the 6th at Jio World Centre, and ETHGlobal's Mumbai hackathon runs from the 5th to the 7th. Around all of that, there are 90-plus side events.

That's a rare concentration of global builders, capital, technology and ideas in one city in one week. And it starts right here, in this room.

[Dates checked 2026-10-31: Devcon Nov 3–6 (Ethereum Foundation), ETHGlobal Mumbai Nov 5–7 (ethglobal.com/events), Solana Summit India Nov 2.]"""

# ================================================================ slide 8
s = prs.slides[7]
sh = {x.shape_id: x for x in s.shapes}
by_text = lambda t: next(x for x in s.shapes if x.has_text_frame and x.text_frame.text.strip() == t)
title_lbl, know_lbl = by_text('TITLE SPONSOR'), by_text('KNOWLEDGE PARTNER')
pics = [x for x in s.shapes if x.shape_type == 13]
binance = next(p for p in pics if abs(p.top / PX - 262) < 3 and p.left / PX < 600)
pwc = next(p for p in pics if p.left / PX > 1100 and p.top / PX < 300)

# Binance alone, centred
title_lbl.left = E(960 - title_lbl.width / PX / 2); title_lbl.top = E(205)
binance.left = E(960 - binance.width / PX / 2); binance.top = E(243)
# pull the tiers up to make room for the partner row
shift = {'PLATINUM': -30, 'GOLD': -42, 'SILVER': -54, 'BRONZE': -66}
rows = []
for name, dy in shift.items():
    lbl = by_text(name); y0 = lbl.top / PX
    rows.append((y0, dy))
rows.sort()
def dy_for(y):
    d = 0
    for y0, dy in rows:
        if y >= y0 - 5: d = dy
    return d
for x in list(s.shapes):
    y = x.top / PX
    if y >= 390 and x is not pwc and x is not know_lbl:
        x.top = E(y + dy_for(y))
# partner row
ROW_LBL, ROW_C = 925, 990
know_lbl.left = E(680 - 250); know_lbl.top = E(ROW_LBL); know_lbl.width = E(500)
strat = copy.deepcopy(know_lbl._element); know_lbl._element.addnext(strat)
strat_lbl = next(x for x in s.shapes if x._element is strat)
strat_lbl.left = E(1240 - 250)
for r in strat_lbl.text_frame.paragraphs[0].runs[1:]: r.text = ''
strat_lbl.text_frame.paragraphs[0].runs[0].text = 'STRATEGIC PARTNER'
k = 72 / (pwc.height / PX)
pwc.width = E(pwc.width / PX * k); pwc.height = E(72)
pwc.left = E(680 - pwc.width / PX / 2); pwc.top = E(ROW_C - 36)
ES = trimmed(r'C:\Users\USER\ibw-reel-generator\assets\forum\esutra.png', 'esutra_t.png')
logo(s, ES, 1240, ROW_C, 340, 64, name='E-Sutra')
s.notes_slide.notes_text_frame.text = s.notes_slide.notes_text_frame.text.replace(
    'and to PwC, our special partner.',
    'to PwC, our knowledge partner; and to E-Sutra, our strategic partner for the Institutional Forum.')

bake.close()
prs.save(OUT)
print('saved', OUT)
