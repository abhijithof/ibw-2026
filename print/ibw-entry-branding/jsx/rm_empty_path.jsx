#target illustrator
// Remove the empty path a failed guide add left on the Guides layer.
(function () {
  var doc = null, i, n = 0;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  doc.activate();
  var gl = null; for (i = 0; i < doc.layers.length; i++) if (/^Guides/.test(doc.layers[i].name)) gl = doc.layers[i];
  gl.locked = false;
  for (i = gl.pathItems.length - 1; i >= 0; i--) { var p = gl.pathItems[i]; if (!p.name && !p.guides && p.pathPoints.length < 2) { p.remove(); n++; } }
  gl.locked = true; doc.save();
  return "removed " + n + ", left " + gl.pageItems.length;
})();
