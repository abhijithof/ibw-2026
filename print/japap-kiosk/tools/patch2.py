# v2: un-skew the Japap mark (poster proportions), stack the footer (slogan over the url pill), tighten the lower half to make room
p = 'jsx/build.jsx'; s = open(p, encoding='utf8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a)); s = s.replace(a, b)
# the site's 512px icon is the mark squeezed into a square: poster mark is 0.685 w/h, traced source 0.956 -> scale X 71.6%
rep('''    mark.move(logo, ElementPlacement.PLACEATEND);''', '''    mark.resize(71.6, 100, true, true, true, true, 100, Transformation.CENTER);   // un-squash to the poster logo's proportions
    mark.move(logo, ElementPlacement.PLACEATEND);''')
rep('''setSize(ap, 0.255 * Hm / (ab0[1] - ab0[3]));''', '''setSize(ap, 0.34 * Hm / (ab0[1] - ab0[3]));''')
rep('''ap.translate(mb[2] + 0.055 * Hm - aw[0], (mb[1] - 0.49 * Hm) - ab1[1]);''', '''ap.translate(mb[2] + 0.046 * Hm - aw[0], (mb[1] - 0.485 * Hm) - ab1[1]);''')
rep('''var baseY = mb[1] - 0.49 * Hm''', '''var baseY = mb[1] - 0.485 * Hm''')
# lower half moves up ~0.5 in
rep('''divider(23.95, 9.5);''', '''divider(23.85, 9.5);''')
rep('''G_METAL, 0.92, 0, 24.45, 0.26);''', '''G_METAL, 0.92, 0, 24.3, 0.26);''')
rep('''  placeCapTop(c1, 0, 25.72, 0.4, "l"); placeCapTop(c2, 0, 26.42, 0.4, "l");''', '''  placeCapTop(c1, 0, 25.55, 0.4, "l"); placeCapTop(c2, 0, 26.22, 0.4, "l");''')
rep('''fitBox(ppl, bx0 + ICW / 2, 25.8, ICW, 2.4);''', '''fitBox(ppl, bx0 + ICW / 2, 25.6, ICW, 2.4);''')
rep('''line(Lfr, bx0 + ICW + GAP, 24.45, bx0 + ICW + GAP, 27.1, GOLD, 1.6);''', '''line(Lfr, bx0 + ICW + GAP, 24.3, bx0 + ICW + GAP, 26.85, GOLD, 1.6);''')
rep('''  placeCapTop(c1, tx0, 25.72, 0.4, "l"); placeCapTop(c2, tx0, 26.42, 0.4, "l");''', '''  placeCapTop(c1, tx0, 25.55, 0.4, "l"); placeCapTop(c2, tx0, 26.22, 0.4, "l");''')
rep('''divider(27.6, 9.5);''', '''divider(27.3, 9.5);''')
rep('''IY = 28.6, LT = 29.5;''', '''IY = 28.2, LT = 28.98;''')
rep('''line(Lfr, FX0 + FW * f, 28.0, FX0 + FW * f, 29.85, GOLD, 1.4);''', '''line(Lfr, FX0 + FW * f, 27.65, FX0 + FW * f, 29.3, GOLD, 1.4);''')
# footer: slogan centred, url pill centred under it
i0 = s.index('''  var ft = duo(Lart, "JAPAP IS THE FUTURE."''')
i1 = s.index('''  placeCapTop(url, ux + uw / 2, uyc - 0.25, 0.42, "c");''') + len('''  placeCapTop(url, ux + uw / 2, uyc - 0.25, 0.42, "c");''')
s = s[:i0] + '''  var ft = duo(Lart, "JAPAP IS THE FUTURE.", "JOIN THE JOURNEY.", "Anton-Regular", NAVY, G_METAL, 0.62, CX, 29.85, 0.32);
  var url = text(Lart, "japapmessenger.com", "Montserrat-Bold", NAVY, 10);
  placeCapTop(url, CX, 0, 0.4, "c");
  var uw = inkW(url) + 2.4, uh = 0.95, uy = 30.85;
  rect(Lart, CX - uw / 2, uy, uw, uh, uh / 2, WHITE, GOLD, 3).strokeColor = G_METAL;
  url.zOrder(ZOrderMethod.BRINGTOFRONT);
  placeCapTop(url, CX, uy + (uh - 0.4) / 2, 0.4, "c");''' + s[i1:]
open(p, 'w', encoding='utf8').write(s); print('patched')
