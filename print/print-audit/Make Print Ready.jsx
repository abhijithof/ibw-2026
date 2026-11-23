// Make Print Ready — run on the open artwork (File > Scripts > Make Print Ready, or File > Scripts > Other Script / Ctrl+F12).
// Your file is never changed. It saves a copy next to it as "<name>_PRINT.ai", then on that copy:
//   1 unlocks everything  2 relinks missing images found beside the file (or in a Links folder) and EMBEDS every image
//   3 removes empty text frames  4 converts all text to outlines ("curves")  5 saves and flags low-res images (< 100 ppi)
#target illustrator
(function () {
  if (!app.documents.length) { alert("Open the artwork first."); return; }
  var src = app.activeDocument;
  if (!src.saved || !src.fullName.exists) {
    if (!confirm("Save \"" + src.name + "\" first? (Needed so the print copy has your latest changes.)")) return;
    try { src.save(); } catch (e) { alert("Couldn't save: " + e); return; }
  }
  var srcFile = new File(src.fullName), folder = srcFile.parent;
  var base = decodeURI(srcFile.name).replace(/\.ai$/i, "").replace(/_PRINT$/i, "");
  var dst = new File(folder + "/" + base + "_PRINT.ai");
  if (dst.exists && !confirm(decodeURI(dst.name) + " already exists. Replace it?")) return;
  for (var d = 0; d < app.documents.length; d++) if (app.documents[d].fullName.fsName == dst.fsName) { alert("Close " + decodeURI(dst.name) + " first, then run again."); return; }
  if (!srcFile.copy(dst)) { alert("Couldn't copy to " + dst.fsName); return; }

  var oldLevel = app.userInteractionLevel;
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  var R = [], doc = app.open(dst); doc.activate();

  function unlockLayers(ls) { for (var i = 0; i < ls.length; i++) { ls[i].locked = false; unlockLayers(ls[i].layers); } }
  unlockLayers(doc.layers);
  for (var i = 0; i < doc.pageItems.length; i++) { try { if (doc.pageItems[i].locked) doc.pageItems[i].locked = false; } catch (e) {} }

  // ---- links: relink broken ones by file name (same folder, Links/, ../Links/), then embed everything
  function findByName(nm) {
    var dirs = [folder, new Folder(folder + "/Links"), new Folder(folder.parent + "/Links")];
    for (var k = 0; k < dirs.length; k++) { var f = new File(dirs[k] + "/" + nm); if (f.exists) return f; }
    return null;
  }
  var emb = 0, fail = [], guard = 0, idx = 0;
  while (idx < doc.placedItems.length && guard++ < 1000) {
    var p = doc.placedItems[idx], f = null, nm = "?";
    try { f = p.file; nm = decodeURI(f.name); } catch (e) {}
    try {
      if (!f || !f.exists) { var hit = findByName(nm); if (hit) { p.file = hit; R.push("relinked " + nm); } }
      p.embed(); emb++;
    } catch (e) { fail.push(nm); idx++; }
  }

  // ---- empty text frames (stray clicks with the type tool)
  var empty = 0;
  for (i = doc.textFrames.length - 1; i >= 0; i--) if (doc.textFrames[i].contents.replace(/\s/g, "") == "") { doc.textFrames[i].remove(); empty++; }

  // ---- text -> outlines
  var tfs = [], ok = 0;
  for (i = 0; i < doc.textFrames.length; i++) tfs.push(doc.textFrames[i]);
  for (i = tfs.length - 1; i >= 0; i--) { try { tfs[i].createOutline(); ok++; } catch (e) {} }

  // ---- resolution check: effective ppi = 72 / scale of the image's matrix
  var low = [];
  for (i = 0; i < doc.rasterItems.length; i++) {
    try {
      var r = doc.rasterItems[i], m = r.matrix, s = Math.sqrt(m.mValueA * m.mValueA + m.mValueB * m.mValueB), ppi = Math.round(72 / s);
      if (ppi < 100) { var b = r.geometricBounds; low.push((r.name || "image " + (i + 1)) + ": ~" + ppi + " ppi at " + ((b[2] - b[0]) / 72).toFixed(1) + "x" + ((b[1] - b[3]) / 72).toFixed(1) + " in"); }
    } catch (e) {}
  }

  doc.save();
  app.userInteractionLevel = oldLevel;

  var msg = "Saved " + decodeURI(dst.name) + "\n\n" +
    "Images embedded: " + emb + "\n" +
    "Text outlined: " + ok + (doc.textFrames.length ? "   (" + doc.textFrames.length + " couldn't be outlined - check hidden layers)" : "") + "\n" +
    (empty ? "Empty text removed: " + empty + "\n" : "") +
    (R.length ? "\n" + R.join("\n") + "\n" : "");
  if (fail.length) msg += "\nMISSING images (not embedded) - relink them in Window > Links, then run again:\n  " + fail.join("\n  ") + "\n";
  if (low.length) msg += "\nLow-res images (may print soft/pixelated):\n  " + low.slice(0, 12).join("\n  ") + (low.length > 12 ? "\n  ...and " + (low.length - 12) + " more" : "") + "\n";
  if (!fail.length && !low.length) msg += "\nAll good - this file is ready to send.";
  alert(msg);
})();
