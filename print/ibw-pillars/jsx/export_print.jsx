#target illustrator
// Press PDFs per printable piece: outlined fonts, 0.5" bleed, trim marks, CutContour spot on diagonal overlays.
(function () {
  var AI = "C:/Users/USER/Downloads/IBW2026_Entry_Pillars.ai";
  var OUTDIR = "C:/Users/USER/Downloads/IBW2026_Entry_Pillars_PRINT/";
  var LOG = [];
  function done(s) { LOG.push(s); var f = new File("C:/Users/USER/ibw-pillars/work/print_log.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(LOG.join("\n")); f.close(); return s; }
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var doc = app.open(new File(AI));
  if (!doc.saved) return done("ABORT: document has unsaved edits");

  function layer(prefix) { for (var i = 0; i < doc.layers.length; i++) if (doc.layers[i].name.indexOf(prefix) == 0) return doc.layers[i]; return null; }
  var Lcore = layer("Core Panels"), LcoreArt = layer("Core Artwork"), Lov = layer("Overlays"), LovArt = layer("Overlay Artwork"), Lcut = layer("Cut Lines"), Llab = layer("Labels");

  // CutContour spot for the diagonal cut paths (kept in the master too)
  var spot;
  try { spot = doc.spots.getByName("CutContour"); } catch (e) {
    spot = doc.spots.add(); spot.name = "CutContour"; spot.colorType = ColorModel.SPOT;
    var m = new CMYKColor(); m.cyan = 0; m.magenta = 100; m.yellow = 0; m.black = 0; spot.color = m;
  }
  var sc = new SpotColor(); sc.spot = spot; sc.tint = 100;
  Lcut.locked = false;
  for (var i = 0; i < Lcut.pathItems.length; i++) { var p = Lcut.pathItems[i]; p.strokeColor = sc; p.strokeOverprint = true; p.strokeWidth = 0.5; }
  doc.save();

  // outline all type for print (master stays live: we close without saving afterwards)
  var tfs = []; for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
  for (i = tfs.length - 1; i >= 0; i--) { var lyr = tfs[i].layer; var wasLocked = lyr.locked; lyr.locked = false; tfs[i].createOutline(); lyr.locked = wasLocked; }

  var outFolder = new Folder(OUTDIR); if (!outFolder.exists) outFolder.create();
  Llab.visible = false;
  var n = 0;
  for (var a = 1; a < doc.artboards.length; a++) {
    var name = doc.artboards[a].name;               // e.g. "A top overlay 3' x 4' (x2)"
    var isCore = /main|central/i.test(name), isDiag = /overlay/i.test(name);
    Lcore.visible = isCore; LcoreArt.visible = isCore;
    Lov.visible = !isCore; LovArt.visible = !isCore; Lcut.visible = isDiag;
    var view = name.charAt(0);
    var piece = name.replace(/^[A-D]\s+/, "").replace(/\s*\(x2\)/, "").replace(/'/g, "ft").replace(/"/g, "in").replace(/\s+x\s+/g, "x").replace(/\s+/g, "_");
    var fname = OUTDIR + "IBW2026_EntryPillar_View" + view + "_" + piece + "_x2.pdf";
    var o = new PDFSaveOptions();
    try { o.pDFPreset = "[PDF/X-4:2008]"; } catch (e) { o.compatibility = PDFCompatibility.ACROBAT7; }
    o.artboardRange = String(a + 1);
    o.preserveEditability = false; o.generateThumbnails = true; o.viewAfterSaving = false;
    o.trimMarks = true; o.trimMarkWeight = PDFTrimMarkWeight.TRIMMARKWEIGHT025;
    o.bleedLink = false; o.bleedOffsetRect = [36, 36, 36, 36];
    doc.saveAs(new File(fname), o);
    LOG.push(fname); n++;
  }
  doc.close(SaveOptions.DONOTSAVECHANGES);
  app.open(new File(AI));                            // give the live master back
  return done("exported " + n);
})();
