#target illustrator
(function () { for (var i = app.documents.length - 1; i >= 0; i--) if (app.documents[i].name == "Untitled-1" && !app.documents[i].saved && app.documents[i].pageItems.length == 0) { app.documents[i].close(SaveOptions.DONOTSAVECHANGES); return "closed my empty Untitled-1"; } return "not found / not empty - left alone"; })();
