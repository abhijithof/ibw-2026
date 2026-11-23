#target illustrator
// IBW 2026 Kiosk - JAPAP reception-table vinyl (spec: Kiosk Sponsor guideline deck p.3: VINYL PRINT 2'-11" x 2'-9").
// Trim 35 x 33 in + 3 in bleed all round (deck p.4) -> artboard 41 x 39 in, CMYK, global swatches.
// Content re-laid from the sponsor's portrait poster (ref/poster.png) for the near-square table front.
// Sources: LIMO mascot (BiRefNet cut-out, LINKED from Links/ - the deck says don't embed bitmaps), Japap mark traced
// from japapmessenger.com/japap-logo-512.png, vector QR of the poster's own URL, Lucide (ISC) + Font Awesome Free (CC BY 4.0) icons.
// Opens no other documents and closes nothing.
(function () {
  var IN = 72, LOG = [];
  var ROOT = "C:/Users/USER/japap-kiosk/", PKG = "C:/Users/USER/Downloads/IBW2026_Japap_Kiosk/";
  var OUT = PKG + "IBW2026_Japap_Kiosk_Table_35x33in.ai";
  function log(s) { LOG.push(s); }
  function gb(i) { return i.geometricBounds; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;

  // re-runs: close only this script's own output doc (exact name), never anything else
  for (var di = app.documents.length - 1; di >= 0; di--) if (app.documents[di].name == "IBW2026_Japap_Kiosk_Table_35x33in.ai") app.documents[di].close(SaveOptions.DONOTSAVECHANGES);
  var TW = 35, TH = 33, B = 3;
  var doc = app.documents.add(DocumentColorSpace.CMYK, (TW + 2 * B) * IN, (TH + 2 * B) * IN);
  doc.rasterEffectSettings.resolution = 300;
  var ab = doc.artboards[0];
  ab.name = "Kiosk Reception Table Vinyl - 2'11 x 2'9 (35 x 33 in) trim + 3in bleed";
  var O = ab.artboardRect, OX = O[0], OY = O[1];
  // inches from the TRIM top-left -> document point
  function P(x, y) { return [OX + (B + x) * IN, OY - (B + y) * IN]; }

  // ---------- colours
  function cmyk(c, m, y, k) { var o = new CMYKColor(); o.cyan = c; o.magenta = m; o.yellow = y; o.black = k; return o; }
  function swatch(name, c, m, y, k) {
    var s = doc.spots.add(); s.color = cmyk(c, m, y, k); s.colorType = ColorModel.PROCESS; s.name = name;
    var sc = new SpotColor(); sc.spot = s; sc.tint = 100; return sc;
  }
  var NAVY = swatch("JAPAP Navy", 100, 90, 8, 12);
  var GOLD = swatch("JAPAP Gold", 15, 42, 95, 3);
  var GOLD_D = swatch("JAPAP Gold Deep", 25, 58, 100, 22);
  var GOLD_L = swatch("JAPAP Gold Light", 2, 14, 62, 0);
  var GOLD_H = swatch("JAPAP Gold Highlight", 0, 5, 30, 0);
  var J_RED = swatch("Japap Logo Red", 0, 100, 100, 0);
  var J_BLUE = swatch("Japap Logo Blue", 100, 75, 0, 5);
  var CREAM = swatch("Background Cream", 0, 3, 10, 0);
  var WHITE = cmyk(0, 0, 0, 0);
  function grad(name, stops) {   // stops: [[color, ramp%], ...] left -> right
    var g = doc.gradients.add(); g.name = name; g.type = GradientType.LINEAR;
    while (g.gradientStops.length < stops.length) g.gradientStops.add();
    for (var i = 0; i < stops.length; i++) { var s = g.gradientStops[i]; s.rampPoint = stops[i][1]; s.midPoint = 50; s.color = stops[i][0]; }
    var gc = new GradientColor(); gc.gradient = g; return gc;
  }
  var G_METAL = grad("JAPAP Gold Metal", [[GOLD_D, 0], [GOLD_L, 22], [GOLD, 45], [GOLD_H, 62], [GOLD, 80], [GOLD_D, 100]]);
  var G_TYPE = grad("JAPAP Gold Type", [[GOLD_L, 0], [GOLD, 45], [GOLD_D, 100]]);
  var G_BANNER = grad("JAPAP Gold Banner", [[GOLD_D, 0], [GOLD, 14], [GOLD_L, 50], [GOLD, 86], [GOLD_D, 100]]);
  var G_LINE = grad("JAPAP Gold Line", [[GOLD_L, 0], [GOLD, 50], [GOLD_L, 100]]);
  var G_BG = grad("Background White-Cream", [[WHITE, 0], [WHITE, 45], [CREAM, 100]]);

  // ---------- layers (bottom -> top)
  var Lbg = doc.layers[0]; Lbg.name = "Background";
  function layer(n) { var l = doc.layers.add(); l.name = n; return l; }
  var Lfr = layer("Frame + dividers");
  var Limg = layer("Mascot image (LINKED)");
  var Lart = layer("Artwork - type, QR, logo, icons");
  var Lg = layer("Guides - trim + safe (NON-PRINTING)");

  // ---------- helpers
  function rect(L, x, y, w, h, r, fill, stroke, sw) {
    var p = P(x, y), it = r > 0 ? L.pathItems.roundedRectangle(p[1], p[0], w * IN, h * IN, r * IN, r * IN) : L.pathItems.rectangle(p[1], p[0], w * IN, h * IN);
    if (fill) { it.filled = true; it.fillColor = fill; } else it.filled = false;
    if (stroke) { it.stroked = true; it.strokeColor = stroke; it.strokeWidth = sw; } else it.stroked = false;
    return it;
  }
  function ellipse(L, cx, cy, d, fill) {
    var p = P(cx - d / 2, cy - d / 2), it = L.pathItems.ellipse(p[1], p[0], d * IN, d * IN);
    it.filled = true; it.fillColor = fill; it.stroked = false; return it;
  }
  function line(L, x0, y0, x1, y1, col, sw) {
    var it = L.pathItems.add(); it.setEntirePath([P(x0, y0), P(x1, y1)]);
    it.filled = false; it.stroked = true; it.strokeColor = col; it.strokeWidth = sw; it.strokeCap = StrokeCap.ROUNDENDCAP; return it;
  }
  function vgrad(it) { it.rotate(-90, false, false, true, false, Transformation.CENTER); }   // gradient top -> bottom
  function paint(item, col, strokeCol) {
    var t = item.typename;
    if (t == "PathItem") {
      if (item.filled) item.fillColor = col;
      if (item.stroked) item.strokeColor = strokeCol || col;
    } else if (t == "CompoundPathItem") { for (var i = 0; i < item.pathItems.length; i++) paint(item.pathItems[i], col, strokeCol); }
    else if (t == "GroupItem") { for (var j = 0; j < item.pageItems.length; j++) paint(item.pageItems[j], col, strokeCol); }
  }
  // the SVG importer wraps paths in a clip group; drop invisible clip rects so bounds are the ink
  function unclip(item) {
    if (item.typename != "GroupItem") return;
    for (var i = item.pageItems.length - 1; i >= 0; i--) {
      var c = item.pageItems[i];
      if (c.typename == "PathItem" && c.clipping) { c.remove(); continue; }
      unclip(c);
    }
    try { item.clipped = false; } catch (e) {}
  }
  function fitBox(item, cx, cy, w, h, strokes) {   // uniform scale to fit w x h inches, centred on (cx, cy)
    var bb = gb(item), sc = Math.min(w * IN / (bb[2] - bb[0]), h * IN / (bb[1] - bb[3])) * 100;
    item.resize(sc, sc, true, true, true, true, strokes ? sc : 100, Transformation.CENTER);
    bb = gb(item); var c = P(cx, cy);
    item.translate(c[0] - (bb[0] + bb[2]) / 2, c[1] - (bb[1] + bb[3]) / 2);
    return item;
  }
  function lineIcon(L, file, col) {   // Lucide line icon: force the stroke on every path (the importer may hang it on the group)
    var g = svg(L, file), ps = [];
    (function walk(it) {
      if (it.typename == "PathItem") { ps.push(it); return; }
      if (it.typename == "CompoundPathItem") { for (var i = 0; i < it.pathItems.length; i++) ps.push(it.pathItems[i]); return; }
      if (it.typename == "GroupItem") for (var j = 0; j < it.pageItems.length; j++) walk(it.pageItems[j]);
    })(g);
    for (var k = 0; k < ps.length; k++) { var p = ps[k]; p.filled = false; p.stroked = true; p.strokeColor = col; p.strokeWidth = 2; p.strokeCap = StrokeCap.ROUNDENDCAP; p.strokeJoin = StrokeJoin.ROUNDENDJOIN; }
    return g;
  }
  function svg(L, file) { var g = L.groupItems.createFromFile(new File(file)); unclip(g); return g; }

  function font(n) { try { return app.textFonts.getByName(n); } catch (e) { log("missing font " + n); return app.textFonts.getByName("Montserrat-Bold"); } }
  function text(L, s, fontName, col, track) {
    var tf = L.textFrames.add(); tf.contents = s;
    var a = tf.textRange.characterAttributes; a.textFont = font(fontName); a.size = 100; a.fillColor = col;
    if (track) a.tracking = track;
    return tf;
  }
  function ink(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }
  function setSize(tf, f) { var r = tf.textRange.characterAttributes; r.size = r.size * f; }
  // scale type so its INK fits w x h inches, then put the ink at (cx | left, top)
  function fitText(tf, w, h) { var b = ink(tf); setSize(tf, Math.min(w * IN / (b[2] - b[0]), h * IN / (b[1] - b[3]))); return tf; }
  function inkW(tf) { var b = ink(tf); return (b[2] - b[0]) / IN; }
  function inkH(tf) { var b = ink(tf); return (b[1] - b[3]) / IN; }
  function placeInk(tf, x, top, mode) {   // mode "c": x is the centre, else the left edge
    var b = ink(tf), p = P(x, top), dx = mode == "c" ? p[0] - (b[0] + b[2]) / 2 : p[0] - b[0];
    tf.translate(dx, p[1] - b[1]); return tf;
  }
  function placeCapTop(tf, x, top, capH, mode) {   // size from the cap height (measured on "H"), ignore descenders
    var probe = tf.duplicate(); probe.contents = "H"; var hb = ink(probe); var hh = (hb[1] - hb[3]) / IN; probe.remove();
    setSize(tf, capH / hh);
    var probe2 = tf.duplicate(); probe2.contents = "H"; var hb2 = ink(probe2); probe2.remove();
    var b = ink(tf), p = P(x, top), dx = mode == "c" ? p[0] - (b[0] + b[2]) / 2 : p[0] - b[0];
    tf.translate(dx, p[1] - hb2[1]); return tf;
  }
  // two-colour run of type on one baseline (separate frames so each gradient spans its own word)
  function duo(L, a, b, fontName, ca, cb, capH, cx, top, gapEm, maxW) {
    var t1 = text(L, a, fontName, ca), t2 = text(L, b, fontName, cb);
    placeCapTop(t1, 0, top, capH, "l"); placeCapTop(t2, 0, top, capH, "l");
    var w1 = inkW(t1), w2 = inkW(t2), gap = capH * gapEm;
    if (maxW && w1 + gap + w2 > maxW) {   // too wide: shrink the cap height to fit
      capH = capH * maxW / (w1 + gap + w2);
      placeCapTop(t1, 0, top, capH, "l"); placeCapTop(t2, 0, top, capH, "l");
      w1 = inkW(t1); w2 = inkW(t2); gap = capH * gapEm;
    }
    var x0 = cx - (w1 + gap + w2) / 2;
    placeCapTop(t1, x0, top, capH, "l"); placeCapTop(t2, x0 + w1 + gap, top, capH, "l");
    if (cb == G_METAL) { t2.textRange.characterAttributes.fillColor = GOLD; t2 = gold(t2); }
    return [t1, t2, w1 + gap + w2];
  }
  function vrect(L, b, pad) {   // rect over bounds b (points) with a TOP->BOTTOM gradient spanning its full height
    var w = b[2] - b[0] + 2 * pad, h = b[1] - b[3] + 2 * pad, cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2;
    var r = L.pathItems.rectangle(cy + w / 2, cx - h / 2, h, w);   // drawn rotated (h wide, w tall), gradient runs along h
    r.filled = true; r.fillColor = G_TYPE; r.stroked = false;
    r.rotate(-90, true, false, true, false, Transformation.CENTER); return r;
  }
  function gold(tf) {
    var r = vrect(tf.layer, ink(tf), 6); tf.zOrder(ZOrderMethod.BRINGTOFRONT);
    doc.selection = null; r.selected = true; tf.selected = true; app.executeMenuCommand("makeMask");
    var g = doc.selection[0]; doc.selection = null; g.name = "GOLD TYPE (live text masks a gold gradient) - " + tf.contents; return g;
  }
  function divider(y, half) {   // gold hairlines with three dots in the middle
    var c = TW / 2;
    line(Lfr, c - half, y, c - 0.75, y, GOLD, 1.6); line(Lfr, c + 0.75, y, c + half, y, GOLD, 1.6);
    for (var i = -1; i <= 1; i++) ellipse(Lfr, c + i * 0.36, y, 0.2, GOLD);
  }

  // ---------- background (to the bleed) + gold swooshes
  var bg = rect(Lbg, -B, -B, TW + 2 * B, TH + 2 * B, 0, G_BG, null, 0); vgrad(bg); bg.name = "BG white -> cream (to bleed)";
  function swoosh(pts, sw, op, col) {   // smooth open curve through pts (inches), Catmull-Rom handles
    var it = Lbg.pathItems.add(); it.setEntirePath([[0, 0], [1, 1]]);
    while (it.pathPoints.length < pts.length) it.pathPoints.add();
    for (var i = 0; i < pts.length; i++) {
      var p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[Math.min(pts.length - 1, i + 1)];
      var tx = (p2[0] - p0[0]) / 6, ty = (p2[1] - p0[1]) / 6, pp = it.pathPoints[i];
      pp.anchor = P(p1[0], p1[1]); pp.leftDirection = P(p1[0] - tx, p1[1] - ty); pp.rightDirection = P(p1[0] + tx, p1[1] + ty);
    }
    it.filled = false; it.stroked = true; it.strokeColor = col || G_LINE; it.strokeWidth = sw; it.opacity = op; it.name = "gold swoosh";
    return it;
  }
  // bottom-left sweep
  swoosh([[-3.5, 25.5], [3, 30.2], [11, 33.2], [20, 34.6], [30, 35.5]], 3, 55);
  swoosh([[-3.5, 27.2], [4, 31.4], [13, 34.0], [24, 35.6]], 1.4, 60);
  swoosh([[-3.5, 23.8], [2, 28.5], [8, 31.8], [16, 34.2], [26, 36]], 0.8, 50);
  // bottom-right sweep
  swoosh([[38.5, 24.5], [33, 29.8], [26, 33.2], [17, 35.2], [6, 36.2]], 3, 55);
  swoosh([[38.5, 26.5], [32.5, 31.2], [24.5, 34.4], [14, 36.2]], 1.4, 60);
  swoosh([[38.5, 22.8], [34.5, 27.6], [29, 31.6], [21, 34.6]], 0.8, 50);
  // top-right light streaks
  swoosh([[22, -3.5], [28, 1.2], [33, 4.8], [38.5, 7.5]], 1.2, 45);
  swoosh([[26, -3.5], [31, 0.4], [35, 3.2], [38.5, 4.8]], 0.7, 45);
  // soft cream wash behind the bottom sweep
  var wash = Lbg.pathItems.add();
  wash.setEntirePath([P(-3, 26), P(8, 31.5), P(20, 33.8), P(32, 31.5), P(38, 26.5), P(38, 36), P(-3, 36)]);
  wash.closed = true; wash.filled = true; wash.fillColor = GOLD_H; wash.stroked = false; wash.opacity = 22; wash.name = "cream wash";

  // ---------- frame
  var fr = rect(Lfr, 0.7, 0.7, TW - 1.4, TH - 1.4, 0.9, null, GOLD, 4.5); fr.strokeColor = G_METAL; fr.name = "gold frame";

  // ---------- 1. headline
  var hd = duo(Lart, "JAPAP", "MESSENGER", "Anton-Regular", NAVY, G_METAL, 3.05, TW / 2, 1.5, 0.30, 29.0);
  if (hd[2] > 29.5) log("headline too wide " + hd[2]);
  log("headline width " + hd[2].toFixed(2));
  // tagline
  var tag = text(Lart, "YOUR COMMUNITY. YOUR PROJECTS. YOUR FUTURE.", "Montserrat-Bold", NAVY, 20);
  placeCapTop(tag, TW / 2, 5.05, 0.6, "c");
  if (inkW(tag) > 28) { fitText(tag, 28, 1); placeCapTop(tag, TW / 2, 5.05, inkH(tag), "c"); }
  divider(6.25, 9.5);

  // ---------- 2. QR card, pill, mascot, logo
  var CX = TW / 2, CW = 10.2, CY0 = 7.15;
  // soft shadow
  var sh = rect(Lfr, CX - CW / 2 + 0.05, CY0 + 0.25, CW, CW, 0.75, NAVY, null, 0); sh.opacity = 18; sh.name = "card shadow";
  try { sh.applyEffect('<LiveEffect name="Adobe PSL Gaussian Blur"><Dict data="R blur 28 "/></LiveEffect>'); } catch (e) { log("blur fx " + e); sh.opacity = 8; }
  var card = rect(Lart, CX - CW / 2, CY0, CW, CW, 0.75, WHITE, GOLD, 6); card.strokeColor = G_METAL; card.name = "QR card";
  var qr = svg(Lart, ROOT + "work/qr.svg"); paint(qr, NAVY); qr.name = "QR - japapmessenger.com/download/android";
  fitBox(qr, CX, CY0 + CW / 2 + 0.2, 8.0, 8.0);
  // pill on the card's top edge
  var pw = 8.2, ph = 1.12;
  var pill = rect(Lart, CX - pw / 2, CY0 - ph / 2, pw, ph, ph / 2, G_BANNER, GOLD_D, 1.5); pill.name = "pill";
  var pt = text(Lart, "ANDROID APP  \u2022  APK", "Montserrat-Bold", WHITE, 40);
  placeCapTop(pt, CX, CY0 - 0.21, 0.42, "c");
  // mascot (linked)
  var MH = 10.45;
  var mas = Limg.placedItems.add(); mas.file = new File(PKG + "Links/LIMO_Mascot.png"); mas.name = "LIMO mascot (linked)";
  var mw = mas.width, mh = mas.height, msc = MH * IN / mh;
  mas.width = mw * msc; mas.height = mh * msc;
  var mp = P(12.2 - mas.width / IN, 17.55 - MH); mas.position = mp;
  log("mascot " + (mas.width / IN).toFixed(2) + " x " + MH + " in -> " + (1503 / MH).toFixed(0) + " ppi");

  // Japap logo: traced mark + "apap" + red swoosh, all vector
  var logo = Lart.groupItems.add(); logo.name = "Japap logo (vector)";
  var mark = null;
  try {
    var pi = Lart.placedItems.add(); pi.file = new File(ROOT + "work/japap_mark_clean.png");
    var tr = pi.trace(), to = tr.tracing.tracingOptions;
    to.loadFromPreset("3 Colors"); to.ignoreWhite = true;
    try { to.pathFidelity = 85; to.cornerFidelity = 70; to.noiseFidelity = 60; to.tracingMethod = TracingMethodType.TRACINGMETHODABUTTING; } catch (e2) { log("trace opts " + e2); }
    app.redraw();
    mark = tr.tracing.expandTracing();
    // recolour: reddish -> logo red, bluish -> logo blue, anything whitish -> removed
    var paths = []; (function collect(g) { for (var i = 0; i < g.pageItems.length; i++) { var c = g.pageItems[i]; if (c.typename == "GroupItem") collect(c); else paths.push(c); } })(mark);
    for (var i = 0; i < paths.length; i++) {
      var pth = paths[i], fc = pth.typename == "CompoundPathItem" ? pth.pathItems[0].fillColor : pth.fillColor;
      var cyan = fc.cyan, mag = fc.magenta;
      if (cyan == undefined && fc.red != undefined) { cyan = 100 - fc.red / 2.55; mag = 100 - fc.green / 2.55; }
      if (cyan > 50) paint(pth, J_BLUE); else if (mag > 50) paint(pth, J_RED); else pth.remove();
    }
    mark.resize(71.6, 100, true, true, true, true, 100, Transformation.CENTER);   // un-squash to the poster logo's proportions
    var mk = 360 / (gb(mark)[1] - gb(mark)[3]) * 100;   // ~5in tall so "apap" stays under Illustrator's 1296pt type limit
    mark.resize(mk, mk, true, true, true, true, mk, Transformation.CENTER);
    mark.move(logo, ElementPlacement.PLACEATEND);
  } catch (e) { log("trace failed " + e); }
  var mb = gb(mark), Hm = mb[1] - mb[3], Wm = mb[2] - mb[0];
  var ap = text(Lart, "apap", "SegoeUI-Bold", J_BLUE);
  var pa = ap.duplicate(); pa.contents = "a"; var ab0 = ink(pa); pa.remove();
  setSize(ap, 0.34 * Hm / (ab0[1] - ab0[3]));
  pa = ap.duplicate(); pa.contents = "a"; var ab1 = ink(pa); pa.remove();
  var aw = ink(ap); ap.translate(mb[2] + 0.046 * Hm - aw[0], (mb[1] - 0.485 * Hm) - ab1[1]);
  var baseY = mb[1] - 0.485 * Hm - (ab1[1] - ab1[3]);   // a's bottom ~ baseline
  aw = ink(ap);
  var apo = ap.createOutline(); apo.name = "apap"; apo.move(logo, ElementPlacement.PLACEATEND);
  // red tilde under the second "a": centreline wave with a tapered thickness, as one filled shape
  var sx0 = aw[0] + (aw[2] - aw[0]) * 0.40, sw0 = (aw[2] - aw[0]) * 0.36, sy0 = baseY - 0.10 * Hm, sh0 = 0.07 * Hm;
  var CL = [[0, 0.55], [0.12, 0.2], [0.3, 0.25], [0.55, 0.95], [0.8, 0.85], [1, 0.05]];
  function cr(t) {   // Catmull-Rom through CL, t in 0..1
    var n = CL.length - 1, s = Math.min(n - 1e-6, t * n), i = Math.floor(s), u = s - i;
    var p0 = CL[Math.max(0, i - 1)], p1 = CL[i], p2 = CL[i + 1], p3 = CL[Math.min(n, i + 2)], r = [];
    for (var k = 0; k < 2; k++) r.push(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * u + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u * u + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u * u * u));
    return r;
  }
  var top = [], bot = [], N = 60;
  for (var k = 0; k <= N; k++) {
    var t = k / N, a = cr(t), b2 = cr(Math.min(1, t + 0.01)), a0 = cr(Math.max(0, t - 0.01));
    var dx = (b2[0] - a0[0]) * sw0, dy = (b2[1] - a0[1]) * sh0, L0 = Math.sqrt(dx * dx + dy * dy) || 1;
    var th = 0.5 * 0.055 * Hm * Math.pow(Math.sin(Math.PI * t), 0.7);
    var X = sx0 + a[0] * sw0, Y = sy0 - a[1] * sh0, nx = -dy / L0, ny = dx / L0;   // doc y is up; wave y measured down
    top.push([X + nx * th, Y - ny * th]); bot.push([X - nx * th, Y + ny * th]);
  }
  var tl = Lart.pathItems.add(); tl.setEntirePath(top.concat(bot.reverse())); tl.closed = true;
  tl.filled = true; tl.fillColor = J_RED; tl.stroked = false; tl.name = "tilde"; tl.move(logo, ElementPlacement.PLACEATEND);
  fitBox(logo, 28.55, 12.25, 8.9, 6);

  // ---------- 3. scan line
  var scan = text(Lart, "SCAN TO DOWNLOAD JAPAP", "Montserrat-ExtraBold", NAVY, 30);
  placeCapTop(scan, CX, 17.95, 0.6, "c");

  // ---------- 4. T-shirt banner
  var BX = 2.0, BY = 18.95, BW = TW - 4.0, BH = 3.65;
  var bsh = rect(Lfr, BX + 0.05, BY + 0.2, BW, BH, 0.85, GOLD_D, null, 0); bsh.opacity = 30; bsh.name = "banner shadow";
  try { bsh.applyEffect('<LiveEffect name="Adobe PSL Gaussian Blur"><Dict data="R blur 22 "/></LiveEffect>'); } catch (e) { bsh.opacity = 12; }
  var ban = rect(Lart, BX, BY, BW, BH, 0.85, G_BANNER, GOLD_D, 2); ban.name = "banner";
  var gloss = rect(Lart, BX + 0.25, BY + 0.18, BW - 0.5, BH * 0.42, 0.6, GOLD_H, null, 0); gloss.opacity = 22; gloss.name = "banner gloss";
  var inner = rect(Lart, BX + 0.16, BY + 0.16, BW - 0.32, BH - 0.32, 0.72, null, GOLD_H, 1.6); inner.opacity = 85; inner.name = "banner inner line";
  var b1 = text(Lart, "DOWNLOAD. TEST.", "Montserrat-Black", WHITE, 10); placeCapTop(b1, CX, BY + 0.52, 0.98, "c");
  var b2t = text(Lart, "GET A T-SHIRT!", "Montserrat-Black", NAVY, 10); placeCapTop(b2t, CX, BY + 1.85, 1.3, "c");
  for (var s = -1; s <= 1; s += 2) {
    var gi = lineIcon(Lart, ROOT + "work/icons/lucide-gift.svg", WHITE); gi.name = "gift icon";
    fitBox(gi, CX + s * 12.55, BY + BH / 2, 2.15, 2.15, true);
  }
  var show = text(Lart, "Show the JAPAP app installed on your phone at our stand.", "Montserrat-SemiBold", NAVY);
  placeCapTop(show, CX, 23.05, 0.4, "c");
  divider(23.85, 9.5);

  // ---------- 5. crowdfunding
  var cfT = duo(Lart, "DISCOVER JAPAP", "CROWDFUNDING", "Anton-Regular", NAVY, G_METAL, 0.92, 0, 24.3, 0.26);
  var c1 = text(Lart, "Share your projects. Engage your community.", "Montserrat-Medium", NAVY);
  var c2 = text(Lart, "Discover initiatives to support.", "Montserrat-Medium", NAVY);
  placeCapTop(c1, 0, 25.55, 0.4, "l"); placeCapTop(c2, 0, 26.22, 0.4, "l");
  var colW = Math.max(cfT[2], inkW(c1)), ICW = 2.4, GAP = 0.6, blockW = ICW + 2 * GAP + colW, bx0 = CX - blockW / 2, tx0 = bx0 + ICW + 2 * GAP;
  var ppl = svg(Lart, ROOT + "work/icons/fa-people-group.svg"); paint(ppl, GOLD); ppl.name = "crowdfunding icon";
  fitBox(ppl, bx0 + ICW / 2, 25.6, ICW, 2.4);
  line(Lfr, bx0 + ICW + GAP, 24.3, bx0 + ICW + GAP, 26.85, GOLD, 1.6);
  var shift = (tx0 + cfT[2] / 2) * IN; cfT[0].translate(shift, 0); cfT[1].translate(shift, 0);
  placeCapTop(c1, tx0, 25.55, 0.4, "l"); placeCapTop(c2, tx0, 26.22, 0.4, "l");
  divider(27.3, 9.5);

  // ---------- 6. features row
  var FX0 = 2.3, FW = (TW - 4.6) / 5, IY = 28.2, LT = 28.98;
  var feats = [["Messages", "lucide-message-circle.svg"], ["Voice & video calls", "fa-phone.svg"], ["Pages", "fa-users.svg"], ["Reels", "lucide-clapperboard.svg"], ["Services", null]];
  for (var f = 0; f < 5; f++) {
    var fcx = FX0 + FW * (f + 0.5), ic;
    if (feats[f][1] && /^lucide/.test(feats[f][1])) ic = lineIcon(Lart, ROOT + "work/icons/" + feats[f][1], NAVY);
    else if (feats[f][1]) { ic = svg(Lart, ROOT + "work/icons/" + feats[f][1]); paint(ic, NAVY, NAVY); }
    else {   // services: four rounded tiles
      ic = Lart.groupItems.add();
      for (var q = 0; q < 4; q++) rect(ic, (q % 2) * 0.62, Math.floor(q / 2) * 0.62, 0.52, 0.52, 0.11, NAVY, null, 0);
    }
    ic.name = feats[f][0] + " icon";
    fitBox(ic, fcx, IY, 1.15, 1.15, true);
    var lb = text(Lart, feats[f][0], "Montserrat-SemiBold", NAVY); placeCapTop(lb, fcx, LT, 0.3, "c");
    if (f > 0) line(Lfr, FX0 + FW * f, 27.65, FX0 + FW * f, 29.3, GOLD, 1.4);
  }

  // ---------- 7. footer
  var ft = duo(Lart, "JAPAP IS THE FUTURE.", "JOIN THE JOURNEY.", "Anton-Regular", NAVY, G_METAL, 0.62, CX, 29.85, 0.32);
  var url = text(Lart, "japapmessenger.com", "Montserrat-Bold", NAVY, 10);
  placeCapTop(url, CX, 0, 0.4, "c");
  var uw = inkW(url) + 2.4, uh = 0.95, uy = 30.85;
  rect(Lart, CX - uw / 2, uy, uw, uh, uh / 2, WHITE, GOLD, 3).strokeColor = G_METAL;
  url.zOrder(ZOrderMethod.BRINGTOFRONT);
  placeCapTop(url, CX, uy + (uh - 0.4) / 2, 0.4, "c");

  // ---------- guides (non-printing): trim + 1in safe; spec note on the pasteboard
  var trim = rect(Lg, 0, 0, TW, TH, 0, null, cmyk(0, 100, 0, 0), 1); trim.name = "TRIM 35 x 33 in";
  var safe = rect(Lg, 0.5, 0.5, TW - 1, TH - 1, 0, null, cmyk(100, 0, 0, 0), 0.75); safe.strokeDashes = [6, 4]; safe.name = "SAFE 0.5 in";
  var note = text(Lg, "IBW 2026 KIOSK - JAPAP | Reception table vinyl print 2'-11\" x 2'-9\" (35 x 33 in) + 3 in bleed = 41 x 39 in | CMYK | magenta = trim, cyan dashed = 0.5 in safe | mascot image LINKED (Links/LIMO_Mascot.png)", "Montserrat-Medium", cmyk(0, 0, 0, 80));
  note.textRange.characterAttributes.size = 28; var nb = ink(note), np = P(-B, -B - 0.6); note.translate(np[0] - nb[0], np[1] - nb[3]);
  Lg.printable = false;

  // ---------- save
  var so = new IllustratorSaveOptions(); so.pdfCompatible = true; so.embedLinkedFiles = false;
  doc.saveAs(new File(OUT), so);
  log("saved " + OUT);
  var lf = new File(ROOT + "work/build_log.txt"); lf.open("w"); lf.write(LOG.join("\n")); lf.close();
})();
