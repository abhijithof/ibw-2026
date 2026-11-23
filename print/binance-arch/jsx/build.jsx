#target illustrator
// IBW 2026 Binance Arch: all 7 printable faces (spec: Binance Arch guideline slides), one artboard each = trim + bleed.
//   A top fascia 15'x2'6" | B/C pillars 2'6"x10'6" (fabric, 3" bleed) | D inside sides 2'x10'6" (x2) | E outside sides 2'x13' (x2)
//   F left projecting 3'x6' (vinyl, 1" bleed) | G right panel 1'6"x8' (vinyl, 1" bleed). A/D/E bleed is not in the spec: 3" like the fabric.
// Sources: Binance logo SVG (mark + wordmark, recoloured), IBW 2026 CONFERENCE lockup (ibw-pillars stage2.pdf) with the native gem
// from glass.ai, Binance's homepage app visual (linked from Links/). Opens and closes only its own source files.
(function () {
  var IN = 72, LOG = [];
  var ROOT = "C:/Users/USER/binance-arch/", PILLARS = "C:/Users/USER/ibw-pillars/";
  var PKG = "C:/Users/USER/Downloads/IBW2026_Binance_Arch/";
  function log(s) { LOG.push(s); }
  function gb(i) { return i.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var o = []; for (var i = 0; i < c.length; i++) o.push(c[i]); return o; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;

  // ---------- document: artboards laid out in inches from the top-left, all inside Illustrator's 227" canvas
  var SHEET = [220, 204];
  var doc = app.documents.add(DocumentColorSpace.CMYK, SHEET[0] * IN, SHEET[1] * IN);
  doc.activate();
  doc.rasterEffectSettings.resolution = 300;   // the IBW gem's live effects rasterise at this (default 72 = soft print)
  var O = doc.artboards[0].artboardRect, OX = O[0], OY = O[1];
  // name, trim w, trim h (inches), bleed, sheet x, sheet y, qty, material
  var PANELS = [
    ["A", "Top Fascia", 180, 30, 3, 0, 0, 1, "Fabric"],
    ["B", "Left Pillar below fascia", 30, 126, 3, 0, 42, 1, "Fabric"],
    ["C", "Right Pillar below fascia", 30, 126, 3, 42, 42, 1, "Fabric"],
    ["D", "Pillar Inside Sides (L+R)", 24, 126, 3, 84, 42, 2, "Fabric"],
    ["E", "Pillar Outside Sides (L+R)", 24, 156, 3, 120, 42, 2, "Fabric"],
    ["F", "Left Projecting Panel", 36, 72, 1, 156, 42, 1, "Vinyl"],
    ["G", "Right Additional Panel", 18, 96, 1, 200, 42, 1, "Vinyl"]];
  var ftin = function (n) { var f = Math.floor(n / 12), i = n - f * 12; return f + "'" + (i ? i + '"' : ""); };
  var PN = {};
  for (var k = 0; k < PANELS.length; k++) {
    var p = PANELS[k], b = p[4], x0 = OX + p[5] * IN, y0 = OY - p[6] * IN;
    var rect = [x0, y0, x0 + (p[2] + 2 * b) * IN, y0 - (p[3] + 2 * b) * IN];
    var ab = k == 0 ? doc.artboards[0] : doc.artboards.add(rect);
    ab.artboardRect = rect;
    ab.name = p[0] + " - " + p[1] + " - " + ftin(p[2]) + " x " + ftin(p[3]) + " trim + " + b + "in bleed" + (p[7] > 1 ? " - QTY " + p[7] : "");
    PN[p[0]] = {k: k, w: p[2], h: p[3], b: b, rect: rect, qty: p[7], mat: p[8], title: p[1]};
  }
  // inches from the panel's TRIM top-left -> document point
  function P(id, x, y) { var q = PN[id]; return [q.rect[0] + (q.b + x) * IN, q.rect[1] - (q.b + y) * IN]; }

  // ---------- colours: global process swatches so the whole arch can be retuned in one place
  function swatch(name, c, m, y, kk) {
    var col = new CMYKColor(); col.cyan = c; col.magenta = m; col.yellow = y; col.black = kk;
    var s = doc.spots.add(); s.color = col; s.colorType = ColorModel.PROCESS;
    s.name = name;   // swatch names max ~30 chars
    var sc = new SpotColor(); sc.spot = s; sc.tint = 100; return sc;
  }
  var YEL = swatch("Binance Yellow F0B90B", 0, 25, 100, 0);
  var TONE = swatch("Binance Yellow Tone", 0, 33, 100, 2);
  var INK = swatch("Binance Black Rich", 60, 40, 40, 100);
  var WHT = new CMYKColor(); WHT.cyan = WHT.magenta = WHT.yellow = WHT.black = 0;

  // ---------- layers (bottom -> top)
  var Lbg = doc.layers[0]; Lbg.name = "Background (yellow + tone pattern)";
  function layer(n) { var l = doc.layers.add(); l.name = n; return l; }
  var Lart = layer("Artwork (logos, type, image)");
  var Lg = layer("Guides - trim, safe, concealed (NON-PRINTING)");

  function paint(item, color) {
    if (item.typename == "PathItem") { item.filled = true; item.fillColor = color; item.stroked = false; }
    else if (item.typename == "CompoundPathItem") { for (var i = 0; i < item.pathItems.length; i++) paint(item.pathItems[i], color); }
    else if (item.typename == "GroupItem") { for (var j = 0; j < item.pageItems.length; j++) paint(item.pageItems[j], color); }
    else if (item.typename == "TextFrame") item.textRange.characterAttributes.fillColor = color;
  }
  // scale uniformly so the item fits w x h inches, centred on (x, y) of a panel
  function fit(item, id, x, y, w, h) {
    var bb = gb(item), sc = Math.min(w * IN / (bb[2] - bb[0]), h * IN / (bb[1] - bb[3])) * 100;
    item.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);
    bb = gb(item); var c = P(id, x, y); item.translate(c[0] - cx(bb), c[1] - cy(bb));
    return gb(item);
  }
  function moveTo(item, id, x, y, anchor) {   // anchor: "tl" top-left or "tc" top-centre of the item's bounds
    var bb = gb(item), c = P(id, x, y);
    item.translate(c[0] - (anchor == "tc" ? cx(bb) : bb[0]), c[1] - bb[1]);
  }

  // ---------- Binance logo masters (official SVG): mark = 5 paths left of x 160, wordmark = the rest
  var svg = app.open(new File(ROOT + "assets/binance_logo.svg"));
  var src = [];
  (function walk(c) { for (var n = 0; n < c.pageItems.length; n++) { var e = c.pageItems[n];
    if (e.typename == "GroupItem") walk(e); else if (e.typename == "CompoundPathItem" || (e.typename == "PathItem" && !e.clipping)) src.push(e); } })(svg.layers[0]);
  var minX = 1e9; for (var i = 0; i < src.length; i++) minX = Math.min(minX, gb(src[i])[0]);
  var mk = svg.layers[0].groupItems.add(), wd = svg.layers[0].groupItems.add();
  for (i = 0; i < src.length; i++) (gb(src[i])[0] - minX < 170 ? src[i].move(mk, ElementPlacement.PLACEATEND) : src[i].move(wd, ElementPlacement.PLACEATEND));
  log("svg leaves " + src.length + ": mark " + mk.pageItems.length + ", word " + wd.pageItems.length);
  var full = svg.layers[0].groupItems.add(); mk.duplicate(full, ElementPlacement.PLACEATEND); wd.duplicate(full, ElementPlacement.PLACEATEND);
  var M = {mark: mk.duplicate(Lart, ElementPlacement.PLACEATEND), word: wd.duplicate(Lart, ElementPlacement.PLACEATEND), full: full.duplicate(Lart, ElementPlacement.PLACEATEND)};
  svg.close(SaveOptions.DONOTSAVECHANGES);
  for (var key in M) { paint(M[key], INK); M[key].hidden = true; }
  function logo(kind, id, name, color) {
    var d = M[kind].duplicate(Lart, ElementPlacement.PLACEATEND); d.hidden = false; d.name = name + " (" + id + ")";
    if (color) paint(d, color); return d;
  }
  log("logo masters ok");

  // ---------- IBW 2026 CONFERENCE lockup, recoloured for yellow: letters + pill black, CONFERENCE yellow, gem native
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var t = g.pageItems[i]; if (t.typename == "PathItem" && t.clipping) return t; } return null; }
  var glass = app.open(new File(PILLARS + "work/glass.ai")), gTops = arr(glass.layers[0].pageItems), ibwMark = null;
  function glassInner(abi) { var r = glass.artboards[abi].artboardRect; for (var t = 0; t < gTops.length; t++) { var inn = gTops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r)) < 20) return inn; } return null; }
  var g1i = glassInner(1);
  for (i = 0; i < g1i.pageItems.length; i++) if (g1i.pageItems[i].name == "Logo") { var lg = g1i.pageItems[i]; for (var j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }
  app.preferences.PDFFileOptions.pageToOpen = 1;
  var stage = app.open(new File(PILLARS + "work/stage2.pdf")), lockSrc = null, sIt = arr(stage.layers[0].pageItems);
  for (i = 0; i < sIt.length; i++) for (j = 0; j < sIt[i].pageItems.length; j++) { var s = sIt[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockSrc) lockSrc = s; }
  var LK = lockSrc.duplicate(Lart, ElementPlacement.PLACEATEND); LK.name = "IBW 2026 Conference lockup (master)";
  var gem = ibwMark.duplicate(Lart, ElementPlacement.PLACEATEND);
  stage.close(SaveOptions.DONOTSAVECHANGES); glass.close(SaveOptions.DONOTSAVECHANGES);
  doc.activate();
  // items by role (indices from the inspected source): 0-3 year "2025" digits, 15-17 "IBW", 14 pill, 4-13 CONFERENCE, 18 gem
  var lkb = gb(LK), its = arr(LK.pageItems), digits = [], pill = null, conf = [], letters = [], oldGem = null;
  for (i = 0; i < its.length; i++) {
    var t = its[i], tb = gb(t), w = tb[2] - tb[0], h = tb[1] - tb[3];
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
  function lockup(id, x, y, w, h) { var d = LK.duplicate(Lart, ElementPlacement.PLACEATEND); d.hidden = false; d.name = "IBW 2026 Conference lockup (" + id + ")"; fit(d, id, x, y, w, h); return d; }
  log("ibw lockup ok");

  // ---------- type
  var XB = font(["Montserrat-ExtraBold"]), BD = font(["Montserrat-Bold"]);
  // point text sized so its ink (cap) height is capIn inches; returns the frame
  function type(str, f, capIn, track, name) {
    var tf = Lart.textFrames.add(); tf.contents = str; tf.name = name || str;
    var a = tf.textRange.characterAttributes; a.textFont = f; a.size = 100; a.tracking = track || 0; a.fillColor = INK;
    var b0 = inkB(tf); a.size = 100 * capIn * IN / (b0[1] - b0[3]); return tf;
  }
  function placeInk(tf, id, x, y, anchor) {   // put the INK box's top-left (or top-centre) at panel inches
    var b0 = inkB(tf), c = P(id, x, y); tf.translate(c[0] - (anchor == "tc" ? cx(b0) : b0[0]), c[1] - b0[1]); return inkB(tf);
  }

  // ---------- backgrounds: each panel = clip group (trim+bleed) with flat yellow and optional big tone-on-tone mark
  function bg(id, tone) {
    var q = PN[id], r = q.rect, g = Lbg.groupItems.add(); g.name = id + " background";
    var y = g.pathItems.rectangle(r[1], r[0], r[2] - r[0], r[1] - r[3]); y.fillColor = YEL; y.stroked = false; y.name = "Binance Yellow";
    if (tone) { var t = M.mark.duplicate(g, ElementPlacement.PLACEATBEGINNING); t.hidden = false; paint(t, TONE); t.name = "tone mark"; fit(t, id, tone[0], tone[1], tone[2], tone[2]); }
    var c = g.pathItems.rectangle(r[1], r[0], r[2] - r[0], r[1] - r[3]); c.move(g, ElementPlacement.PLACEATBEGINNING); c.clipping = true; g.clipped = true;
    return g;
  }

  // ======================= A  TOP FASCIA 180 x 30 =======================
  bg("A");
  var aLogo = logo("full", "A", "Binance logo"), LH = 10.2;
  fit(aLogo, "A", 90, 0, 999, LH); var alb = gb(aLogo);
  var stg = type("STAGE", XB, 4.7, 60, "STAGE");
  var blockH = LH + 2.6 + 4.7, top0 = (30 - blockH) / 2;
  moveTo(aLogo, "A", 90, top0, "tc");
  placeInk(stg, "A", 90, top0 + LH + 2.6, "tc");
  lockup("A", 15, 15, 24, 10); lockup("A", 165, 15, 24, 10);

  // ======================= B  LEFT PILLAR 30 x 126 (F hides x 0-21 of the lower 72") =======================
  bg("B", [15, 27, 40]);

  // ======================= C  RIGHT PILLAR 30 x 126 =======================
  bg("C", [22, 108, 44]);
  var cL = 3.5;
  var cLogo = logo("full", "C", "Binance logo"); fit(cLogo, "C", 15, 0, 15, 99); moveTo(cLogo, "C", cL, 9, "tl");
  var lines = ["300+", "MILLION", "USERS", "TRUST", "BINANCE"], tfs = [], widest = 0;
  for (i = 0; i < lines.length; i++) { tfs.push(type(lines[i], XB, 3, -10, "Headline - " + lines[i])); var wb = inkB(tfs[i]); widest = Math.max(widest, wb[2] - wb[0]); }
  var cap = 3 * (30 - 2 * cL) * IN / widest, lead = cap * 1.32, hy = 19;
  for (i = 0; i < tfs.length; i++) { tfs[i].textRange.characterAttributes.size *= cap / 3; placeInk(tfs[i], "C", cL, hy + i * lead, "tl"); }
  var hEnd = hy + 4 * lead + cap;
  // Binance app visual (linked): Binance homepage art, 2x Real-ESRGAN -> 2080 px, 14" wide = ~149 ppi
  doc.activeLayer = Lart;
  var ph = Lart.placedItems.add(); ph.file = new File(PKG + "Links/Binance_App_Phone.png"); ph.name = "Binance app (linked)";
  fit(ph, "C", 15, 0, 14, 99); var phb = gb(ph), phTop = hEnd + 5; moveTo(ph, "C", 15, phTop, "tc");
  var phH = (phb[1] - phb[3]) / IN;
  var url = type("binance.com", BD, 1.15, 20, "binance.com"); placeInk(url, "C", 15, phTop + phH + 3, "tc");
  log("C: headline cap " + cap.toFixed(2) + "in, ends " + hEnd.toFixed(1) + ", phone " + phTop.toFixed(1) + "-" + (phTop + phH).toFixed(1));

  // ======================= D  INSIDE SIDES 24 x 126 (x2) =======================
  bg("D");
  fit(logo("mark", "D", "Binance mark"), "D", 12, 126 - 66, 8, 8);

  // ======================= E  OUTSIDE SIDES 24 x 156 (x2) =======================
  bg("E", [12, 150, 36]);
  fit(logo("mark", "E", "Binance mark"), "E", 12, 15, 11, 11);
  var eW = logo("word", "E", "Binance wordmark vertical"); eW.rotate(90); fit(eW, "E", 12, 82, 99, 62);

  // ======================= F  LEFT PROJECTING 36 x 72 =======================
  bg("F");
  var fW = logo("word", "F", "Binance wordmark vertical"); fW.rotate(90); fit(fW, "F", 18, 25.5, 99, 41);
  fit(logo("mark", "F", "Binance mark"), "F", 18, 58, 17, 17);

  // ======================= G  RIGHT PANEL 18 x 96 =======================
  bg("G");
  fit(logo("mark", "G", "Binance mark"), "G", 9, 11, 10, 10);
  var gW = logo("word", "G", "Binance wordmark vertical"); gW.rotate(90); fit(gW, "G", 9, 46, 99, 46);

  // ---------- guides (non-printing): trim, safe area, F overlap on B, panel notes
  var MAG = new CMYKColor(); MAG.magenta = 100; var CYN = new CMYKColor(); CYN.cyan = 100; var RED = new CMYKColor(); RED.magenta = 90; RED.yellow = 90;
  function box(id, x, y, w, h, col, dash, name) { var a = P(id, x, y), r = Lg.pathItems.rectangle(a[1], a[0], w * IN, h * IN); r.filled = false; r.stroked = true; r.strokeColor = col; r.strokeWidth = 2; if (dash) r.strokeDashes = [12, 8]; r.name = name; return r; }
  function note(id, x, y, s, size) { var t = Lg.textFrames.add(); t.contents = s; var a = t.textRange.characterAttributes; a.textFont = BD; a.size = size || 28; a.fillColor = MAG; var c = P(id, x, y); t.translate(c[0] - gb(t)[0], c[1] - gb(t)[1]); return t; }
  for (var id in PN) {
    var q = PN[id], sf = q.mat == "Fabric" ? 3 : 1.5;
    box(id, 0, 0, q.w, q.h, MAG, false, "TRIM " + q.w + "x" + q.h + "in");
    box(id, sf, sf, q.w - 2 * sf, q.h - 2 * sf, CYN, true, "SAFE " + sf + "in");
    note(id, 0.6, q.h - 1.6, id + " - " + q.title + " - " + ftin(q.w) + " x " + ftin(q.h) + " trim, " + q.b + "in bleed, " + q.mat + (q.qty > 1 ? ", QTY " + q.qty : ""), id == "A" ? 40 : 22);
  }
  var hide = box("B", 0, 54, 21, 72, RED, false, "F covers this (no visibility)"); hide.filled = true; var hc = new CMYKColor(); hc.magenta = 60; hc.yellow = 60; hide.fillColor = hc; hide.opacity = 35;
  box("B", 21, 54, 9, 72, RED, true, "9in visible strip beside opening");
  note("B", 1, 58, "HIDDEN BY F", 30);
  Lg.printable = false; Lg.locked = true;

  // ---------- clean up masters, save
  for (key in M) M[key].remove(); LK.remove();
  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true; so.embedICCProfile = true;
  doc.saveAs(new File(PKG + "IBW2026_Binance_Arch.ai"), so);
  log("saved " + doc.fullName.fsName);
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return LOG.join("\n");
})();
