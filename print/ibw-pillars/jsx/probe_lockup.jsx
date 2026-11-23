#target illustrator
(function () {
  var out = [];
  function r(a) { var s = []; for (var k = 0; k < a.length; k++) s.push(Math.round(a[k])); return s.join(","); }
  var doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name.indexOf("IBW2026_Entry_Pillars") == 0) doc = app.documents[i];
  var L = doc.layers.getByName("Core Artwork");
  for (i = 0; i < L.pageItems.length; i++) {
    var it = L.pageItems[i];
    out.push(it.typename + " '" + it.name + "' [" + r(it.geometricBounds) + "] hidden=" + it.hidden + " op=" + it.opacity);
    if (it.typename == "GroupItem") for (var j = 0; j < it.pageItems.length; j++) {
      var c = it.pageItems[j];
      var extra = "";
      if (c.typename == "GroupItem") { extra = " n=" + c.pageItems.length + " clipped=" + c.clipped; try { var p0 = c.pathItems[0]; extra += " fill0=" + p0.fillColor.typename + " filled=" + p0.filled; } catch (e) {} }
      out.push("   " + c.typename + " [" + r(c.geometricBounds) + "] op=" + c.opacity + " hidden=" + c.hidden + extra);
    }
  }
  var f = new File("C:/Users/USER/ibw-pillars/work/probe.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(out.join("\n")); f.close();
  return "ok";
})();
