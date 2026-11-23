#target illustrator
// IBW 2026 Binance Arch v2: all 7 printable faces + a PREVIEW artboard at the bottom. One artboard per face = trim + bleed.
//   A top fascia 15'x2'6" | B/C pillars 2'6"x10'6" (fabric, 3" bleed) | D inside sides 2'x10'6" (x2) | E outside sides 2'x13' (x2)
//   F left projecting 3'x6' (vinyl, 1" bleed) | G right panel 1'6"x8' (vinyl, 1" bleed). A/D/E bleed not in the spec: 3" like the fabric.
// Design: Binance yellow; a halftone of Binance diamonds rising from the FLOOR on every standing face (B, C, E, F, G), on one
// 6" grid measured from the floor, so the rows line up across the whole build; gone by ~4.5'; fades around logos and type. Fascia lockup = Binance logo + black "STAGE" tag (echoes the IBW CONFERENCE pill).
// Opens and closes only its own source files.
(function () {
  var IN = 72, LOG = [];
  var ROOT = "C:/Users/USER/binance-arch/", PILLARS = "C:/Users/USER/ibw-pillars/";
  var PKG = "C:/Users/USER/Downloads/IBW2026_Binance_Arch/", OUT = PKG + "IBW2026_Binance_Arch_v2.ai";
  function log(s) { LOG.push(s); }
  function gb(i) { return i.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var o = []; for (var i = 0; i < c.length; i++) o.push(c[i]); return o; }
  function clamp(x, a, b) { return x < a ? a : x > b ? b : x; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;

  // ---------- document + artboards (inches from the sheet's top-left, inside Illustrator's ~227" canvas)
  var doc = app.documents.add(DocumentColorSpace.CMYK, 222 * IN, 226 * IN);
  doc.activate();
  doc.rasterEffectSettings.resolution = 300;
  var O = doc.artboards[0].artboardRect, OX = O[0], OY = O[1];
  // id, title, trim w, trim h, bleed, sheet x, sheet y, qty, material
  var PANELS = [
    ["A", "Top Fascia", 180, 30, 3, 0, 0, 1, "Fabric"],
    ["B", "Left Pillar below fascia", 30, 126, 3, 0, 39, 1, "Fabric"],
    ["C", "Right Pillar below fascia", 30, 126, 3, 39, 39, 1, "Fabric"],
    ["D", "Pillar Inside Sides (L+R)", 24, 126, 3, 78, 39, 2, "Fabric"],
    ["E", "Pillar Outside Sides (L+R)", 24, 156, 3, 189, 0, 2, "Fabric"],
    ["F", "Left Projecting Panel", 36, 72, 1, 111, 39, 1, "Vinyl"],
    ["G", "Right Additional Panel", 18, 96, 1, 152, 39, 1, "Vinyl"],
    ["PREVIEW", "NOT FOR PRINT", 192, 52, 0, 0, 174, 1, "-"]];
  var ftin = function (n) { var f = Math.floor(n / 12), i = n - f * 12; return f + "'" + (i ? i + '"' : ""); };
  var PN = {};
  for (var k = 0; k < PANELS.length; k++) {
    var p = PANELS[k], b = p[4], x0 = OX + p[5] * IN, y0 = OY - p[6] * IN;
    var rect = [x0, y0, x0 + (p[2] + 2 * b) * IN, y0 - (p[3] + 2 * b) * IN];
    var ab = k == 0 ? doc.artboards[0] : doc.artboards.add(rect); ab.artboardRect = rect;
    ab.name = p[0] == "PREVIEW" ? "PREVIEW - NOT FOR PRINT" : p[0] + " - " + p[1] + " - " + ftin(p[2]) + " x " + ftin(p[3]) + " trim + " + b + "in bleed" + (p[7] > 1 ? " - QTY " + p[7] : "");
    PN[p[0]] = {k: k, w: p[2], h: p[3], b: b, rect: rect, qty: p[7], mat: p[8], title: p[1]};
  }
  function P(id, x, y) { var q = PN[id]; return [q.rect[0] + (q.b + x) * IN, q.rect[1] - (q.b + y) * IN]; }      // panel trim inches -> doc
  function toIn(id, bb) { var q = PN[id]; return [(bb[0] - q.rect[0]) / IN - q.b, (q.rect[1] - bb[1]) / IN - q.b, (bb[2] - q.rect[0]) / IN - q.b, (q.rect[1] - bb[3]) / IN - q.b]; }

  // ---------- colours (global process swatches; names max ~30 chars)
  function swatch(name, c, m, y, kk) {
    var col = new CMYKColor(); col.cyan = c; col.magenta = m; col.yellow = y; col.black = kk;
    var s = doc.spots.add(); s.color = col; s.colorType = ColorModel.PROCESS; s.name = name;
    var sc = new SpotColor(); sc.spot = s; sc.tint = 100; return sc;
  }
  var YEL = swatch("Binance Yellow F0B90B", 0, 25, 100, 0);
  var TONE = swatch("Binance Yellow Tone", 0, 36, 100, 3);
  var INK = swatch("Binance Black Rich", 60, 40, 40, 100);
  function cmyk(c, m, y, kk) { var o = new CMYKColor(); o.cyan = c; o.magenta = m; o.yellow = y; o.black = kk; return o; }

  // ---------- layers (bottom -> top)
  var Lbg = doc.layers[0]; Lbg.name = "Background (yellow + diamond halftone)";
  function layer(n) { var l = doc.layers.add(); l.name = n; return l; }
  var Lart = layer("Artwork (logos, type, image)");
  var Lprev = layer("PREVIEW (not for print)");
  var Lg = layer("Guides - trim, safe, concealed (NON-PRINTING)");
  var ART = {}, BG = {}, MASK = {};
  var IDS = ["A", "B", "C", "D", "E", "F", "G"];
  for (k = 0; k < IDS.length; k++) { ART[IDS[k]] = Lart.groupItems.add(); ART[IDS[k]].name = IDS[k] + " artwork"; MASK[IDS[k]] = []; }
  function own(id, item, pad) { item.move(ART[id], ElementPlacement.PLACEATEND); if (pad != null) MASK[id].push([toIn(id, gb(item)), pad]); return item; }

  function paint(item, color) {
    if (item.typename == "PathItem") { item.filled = true; item.fillColor = color; item.stroked = false; }
    else if (item.typename == "CompoundPathItem") { for (var i = 0; i < item.pathItems.length; i++) paint(item.pathItems[i], color); }
    else if (item.typename == "GroupItem") { for (var j = 0; j < item.pageItems.length; j++) paint(item.pageItems[j], color); }
    else if (item.typename == "TextFrame") item.textRange.characterAttributes.fillColor = color;
  }
  function fit(item, id, x, y, w, h) {
    var bb = gb(item), sc = Math.min(w * IN / (bb[2] - bb[0]), h * IN / (bb[1] - bb[3])) * 100;
    item.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);
    bb = gb(item); var c = P(id, x, y); item.translate(c[0] - cx(bb), c[1] - cy(bb)); return gb(item);
  }
  function moveTo(item, id, x, y, anchor) {
    var bb = gb(item), c = P(id, x, y);
    item.translate(c[0] - (anchor == "tc" ? cx(bb) : anchor == "cc" ? cx(bb) : bb[0]), c[1] - (anchor == "cc" ? cy(bb) : bb[1]));
  }

  // ---------- Binance logo masters (official SVG): mark = 5 leaves left of x 170, wordmark = the rest
  var svg = app.open(new File(ROOT + "assets/binance_logo.svg")), src = [];
  (function walk(c) { for (var n = 0; n < c.pageItems.length; n++) { var e = c.pageItems[n];
    if (e.typename == "GroupItem") walk(e); else if (e.typename == "CompoundPathItem" || (e.typename == "PathItem" && !e.clipping)) src.push(e); } })(svg.layers[0]);
  var minX = 1e9; for (var i = 0; i < src.length; i++) minX = Math.min(minX, gb(src[i])[0]);
  var mk = svg.layers[0].groupItems.add(), wd = svg.layers[0].groupItems.add();
  for (i = 0; i < src.length; i++) (gb(src[i])[0] - minX < 170 ? src[i].move(mk, ElementPlacement.PLACEATEND) : src[i].move(wd, ElementPlacement.PLACEATEND));
  var full = svg.layers[0].groupItems.add(); mk.duplicate(full, ElementPlacement.PLACEATEND); wd.duplicate(full, ElementPlacement.PLACEATEND);
  var M = {mark: mk.duplicate(Lart, ElementPlacement.PLACEATEND), word: wd.duplicate(Lart, ElementPlacement.PLACEATEND), full: full.duplicate(Lart, ElementPlacement.PLACEATEND)};
  svg.close(SaveOptions.DONOTSAVECHANGES); doc.activate();
  for (var key in M) { paint(M[key], INK); M[key].hidden = true; }
  // the wordmark's cap height as a share of the full logo's height (letters are 83 of 157 units in the SVG)
  var WB = gb(M.word), FB = gb(M.full), CAPR = (WB[1] - WB[3]) / (FB[1] - FB[3]);
  function logo(kind, name, color) { var d = M[kind].duplicate(Lart, ElementPlacement.PLACEATEND); d.hidden = false; d.name = name; if (color) paint(d, color); return d; }

  // ---------- IBW 2026 CONFERENCE lockup for yellow: letters + pill black, CONFERENCE yellow, native gem, live year
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var t = g.pageItems[i]; if (t.typename == "PathItem" && t.clipping) return t; } return null; }
  var glass = app.open(new File(PILLARS + "work/glass.ai")), gTops = arr(glass.layers[0].pageItems), ibwMark = null;
  function glassInner(abi) { var r = glass.artboards[abi].artboardRect; for (var t = 0; t < gTops.length; t++) { var inn = gTops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r)) < 20) return inn; } return null; }
  var g1i = glassInner(1);
  for (i = 0; i < g1i.pageItems.length; i++) if (g1i.pageItems[i].name == "Logo") { var lg = g1i.pageItems[i]; for (var j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }
  app.preferences.PDFFileOptions.pageToOpen = 1;
  var stage = app.open(new File(PILLARS + "work/stage2.pdf")), lockSrc = null, sIt = arr(stage.layers[0].pageItems);
  for (i = 0; i < sIt.length; i++) for (j = 0; j < sIt[i].pageItems.length; j++) { var s = sIt[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockSrc) lockSrc = s; }
  var LK = lockSrc.duplicate(Lart, ElementPlacement.PLACEATEND); LK.name = "IBW 2026 Conference lockup";
  var gem = ibwMark.duplicate(Lart, ElementPlacement.PLACEATEND);
  stage.close(SaveOptions.DONOTSAVECHANGES); glass.close(SaveOptions.DONOTSAVECHANGES); doc.activate();
  var lkb = gb(LK), its = arr(LK.pageItems), digits = [], pill = null, conf = [], letters = [], oldGem = null;
  for (i = 0; i < its.length; i++) {
    var t = its[i], tb = gb(t), w = tb[2] - tb[0];
    if (t.typename == "GroupItem") oldGem = t;
    else if (w > (lkb[2] - lkb[0]) * 0.6) pill = t;
    else if (tb[1] < cy(lkb)) conf.push(t);
    else if (tb[0] - lkb[0] > (lkb[2] - lkb[0]) * 0.62) digits.push(t);
    else letters.push(t);
  }
  log("lockup roles: digits " + digits.length + " letters " + letters.length + " conf " + conf.length + " pill " + !!pill + " gem " + !!oldGem);
  var db = null; for (i = 0; i < digits.length; i++) { var d0 = gb(digits[i]); db = db ? [Math.min(db[0], d0[0]), Math.max(db[1], d0[1]), Math.max(db[2], d0[2]), Math.min(db[3], d0[3])] : d0; digits[i].remove(); }
  for (i = 0; i < letters.length; i++) paint(letters[i], INK);
  paint(pill, INK); for (i = 0; i < conf.length; i++) paint(conf[i], YEL);
  var ob = gb(oldGem); gem.move(LK, ElementPlacement.PLACEATEND);
  var nb = gb(gem), ms = (ob[2] - ob[0]) / (nb[2] - nb[0]) * 100; gem.resize(ms, ms, true, true, true, true, ms, Transformation.CENTER);
  nb = gb(gem); gem.translate(cx(ob) - cx(nb), cy(ob) - cy(nb)); oldGem.remove();
  function font(names) { for (var i = 0; i < names.length; i++) try { return app.textFonts.getByName(names[i]); } catch (e) {} throw new Error("font missing: " + names.join("/")); }
  function inkB(tf) { var d = tf.duplicate(); var o = d.createOutline(); var bb = gb(o); o.remove(); return bb; }
  var yr = Lart.textFrames.add(); yr.contents = "2026"; yr.name = "Year";
  yr.textRange.characterAttributes.textFont = font(["JostItalic-Light", "JostItalic-Regular", "Jost-Italic"]);
  yr.textRange.characterAttributes.size = 100; yr.textRange.characterAttributes.fillColor = INK;
  var ib = inkB(yr); yr.textRange.characterAttributes.size = 100 * (db[1] - db[3]) / (ib[1] - ib[3]);
  ib = inkB(yr); yr.translate(db[0] - ib[0], db[3] - ib[3]); yr.move(LK, ElementPlacement.PLACEATEND);
  LK.hidden = true;
  function lockup(id, x, y, w, h) { var d = LK.duplicate(Lart, ElementPlacement.PLACEATEND); d.hidden = false; d.name = "IBW 2026 Conference lockup"; fit(d, id, x, y, w, h); return own(id, d, 2.5); }

  // ---------- type
  var XB = font(["Montserrat-ExtraBold"]), BD = font(["Montserrat-Bold"]), SB = font(["Montserrat-SemiBold", "Montserrat-Bold"]);
  function type(str, f, capIn, track, color) {
    var tf = Lart.textFrames.add(); tf.contents = str; tf.name = str;
    var a = tf.textRange.characterAttributes; a.textFont = f; a.size = 100; a.tracking = track || 0; a.fillColor = color || INK;
    var b0 = inkB(tf); a.size = 100 * capIn * IN / (b0[1] - b0[3]); return tf;
  }
  function fitWidth(tf, wIn) { var b0 = inkB(tf); tf.textRange.characterAttributes.size *= wIn * IN / (b0[2] - b0[0]); return tf; }
  function placeInk(tf, id, x, y, anchor) {
    var b0 = inkB(tf), c = P(id, x, y); tf.translate(c[0] - (anchor == "tc" ? cx(b0) : b0[0]), c[1] - (anchor == "cc" ? cy(b0) : b0[1])); return inkB(tf);
  }
  // black "STAGE" tag: yellow letters on a black block, sized from the letters' cap height; returns the group
  function tag(id, capIn, padX, padY) {
    var g = Lart.groupItems.add(); g.name = "STAGE tag";
    var tf = type("STAGE", XB, capIn, 140, YEL), tb0 = inkB(tf);
    var w = (tb0[2] - tb0[0]) / IN + 2 * padX, h = capIn + 2 * padY;
    var r = g.pathItems.rectangle(tb0[1] + padY * IN, tb0[0] - padX * IN, w * IN, h * IN); r.fillColor = INK; r.stroked = false; r.name = "tag";
    tf.move(g, ElementPlacement.PLACEATBEGINNING); return g;
  }

  // ---------- backgrounds: clip group (trim + bleed) with the panel colour
  function bg(id, color) {
    var q = PN[id], r = q.rect, g = Lbg.groupItems.add(); g.name = id + " background";
    var y = g.pathItems.rectangle(r[1], r[0], r[2] - r[0], r[1] - r[3]); y.fillColor = color; y.stroked = false; y.name = "panel colour";
    var c = g.pathItems.rectangle(r[1], r[0], r[2] - r[0], r[1] - r[3]); c.move(g, ElementPlacement.PLACEATBEGINNING); c.clipping = true; g.clipped = true;
    BG[id] = g; return g;
  }
  for (k = 0; k < IDS.length; k++) bg(IDS[k], IDS[k] == "D" ? INK : YEL);

  // ======================= A  TOP FASCIA 180 x 30: [mark BINANCE] [STAGE tag], IBW lockups over the pillars
  var LH = 11.5, cap = LH * CAPR;
  var aLogo = logo("full", "Binance logo"); fit(aLogo, "A", 0, 0, 999, LH);
  var aTag = tag("A", cap * 0.7, cap * 0.62, cap * 0.5);
  var lw = (gb(aLogo)[2] - gb(aLogo)[0]) / IN, tw = (gb(aTag)[2] - gb(aTag)[0]) / IN, GAP = 3.4, x0A = 90 - (lw + GAP + tw) / 2;
  moveTo(aLogo, "A", x0A + lw / 2, 15, "cc");
  var wb = toIn("A", gb(aLogo)); // centre the tag on the wordmark's letters (the mark is taller than the letters)
  moveTo(aTag, "A", x0A + lw + GAP + tw / 2, 15, "cc");
  own("A", aLogo, 3); own("A", aTag, 3);
  lockup("A", 15, 15, 24, 10.5); lockup("A", 165, 15, 24, 10.5);
  log("A lockup " + (lw + GAP + tw).toFixed(1) + " in wide");

  // ======================= C  RIGHT PILLAR 30 x 126: logo, 300+ / MILLION USERS / TRUST BINANCE, app, binance.com
  var cL = 3.5, cW = 30 - 2 * cL;
  var cLogo = logo("full", "Binance logo"); fit(cLogo, "C", 15, 0, 14, 99); moveTo(cLogo, "C", cL, 8, "tl"); own("C", cLogo, 2);
  var h1 = fitWidth(type("300+", XB, 5, -20), cW); var h1b = placeInk(h1, "C", cL, 16.5, "tl"); own("C", h1, 2);
  var y = (h1b[1] - h1b[3]) / IN + 16.5 + 2.6;
  var l1 = fitWidth(type("MILLION USERS", XB, 2, 10), cW), l2 = fitWidth(type("TRUST BINANCE", XB, 2, 10), cW);
  var c1 = (inkB(l1)[1] - inkB(l1)[3]) / IN, c2 = (inkB(l2)[1] - inkB(l2)[3]) / IN, cs = Math.min(c1, c2);   // same cap height, justified widths
  l1.textRange.characterAttributes.size *= cs / c1; l2.textRange.characterAttributes.size *= cs / c2; fitWidthTrack(l1, cW); fitWidthTrack(l2, cW);
  function fitWidthTrack(tf, wIn) { for (var n = 0; n < 6; n++) { var b0 = inkB(tf), cur = (b0[2] - b0[0]) / IN, a = tf.textRange.characterAttributes, ch = tf.contents.length - 1;
    a.tracking += (wIn - cur) * IN / ch / a.size * 1000; } }
  placeInk(l1, "C", cL, y, "tl"); placeInk(l2, "C", cL, y + cs * 1.55, "tl"); own("C", l1, 2); own("C", l2, 2);
  var hEnd = y + cs * 2.55;
  doc.activeLayer = Lart;
  var ph = Lart.placedItems.add(); ph.file = new File(PKG + "Links/Binance_App_Phone.png"); ph.name = "Binance app (linked)";
  fit(ph, "C", 15, 0, 15, 99); var phH = (gb(ph)[1] - gb(ph)[3]) / IN, phTop = hEnd + 4.2; moveTo(ph, "C", 15, phTop, "tc"); own("C", ph, 2.5);
  var url = type("binance.com", BD, 1.1, 30); placeInk(url, "C", 15, phTop + phH + 2.8, "tc"); own("C", url, 2);
  log("C: 300+ cap " + ((h1b[1] - h1b[3]) / IN).toFixed(2) + ", lines cap " + cs.toFixed(2) + ", phone " + phTop.toFixed(1) + "-" + (phTop + phH).toFixed(1));

  // ======================= D  INSIDE SIDES 24 x 126 (x2): black reveal, yellow mark at eye level
  own("D", (function () { var m = logo("mark", "Binance mark", YEL); fit(m, "D", 12, 126 - 64, 9, 9); return m; })(), null);

  // ======================= E  OUTSIDE SIDES 24 x 156 (x2): mark in the fascia band, vertical wordmark
  var eM = logo("mark", "Binance mark"); fit(eM, "E", 12, 15, 12, 12); own("E", eM, 2.5);
  var eW = logo("word", "Binance wordmark vertical"); eW.rotate(90); fit(eW, "E", 12, 74, 99, 62); own("E", eW, 2.5);

  // ======================= F  LEFT PROJECTING 36 x 72: stacked BINANCE / STAGE sign at eye level
  var fM = logo("mark", "Binance mark"); fit(fM, "F", 18, 0, 15, 15); moveTo(fM, "F", 18, 6.5, "tc"); own("F", fM, 2.5);
  var fW = logo("word", "Binance wordmark"); fit(fW, "F", 18, 0, 28, 99); var fwH = (gb(fW)[1] - gb(fW)[3]) / IN; moveTo(fW, "F", 18, 6.5 + 15 + 4, "tc"); own("F", fW, 2);
  var fT = tag("F", fwH * 0.7, fwH * 0.62, fwH * 0.5); moveTo(fT, "F", 18, 6.5 + 15 + 4 + fwH + 2.6, "tc"); own("F", fT, 2);

  // ======================= G  RIGHT PANEL 18 x 96: mark + vertical wordmark
  var gM = logo("mark", "Binance mark"); fit(gM, "G", 9, 0, 10.5, 10.5); moveTo(gM, "G", 9, 6, "tc"); own("G", gM, 2.5);
  var gW = logo("word", "Binance wordmark vertical"); gW.rotate(90); fit(gW, "G", 9, 45, 99, 44); own("G", gW, 2.5);

  // ---------- diamond halftone (6" grid, centres 3" in from every edge, so the grid meets itself across each fold)
  var SMAX = 2.55;
  function opening(u, v) { var dx = Math.max(30 - u, 0, u - 150), dy = Math.max(30 - v, 0); return Math.sqrt(dx * dx + dy * dy); }
  function rectD(x, y, r) { var dx = Math.max(r[0] - x, 0, x - r[2]), dy = Math.max(r[1] - y, 0, y - r[3]); return Math.sqrt(dx * dx + dy * dy); }
  function masked(id, x, y, s) { var m = 1; for (var i = 0; i < MASK[id].length; i++) { var mm = MASK[id][i]; m = Math.min(m, clamp((rectD(x, y, mm[0]) - s - mm[1]) / 5, 0, 1)); } return m; }
  // height above the floor of a grid row: every face stands on the floor, and all heights are multiples of 6"
  function rise(id, y) { return clamp((54 - (PN[id].h - y)) / 48, 0, 1); }
  var SIZE = {B: rise, C: rise, E: rise, F: rise, G: rise};
  var nd = 0;
  for (var id in SIZE) {
    var q = PN[id], hg = BG[id].groupItems.add(); hg.name = "diamond halftone"; hg.move(BG[id], ElementPlacement.PLACEATEND); hg.move(BG[id].pathItems[1], ElementPlacement.PLACEBEFORE);
    for (var gx = 3; gx < q.w; gx += 6) for (var gy = 3; gy < q.h; gy += 6) {
      var t0 = SIZE[id](id, gy), s0 = SMAX * t0; if (s0 < 0.45) continue;
      s0 *= masked(id, gx, gy, s0); if (s0 < 0.45) continue;
      var a = P(id, gx, gy - s0), bb2 = P(id, gx + s0, gy), c3 = P(id, gx, gy + s0), d4 = P(id, gx - s0, gy);
      var dm = hg.pathItems.add(); dm.setEntirePath([a, bb2, c3, d4]); dm.closed = true; dm.filled = true; dm.fillColor = TONE; dm.stroked = false; nd++;
    }
  }
  log("halftone diamonds " + nd);

  // ======================= PREVIEW (bottom, not for print): front elevation from the real artwork, mockup frame, side faces, key
  var V = PN.PREVIEW, K = 1 / 4;
  function PV(x, y) { return [V.rect[0] + x * IN, V.rect[1] - y * IN]; }
  var pbg = Lprev.pathItems.rectangle(V.rect[1], V.rect[0], V.rect[2] - V.rect[0], V.rect[1] - V.rect[3]); pbg.fillColor = cmyk(0, 0, 2, 6); pbg.stroked = false; pbg.name = "preview backdrop";
  function ptext(s, f, capIn, x, y, color) { var tf = type(s, f, capIn, 0, color || INK); tf.move(Lprev, ElementPlacement.PLACEATBEGINNING); var b0 = inkB(tf), c = PV(x, y); tf.translate(c[0] - b0[0], c[1] - b0[1]); return tf; }
  ptext("PREVIEW  -  NOT FOR PRINT", XB, 1.5, 3, 2.4);
  ptext("IBW 2026  |  Binance Arch at the Binance Stage entry  |  15' W x 13' H x 2' D, with branding panels F and G", SB, 0.7, 3, 5.0);
  // faces in elevation (u, v of each trim's top-left); F last, it stands in front of B
  var EX = 3.5 + 15 * K, EY = 8.4;
  function face(id, u, v, px, py) {
    var g = Lprev.groupItems.add(); g.name = id + " (elevation)";
    ART[id].duplicate(g, ElementPlacement.PLACEATEND); BG[id].duplicate(g, ElementPlacement.PLACEATEND);
    var q = PN[id], t0 = P(id, 0, 0), cr = g.pathItems.rectangle(t0[1], t0[0], q.w * IN, q.h * IN); cr.clipping = true; g.clipped = true;
    g.resize(K * 100, K * 100, true, true, true, true, K * 100, Transformation.TOPLEFT);
    var gbx = gb(g), c = PV(px != null ? px : EX + u * K, py != null ? py : EY + v * K); g.translate(c[0] - gbx[0], c[1] - gbx[1]); return g;
  }
  var op = Lprev.pathItems.rectangle(PV(EX + 30 * K, EY + 30 * K)[1], PV(EX + 30 * K, 0)[0], 120 * K * IN, 126 * K * IN); op.fillColor = cmyk(30, 20, 15, 80); op.stroked = false; op.name = "opening";
  face("A", 0, 0); face("B", 0, 30); face("C", 150, 30); face("G", 180, 60); face("F", -15, 84);
  var fl = Lprev.pathItems.add(); fl.setEntirePath([PV(2, EY + 156 * K), PV(EX + 201 * K, EY + 156 * K)]); fl.stroked = true; fl.strokeColor = cmyk(0, 0, 0, 55); fl.strokeWidth = 2; fl.filled = false;
  var hx = EX + 92 * K, fy = EY + 156 * K, hc = cmyk(0, 0, 0, 45);   // 5'9" figure
  var hd = Lprev.pathItems.ellipse(PV(hx, fy - 69 * K)[1], PV(hx - 4.4 * K, 0)[0], 8.8 * K * IN, 9.5 * K * IN); hd.fillColor = hc; hd.stroked = false;
  var bd = Lprev.pathItems.roundedRectangle(PV(0, fy - 58 * K)[1], PV(hx - 8 * K, 0)[0], 16 * K * IN, 58 * K * IN, 4 * K * IN, 4 * K * IN); bd.fillColor = hc; bd.stroked = false;
  ptext("Front elevation  1:4  (figure 5'9\")", SB, 0.6, 3.5, 49.6, cmyk(0, 0, 0, 70));
  // mockup frame (the render image is placed into it after the panels are rendered: add_mockup.jsx)
  var mf = Lprev.pathItems.rectangle(PV(61, 8.4)[1], PV(61, 8.4)[0], 51.8 * IN, 39 * IN); mf.filled = false; mf.stroked = true; mf.strokeColor = cmyk(0, 0, 0, 30); mf.strokeWidth = 1; mf.name = "MOCKUP FRAME";
  ptext("On the venue render", SB, 0.6, 61, 49.6, cmyk(0, 0, 0, 70));
  // side faces D and E at the same scale
  face("D", 0, 0, 118.5, EY + 30 * K); face("E", 0, 0, 128, EY);
  ptext("D inside x2", SB, 0.55, 118.5, 49.6, cmyk(0, 0, 0, 70)); ptext("E outside x2", SB, 0.55, 127.2, 49.6, cmyk(0, 0, 0, 70));
  // key
  var KX = 142, KY = 8.6, rows = [["A", "Top fascia", "15' x 2'6\"", "Fabric, 3\" bleed"], ["B", "Left pillar below fascia", "2'6\" x 10'6\"", "Fabric, 3\" bleed"], ["C", "Right pillar below fascia", "2'6\" x 10'6\"", "Fabric, 3\" bleed"],
    ["D", "Pillar inside sides  x2", "2' x 10'6\"", "Fabric, 3\" bleed"], ["E", "Pillar outside sides  x2", "2' x 13'", "Fabric, 3\" bleed"], ["F", "Left projecting panel", "3' x 6'", "Vinyl, 1\" bleed"], ["G", "Right additional panel", "1'6\" x 8'", "Vinyl, 1\" bleed"]];
  ptext("PANELS", XB, 0.8, KX, KY);
  for (i = 0; i < rows.length; i++) { var ry = KY + 2.6 + i * 2.2;
    var cc = Lprev.pathItems.ellipse(PV(KX, ry - 0.2)[1], PV(KX, 0)[0], 1.4 * IN, 1.4 * IN); cc.fillColor = INK; cc.stroked = false;
    var lt = type(rows[i][0], XB, 0.62, 0, YEL); lt.move(Lprev, ElementPlacement.PLACEATBEGINNING); var lb2 = inkB(lt), lc = PV(KX + 0.7, ry + 0.5); lt.translate(lc[0] - cx(lb2), lc[1] - cy(lb2));
    ptext(rows[i][1], BD, 0.6, KX + 2.3, ry + 0.2); ptext(rows[i][2], SB, 0.6, KX + 20, ry + 0.2); ptext(rows[i][3], SB, 0.6, KX + 30, ry + 0.2, cmyk(0, 0, 0, 60)); }
  var SWY = KY + 2.6 + 7 * 2.2 + 1.6; ptext("COLOURS", XB, 0.8, KX, SWY);
  var sw = [[YEL, "Binance Yellow  C0 M25 Y100 K0  (#F0B90B)"], [TONE, "Yellow tone  C0 M36 Y100 K3  (diamond halftone)"], [INK, "Binance Black  C60 M40 Y40 K100"]];
  for (i = 0; i < sw.length; i++) { var sy = SWY + 2.6 + i * 2.2, sq = Lprev.pathItems.rectangle(PV(KX, sy - 0.2)[1], PV(KX, 0)[0], 1.4 * IN, 1.4 * IN); sq.fillColor = sw[i][0]; sq.stroked = false; ptext(sw[i][1], SB, 0.6, KX + 2.3, sy + 0.2); }
  ptext("Type: Montserrat ExtraBold / Bold, outlined in the PRINT file.", SB, 0.5, KX, SWY + 2.6 + 3 * 2.2 + 0.6, cmyk(0, 0, 0, 60)); ptext("Image: Binance app, linked from Links/, 149 ppi at size.", SB, 0.5, KX, SWY + 2.6 + 3 * 2.2 + 1.8, cmyk(0, 0, 0, 60));

  // ---------- guides (non-printing)
  var MAG = cmyk(0, 100, 0, 0), CYN = cmyk(100, 0, 0, 0), RED = cmyk(0, 90, 90, 0);
  function box(id, x, y, w, h, col, dash, name) { var a = P(id, x, y), r = Lg.pathItems.rectangle(a[1], a[0], w * IN, h * IN); r.filled = false; r.stroked = true; r.strokeColor = col; r.strokeWidth = 2; if (dash) r.strokeDashes = [12, 8]; r.name = name; return r; }
  function note(id, x, y, s, size) { var t = Lg.textFrames.add(); t.contents = s; var a = t.textRange.characterAttributes; a.textFont = BD; a.size = size || 28; a.fillColor = MAG; var c = P(id, x, y); t.translate(c[0] - gb(t)[0], c[1] - gb(t)[1]); return t; }
  for (k = 0; k < IDS.length; k++) {
    var qq = PN[IDS[k]], sf = qq.mat == "Fabric" ? 3 : 1.5;
    box(IDS[k], 0, 0, qq.w, qq.h, MAG, false, "TRIM"); box(IDS[k], sf, sf, qq.w - 2 * sf, qq.h - 2 * sf, CYN, true, "SAFE " + sf + "in");
    note(IDS[k], 0.6, qq.h - 1.6, IDS[k] + " - " + qq.title + " - " + ftin(qq.w) + " x " + ftin(qq.h) + " trim, " + qq.b + "in bleed, " + qq.mat + (qq.qty > 1 ? ", QTY " + qq.qty : ""), IDS[k] == "A" ? 40 : 22);
  }
  var hide = box("B", 0, 54, 21, 72, RED, false, "F covers this (no visibility)"); hide.filled = true; hide.fillColor = cmyk(0, 60, 60, 0); hide.opacity = 35;
  box("B", 21, 54, 9, 72, RED, true, "9in visible strip beside opening"); note("B", 1, 58, "HIDDEN BY F", 30);
  Lg.printable = false; Lg.locked = true;

  for (key in M) M[key].remove(); LK.remove();
  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true; so.embedICCProfile = true;
  doc.saveAs(new File(OUT), so); log("saved " + doc.fullName.fsName);
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return LOG.join("\n");
})();
