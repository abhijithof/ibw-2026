#target illustrator
// Sheet: "add liminal - silver". Add the official Liminal SVG to the SILVER SPONSORS row of the user's wall and
// re-space that row (Tangem, Pi42, Bybit, Verem, Liminal) with equal gaps, centred in the sponsor column.
// Only the silver row moves; sizes of existing logos are kept. Liminal gets the mean visual area of the row.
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
  doc.activate();
  var IN = 72, AB = doc.artboards[0].artboardRect;
  var Lsp = doc.layers.getByName("Sponsors"); doc.activeLayer = Lsp;
  var row = Lsp.groupItems.getByName("SILVER SPONSORS"), kids = [];
  for (i = 0; i < row.pageItems.length; i++) if (row.pageItems[i].parent == row) kids.push(row.pageItems[i]);
  for (i = 0; i < kids.length; i++) if (/liminal/i.test(kids[i].name)) return "Liminal already in the silver row";
  // mean area, max height, row centre line
  var area = 0, maxH = 0, cyS = 0, b;
  for (i = 0; i < kids.length; i++) { b = leafBounds(kids[i]); var w = b[2] - b[0], h = b[1] - b[3]; area += w * h; maxH = Math.max(maxH, h); cyS += (b[1] + b[3]) / 2; }
  area /= kids.length; cyS /= kids.length;

  // import the SVG as native vectors (same way the wall was built)
  var d = app.open(new File("C:/Users/USER/Downloads/IBW2026_Sponsors_Partners_Logos/HQ_SVG/4_Silver_Sponsors/04_Liminal.svg")), items = [], k;
  for (k = 0; k < d.pageItems.length; k++) if (d.pageItems[k].parent.typename == "Layer") items.push(d.pageItems[k]);
  var g = d.groupItems.add();
  for (k = items.length - 1; k >= 0; k--) { try { items[k].move(g, ElementPlacement.PLACEATBEGINNING); } catch (e) {} }
  var lim = g.duplicate(Lsp, ElementPlacement.PLACEATEND); lim.name = "Liminal";   // cross-doc duplicate must target a layer
  d.close(SaveOptions.DONOTSAVECHANGES); doc.activate(); lim.move(row, ElementPlacement.PLACEATEND);
  b = leafBounds(lim); var asp = (b[2] - b[0]) / (b[1] - b[3]);
  var tw = Math.sqrt(area * asp), th = Math.sqrt(area / asp); if (th > maxH) { tw *= maxH / th; th = maxH; }
  var sc = tw / (b[2] - b[0]) * 100; lim.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);

  // equal gaps across the sponsor column (same span the labels use: 6" .. 98" from the left)
  var order = []; for (i = 0; i < kids.length; i++) order.push(kids[i]);
  order.sort(function (u, v) { return leafBounds(u)[0] - leafBounds(v)[0]; }); order.push(lim);
  var sumW = 0, ws = []; for (i = 0; i < order.length; i++) { b = leafBounds(order[i]); ws.push(b[2] - b[0]); sumW += ws[i]; }
  var X0 = AB[0] + 10 * IN, X1 = AB[0] + 94 * IN, gap = (X1 - X0 - sumW) / (order.length - 1);
  if (gap < 2.5 * IN) { gap = 2.5 * IN; var tot = sumW + gap * (order.length - 1); X0 = AB[0] + 52 * IN - tot / 2; }
  var x = X0, names = [];
  for (i = 0; i < order.length; i++) { b = leafBounds(order[i]); order[i].translate(x - b[0], cyS - (b[1] + b[3]) / 2); x += ws[i] + gap; names.push((order[i].name || order[i].typename) + " " + (ws[i] / IN).toFixed(1)); }
  doc.save();
  return "ok gap " + (gap / IN).toFixed(2) + " in | " + names.join(", ") + " | liminal " + (tw / IN).toFixed(1) + "x" + (th / IN).toFixed(1);
})();
