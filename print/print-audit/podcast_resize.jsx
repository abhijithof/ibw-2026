#target illustrator
// Podcast setup 2 -> sheet sizes: centre 8x7 -> 8x8 ft, sides 2.88x7 -> 4x8 ft. Works on a copy (editable, live text).
//   backgrounds: stretched to the new panel (soft aurora / image, so the non-uniform stretch is invisible)
//   logos: centre grid keeps logo size, rows spread with the height; side lockup + "hosted by" scale uniformly by K_SIDE
(function () {
  var SRC = "C:/Users/USER/Downloads/IBW2026_PRINT_READY/_editable/Podcast Panels_8x8_4x8.ai";
  var IN = 72, R = [];
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = app.open(new File(SRC)); doc.activate();
  var L = doc.layers[0]; L.locked = false;
  var tops = []; for (var i = 0; i < L.pageItems.length; i++) if (L.pageItems[i].parent == L) { try { L.pageItems[i].locked = false; } catch (e) {} tops.push(L.pageItems[i]); }
  function c(b) { return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; }
  function abInfo(n) { var r = doc.artboards[n].artboardRect; return { r: r, cx: (r[0] + r[2]) / 2, cy: (r[1] + r[3]) / 2, w: r[2] - r[0], h: r[1] - r[3] }; }
  function inAB(it, a) { var p = c(it.geometricBounds); return p[0] > a.r[0] - 6 * IN && p[0] < a.r[2] + 6 * IN; }
  // stretch an item about the panel centre O by (sx, sy), then move by (dx, dy)
  function stretch(it, O, sx, sy, dx, dy) {
    var p = c(it.geometricBounds);
    it.resize(sx * 100, sy * 100, true, true, true, true, Math.sqrt(sx * sy) * 100, Transformation.CENTER);
    it.translate((p[0] - O[0]) * (sx - 1) + dx, (p[1] - O[1]) * (sy - 1) + dy);
  }
  // keep size, scale the offset from O (and optionally size uniformly by k)
  function place(it, O, sx, sy, k, dx, dy) {
    var p = c(it.geometricBounds);
    if (k != 1) it.resize(k * 100, k * 100, true, true, true, true, k * 100, Transformation.CENTER);
    var q = c(it.geometricBounds);
    it.translate(O[0] + (p[0] - O[0]) * sx + dx - q[0], O[1] + (p[1] - O[1]) * sy + dy - q[1]);
  }

  // ---- centre (artboard 1): 96 x 84 -> 96 x 96
  var A = abInfo(0), O = [A.cx, A.cy], sy = 96 * IN / A.h;
  for (i = 0; i < tops.length; i++) { var it = tops[i]; if (!inAB(it, A)) continue;
    if (it.typename == "GroupItem" && it.pageItems.length == 20) {           // logo grid: spread rows, keep logo size
      var kids = []; for (var k = 0; k < it.pageItems.length; k++) if (it.pageItems[k].parent == it) kids.push(it.pageItems[k]);
      for (k = 0; k < kids.length; k++) place(kids[k], O, 1, sy, 1, 0, 0);
      R.push("centre grid " + kids.length + " logos spread x" + sy.toFixed(3));
    } else { stretch(it, O, 1, sy, 0, 0); R.push("centre bg " + it.typename + " stretched"); }
  }
  doc.artboards[0].artboardRect = [A.r[0], A.cy + 48 * IN, A.r[2], A.cy - 48 * IN];

  // ---- sides (artboards 2 and 3): 34.52 x 84 -> 48 x 96, pushed outward so the 3" bleeds don't touch the centre panel
  var K_SIDE = 1.25;
  var sides = [[1, 96 * IN + 10 * IN + 24 * IN], [2, -10 * IN - 24 * IN]];   // [artboard index, new centre x]
  for (var s = 0; s < sides.length; s++) {
    var B = abInfo(sides[s][0]), OB = [B.cx, B.cy], sx2 = 48 * IN / B.w, sy2 = 96 * IN / B.h, dx = sides[s][1] - B.cx;
    for (i = 0; i < tops.length; i++) { var t = tops[i]; if (!inAB(t, B)) continue;
      if (t.typename == "PlacedItem" || t.typename == "RasterItem") { stretch(t, OB, sx2, sy2, dx, 0); R.push("AB" + (sides[s][0] + 1) + " bg stretched"); }
      else { place(t, OB, sx2, sy2, K_SIDE, dx, 0); R.push("AB" + (sides[s][0] + 1) + " " + (t.name || t.typename) + " placed"); }
    }
    doc.artboards[sides[s][0]].artboardRect = [sides[s][1] - 24 * IN, B.cy + 48 * IN, sides[s][1] + 24 * IN, B.cy - 48 * IN];
  }
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  return R.join(" | ");
})();
