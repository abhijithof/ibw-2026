#target illustrator
(function () {
  var doc = app.open(new File("C:/Users/USER/ibw-entry-branding/ref/entry_branding_original.ai"));
  var opt = new ExportForScreensOptionsPNG24(); opt.scaleType = ExportForScreensScaleType.SCALEBYFACTOR; opt.scaleTypeValue = 0.12; opt.transparentBackground = false;
  var item = new ExportForScreensItemToExport(); item.artboards = "1"; item.document = false;
  doc.exportForScreens(new Folder("C:/Users/USER/ibw-entry-branding/work/shot"), ExportForScreensType.SE_PNG24, opt, item, "orig_");
  doc.close(SaveOptions.DONOTSAVECHANGES); return "ok";
})();
