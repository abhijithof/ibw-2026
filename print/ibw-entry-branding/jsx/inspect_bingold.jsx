#target illustrator
// Read-only: dump the items around the BINGOLD slot in the user's master wall.
(function () {
  var doc = null, i, out = [];
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "wall not open";
  var AB = doc.artboards[0].artboardRect, IN = 72;
  function f(b) { return "x " + ((b[0] - AB[0]) / IN).toFixed(1) + "-" + ((b[2] - AB[0]) / IN).toFixed(1) + " y " + ((AB[1] - b[1]) / IN).toFixed(1) + "-" + ((AB[1] - b[3]) / IN).toFixed(1); }
  function walk(it, ind) {
    var b = it.geometricBounds, s = ind + it.typename + " '" + it.name + "' " + f(b);
    if (it.typename == "GroupItem") s += " n=" + it.pageItems.length + (it.clipped ? " CLIP" : "");
    if (it.typename == "PlacedItem") { try { s += " file=" + it.file.name; } catch (e) { s += " file=?"; } }
    if (it.typename == "RasterItem") { try { s += " embedded=" + it.embedded; } catch (e) {} }
    if (it.hidden) s += " HIDDEN"; if (it.opacity < 100) s += " op" + it.opacity;
    out.push(s);
    if (it.typename == "GroupItem") for (var k = 0; k < it.pageItems.length; k++) if (it.pageItems[k].parent == it) walk(it.pageItems[k], ind + "  ");
  }
  var sp = doc.layers.getByName("Sponsors");
  for (i = 0; i < sp.groupItems.length; i++) { var g = sp.groupItems[i]; out.push("== " + g.name); for (var k = 0; k < g.pageItems.length; k++) if (g.pageItems[k].parent == g) walk(g.pageItems[k], "  "); }
  for (i = 0; i < sp.pageItems.length; i++) if (sp.pageItems[i].parent == sp && sp.pageItems[i].typename != "GroupItem") walk(sp.pageItems[i], "loose ");
  var fo = new File("C:/Users/USER/ibw-entry-branding/work/inspect_bingold.txt"); fo.encoding = "UTF-8"; fo.open("w"); fo.write(out.join("\n")); fo.close();
  return "ok";
})();
