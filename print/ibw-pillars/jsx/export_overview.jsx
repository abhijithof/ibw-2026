#target illustrator
(function () {
  var doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name.indexOf("IBW2026_Entry_Pillars") == 0) doc = app.documents[i];
  doc.artboards.setActiveArtboardIndex(0);
  var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.horizontalScale = 30; po.verticalScale = 30; po.transparency = false;
  doc.exportFile(new File("C:/Users/USER/ibw-pillars/out/IBW2026_Entry_Pillars_Overview.png"), ExportType.PNG24, po);
  return "ok";
})();
