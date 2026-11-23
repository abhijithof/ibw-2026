#target illustrator
// PhotoOp_PRINT.ai: replace the two linked rear posters with the embedded seam-fixed CMYK raster (exact bleed box), outline text, save.
// Opens and closes only PhotoOp_PRINT.ai.
(function () {
  var R = [], DST = "C:/Users/USER/Downloads/IBW2026_PRINT_READY/PhotoOp_PRINT.ai";
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = app.open(new File(DST)); doc.activate();
  if (doc.name != "PhotoOp_PRINT.ai") return "wrong doc " + doc.name;
  for (var i = 0; i < doc.layers.length; i++) doc.layers[i].locked = false;
  var top = null, kill = [];
  for (i = 0; i < doc.placedItems.length; i++) { var p = doc.placedItems[i], n = decodeURI(p.file.name);
    if (n.indexOf("Vintage Mumbai Waterfront") == 0) top = p;
    if (n.indexOf("Vintage Mumbai Waterfront") == 0 || n.indexOf("Mumbai Blockchain Week") == 0) kill.push(p); }
  if (!top || kill.length != 2) return "posters not found (" + kill.length + ")";
  var np = top.layer.placedItems.add(); np.file = new File("C:/Users/USER/print-audit/photoop/rear_CMYK_100ppi.tif");
  np.move(top, ElementPlacement.PLACEBEFORE);
  var ab = doc.artboards[1].artboardRect, L = ab[0] - 216, T = ab[1] + 216, W = ab[2] - ab[0] + 432, H = ab[1] - ab[3] + 432;
  np.width = W; np.height = H; np.left = L; np.top = T;
  var g = np.geometricBounds; R.push("placed " + [g[0], g[1], g[2], g[3]].join(",") + " want " + [L, T, L + W, T - H].join(","));
  for (i = 0; i < kill.length; i++) kill[i].remove();
  np.embed(); R.push("embedded; placed left " + doc.placedItems.length + ", rasters " + doc.rasterItems.length);
  var tfs = [], ok = 0; for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
  for (i = tfs.length - 1; i >= 0; i--) { try { tfs[i].createOutline(); ok++; } catch (e) { R.push("outline fail " + e); } }
  R.push("outlined " + ok + ", text left " + doc.textFrames.length);
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  return R.join(" | ");
})();
