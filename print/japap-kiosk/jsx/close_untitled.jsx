// close ONLY the aborted build doc: name Untitled-1 AND carrying this build's layer names
for (var i = app.documents.length - 1; i >= 0; i--) { var d = app.documents[i];
  if (d.name == "Untitled-1") { var ok = false; for (var j = 0; j < d.layers.length; j++) if (d.layers[j].name == "Mascot image (LINKED)") ok = true; if (ok) d.close(SaveOptions.DONOTSAVECHANGES); } }
