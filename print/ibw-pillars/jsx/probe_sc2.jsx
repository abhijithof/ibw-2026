#target illustrator
(function () {
  var out = [];
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(new File("C:/Users/USER/ibw-pillars/ref/sc2.ai"));
  function pts(p) { var s = []; for (var i = 0; i < p.pathPoints.length; i++) { var a = p.pathPoints[i].anchor; s.push("(" + Math.round(a[0]) + "," + Math.round(a[1]) + ")"); } return s.join(" "); }
  var L = doc.layers.getByName("Layer 3");
  for (var i = 0; i < L.pageItems.length; i++) {
    var g = L.pageItems[i];
    if (g.typename != "GroupItem") continue;
    var clip = null, inner = null;
    if (g.clipped) inner = g; else for (var j = 0; j < g.pageItems.length; j++) if (g.pageItems[j].typename == "GroupItem" && g.pageItems[j].clipped) inner = g.pageItems[j];
    if (!inner) continue;
    for (j = 0; j < inner.pageItems.length; j++) if (inner.pageItems[j].typename == "PathItem" && inner.pageItems[j].clipping) clip = inner.pageItems[j];
    out.push("top " + i + " clipPts " + (clip ? pts(clip) : "none"));
    for (j = 0; j < inner.pageItems.length; j++) { var c = inner.pageItems[j]; var e = ""; if (c.typename == "PathItem") { try { e = " fill=" + c.fillColor.typename + (c.fillColor.typename == "CMYKColor" ? "(" + [c.fillColor.cyan, c.fillColor.magenta, c.fillColor.yellow, c.fillColor.black].join("/") + ")" : ""); } catch (x) {} } out.push("   " + c.typename + e + " op=" + c.opacity); }
  }
  var L1 = doc.layers.getByName("Layer 1");
  for (i = 0; i < L1.pageItems.length; i++) {
    var f = L1.pageItems[i];
    var e2 = ""; if (f.typename == "PathItem") { try { e2 = " fill=(" + [f.fillColor.cyan, f.fillColor.magenta, f.fillColor.yellow, f.fillColor.black].join("/") + ")"; } catch (x) {} }
    out.push("L1 " + f.typename + " clipped=" + (f.clipped || false) + " " + e2 + " [" + f.geometricBounds.join(",") + "]");
    if (f.typename == "GroupItem") for (j = 0; j < f.pageItems.length; j++) { var k = f.pageItems[j]; out.push("    " + k.typename + " [" + k.geometricBounds.join(",") + "]" + (k.typename == "GroupItem" ? " n=" + k.pageItems.length : "")); }
  }
  doc.close(SaveOptions.DONOTSAVECHANGES);
  var log = new File("C:/Users/USER/ibw-pillars/work/sc2_probe.txt"); log.encoding = "UTF-8"; log.open("w"); log.write(out.join("\n")); log.close();
  return "ok";
})();
