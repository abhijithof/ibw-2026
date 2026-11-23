p = 'jsx/build.jsx'; s = open(p, encoding='utf8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a)); s = s.replace(a, b)
# gold type = live text as a clipping mask over a vertical gold-gradient rect (script-applied gradients on type render black)
rep('''  function divider(y, half) {''', '''  function vrect(L, b, pad) {   // rect over bounds b (points) with a TOP->BOTTOM gradient spanning its full height
    var w = b[2] - b[0] + 2 * pad, h = b[1] - b[3] + 2 * pad, cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2;
    var r = L.pathItems.rectangle(cy + w / 2, cx - h / 2, h, w);   // drawn rotated (h wide, w tall), gradient runs along h
    r.filled = true; r.fillColor = G_METAL; r.stroked = false;
    r.rotate(-90, true, false, true, false, Transformation.CENTER); return r;
  }
  function gold(tf) {
    var r = vrect(tf.layer, ink(tf), 6); tf.zOrder(ZOrderMethod.BRINGTOFRONT);
    doc.selection = null; r.selected = true; tf.selected = true; app.executeMenuCommand("makeMask");
    var g = doc.selection[0]; doc.selection = null; g.name = "GOLD TYPE (live text masks a gold gradient) - " + tf.contents; return g;
  }
  function divider(y, half) {''')
rep('''    placeCapTop(t1, x0, top, capH, "l"); placeCapTop(t2, x0 + w1 + gap, top, capH, "l");
    return [t1, t2, w1 + gap + w2];''', '''    placeCapTop(t1, x0, top, capH, "l"); placeCapTop(t2, x0 + w1 + gap, top, capH, "l");
    if (cb == G_METAL) { t2.textRange.characterAttributes.fillColor = GOLD; t2 = gold(t2); }
    return [t1, t2, w1 + gap + w2];''')
rep('''  vgrad(hd[1]);\n''', '')
rep('''  vgrad(cfT[1]);\n''', '')
rep('''  vgrad(ft[1]);\n''', '')
rep('''var shift = (tx0 - (CX - cfT[2] / 2)) * IN;''', '''var shift = (tx0 + cfT[2] / 2) * IN;''')
rep('''var pw = 7.4, ph = 1.1;''', '''var pw = 8.2, ph = 1.12;''')
rep('''APK", "Montserrat-Bold", WHITE, 60);''', '''APK", "Montserrat-Bold", WHITE, 40);''')
rep('''"apap", "SegoeUI-Semibold", J_BLUE''', '''"apap", "SegoeUI-Bold", J_BLUE''')
rep('''(1563 / MH).toFixed(0) + " ppi"''', '''(1503 / MH).toFixed(0) + " ppi"''')
rep('''  function svg(L, file) {''', '''  function lineIcon(L, file, col) {   // Lucide line icon: force the stroke on every path (the importer may hang it on the group)
    var g = svg(L, file), ps = [];
    (function walk(it) {
      if (it.typename == "PathItem") { ps.push(it); return; }
      if (it.typename == "CompoundPathItem") { for (var i = 0; i < it.pathItems.length; i++) ps.push(it.pathItems[i]); return; }
      if (it.typename == "GroupItem") for (var j = 0; j < it.pageItems.length; j++) walk(it.pageItems[j]);
    })(g);
    for (var k = 0; k < ps.length; k++) { var p = ps[k]; p.filled = false; p.stroked = true; p.strokeColor = col; p.strokeWidth = 2; p.strokeCap = StrokeCap.ROUNDENDCAP; p.strokeJoin = StrokeJoin.ROUNDENDJOIN; }
    return g;
  }
  function svg(L, file) {''')
rep('''      if (c.typename == "PathItem" && (c.clipping || (!c.filled && !c.stroked))) { c.remove(); continue; }''', '''      if (c.typename == "PathItem" && c.clipping) { c.remove(); continue; }''')
rep('''    var gi = svg(Lart, ROOT + "work/icons/lucide-gift.svg"); paint(gi, WHITE, WHITE); gi.name = "gift icon";''', '''    var gi = lineIcon(Lart, ROOT + "work/icons/lucide-gift.svg", WHITE); gi.name = "gift icon";''')
rep('''    if (feats[f][1]) { ic = svg(Lart, ROOT + "work/icons/" + feats[f][1]); paint(ic, NAVY, NAVY); }''', '''    if (feats[f][1] && /^lucide/.test(feats[f][1])) ic = lineIcon(Lart, ROOT + "work/icons/" + feats[f][1], NAVY);
    else if (feats[f][1]) { ic = svg(Lart, ROOT + "work/icons/" + feats[f][1]); paint(ic, NAVY, NAVY); }''')
open(p, 'w', encoding='utf8').write(s); print('patched')
