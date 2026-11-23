#target illustrator
// Re-order the COMMUNITY PARTNERS grid in the user's edited wall (Downloads/IBW2026_Entry_Branding.ai) and add
// Namaste Web3 + ETH VJTI. Touches only the children of the COMMUNITY PARTNERS group; everything else stays as the user left it.
(function () {
  var LIB = "C:/Users/USER/Downloads/IBW2026_Sponsors_Partners_Logos/HQ_PNG/7_Community_Partners/";
  var LOG = [];
  function log(s) { LOG.push(s); var f = new File("C:/Users/USER/ibw-entry-branding/work/reorder_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); }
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
  var doc = null;
  for (var i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) doc = app.open(new File("C:/Users/USER/Downloads/IBW2026_Entry_Branding.ai"));
  var IN = 72, AB = doc.artboards[0].artboardRect;
  function P(x, y) { return [AB[0] + x * IN, AB[1] - y * IN]; }

  var lay = doc.layers.getByName("Community Partners"), grp = null;
  for (i = 0; i < lay.groupItems.length; i++) if (lay.groupItems[i].name == "COMMUNITY PARTNERS" && lay.groupItems[i].parent == lay) grp = lay.groupItems[i];
  var byName = {}, loose = [];
  for (i = 0; i < grp.pageItems.length; i++) { var it = grp.pageItems[i]; if (it.parent != grp) continue; if (it.name) byName[it.name] = it; else loose.push(it); }
  log("children named " + (function () { var n = 0; for (var k in byName) n++; return n; })() + " loose " + loose.length);
  if (loose.length != 1) return "expected 1 unnamed item (Girls Leading Tech), found " + loose.length;
  loose[0].name = "Girls_Leading_Tech"; byName["Girls_Leading_Tech"] = loose[0];

  // new logos, embedded inside the group
  var S = 0.88;                                         // shrink so 7 rows fit where 6 were
  function addPng(stem, name) {
    var g = grp.groupItems.add(); g.name = name;
    var pl = g.placedItems.add(); pl.file = new File(LIB + stem + ".png"); pl.embed();
    var b = leafBounds(g), a = (b[2] - b[0]) / (b[1] - b[3]), area = 18 * S * S, maxW = 8.4 * S, maxH = 4.4 * S;
    var w = Math.sqrt(area * a), h = Math.sqrt(area / a), s = Math.min(1, maxW / w, maxH / h);
    var sc = Math.min(w * s * IN / (b[2] - b[0]), h * s * IN / (b[1] - b[3])) * 100 / S;   // pre-divide: S is applied to every item below
    g.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);
    byName[name] = g; log("added " + name);
  }
  addPng("37_Namaste_Web3", "Namaste_Web3");
  addPng("38_ETH_VJTI", "ETH_VJTI");

  var ROWS = [
    ["CryptoJobsList", "Team1_India", "DeDen", "HyprEarn", "Web3_Meetups", "Hashtag_Web3"],
    ["Tribe_Academy", "Airdrop_Alert_Daily", "Build3", "Builder_Base", "A36_Labs", "OxSpace"],
    ["Agents_Clan", "Zo_House", "Allspark_Research", "GrowthFi_Studio", "Web3India", "Cubane"],
    ["Girls_Leading_Tech", "Apna_Coding", "Web3_Mumbai", "Hyderabad_DAO", "Lucknow_DAO", "Web3_Surat"],
    ["Web3_Aligarh", "Web3_Kerala_Community", "Infini3", "99th_Floor", "Gryd", "Namaste_Web3"],
    ["HackTour_India", "ArQ", "PU_DAO", "GTU_DAO"],                       // colleges start in the lower lines
    ["Techfest", "BlocSoc_IITR", "Blocsoc_IIT_Delhi", "ETH_VJTI"]          // IITB / IITR / IITD / VJTI side by side
  ];
  var used = 0, total = 0, k;
  for (k in byName) total++;
  var RX0 = 104, RX1 = AB[2] / IN - 6, COLS = 6, cw = (RX1 - RX0) / COLS, Y1 = 52.8, PITCH = 5.68;
  for (var r = 0; r < ROWS.length; r++) {
    var row = ROWS[r], xs = RX0 + (RX1 - RX0 - row.length * cw) / 2 + cw / 2;
    for (var c = 0; c < row.length; c++) {
      var o = byName[row[c]]; if (!o) return "missing " + row[c];
      try { o.locked = false; } catch (e) {}
      var sc = S * 100; o.resize(sc, sc, true, true, true, true, sc, Transformation.CENTER);
      var b = leafBounds(o), t = P(xs + c * cw, Y1 + r * PITCH);
      o.translate(t[0] - (b[0] + b[2]) / 2, t[1] - (b[1] + b[3]) / 2);
      used++;
    }
  }
  log("placed " + used + " of " + total);
  if (used != total) return "count mismatch " + used + "/" + total;
  doc.save();
  log("saved");
  return "ok " + used;
})();
