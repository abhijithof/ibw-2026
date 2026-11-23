#target illustrator
// Swap the ballroom map link (2).png -> (3).png in the user's open Entry Branding.ai; same pixel size, so the transform is kept.
(function () {
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = null; for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == "Entry Branding.ai") doc = app.documents[i];
  if (!doc) return "Entry Branding.ai not open";
  var NEW = new File("C:/Users/USER/Downloads/IBW26-ballroom-1-navigate-rot180-map-79x59in (3).png"), R = [];
  for (i = 0; i < doc.placedItems.length; i++) { var p = doc.placedItems[i], nm = ""; try { nm = decodeURI(p.file.name); } catch (e) { continue; }
    if (nm.indexOf("ballroom-1-navigate") < 0) continue;
    var b0 = p.geometricBounds; p.file = NEW; var b1 = p.geometricBounds;
    R.push(nm + " -> " + decodeURI(p.file.name) + " | bounds delta " + Math.max(Math.abs(b0[0]-b1[0]), Math.abs(b0[1]-b1[1]), Math.abs(b0[2]-b1[2]), Math.abs(b0[3]-b1[3])).toFixed(3) + "pt"); }
  if (R.length) doc.save();
  return R.join("\n") || "no ballroom map link found";
})();
