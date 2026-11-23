#target illustrator
// Keep the bottom 1 ft (12") of the 8 ft wall clear: re-spread both columns vertically so content ends at 83".
// Each column is split into horizontal bands (a label, a logo row, the lockup). Bands keep their order and x positions;
// logo bands shrink by S_LOGO, labels/headlines only move, and the gaps between bands absorb the rest.
(function () {
  var LOG = [];
  function log(s) { LOG.push(s); var f = new File("C:/Users/USER/ibw-entry-branding/work/clear_bottom_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }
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
  var doc = null, i, j;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "wall not open";
  doc.activate();
  var IN = 72, AB = doc.artboards[0].artboardRect, H = (AB[1] - AB[3]) / IN;
  var TOP = 6, CLEAR = 12, MARGIN = 1.0, LIMIT = H - CLEAR - MARGIN;     // content ends 1" above the 2 ft line
  var S_LOGO = 1.08, S_LOCK = 1.05;   // 1.5 ft -> 1 ft: logos grow back to ~their original size, gaps take the rest
  function yIn(v) { return (AB[1] - v) / IN; }

  // ---------- collect units: {it, top, bot, cx, scale}
  var units = [], skipped = [];
  function unit(it, sc) { var b = leafBounds(it); if (!b) return; units.push({ it: it, top: yIn(b[1]), bot: yIn(b[3]), x: (b[0] + b[2]) / 2 / IN, sc: sc, name: it.name }); }
  function L(n) {   // match layer names loosely (em dashes / renames), searching sublayers too
    var key = n.toLowerCase().slice(0, 10), all = [];
    function w(ls) { for (var a = 0; a < ls.length; a++) { all.push(ls[a]); w(ls[a].layers); } } w(doc.layers);
    for (var a = 0; a < all.length; a++) if (all[a].name.toLowerCase().indexOf(key) == 0) return all[a];
    var nm = []; for (a = 0; a < all.length; a++) nm.push(all[a].name); throw new Error("no layer " + n + " in: " + nm.join(" / "));
  }
  unit(L("IBW 2026 lockup").groupItems[0], S_LOCK);
  var sp = L("Sponsors").groupItems;
  for (i = 0; i < sp.length; i++) for (j = 0; j < sp[i].pageItems.length; j++) if (sp[i].pageItems[j].parent == sp[i]) unit(sp[i].pageItems[j], S_LOGO);
  var gridNames = [["Media Partners", "MEDIA PARTNERS"], ["Community Partners", "COMMUNITY PARTNERS"]];
  for (i = 0; i < gridNames.length; i++) { var g = L(gridNames[i][0]).groupItems.getByName(gridNames[i][1]); for (j = 0; j < g.pageItems.length; j++) if (g.pageItems[j].parent == g) unit(g.pageItems[j], S_LOGO); }
  var lab = L("Labels, headlines & dividers");
  for (i = 0; i < lab.pageItems.length; i++) { var p = lab.pageItems[i]; if (p.parent != lab) continue;
    if (p.typename == "GroupItem" && /^(Label|Headline) /.test(p.name)) unit(p, 1); else skipped.push(p);
  }

  // ---------- per column: bands → new positions
  var moved = 0, report = [];
  function column(sel, label) {
    var us = []; for (var k = 0; k < units.length; k++) if (sel(units[k])) us.push(units[k]);
    us.sort(function (a, b) { return a.top - b.top; });
    var bands = [];
    for (k = 0; k < us.length; k++) { var u = us[k], bd = bands[bands.length - 1];
      if (bd && u.top < bd.bot - 0.05) { bd.bot = Math.max(bd.bot, u.bot); bd.us.push(u); bd.sc = Math.min(bd.sc, u.sc); }
      else bands.push({ top: u.top, bot: u.bot, us: [u], sc: u.sc });
    }
    var hSum = 0, gSum = 0;
    for (k = 0; k < bands.length; k++) { hSum += (bands[k].bot - bands[k].top) * bands[k].sc; if (k) gSum += bands[k].top - bands[k - 1].bot; }
    var start = bands[0].top, gk = (LIMIT - start - hSum) / gSum;
    report.push(label + ": " + bands.length + " bands, old bottom " + bands[bands.length - 1].bot.toFixed(2) + ", gap factor " + gk.toFixed(3));
    if (gk < 0.3) throw new Error(label + " gap factor too small " + gk);
    var y = start;
    for (k = 0; k < bands.length; k++) {
      var b = bands[k]; if (k) y += (b.top - bands[k - 1].bot) * gk;
      for (var q = 0; q < b.us.length; q++) {
        var v = b.us[q], it = v.it, s = v.sc;
        var cy = (v.top + v.bot) / 2, ny = y + (cy - b.top) * b.sc;
        if (s != 1) it.resize(s * 100, s * 100, true, true, true, true, s * 100, Transformation.CENTER);
        var nb = leafBounds(it), ncx = (nb[0] + nb[2]) / 2, ncy = (nb[1] + nb[3]) / 2;
        it.translate(v.x * IN - ncx, (AB[1] - ny * IN) - ncy); moved++;
      }
      y += (b.bot - b.top) * b.sc;
    }
    report.push(label + ": new bottom " + y.toFixed(2));
  }
  column(function (u) { return u.x < 100; }, "left");
  column(function (u) { return u.x >= 100; }, "right");
  for (i = 0; i < report.length; i++) log(report[i]);
  log("moved " + moved + " of " + units.length + "; untouched label-layer items: " + skipped.length);
  for (i = 0; i < skipped.length; i++) log("  untouched: " + skipped[i].typename + " '" + skipped[i].name + "' hidden=" + skipped[i].hidden);

  // ---------- non-printing guide at the 2 ft line
  var gl = L("Guides"), wasLocked = gl.locked; gl.locked = false;
  for (var gi = gl.pathItems.length - 1; gi >= 0; gi--) if (/ft clear line$/.test(gl.pathItems[gi].name)) gl.pathItems[gi].remove();
  var ln = gl.pathItems.add(); ln.setEntirePath([[AB[0], AB[3] + CLEAR * IN], [AB[2], AB[3] + CLEAR * IN]]); ln.guides = true; ln.name = (CLEAR / 12) + " ft clear line";
  gl.locked = wasLocked;
  doc.save();
  log("saved");
  return LOG.join(" | ");
})();
