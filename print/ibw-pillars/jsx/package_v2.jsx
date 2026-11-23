#target illustrator
// Package: save the master into Downloads/IBW2026_Entry_Pillars/ with Links + Fonts, relinked locally,
// then save an outlined-type copy for sending to print.
(function () {
  var PKG = "C:/Users/USER/Downloads/IBW2026_Entry_Pillars/";
  var doc = null;
  for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name.indexOf("IBW2026_Entry_Pillars") == 0) doc = app.documents[i];
  var link = new File(PKG + "Links/100253.png"), n = 0;
  for (i = 0; i < doc.layers.length; i++) doc.layers[i].locked = false;
  for (i = 0; i < doc.placedItems.length; i++) { doc.placedItems[i].file = link; n++; }
  var so = new IllustratorSaveOptions(); so.compatibility = Compatibility.ILLUSTRATOR24; so.pdfCompatible = true; so.compressed = true;
  doc.layers.getByName("Aurora").locked = true; doc.layers.getByName("Band — gradient").locked = true;
  doc.saveAs(new File(PKG + "IBW2026_Entry_Pillars_MASTER_editable.ai"), so);
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return "ok relinked " + n;
})();
