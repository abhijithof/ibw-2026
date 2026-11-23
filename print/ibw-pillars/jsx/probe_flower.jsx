#target illustrator
(function () {
  var out = [];
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var sc2 = app.open(new File("C:/Users/USER/ibw-pillars/work/sc2_src.ai"));
  var L1 = sc2.layers.getByName("Layer 1");
  function r(a) { var s = []; for (var k = 0; k < a.length; k++) s.push(Math.round(a[k])); return s.join(","); }
  function walk(it, d) {
    var pad = ""; for (var q = 0; q < d; q++) pad += "  ";
    out.push(pad + it.typename + (it.clipped ? " clipped" : "") + (it.clipping ? " CLIPPING" : "") + " gb[" + r(it.geometricBounds) + "] vb[" + r(it.visibleBounds) + "]" + (it.typename == "GroupItem" ? " n=" + it.pageItems.length : "") + " op=" + it.opacity);
    if (it.typename == "GroupItem" && d < 4) for (var j = 0; j < it.pageItems.length && j < 12; j++) walk(it.pageItems[j], d + 1);
  }
  for (var i = 0; i < L1.pageItems.length; i++) walk(L1.pageItems[i], 0);
  sc2.close(SaveOptions.DONOTSAVECHANGES);
  var f = new File("C:/Users/USER/ibw-pillars/work/flower_probe.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(out.join("\n")); f.close();
  return "ok";
})();
