#target illustrator
(function () {
  var R = [], doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == "Untitled-1") doc = app.documents[i];
  if (!doc) return "no Untitled-1"; doc.activate();
  R.push("spots before " + doc.spots.length + ": " + (doc.spots.length ? doc.spots[doc.spots.length - 1].name : ""));
  var names = ["Binance Yellow", "Binance Yellow - HEX F0B90B", "Binance Yellow - HEX F0B90B - C0 M25 Y100 K0", "Binance Yellow   HEX F0B90B   C0 M25 Y100 K0"];
  for (var n = 0; n < names.length; n++) {
    var col = new CMYKColor(); col.magenta = 25; col.yellow = 100;
    var s = doc.spots.add(); s.color = col; s.colorType = ColorModel.PROCESS;
    try { s.name = names[n]; R.push("ok: " + names[n]); } catch (e) { R.push("FAIL(" + names[n].length + "): " + names[n] + " -> " + e); }
  }
  doc.close(SaveOptions.DONOTSAVECHANGES); R.push("closed my Untitled-1");
  return R.join("\n");
})();
