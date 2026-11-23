#target illustrator
(function () {
  var doc = null; for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == "Entry Branding.ai") doc = app.documents[i];
  if (!doc) return "not open"; var R = [];
  for (i = 0; i < doc.placedItems.length; i++) { var p = doc.placedItems[i], nm = "?"; try { nm = decodeURI(p.file.fsName); } catch (e) { nm = "MISSING"; }
    var b = p.geometricBounds; R.push("placed " + nm + " | " + ((b[2]-b[0])/72).toFixed(2) + " x " + ((b[1]-b[3])/72).toFixed(2) + " in"); }
  R.push("raster " + doc.rasterItems.length + " | text " + doc.textFrames.length + " | artboards " + doc.artboards.length);
  return R.join("\n");
})();
