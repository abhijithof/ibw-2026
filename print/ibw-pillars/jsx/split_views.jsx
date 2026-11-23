#target illustrator
// Split the master into one file per pillar and view (spec: "Label files by pillar and view A, B, C or D").
// Each file: that view's artboards + art only, type outlined, silk texture linked to the package Links folder.
(function () {
  var PKG = "C:/Users/USER/Downloads/IBW2026_Entry_Pillars/";
  var MASTER = PKG + "IBW2026_Entry_Pillars_MASTER_editable.ai";
  var LOG = [];
  function done(s) { LOG.push(s); var f = new File("C:/Users/USER/ibw-pillars/work/split_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); return s; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var views = ["A", "B", "C", "D"], made = 0;
  for (var pillar = 1; pillar <= 2; pillar++) for (var v = 0; v < views.length; v++) {
    var V = views[v];
    var doc = app.open(new File(MASTER));
    for (var i = 0; i < doc.layers.length; i++) doc.layers[i].locked = false;
    // drop other views' art
    for (i = 0; i < doc.layers.length; i++) {
      var items = []; for (var j = 0; j < doc.layers[i].pageItems.length; j++) items.push(doc.layers[i].pageItems[j]);
      for (j = 0; j < items.length; j++) {
        var n = items[j].name, keep = n.indexOf(V + "_") == 0 || (V == "A" && (n == "IBW 2026 Conference lockup" || n == "Hosted By Hashed Emergent"));
        if (!keep) items[j].remove();
      }
    }
    // drop other views' artboards, label the rest by pillar
    for (i = doc.artboards.length - 1; i >= 0; i--) if (doc.artboards[i].name.indexOf("View " + V) != 0) doc.artboards.remove(i);
    for (i = 0; i < doc.artboards.length; i++) doc.artboards[i].name = "Pillar " + pillar + " — " + doc.artboards[i].name.replace(/\s*\(x2\)/, "");
    // outline type for print
    var tfs = []; for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
    for (i = tfs.length - 1; i >= 0; i--) tfs[i].createOutline();
    try { doc.layers.getByName("Aurora").locked = true; doc.layers.getByName("Band — gradient").locked = true; } catch (e) {}
    var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true;
    var out = PKG + "IBW2026_EntryPillar" + pillar + "_View" + V + ".ai";
    doc.saveAs(new File(out), so);
    LOG.push(out + "  artboards=" + doc.artboards.length + " outlined=" + tfs.length);
    doc.close(SaveOptions.DONOTSAVECHANGES); made++;
  }
  app.open(new File(MASTER));
  return done("made " + made);
})();
