#target illustrator
// PRINT copy: text -> outlines, guides layer removed, image stays LINKED (spec: links in a separate folder, do not embed bitmaps).
(function () {
  var R = []; app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(new File("C:/Users/USER/Downloads/IBW2026_Binance_Arch/IBW2026_Binance_Arch_v2_PRINT.ai"));
  for (var i = doc.layers.length - 1; i >= 0; i--) { var L = doc.layers[i]; L.locked = false; if (/NON-PRINTING/.test(L.name)) { L.remove(); R.push("removed guides layer"); } }
  var tfs = []; for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
  var ok = 0; for (i = tfs.length - 1; i >= 0; i--) { tfs[i].createOutline(); ok++; }
  R.push("outlined " + ok + ", text left " + doc.textFrames.length);
  for (i = 0; i < doc.placedItems.length; i++) R.push("link: " + decodeURI(doc.placedItems[i].file.fsName));
  doc.save(); doc.close(SaveOptions.DONOTSAVECHANGES);
  return R.join(" | ");
})();
