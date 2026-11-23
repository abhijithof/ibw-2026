#target illustrator
(function () {
  var doc = null, i, out = [];
  for (i = 0; i < app.documents.length; i++) if (/Downloads\/IBW2026_Entry_Branding\.ai$/i.test(decodeURI(app.documents[i].fullName.toString()))) doc = app.documents[i];
  var IN = 72, AB = doc.artboards[0].artboardRect, gl = null;
  for (i = 0; i < doc.layers.length; i++) if (/^Guides/.test(doc.layers[i].name)) gl = doc.layers[i];
  out.push("locked=" + gl.locked + " items=" + gl.pageItems.length + " saved=" + doc.saved);
  for (i = 0; i < gl.pageItems.length; i++) { var p = gl.pageItems[i], b = p.geometricBounds;
    out.push(p.typename + " '" + p.name + "' guides=" + p.guides + " top " + ((AB[1] - b[1]) / IN).toFixed(2) + " bottom " + ((AB[1] - b[3]) / IN).toFixed(2) + " w " + ((b[2] - b[0]) / IN).toFixed(1)); }
  return out.join(" || ");
})();
