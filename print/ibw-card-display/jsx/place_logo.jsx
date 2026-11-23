#target illustrator
// Swap the front panel's sponsor-logo placeholder for a vector logo (SVG/AI/PDF).
// Edit DOC / LOGO / NAME below, then run through COM (DoJavaScriptFile).
(function () {
  var ROOT = "C:/Users/USER/ibw-card-display/";
  var DOC = "C:/Users/USER/Downloads/Card_Display_Panels.ai";
  var LOGO = ROOT + "logos/tangem.svg";
  var NAME = "Tangem";
  var MAX_W = 8.5 * 72, MAX_H = 3.2 * 72;   // inside the 11" safe width, wordmark-friendly
  var LOG = [];
  function done(s) { LOG.push(s); var f = new File(ROOT + "work/place_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); return s; }
  function gb(it) { return it.geometricBounds; }
  function white() { var c = new CMYKColor(); c.cyan = 0; c.magenta = 0; c.yellow = 0; c.black = 0; return c; }
  function paintWhite(it) {
    if (it.typename == "PathItem") { if (it.filled) it.fillColor = white(); if (it.stroked) it.strokeColor = white(); }
    else if (it.typename == "CompoundPathItem") { for (var i = 0; i < it.pathItems.length; i++) paintWhite(it.pathItems[i]); }
    else if (it.typename == "GroupItem") { for (var j = 0; j < it.pageItems.length; j++) paintWhite(it.pageItems[j]); }
  }

  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(new File(DOC));
  var layer = null;
  for (var i = 0; i < doc.layers.length; i++) if (doc.layers[i].name.indexOf("Sponsor Logo") == 0) layer = doc.layers[i];
  if (!layer) return done("no Sponsor Logo layer");
  layer.locked = false; layer.visible = true;

  // logo area = the dashed placeholder box (or the previous logo, if re-run)
  var area = null, olds = [];
  for (i = 0; i < layer.pageItems.length; i++) {
    var p = layer.pageItems[i];
    if (p.name == "Logo area") area = gb(p);
    olds.push(p);
  }
  if (!area) return done("no Logo area box");
  for (i = 0; i < olds.length; i++) olds[i].remove();

  var g = layer.groupItems.createFromFile(new File(LOGO));
  g.name = NAME + " logo";
  paintWhite(g);
  var b = gb(g), w = b[2] - b[0], h = b[1] - b[3];
  var s = Math.min(MAX_W / w, MAX_H / h) * 100;
  g.resize(s, s, true, true, true, true, s, Transformation.CENTER);
  b = gb(g);
  g.translate((area[0] + area[2]) / 2 - (b[0] + b[2]) / 2, (area[1] + area[3]) / 2 - (b[1] + b[3]) / 2);
  // keep an invisible marker of the logo area so the script can be re-run for another sponsor
  var m = layer.pathItems.rectangle(area[1], area[0], area[2] - area[0], area[1] - area[3]);
  m.filled = false; m.stroked = false; m.name = "Logo area"; m.move(layer, ElementPlacement.PLACEATEND);
  layer.name = "Sponsor Logo";

  b = gb(g);
  doc.save();
  doc.artboards.setActiveArtboardIndex(0);
  var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.horizontalScale = 100; po.verticalScale = 100;
  doc.exportFile(new File(ROOT + "work/preview_0.png"), ExportType.PNG24, po);
  return done("placed " + NAME + " " + ((b[2] - b[0]) / 72).toFixed(2) + " x " + ((b[1] - b[3]) / 72).toFixed(2) + " in");
})();
