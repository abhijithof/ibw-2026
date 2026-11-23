#target illustrator
// IBW 2026 Entry Pillars (Infinity Ballroom) — print artwork per "Branding Pillars Guidelines".
// Layout mirrors the spec drawing: columns View B | View A | View C | View D, true scale, 0 = top of 4" base.
(function () {
  var ROOT = "C:/Users/USER/ibw-pillars/";
  var OUT = ROOT + "out/IBW2026_Entry_Pillars.ai";
  var LOG = [];
  function log(s) { LOG.push(s); }
  function flush() { var f = new File(ROOT + "work/build_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }

  var IN = 72, BLEED = 0.5, COLW = 36, GAP = 16, H = 138;
  var COLS = { B: 0, A: 1, C: 2, D: 3 };
  function gb(it) { return it.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var a = []; for (var i = 0; i < c.length; i++) a.push(c[i]); return a; }
  function cmyk(c, m, y, k) { var o = new CMYKColor(); o.cyan = c; o.magenta = m; o.yellow = y; o.black = k; return o; }
  var WHITE = cmyk(0, 0, 0, 0);
  function font(n) { for (var i = 0; i < n.length; i++) { try { return app.textFonts.getByName(n[i]); } catch (e) {} } throw new Error("font " + n.join("/")); }
  function ink(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }

  // ---------- colour loop around the pillar (u: 0..4 = B, A, C, D)
  var LOOP = [cmyk(0, 92, 0, 0), cmyk(62, 82, 0, 0), cmyk(82, 8, 0, 0), cmyk(8, 0, 92, 0), cmyk(0, 92, 0, 0)];
  function loopColor(u) {
    u = ((u % 4) + 4) % 4;
    var i = Math.floor(u), t = u - i, a = LOOP[i], b = LOOP[i + 1];
    return cmyk(a.cyan + (b.cyan - a.cyan) * t, a.magenta + (b.magenta - a.magenta) * t, a.yellow + (b.yellow - a.yellow) * t, 0);
  }
  var gradN = 0;
  function bandGradient(u0, u1) {
    var g = doc.gradients.add(); g.name = "IBW band " + (++gradN); g.type = GradientType.LINEAR;
    var n = 4;
    while (g.gradientStops.length < n) g.gradientStops.add();
    for (var i = 0; i < n; i++) {
      var s = g.gradientStops[i]; s.rampPoint = i / (n - 1) * 100; s.midPoint = 50;
      s.color = loopColor(u0 + (u1 - u0) * i / (n - 1));
    }
    var gc = new GradientColor(); gc.gradient = g; return gc;
  }

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;

  // ---------- new document sized to the whole layout
  var pre = new DocumentPreset();
  pre.title = "IBW2026_Entry_Pillars";
  pre.width = (4 * COLW + 3 * GAP + 8) * IN; pre.height = (H + 30) * IN;
  pre.units = RulerUnits.Inches; pre.colorMode = DocumentColorSpace.CMYK;
  pre.documentBleedLink = true; pre.documentBleedOffsetRect = [BLEED * IN, BLEED * IN, BLEED * IN, BLEED * IN];
  pre.rasterResolution = DocumentRasterResolution.HighResolution;
  var doc = app.documents.addDocument("Print", pre);
  var F = doc.artboards[0].artboardRect;           // overview frame
  var OX = F[0] + 4 * IN, OY = F[3] + 20 * IN;      // origin: left of column B, top of base
  function P(col, x, y) { return [OX + (COLS[col] * (COLW + GAP) + x) * IN, OY + y * IN]; }
  function rectPts(col, x0, y0, x1, y1) { return [P(col, x0, y1), P(col, x1, y1), P(col, x1, y0), P(col, x0, y0)]; }

  var Lcore = doc.layers[0]; Lcore.name = "Core Panels (aurora)";
  var LcoreArt = doc.layers.add(); LcoreArt.name = "Core Artwork";
  var Lov = doc.layers.add(); Lov.name = "Overlays (band)";
  var LovArt = doc.layers.add(); LovArt.name = "Overlay Artwork";
  var Lcut = doc.layers.add(); Lcut.name = "Cut Lines";
  var Llab = doc.layers.add(); Llab.name = "Labels (non-printing)"; Llab.printable = false;

  // ---------- sources
  var srcGlass = app.open(new File(ROOT + "work/glass.ai"));
  var gab = srcGlass.artboards[1].artboardRect, gInner = null;
  var tops = arr(srcGlass.layers[0].pageItems);
  for (var t = 0; t < tops.length; t++) { var inn = tops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(gab)) < 20) gInner = inn; }
  var glassBg = null, heGroup = null;
  for (var i = 0; i < gInner.pageItems.length; i++) { var it = gInner.pageItems[i]; if (it.typename == "GroupItem") { for (var j = 0; j < it.pageItems.length; j++) if (it.pageItems[j].typename == "MeshItem") glassBg = it; } }
  var ibwMark = null;
  for (i = 0; i < gInner.pageItems.length; i++) if (gInner.pageItems[i].name == "Logo") { var lg = gInner.pageItems[i]; for (j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }
  // Hosted-by group lives on artboard 0
  var gab0 = srcGlass.artboards[0].artboardRect, gInner0 = null;
  for (t = 0; t < tops.length; t++) { var inn0 = tops[t].pageItems[0], c1 = findClip(inn0); if (c1 && Math.abs(cx(gb(c1)) - cx(gab0)) < 20) gInner0 = inn0; }
  for (i = 0; i < gInner0.pageItems.length; i++) {
    var h0 = gInner0.pageItems[i], hb = gb(h0);
    if (h0.typename == "GroupItem" && h0.pageItems.length == 2 && cx(hb) > gab0[0] && cx(hb) < gab0[2]) heGroup = h0;
  }

  app.preferences.PDFFileOptions.pageToOpen = 1;
  var srcWrap = app.open(new File(ROOT + "work/pillarwrap.pdf"));
  var wrapBg = null, wrapClip = null, lotusMono = null;
  var wItems = arr(srcWrap.layers[0].pageItems), wab = srcWrap.artboards[0].artboardRect;
  for (i = 0; i < wItems.length; i++) {
    var w = wItems[i], wb = gb(w);
    if (w.typename == "GroupItem" && w.clipped && !wrapBg) { wrapClip = findClip(w); for (j = 0; j < w.pageItems.length; j++) if (w.pageItems[j].typename == "GroupItem") wrapBg = w.pageItems[j]; }
    if (w.typename == "GroupItem" && w.pageItems.length == 3 && cx(wb) > wab[0] && cx(wb) < wab[2] && cy(wb) < (wab[1] + wab[3]) / 2) lotusMono = w;
  }
  var wrapRect = gb(wrapClip);

  var srcStage = app.open(new File(ROOT + "work/stage2.pdf"));
  var lockup = null;
  var sItems = arr(srcStage.layers[0].pageItems);
  for (i = 0; i < sItems.length; i++) for (j = 0; j < sItems[i].pageItems.length; j++) { var s = sItems[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockup) lockup = s; }
  log("sources: mark " + !!ibwMark + " glassBg " + !!glassBg + " he " + !!heGroup + " wrapBg " + !!wrapBg + " lotusMono " + !!lotusMono + " lockup " + !!lockup);

  // ---------- helpers that place things
  var lastExcess = 0, lastMid = 0;
  function fitInto(item, refRect, target, uniform) {  // map refRect -> target (both [l,t,r,b]); uniform = fit width, top-align
    var sx = (target[2] - target[0]) / (refRect[2] - refRect[0]) * 100;
    var sy = uniform ? sx : (target[1] - target[3]) / (refRect[1] - refRect[3]) * 100;
    // reference rect moves with the item: track it through a proxy path
    var proxy = item.parent.pathItems.rectangle(refRect[1], refRect[0], refRect[2] - refRect[0], refRect[1] - refRect[3]);
    var grp = item.parent.groupItems.add(); proxy.move(grp, ElementPlacement.PLACEATEND); item.move(grp, ElementPlacement.PLACEATEND);
    grp.resize(sx, sy, true, true, true, true, Math.sqrt(sx * sy), Transformation.CENTER);
    var pb = gb(proxy); grp.translate(target[0] - pb[0], target[1] - pb[1]);
    pb = gb(proxy); lastExcess = (pb[1] - pb[3]) - (target[1] - target[3]); lastMid = cy(pb);
    proxy.remove();
    return grp;
  }
  function clipTo(items, pts, layer, name) {
    var g = layer.groupItems.add(); g.name = name;
    for (var k = 0; k < items.length; k++) items[k].move(g, ElementPlacement.PLACEATEND);
    var cp = g.pathItems.add(); cp.setEntirePath(pts); cp.closed = true;
    cp.move(g, ElementPlacement.PLACEATBEGINNING);
    g.clipped = true; cp.clipping = true;
    return g;
  }
  function bleedRect(col, x0, y0, x1, y1) { return rectPts(col, x0 - BLEED, y0 - BLEED, x1 + BLEED, y1 + BLEED); }
  function rectOf(pts) { var l = 1e9, tp = -1e9, r = -1e9, b = 1e9; for (var k = 0; k < pts.length; k++) { l = Math.min(l, pts[k][0]); r = Math.max(r, pts[k][0]); tp = Math.max(tp, pts[k][1]); b = Math.min(b, pts[k][1]); } return [l, tp, r, b]; }

  function corePanel(col, x0, y0, x1, y1, kind, name) {
    var pts = bleedRect(col, x0, y0, x1, y1), target = rectOf(pts);
    var src = kind == "wrap" ? wrapBg : glassBg, ref = kind == "wrap" ? wrapRect : gab;
    var sb = gb(src);
    var d = src.duplicate(Lcore, ElementPlacement.PLACEATEND);
    var dbx = gb(d), kk = (dbx[2] - dbx[0]) / (sb[2] - sb[0]);
    ref = [dbx[0] + (ref[0] - sb[0]) * kk, dbx[1] - (sb[1] - ref[1]) * kk, dbx[0] + (ref[2] - sb[0]) * kk, dbx[1] - (sb[1] - ref[3]) * kk];
    if (kind == "glass") { var kids = arr(d.pageItems); for (var k = 0; k < kids.length; k++) if (kids[k].typename == "GroupItem" && kids[k].clipped) kids[k].remove(); }
    // keep the aspect sensible: glass art maps its artboard; wrap art maps its clip
    var g = fitInto(d, ref, target, kind == "glass");
    if (kind == "glass" && lastExcess > 0) {   // close the gap between the top and bottom glow meshes
      var gk = arr(d.pageItems);
      for (var k2 = 0; k2 < gk.length; k2++) if ((gk[k2].typename == "MeshItem" || gk[k2].typename == "RasterItem") && cy(gb(gk[k2])) < lastMid) gk[k2].translate(0, lastExcess);
    }
    return clipTo([g], pts, Lcore, name);
  }

  function offsetPoly(pts, o) {                      // outward offset of a convex polygon (clockwise in y-up)
    var n = pts.length, lines = [];
    for (var k = 0; k < n; k++) {
      var a = pts[k], b = pts[(k + 1) % n], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.sqrt(dx * dx + dy * dy);
      var nx = dy / L, ny = -dx / L;                  // right-hand normal = outward for clockwise
      lines.push([[a[0] + nx * o, a[1] + ny * o], [dx, dy]]);
    }
    var out = [];
    for (k = 0; k < n; k++) {
      var l1 = lines[(k + n - 1) % n], l2 = lines[k];
      var p = l1[0], r = l1[1], q = l2[0], s2 = l2[1];
      var den = r[0] * s2[1] - r[1] * s2[0];
      var tt = ((q[0] - p[0]) * s2[1] - (q[1] - p[1]) * s2[0]) / den;
      out.push([p[0] + r[0] * tt, p[1] + r[1] * tt]);
    }
    return out;
  }
  function overlay(col, localPts, u0, u1, edge, name) {
    var pts = []; for (var k = 0; k < localPts.length; k++) pts.push(P(col, localPts[k][0], localPts[k][1]));
    var art = Lov.pathItems.add(); art.setEntirePath(offsetPoly(pts, BLEED * IN)); art.closed = true;
    art.stroked = false; art.filled = true; art.fillColor = bandGradient(u0, u1); art.name = name;
    var cut = Lcut.pathItems.add(); cut.setEntirePath(pts); cut.closed = true; cut.filled = false;
    cut.stroked = true; cut.strokeColor = cmyk(0, 100, 0, 0); cut.strokeWidth = 0.5; cut.name = name + " — cut";
    if (edge) {   // white light-line along the band edge, like the lotus rim
      var ln = LovArt.pathItems.add(); ln.setEntirePath([P(col, edge[0][0], edge[0][1]), P(col, edge[1][0], edge[1][1])]);
      ln.filled = false; ln.stroked = true; ln.strokeColor = WHITE; ln.strokeWidth = 4; ln.opacity = 70; ln.name = name + " — rim";
    }
    return art;
  }

  // ---------- core panels
  corePanel("A", 2, 0, 34, H, "wrap", "View A — main");
  corePanel("D", 2, 0, 34, H, "wrap", "View D — main");
  corePanel("B", 2, 18, 34, 90, "wrap", "View B — central");
  corePanel("C", 2, 48, 34, 120, "wrap", "View C — central");

  // ---------- band overlays (top band u = face index .. +1; bottom band offset by 2 faces)
  // clockwise point order (y up): TL, TR, BR, BL
  overlay("B", [[0, 138], [36, 138], [36, 90], [0, 90]], 0, 1, [[0, 90], [36, 90]], "View B — top panel");
  overlay("B", [[0, 18], [36, 18], [36, 0], [0, 0]], 2, 3, [[0, 18], [36, 18]], "View B — bottom panel");
  overlay("A", [[0, 138], [36, 138], [36, 120], [0, 90]], 1, 2, [[0, 90], [36, 120]], "View A — top overlay");
  overlay("A", [[0, 18], [36, 48], [36, 0], [0, 0]], 3, 4, [[0, 18], [36, 48]], "View A — bottom overlay");
  overlay("C", [[0, 138], [36, 138], [36, 120], [0, 120]], 2, 3, [[0, 120], [36, 120]], "View C — top panel");
  overlay("C", [[0, 48], [36, 48], [36, 0], [0, 0]], 4, 5, [[0, 48], [36, 48]], "View C — bottom panel");
  overlay("D", [[0, 138], [36, 138], [36, 90], [0, 120]], 3, 4, [[0, 120], [36, 90]], "View D — top overlay");
  overlay("D", [[0, 48], [36, 18], [36, 0], [0, 0]], 5, 6, [[0, 48], [36, 18]], "View D — bottom overlay");

  // ---------- artwork
  // A: IBW 2026 CONFERENCE lockup, vertical, in the exposed band (fits the parallelogram with 4" clearance)
  var lk = lockup.duplicate(LcoreArt, ElementPlacement.PLACEATEND); lk.name = "IBW 2026 Conference lockup";
  var lkItems = arr(lk.pageItems), digits = [], wRight = -1e9;
  // digits = the four glyphs on the IBW row right of the "W"
  var ibwRow = [];
  for (i = 0; i < lkItems.length; i++) { var bb = gb(lkItems[i]); if (lkItems[i].typename != "GroupItem" && (bb[1] - bb[3]) < (gb(lk)[1] - gb(lk)[3]) * 0.45 && bb[1] > cy(gb(lk))) ibwRow.push(lkItems[i]); }
  ibwRow.sort(function (p, q) { return gb(p)[0] - gb(q)[0]; });
  digits = ibwRow.slice(ibwRow.length - 4);
  var db = null, dcol = null;
  for (i = 0; i < digits.length; i++) { var g2 = gb(digits[i]); db = db ? [Math.min(db[0], g2[0]), Math.max(db[1], g2[1]), Math.max(db[2], g2[2]), Math.min(db[3], g2[3])] : g2; if (!dcol) dcol = digits[i].typename == "CompoundPathItem" ? digits[i].pathItems[0].fillColor : digits[i].fillColor; digits[i].remove(); }
  // swap the PDF-imported mark (its gradients don't survive import) for the native vector mark
  for (i = 0; i < lk.pageItems.length; i++) if (lk.pageItems[i].typename == "GroupItem" && lk.pageItems[i].pageItems.length == 20) {
    var oldM = lk.pageItems[i], ob = gb(oldM);
    var nm = ibwMark.duplicate(LcoreArt, ElementPlacement.PLACEATEND); nm.move(lk, ElementPlacement.PLACEATEND); nm.name = "IBW mark";
    var nb = gb(nm), ms = (ob[2] - ob[0]) / (nb[2] - nb[0]) * 100;
    nm.resize(ms, ms, true, true, true, true, ms, Transformation.CENTER);
    nb = gb(nm); nm.translate(cx(ob) - cx(nb), cy(ob) - cy(nb));
    oldM.remove(); break;
  }
  var yr = lk.textFrames.add(); yr.contents = "2026"; yr.name = "Year";
  yr.textRange.characterAttributes.textFont = font(["JostItalic-Light", "JostItalic-Regular"]);
  yr.textRange.characterAttributes.size = 100; yr.textRange.characterAttributes.fillColor = dcol;
  var ib = ink(yr); yr.textRange.characterAttributes.size = 100 * (db[1] - db[3]) / (ib[1] - ib[3]);
  ib = ink(yr); yr.translate(db[0] - ib[0], db[3] - ib[3]);
  lk.rotate(90);
  var lb = gb(lk), thick = 16.5 * IN, s3 = thick / (lb[2] - lb[0]) * 100;
  lk.resize(s3, s3, true, true, true, true, s3, Transformation.CENTER);
  lb = gb(lk); var ac = P("A", 18, 69); lk.translate(ac[0] - cx(lb), ac[1] - cy(lb));
  log("lockup " + ((gb(lk)[2] - gb(lk)[0]) / IN).toFixed(1) + " x " + ((gb(lk)[1] - gb(lk)[3]) / IN).toFixed(1) + " in");

  // B central: Hosted By + Hashed Emergent, horizontal
  var he = heGroup.duplicate(LcoreArt, ElementPlacement.PLACEATEND); he.name = "Hosted By Hashed Emergent";
  var hb2 = gb(he), s4 = 22 * IN / (hb2[2] - hb2[0]) * 100;
  he.resize(s4, s4, true, true, true, true, s4, Transformation.CENTER);
  hb2 = gb(he); var bc = P("B", 18, 54); he.translate(bc[0] - cx(hb2), bc[1] - cy(hb2));

  // C central: #IBW2026 vertical
  var tag = LcoreArt.textFrames.add(); tag.contents = "#IBW2026"; tag.name = "#IBW2026";
  tag.textRange.characterAttributes.textFont = font(["JostItalic-SemiBold", "JostItalic-Medium"]);
  tag.textRange.characterAttributes.size = 300; tag.textRange.characterAttributes.fillColor = WHITE;
  tag.rotate(90);
  var tb = ink(tag), s5 = 54 * IN / (tb[1] - tb[3]);
  tag.textRange.characterAttributes.size = 300 * s5;
  tb = ink(tag); var cc = P("C", 18, 84); tag.translate(cc[0] - cx(tb), cc[1] - cy(tb));

  // white lotus on the two tall side panels of the band
  var spots = [["B", 18, 114, "View B — lotus"], ["C", 18, 24, "View C — lotus"]];
  for (i = 0; i < spots.length; i++) {
    var lo = lotusMono.duplicate(LovArt, ElementPlacement.PLACEATEND); lo.name = spots[i][3];
    var lob = gb(lo), s6 = 20 * IN / (lob[2] - lob[0]) * 100;
    lo.resize(s6, s6, true, true, true, true, s6, Transformation.CENTER);
    lob = gb(lo); var lc = P(spots[i][0], spots[i][1], spots[i][2]); lo.translate(lc[0] - cx(lob), lc[1] - cy(lob));
  }

  srcGlass.close(SaveOptions.DONOTSAVECHANGES); srcWrap.close(SaveOptions.DONOTSAVECHANGES); srcStage.close(SaveOptions.DONOTSAVECHANGES);

  // ---------- labels
  var labels = { B: "VIEW B — side", A: "VIEW A — front", C: "VIEW C — side", D: "VIEW D — faces wall" };
  for (var k in labels) {
    var lt = Llab.textFrames.add(); lt.contents = labels[k];
    lt.textRange.characterAttributes.textFont = font(["JostRoman-Medium", "JostRoman-Regular"]);
    lt.textRange.characterAttributes.size = 160; lt.textRange.characterAttributes.fillColor = cmyk(0, 0, 0, 70);
    var lbb = gb(lt), lp = P(k, 18, -6); lt.translate(lp[0] - cx(lbb), lp[1] - cy(lbb));
  }

  // ---------- artboards: overview + one per printable piece (names carry the spec labels)
  doc.artboards[0].name = "Overview (not for print)";
  function ab(col, x0, y0, x1, y1, name) { var a = doc.artboards.add([P(col, x0, y1)[0], P(col, x0, y1)[1], P(col, x1, y0)[0], P(col, x1, y0)[1]]); a.name = name; }
  ab("A", 2, 0, 34, H, "A main 2'8 x 11'6 (x2)");
  ab("A", 0, 90, 36, 138, "A top overlay 3' x 4' (x2)");
  ab("A", 0, 0, 36, 48, "A bottom overlay 3' x 4' (x2)");
  ab("B", 0, 90, 36, 138, "B top panel 3' x 4' (x2)");
  ab("B", 2, 18, 34, 90, "B central 2'8 x 6' (x2)");
  ab("B", 0, 0, 36, 18, "B bottom panel 3' x 1'6 (x2)");
  ab("C", 0, 120, 36, 138, "C top panel 3' x 1'6 (x2)");
  ab("C", 2, 48, 34, 120, "C central 2'8 x 6' (x2)");
  ab("C", 0, 0, 36, 48, "C bottom panel 3' x 4' (x2)");
  ab("D", 2, 0, 34, H, "D main 2'8 x 11'6 (x2)");
  ab("D", 0, 90, 36, 138, "D top overlay 3' x 4' (x2)");
  ab("D", 0, 0, 36, 48, "D bottom overlay 3' x 4' (x2)");

  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.embedICCProfile = true; so.compressed = true;
  doc.saveAs(new File(OUT), so);
  doc.artboards.setActiveArtboardIndex(0);
  var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.horizontalScale = 12; po.verticalScale = 12; po.transparency = false;
  doc.exportFile(new File(ROOT + "work/overview.png"), ExportType.PNG24, po);
  log("saved + overview exported");
  flush();
  return "ok";
})();
