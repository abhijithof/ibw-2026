#target illustrator
(function () {
  var R = [], doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == "Untitled-1") doc = app.documents[i];
  if (!doc) return "no Untitled-1";
  doc.activate();
  var col = new CMYKColor(); col.cyan = 0; col.magenta = 25; col.yellow = 100; col.black = 0;
  try { var s = doc.spots.add(); R.push("add ok"); } catch (e) { R.push("add: " + e); }
  try { s.color = col; R.push("color ok"); } catch (e) { R.push("color: " + e); }
  try { s.colorType = ColorModel.PROCESS; R.push("type ok"); } catch (e) { R.push("type: " + e); }
  try { s.name = "Test Yellow"; R.push("name ok"); } catch (e) { R.push("name: " + e); }
  doc.close(SaveOptions.DONOTSAVECHANGES); R.push("closed my Untitled-1");
  return R.join(" | ");
})();
