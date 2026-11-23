#target illustrator
(function () {
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(new File("C:/Users/USER/Downloads/IBW2026_PRINT_READY/Entry Branding_PRINT.ai")), ab = doc.artboards[0].artboardRect, n = 0;
  for (var i = 0; i < doc.pathItems.length; i++) { var p = doc.pathItems[i], b = p.geometricBounds;
    if (p.pathPoints.length == 2 && !p.closed && !p.stroked && b[2] - b[0] < 0.01 && (b[1] - b[3]) / 72 > 60) {
      var w = new CMYKColor(); w.cyan = w.magenta = w.yellow = w.black = 0;
      p.stroked = true; p.strokeColor = w; p.strokeWidth = 2; p.strokeCap = StrokeCap.BUTTENDCAP; p.filled = false; p.name = "divider (2pt stroke for print)"; n++; } }
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  return "divider fixed x" + n;
})();
