#target illustrator
(function () {
  var doc = null;
  var names = [];
  for (var i = 0; i < app.documents.length; i++) { var fp = decodeURI(app.documents[i].fullName.toString()); names.push(fp); if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(fp)) doc = app.documents[i]; }
  if (!doc) doc = app.open(new File("C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai"));
  var AB = doc.artboards[0].artboardRect, IN = 72, out = [];
  out.push("artboards " + doc.artboards.length + " AB " + AB.join(","));
  function inch(b) { return [((b[0]-AB[0])/IN).toFixed(1), ((AB[1]-b[1])/IN).toFixed(1), ((b[2]-b[0])/IN).toFixed(1), ((b[1]-b[3])/IN).toFixed(1)].join(","); }
  for (var l = 0; l < doc.layers.length; l++) {
    var L = doc.layers[l];
    out.push("LAYER " + L.name + " locked=" + L.locked + " vis=" + L.visible + " items=" + L.pageItems.length + " sub=" + L.layers.length);
    for (var k = 0; k < L.pageItems.length; k++) { var p = L.pageItems[k]; if (p.parent != L) continue;
      out.push("  " + p.typename + " '" + p.name + "' [" + inch(p.geometricBounds) + "]" + (p.typename == "GroupItem" ? " n=" + p.pageItems.length : ""));
      if (p.typename == "GroupItem" && /PARTNERS|SPONSOR/i.test(p.name)) for (var q = 0; q < p.pageItems.length; q++) { var c = p.pageItems[q]; if (c.parent != p) continue; out.push("     - " + c.typename + " '" + c.name + "' [" + inch(c.geometricBounds) + "]"); }
    }
  }
  var f = new File("C:/Users/USER/ibw-entry-branding/work/user_inspect.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(out.join("\n")); f.close();
  return "ok saved=" + doc.saved;
})();
