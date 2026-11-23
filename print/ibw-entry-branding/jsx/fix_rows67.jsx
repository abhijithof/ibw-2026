#target illustrator
// Restore the user's own lines 6-7 of COMMUNITY PARTNERS (line 6: Techfest, HackTour, ArQ, PU DAO, GTU DAO, BlocSoc IITD;
// line 7: BlocSoc IITR, ETH VJTI) and put HER DAO at the start of line 7. Keeps the current (2 ft clear) row heights.
(function () {
  function gb(it) { return it.geometricBounds; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }
  function uni(a, b) { return a ? [Math.min(a[0], b[0]), Math.max(a[1], b[1]), Math.max(a[2], b[2]), Math.min(a[3], b[3])] : b; }
  function leafBounds(it) {
    var t = it.typename, b = null, i;
    if (t == "GroupItem") {
      if (it.clipped) { var c = findClip(it); if (c) return gb(c); }
      for (i = 0; i < it.pageItems.length; i++) { var r = leafBounds(it.pageItems[i]); if (r) b = uni(b, r); }
      return b;
    }
    if (it.hidden) return null;
    if (t == "PathItem") { if (it.clipping || (!it.filled && !it.stroked)) return null; return gb(it); }
    return gb(it);
  }
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = null, i;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "wall not open";
  doc.activate();
  var IN = 72, AB = doc.artboards[0].artboardRect, grp = null, L = doc.layers.getByName("Community Partners");
  for (i = 0; i < L.groupItems.length; i++) if (L.groupItems[i].name == "COMMUNITY PARTNERS" && L.groupItems[i].parent == L) grp = L.groupItems[i];
  var by = {};
  for (i = 0; i < grp.pageItems.length; i++) { var it = grp.pageItems[i]; if (it.parent == grp && it.name) by[it.name] = it; }
  function cyOf(n) { var b = leafBounds(by[n]); return (b[1] + b[3]) / 2; }
  var y6 = cyOf("ArQ"), y7 = cyOf("ETH_VJTI");
  var RX0 = 104 * IN, RX1 = AB[2] - 6 * IN, cw = (RX1 - RX0) / 6;
  var rows = [[["Techfest", "HackTour_India", "ArQ", "PU_DAO", "GTU_DAO", "Blocsoc_IIT_Delhi"], y6],
              [["HER_DAO", "BlocSoc_IITR", "ETH_VJTI"], y7]];
  for (var r = 0; r < rows.length; r++) {
    var names = rows[r][0], y = rows[r][1], xs = RX0 + (RX1 - RX0 - names.length * cw) / 2 + cw / 2;
    for (var c = 0; c < names.length; c++) {
      var o = by[names[c]]; if (!o) return "missing " + names[c];
      var b = leafBounds(o); o.translate(xs + c * cw - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2);
    }
  }
  doc.save();
  return "ok y6 " + ((AB[1] - y6) / IN).toFixed(2) + " y7 " + ((AB[1] - y7) / IN).toFixed(2);
})();
