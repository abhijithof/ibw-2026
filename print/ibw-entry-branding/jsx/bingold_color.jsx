#target illustrator
// "Make the BINGOLD logo coloured": replace the white coin+wordmark raster (black box) in PLATINUM SPONSORS, and the old
// gold BINGOLD group hidden underneath it, with the coloured coin+wordmark lockup, fitted to the same box and stacking.
(function () {
  var PNG = "C:/Users/USER/ibw-entry-branding/work/bingold_color/BINGOLD_color_lockup.png";
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = null, i;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "wall not open";
  doc.activate();
  var IN = 72, AB = doc.artboards[0].artboardRect;
  var Lsp = doc.layers.getByName("Sponsors"); Lsp.locked = false; doc.activeLayer = Lsp;
  var row = Lsp.groupItems.getByName("PLATINUM SPONSORS");
  var box = null, old = null;
  for (i = 0; i < row.pageItems.length; i++) { var p = row.pageItems[i]; if (p.parent != row) continue;
    var b = p.geometricBounds, x0 = (b[0] - AB[0]) / IN;
    if (p.typename == "RasterItem" && x0 > 65) box = p;
    if (p.typename == "GroupItem" && p.name == "BINGOLD") old = p; }
  if (!box) return "white BINGOLD raster not found";
  var bb = box.geometricBounds, bw = bb[2] - bb[0], bh = bb[1] - bb[3], cx = (bb[0] + bb[2]) / 2, cy = (bb[1] + bb[3]) / 2;

  var pl = Lsp.placedItems.add(); pl.file = new File(PNG);
  var g = row.groupItems.add(); g.name = "BINGOLD"; g.move(box, ElementPlacement.PLACEBEFORE);
  pl.move(g, ElementPlacement.PLACEATEND);
  var pb = pl.geometricBounds, pw = pb[2] - pb[0], ph = pb[1] - pb[3];
  var s = Math.min(bw / pw, bh * 0.98 / ph) * 100;
  pl.resize(s, s, true, true, true, true, s, Transformation.CENTER);
  pb = pl.geometricBounds; pl.translate(cx - (pb[0] + pb[2]) / 2, cy - (pb[1] + pb[3]) / 2);
  pl.embed();
  box.remove(); if (old) old.remove();
  var nb = g.geometricBounds;
  doc.save();
  return "ok coloured BINGOLD " + ((nb[2] - nb[0]) / IN).toFixed(1) + "x" + ((nb[1] - nb[3]) / IN).toFixed(1) + " in at x " + ((nb[0] - AB[0]) / IN).toFixed(1) + " y " + ((AB[1] - nb[1]) / IN).toFixed(1) + (old ? " | old hidden gold group removed" : "");
})();
