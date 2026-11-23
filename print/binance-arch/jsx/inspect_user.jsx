#target illustrator
(function () {
  var R = [], doc = null; for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == "IBW2026_Binance_Arch_PRINT.ai") doc = app.documents[i];
  if (!doc) return "not open";
  R.push("saved=" + doc.saved + " layers:");
  for (i = 0; i < doc.layers.length; i++) R.push("  " + doc.layers[i].name + " locked=" + doc.layers[i].locked + " vis=" + doc.layers[i].visible + " items=" + doc.layers[i].pageItems.length);
  for (i = 0; i < doc.artboards.length; i++) { var r = doc.artboards[i].artboardRect; R.push("AB" + i + " " + doc.artboards[i].name + " | " + ((r[2] - r[0]) / 72) + "x" + ((r[1] - r[3]) / 72)); }
  for (i = 0; i < doc.placedItems.length; i++) { var p = doc.placedItems[i], b = p.geometricBounds; R.push("placed " + decodeURI(p.file.name) + " w=" + ((b[2] - b[0]) / 72).toFixed(2) + "in"); }
  var A = doc.artboards[0].artboardRect, n = 0; for (i = 0; i < doc.pageItems.length; i++) { var it = doc.pageItems[i]; if (it.parent.typename != "Layer") continue; var b2 = it.geometricBounds;
    if (b2[0] >= A[0] - 1 && b2[2] <= A[2] + 1 && b2[1] <= A[1] + 1 && b2[3] >= A[3] - 1) R.push("A item: " + it.typename + " '" + it.name + "' layer=" + it.layer.name + " x" + ((b2[0] - A[0]) / 72 - 3).toFixed(1) + "-" + ((b2[2] - A[0]) / 72 - 3).toFixed(1) + " y" + ((A[1] - b2[1]) / 72 - 3).toFixed(1) + "-" + ((A[1] - b2[3]) / 72 - 3).toFixed(1)); }
  var f = []; for (i = 0; i < app.textFonts.length; i++) if (/^Jost/.test(app.textFonts[i].name)) f.push(app.textFonts[i].name); R.push("Jost fonts: " + f.join(", "));
  return R.join("\n");
})();
