#target illustrator
// Finish the 1.5 ft re-space: swap the 2 ft guide for a 1.5 ft one, then save (the moves already ran).
(function () {
  var doc = null, i;
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  if (!doc) return "wall not open";
  var IN = 72, AB = doc.artboards[0].artboardRect, gl = null, msg = [];
  for (i = 0; i < doc.layers.length; i++) if (/^Guides/.test(doc.layers[i].name)) gl = doc.layers[i];
  doc.activate(); gl.locked = false; gl.visible = true; doc.activeLayer = gl;
  msg.push("guide paths before: " + gl.pathItems.length);
  for (i = gl.pathItems.length - 1; i >= 0; i--) { var p = gl.pathItems[i];
    if (/ft clear line$/.test(p.name)) { try { p.locked = false; p.remove(); msg.push("removed " + p.name); } catch (e) { try { p.guides = false; p.hidden = true; msg.push("hid old guide"); } catch (e2) { msg.push("could not remove old guide: " + e); } } }
  }
  var ln = gl.pathItems.add(); ln.setEntirePath([[AB[0], AB[3] + 18 * IN], [AB[2], AB[3] + 18 * IN]]); ln.guides = true; ln.name = "1.5 ft clear line";
  gl.locked = true;   // it was locked before the failed run left it open
  doc.save();
  return "ok " + msg.join("; ");
})();

