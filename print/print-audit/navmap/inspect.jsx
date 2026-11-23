#target illustrator
(function () {
  var R = [], f = new File("C:/Users/USER/Downloads/IBW2026_PRINT_READY/Entry Branding_PRINT.ai");
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(f), ab = doc.artboards[0].artboardRect;
  function lay(ls, ind) { for (var i = 0; i < ls.length; i++) { var L = ls[i];
    R.push(ind + "LAYER " + L.name + " vis=" + L.visible + " print=" + L.printable + " tmpl=" + L.isTemplate + " items=" + L.pageItems.length); lay(L.layers, ind + "  "); } }
  lay(doc.layers, "");
  for (var i = 0; i < doc.pathItems.length; i++) { var p = doc.pathItems[i], b = p.geometricBounds, w = (b[2] - b[0]) / 72, h = (b[1] - b[3]) / 72;
    if (w < 1 && h > 20) R.push("pts=" + p.pathPoints.length + " closed=" + p.closed + " wpt=" + (b[2]-b[0]).toFixed(4) + " fill=" + (p.filled ? p.fillColor.typename + (p.fillColor.typename=="CMYKColor" ? "(" + [p.fillColor.cyan,p.fillColor.magenta,p.fillColor.yellow,p.fillColor.black].join(",") + ")" : "") : "-")); R.push("VLINE x=" + ((b[0] - ab[0]) / 72).toFixed(2) + " y=" + ((ab[1] - b[1]) / 72).toFixed(1) + " h=" + h.toFixed(1) + " stroked=" + p.stroked + " sw=" + (p.stroked ? p.strokeWidth : "-") + " filled=" + p.filled + " op=" + p.opacity + " hidden=" + p.hidden + " guide=" + p.guides + " clip=" + p.clipping + " layer=" + p.layer.name + " parent=" + p.parent.typename + " blend=" + p.blendingMode); }
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return R.join("\n");
})();
