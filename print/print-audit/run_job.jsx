#target illustrator
var JOB = {"swap": [{"L": -71.91, "T": 68.44, "w": 12.86, "file": "C:/Users/USER/print-audit/kols/up/keyur_photo_CMYK.tif"}, {"L": -33.37, "T": -2.2, "w": 6.31, "file": "C:/Users/USER/print-audit/kols/up/icr_qr_CMYK.tif"}], "dst": "C:/Users/USER/Downloads/IBW2026_PRINT_READY/KOLs Podcast Standees_PRINT.ai", "relink": {"100253.png": "C:/Users/USER/Downloads/IBW2026_Entry_Pillars/Links/100253.png", "BG Pattern.png": "C:/Users/USER/Downloads/BG Pattern.png", "Group 1321315042.png": "C:/Users/USER/Downloads/Group 1321315042.png", "Final BG@0.75x.png": "C:/Users/USER/Downloads/IBW STATICS/IBW STATICS/IBW Main Event/\u2705 [SC 1] - Flags/Final Flag Designs_Folder 1/Final Flag Designs_Folder 1/Links/Final BG@0.75x.png", "mudrex_dark.png": "C:/Users/USER/ibw-card-display/logos/report/mudrex_dark.png"}};
// Print-ready copy of one artwork (JOB is prepended by run_print.py). Works only on the _PRINT copy it opens, and closes only that doc.
//   1 unlock  2 relink + embed every placed image  3 drop stray lone-letter text  4 swap the low-res BINGOLD
//   4b swap upscaled rasters  4c drop empty text  5 optional resize (VIP backdrop 8x8 -> 10x10)  6 convert all text to outlines ("curves")  7 save
(function () {
  var R = [];
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = app.open(new File(JOB.dst)); doc.activate();
  function unlockLayers(ls) { for (var i = 0; i < ls.length; i++) { ls[i].locked = false; unlockLayers(ls[i].layers); } }
  unlockLayers(doc.layers);
  var nl = 0; for (var i = 0; i < doc.pageItems.length; i++) { try { if (doc.pageItems[i].locked) { doc.pageItems[i].locked = false; nl++; } } catch (e) {} }
  R.push("unlocked items " + nl);

  // ---- links: relink broken ones by file name, then embed everything
  var emb = 0, fail = [], guard = 0, idx = 0;
  while (idx < doc.placedItems.length && guard++ < 500) {
    var p = doc.placedItems[idx], f = null, nm = "?";
    try { f = p.file; nm = decodeURI(f.name); } catch (e) {}
    try {
      if ((!f || !f.exists) && JOB.relink[nm]) { p.file = new File(JOB.relink[nm]); R.push("relinked " + nm); }
      p.embed(); emb++;
    } catch (e) { fail.push(nm + ": " + e); idx++; }
  }
  R.push("embedded " + emb + (fail.length ? " FAILED " + fail.join("; ") : ""));

  // ---- stray lone letters (e.g. the 'h' on the side panels)
  var killed = 0;
  if (JOB.killLone) for (i = doc.textFrames.length - 1; i >= 0; i--) {
    var t = doc.textFrames[i], c = t.contents.replace(/\s/g, "");
    if (c == JOB.killLone) { t.remove(); killed++; }
  }
  if (JOB.killLone) R.push("removed lone '" + JOB.killLone + "' x" + killed);

  // ---- BINGOLD: replace the 1258x284 raster (aspect 4.43) with the 4x upscale, same transform and stacking
  if (JOB.bingold) {
    var swapped = 0, rs = [];
    for (i = 0; i < doc.rasterItems.length; i++) rs.push(doc.rasterItems[i]);
    for (i = 0; i < rs.length; i++) {
      var o = rs[i], m = o.matrix;   // raster matrices carry a y-flip, so only the x-axis angle is used
      var ang = Math.atan2(m.mValueB, m.mValueA) * 180 / Math.PI;
      var sx = Math.sqrt(m.mValueA * m.mValueA + m.mValueB * m.mValueB), sy = Math.sqrt(m.mValueC * m.mValueC + m.mValueD * m.mValueD);
      // un-rotated size of the image = pixel dims * scale; recover pixel aspect from the matrix-free bounds
      var gbx = o.geometricBounds, vw = gbx[2] - gbx[0], vh = gbx[1] - gbx[3];
      var rad = ang * Math.PI / 180, cs = Math.abs(Math.cos(rad)), sn = Math.abs(Math.sin(rad));
      var w0, h0; if (Math.abs(cs - sn) < 0.05) continue;
      w0 = (vw * cs - vh * sn) / (cs * cs - sn * sn); h0 = (vh * cs - vw * sn) / (cs * cs - sn * sn);
      var asp = w0 / h0;
      if (Math.abs(asp - 1258 / 284) > 0.12) continue;
      var par = o.parent, g = par.groupItems.add(), pl = g.placedItems.add(); pl.file = new File(JOB.bingold); pl.embed();
      var n = g.rasterItems[0];
      n.rotate(ang);
      var nb = n.geometricBounds, s = (vw / (nb[2] - nb[0])) * 100;
      n.resize(s, s, true, true, true, true, s, Transformation.CENTER);
      nb = n.geometricBounds; n.translate((gbx[0] + gbx[2]) / 2 - (nb[0] + nb[2]) / 2, (gbx[1] + gbx[3]) / 2 - (nb[1] + nb[3]) / 2);
      n.opacity = o.opacity; n.blendingMode = o.blendingMode; n.name = "BINGOLD (HQ)";
      n.move(o, ElementPlacement.PLACEBEFORE); g.remove(); o.remove(); swapped++;
      R.push("BINGOLD swapped at " + Math.round(ang) + " deg, " + (w0 / 72).toFixed(1) + "x" + (h0 / 72).toFixed(1) + " in");
    }
    if (!swapped) R.push("BINGOLD: no matching raster found");
  }

  // ---- swap low-res rasters for upscaled files, matched by bounds in inches {L, T, w, file}; same box, opacity and stacking
  if (JOB.swap) for (var sw = 0; sw < JOB.swap.length; sw++) {
    var S = JOB.swap[sw], hit = 0;
    for (i = doc.rasterItems.length - 1; i >= 0; i--) {
      var o = doc.rasterItems[i], b = o.geometricBounds;
      if (Math.abs(b[0] / 72 - S.L) > 0.05 || Math.abs(b[1] / 72 - S.T) > 0.05 || Math.abs((b[2] - b[0]) / 72 - S.w) > 0.05) continue;
      var pl = o.parent.placedItems.add(); pl.file = new File(S.file);
      pl.move(o, ElementPlacement.PLACEBEFORE);
      pl.width = b[2] - b[0]; pl.height = b[1] - b[3]; pl.position = [b[0], b[1]];
      pl.opacity = o.opacity; pl.blendingMode = o.blendingMode;
      pl.embed(); o.remove(); hit++;
    }
    R.push("swapped " + hit + "x " + S.file.split("/").pop());
  }

  // ---- empty text frames (stray clicks with the type tool)
  var empty = 0; for (i = doc.textFrames.length - 1; i >= 0; i--) if (doc.textFrames[i].contents.replace(/\s/g, "") == "") { doc.textFrames[i].remove(); empty++; }
  if (empty) R.push("removed empty text x" + empty);

  // ---- optional resize about the artboard centre (square to square)
  if (JOB.scaleToIn) {
    var ab = doc.artboards[0], r = ab.artboardRect, ox = (r[0] + r[2]) / 2, oy = (r[1] + r[3]) / 2, k = JOB.scaleToIn * 72 / (r[2] - r[0]);
    for (var l = 0; l < doc.layers.length; l++) {
      var L = doc.layers[l], wasVis = L.visible; L.visible = true;
      for (var q = 0; q < L.pageItems.length; q++) { var it = L.pageItems[q]; if (it.parent != L) continue;
        var bb = it.geometricBounds, cx = (bb[0] + bb[2]) / 2, cy = (bb[1] + bb[3]) / 2;
        it.resize(k * 100, k * 100, true, true, true, true, k * 100, Transformation.CENTER);
        it.translate((cx - ox) * (k - 1), (cy - oy) * (k - 1));
      }
      L.visible = wasVis;
    }
    var h = JOB.scaleToIn * 72 / 2; ab.artboardRect = [ox - h, oy + h, ox + h, oy - h];
    R.push("resized x" + k.toFixed(3) + " to " + JOB.scaleToIn + " in square");
  }

  // ---- text -> outlines
  var tfs = [], ok = 0, bad = 0;
  for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
  for (i = tfs.length - 1; i >= 0; i--) { try { tfs[i].createOutline(); ok++; } catch (e) { bad++; } }
  R.push("outlined " + ok + (bad ? " (could not outline " + bad + ")" : "") + ", text left " + doc.textFrames.length);

  doc.save();
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return R.join(" | ");
})();
