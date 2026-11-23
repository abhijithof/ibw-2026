#target illustrator
// Find (and remove) stray HER DAO placements left by the two failed add_herdao runs. Keeps the one inside COMMUNITY PARTNERS.
(function () {
  var doc = null, i, out = [];
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "wall not open";
  var IN = 72, AB = doc.artboards[0].artboardRect;
  function where(p) { var s = [], q = p.parent; while (q && q.typename != "Document") { s.unshift(q.name || q.typename); q = q.parent; } return s.join(" > "); }
  function inch(b) { return [((b[0]-AB[0])/IN).toFixed(1), ((AB[1]-b[1])/IN).toFixed(1), "w" + ((b[2]-b[0])/IN).toFixed(1)].join(","); }
  var kill = [];
  for (i = 0; i < doc.placedItems.length; i++) {
    var p = doc.placedItems[i], f = ""; try { f = decodeURI(p.file.name); } catch (e) { f = "(no file)"; }
    var w = where(p); out.push("placed " + f + " in " + w + " [" + inch(p.geometricBounds) + "]");
    if (/HER_DAO/i.test(f) || f == "(no file)") kill.push(p);
  }
  for (i = 0; i < doc.groupItems.length; i++) { var g = doc.groupItems[i]; if (g.name == "HER_DAO") out.push("group HER_DAO in " + where(g) + " rasters=" + g.rasterItems.length + " [" + inch(g.geometricBounds) + "]"); }
  var mode = "report";
  if (kill.length) {
    mode = "removed " + kill.length;
    for (i = kill.length - 1; i >= 0; i--) {
      var L = kill[i].layer, wasLocked = L.locked; L.locked = false; kill[i].remove(); L.locked = wasLocked;
    }
    doc.save();
  }
  return mode + " || " + out.join(" || ");
})();
