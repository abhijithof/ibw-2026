"""Build the IBW2026 opening deck on top of the 2025 template.

python -X utf8 build.py  ->  out/Welcome to IBW2026 - Karthik's Opening Presentation (2026).pptx

Keeps the original master (aurora background, Jost, Hosted By HE), swaps the
master logo to IBW 2026, keeps + edits the cover and the closing logo slide,
and rebuilds everything in between from the 9-slide narrative on old slide 13.
All numbers are from the IBW site / final agenda as of 2026-10-30 (see README).
"""
import copy, json, os, sys
import bake
from PIL import Image
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.opc.packuri import PackURI

ROOT = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(ROOT, 'assets', *p)
SRC = os.path.join(ROOT, 'src', 'original.pptx')
OUT = os.path.join(ROOT, 'out', "Welcome to IBW2026 - Karthik's Opening Presentation (2026).pptx")
MEDIA = os.path.join(ROOT, 'work', 'orig', 'ppt', 'media')

PX = 12700                      # 1 unit = 1 pt; canvas is 1920 x 1080
def E(v): return Emu(int(round(v * PX)))

SEMI, REG = 'Jost SemiBold', 'Jost'
WHITE, GREY, DIM = 'FFFFFF', 'B5B5B5', '8A8A8A'
CARD, BORDER = '111111', '595959'
SPECTRUM = ['47C4F2', 'A77BF3', 'F06BA8', 'F7C84A']     # IBW gem colours
IIF_GOLD, FAF_RED = 'C8A86B', 'E5484D'

# 'marker' build: gradient text drawn solid magenta so make.py can measure where
# PowerPoint puts it; 'final' build: gradient text replaced by baked images.
MODE = sys.argv[1] if len(sys.argv) > 1 else 'final'
GRAD = []                                    # gradient text runs (for make.py)
BOXES = {}
if MODE == 'marker':
    OUT = os.path.join(ROOT, 'out', '_marker.pptx')

prs = Presentation(SRC)
layout = prs.slide_layouts[0]

# ---------------------------------------------------------------- helpers
def set_fill(el_parent, hex_):
    pass

def grad_xml(colors, ang=0, alphas=None):
    stops = ''.join(
        f'<a:gs pos="{int(i * 100000 / (len(colors) - 1))}"><a:srgbClr val="{c}">'
        + (f'<a:alpha val="{alphas[i]}"/>' if alphas else '') + '</a:srgbClr></a:gs>'
        for i, c in enumerate(colors))
    return etree.fromstring(
        f'<a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" rotWithShape="1">'
        f'<a:gsLst>{stops}</a:gsLst><a:lin ang="{ang * 60000}" scaled="0"/></a:gradFill>')

def text(slide, x, y, w, h, paras, size=28, font=REG, color=WHITE, align='l',
         anchor='t', spacing=None, name=None, space_after=0):
    """paras: str | list of paragraphs; a paragraph is str or list of runs;
    a run is str or dict(t=, size=, font=, color=, grad=[...])."""
    tb = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    if name: tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[align]
        if spacing: p.line_spacing = spacing
        if space_after: p.space_after = Pt(space_after)
        runs = para if isinstance(para, list) else [para]
        for r in runs:
            if isinstance(r, str): r = {'t': r}
            if r.get('grad'):                         # user: headline text stays live + white
                r = dict(r, color=WHITE); r.pop('grad')   # (Google Slides can't do gradient text)
            run = p.add_run()
            run.text = r['t']
            f = run.font
            f.size = Pt(r.get('size', size))
            f.name = r.get('font', font)
            f.color.rgb = RGBColor.from_string(r.get('color', color))
            if r.get('grad'):
                rPr = run._r.get_or_add_rPr()
                sf = rPr.find(qn('a:solidFill'))
                sf.addprevious(grad_xml(r['grad']))
                rPr.remove(sf)
    if not tb.text_frame.text.strip():
        tb._element.getparent().remove(tb._element); return None
    return tb

def rrect(slide, x, y, w, h, radius=0.06, fill=CARD, line=BORDER, lw=1.5, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, E(x), E(y), E(w), E(h))
    s.adjustments[0] = radius
    if fill:
        s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = RGBColor.from_string(line); s.line.width = Pt(lw)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name: s.name = name
    s.text_frame.text = ''
    return s

def grad_line(shape, colors, lw=3):
    """Gradient outline as a baked PNG on top of the shape (Google Slides drops gradient lines)."""
    shape.line.fill.background()
    x, y, w, h = (v / PX for v in (shape.left, shape.top, shape.width, shape.height))
    r = shape.adjustments[0] * min(w, h)
    png, pad = bake.grad_frame(round(w, 2), round(h, 2), round(r, 2), lw, colors)
    sl = shape.part.slide
    sl.shapes.add_picture(png, E(x - pad), E(y - pad), E(w + 2 * pad), E(h + 2 * pad)).name = (shape.name or '') + ' outline'

def pic(slide, path, x, y, w=None, h=None, fit='contain', align='c', name=None, round_=None):
    """contain: fit inside box (w,h), aligned; cover: fill box and crop."""
    iw, ih = Image.open(path).size
    if fit == 'cover':
        p = slide.shapes.add_picture(path, E(x), E(y), E(w), E(h))
        box, img = w / h, iw / ih
        if img > box:
            c = (1 - box / img) / 2; p.crop_left = p.crop_right = c
        else:
            c = (1 - img / box) / 2; p.crop_top = c * 0.6; p.crop_bottom = c * 1.4 if c * 1.4 < 1 else c
    else:
        s = min(w / iw, h / ih) if (w and h) else (w / iw if w else h / ih)
        pw, ph = iw * s, ih * s
        px = x + {'l': 0, 'c': ((w or pw) - pw) / 2, 'r': (w or pw) - pw}[align]
        py = y + ((h or ph) - ph) / 2
        p = slide.shapes.add_picture(path, E(px), E(py), E(pw), E(ph))
    if round_:
        g = p._element.spPr.find(qn('a:prstGeom'))
        g.set('prst', 'roundRect')
        av = g.find(qn('a:avLst'))
        av.append(etree.fromstring(
            f'<a:gd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="adj" fmla="val {int(round_ * 100000)}"/>'))
    if name: p.name = name
    return p

def shade(slide, x, y, w, h, radius=0.04, top_alpha=0, bottom_alpha=92000, ang=90):
    """dark gradient overlay over a photo, transparent at top."""
    s = rrect(slide, x, y, w, h, radius=radius, fill='000000', line=None)
    spPr = s._element.spPr
    sf = spPr.find(qn('a:solidFill'))
    sf.addprevious(grad_xml(['000000', '000000', '000000'], ang=ang,
                            alphas=[top_alpha, int(bottom_alpha * 0.55), bottom_alpha]))
    spPr.remove(sf)
    s.name = 'Photo shade'
    return s

TEXT_BASE = os.path.join(MEDIA, 'image4.png')    # the glow bar under titles
def title(slide, t, y=60):
    text(slide, 390.6, y, 1138.8, 75, t, size=48, font=SEMI, align='c', name='Title')
    slide.shapes.add_picture(TEXT_BASE, E(525.6), E(y + 76), E(868.9), E(128.6)).name = 'Title glow'

def new_slide(notes):
    s = prs.slides.add_slide(layout)
    for ph in list(s.placeholders): ph._element.getparent().remove(ph._element)
    s.notes_slide.notes_text_frame.text = notes
    return s

def set_notes(slide, notes):
    slide.notes_slide.notes_text_frame.text = notes

BOOST = {'limocoin.png': 1.25}
def logo_row(slide, items, y, h_row, area, max_h, max_w, gap, x0=60, x1=1860, name=''):
    """items: list of png paths; equal-area sizing, one centred row."""
    sizes = []
    for f in items:
        iw, ih = Image.open(f).size; a = iw / ih
        k = BOOST.get(os.path.basename(f), 1.0)
        hh = min((area / a) ** 0.5, max_h) * k; ww = hh * a
        if ww > max_w: ww = max_w; hh = ww / a
        sizes.append((ww, hh))
    total = sum(w for w, _ in sizes) + gap * (len(items) - 1)
    x = x0 + ((x1 - x0) - total) / 2
    for f, (w, hh) in zip(items, sizes):
        p = slide.shapes.add_picture(f, E(x), E(y + (h_row - hh) / 2), E(w), E(hh))
        p.name = name + os.path.basename(f)
        x += w + gap
    return total

def logo_grid(slide, items, x, y, w, h, cols, area, max_h, max_w):
    rows = (len(items) + cols - 1) // cols
    cw, ch = w / cols, h / rows
    for i, f in enumerate(items):
        r, c = divmod(i, cols)
        n_in_row = min(cols, len(items) - r * cols)
        off = (cols - n_in_row) * cw / 2            # centre a short last row
        iw, ih = Image.open(f).size; a = iw / ih
        hh = min((area / a) ** 0.5, max_h); ww = hh * a
        if ww > max_w: ww = max_w; hh = ww / a
        cx = x + off + c * cw + cw / 2; cy = y + r * ch + ch / 2
        slide.shapes.add_picture(f, E(cx - ww / 2), E(cy - hh / 2), E(ww), E(hh)).name = os.path.basename(f)

def swap_image(pic_shape, path):
    rid = pic_shape._element.blipFill.find(qn('a:blip')).get(qn('r:embed'))
    part = pic_shape.part.related_part(rid)
    part._blob = open(path, 'rb').read()

# ------------------------------------------------- prepared images (downscaled)
os.makedirs(A('deck'), exist_ok=True)
def prep(src, dst, max_w, fmt=None):
    out = A('deck', dst)
    im = Image.open(src)
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    if dst.endswith('.jpg'): im.convert('RGB').save(out, quality=88)
    else: im.save(out, optimize=True)
    return out

LOBBY = prep(A('maps', 'lobby_level.png'), 'lobby_level.png', 3000)
GT = prep(A('maps', 'grand_terminus.png'), 'grand_terminus.png', 1500)
P2023 = prep(os.path.join(MEDIA, 'image31.jpg'), 'ibw2023.jpg', 1600)
P2024 = prep(os.path.join(MEDIA, 'image34.jpg'), 'ibw2024.jpg', 1600)
P2025 = prep(A('photos', 'attendees.jpg'), 'ibw2025.jpg', 1600)
P2025B = prep(A('photos', 'speakers.jpg'), 'ibw2025_panel.jpg', 1800)
PMUM = prep(A('photos', 'mumbai-gateway.jpg'), 'mumbai_gateway.jpg', 1360)
PSEA = prep(A('photos', 'mumbai-sea-link.jpg'), 'mumbai_sea_link.jpg', 2528)

roster = json.load(open(A('png', 'roster.json'), encoding='utf8'))
L = lambda tier: [e[3] for e in roster[tier]]

# ------------------------------------------------- master logo -> IBW 2026
master = prs.slide_master
for sh in master.shapes:
    if sh.name == 'Google Shape;12;p1':           # IBW 2025 CONFERENCE lockup
        swap_image(sh, A('logos', 'ibw2026_conference.png'))
        w = sh.width; sh.height = Emu(int(w * 741 / 2048)); sh.top = Emu(int(sh.top - (sh.height - 1096973) / 2))

# ------------------------------------------------- remove old slides 2-11 and 13
keep = {0, 11}
sldIdLst = prs.slides._sldIdLst
for i, sldId in reversed(list(enumerate(list(sldIdLst)))):
    if i not in keep:
        prs.part.drop_rel(sldId.rId); sldIdLst.remove(sldId)
cover, closing = prs.slides[0], prs.slides[1]
closing.part.partname = PackURI('/ppt/slides/slide999.xml')

# ------------------------------------------------- 1. cover (edit in place)
for sh in cover.shapes[0].shapes[0].shapes:
    if sh.has_text_frame and 'DECEMBER' in sh.text_frame.text:
        r = sh.text_frame.paragraphs[0].runs
        r[0].text = '1–2 NOVEMBER · MUMBAI'
        for extra in r[1:]: extra.text = ''
set_notes(cover, """[Walk-on / holding slide. Karthik Selvaraj, Head of Events & Operations, Hashed Emergent. Slot 10:30–10:45, Binance Stage.]

Good morning, everybody, and welcome to India Blockchain Week 2026!

My name is Karthik. I lead events and operations at Hashed Emergent, the team that hosts IBW. Thank you for being here on time on a Sunday morning.

[Click]""")

# ------------------------------------------------- 2. the opening statement
s = new_slide("""[Pause. Let the line land before speaking.]

For years, we've talked about the potential of blockchain. But potential alone doesn't build an industry. People do. Builders do. Institutions do.

And that's why we're all here, in Mumbai, this morning.""")
s.shapes.add_picture(TEXT_BASE, E(380), E(720), E(1160), E(172)).name = 'Glow'
text(s, 160, 330, 1600, 300, [
    [{'t': 'INDIA IS NOT WAITING'}], [{'t': 'FOR THE FUTURE.'}]],
    size=104, font=SEMI, align='c', spacing=0.95, name='Statement line 1')
text(s, 160, 590, 1600, 140, [[{'t': 'WE’RE BUILDING IT.', 'grad': SPECTRUM}]],
     size=104, font=SEMI, align='c', name='Statement line 2')

# ------------------------------------------------- 3. the reality
s = new_slide("""[The most important slide. Say it plainly.]

Let's be honest about the last few years. This industry has been through volatility, setbacks, collapses and long stretches of regulatory uncertainty.

The hype brought a lot of people here. Many of them left. But a lot of people in this room kept building, through all of it.

That's who IBW is for. The hype brought us here. The work is what takes us forward.""")
text(s, 160, 300, 1600, 140, 'THE HYPE BROUGHT US HERE.', size=92, font=SEMI, color='6E6E6E', align='c')
text(s, 160, 440, 1600, 140, [[{'t': 'THE WORK TAKES US FORWARD.', 'grad': SPECTRUM}]], size=92, font=SEMI, align='c')
s.shapes.add_picture(TEXT_BASE, E(380), E(585), E(1160), E(172)).name = 'Glow'
text(s, 260, 730, 1400, 120,
     ['To everyone who kept building through the volatility, the setbacks and the uncertainty:', 'this week is for you.'],
     size=30, color=GREY, align='c', spacing=1.15)

# ------------------------------------------------- 4. the journey
s = new_slide("""Before we look ahead, a quick show of hands: how many of you have been to an IBW conference before? [Pause.] Thank you for coming back. And to everyone here for the first time, welcome.

IBW started in Bangalore in 2023 with 2,500 people. It grew to 3,500 in 2024 and to 4,000 last year, again in Bangalore.

This year, for our fourth edition, we've moved to Mumbai, India's financial capital, closer to capital, to institutions and to the conversations shaping the next phase.

The numbers grew every year, but what we're proudest of is the community and the trust behind them. We went from a community gathering to a place where the whole ecosystem converges.""")
title(s, 'FROM COMMUNITY TO CONVERGENCE')
cards = [
    ('2023', 'BANGALORE', P2023, [('2,500+', 'Attendees'), ('135', 'Speakers'), ('34', 'Sponsors')]),
    ('2024', 'BANGALORE', P2024, [('3,500+', 'Attendees'), ('108', 'Speakers'), ('40', 'Sponsors')]),
    ('2025', 'BANGALORE', P2025, [('4,000', 'Attendees'), ('103', 'Speakers'), ('33', 'Sponsors')]),
    ('2026', 'MUMBAI', PMUM, [('130+', 'Speakers'), ('3', 'Stages'), ('2', 'Days')]),
]
cw, gap, x0, y0, ch = 420, 30, 75, 230, 730
for i, (yr, city, photo, stats) in enumerate(cards):
    x = x0 + i * (cw + gap)
    s.shapes.add_picture(bake.photo(photo, cw, ch, radius=0.05 * cw, shade=(.15, .52, .95)),
                         E(x), E(y0), E(cw), E(ch)).name = f'{yr} photo'
    frame = rrect(s, x, y0, cw, ch, radius=0.05, fill=None, line=BORDER, lw=1.5, name=f'{yr} frame')
    if yr == '2026':
        grad_line(frame, SPECTRUM, lw=4)
        rrect(s, x + 28, y0 + 28, 150, 40, radius=0.5, fill='FFFFFF', line=None, name='Now pill')
        text(s, x + 28, y0 + 28, 150, 40, '4TH EDITION', size=17, font=SEMI, color='000000', align='c', anchor='m')
    text(s, x + 32, y0 + ch - 290, cw - 64, 90,
         [[{'t': yr, 'grad': SPECTRUM} if yr == '2026' else {'t': yr}]], size=80, font=SEMI)
    text(s, x + 34, y0 + ch - 196, cw - 64, 30, city, size=22, font=SEMI, color=GREY)
    cols_w = [150, 103, 103]
    sx = x + 32
    for j, (v, lab) in enumerate(stats):
        text(s, sx, y0 + ch - 140, cols_w[j], 50, v, size=34, font=SEMI)
        text(s, sx, y0 + ch - 86, cols_w[j], 30, lab, size=20, color=GREY)
        sx += cols_w[j]

# ------------------------------------------------- 5. the moment: Mumbai week
s = new_slide("""This year is special for another reason. This week, the world comes to Mumbai.

IBW opens the week today and tomorrow. Solana Summit India is on the 2nd. Devcon, Ethereum's flagship conference, runs from the 3rd to the 6th, and ETHGlobal's hackathon follows from the 6th to the 8th. Around all of that, there are 90-plus side events.

That's a rare concentration of global builders, capital, technology and ideas in one city in one week. And it starts right here, in this room.

[Fact-check before going live: ETHGlobal Mumbai dates. Devcon Nov 3–6 and Solana Summit India Nov 2 confirmed online. Every IBW pass also unlocked a $99 Devcon ticket.]""")
s.shapes.add_picture(bake.photo(PSEA, 1920, 390, fade_top=0.6, bias=0.5, k=1.3),
                     E(0), E(690), E(1920), E(390)).name = 'Mumbai sea link'
text(s, 160, 175, 1600, 230, [['THIS WEEK,'], [{'t': 'THE WORLD COMES TO MUMBAI.', 'grad': SPECTRUM}]],
     size=76, font=SEMI, align='c', spacing=1.0)
events = [('NOV 1–2', 'IBW2026', 'Conference · Fairmont Mumbai', True),
          ('NOV 2', 'SOLANA SUMMIT', 'India', False),
          ('NOV 3–6', 'DEVCON 8', 'Jio World Centre', False),
          ('NOV 6–8', 'ETHGLOBAL', 'Mumbai hackathon', False)]
ew, eg, ex0, ey = 405, 30, 97.5, 450
for i, (d, n, sub, hero) in enumerate(events):
    x = ex0 + i * (ew + eg)
    c = rrect(s, x, ey, ew, 200, radius=0.1, name=f'{n} card')
    if hero: grad_line(c, SPECTRUM, lw=4)
    text(s, x, ey + 28, ew, 40, d, size=26, font=SEMI, color=GREY if not hero else WHITE, align='c')
    text(s, x, ey + 72, ew, 60, [[{'t': n, 'grad': SPECTRUM} if hero else {'t': n}]], size=40, font=SEMI, align='c')
    text(s, x, ey + 134, ew, 40, sub, size=22, color=GREY, align='c')
text(s, 160, 690, 1600, 40, '+ 90 SIDE EVENTS ACROSS INDIA BLOCKCHAIN WEEK', size=24, font=SEMI, color=WHITE, align='c')

# ------------------------------------------------- 6. three conversations
s = new_slide("""IBW has also changed shape this year. Instead of one conversation, there are three, and they all feed into one ecosystem.

The IBW Mainstage, here on the Binance Stage in the Infinity Ballroom, is about adoption: builders, exchanges, stablecoins, real-world assets and the next wave of users.

New this year is the IBW Institutional Forum in the Eon Ballroom: a closed-door, invite-only room for 100 to 120 leaders from banks, regulators, markets and global finance, under the Chatham House Rule.

And tomorrow afternoon, from 3 PM on this stage, the Future Asset Forum asks one question: what becomes valuable when intelligence becomes abundant? Sport, film, fandom, AI agents and who gets to own them.

Traditional finance, Web3 builders, creators and new technology, all in one larger conversation.""")
title(s, 'THREE CONVERSATIONS. ONE ECOSYSTEM.')
convs = [
    ('ADOPTION', 'IBW MAINSTAGE', 'Binance Stage · Infinity Ballroom', 'Day 1 & Day 2', SPECTRUM, False,
     'Builders, exchanges, stablecoins, real-world assets and the next wave of users.'),
    ('INSTITUTIONS', 'INSTITUTIONAL FORUM', 'Eon Ballroom · Invite-only', 'Day 1 & Day 2', [IIF_GOLD, 'F1DDA6'], True,
     'A closed-door room for 100–120 leaders from banking, regulators, markets and global finance.'),
    ('FUTURE ASSETS', 'FUTURE ASSET FORUM', 'Binance Stage', 'Day 2 · from 3 PM', [FAF_RED, 'FF9A6B'], True,
     'What becomes valuable when intelligence becomes abundant? AI, sport, film, fandom and ownership.'),
]
cw, gap, x0, y0, ch = 570, 30, 75, 250, 690
for i, (big, name, where, when, grad, new, desc) in enumerate(convs):
    x = x0 + i * (cw + gap)
    c = rrect(s, x, y0, cw, ch, radius=0.05, name=f'{name} card')
    grad_line(c, grad, lw=3)
    if new:
        rrect(s, x + cw - 48 - 92, y0 + 48, 92, 38, radius=0.5, fill='FFFFFF', line=None, name='New pill')
        text(s, x + cw - 48 - 92, y0 + 48, 92, 38, 'NEW', size=18, font=SEMI, color='000000', align='c', anchor='m')
    text(s, x + 48, y0 + 50, cw - 200, 36, f'0{i + 1}', size=26, font=SEMI, color=DIM)
    text(s, x + 48, y0 + 150, cw - 96, 90, [[{'t': big, 'grad': grad}]], size=62, font=SEMI)
    text(s, x + 48, y0 + 250, cw - 96, 40, name, size=28, font=SEMI)
    text(s, x + 48, y0 + 330, cw - 96, 150, desc, size=26, color=GREY, spacing=1.15)
    ln = s.shapes.add_connector(1, E(x + 48), E(y0 + ch - 150), E(x + cw - 48), E(y0 + ch - 150))
    ln.line.color.rgb = RGBColor.from_string('333333'); ln.line.width = Pt(1.5)
    text(s, x + 48, y0 + ch - 120, cw - 96, 34, where, size=22, font=SEMI)
    text(s, x + 48, y0 + ch - 80, cw - 96, 34, when, size=22, color=GREY)

# ------------------------------------------------- 7. the people
s = new_slide("""Here's the scale of IBW 2026. More than 130 speakers across 43 sessions on three stages. 87 sponsors and partners. And more than 90 side events across the week.

But the value of a conference isn't how many people attend. It's what happens when the right people meet: a builder and an investor, a founder and a regulator, a creator and a protocol team.

That's what we've designed these two days for.

[Optional: add today's confirmed attendance from registration. IBW Connect currently says '3,500 people'; the draft brief said 5,000+. Not on the slide until confirmed.]""")
s.shapes.add_picture(bake.photo(P2025B, 840, 560, radius=0.05 * 560),
                     E(75), E(175), E(840), E(560)).name = 'IBW2025 panel photo'
rrect(s, 75, 175, 840, 560, radius=0.05, fill=None, line=BORDER, name='Photo frame')
text(s, 985, 205, 880, 320, [['THE RIGHT PEOPLE.'], [{'t': 'REAL CONNECTIONS.', 'grad': SPECTRUM}]],
     size=72, font=SEMI, spacing=1.0)
text(s, 988, 420, 860, 160,
     'Builders · Founders · Institutions · Investors · Creators',
     size=30, color=GREY, spacing=1.2)
text(s, 988, 500, 860, 200,
     'The value of a conference isn’t how many people attend. It’s what happens when the right people meet.',
     size=28, color=WHITE, spacing=1.2)
stats = [('130+', 'Speakers'), ('43', 'Sessions'), ('3', 'Stages'), ('87', 'Sponsors & partners'), ('90+', 'Side events')]
sw, sg, sy = 336, 30, 775
for i, (v, lab) in enumerate(stats):
    x = 75 + i * (sw + sg)
    rrect(s, x, sy, sw, 190, radius=0.1, name=f'{lab} card')
    text(s, x, sy + 34, sw, 80, v, size=64, font=SEMI, align='c')
    text(s, x, sy + 122, sw, 36, lab, size=24, color=GREY, align='c')

# ------------------------------------------------- 8. sponsors
s = new_slide("""None of this happens alone. IBW is built together, with our sponsors, our partners, our speakers, our volunteers and this community.

A huge thank you to our title sponsor Binance; our platinum sponsors CoinDCX, CoinSwitch and BINGOLD; our gold sponsors Blockmaze, Mudrex and A7 International; to Tangem, Pi42, Bybit, Verem and Liminal; to rns.id, WazirX, Limocoin, Cosmic, Mochatrade, Fuel and BORN.LIVE; and to PwC, our special partner.

[Lead a round of applause. Thank them as a group; don't read every logo.]""")
title(s, 'BUILT TOGETHER. NOT BUILT ALONE.')
def tier_label(t, x, y, w):
    text(s, x, y, w, 30, t, size=20, font=SEMI, color=DIM, align='c')
# row 1: title + special partner
tier_label('TITLE SPONSOR', 360, 222, 600); tier_label('SPECIAL PARTNER', 1060, 222, 500)
pic(s, L('Title Sponsor')[0], 410, 262, 500, 100, name='Binance')
pic(s, L('Special Partner')[0], 1210, 262, 200, 100, name='PwC')
tier_label('PLATINUM', 60, 400, 1800)
logo_row(s, L('Platinum Sponsors'), 440, 100, 26000, 90, 420, 110, name='Platinum ')
tier_label('GOLD', 60, 572, 1800)
logo_row(s, L('Gold Sponsors'), 610, 80, 17000, 72, 380, 110, name='Gold ')
tier_label('SILVER', 60, 722, 1800)
logo_row(s, L('Silver Sponsors'), 758, 70, 11500, 62, 300, 90, name='Silver ')
tier_label('BRONZE', 60, 862, 1800)
logo_row(s, L('Bronze Sponsors'), 896, 64, 7600, 54, 240, 70, name='Bronze ')

# ------------------------------------------------- 9. media & community partners
s = new_slide("""And thank you to the 28 media partners carrying IBW to the world, and to the 39 community partners, from DAOs and campus blockchain societies to builder communities across India, who brought so many of you here.""")
title(s, 'CARRYING IBW TO THE WORLD')
rrect(s, 75, 200, 800, 790, radius=0.04, name='Media card')
text(s, 75, 232, 800, 40, 'MEDIA PARTNERS', size=26, font=SEMI, align='c')
logo_grid(s, L('Media Partners'), 105, 290, 740, 670, 5, 3300, 52, 120)
rrect(s, 905, 200, 940, 790, radius=0.04, name='Community card')
text(s, 905, 232, 940, 40, 'COMMUNITY PARTNERS', size=26, font=SEMI, align='c')
logo_grid(s, L('Community Partners'), 930, 290, 890, 670, 7, 2500, 46, 104)

# ------------------------------------------------- 10. your IBW experience
s = new_slide("""Quick housekeeping, and then we're off. 30 seconds.

Scan this code for IBW Connect. It has the full agenda for both stages, every speaker, and it lets you build your own schedule and connect with other attendees. If you do one thing in the next five minutes, do this.

The Binance Stage, where we are now, is the IBW Mainstage, with the sponsor exhibition around it. The Institutional Forum is in the Eon Ballroom down the pre-function corridor. The VIP Lounge, KOL Lounge and Media Room are upstairs at Grand Terminus, by the lift from the corridor.

For official updates, join our Telegram, @ibw_official.""")
title(s, 'EXPLORE. CONNECT. MAKE IT COUNT.')
# Connect card
rrect(s, 75, 200, 640, 790, radius=0.04, name='IBW Connect card')
text(s, 75, 236, 640, 50, 'IBW CONNECT', size=36, font=SEMI, align='c')
text(s, 115, 292, 560, 80, 'Your agenda, every speaker, and the people worth meeting.', size=24, color=GREY, align='c', spacing=1.1)
rrect(s, 210, 395, 370, 370, radius=0.06, fill='FFFFFF', line=None, name='QR plate')
pic(s, A('qr', 'connect.png'), 225, 410, 340, 340, name='QR IBW Connect')
text(s, 75, 800, 640, 36, 'connect.indiablockchainweek.com', size=24, font=SEMI, align='c')
text(s, 115, 850, 560, 100, 'Build your schedule · Save sessions · Meet attendees', size=22, color=GREY, align='c')
# Where to go
rrect(s, 745, 200, 700, 790, radius=0.04, name='Where to go card')
text(s, 795, 236, 600, 50, 'WHERE TO GO', size=36, font=SEMI)
places = [
    ('Binance Stage', 'IBW Mainstage + sponsor exhibition · Infinity Ballroom'),
    ('Future Asset Forum', 'Binance Stage · Day 2, from 3 PM'),
    ('Institutional Forum', 'Eon Ballroom · invite-only'),
    ('Community Space · Podcast Stations', 'Ballroom lobby & pre-function corridor'),
    ('VIP Lounge · KOL Lounge · Media Room', 'Grand Terminus · lift from the corridor'),
]
py = 315
for name, sub in places:
    text(s, 795, py, 610, 40, name, size=27, font=SEMI)
    text(s, 795, py + 42, 610, 36, sub, size=22, color=GREY)
    py += 128
# Telegram card
rrect(s, 1475, 200, 370, 790, radius=0.06, name='Telegram card')
text(s, 1475, 236, 370, 50, 'TELEGRAM', size=36, font=SEMI, align='c')
text(s, 1505, 292, 310, 80, 'Official updates, all week', size=24, color=GREY, align='c', spacing=1.1)
rrect(s, 1530, 420, 260, 260, radius=0.06, fill='FFFFFF', line=None, name='QR plate')
pic(s, A('qr', 'telegram.png'), 1542, 432, 236, 236, name='QR Telegram')
text(s, 1475, 710, 370, 36, '@ibw_official', size=26, font=SEMI, align='c')
text(s, 1505, 800, 310, 150, 'Venue maps are on the screens and boards around you', size=22, color=GREY, align='c', spacing=1.1)

# ------------------------------------------------- 11. venue map
s = new_slide("""Here's the venue at a glance. Everything on the left is this floor, the lobby level: the Binance Stage and sponsor exhibition, Lunch Area 1, the Community Space, the photo wall and podcast stations, and the Institutional Forum in the Eon Ballroom.

On the right is Grand Terminus, upstairs by the lift: the VIP Lounge, VIP Lunch Area, KOL Lounge and the Media Room.

You'll find these maps on the screens and boards around the venue, and the team in IBW tees can help you find anything.""")
title(s, 'FIND YOUR WAY')
text(s, 75, 196, 1100, 34, 'LOBBY LEVEL · BALLROOMS', size=22, font=SEMI, color=GREY)
pic(s, LOBBY, 75, 240, 1140, 800, align='l', name='Map lobby level')
text(s, 1290, 196, 560, 34, 'GRAND TERMINUS', size=22, font=SEMI, color=GREY)
pic(s, GT, 1270, 240, 600, 800, align='l', name='Map Grand Terminus')

# ------------------------------------------------- 12. the close
s = new_slide("""So here's my one ask for the next two days.

Don't just attend sessions. Meet someone new. Challenge an idea. Start a conversation that continues long after this week.

Because the next chapter of this industry won't build itself.""")
s.shapes.add_picture(TEXT_BASE, E(380), E(530), E(1160), E(172)).name = 'Glow'
text(s, 160, 260, 1600, 140, 'THE NEXT CHAPTER', size=104, font=SEMI, align='c')
text(s, 160, 400, 1600, 140, [[{'t': 'WON’T BUILD ITSELF.', 'grad': SPECTRUM}]], size=104, font=SEMI, align='c')
text(s, 260, 600, 1400, 60, 'Meet someone new  ·  Challenge an idea  ·  Start a conversation',
     size=32, color=GREY, align='c')

# ------------------------------------------------- 13. closing logo (edit in place)
grp = [sh for sh in closing.shapes if sh.shape_type == 6][0]
for sh in grp.shapes:
    if sh.shape_type == 13 and sh.image.size == (909, 493):
        swap_image(sh, A('logos', 'ibw2026_full.png'))
    if sh.has_text_frame and 'Renaissance' in sh.text_frame.text:
        r = sh.text_frame.paragraphs[0].runs
        r[0].text = 'India’s Web3 Showcase to the World'
        for extra in r[1:]: extra.text = ''
text(closing, 460, 930, 1000, 40,
     [[{'t': 'UP NEXT  ', 'font': SEMI, 'color': WHITE}, {'t': 'Tak Lee, CEO & Managing Partner, Hashed Emergent', 'color': GREY}]],
     size=24, align='c', name='Up next')
set_notes(closing, """Welcome, once again, to India Blockchain Week 2026. Have a fantastic two days.

To set the tone for the conference, please welcome Tak Lee, CEO and Managing Partner of Hashed Emergent, with "How India Wins Really Big".

[Hand over. Next on stage: Tak Lee, 10:45–11:00.]""")

# move closing slide to the end
lst = prs.slides._sldIdLst
first_kept_closing = lst[1]
lst.remove(first_kept_closing); lst.append(first_kept_closing)

slides = list(prs.slides)
if MODE == 'final':
    for g in GRAD:
        bx = BOXES[g['key']]                      # measured in the marker render, in pt
        png = bake.grad_text(g['key'], g['size'], g['colors'])
        g['slide'].shapes.add_picture(png, E(bx[0]), E(bx[1]), E(bx[2]), E(bx[3])).name = g['key']
else:
    json.dump([dict(key=g['key'], slide=slides.index(g['slide']) + 1, size=g['size']) for g in GRAD],
              open(os.path.join(ROOT, 'work', 'grad_items.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
bake.close()
for i, sl in enumerate(prs.slides):
    sl.part.partname = PackURI(f'/ppt/slides/slide{i + 1}.xml')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
