#target illustrator
// Book display front panel: India Web3 Landscape Report 2026 + knowledge partners.
(function () {
  var ROOT = "C:/Users/USER/ibw-card-display/";
  var DOC = "C:/Users/USER/Downloads/Book_Display_Panels.ai";
  var LG = ROOT + "logos/report/";
  var PARTNERS = [  // [file, name] rows of 2 / 2 / 1
    [["mudrex_dark.png", "Mudrex"], ["pi42.svg", "Pi42"]],
    [["pwc_dark.png", "PwC"], ["risein_dark.png", "Rise In"]],
    [["trilegal_white.png", "Trilegal"]]
  ];
  var IN = 72, SAFE = 2 * IN, AREA = 6.4 * IN * IN, MAX_H = 1.75 * IN, CELL_W = 5.2 * IN;
  var LOG = [];
  function done(s) { LOG.push(s); var f = new File(ROOT + "work/book_front_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); return s; }
  function gb(it) { return it.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var a = []; for (var i = 0; i < c.length; i++) a.push(c[i]); return a; }
  function white() { var c = new CMYKColor(); c.cyan = 0; c.magenta = 0; c.yellow = 0; c.black = 0; return c; }
  function font(names) { for (var i = 0; i < names.length; i++) { try { return app.textFonts.getByName(names[i]); } catch (e) {} } throw new Error("font " + names.join("/")); }
  function ink(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }
  function inside(b, R) { return cx(b) > R[0] && cx(b) < R[2] && cy(b) < R[1] && cy(b) > R[3]; }
  function findText(item, txt) {
    if (item.typename == "TextFrame") return item.contents == txt ? item : null;
    if (item.typename == "GroupItem") for (var i = 0; i < item.pageItems.length; i++) { var r = findText(item.pageItems[i], txt); if (r) return r; }
    return null;
  }
  function layerNamed(doc, prefix) { for (var i = 0; i < doc.layers.length; i++) if (doc.layers[i].name.indexOf(prefix) == 0) return doc.layers[i]; return null; }

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(new File(DOC));
  var T = doc.artboards[0].artboardRect, midX = (T[0] + T[2]) / 2;
  var Y = function (inchesFromTop) { return T[1] - inchesFromTop * IN; };
  var Lart = layerNamed(doc, "Artwork"), Llogo = layerNamed(doc, "Sponsor Logo");
  Lart.locked = false; Llogo.locked = false;

  // 1. "Hosted By" -> live "Report by"
  var heGroup = null, hosted = null;
  var items = arr(Lart.pageItems);
  for (var i = 0; i < items.length; i++) {
    var it = items[i];
    if (it.typename != "GroupItem" || !inside(gb(it), T)) continue;
    for (var j = 0; j < it.pageItems.length; j++) if (it.pageItems[j].typename == "CompoundPathItem") { heGroup = it; hosted = it.pageItems[j]; }
  }
  var hb = gb(hosted);
  var rb = heGroup.textFrames.add();
  rb.contents = "Report by";
  rb.textRange.characterAttributes.textFont = font(["JostRoman-Regular", "Jost-Regular"]);
  rb.textRange.characterAttributes.size = 40;
  rb.textRange.characterAttributes.tracking = 40;
  rb.textRange.characterAttributes.fillColor = white();
  rb.paragraphs[0].paragraphAttributes.justification = Justification.CENTER;
  var ib = ink(rb);
  rb.textRange.characterAttributes.size = 40 * (hb[1] - hb[3]) / (ib[1] - ib[3]);
  ib = ink(rb);
  rb.translate(cx(hb) - cx(ib), hb[3] - ib[3]);
  rb.name = "Report by";
  hosted.remove();

  // 2. report title
  var title = Lart.textFrames.add();
  title.contents = "INDIA WEB3\rLANDSCAPE\rREPORT 2026";
  var ca = title.textRange.characterAttributes;
  ca.textFont = font(["JostRoman-SemiBold", "Jost-SemiBold"]);
  ca.size = 100; ca.fillColor = white(); ca.tracking = 10;
  ca.autoLeading = false; ca.leading = 104;
  for (i = 0; i < title.paragraphs.length; i++) title.paragraphs[i].paragraphAttributes.justification = Justification.CENTER;
  var yr = title.paragraphs[2].characters;
  for (i = yr.length - 4; i < yr.length; i++) yr[i].characterAttributes.textFont = font(["JostItalic-Light", "Jost-LightItalic", "JostItalic-Regular"]);
  var tb = ink(title);
  var s = (TRIM_W() - 2 * SAFE - 0.4 * IN) / (tb[2] - tb[0]);
  function TRIM_W() { return T[2] - T[0]; }
  ca.size = 100 * s; ca.leading = 104 * s;
  tb = ink(title);
  title.translate(midX - cx(tb), Y(8.4) - tb[1]);
  title.name = "Report title";

  // 3. tier label -> KNOWLEDGE PARTNERS, below the title
  var label = null;
  for (i = 0; i < items.length; i++) { var f = findText(items[i], "BOOK PARTNER"); if (f) label = f; }
  var row = label.parent, lines = [];
  for (i = 0; i < row.pageItems.length; i++) if (row.pageItems[i].typename == "PathItem") lines.push(row.pageItems[i]);
  lines.sort(function (p, q) { return gb(p)[0] - gb(q)[0]; });
  var gap = gb(label)[0] - gb(lines[0])[2];
  label.contents = "KNOWLEDGE PARTNERS";
  var lb = gb(label);
  var fit = 0.5 * TRIM_W() / (lb[2] - lb[0]);
  if (fit < 1) label.textRange.characterAttributes.size = label.textRange.characterAttributes.size * fit;
  tb = ink(title);
  lb = gb(label);
  var labelY = tb[3] - 2.2 * IN;
  label.translate(midX - cx(lb), labelY - cy(lb));
  lb = gb(label);
  var len = Math.max(36, (lb[0] - gap) - (T[0] + SAFE));
  lines[0].width = len; lines[0].position = [lb[0] - gap - len, labelY + lines[0].height / 2];
  lines[1].width = len; lines[1].position = [lb[2] + gap, labelY + lines[1].height / 2];

  // 4. partner logos
  var olds = arr(Llogo.pageItems);
  for (i = 0; i < olds.length; i++) olds[i].remove();
  Llogo.name = "Knowledge Partners";
  var rowTop = labelY - 1.3 * IN, rowGap = 1.15 * IN;
  for (var r = 0; r < PARTNERS.length; r++) {
    var placed = [], rowH = 0;
    for (var c = 0; c < PARTNERS[r].length; c++) {
      var fn = PARTNERS[r][c][0], it2;
      if (/\.svg$/i.test(fn)) it2 = Llogo.groupItems.createFromFile(new File(LG + fn));
      else { it2 = Llogo.placedItems.add(); it2.file = new File(LG + fn); }
      var b = gb(it2), w = b[2] - b[0], h = b[1] - b[3], ratio = w / h;
      var th = Math.min(Math.sqrt(AREA / ratio), MAX_H), tw = th * ratio;
      if (tw > CELL_W) { tw = CELL_W; th = tw / ratio; }
      it2.resize(tw / w * 100, th / h * 100, true, true, true, true, 100, Transformation.CENTER);
      it2.name = PARTNERS[r][c][1] + " logo";
      placed.push(it2); rowH = Math.max(rowH, th);
    }
    var n = placed.length, colCx = n == 1 ? [midX] : [midX - 2.75 * IN, midX + 2.75 * IN];
    for (c = 0; c < n; c++) {
      var pb = gb(placed[c]);
      placed[c].translate(colCx[c] - cx(pb), (rowTop - rowH / 2) - cy(pb));
      if (placed[c].typename == "PlacedItem") placed[c].embed();
    }
    rowTop -= rowH + rowGap;
  }
  done("partners placed; last row bottom at " + ((T[1] - (rowTop + rowGap)) / IN).toFixed(2) + " in from top");

  doc.save();
  doc.artboards.setActiveArtboardIndex(0);
  var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.horizontalScale = 100; po.verticalScale = 100;
  doc.exportFile(new File(ROOT + "work/book_preview_0.png"), ExportType.PNG24, po);
  return done("ok");
})();
