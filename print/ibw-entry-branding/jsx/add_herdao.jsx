#target illustrator
// Add H.E.R. DAO to line 6 of the COMMUNITY PARTNERS grid (HackTour, ArQ, HER DAO, PU DAO, GTU DAO) in the user's wall.
// Only line 6 moves; same grid constants as community_reorder.jsx.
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
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = null, i;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) doc = app.open(new File("C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai"));
  var IN = 72, AB = doc.artboards[0].artboardRect;
  function P(x, y) { return [AB[0] + x * IN, AB[1] - y * IN]; }
  var lay = doc.layers.getByName("Community Partners"), grp = null;
  for (i = 0; i < lay.groupItems.length; i++) if (lay.groupItems[i].name == "COMMUNITY PARTNERS" && lay.groupItems[i].parent == lay) grp = lay.groupItems[i];
  var byName = {};
  for (i = 0; i < grp.pageItems.length; i++) { var it = grp.pageItems[i]; if (it.parent == grp && it.name) byName[it.name] = it; }
  doc.activate(); doc.activeLayer = lay;   // placedItems.add() goes through the active layer, which may be the locked Guides layer
  for (i = lay.groupItems.length - 1; i >= 0; i--) if (lay.groupItems[i].name == "HER_DAO" && lay.groupItems[i].rasterItems.length == 0) lay.groupItems[i].remove();
  if (byName["HER_DAO"]) { if (byName["HER_DAO"].rasterItems.length == 0) byName["HER_DAO"].remove(); else return "HER_DAO already there"; }   // leftover from the failed first run

  var S = 0.88, g = lay.groupItems.add(); g.name = "HER_DAO";
  var pl = g.placedItems.add(); pl.file = new File("C:/Users/USER/Downloads/IBW2026_Sponsors_Partners_Logos/HQ_PNG/7_Community_Partners/39_HER_DAO.png"); pl.embed();
  var b = leafBounds(g), a = (b[2] - b[0]) / (b[1] - b[3]), area = 18 * S * S, maxW = 8.4 * S, maxH = 4.4 * S;
  var w = Math.sqrt(area * a), h = Math.sqrt(area / a), s = Math.min(1, maxW / w, maxH / h);
  var sc = Math.min(w * s * IN / (b[2] - b[0]), h * s * IN / (b[1] - b[3])) * 100;
  g.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);
  g.move(grp, ElementPlacement.PLACEATEND); byName["HER_DAO"] = g;

  var row = ["HackTour_India", "ArQ", "HER_DAO", "PU_DAO", "GTU_DAO"];
  var RX0 = 104, RX1 = AB[2] / IN - 6, cw = (RX1 - RX0) / 6, y = 52.8 + 5 * 5.68;
  var xs = RX0 + (RX1 - RX0 - row.length * cw) / 2 + cw / 2;
  for (var c = 0; c < row.length; c++) {
    var o = byName[row[c]]; if (!o) return "missing " + row[c];
    var lb = leafBounds(o), t = P(xs + c * cw, y);
    o.translate(t[0] - (lb[0] + lb[2]) / 2, t[1] - (lb[1] + lb[3]) / 2);
  }
  doc.save();
  return "ok";
})();
