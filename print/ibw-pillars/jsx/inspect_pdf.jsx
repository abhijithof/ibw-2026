#target illustrator
(function () {
  var files = ["C:/Users/USER/ibw-pillars/work/stage2.pdf", "C:/Users/USER/ibw-pillars/work/pillarwrap.pdf"];
  var out = [];
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  function r(a) { var s = []; for (var k = 0; k < a.length; k++) s.push(Math.round(a[k])); return s.join(","); }
  function walk(item, depth) {
    var pad = ""; for (var d = 0; d < depth; d++) pad += "  ";
    var line = pad + item.typename + " '" + item.name + "' [" + r(item.geometricBounds) + "]";
    if (item.typename == "TextFrame") line += " text='" + item.contents + "'";
    if (item.typename == "GroupItem") line += " n=" + item.pageItems.length + (item.clipped ? " clipped" : "");
    out.push(line);
    if (item.typename == "GroupItem" && depth < 4 && item.pageItems.length < 40) for (var j = 0; j < item.pageItems.length; j++) walk(item.pageItems[j], depth + 1);
  }
  for (var f = 0; f < files.length; f++) {
    var opts = app.preferences.PDFFileOptions; opts.pageToOpen = 1;
    var doc = app.open(new File(files[f]));
    out.push("=== " + files[f] + " ab=" + doc.artboards[0].artboardRect.join(",") + " scale=" + doc.scaleFactor);
    for (var L = 0; L < doc.layers.length; L++) {
      out.push("LAYER " + doc.layers[L].name + " items=" + doc.layers[L].pageItems.length);
      for (var k = 0; k < doc.layers[L].pageItems.length && k < 60; k++) walk(doc.layers[L].pageItems[k], 1);
    }
    doc.close(SaveOptions.DONOTSAVECHANGES);
  }
  var log = new File("C:/Users/USER/ibw-pillars/work/inspect_pdf.txt"); log.encoding = "UTF-8"; log.open("w"); log.write(out.join("\n")); log.close();
  return "ok";
})();
