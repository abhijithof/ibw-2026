#target illustrator
// VIP backdrop 10x10 print copy: the gem carries an opacity mask that script transforms don't move, so after the 125% scale it was
// cropped to its old 8x8 spot. Swap it for the clean native IBW mark (same one the lockups use), fitted to the scaled gem's bounds.
(function () {
  function gb(it) { return it.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var p = g.pageItems[i]; if (p.typename == "PathItem" && p.clipping) return p; } return null; }
  function arr(c) { var a = []; for (var i = 0; i < c.length; i++) a.push(c[i]); return a; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var glass = app.open(new File("C:/Users/USER/ibw-pillars/work/glass.ai"));
  var gTops = arr(glass.layers[0].pageItems), r1 = glass.artboards[1].artboardRect, g1i = null, ibwMark = null, i, j;
  for (var t = 0; t < gTops.length; t++) { var inn = gTops[t].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r1)) < 20) g1i = inn; }
  for (i = 0; i < g1i.pageItems.length; i++) if (g1i.pageItems[i].name == "Logo") { var lg = g1i.pageItems[i]; for (j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) ibwMark = lg.pageItems[j]; }
  if (!ibwMark) { glass.close(SaveOptions.DONOTSAVECHANGES); return "no mark"; }

  var doc = app.open(new File("C:/Users/USER/Downloads/IBW2026_PRINT_READY/VIP COUNTER BACKDROP_10x10_PRINT.ai")); doc.activate();
  var L = doc.layers[0], logo = null;
  for (i = 0; i < L.groupItems.length; i++) if (L.groupItems[i].parent == L && L.groupItems[i].pageItems.length == 7) logo = L.groupItems[i];
  var old = null; for (i = 0; i < logo.pageItems.length; i++) if (logo.pageItems[i].typename == "GroupItem") old = logo.pageItems[i];
  var ob = gb(old);
  doc.activeLayer = L;
  var nm = ibwMark.duplicate(L, ElementPlacement.PLACEATEND);
  glass.close(SaveOptions.DONOTSAVECHANGES);
  var nb = gb(nm), s = Math.min((ob[2] - ob[0]) / (nb[2] - nb[0]), (ob[1] - ob[3]) / (nb[1] - nb[3])) * 100;
  nm.resize(s, s, true, true, true, true, s, Transformation.CENTER);
  nb = gb(nm); nm.translate(cx(ob) - cx(nb), (ob[1] + ob[3]) / 2 - (nb[1] + nb[3]) / 2);
  nm.move(old, ElementPlacement.PLACEBEFORE); nm.name = "IBW mark (clean, no mask)";
  old.remove();
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  return "ok old " + ((ob[2] - ob[0]) / 72).toFixed(2) + "x" + ((ob[1] - ob[3]) / 72).toFixed(2) + " new " + ((nb[2] - nb[0]) / 72).toFixed(2) + "x" + ((nb[1] - nb[3]) / 72).toFixed(2);
})();
