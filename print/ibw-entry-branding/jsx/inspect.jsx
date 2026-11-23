#target illustrator
(function () {
  var f = new File("C:/Users/USER/ibw-entry-branding/ref/entry_branding_original.ai");
  var doc = app.open(f);
  var out = [];
  out.push("artboards: " + doc.artboards.length);
  for (var i = 0; i < doc.artboards.length; i++) out.push("  ab" + i + " " + doc.artboards[i].name + " " + doc.artboards[i].artboardRect.join(","));
  try { out.push("scaleFactor " + doc.scaleFactor); } catch (e) {}
  for (var q = 0; q < doc.layers.length; q++) out.push("layer: " + doc.layers[q].name + " sub=" + doc.layers[q].layers.length);
  out.push("rulerUnits " + doc.rulerUnits + " colorSpace " + doc.documentColorSpace);
  function r(a) { var s = []; for (var k = 0; k < a.length; k++) s.push(Math.round(a[k])); return s.join(","); }
  function walk(item, depth) {
    var pad = ""; for (var d = 0; d < depth; d++) pad += "  ";
    var line = pad + item.typename + " '" + item.name + "' [" + r(item.geometricBounds) + "]";
    if (item.typename == "TextFrame") line += " text='" + item.contents + "' font=" + item.textRange.characterAttributes.textFont.name + " size=" + item.textRange.characterAttributes.size;
    if (item.typename == "GroupItem") line += " n=" + item.pageItems.length + (item.clipped ? " clipped" : "");
    if (item.typename == "PlacedItem" || item.typename == "RasterItem") line += " embedded=" + (item.typename == "RasterItem" ? item.embedded : "");
    if (item.opacity != 100) line += " op=" + item.opacity;
    try { if (item.blendingMode != BlendModes.NORMAL) line += " blend=" + item.blendingMode; } catch (e) {}
    out.push(line);
    if (item.typename == "GroupItem" && depth < 4) for (var j = 0; j < item.pageItems.length; j++) walk(item.pageItems[j], depth + 1);
  }
  for (var L = 0; L < doc.layers.length; L++) {
    var lay = doc.layers[L];
    out.push("LAYER '" + lay.name + "' items=" + lay.pageItems.length + " sublayers=" + lay.layers.length);
    for (var k = 0; k < lay.pageItems.length; k++) walk(lay.pageItems[k], 1);
  }
  var log = new File("C:/Users/USER/ibw-entry-branding/work/inspect.txt");
  log.encoding = "UTF-8"; log.open("w"); log.write(out.join("\n")); log.close();
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return "ok";
})();
