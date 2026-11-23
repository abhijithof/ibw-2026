#target illustrator
// Read-only: every raster/placed item in the whole wall doc, with layer path and bounds.
(function () {
  var doc = null, i, out = [];
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  var AB = doc.artboards[0].artboardRect, IN = 72;
  function lp(it) { var s = [], p = it.parent; while (p && p.typename != "Document") { s.unshift(p.name || p.typename); p = p.parent; } return s.join(" > "); }
  function f(b) { return "x " + ((b[0] - AB[0]) / IN).toFixed(1) + "-" + ((b[2] - AB[0]) / IN).toFixed(1) + " y " + ((AB[1] - b[1]) / IN).toFixed(1) + "-" + ((AB[1] - b[3]) / IN).toFixed(1); }
  var col = [doc.rasterItems, doc.placedItems];
  for (var c = 0; c < 2; c++) for (i = 0; i < col[c].length; i++) { var it = col[c][i], b = it.geometricBounds;
    var x0 = (b[0] - AB[0]) / IN, y0 = (AB[1] - b[1]) / IN; if (x0 > 60 && x0 < 80 && y0 > 30 && y0 < 45) out.push(it.typename + " | " + lp(it) + " | " + f(b) + (it.hidden ? " HIDDEN" : "") + " op" + it.opacity + " | clipping-parent=" + (it.parent.typename == "GroupItem" ? it.parent.clipped : "-")); }
  var fo = new File("C:/Users/USER/ibw-entry-branding/work/inspect_region.txt"); fo.encoding = "UTF-8"; fo.open("w"); fo.write(out.join("\n")); fo.close();
  return out.length;
})();
