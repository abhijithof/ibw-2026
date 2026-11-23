#target illustrator
(function () {
  var doc = null, i;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "not open";
  var AB = doc.artboards[0].artboardRect, IN = 72, out = [];
  function inch(b) { return [((b[0]-AB[0])/IN).toFixed(1), ((AB[1]-b[1])/IN).toFixed(1), ((AB[1]-b[3])/IN).toFixed(1), "w" + ((b[2]-b[0])/IN).toFixed(1)].join(","); }
  function walk(L, ind) {
    out.push(ind + "LAYER " + L.name + " locked=" + L.locked);
    for (var k = 0; k < L.pageItems.length; k++) { var p = L.pageItems[k]; if (p.parent != L) continue;
      if (/aurora/i.test(L.name)) continue;
      var extra = p.typename == "GroupItem" ? " n=" + p.pageItems.length : (p.typename == "TextFrame" ? " '" + p.contents + "'" : "");
      out.push(ind + "  " + p.typename + " '" + p.name + "' [" + inch(p.geometricBounds) + "]" + extra + (p.locked ? " LOCKED" : ""));
      if (p.typename == "GroupItem" && !/PARTNERS|SPONSOR/.test(p.name)) for (var q = 0; q < p.pageItems.length; q++) { var c = p.pageItems[q]; if (c.parent != p) continue; out.push(ind + "     - " + c.typename + " '" + c.name + "' [" + inch(c.geometricBounds) + "]" + (c.typename == "TextFrame" ? " '" + c.contents + "'" : "")); }
    }
    for (var s = 0; s < L.layers.length; s++) walk(L.layers[s], ind + "    ");
  }
  for (var l = 0; l < doc.layers.length; l++) walk(doc.layers[l], "");
  var f = new File("C:/Users/USER/ibw-entry-branding/work/user_inspect2.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(out.join("\n")); f.close();
  return "ok";
})();
