#target illustrator
// PRINT copy of the kiosk table vinyl: all type outlined (gold type stays a clipping mask), guides layer removed, mascot stays LINKED.
(function () {
  var PKG = "C:/Users/USER/Downloads/IBW2026_Japap_Kiosk/", ED = "IBW2026_Japap_Kiosk_Table_35x33in.ai", PR = "IBW2026_Japap_Kiosk_Table_35x33in_PRINT.ai";
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = null, i;
  for (i = app.documents.length - 1; i >= 0; i--) { var n = app.documents[i].name; if (n == PR) app.documents[i].close(SaveOptions.DONOTSAVECHANGES); }
  for (i = 0; i < app.documents.length; i++) if (app.documents[i].name == ED) doc = app.documents[i];
  if (!doc) doc = app.open(new File(PKG + ED));
  if (!doc.saved) doc.save();
  var so = new IllustratorSaveOptions(); so.pdfCompatible = true; so.embedLinkedFiles = false;
  doc.saveAs(new File(PKG + PR), so);   // doc is now the PRINT file
  for (i = doc.layers.length - 1; i >= 0; i--) if (/^Guides/.test(doc.layers[i].name)) { doc.layers[i].locked = false; doc.layers[i].remove(); }
  for (i = doc.textFrames.length - 1; i >= 0; i--) doc.textFrames[i].createOutline();
  var left = doc.textFrames.length;
  doc.save();
  var f = new File("C:/Users/USER/japap-kiosk/work/print_log.txt"); f.open("w"); f.write("text frames left " + left + ", placed " + doc.placedItems.length + ", raster " + doc.rasterItems.length); f.close();
  doc.close(SaveOptions.DONOTSAVECHANGES);
  app.open(new File(PKG + ED));   // leave the editable file open for the user
})();
