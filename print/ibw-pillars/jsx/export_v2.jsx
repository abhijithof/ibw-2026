#target illustrator
// Export each artboard of the open v2 pillars doc to work/shots/<id>.png via Export for Screens.
(function () {
  var doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name.indexOf("IBW2026_Entry_Pillars") == 0) doc = app.documents[i];
  var ids = ["A_main", "A_top", "A_bot", "B_top", "B_mid", "B_bot", "C_top", "C_mid", "C_bot", "D_main", "D_top", "D_bot"];
  var names = [];
  for (i = 0; i < doc.artboards.length; i++) { names.push(doc.artboards[i].name); doc.artboards[i].name = ids[i]; }
  var folder = new Folder("C:/Users/USER/ibw-pillars/work/shots"); if (!folder.exists) folder.create();
  var opt = new ExportForScreensOptionsPNG24();
  var sf = new File("C:/Users/USER/ibw-pillars/work/shot_scale.txt"), sc = 2;
  if (sf.exists) { sf.open("r"); sc = parseFloat(sf.readln()); sf.close(); }
  opt.scaleType = ExportForScreensScaleType.SCALEBYFACTOR; opt.scaleTypeValue = sc; opt.transparentBackground = false;
  var item = new ExportForScreensItemToExport(); item.artboards = "1-" + doc.artboards.length; item.document = false;
  doc.exportForScreens(folder, ExportForScreensType.SE_PNG24, opt, item, "");
  for (i = 0; i < doc.artboards.length; i++) doc.artboards[i].name = names[i];
  return "ok";
})();
