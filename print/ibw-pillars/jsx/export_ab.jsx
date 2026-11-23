#target illustrator
// export every artboard of the open pillars doc as PNG (scale from work/export_scale.txt, default 15%)
(function () {
  var doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name.indexOf("IBW2026_Entry_Pillars") == 0) doc = app.documents[i];
  var sc = 15, f = new File("C:/Users/USER/ibw-pillars/work/export_scale.txt");
  if (f.exists) { f.open("r"); sc = parseFloat(f.readln()); f.close(); }
  for (i = 0; i < doc.artboards.length; i++) {
    doc.artboards.setActiveArtboardIndex(i);
    var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.horizontalScale = sc; po.verticalScale = sc; po.transparency = false;
    doc.exportFile(new File("C:/Users/USER/ibw-pillars/work/ab_" + i + ".png"), ExportType.PNG24, po);
  }
  return "ok " + doc.artboards.length;
})();
