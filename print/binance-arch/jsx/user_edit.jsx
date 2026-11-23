#target illustrator
// Edits the user's own (open, saved) IBW2026_Binance_Arch_PRINT.ai in place - their layout is kept as is:
//   1 artboards renamed to the guideline table (A: TOP FASCIA ... G: RIGHT ADDITIONAL BRANDING PANEL)
//   2 IBW logo as in the mockup at both fascia ends: gem (glass.ai native mark, turned 45deg) over "IBW2026" (IBW Jost Bold, 2026 Jost Light), white
//   3 phone relinked to the 4x upscale at exactly the same bounds (their 29.9" phone was 70 ppi)
// Backup of the file before this: binance-arch/out/userv1/IBW2026_Binance_Arch_PRINT_user_2225.ai
(function () {
  var IN = 72, R = [], NAME = "IBW2026_Binance_Arch_PRINT.ai", PKG = "C:/Users/USER/Downloads/IBW2026_Binance_Arch/";
  function gb(i) { return i.geometricBounds; }
  function cx(b) { return (b[0] + b[2]) / 2; }
  function cy(b) { return (b[1] + b[3]) / 2; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
  var doc = null; for (var i = 0; i < app.documents.length; i++) if (app.documents[i].name == NAME) doc = app.documents[i];
  if (!doc) return NAME + " is not open";
  if (!doc.saved) return NAME + " has unsaved changes - not touching it";

  // ---- 1. artboard names from the guideline table ("A: TOP FASCIA" -> "A - TOP FASCIA": no colons, so exports keep the name)
  var NAMES = ["A - TOP FASCIA", "B - LEFT PILLAR, BELOW FASCIA", "C - RIGHT PILLAR, BELOW FASCIA", "D - RIGHT AND LEFT PILLAR INSIDE (SIDES)",
    "E - RIGHT AND LEFT PILLAR OUTSIDE (SIDES)", "F - LEFT PROJECTING BRANDING PANEL", "G - RIGHT ADDITIONAL BRANDING PANEL"];
  for (i = 0; i < NAMES.length && i < doc.artboards.length; i++) doc.artboards[i].name = NAMES[i];
  R.push("renamed " + Math.min(NAMES.length, doc.artboards.length) + " artboards");

  // ---- 2. IBW logo (mockup style)
  function findClip(g) { for (var i = 0; i < g.pageItems.length; i++) { var t = g.pageItems[i]; if (t.typename == "PathItem" && t.clipping) return t; } return null; }
  var glass = app.open(new File("C:/Users/USER/ibw-pillars/work/glass.ai")), tops = [], mark = null;
  for (i = 0; i < glass.layers[0].pageItems.length; i++) tops.push(glass.layers[0].pageItems[i]);
  var r1 = glass.artboards[1].artboardRect, inner = null;
  for (i = 0; i < tops.length; i++) { var inn = tops[i].pageItems[0], c0 = findClip(inn); if (c0 && Math.abs(cx(gb(c0)) - cx(r1)) < 20) inner = inn; }
  for (i = 0; i < inner.pageItems.length; i++) if (inner.pageItems[i].name == "Logo") { var lg = inner.pageItems[i]; for (var j = 0; j < lg.pageItems.length; j++) if (lg.pageItems[j].typename == "GroupItem" && lg.pageItems[j].pageItems.length == 20) mark = lg.pageItems[j]; }
  var L = doc.layers.getByName("Artwork (logos, type, image)"); L.locked = false; L.visible = true;
  var gem = mark.duplicate(L, ElementPlacement.PLACEATBEGINNING);
  glass.close(SaveOptions.DONOTSAVECHANGES); doc.activate(); doc.activeLayer = L;
  var WHITE = new CMYKColor(); WHITE.cyan = WHITE.magenta = WHITE.yellow = WHITE.black = 0;
  var tf = L.textFrames.add(); tf.contents = "IBW2026";
  var a = tf.textRange.characterAttributes; a.size = 100; a.fillColor = WHITE; a.textFont = app.textFonts.getByName("JostRoman-Light");
  for (i = 0; i < 3; i++) tf.textRange.characters[i].characterAttributes.textFont = app.textFonts.getByName("JostRoman-Bold");
  var word = tf.createOutline(); word.name = "IBW2026";
  // proportions measured off the mockup, relative to the text width W
  var W = 24, wb = gb(word), s = W * IN / (wb[2] - wb[0]) * 100; word.resize(s, s, true, true, true, true, s, Transformation.CENTER);
  gem.rotate(-45); var gbb = gb(gem), gs = 0.46 * W * IN / (gbb[2] - gbb[0]) * 100; gem.resize(gs, gs, true, true, true, true, gs, Transformation.CENTER);
  wb = gb(word); gbb = gb(gem);
  gem.translate(cx(wb) - cx(gbb), (wb[1] + 0.084 * W * IN) - gbb[3]);
  var logo = L.groupItems.add(); logo.name = "IBW 2026 logo (as mockup)";
  gem.move(logo, ElementPlacement.PLACEATEND); word.move(logo, ElementPlacement.PLACEATEND);
  // centre on each fascia end (over the pillars: x 15 and 165 of the 180" trim), level with the Binance lockup (y 15)
  var A = doc.artboards[0].artboardRect, BL = 3;
  function at(item, x, y) { var b = gb(item); item.translate(A[0] + (BL + x) * IN - cx(b), A[1] - (BL + y) * IN - cy(b)); }
  var right = logo.duplicate(L, ElementPlacement.PLACEATBEGINNING);
  at(logo, 15, 15); at(right, 165, 15);
  var lb = gb(logo); R.push("IBW logo " + ((lb[2] - lb[0]) / IN).toFixed(1) + " x " + ((lb[1] - lb[3]) / IN).toFixed(1) + " in at both fascia ends");

  // ---- 3. phone: same bounds, 4x file
  for (i = 0; i < doc.placedItems.length; i++) {
    var p = doc.placedItems[i]; if (decodeURI(p.file.name) != "Binance_App_Phone.png") continue;
    var b0 = gb(p); p.file = new File(PKG + "Links/Binance_App_Phone_4x.png"); var b1 = gb(p);
    var k = (b0[2] - b0[0]) / (b1[2] - b1[0]) * 100; p.resize(k, k, true, true, true, true, k, Transformation.TOPLEFT); b1 = gb(p);
    p.translate(b0[0] - b1[0], b0[1] - b1[1]); b1 = gb(p);
    R.push("phone relinked 4x, bounds delta " + Math.max(Math.abs(b0[0] - b1[0]), Math.abs(b0[1] - b1[1]), Math.abs(b0[2] - b1[2]), Math.abs(b0[3] - b1[3])).toFixed(3) + "pt, " + Math.round(4160 / ((b1[2] - b1[0]) / IN)) + " ppi");
  }
  doc.save(); R.push("saved (still open)");
  return R.join("\n");
})();
