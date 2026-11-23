#target illustrator
// Put the rendered mockup (linked) into the PREVIEW artboard's mockup frame of the v2 master, then save.
(function () {
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var PKG = "C:/Users/USER/Downloads/IBW2026_Binance_Arch/", doc = app.open(new File(PKG + "IBW2026_Binance_Arch_v2.ai")), L = doc.layers.getByName("PREVIEW (not for print)"), fr = null;
  for (var i = 0; i < L.pathItems.length; i++) if (L.pathItems[i].name == "MOCKUP FRAME") fr = L.pathItems[i];
  if (!fr) { doc.close(SaveOptions.DONOTSAVECHANGES); return "no frame"; }
  for (i = L.placedItems.length - 1; i >= 0; i--) if (L.placedItems[i].name == "Mockup (linked)") L.placedItems[i].remove();
  doc.activeLayer = L; var pl = L.placedItems.add(); pl.file = new File(PKG + "Links/Preview_Mockup_v2.jpg"); pl.name = "Mockup (linked)";
  var f = fr.geometricBounds, b = pl.geometricBounds, s = Math.min((f[2] - f[0]) / (b[2] - b[0]), (f[1] - f[3]) / (b[1] - b[3])) * 100;
  pl.resize(s, s, true, true, true, true, s, Transformation.CENTER); b = pl.geometricBounds;
  pl.translate((f[0] + f[2]) / 2 - (b[0] + b[2]) / 2, (f[1] + f[3]) / 2 - (b[1] + b[3]) / 2); fr.remove();
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES); return "mockup placed";
})();
