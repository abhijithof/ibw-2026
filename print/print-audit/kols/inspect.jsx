#target illustrator
(function () {
  var out = [];
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = app.open(new File("C:/Users/USER/print-audit/kols/inspect_copy.ai"));
  for (var a = 0; a < doc.artboards.length; a++) { var r = doc.artboards[a].artboardRect; out.push("AB" + (a + 1) + " '" + doc.artboards[a].name + "' L " + (r[0] / 72).toFixed(2) + " T " + (r[1] / 72).toFixed(2) + " w " + ((r[2] - r[0]) / 72).toFixed(2) + " h " + ((r[1] - r[3]) / 72).toFixed(2)); }
  function d(p, ind) {
    var b = p.geometricBounds, s = ind + p.typename + " '" + p.name + "' L " + (b[0] / 72).toFixed(2) + " T " + (b[1] / 72).toFixed(2) + " w " + ((b[2] - b[0]) / 72).toFixed(2) + " h " + ((b[1] - b[3]) / 72).toFixed(2);
    if (p.typename == "TextFrame") s += " '" + p.contents.slice(0, 40).replace(/\r/g, "/") + "' font=" + (function(){try{return p.textRange.characterAttributes.textFont.name}catch(e){return "?"}})();
    if (p.typename == "PlacedItem") { try { s += " FILE " + decodeURI(p.file.fsName) + " exists=" + p.file.exists; } catch (e) { s += " FILE ? " + e; } }
    if (p.typename == "RasterItem") { try { s += " embedded " + (p.boundingBox ? "" : ""); } catch (e) {} }
    if (p.hidden) s += " HIDDEN"; if (p.opacity < 100) s += " op" + p.opacity; if (p.locked) s += " LOCKED";
    if (p.typename == "GroupItem") { s += " n=" + p.pageItems.length + (p.clipped ? " CLIP" : ""); out.push(s); for (var k = 0; k < p.pageItems.length; k++) if (p.pageItems[k].parent == p) d(p.pageItems[k], ind + "  "); return; }
    out.push(s);
  }
  function walk(L, ind) {
    out.push(ind + "LAYER '" + L.name + "' vis=" + L.visible + " locked=" + L.locked);
    for (var k = 0; k < L.pageItems.length; k++) if (L.pageItems[k].parent == L) d(L.pageItems[k], ind + "  ");
    for (var s = 0; s < L.layers.length; s++) walk(L.layers[s], ind + "    ");
  }
  for (var l = 0; l < doc.layers.length; l++) walk(doc.layers[l], "");
  doc.close(SaveOptions.DONOTSAVECHANGES);
  var fo = new File("C:/Users/USER/print-audit/kols/inspect_out.txt"); fo.encoding = "UTF-8"; fo.open("w"); fo.write(out.join("\n")); fo.close();
  return "ok " + out.length;
})();
