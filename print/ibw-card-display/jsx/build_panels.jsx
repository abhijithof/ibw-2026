#target illustrator
// Builds the IBW card-display vinyl panels (3 x 15" x 35", 0.25" bleed, CMYK)
// from the "Entrance at Glass Pillar" banner artwork, keeping its live vector objects.
(function () {
  var ROOT = "C:/Users/USER/ibw-card-display/";
  var SRC = ROOT + "work/ref_copy.ai";
  // optional overrides from work/config.txt (key=value lines): OUT_AI, TIER_LABEL, PREVIEW_PREFIX
  var CFG = {};
  var cf = new File(ROOT + "work/config.txt");
  if (cf.exists) { cf.encoding = "UTF-8"; cf.open("r"); while (!cf.eof) { var ln = cf.readln(); var q = ln.indexOf("="); if (q > 0) CFG[ln.substring(0, q)] = ln.substring(q + 1); } cf.close(); }
  var OUT_AI = CFG.OUT_AI || ROOT + "out/Card_Display_Panels.ai";
  var PREVIEW = CFG.PREVIEW_PREFIX || "preview_";
  var LOG = [];
  function log(s) { LOG.push(s); }
  function flushLog() { var f = new File(ROOT + "work/build_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }

  var PT = 72, TRIM_W = 15 * PT, TRIM_H = 35 * PT, BLEED = 0.25 * PT, SAFE = 2 * PT, GAP = 2 * PT;
  var TIER_LABEL = CFG.TIER_LABEL || "CARD PARTNER";

  function gb(it) { return it.geometricBounds; }            // [l, t, r, b], y up
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(coll) { var a = []; for (var i = 0; i < coll.length; i++) a.push(coll[i]); return a; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }
  function hasType(g, t) { if (g.typename != "GroupItem") return false; for (var i = 0; i < g.pageItems.length; i++) if (g.pageItems[i].typename == t) return true; return false; }
  function findText(item, txt) {
    if (item.typename == "TextFrame") return (txt == null || item.contents == txt) ? item : null;
    if (item.typename == "GroupItem") for (var i = 0; i < item.pageItems.length; i++) { var r = findText(item.pageItems[i], txt); if (r) return r; }
    return null;
  }
  function white() { var c = new CMYKColor(); c.cyan = 0; c.magenta = 0; c.yellow = 0; c.black = 0; return c; }
  function font(names) {
    for (var i = 0; i < names.length; i++) { try { return app.textFonts.getByName(names[i]); } catch (e) {} }
    throw new Error("font not found: " + names.join("/"));
  }
  // outline-measure a text frame (visible glyph bounds), then discard the outline
  function inkBounds(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var src = app.open(new File(SRC));
  var srcAB = [];
  for (var i = 0; i < src.artboards.length; i++) srcAB.push(src.artboards[i].artboardRect);
  // map each source artboard to its clipped content group
  var srcInner = [];
  var tops = arr(src.layers[0].pageItems);
  for (var a = 0; a < srcAB.length; a++) {
    for (var t = 0; t < tops.length; t++) {
      var inner = tops[t].pageItems[0];
      var c = findClip(inner);
      if (c && Math.abs(cx(gb(c)) - cx(srcAB[a])) < 20) srcInner[a] = inner;
    }
  }
  log("source artboards " + srcAB.length + " matched " + srcInner.length);

  // ---------- new document
  var pre = new DocumentPreset();
  pre.title = "Card_Display_Panels";
  pre.width = TRIM_W; pre.height = TRIM_H;
  pre.units = RulerUnits.Inches;
  pre.colorMode = DocumentColorSpace.CMYK;
  pre.numArtboards = 3;
  pre.artboardLayout = DocumentArtboardLayout.GridByRow;
  pre.artboardRowsOrCols = 3;
  pre.artboardSpacing = GAP;
  pre.documentBleedLink = true;
  pre.documentBleedOffsetRect = [BLEED, BLEED, BLEED, BLEED];
  pre.rasterResolution = DocumentRasterResolution.HighResolution;
  var doc = app.documents.addDocument("Print", pre);
  var names = ["Front Panel", "Left Side Panel", "Right Side Panel"];
  for (i = 0; i < 3; i++) doc.artboards[i].name = names[i];

  var Lbg = doc.layers[0]; Lbg.name = "Background";
  var Llotus = doc.layers.add(); Llotus.name = "Lotus";
  var Lart = doc.layers.add(); Lart.name = "Artwork";
  var Llogo = doc.layers.add(); Llogo.name = "Sponsor Logo (replace)";
  var Lguides = doc.layers.add(); Lguides.name = "Safe Area Guides";

  function buildPanel(abIndex, srcIndex, kind) {
    var T = doc.artboards[abIndex].artboardRect;               // trim
    var B = [T[0] - BLEED, T[1] + BLEED, T[2] + BLEED, T[3] - BLEED];
    var BW = B[2] - B[0], BH = B[1] - B[3];
    var S = srcAB[srcIndex], SI = srcInner[srcIndex];
    var Ps = gb(findClip(SI));

    var D = SI.duplicate(Lbg, ElementPlacement.PLACEATEND);
    var Dclip = findClip(D);
    var P = gb(Dclip), k = (P[2] - P[0]) / (Ps[2] - Ps[0]);
    var sdw = (S[2] - S[0]) * k;
    var m = BW / sdw * 100;
    D.resize(m, m, true, true, true, true, m, Transformation.CENTER);
    P = gb(Dclip); k = (P[2] - P[0]) / (Ps[2] - Ps[0]);
    var A = [P[0] + (S[0] - Ps[0]) * k, P[1] - (Ps[1] - S[1]) * k];   // source artboard top-left
    D.translate(B[0] - A[0], B[1] - A[1]);
    var Sd = { top: B[1], h: (S[1] - S[3]) * k };
    var excess = Sd.h - BH;
    log(names[abIndex] + ": scale " + m.toFixed(1) + "% excess " + excess.toFixed(1));

    // clip to this panel's bleed
    Dclip.width = BW; Dclip.height = BH; Dclip.position = [B[0], B[1]];

    var kids = arr(D.pageItems), bg = null, art = [];
    for (var j = 0; j < kids.length; j++) {
      var it = kids[j];
      if (it === Dclip || (it.typename == "PathItem" && it.clipping)) continue;
      if (hasType(it, "MeshItem")) { bg = it; continue; }
      var b = gb(it);
      if (cx(b) < B[0] || cx(b) > B[2]) { it.remove(); continue; }   // off-artboard leftovers
      art.push(it);
    }
    // background: keep top glow pinned, lift the bottom glow + lotus so the lotus sits as on the banner
    var bk = arr(bg.pageItems), lotus = null;
    for (j = 0; j < bk.length; j++) {
      var bi = bk[j], bb = gb(bi);
      if (bi.typename == "GroupItem" && bi.clipped) { bi.translate(0, excess); lotus = bi; continue; }
      if ((bi.typename == "MeshItem" || bi.typename == "RasterItem") && cy(bb) < Sd.top - Sd.h / 2) bi.translate(0, excess);
    }
    if (lotus) lotus.move(Llotus, ElementPlacement.PLACEATEND);
    // artwork: compress vertical positions proportionally into the shorter panel
    for (j = 0; j < art.length; j++) {
      var ab = gb(art[j]);
      var rel = (Sd.top - cy(ab)) / Sd.h;
      art[j].translate(0, excess * rel);
      art[j].move(Lart, ElementPlacement.PLACEATEND);
    }
    var midX = (T[0] + T[2]) / 2;

    if (kind == "front") {
      var title = null, block = null;
      for (j = 0; j < art.length; j++) { var f = findText(art[j], "TITLE"); if (f) { title = f; block = art[j]; } }
      // block = group holding [logo A, logo B, title row]; drop the two sponsor logos
      var holder = block.pageItems[0].typename == "GroupItem" && block.pageItems.length == 1 ? block.pageItems[0] : block;
      var row = title.parent, logoBounds = null;
      var hk = arr(holder.pageItems);
      for (j = 0; j < hk.length; j++) {
        if (hk[j] === row) continue;
        var lb = gb(hk[j]);
        logoBounds = logoBounds ? [Math.min(logoBounds[0], lb[0]), Math.max(logoBounds[1], lb[1]), Math.max(logoBounds[2], lb[2]), Math.min(logoBounds[3], lb[3])] : lb;
        hk[j].remove();
      }
      // tier label with hairlines re-fitted to the safe width
      var lines = [];
      for (j = 0; j < row.pageItems.length; j++) if (row.pageItems[j].typename == "PathItem") lines.push(row.pageItems[j]);
      lines.sort(function (p, q) { return gb(p)[0] - gb(q)[0]; });
      var oldTB = gb(title), gapPx = gb(title)[0] - gb(lines[0])[2];
      var baseY = cy(oldTB);
      title.contents = TIER_LABEL;
      var tb = gb(title);
      // keep the label near the banner's proportion: ~42% of the panel width
      var fit = 0.42 * TRIM_W / (tb[2] - tb[0]);
      if (fit < 1) { var ca = title.textRange.characterAttributes; ca.size = ca.size * fit; }
      tb = gb(title);
      title.translate(midX - cx(tb), baseY - cy(tb));
      tb = gb(title);
      var lineLen = Math.max(36, (tb[0] - gapPx) - (T[0] + SAFE));
      var ly = cy(gb(lines[0]));
      lines[0].width = lineLen; lines[0].position = [tb[0] - gapPx - lineLen, ly + lines[0].height / 2];
      lines[1].width = lineLen; lines[1].position = [tb[2] + gapPx, ly + lines[1].height / 2];
      // sponsor logo placeholder in the old logo area, held to the 2" safe width
      var top = tb[3] - 1.1 * PT, bottom = Math.max(logoBounds[3], top - 6 * PT);
      var w = TRIM_W - 2 * SAFE, h = top - bottom;
      var box = Llogo.pathItems.roundedRectangle(top, T[0] + SAFE, w, h, 18, 18);
      box.filled = false; box.stroked = true; box.strokeColor = white(); box.strokeWidth = 2;
      box.strokeDashes = [14, 10]; box.opacity = 55; box.name = "Logo area";
      var ph = Llogo.textFrames.add();
      ph.contents = "SPONSOR LOGO";
      ph.textRange.characterAttributes.textFont = font(["JostRoman-SemiBold", "Jost-SemiBold"]);
      ph.textRange.characterAttributes.size = 54;
      ph.textRange.characterAttributes.tracking = 120;
      ph.textRange.characterAttributes.fillColor = white();
      ph.paragraphs[0].paragraphAttributes.justification = Justification.CENTER;
      var pb = gb(ph); ph.translate(midX - cx(pb), (top + bottom) / 2 + 28 - cy(pb));
      ph.opacity = 70;
      var ph2 = Llogo.textFrames.add();
      ph2.contents = "Replace with the sponsor's vector logo (white / knock-out)";
      ph2.textRange.characterAttributes.textFont = font(["JostRoman-Regular", "Jost-Regular"]);
      ph2.textRange.characterAttributes.size = 28;
      ph2.textRange.characterAttributes.fillColor = white();
      ph2.paragraphs[0].paragraphAttributes.justification = Justification.CENTER;
      pb = gb(ph2); ph2.translate(midX - cx(pb), (top + bottom) / 2 - 44 - cy(pb));
      ph2.opacity = 55;
    } else {
      var tag = null;
      for (j = 0; j < art.length; j++) { var f2 = findText(art[j], null); if (f2 && f2.contents.indexOf("#IBW") == 0) tag = f2; }
      var before = gb(tag);
      tag.contents = "#IBW2026";
      var after = gb(tag);
      tag.translate(midX - cx(after), cy(before) - cy(after));
      // IBW logo: swap the outlined "2025" for live "2026"
      var logo = null;
      for (j = 0; j < art.length; j++) if (art[j].typename == "GroupItem" && art[j].name == "Logo") logo = art[j];
      var weekRow = null;
      for (j = 0; j < logo.pageItems.length; j++) if (logo.pageItems[j].typename == "GroupItem" && logo.pageItems[j].pageItems.length == 8) weekRow = logo.pageItems[j];
      var glyphs = arr(weekRow.pageItems);
      glyphs.sort(function (p, q) { return gb(p)[0] - gb(q)[0]; });
      var digits = glyphs.slice(4), db = null, col = null;
      for (j = 0; j < digits.length; j++) {
        var g = gb(digits[j]);
        db = db ? [Math.min(db[0], g[0]), Math.max(db[1], g[1]), Math.max(db[2], g[2]), Math.min(db[3], g[3])] : g;
        if (!col) col = digits[j].typename == "CompoundPathItem" ? digits[j].pathItems[0].fillColor : digits[j].fillColor;
      }
      for (j = 0; j < digits.length; j++) digits[j].remove();
      var yr = Lart.textFrames.add();
      yr.contents = "2026";
      yr.textRange.characterAttributes.textFont = font(["JostItalic-Regular", "JostItalic-Italic", "Jost-Italic"]);
      yr.textRange.characterAttributes.size = 100;
      yr.textRange.characterAttributes.fillColor = col;
      var ib = inkBounds(yr);
      yr.textRange.characterAttributes.size = 100 * (db[1] - db[3]) / (ib[1] - ib[3]);
      ib = inkBounds(yr);
      yr.translate(db[0] - ib[0], db[3] - ib[3]);
      yr.name = "Year";
      yr.move(weekRow, ElementPlacement.PLACEATEND);
    }

    // non-printing 2" safe area
    var guide = Lguides.pathItems.rectangle(T[1] - SAFE, T[0] + SAFE, TRIM_W - 2 * SAFE, TRIM_H - 2 * SAFE);
    guide.guides = true;
  }

  try {
    buildPanel(0, 0, "front");
    buildPanel(1, 1, "side");
    buildPanel(2, 1, "side");
  } catch (e) {
    log("ERROR line " + e.line + ": " + e.message);
    flushLog();
    src.close(SaveOptions.DONOTSAVECHANGES);
    return "error";
  }
  src.close(SaveOptions.DONOTSAVECHANGES);
  Lbg.locked = true; Llotus.locked = true;

  var so = new IllustratorSaveOptions();
  so.compatibility = Compatibility.ILLUSTRATOR24;
  so.pdfCompatible = true;
  so.embedICCProfile = true;
  so.compressed = true;
  doc.saveAs(new File(OUT_AI), so);
  log("saved " + OUT_AI);

  // previews per artboard
  for (i = 0; i < 3; i++) {
    doc.artboards.setActiveArtboardIndex(i);
    var po = new ExportOptionsPNG24();
    po.artBoardClipping = true; po.antiAliasing = true; po.transparency = false;
    po.horizontalScale = 100; po.verticalScale = 100;
    doc.exportFile(new File(ROOT + "work/" + PREVIEW + i + ".png"), ExportType.PNG24, po);
  }
  log("previews exported");
  flushLog();
  return "ok";
})();
