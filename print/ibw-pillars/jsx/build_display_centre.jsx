#target illustrator
// IBW 2026 — Branding Display (Small), CENTRE panel 4' x 8', 3" bleed.
// Background = Stage 2 Banners aurora mapped over the whole 6' x 8' display frame so the
// left (1' x 4') and right (1' x 6') panels can later be cut from the same field and align.
(function () {
  var ROOT = "C:/Users/USER/ibw-pillars/";
  var PKG = "C:/Users/USER/Downloads/IBW2026_Branding_Display_Small/";
  var LOG = [];
  function log(s) { LOG.push(s); }
  function flush() { var f = new File(ROOT + "work/display_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }
  function gb(it) { return it.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var a = []; for (var i = 0; i < c.length; i++) a.push(c[i]); return a; }
  function cmyk(c, m, y, k) { var o = new CMYKColor(); o.cyan = c; o.magenta = m; o.yellow = y; o.black = k; return o; }
  var WHITE = cmyk(0, 0, 0, 0);
  function font(n) { for (var i = 0; i < n.length; i++) { try { return app.textFonts.getByName(n[i]); } catch (e) {} } throw new Error("font " + n.join("/")); }
  function ink(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }
  function anchors(p) { var a = []; for (var i = 0; i < p.pathPoints.length; i++) a.push(p.pathPoints[i].anchor); return a; }

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var IN = 72, W = 48, H = 96, BLEED = 3, SAFE = 4;

  // ---------- sources
  var st2 = app.open(new File(ROOT + "ref/stage2_banners.ai")), st2Grad = null;
  var t2 = arr(st2.layers[0].pageItems);
  for (var i = 0; i < t2.length && !st2Grad; i++) for (var j = 0; j < t2[i].pageItems.length; j++) { var cg = t2[i].pageItems[j]; if (cg.typename == "GroupItem" && cg.clipped) { st2Grad = cg; break; } }
  var glass = app.open(new File(ROOT + "work/glass.ai"));
  var gTops = arr(glass.layers[0].pageItems);
  function glassInner(abi) { var r = glass.artboards[abi].artboardRect; for (var t = 0; t < gTops.length; t++) { var inn = gTops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r)) < 20) return inn; } return null; }
  var g0i = glassInner(0), g1i = glassInner(1), heGroup = null, ibwMark = null, r0 = glass.artboards[0].artboardRect;
  for (i = 0; i < g0i.pageItems.length; i++) { var it = g0i.pageItems[i], b = gb(it); if (it.typename == "GroupItem" && it.pageItems.length == 2 && cx(b) > r0[0] && cx(b) < r0[2]) heGroup = it; }
  for (i = 0; i < g1i.pageItems.length; i++) if (g1i.pageItems[i].name == "Logo") { var lg = g1i.pageItems[i]; for (j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }
  app.preferences.PDFFileOptions.pageToOpen = 1;
  var stage = app.open(new File(ROOT + "work/stage2.pdf")), lockup = null, sIt = arr(stage.layers[0].pageItems);
  for (i = 0; i < sIt.length; i++) for (j = 0; j < sIt[i].pageItems.length; j++) { var s = sIt[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockup) lockup = s; }
  log("sources st2 " + !!st2Grad + " he " + !!heGroup + " mark " + !!ibwMark + " lockup " + !!lockup);

  // ---------- document
  var pre = new DocumentPreset();
  pre.title = "IBW2026_BrandingDisplaySmall_CENTRE"; pre.width = W * IN; pre.height = H * IN;
  pre.units = RulerUnits.FeetInches; pre.colorMode = DocumentColorSpace.CMYK;
  pre.documentBleedLink = true; pre.documentBleedOffsetRect = [BLEED * IN, BLEED * IN, BLEED * IN, BLEED * IN];
  pre.rasterResolution = DocumentRasterResolution.HighResolution;
  var doc = app.documents.addDocument("Print", pre);
  doc.artboards[0].name = "CENTRE panel 4' x 8' (3\" bleed)";
  var AB = doc.artboards[0].artboardRect;             // [l, t, r, b]
  function P(x, y) { return [AB[0] + x * IN, AB[3] + y * IN]; }   // inches from bottom-left of the centre panel
  var Lbg = doc.layers[0]; Lbg.name = "Background — Stage 2 gradient";
  var Ltype = doc.layers.add(); Ltype.name = "IBW lockup & Hosted By";
  var Llogo = doc.layers.add(); Llogo.name = "Logo placeholder (replace)";
  var Lguide = doc.layers.add(); Lguide.name = "Guides — safe area & side panels (non-printing)"; Lguide.printable = false;

  // ---------- background: Stage 2 aurora over the full 6' x 8' display frame (centre spans x 0..48 of -12..60)
  var d = st2Grad.duplicate(Lbg, ElementPlacement.PLACEATEND);
  var cp = findClip(d), A0 = anchors(cp), A = anchors(cp);
  A.sort(function (u, v) { return u[0] - v[0]; });
  var left = [A[0], A[1]].sort(function (u, v) { return u[1] - v[1]; }), right = [A[2], A[3]].sort(function (u, v) { return u[1] - v[1]; });
  var p0 = left[0], p1 = right[0], p2 = left[1], iBL = 0;
  for (i = 0; i < A0.length; i++) if (A0[i][0] == p0[0] && A0[i][1] == p0[1]) iBL = i;
  var q0 = P(-12 - BLEED, -BLEED), q1 = P(60 + BLEED, -BLEED), q2 = P(-12 - BLEED, H + BLEED);
  var ux = p1[0] - p0[0], uy = p1[1] - p0[1], vx = p2[0] - p0[0], vy = p2[1] - p0[1];
  var Ux = q1[0] - q0[0], Uy = q1[1] - q0[1], Vx = q2[0] - q0[0], Vy = q2[1] - q0[1], det = ux * vy - vx * uy;
  var m = app.getIdentityMatrix();
  m.mValueA = (Ux * vy - Vx * uy) / det; m.mValueC = (-Ux * vx + Vx * ux) / det;
  m.mValueB = (Uy * vy - Vy * uy) / det; m.mValueD = (-Uy * vx + Vy * ux) / det;
  m.mValueTX = q0[0] - (m.mValueA * p0[0] + m.mValueC * p0[1]); m.mValueTY = q0[1] - (m.mValueB * p0[0] + m.mValueD * p0[1]);
  d.transform(m, true, true, true, true, 100, Transformation.DOCUMENTORIGIN);
  var bl2 = anchors(cp)[iBL]; d.translate(q0[0] - bl2[0], q0[1] - bl2[1]);
  cp.remove();
  var base = Lbg.pathItems.rectangle(AB[1] + BLEED * IN, AB[0] - BLEED * IN, (W + 2 * BLEED) * IN, (H + 2 * BLEED) * IN);
  base.stroked = false; base.fillColor = cmyk(0, 0, 0, 100);
  var bg = Lbg.groupItems.add(); bg.name = "CENTRE background (6' frame, clipped to centre + bleed)";
  d.move(bg, ElementPlacement.PLACEATEND); base.move(bg, ElementPlacement.PLACEATEND);
  var clip = bg.pathItems.rectangle(AB[1] + BLEED * IN, AB[0] - BLEED * IN, (W + 2 * BLEED) * IN, (H + 2 * BLEED) * IN);
  clip.move(bg, ElementPlacement.PLACEATBEGINNING); bg.clipped = true; clip.clipping = true;

  // ---------- IBW 2026 CONFERENCE lockup (native mark, live year)
  var lk = lockup.duplicate(Ltype, ElementPlacement.PLACEATEND); lk.name = "IBW 2026 Conference lockup";
  var lkb = gb(lk), row = [];
  for (i = 0; i < lk.pageItems.length; i++) { var li = lk.pageItems[i], lb = gb(li); if (li.typename != "GroupItem" && (lb[1] - lb[3]) < (lkb[1] - lkb[3]) * 0.45 && lb[1] > cy(lkb)) row.push(li); }
  row.sort(function (u, v) { return gb(u)[0] - gb(v)[0]; });
  var digits = row.slice(row.length - 4), db = null, dcol = null;
  for (i = 0; i < digits.length; i++) { var dg = gb(digits[i]); db = db ? [Math.min(db[0], dg[0]), Math.max(db[1], dg[1]), Math.max(db[2], dg[2]), Math.min(db[3], dg[3])] : dg; if (!dcol) dcol = digits[i].typename == "CompoundPathItem" ? digits[i].pathItems[0].fillColor : digits[i].fillColor; digits[i].remove(); }
  for (i = 0; i < lk.pageItems.length; i++) if (lk.pageItems[i].typename == "GroupItem" && lk.pageItems[i].pageItems.length == 20) {
    var om = lk.pageItems[i], ob = gb(om), nm = ibwMark.duplicate(Ltype, ElementPlacement.PLACEATEND); nm.move(lk, ElementPlacement.PLACEATEND);
    var nb = gb(nm), ms = (ob[2] - ob[0]) / (nb[2] - nb[0]) * 100; nm.resize(ms, ms, true, true, true, true, ms, Transformation.CENTER);
    nb = gb(nm); nm.translate(cx(ob) - cx(nb), cy(ob) - cy(nb)); om.remove(); break;
  }
  var yr = Ltype.textFrames.add(); yr.contents = "2026"; yr.name = "Year";
  yr.textRange.characterAttributes.textFont = font(["JostItalic-Light", "JostItalic-Regular"]);
  yr.textRange.characterAttributes.size = 100; yr.textRange.characterAttributes.fillColor = dcol;
  var ib = ink(yr); yr.textRange.characterAttributes.size = 100 * (db[1] - db[3]) / (ib[1] - ib[3]);
  ib = ink(yr); yr.translate(db[0] - ib[0], db[3] - ib[3]); yr.move(lk, ElementPlacement.PLACEATEND);
  function place(item, widthIn, xIn, yIn) {
    var b0 = gb(item), s0 = widthIn * IN / (b0[2] - b0[0]) * 100;
    item.resize(s0, s0, true, true, true, true, s0, Transformation.CENTER);
    var c0 = P(xIn, yIn), b1 = gb(item); item.translate(c0[0] - cx(b1), c0[1] - cy(b1));
  }
  place(lk, 26, W / 2, 80);
  var he = heGroup.duplicate(Ltype, ElementPlacement.PLACEATEND); he.name = "Hosted By Hashed Emergent";
  place(he, 13, W / 2, 13);

  // ---------- main logo placeholder
  var g = Llogo.groupItems.add(); g.name = "Main logo (placeholder)";
  var pw = 34, ph = 18, pcx = W / 2, pcy = 49, c0 = P(pcx - pw / 2, pcy + ph / 2);
  var fillR = g.pathItems.roundedRectangle(c0[1], c0[0], pw * IN, ph * IN, 0.8 * IN, 0.8 * IN); fillR.stroked = false; fillR.fillColor = WHITE; fillR.opacity = 8;
  var dash = g.pathItems.roundedRectangle(c0[1], c0[0], pw * IN, ph * IN, 0.8 * IN, 0.8 * IN);
  dash.filled = false; dash.stroked = true; dash.strokeColor = WHITE; dash.strokeWidth = 0.12 * IN; dash.strokeDashes = [0.6 * IN, 0.4 * IN]; dash.opacity = 75;
  function txt(str, fonts, capIn, yIn, op, track) {
    var t = g.textFrames.add(); t.contents = str;
    var ca = t.textRange.characterAttributes; ca.textFont = font(fonts); ca.size = capIn * IN * 1.45; ca.fillColor = WHITE; ca.tracking = track;
    t.paragraphs[0].paragraphAttributes.justification = Justification.CENTER;
    var bb = ink(t), cc = P(pcx, yIn); t.translate(cc[0] - cx(bb), cc[1] - cy(bb)); t.opacity = op;
  }
  txt("LOGO HERE", ["JostRoman-SemiBold", "Jost-SemiBold"], 2.6, pcy + 1.6, 85, 150);
  txt("Partner logo · white / knock-out", ["JostRoman-Regular", "Jost-Regular"], 0.9, pcy - 2.6, 60, 40);

  // ---------- non-printing guides: 4" safe area + where the side panels sit
  var safe = Lguide.pathItems.rectangle(AB[1] - SAFE * IN, AB[0] + SAFE * IN, (W - 2 * SAFE) * IN, (H - 2 * SAFE) * IN); safe.guides = true;
  function note(str, xIn, yIn) { var t = Lguide.textFrames.add(); t.contents = str; t.textRange.characterAttributes.textFont = font(["JostRoman-Regular", "Jost-Regular"]); t.textRange.characterAttributes.size = 40; t.textRange.characterAttributes.fillColor = cmyk(0, 0, 0, 60); var bb = gb(t), cc = P(xIn, yIn); t.translate(cc[0] - cx(bb), cc[1] - cy(bb)); }
  var lp = Lguide.pathItems.rectangle(P(-12, 48)[1], P(-12, 0)[0], 12 * IN, 48 * IN); lp.guides = true;
  var rp = Lguide.pathItems.rectangle(P(48, 72)[1], P(48, 0)[0], 12 * IN, 72 * IN); rp.guides = true;
  note("LEFT 1' x 4'", -6, 51); note("RIGHT 1' x 6'", 54, 75);

  st2.close(SaveOptions.DONOTSAVECHANGES); glass.close(SaveOptions.DONOTSAVECHANGES); stage.close(SaveOptions.DONOTSAVECHANGES);
  Lbg.locked = true;
  var fld = new Folder(PKG); if (!fld.exists) fld.create();
  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true;
  doc.saveAs(new File(PKG + "IBW2026_BrandingDisplaySmall_CENTRE.ai"), so);
  // preview
  var opt = new ExportForScreensOptionsPNG24(); opt.scaleType = ExportForScreensScaleType.SCALEBYFACTOR; opt.scaleTypeValue = 0.25; opt.transparentBackground = false;
  var item = new ExportForScreensItemToExport(); item.artboards = "1"; item.document = false;
  doc.exportForScreens(new Folder(ROOT + "work/display_shot"), ExportForScreensType.SE_PNG24, opt, item, "centre_");
  // outlined copy for sending
  for (i = 0; i < doc.layers.length; i++) doc.layers[i].locked = false;
  var tfs = []; for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
  for (i = tfs.length - 1; i >= 0; i--) tfs[i].createOutline();
  Lbg.locked = true;
  doc.saveAs(new File(PKG + "IBW2026_BrandingDisplaySmall_CENTRE_OUTLINED.ai"), so);
  doc.close(SaveOptions.DONOTSAVECHANGES);
  app.open(new File(PKG + "IBW2026_BrandingDisplaySmall_CENTRE.ai"));
  log("saved; outlined " + tfs.length);
  flush();
  return "ok";
})();
