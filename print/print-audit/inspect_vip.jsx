#target illustrator
(function () {
  var out = [];
  var files = ["C:/Users/USER/Downloads/Telegram Desktop/VIP COUNTER BACKDROP.ai", "C:/Users/USER/Downloads/IBW2026_PRINT_READY/VIP COUNTER BACKDROP_10x10_PRINT.ai"];
  for (var f = 0; f < files.length; f++) {
    var doc = null, opened = false;
    var want = files[f].split("/").pop();
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == want) doc = app.documents[i];
    if (!doc) { doc = app.open(new File(files[f])); opened = true; }
    var AB = doc.artboards[0].artboardRect, IN = 72;
    out.push("## " + doc.name + " AB " + ((AB[2]-AB[0])/IN) + "in");
    function walk(L, ind) {
      out.push(ind + "LAYER " + L.name + " vis=" + L.visible + " items=" + L.pageItems.length);
      for (var k = 0; k < L.pageItems.length; k++) { var p = L.pageItems[k]; if (p.parent != L) continue; var b = p.geometricBounds;
        out.push(ind + "  " + p.typename + " '" + p.name + "' x " + ((b[0]-AB[0])/IN).toFixed(1) + " y " + ((AB[1]-b[1])/IN).toFixed(1) + " w " + ((b[2]-b[0])/IN).toFixed(1) + " h " + ((b[1]-b[3])/IN).toFixed(1) + " hidden=" + p.hidden + (p.typename == "GroupItem" ? " clipped=" + p.clipped + " n=" + p.pageItems.length : ""));
        if (p.typename == "GroupItem" && p.pageItems.length == 7) for (var q = 0; q < p.pageItems.length; q++) { var c = p.pageItems[q], cb = c.geometricBounds; out.push(ind + "     - " + c.typename + " x " + ((cb[0]-AB[0])/IN).toFixed(1) + " y " + ((AB[1]-cb[1])/IN).toFixed(1) + " w " + ((cb[2]-cb[0])/IN).toFixed(1) + " op=" + c.opacity + " hidden=" + c.hidden + (c.typename == "RasterItem" ? " embedded=" + c.embedded + " status=" + c.status : "") + (c.typename == "PlacedItem" ? " placed" : "")); } }
      for (var s = 0; s < L.layers.length; s++) walk(L.layers[s], ind + "    ");
    }
    for (var l = 0; l < doc.layers.length; l++) walk(doc.layers[l], "");
    if (opened) doc.close(SaveOptions.DONOTSAVECHANGES);
  }
  return out.join("\n");
})();
