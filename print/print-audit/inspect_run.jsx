#target illustrator
var FILES = ["C:/Users/USER/Downloads/Podcast Panels.ai", "C:/Users/USER/Downloads/Telegram Desktop/Logo Garden.ai"];
// Read-only structure dump of FILES (prepended): layers, top-level items per artboard. Opens and closes only docs it opened.
(function () {
  var out = [];
  for (var f = 0; f < FILES.length; f++) {
    var want = FILES[f].split("/").pop(), doc = null, opened = false;
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == want) doc = app.documents[i];
    if (!doc) { doc = app.open(new File(FILES[f])); opened = true; }
    out.push("## " + doc.name);
    for (var a = 0; a < doc.artboards.length; a++) { var r = doc.artboards[a].artboardRect; out.push("AB" + (a + 1) + " '" + doc.artboards[a].name + "' L " + (r[0] / 72).toFixed(2) + " T " + (r[1] / 72).toFixed(2) + " w " + ((r[2] - r[0]) / 72).toFixed(2) + " h " + ((r[1] - r[3]) / 72).toFixed(2)); }
    function walk(L, ind) {
      out.push(ind + "LAYER '" + L.name + "' vis=" + L.visible + " locked=" + L.locked + " n=" + L.pageItems.length);
      for (var k = 0; k < L.pageItems.length; k++) { var p = L.pageItems[k]; if (p.parent != L) continue; var b = p.geometricBounds;
        out.push(ind + "  " + p.typename + " '" + p.name + "' L " + (b[0] / 72).toFixed(1) + " T " + (b[1] / 72).toFixed(1) + " w " + ((b[2] - b[0]) / 72).toFixed(1) + " h " + ((b[1] - b[3]) / 72).toFixed(1) + (p.typename == "GroupItem" ? " n=" + p.pageItems.length + (p.clipped ? " CLIP" : "") : "") + (p.typename == "TextFrame" ? " '" + p.contents.slice(0, 30) + "'" : "") + (p.hidden ? " HIDDEN" : "") + (p.opacity < 100 ? " op" + p.opacity : "") + (p.blendingMode != BlendModes.NORMAL ? " blend" : "")); }
      for (var s = 0; s < L.layers.length; s++) walk(L.layers[s], ind + "    ");
    }
    for (var l = 0; l < doc.layers.length; l++) walk(doc.layers[l], "");
    if (opened) doc.close(SaveOptions.DONOTSAVECHANGES);
  }
  var fo = new File("C:/Users/USER/print-audit/inspect_out.txt"); fo.encoding = "UTF-8"; fo.open("w"); fo.write(out.join("\n")); fo.close();
  return "ok";
})();
