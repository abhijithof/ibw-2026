#target illustrator
// Logo Garden: built at 1:12 (22" = 22 ft) but 6" tall (6 ft); sheet says 22' x 5'. The designer's own hidden 22x5 rect marks
// the intended area, and the logos already sit inside it. Set the artboard to that rect and stretch the black background so
// it covers the artboard plus bleed. Works on a copy.
(function () {
  var SRC = "C:/Users/USER/Downloads/IBW2026_PRINT_READY/_editable/Logo Garden_22x5ft_SCALE-1to12.ai";
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = app.open(new File(SRC)); doc.activate();
  var L = doc.layers[0], guide = null, bg = null, i, IN = 72;
  for (i = 0; i < L.pathItems.length; i++) { var p = L.pathItems[i]; if (p.parent != L) continue; var b = p.geometricBounds, h = (b[1] - b[3]) / IN;
    if (p.hidden && Math.abs(h - 5) < 0.05) guide = p; else if (!p.hidden && Math.abs(h - 6) < 0.05) bg = p; }
  if (!guide || !bg) { doc.close(SaveOptions.DONOTSAVECHANGES); return "rects not found"; }
  var gbx = guide.geometricBounds;
  doc.artboards[0].artboardRect = [gbx[0], gbx[1], gbx[2], gbx[3]];
  // background: artboard + 1.18" bleed on every side (the file's bleed setting)
  var BL = 1.18 * IN, tgt = [gbx[0] - BL, gbx[1] + BL, gbx[2] + BL, gbx[3] - BL], ob = bg.geometricBounds;
  bg.resize((tgt[2] - tgt[0]) / (ob[2] - ob[0]) * 100, (tgt[1] - tgt[3]) / (ob[1] - ob[3]) * 100, true, true, true, true, 100, Transformation.CENTER);
  ob = bg.geometricBounds; bg.translate((tgt[0] + tgt[2]) / 2 - (ob[0] + ob[2]) / 2, (tgt[1] + tgt[3]) / 2 - (ob[1] + ob[3]) / 2);
  // report logo block placement inside the new artboard
  var lo = null; for (i = 0; i < L.pageItems.length; i++) { var q = L.pageItems[i]; if (q.parent == L && q.typename == "GroupItem") { var qb = q.geometricBounds; lo = lo ? [Math.min(lo[0], qb[0]), Math.max(lo[1], qb[1]), Math.max(lo[2], qb[2]), Math.min(lo[3], qb[3])] : qb; } }
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  return "ok artboard 22x5 in; logos top margin " + ((gbx[1] - lo[1]) / IN).toFixed(2) + " bottom margin " + ((lo[3] - gbx[3]) / IN).toFixed(2) + " left " + ((lo[0] - gbx[0]) / IN).toFixed(2) + " right " + ((gbx[2] - lo[2]) / IN).toFixed(2);
})();
