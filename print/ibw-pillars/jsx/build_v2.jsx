#target illustrator
// IBW 2026 Entry Pillars v2 — built the way the 2025 [SC 2] entrance pillar file is built:
// one artboard per print piece, aurora = 2025 slanted-panel construction mapped onto the 2026 diagonals,
// band blocks = the IBW crystal flower continuing around the pillar, type tilted to the diagonals.
(function () {
  var ROOT = "C:/Users/USER/ibw-pillars/";
  var OUT = ROOT + "out/IBW2026_Entry_Pillars.ai";
  var LINK = ROOT + "out/Links/100253.png";
  var LOG = [];
  function log(s) { LOG.push(s); }
  function flush() { var f = new File(ROOT + "work/v2_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }
  function gb(it) { return it.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  function arr(c) { var a = []; for (var i = 0; i < c.length; i++) a.push(c[i]); return a; }
  function cmyk(c, m, y, k) { var o = new CMYKColor(); o.cyan = c; o.magenta = m; o.yellow = y; o.black = k; return o; }
  function font(n) { for (var i = 0; i < n.length; i++) { try { return app.textFonts.getByName(n[i]); } catch (e) {} } throw new Error("font " + n.join("/")); }
  function ink(tf) { var d = tf.duplicate(); var o = d.createOutline(); var b = gb(o); o.remove(); return b; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }
  function anchors(p) { var a = []; for (var i = 0; i < p.pathPoints.length; i++) a.push(p.pathPoints[i].anchor); return a; }
  var TH = Math.atan2(30, 36), THD = TH * 180 / Math.PI;      // 2026 diagonal: 2'6" rise over 3'

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;

  // ---------- sources
  var sc2 = app.open(new File(ROOT + "work/sc2_src.ai"));
  var L3 = sc2.layers.getByName("Layer 3"), L1 = sc2.layers.getByName("Layer 1");
  function innerClip(g) { if (g.clipped) return g; for (var j = 0; j < g.pageItems.length; j++) if (g.pageItems[j].typename == "GroupItem" && g.pageItems[j].clipped) return g.pageItems[j]; return null; }
  var auroraR = innerClip(L3.pageItems[0]);   // 2025 "Right Small": slant rises to the right
  var auroraL = innerClip(L3.pageItems[3]);   // 2025 "Left Small": slant falls to the right
  var labelSet = L3.pageItems[1], labTitle = null, labPlat = null;
  for (var i = 0; i < labelSet.pageItems.length; i++) {
    var g0 = labelSet.pageItems[i];
    if (g0.typename != "GroupItem") continue;
    for (var j = 0; j < g0.pageItems.length; j++) if (g0.pageItems[j].typename == "TextFrame") {
      if (g0.pageItems[j].contents == "TITLE") labTitle = g0;
      if (g0.pageItems[j].contents == "PLATINUM") labPlat = g0;
    }
  }
  var flower = null;
  for (i = 0; i < L1.pageItems.length; i++) if (L1.pageItems[i].typename == "GroupItem") { var fg = L1.pageItems[i]; for (j = 0; j < fg.pageItems.length; j++) if (fg.pageItems[j].typename == "GroupItem") flower = fg.pageItems[j]; }

  var glass = app.open(new File(ROOT + "work/glass.ai"));
  var gTops = arr(glass.layers[0].pageItems);
  function glassInner(abi) { var r = glass.artboards[abi].artboardRect; for (var t = 0; t < gTops.length; t++) { var inn = gTops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r)) < 20) return inn; } return null; }
  var g0i = glassInner(0), g1i = glassInner(1), heGroup = null, binance = null, ibwMark = null;
  var r0 = glass.artboards[0].artboardRect;
  for (i = 0; i < g0i.pageItems.length; i++) {
    var it = g0i.pageItems[i], b = gb(it);
    if (it.typename == "GroupItem" && it.pageItems.length == 2 && cx(b) > r0[0] && cx(b) < r0[2]) heGroup = it;
    if (it.typename == "GroupItem" && it.pageItems.length == 1) { var holder = it.pageItems[0]; for (j = 0; j < holder.pageItems.length; j++) if (holder.pageItems[j].typename == "GroupItem" && holder.pageItems[j].pageItems.length == 12) binance = holder.pageItems[j]; }
  }
  for (i = 0; i < g1i.pageItems.length; i++) if (g1i.pageItems[i].name == "Logo") { var lg = g1i.pageItems[i]; for (j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }

  // Stage 2 Banners.ai: its aurora (meshes + textures) drives the band blocks
  var st2 = app.open(new File(ROOT + "ref/stage2_banners.ai")), st2Grad = null;
  var st2Tops = arr(st2.layers[0].pageItems);
  for (i = 0; i < st2Tops.length && !st2Grad; i++) for (j = 0; j < st2Tops[i].pageItems.length; j++) { var cg = st2Tops[i].pageItems[j]; if (cg.typename == "GroupItem" && cg.clipped) { st2Grad = cg; break; } }
  app.preferences.PDFFileOptions.pageToOpen = 1;
  var stage = app.open(new File(ROOT + "work/stage2.pdf"));
  var lockup = null, sIt = arr(stage.layers[0].pageItems);
  for (i = 0; i < sIt.length; i++) for (j = 0; j < sIt[i].pageItems.length; j++) { var s = sIt[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockup) lockup = s; }
  log("st2 gradient " + !!st2Grad + " sources aurora " + !!auroraR + !!auroraL + " labels " + !!labTitle + !!labPlat + " flower " + !!flower + " he " + !!heGroup + " binance " + !!binance + " mark " + !!ibwMark + " lockup " + !!lockup);

  // ---------- base document = the 2025 file emptied (keeps 1:10 large canvas, ft-in rulers, CMYK)
  var doc = app.open(new File(ROOT + "work/base.ai"));
  var K = 72 / doc.scaleFactor;                       // document units per real inch
  var F0 = doc.artboards[0].artboardRect, OX = F0[0] - 900, OY = F0[1] + 100;
  for (var L = doc.layers.length - 1; L >= 0; L--) { doc.layers[L].locked = false; doc.layers[L].visible = true; var pis = arr(doc.layers[L].pageItems); for (i = 0; i < pis.length; i++) { try { pis[i].locked = false; pis[i].remove(); } catch (e) {} } }
  while (doc.layers.length > 1) doc.layers[doc.layers.length - 1].remove();
  var Laur = doc.layers[0]; Laur.name = "Aurora";
  var Lband = doc.layers.add(); Lband.name = "Band — gradient";
  var Ltype = doc.layers.add(); Ltype.name = "Logos & Type";
  var Lspon = doc.layers.add(); Lspon.name = "Logo placeholders (replace)";
  var Lcut = doc.layers.add(); Lcut.name = "Die-cut (CutContour)";
  // inches (x right, y up from layout top) -> doc units
  function X(inch) { return OX + inch * K; }
  function Y(inch) { return OY + inch * K; }

  // ---------- piece table: final position (left, top) in layout inches; assembled bottom-left for continuity
  var PIECES = [
    { id: "A_main", ab: "View A — Main 2'8\" x 11'6\" (x2)", L: 0, T: 0, w: 32, h: 138, kind: "core", view: "A" },
    { id: "A_top", ab: "View A — Top diagonal overlay 3' x 4' (x2)", L: 56, T: 0, w: 36, h: 48, kind: "band", u0: 36, y0: 90, poly: [[0, 48], [36, 48], [36, 30], [0, 0]], diag: true },
    { id: "A_bot", ab: "View A — Bottom diagonal overlay 3' x 4' (x2)", L: 56, T: -72, w: 36, h: 48, kind: "band", u0: 36, y0: 0, poly: [[0, 18], [36, 48], [36, 0], [0, 0]], diag: true },
    { id: "B_top", ab: "View B — Top panel 3' x 4' (x2)", L: 116, T: 0, w: 36, h: 48, kind: "band", u0: 0, y0: 90 },
    { id: "B_mid", ab: "View B — Exposed central panel 2'8\" x 6' (x2)", L: 118, T: -72, w: 32, h: 72, kind: "core", view: "B" },
    { id: "B_bot", ab: "View B — Bottom panel 3' x 1'6\" (x2)", L: 116, T: -168, w: 36, h: 18, kind: "band", u0: 0, y0: 0 },
    { id: "C_top", ab: "View C — Top panel 3' x 1'6\" (x2)", L: 176, T: 0, w: 36, h: 18, kind: "band", u0: 72, y0: 120 },
    { id: "C_mid", ab: "View C — Exposed central panel 2'8\" x 6' (x2)", L: 178, T: -42, w: 32, h: 72, kind: "core", view: "C" },
    { id: "C_bot", ab: "View C — Bottom panel 3' x 4' (x2)", L: 176, T: -138, w: 36, h: 48, kind: "band", u0: 72, y0: 0 },
    { id: "D_main", ab: "View D — Main 2'8\" x 11'6\" (x2) — faces wall", L: 236, T: 0, w: 32, h: 138, kind: "core", view: "D" },
    { id: "D_top", ab: "View D — Top diagonal overlay 3' x 4' (x2)", L: 292, T: 0, w: 36, h: 48, kind: "band", u0: 108, y0: 90, poly: [[0, 48], [36, 48], [36, 0], [0, 30]], diag: true },
    { id: "D_bot", ab: "View D — Bottom diagonal overlay 3' x 4' (x2)", L: 292, T: -72, w: 36, h: 48, kind: "band", u0: 108, y0: 0, poly: [[0, 48], [36, 18], [36, 0], [0, 0]], diag: true }
  ];
  // piece-local (inches, origin bottom-left, y up) -> doc units
  function PL(p, x, y) { return [X(p.L + x), Y(p.T - p.h + y)]; }

  // artboards (clear the template's six first)
  while (doc.artboards.length > 1) doc.artboards.remove(doc.artboards.length - 1);
  for (i = 0; i < PIECES.length; i++) {
    var p = PIECES[i], rect = [X(p.L), Y(p.T), X(p.L + p.w), Y(p.T - p.h)];
    if (i == 0) doc.artboards[0].artboardRect = rect; else doc.artboards.add(rect);
    doc.artboards[i].name = p.ab;
  }
  while (doc.artboards.length > PIECES.length) doc.artboards.remove(doc.artboards.length - 1);

  var BLEED = 0.5;
  function polyPath(layer, pts) { var pa = layer.pathItems.add(); pa.setEntirePath(pts); pa.closed = true; return pa; }
  function offsetPoly(pts, o) {
    var n = pts.length, lines = [];
    for (var k = 0; k < n; k++) { var a = pts[k], b2 = pts[(k + 1) % n], dx = b2[0] - a[0], dy = b2[1] - a[1], Ln = Math.sqrt(dx * dx + dy * dy); lines.push([[a[0] + dy / Ln * o, a[1] - dx / Ln * o], [dx, dy]]); }
    var out = [];
    for (k = 0; k < n; k++) { var l1 = lines[(k + n - 1) % n], l2 = lines[k], q = l1[0], r = l1[1], q2 = l2[0], s2 = l2[1], den = r[0] * s2[1] - r[1] * s2[0], tt = ((q2[0] - q[0]) * s2[1] - (q2[1] - q[1]) * s2[0]) / den; out.push([q[0] + r[0] * tt, q[1] + r[1] * tt]); }
    return out;
  }
  function clipGroup(layer, items, clipPts, name) {
    var g = layer.groupItems.add(); g.name = name;
    for (var k = 0; k < items.length; k++) items[k].move(g, ElementPlacement.PLACEATEND);
    var cp = g.pathItems.add(); cp.setEntirePath(clipPts); cp.closed = true; cp.move(g, ElementPlacement.PLACEATBEGINNING);
    g.clipped = true; cp.clipping = true; return g;
  }
  function blackRect(layer, p) {
    var r = layer.pathItems.rectangle(Y(p.T + BLEED), X(p.L - BLEED), (p.w + 2 * BLEED) * K, (p.h + 2 * BLEED) * K);
    r.stroked = false; r.filled = true; r.fillColor = cmyk(0, 0, 0, 100); r.name = "Black"; return r;
  }
  function rectPts(p, o) { return [PL(p, -o, p.h + o), PL(p, p.w + o, p.h + o), PL(p, p.w + o, -o), PL(p, -o, -o)]; }

  // ---------- aurora: map a 2025 slanted panel (BL, BR, TL corners) onto target corners
  function mapAurora(src, p, tBL, tBR, tTL, frac, xr) {
    var d = src.duplicate(Laur, ElementPlacement.PLACEATEND);
    var cpth = findClip(d), A = anchors(cpth), A0 = anchors(cpth);
    A.sort(function (u, v) { return u[0] - v[0]; });
    var left = [A[0], A[1]].sort(function (u, v) { return u[1] - v[1]; }), right = [A[2], A[3]].sort(function (u, v) { return u[1] - v[1]; });
    var p0 = left[0], p1 = right[0], p2 = left[1], blSrc = left[0], iBL = 0;
    for (var ai = 0; ai < A0.length; ai++) if (A0[ai][0] == blSrc[0] && A0[ai][1] == blSrc[1]) iBL = ai;
    // sub-range of the source panel: frac = [v0, v1] up its height, xr = [x0, x1] across its width
    var vr = frac || [0, 1], hr = xr || [0, 1];
    var Ux0 = p1[0] - p0[0], Uy0 = p1[1] - p0[1], Vx0 = p2[0] - p0[0], Vy0 = p2[1] - p0[1];
    var o0 = p0;
    function sp(a, b2) { return [o0[0] + Ux0 * a + Vx0 * b2, o0[1] + Uy0 * a + Vy0 * b2]; }
    p0 = sp(hr[0], vr[0]); p1 = sp(hr[1], vr[0]); p2 = sp(hr[0], vr[1]);
    var q0 = PL(p, tBL[0], tBL[1]), q1 = PL(p, tBR[0], tBR[1]), q2 = PL(p, tTL[0], tTL[1]);
    var ux = p1[0] - p0[0], uy = p1[1] - p0[1], vx = p2[0] - p0[0], vy = p2[1] - p0[1];
    var Ux = q1[0] - q0[0], Uy = q1[1] - q0[1], Vx = q2[0] - q0[0], Vy = q2[1] - q0[1], det = ux * vy - vx * uy;
    var m = app.getIdentityMatrix();
    m.mValueA = (Ux * vy - Vx * uy) / det; m.mValueC = (-Ux * vx + Vx * ux) / det;
    m.mValueB = (Uy * vy - Vy * uy) / det; m.mValueD = (-Uy * vx + Vy * ux) / det;
    m.mValueTX = q0[0] - (m.mValueA * p0[0] + m.mValueC * p0[1]); m.mValueTY = q0[1] - (m.mValueB * p0[0] + m.mValueD * p0[1]);
    d.transform(m, true, true, true, true, 100, Transformation.DOCUMENTORIGIN);
    // correct any origin offset: where did source point p0 land? (track it with a tiny marker)
    var A2 = anchors(cpth), bl2 = A2[iBL];          // same anchor as before the transform (mirrors move it)
    var expBL = [m.mValueA * blSrc[0] + m.mValueC * blSrc[1] + m.mValueTX, m.mValueB * blSrc[0] + m.mValueD * blSrc[1] + m.mValueTY];
    d.translate(expBL[0] - bl2[0], expBL[1] - bl2[1]);
    // relink the silk texture to the packaged Links file
    for (var k = 0; k < d.placedItems.length; k++) { try { d.placedItems[k].file = new File(LINK); } catch (e) { log("relink fail " + e); } }
    cpth.remove();
    return d;
  }
  // faces around the pillar: B | A | C | D. Each face takes a slice of ONE source so colours meet at every
  // corner; C and D run the slices in reverse (mirror) so D's far edge meets B's near edge again.
  var WRAP = { B: [0, 0.5], A: [0.5, 1], C: [1, 0.5], D: [0.5, 0] };
  function corePiece(p) {
    var base = blackRect(Laur, p), aur, xr = WRAP[p.view];
    // targets = the exposed band between the junctions, in this piece's local inches
    if (p.view == "A") aur = mapAurora(auroraR, p, [0, 18], [p.w, 48], [0, 90], null, xr);
    else if (p.view == "D") aur = mapAurora(auroraR, p, [0, 48], [p.w, 18], [0, 120], null, xr);
    else aur = mapAurora(auroraR, p, [0, 0], [p.w, 0], [0, p.h], null, xr);
    return clipGroup(Laur, [aur, base], rectPts(p, BLEED), p.id + " aurora");   // first = front
  }

  // ---------- band: crystal flowers placed in the unfolded band so facets run on across faces
  // band blocks: the 2025 aurora meshes + silk without the black Darken layer -> full brand gradient
  function bandAurora(p) {
    var top = p.y0 >= 90, fb = (top ? 90 : 0) - p.y0, ft = (top ? 138 : 48) - p.y0;
    var d = mapAurora(st2Grad, p, [0, fb], [p.w, fb], [0, ft], top ? [0.83, 1.0] : [0.0, 0.11], WRAP[p.id.charAt(0)]);
    var kids = arr(d.pageItems);
    for (var q = 0; q < kids.length; q++) if (kids[q].typename == "PathItem") { try { if (kids[q].blendingMode == BlendModes.DARKEN) kids[q].remove(); } catch (e) {} }
    d.move(Lband, ElementPlacement.PLACEATEND);
    return d;
  }
  function bandPiece(p) {
    var items = [bandAurora(p)];
    items.push(blackRect(Lband, p));                 // black ground behind the gradient
    var shape = p.poly ? p.poly : [[0, p.h], [p.w, p.h], [p.w, 0], [0, 0]];
    var pts = []; for (k = 0; k < shape.length; k++) pts.push(PL(p, shape[k][0], shape[k][1]));
    var g = clipGroup(Lband, items, offsetPoly(pts, BLEED * K), p.id + " band");
    if (p.diag) {
      var cut = polyPath(Lcut, pts); cut.filled = false; cut.stroked = true; cut.strokeWidth = 0.05;
      var spot; try { spot = doc.spots.getByName("CutContour"); } catch (e) { spot = doc.spots.add(); spot.name = "CutContour"; spot.colorType = ColorModel.SPOT; spot.color = cmyk(0, 100, 0, 0); }
      var sc2c = new SpotColor(); sc2c.spot = spot; sc2c.tint = 100; cut.strokeColor = sc2c; cut.strokeOverprint = true; cut.name = p.id + " cut";
    }
    return g;
  }

  var byId = {};
  for (i = 0; i < PIECES.length; i++) { var pc = PIECES[i]; byId[pc.id] = pc; if (pc.kind == "core") corePiece(pc); else bandPiece(pc); }

  // ---------- View A type: IBW 2026 CONFERENCE lockup + Hosted By, tilted to the diagonal
  var pA = byId.A_main;
  var lk = lockup.duplicate(Ltype, ElementPlacement.PLACEATEND); lk.name = "IBW 2026 Conference lockup";
  var lkb = gb(lk), row = [];
  for (i = 0; i < lk.pageItems.length; i++) { var li = lk.pageItems[i], lb = gb(li); if (li.typename != "GroupItem" && (lb[1] - lb[3]) < (lkb[1] - lkb[3]) * 0.45 && lb[1] > cy(lkb)) row.push(li); }
  row.sort(function (u, v) { return gb(u)[0] - gb(v)[0]; });
  var digits = row.slice(row.length - 4), db = null, dcol = null;
  for (i = 0; i < digits.length; i++) { var dg = gb(digits[i]); db = db ? [Math.min(db[0], dg[0]), Math.max(db[1], dg[1]), Math.max(db[2], dg[2]), Math.min(db[3], dg[3])] : dg; if (!dcol) dcol = digits[i].typename == "CompoundPathItem" ? digits[i].pathItems[0].fillColor : digits[i].fillColor; digits[i].remove(); }
  for (i = 0; i < lk.pageItems.length; i++) if (lk.pageItems[i].typename == "GroupItem" && lk.pageItems[i].pageItems.length == 20) {
    var om = lk.pageItems[i], ob = gb(om), nm = ibwMark.duplicate(Ltype, ElementPlacement.PLACEATEND); nm.move(lk, ElementPlacement.PLACEATEND); nm.name = "IBW mark";
    var nb = gb(nm), ms = (ob[2] - ob[0]) / (nb[2] - nb[0]) * 100; nm.resize(ms, ms, true, true, true, true, ms, Transformation.CENTER);
    nb = gb(nm); nm.translate(cx(ob) - cx(nb), cy(ob) - cy(nb)); om.remove(); break;
  }
  var yr = Ltype.textFrames.add(); yr.contents = "2026"; yr.name = "Year";
  yr.textRange.characterAttributes.textFont = font(["JostItalic-Light", "JostItalic-Regular"]);
  yr.textRange.characterAttributes.size = 100; yr.textRange.characterAttributes.fillColor = dcol;
  var ib = ink(yr); yr.textRange.characterAttributes.size = 100 * (db[1] - db[3]) / (ib[1] - ib[3]);
  ib = ink(yr); yr.translate(db[0] - ib[0], db[3] - ib[3]); yr.move(lk, ElementPlacement.PLACEATEND);
  function placeTilted(item, widthIn, along, perp) {
    var b0 = gb(item), s0 = widthIn * K / (b0[2] - b0[0]) * 100;
    item.resize(s0, s0, true, true, true, true, s0, Transformation.CENTER);
    item.rotate(THD);
    var c0 = PL(pA, 16 + along * Math.cos(TH) - perp * Math.sin(TH), 69 + along * Math.sin(TH) + perp * Math.cos(TH));
    var b1 = gb(item); item.translate(c0[0] - cx(b1), c0[1] - cy(b1));
  }
  placeTilted(lk, 25, 6.5 * Math.tan(TH), 6.5);
  var he = heGroup.duplicate(Ltype, ElementPlacement.PLACEATEND); he.name = "Hosted By Hashed Emergent";
  placeTilted(he, 13, -12 * Math.tan(TH), -12);

  // ---------- logo placeholders
  var WHITE = cmyk(0, 0, 0, 0);
  function placeholder(layer, p, cxIn, cyIn, wIn, hIn, title, sub) {
    var g = layer.groupItems.add(); g.name = p.id + " — " + title + " (placeholder)";
    var c0 = PL(p, cxIn - wIn / 2, cyIn + hIn / 2);
    var r = g.pathItems.roundedRectangle(c0[1], c0[0], wIn * K, hIn * K, 0.6 * K, 0.6 * K);
    r.filled = true; r.fillColor = WHITE; r.opacity = 8;
    var o = g.pathItems.roundedRectangle(c0[1], c0[0], wIn * K, hIn * K, 0.6 * K, 0.6 * K);
    o.filled = false; o.stroked = true; o.strokeColor = WHITE; o.strokeWidth = 0.12 * K / 1; o.strokeDashes = [0.6 * K, 0.4 * K]; o.opacity = 75;
    function txt(str, fontNames, capIn, dy, op, track) {
      var t = g.textFrames.add(); t.contents = str;
      var ca = t.textRange.characterAttributes; ca.textFont = font(fontNames); ca.size = capIn * K * 1.45; ca.fillColor = WHITE; ca.tracking = track;
      t.paragraphs[0].paragraphAttributes.justification = Justification.CENTER;
      var b = ink(t), c1 = PL(p, cxIn, cyIn + dy); t.translate(c1[0] - cx(b), c1[1] - cy(b)); t.opacity = op;
      return t;
    }
    var cap = Math.min(hIn * 0.16, wIn * 0.07);
    txt(title, ["JostRoman-SemiBold", "Jost-SemiBold"], cap, sub ? cap * 0.75 : 0, 85, 150);
    if (sub) txt(sub, ["JostRoman-Regular", "Jost-Regular", "JostRoman-Book"], cap * 0.45, -cap * 0.95, 60, 40);
    return g;
  }
  // band blocks people see (D faces the wall: gradient only)
  placeholder(Lspon, byId.A_top, 18, 37.5, 26, 12, "LOGO HERE", "Partner logo · white / knock-out");
  placeholder(Lspon, byId.A_bot, 18, 9.5, 26, 11, "LOGO HERE", "Partner logo · white / knock-out");
  placeholder(Lspon, byId.B_top, 18, 24, 26, 16, "LOGO HERE", "Partner logo · white / knock-out");
  placeholder(Lspon, byId.C_bot, 18, 24, 26, 16, "LOGO HERE", "Partner logo · white / knock-out");

  // ---------- Views B and C: TITLE + PLATINUM tiers with multi-logo slots
  function tierLabel(src, p, widthIn, yIn) {
    var it2 = src.duplicate(Lspon, ElementPlacement.PLACEATEND);
    var b2 = gb(it2), s2 = widthIn * K / (b2[2] - b2[0]) * 100;
    it2.resize(s2, s2, true, true, true, true, s2, Transformation.CENTER);
    var c2 = PL(p, p.w / 2, yIn); b2 = gb(it2); it2.translate(c2[0] - cx(b2), c2[1] - cy(b2));
    return it2;
  }
  function sponsorStack(p) {
    tierLabel(labTitle, p, 13, 56).name = p.id + " TITLE label";
    placeholder(Lspon, p, 9.5, 48.5, 11, 6, "LOGO", null);
    placeholder(Lspon, p, 22.5, 48.5, 11, 6, "LOGO", null);
    tierLabel(labPlat, p, 15.5, 38.5).name = p.id + " PLATINUM label";
    var rows = [31.5, 24.5];
    for (var r = 0; r < rows.length; r++) {
      placeholder(Lspon, p, 9.5, rows[r], 11, 5, "LOGO", null);
      placeholder(Lspon, p, 22.5, rows[r], 11, 5, "LOGO", null);
    }
  }
  sponsorStack(byId.B_mid); sponsorStack(byId.C_mid);

  sc2.close(SaveOptions.DONOTSAVECHANGES); glass.close(SaveOptions.DONOTSAVECHANGES); stage.close(SaveOptions.DONOTSAVECHANGES); st2.close(SaveOptions.DONOTSAVECHANGES);
  Laur.locked = true; Lband.locked = true;

  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true;
  doc.saveAs(new File(OUT), so);
  log("saved " + OUT + " artboards " + doc.artboards.length + " K=" + K);
  // previews
  for (i = 0; i < doc.artboards.length; i++) {
    doc.artboards.setActiveArtboardIndex(i);
    var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.horizontalScale = 100; po.verticalScale = 100; po.transparency = false;
    doc.exportFile(new File(ROOT + "work/v2_" + PIECES[i].id + ".png"), ExportType.PNG24, po);
  }
  log("previews ok");
  flush();
  return "ok";
})();
