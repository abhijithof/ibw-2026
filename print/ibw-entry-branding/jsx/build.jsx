#target illustrator
// IBW 2026 — Entry Branding (14' x 8'). Keeps the original aurora background and lays out:
//   left  : IBW 2026 CONFERENCE lockup, then sponsor tiers (Title → Bronze) under pill labels
//   right : MEDIA PARTNERS + COMMUNITY PARTNERS logo grids under hairline headlines
// Logos come from work/logos.txt (tier|label|name|svg path), sized by equal visual area per tier.
(function () {
  var ROOT = "C:/Users/USER/ibw-entry-branding/";
  var PILLARS = "C:/Users/USER/ibw-pillars/";
  var PKG = "C:/Users/USER/Downloads/IBW2026_Entry_Branding/";
  var LOG = [];
  function log(s) { LOG.push(s); flush(); }
  function flush() { var f = new File(ROOT + "work/build_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }
  function gb(it) { return it.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var a = []; for (var i = 0; i < c.length; i++) a.push(c[i]); return a; }
  function cmyk(c, m, y, k) { var o = new CMYKColor(); o.cyan = c; o.magenta = m; o.yellow = y; o.black = k; return o; }
  var WHITE = cmyk(0, 0, 0, 0), BLACK = cmyk(0, 0, 0, 100);
  function font(n) { for (var i = 0; i < n.length; i++) { try { return app.textFonts.getByName(n[i]); } catch (e) {} } throw new Error("font " + n.join("/")); }
  function ink(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }
  function uni(a, b) { return a ? [Math.min(a[0], b[0]), Math.max(a[1], b[1]), Math.max(a[2], b[2]), Math.min(a[3], b[3])] : b; }
  // ink bounds: union of visible leaves (clip paths bound their group; invisible / unfilled boxes skipped)
  function leafBounds(it) {
    var t = it.typename, b = null, i;
    if (t == "GroupItem") {
      if (it.clipped) { var c = findClip(it); if (c) return gb(c); }
      for (i = 0; i < it.pageItems.length; i++) { var r = leafBounds(it.pageItems[i]); if (r) b = uni(b, r); }
      return b;
    }
    if (it.hidden) return null;
    if (t == "PathItem") { if (it.clipping || (!it.filled && !it.stroked)) return null; return gb(it); }
    return gb(it);
  }

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var IN = 72;

  // ---------- IBW lockup sources (same as the branding-display build)
  var glass = app.open(new File(PILLARS + "work/glass.ai"));
  var gTops = arr(glass.layers[0].pageItems);
  function glassInner(abi) { var r = glass.artboards[abi].artboardRect; for (var t = 0; t < gTops.length; t++) { var inn = gTops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r)) < 20) return inn; } return null; }
  var g1i = glassInner(1), ibwMark = null, i, j;
  for (i = 0; i < g1i.pageItems.length; i++) if (g1i.pageItems[i].name == "Logo") { var lg = g1i.pageItems[i]; for (j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }
  app.preferences.PDFFileOptions.pageToOpen = 1;
  var stage = app.open(new File(PILLARS + "work/stage2.pdf")), lockup = null, sIt = arr(stage.layers[0].pageItems);
  for (i = 0; i < sIt.length; i++) for (j = 0; j < sIt[i].pageItems.length; j++) { var s = sIt[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockup) lockup = s; }
  log("sources mark " + !!ibwMark + " lockup " + !!lockup);

  // ---------- document = the supplied Entry Branding file (aurora kept, locked)
  var doc = app.open(new File(ROOT + "ref/entry_branding_original.ai"));
  var fld = new Folder(PKG); if (!fld.exists) fld.create();
  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true;
  doc.saveAs(new File(PKG + "IBW2026_Entry_Branding.ai"), so);
  var AB = doc.artboards[0].artboardRect, W = (AB[2] - AB[0]) / IN, H = (AB[1] - AB[3]) / IN;
  function P(x, y) { return [AB[0] + x * IN, AB[1] - y * IN]; }   // inches from TOP-left
  var Lbg = doc.layers[0]; Lbg.name = "Background — aurora (original)";
  function layer(n) { var l = doc.layers.add(); l.name = n; return l; }
  var Ltype = layer("Labels, headlines & dividers");
  var Lspon = layer("Sponsors");
  var Lmed = layer("Media Partners");
  var Lcom = layer("Community Partners");
  var Llock = layer("IBW 2026 lockup");
  var Lguide = layer("Guides — safe area (non-printing)"); Lguide.printable = false;
  log("artboard " + W + " x " + H + " in");

  function fit(item, xIn, yIn, wIn, hIn) {   // scale item so its ink fits w x h (inches) and centre it at (x,y)
    var b = leafBounds(item), bw = b[2] - b[0], bh = b[1] - b[3];
    var sc = Math.min(wIn * IN / bw, hIn * IN / bh) * 100;
    item.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);
    b = leafBounds(item); var c = P(xIn, yIn); item.translate(c[0] - cx(b), c[1] - cy(b));
    return leafBounds(item);
  }

  // ---------- IBW 2026 CONFERENCE lockup (native mark, live year) — top of left column
  var lk = lockup.duplicate(Llock, ElementPlacement.PLACEATEND); lk.name = "IBW 2026 Conference lockup";
  var lkb = gb(lk), row = [];
  for (i = 0; i < lk.pageItems.length; i++) { var li = lk.pageItems[i], lb = gb(li); if (li.typename != "GroupItem" && (lb[1] - lb[3]) < (lkb[1] - lkb[3]) * 0.45 && lb[1] > cy(lkb)) row.push(li); }
  row.sort(function (u, v) { return gb(u)[0] - gb(v)[0]; });
  var digits = row.slice(row.length - 4), db = null, dcol = null;
  for (i = 0; i < digits.length; i++) { db = uni(db, gb(digits[i])); if (!dcol) dcol = digits[i].typename == "CompoundPathItem" ? digits[i].pathItems[0].fillColor : digits[i].fillColor; digits[i].remove(); }
  for (i = 0; i < lk.pageItems.length; i++) if (lk.pageItems[i].typename == "GroupItem" && lk.pageItems[i].pageItems.length == 20) {
    var om = lk.pageItems[i], ob = gb(om), nm = ibwMark.duplicate(Llock, ElementPlacement.PLACEATEND); nm.move(lk, ElementPlacement.PLACEATEND);
    var nb = gb(nm), ms = (ob[2] - ob[0]) / (nb[2] - nb[0]) * 100; nm.resize(ms, ms, true, true, true, true, ms, Transformation.CENTER);
    nb = gb(nm); nm.translate(cx(ob) - cx(nb), cy(ob) - cy(nb)); om.remove(); break;
  }
  var yr = Llock.textFrames.add(); yr.contents = "2026"; yr.name = "Year";
  yr.textRange.characterAttributes.textFont = font(["JostItalic-Light", "JostItalic-Regular"]);
  yr.textRange.characterAttributes.size = 100; yr.textRange.characterAttributes.fillColor = dcol;
  var ib = ink(yr); yr.textRange.characterAttributes.size = 100 * (db[1] - db[3]) / (ib[1] - ib[3]);
  ib = ink(yr); yr.translate(db[0] - ib[0], db[3] - ib[3]); yr.move(lk, ElementPlacement.PLACEATEND);
  glass.close(SaveOptions.DONOTSAVECHANGES); stage.close(SaveOptions.DONOTSAVECHANGES);

  // ---------- layout grid (inches)
  var M = 6, LX0 = M, LX1 = 98, DIV = 101, RX0 = 104, RX1 = W - M, TOP = 6, BOT = H - 6;
  var LCX = (LX0 + LX1) / 2;
  var lkB = fit(lk, LCX, TOP + 4.6, 27, 9.2);
  var lockBottom = (AB[1] - lkB[3]) / IN;

  // ---------- read logos
  var mf = new File(ROOT + "work/logos.txt"); mf.encoding = "UTF-8"; mf.open("r");
  var tiers = {}, order = [];
  while (!mf.eof) { var ln = mf.readln(); if (!ln) continue; var p = ln.split("|"); if (!tiers[p[0]]) { tiers[p[0]] = { label: p[1], logos: [] }; order.push(p[0]); } tiers[p[0]].logos.push({ name: p[2], path: p[3] }); }
  mf.close();

  function importLogo(lg, lay) {
    if (/\.png$/i.test(lg.path)) {   // no genuine vector: embed the HQ (Real-ESRGAN) PNG
      log("png " + lg.name);
      var pg = lay.groupItems.add(); pg.name = lg.name;
      var pl = pg.placedItems.add(); pl.file = new File(lg.path); pl.embed();
      return pg;
    }
    var d = app.open(new File(lg.path)), items = [], k, L2;
    for (L2 = 0; L2 < d.layers.length; L2++) { d.layers[L2].locked = false; d.layers[L2].visible = true; }
    for (k = 0; k < d.pageItems.length; k++) if (d.pageItems[k].parent.typename == "Layer") items.push(d.pageItems[k]);
    var g = d.groupItems.add();
    for (k = items.length - 1; k >= 0; k--) { try { items[k].locked = false; items[k].move(g, ElementPlacement.PLACEATBEGINNING); } catch (e) {} }
    log("logo " + lg.name);
    var dup = g.duplicate(lay, ElementPlacement.PLACEATEND); dup.name = lg.name;
    d.close(SaveOptions.DONOTSAVECHANGES);
    return dup;
  }
  // equal visual area inside a max box
  function sizeFor(item, area, maxW, maxH) {
    var b = leafBounds(item), a = (b[2] - b[0]) / (b[1] - b[3]);
    var w = Math.sqrt(area * a), h = Math.sqrt(area / a);
    var s = Math.min(1, maxW / w, maxH / h); return [w * s, h * s];
  }

  // ---------- labels
  var F_SEMI = font(["JostRoman-SemiBold", "Jost-SemiBold"]), F_BOLD = font(["JostRoman-Bold", "Jost-Bold"]);
  function hair(x0, x1, y, op) { var l = Ltype.pathItems.add(); l.setEntirePath([P(x0, y), P(x1, y)]); l.filled = false; l.stroked = true; l.strokeColor = WHITE; l.strokeWidth = 0.045 * IN; l.opacity = op; return l; }
  function text(str, f, capIn, track, xIn, yIn, lay) {
    var t = (lay || Ltype).textFrames.add(); t.contents = str;
    var ca = t.textRange.characterAttributes; ca.textFont = f; ca.size = capIn * IN * 1.42; ca.fillColor = WHITE; ca.tracking = track;
    var b = ink(t); ca.size = ca.size * capIn * IN / (b[1] - b[3]);
    b = ink(t); var c = P(xIn, yIn); t.translate(c[0] - cx(b), c[1] - cy(b)); return [t, ink(t)];
  }
  // pill label on a full-width hairline (reference style)
  // metallic / IBW gradients for the tier pills (CMYK stops, left → right)
  var GRAD = {
    "TITLE SPONSOR":     ["IBW spectrum",     [[55, 5, 0, 0], [30, 0, 35, 0], [3, 8, 70, 0], [0, 45, 10, 0], [45, 25, 0, 0]]],
    "PLATINUM SPONSORS": ["Platinum (green)", [[30, 8, 24, 2], [10, 0, 9, 0], [36, 12, 30, 8], [6, 0, 6, 0], [26, 6, 21, 2]]],
    "GOLD SPONSORS":     ["Gold",             [[8, 30, 90, 2], [2, 8, 55, 0], [14, 40, 100, 8], [3, 14, 68, 0], [8, 32, 92, 3]]],
    "SILVER SPONSORS":   ["Silver",           [[28, 20, 19, 2], [6, 4, 4, 0], [36, 27, 26, 8], [4, 3, 3, 0], [24, 17, 16, 1]]],
    "BRONZE SPONSORS":   ["Bronze",           [[18, 55, 80, 18], [6, 30, 48, 0], [24, 64, 90, 28], [8, 36, 56, 2], [18, 52, 78, 14]]]
  };
  function gradFill(def) {
    var gr = doc.gradients.add(); gr.name = "IBW tier — " + def[0]; gr.type = GradientType.LINEAR;
    var st = def[1];
    while (gr.gradientStops.length < st.length) gr.gradientStops.add();
    for (var s = 0; s < st.length; s++) {
      var gs = gr.gradientStops[s]; gs.rampPoint = s * 100 / (st.length - 1); gs.midPoint = 50;
      gs.color = cmyk(st[s][0], st[s][1], st[s][2], st[s][3]);
    }
    var gc = new GradientColor(); gc.gradient = gr; return gc;
  }
  function pill(str, x0, x1, y) {
    var g = Ltype.groupItems.add(); g.name = "Label — " + str;
    var mid = (x0 + x1) / 2, tb = text(str, F_BOLD, 0.8, 260, mid, y), tw = (tb[1][2] - tb[1][0]) / IN;
    var pw = tw + 3.4, ph = 2.0, c = P(mid - pw / 2, y - ph / 2);
    var l1 = hair(x0, mid - pw / 2 - 0.6, y, 45), l2 = hair(mid + pw / 2 + 0.6, x1, y, 45);
    var r = Ltype.pathItems.roundedRectangle(c[1], c[0], pw * IN, ph * IN, ph * IN / 2, ph * IN / 2);
    r.stroked = false; r.name = "Pill — " + (GRAD[str] ? GRAD[str][0] : "plain");
    if (GRAD[str]) { r.fillColor = gradFill(GRAD[str]); tb[0].textRange.characterAttributes.fillColor = cmyk(0, 0, 0, 92); }
    else { r.fillColor = BLACK; r.stroked = true; r.strokeColor = WHITE; r.strokeWidth = 0.05 * IN; }
    l1.move(g, ElementPlacement.PLACEATEND); l2.move(g, ElementPlacement.PLACEATEND); r.move(g, ElementPlacement.PLACEATEND); tb[0].move(g, ElementPlacement.PLACEATBEGINNING);
    return g;
  }
  // section headline: bold caps with hairlines either side (reference "DEMO DAY" style)
  function headline(str, x0, x1, y) {
    var g = Ltype.groupItems.add(); g.name = "Headline — " + str;
    var mid = (x0 + x1) / 2, tb = text(str, F_BOLD, 1.25, 120, mid, y), tw = (tb[1][2] - tb[1][0]) / IN;
    var l1 = hair(x0, mid - tw / 2 - 1.4, y, 70), l2 = hair(mid + tw / 2 + 1.4, x1, y, 70);
    l1.move(g, ElementPlacement.PLACEATEND); l2.move(g, ElementPlacement.PLACEATEND); tb[0].move(g, ElementPlacement.PLACEATBEGINNING);
    return g;
  }

  // ---------- LEFT: sponsor tiers under the lockup
  //            key                   rowH  area(sq in) maxW  maxH
  var SP = [["1_Title_Sponsor",      12.5, 560,        58,   12.5],
            ["2_Platinum_Sponsors",  9.5,  210,        25,   9.5],
            ["3_Gold_Sponsors",      8.6,  165,        25,   8.6],
            ["4_Silver_Sponsors",    7.0,  110,        22,   6.8],
            ["5_Bronze_Sponsors",    6.0,  80,         18,   5.8]];
  var LBL = 2.0, GAP1 = 1.8;                 // label height, label→logos gap
  var y0 = lockBottom + 3.2, need = 0, k2;
  for (k2 = 0; k2 < SP.length; k2++) need += LBL + GAP1 + SP[k2][1];
  var GAP2 = (BOT - y0 - need) / (SP.length - 1);   // spread tiers to fill the column
  if (GAP2 > 4.2) { y0 += (GAP2 - 4.2) * (SP.length - 1) / 2; GAP2 = 4.2; }
  log("left: lockBottom " + lockBottom.toFixed(1) + " gap " + GAP2.toFixed(2));
  var y = y0, colW = LX1 - LX0;
  for (k2 = 0; k2 < SP.length; k2++) {
    var tdef = SP[k2], tier = tiers[tdef[0]], n = tier.logos.length;
    pill(tier.label, LX0, LX1, y + LBL / 2);
    var rowY = y + LBL + GAP1 + tdef[1] / 2, cellW = Math.min(colW / n, tdef[3] + 5), x = LCX - cellW * n / 2 + cellW / 2;
    var tg = Lspon.groupItems.add(); tg.name = tier.label;
    for (var q = 0; q < n; q++) {
      var it = importLogo(tier.logos[q], Lspon); it.move(tg, ElementPlacement.PLACEATEND);
      var wh = sizeFor(it, tdef[2], tdef[3], tdef[4]); fit(it, x + q * cellW, rowY, wh[0], wh[1]);
    }
    y += LBL + GAP1 + tdef[1] + GAP2;
  }

  // ---------- divider
  var dv = Ltype.pathItems.add(); dv.setEntirePath([P(DIV, TOP + 1), P(DIV, BOT - 1)]); dv.filled = false; dv.stroked = true;
  dv.strokeColor = WHITE; dv.strokeWidth = 0.05 * IN; dv.opacity = 40; dv.name = "Divider";

  // ---------- RIGHT: media + community grids
  var COLS = 6, HEAD = 2.4, HGAP = 1.2, SGAP = 2.4;
  var med = tiers["6_Media_Partners"].logos, com = tiers["7_Community_Partners"].logos;
  var mRows = Math.ceil(med.length / COLS), cRows = Math.ceil(com.length / COLS);
  var rowH = (BOT - TOP - 2 * (HEAD + HGAP) - SGAP) / (mRows + cRows), cw = (RX1 - RX0) / COLS;
  var PA = 18, PW = Math.min(cw - 1.3, 8.6), PH = Math.min(rowH - 2.0, 4.4);
  log("right: rowH " + rowH.toFixed(2) + " cell " + cw.toFixed(2) + " box " + PW.toFixed(1) + "x" + PH.toFixed(1));
  function grid(list, lay, title, yTop) {
    headline(title, RX0, RX1, yTop + HEAD / 2);
    var rows = Math.ceil(list.length / COLS), gg = lay.groupItems.add(); gg.name = title;
    for (var r = 0; r < rows; r++) {
      var inRow = Math.min(COLS, list.length - r * COLS), xs = RX0 + (RX1 - RX0 - inRow * cw) / 2 + cw / 2;
      for (var c = 0; c < inRow; c++) {
        var it2 = importLogo(list[r * COLS + c], lay); it2.move(gg, ElementPlacement.PLACEATEND);
        var wh2 = sizeFor(it2, PA, PW, PH); fit(it2, xs + c * cw, yTop + HEAD + HGAP + r * rowH + rowH / 2, wh2[0], wh2[1]);
      }
    }
    return yTop + HEAD + HGAP + rows * rowH;
  }
  var yEnd = grid(med, Lmed, "MEDIA PARTNERS", TOP);
  grid(com, Lcom, "COMMUNITY PARTNERS", yEnd + SGAP);

  // ---------- guides
  var safe = Lguide.pathItems.rectangle(AB[1] - 4 * IN, AB[0] + 4 * IN, (W - 8) * IN, (H - 8) * IN); safe.guides = true;
  Lbg.locked = true; Lguide.locked = true;
  doc.save();
  var opt = new ExportForScreensOptionsPNG24(); opt.scaleType = ExportForScreensScaleType.SCALEBYFACTOR; opt.scaleTypeValue = 0.2; opt.transparentBackground = false;
  var exi = new ExportForScreensItemToExport(); exi.artboards = "1"; exi.document = false;
  var shot = new Folder(ROOT + "work/shot"); if (!shot.exists) shot.create();
  doc.exportForScreens(shot, ExportForScreensType.SE_PNG24, opt, exi, "build_");
  new File(ROOT + "work/shot/0.2x/build_Artboard 1.png").copy(PKG + "Preview_Entry_Branding.png");
  // outlined copy for the printer
  for (i = 0; i < doc.layers.length; i++) doc.layers[i].locked = false;
  var tfs = arr(doc.textFrames);
  for (i = tfs.length - 1; i >= 0; i--) tfs[i].createOutline();
  Lbg.locked = true; Lguide.locked = true;
  doc.saveAs(new File(PKG + "IBW2026_Entry_Branding_OUTLINED.ai"), so);
  doc.close(SaveOptions.DONOTSAVECHANGES);
  app.open(new File(PKG + "IBW2026_Entry_Branding.ai"));
  log("saved; outlined " + tfs.length);
  flush();
  return "ok";
})();
