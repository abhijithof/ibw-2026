#target illustrator
(function () {
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var R = [], PKG = "C:/Users/USER/Downloads/IBW2026_Binance_Arch/", names = ["IBW2026_Binance_Arch_v2.ai", "IBW2026_Binance_Arch_v2_PRINT.ai"];
  for (var n = 0; n < names.length; n++) {
    var doc = app.open(new File(PKG + names[n]));
    for (var i = 0; i < doc.placedItems.length; i++) { var p = doc.placedItems[i];
      if (decodeURI(p.file.name) == "Preview_Mockup_v2.jpg") { var b0 = p.geometricBounds; p.file = new File(PKG + "Links/Preview_Mockup_v2.jpg"); var b1 = p.geometricBounds; R.push(names[n] + ": relinked, moved " + Math.abs(b0[0] - b1[0]).toFixed(2) + "pt"); } }
    doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  }
  return R.join(" | ");
})();