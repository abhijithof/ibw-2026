#target illustrator
(function () {
  var R = [], P = "C:/Users/USER/ibw-pillars/work/";
  function gb(i) { return i.geometricBounds; }
  function rn(a) { var o = []; for (var k = 0; k < a.length; k++) o.push(Math.round(a[k])); return o; }
  function col(c) { if (!c) return "-"; var t = c.typename; if (t == "CMYKColor") return "cmyk(" + rn([c.cyan, c.magenta, c.yellow, c.black]).join(",") + ")"; if (t == "RGBColor") return "rgb(" + rn([c.red, c.green, c.blue]).join(",") + ")"; if (t == "GrayColor") return "gray(" + Math.round(c.gray) + ")"; if (t == "SpotColor") return "spot(" + c.spot.name + ")"; return t; }
  function fillOf(i) { try { if (i.typename == "PathItem") return i.filled ? col(i.fillColor) : "nofill"; if (i.typename == "CompoundPathItem") return col(i.pathItems[0].fillColor); } catch (e) {} return ""; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.preferences.PDFFileOptions.pageToOpen = 1;
  for (var q = app.documents.length - 1; q >= 0; q--) if (app.documents[q].name == "stage2.pdf") app.documents[q].close(SaveOptions.DONOTSAVECHANGES);
  var stage = app.open(new File(P + "stage2.pdf")), sIt = stage.layers[0].pageItems, lockup = null;
  for (var i = 0; i < sIt.length; i++) for (var j = 0; j < sIt[i].pageItems.length; j++) { var s = sIt[i].pageItems[j]; if (s.typename == "GroupItem" && s.pageItems.length == 19 && !lockup) lockup = s; }
  var lb = gb(lockup); R.push("LOCKUP " + rn(lb).join(","));
  for (i = 0; i < lockup.pageItems.length; i++) { var it = lockup.pageItems[i], b = gb(it); R.push(i + " " + it.typename + (it.typename == "GroupItem" ? "[" + it.pageItems.length + "]" : "") + " x" + Math.round(b[0] - lb[0]) + " y" + Math.round(lb[1] - b[1]) + " w" + Math.round(b[2] - b[0]) + " h" + Math.round(b[1] - b[3]) + " " + fillOf(it) + " op" + it.opacity); }
  stage.close(SaveOptions.DONOTSAVECHANGES);
  var svg = app.open(new File("C:/Users/USER/binance-arch/assets/binance_logo.svg"));
  R.push("SVG doc color " + svg.documentColorSpace + " items " + svg.pageItems.length + " paths " + svg.pathItems.length + " compound " + svg.compoundPathItems.length);
  for (i = 0; i < svg.pathItems.length; i++) { var p = svg.pathItems[i], b2 = gb(p); R.push(" p" + i + " x" + Math.round(b2[0]) + " w" + Math.round(b2[2] - b2[0]) + " h" + Math.round(b2[1] - b2[3]) + " clip=" + p.clipping + " " + fillOf(p) + " parent=" + p.parent.typename); }
  svg.close(SaveOptions.DONOTSAVECHANGES);
  return R.join("\n");
})();
