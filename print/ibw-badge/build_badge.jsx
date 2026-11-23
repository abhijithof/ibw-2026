// IBW 2026 badge — 4 x 6 in, front + back, placeholder template.
// Run: Illustrator COM -> DoJavaScriptFile(this file). Writes IBW26_Badge_4x6in.ai + PNG previews.
#target illustrator

var OUT_DIR = "C:/Users/USER/ibw-badge/";
var W = 288, H = 432;          // 4 x 6 in at 72 pt/in
var BLEED = 9;                 // 0.125 in
var SAFE = 9;                  // 0.125 in inside trim

var abL = 0, abT = 0;          // active artboard origin (document coords)
function X(x) { return abL + x; }
function Y(y) { return abT - y; }  // y measured downward from artboard top

function cmyk(c, m, y, k) { var col = new CMYKColor(); col.cyan = c; col.magenta = m; col.yellow = y; col.black = k; return col; }
var C = {
  richBlack: cmyk(60, 40, 40, 100),
  white:     cmyk(0, 0, 0, 0),
  navy:      cmyk(95, 85, 30, 35),
  gray:      cmyk(0, 0, 0, 60),
  magenta:   cmyk(0, 95, 0, 0),
  pink:      cmyk(0, 22, 0, 0),
  violet:    cmyk(65, 80, 0, 0),
  yellow:    cmyk(0, 12, 95, 0),
  cyan:      cmyk(60, 0, 10, 0),
  link:      cmyk(70, 15, 0, 0),
  cream:     cmyk(0, 3, 10, 0),
  darkPanel: cmyk(80, 75, 40, 70),
  divider:   cmyk(0, 0, 0, 55),
  phLightFill: cmyk(0, 0, 0, 8),  phLightLine: cmyk(0, 0, 0, 45),  phLightText: cmyk(0, 0, 0, 60),
  phDarkFill:  cmyk(0, 0, 0, 82), phDarkLine:  cmyk(0, 0, 0, 40),  phDarkText:  cmyk(0, 0, 0, 25)
};

function font(name) {
  try { return app.textFonts.getByName(name); } catch (e) { return app.textFonts.getByName("ArialMT"); }
}
var F = { reg: font("Poppins-Regular"), med: font("Poppins-Medium"), semi: font("Poppins-SemiBold"), bold: font("Poppins-Bold"), xbold: font("Poppins-ExtraBold") };

// ---------- primitives ----------
function rect(parent, x, y, w, h, fill, stroke, sw, r) {
  var p = r ? parent.pathItems.roundedRectangle(Y(y), X(x), w, h, r, r) : parent.pathItems.rectangle(Y(y), X(x), w, h);
  if (fill) { p.filled = true; p.fillColor = fill; } else { p.filled = false; }
  if (stroke) { p.stroked = true; p.strokeColor = stroke; p.strokeWidth = sw || 1; } else { p.stroked = false; }
  return p;
}
function circle(parent, x, y, d, fill) { var p = parent.pathItems.ellipse(Y(y), X(x), d, d); p.filled = true; p.fillColor = fill; p.stroked = false; return p; }
function line(parent, x1, y1, x2, y2, color, sw) {
  var p = parent.pathItems.add(); p.setEntirePath([[X(x1), Y(y1)], [X(x2), Y(y2)]]);
  p.filled = false; p.stroked = true; p.strokeColor = color; p.strokeWidth = sw || 0.5; return p;
}
function style(range, o) {
  var a = range.characterAttributes;
  if (o.font) a.textFont = o.font;
  if (o.size) a.size = o.size;
  if (o.color) a.fillColor = o.color;
  if (o.leading) { a.autoLeading = false; a.leading = o.leading; }
  if (o.tracking !== undefined) a.tracking = o.tracking;
}
// Point text. align "center" treats x as the centre; cy (if given) centres vertically on that y.
function txt(parent, str, x, y, o) {
  var tf = parent.textFrames.add();
  tf.contents = str;
  style(tf.textRange, o);
  var center = o.align == "center";
  for (var i = 0; i < tf.paragraphs.length; i++) tf.paragraphs[i].paragraphAttributes.justification = center ? Justification.CENTER : Justification.LEFT;
  tf.left = center ? X(x) - tf.width / 2 : X(x);
  tf.top = (o.cy !== undefined) ? Y(o.cy) + tf.height / 2 : Y(y);
  if (o.name) tf.name = o.name;
  return tf;
}
function area(parent, str, x, y, w, h, o) {
  var tf = parent.textFrames.areaText(rect(parent, x, y, w, h));
  tf.contents = str;
  style(tf.textRange, o);
  if (o.name) tf.name = o.name;
  return tf;
}
// Restyle every occurrence of `sub` inside a text frame.
function emph(tf, sub, o) {
  var s = tf.contents, i = s.indexOf(sub);
  while (i >= 0) {
    for (var k = 0; k < sub.length; k++) style(tf.characters[i + k], o);
    i = s.indexOf(sub, i + sub.length);
  }
}
// Placeholder box: dashed frame, cross, label + size in inches.
function ph(parent, x, y, w, h, label, dark, r) {
  var g = parent.groupItems.add(); g.name = "[PH] " + label;
  var fill = dark ? C.phDarkFill : C.phLightFill, ln = dark ? C.phDarkLine : C.phLightLine, tc = dark ? C.phDarkText : C.phLightText;
  var box = rect(g, x, y, w, h, fill, ln, 0.5, r); box.strokeDashes = [2, 1.5]; box.name = "frame";
  if (w >= 30 && h >= 24) {
    line(g, x, y, x + w, y + h, ln, 0.3).opacity = 60;
    line(g, x + w, y, x, y + h, ln, 0.3).opacity = 60;
  }
  if (w >= 14 && h >= 8) {
    var big = w >= 40 && h >= 20;
    var sz = big ? Math.max(4.5, Math.min(7, Math.min(w, h) / 7)) : 3.2;
    var label2 = big ? label + "\r" + (w / 72).toFixed(2) + " \u00D7 " + (h / 72).toFixed(2) + " in" : label;
    var t = txt(g, label2, x + w / 2, 0, { font: F.semi, size: sz, color: tc, align: "center", cy: y + h / 2, leading: sz * 1.25 });
    if (big) style(t.paragraphs[1], { font: F.reg, size: sz * 0.8 });
    t.top = Y(y + h / 2) + t.height / 2;
    var b = t.geometricBounds; // [l, t, r, b]
    var back = g.pathItems.rectangle(b[1] + 1.5, b[0] - 2.5, (b[2] - b[0]) + 5, (b[1] - b[3]) + 3);
    back.filled = true; back.fillColor = fill; back.stroked = false;
    t.zOrder(ZOrderMethod.BRINGTOFRONT);
  }
  return g;
}

// ---------- document ----------
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
var pre = new DocumentPreset();
pre.title = "IBW26_Badge_4x6in";
pre.width = W; pre.height = H;
pre.colorMode = DocumentColorSpace.CMYK;
pre.units = RulerUnits.Inches;
pre.numArtboards = 2;
pre.artboardLayout = DocumentArtboardLayout.Row;
pre.artboardSpacing = 72;
pre.documentBleedLink = true;
pre.documentBleedTopOffset = pre.documentBleedBottomOffset = pre.documentBleedLeftOffset = pre.documentBleedRightOffset = BLEED;
pre.rasterResolution = DocumentRasterResolution.HighResolution;
var doc = app.documents.addDocument("Print", pre);
doc.artboards[0].name = "FRONT";
doc.artboards[1].name = "BACK";

var LBg = doc.layers[0]; LBg.name = "Background (bleeds)";
var LPanels = doc.layers.add(); LPanels.name = "Panels";
var LPh = doc.layers.add(); LPh.name = "Placeholders (swap for art)";
var LTxt = doc.layers.add(); LTxt.name = "Text (live, editable)";
var LDie = doc.layers.add(); LDie.name = "Die Line (cut, non-printing)";
var LGuide = doc.layers.add(); LGuide.name = "Guides (non-printing)";

var dieSpot = doc.spots.add(); dieSpot.name = "DieCut"; dieSpot.colorType = ColorModel.SPOT; dieSpot.color = cmyk(0, 100, 0, 0);
var DIE = new SpotColor(); DIE.spot = dieSpot; DIE.tint = 100;

function useArtboard(i) { var r = doc.artboards[i].artboardRect; abL = r[0]; abT = r[1]; }

function background(side) {
  rect(LBg, -BLEED, -BLEED, W + 2 * BLEED, H + 2 * BLEED, C.richBlack).name = side + " bg (rich black, to bleed)";
}
function dieAndGuides(side) {
  var g = LDie.groupItems.add(); g.name = side + " die line";
  var outer = rect(g, 0, 0, W, H, null, DIE, 0.5, 9); outer.name = "trim, 0.125in corner radius";
  var slot = rect(g, 117, 14, 54, 11, null, DIE, 0.5, 5.5); slot.name = "lanyard slot 0.75 x 0.15 in";
  outer.strokeOverprint = slot.strokeOverprint = true;
  var safe = rect(LGuide, SAFE, SAFE, W - 2 * SAFE, H - 2 * SAFE, null, cmyk(100, 0, 0, 0), 0.5); safe.guides = true; safe.name = side + " safe area";
}
function header(parent, phParent) {
  ph(phParent, 14, 38, 48, 48, "EVENT LOGO", true);
  var t = txt(parent, "INDIA\rBLOCKCHAIN\rWEEK 2026", 68, 36, { font: F.bold, size: 15, leading: 14.5, color: C.white, name: "event title" });
  emph(t, "2026", { font: F.reg });
  txt(parent, "NOV 1 - 2  |  FAIRMONT, MUMBAI", 68, 89, { font: F.semi, size: 6.6, color: C.white, tracking: 20, name: "event date / venue" });
}

// ================= FRONT =================
useArtboard(0);
background("FRONT");
dieAndGuides("FRONT");
var fp = LPanels.groupItems.add(); fp.name = "FRONT panels";
var fph = LPh.groupItems.add(); fph.name = "FRONT placeholders";
var ft = LTxt.groupItems.add(); ft.name = "FRONT text";

header(ft, fph);
ph(fph, 178, 30, 119, 98, "LANDMARK ARTWORK", true);

// attendee card
rect(fp, 12, 136, 264, 148, C.white, C.magenta, 1.5, 8).name = "attendee card";
ph(fph, 22, 146, 84, 84, "ATTENDEE PHOTO", false, 4);
txt(ft, "Aarav Mehta", 116, 148, { font: F.bold, size: 15, color: C.navy, name: "attendee name (max ~150pt wide)" });
txt(ft, "Senior Product Manager", 116, 170, { font: F.reg, size: 8.5, color: C.gray, name: "attendee designation" });
txt(ft, "Acme Labs", 116, 184, { font: F.med, size: 9, color: C.navy, name: "attendee company" });
line(fp, 116, 204, 266, 204, C.divider, 0.5);

// tier chip
rect(fp, 22, 238, 120, 36, C.pink, null, 0, 5).name = "tier chip";
rect(fp, 22, 238, 36, 36, C.magenta, null, 0, 5).name = "tier icon tile";
ph(fph, 30, 246, 20, 20, "ICON", false);
txt(ft, "VIP", 100, 0, { font: F.bold, size: 20, color: C.navy, align: "center", cy: 257, name: "tier (VIP / DELEGATE / SPEAKER...)" });

// ticket
line(fp, 152, 214, 152, 274, C.divider, 0.5);
txt(ft, "TICKET CODE", 160, 213, { font: F.med, size: 6, color: C.gray, tracking: 40 });
txt(ft, "IBW26V00001", 160, 222, { font: F.bold, size: 11, color: C.navy, name: "ticket code" });
ph(fph, 160, 242, 106, 32, "BARCODE", false);

// sponsor promo
rect(fp, 12, 292, 264, 104, C.cream, C.violet, 1.5, 8).name = "sponsor promo card";
ph(fph, 22, 301, 104, 26, "SPONSOR LOGO", false);
rect(fp, 22, 333, 150, 19, C.yellow, null, 0, 4).name = "promo headline chip";
ph(fph, 26, 336, 13, 13, "ICON", false);
txt(ft, "PEEL. REVEAL. WIN!", 44, 0, { font: F.xbold, size: 9.5, color: C.navy, cy: 342.5, name: "promo headline" });
var body = area(ft, "Peel the sticker, unlock your secret code & visit the CoinDCX Booth for a chance to win an iPhone, iPad & more exciting surprises!", 22, 357, 168, 34, { font: F.reg, size: 6.4, leading: 8.4, color: C.navy, name: "promo body" });
emph(body, "CoinDCX Booth", { font: F.bold });
emph(body, "iPhone, iPad & more exciting surprises!", { font: F.bold });
ph(fph, 196, 300, 72, 88, "PRIZE IMAGE", false, 4);

ph(fph, -BLEED, 402, W + 2 * BLEED, 39, "BOTTOM DECOR STRIP (to bleed)", true);

// ================= BACK =================
useArtboard(1);
background("BACK");
dieAndGuides("BACK");
var bp = LPanels.groupItems.add(); bp.name = "BACK panels";
var bph = LPh.groupItems.add(); bph.name = "BACK placeholders";
var bt = LTxt.groupItems.add(); bt.name = "BACK text";

header(bt, bph);
ph(bph, 196, 30, 101, 72, "CORNER DECOR", true);

// wifi
rect(bp, 12, 120, 166, 108, C.darkPanel, C.violet, 1.2, 8).name = "wifi card";
ph(bph, 22, 130, 22, 18, "WIFI", true);
txt(bt, "To avail WiFi", 50, 0, { font: F.bold, size: 11.5, color: C.white, cy: 139 });
circle(bp, 22, 158, 15, C.magenta);
txt(bt, "1", 29.5, 0, { font: F.bold, size: 7.5, color: C.white, align: "center", cy: 165.5 });
var s1 = txt(bt, "Login to WiFi- Fairmont", 44, 0, { font: F.reg, size: 7.5, color: C.white, cy: 165.5, name: "wifi step 1" });
emph(s1, "Fairmont", { font: F.bold });
circle(bp, 22, 184, 15, C.violet);
txt(bt, "2", 29.5, 0, { font: F.bold, size: 7.5, color: C.white, align: "center", cy: 191.5 });
var s2 = area(bt, "Setup account on\rhttps://all.accor.com/\rand use wifi", 44, 183, 128, 40, { font: F.reg, size: 7.5, leading: 10, color: C.white, name: "wifi step 2" });
emph(s2, "https://all.accor.com/", { font: F.bold, color: C.link });

// QR
rect(bp, 184, 120, 92, 108, C.white, C.cyan, 1.2, 8).name = "QR card";
ph(bph, 197, 128, 66, 66, "QR CODE", false);
txt(bt, "LET'S CONNECT", 230, 199, { font: F.bold, size: 7.5, color: C.navy, align: "center" });
txt(bt, "Scan to connect on\rIBW Networking Platform", 230, 210, { font: F.reg, size: 5.2, leading: 6.4, color: C.gray, align: "center" });

// stats
var stats = [["5,000+", "ATTENDEES"], ["100+", "SPEAKERS"], ["35+", "SPONSORS"], ["INDIA'S WEB3", "CONVERGENCE STAGE"]];
for (var i = 0; i < stats.length; i++) {
  var cx = 45 + 66 * i, isLong = stats[i][0].length > 8;
  ph(bph, cx - 9, 240, 18, 16, "ICON", true);
  txt(bt, stats[i][0], cx, 259, { font: F.bold, size: isLong ? 6.4 : 8.5, color: C.white, align: "center" });
  txt(bt, stats[i][1], cx, isLong ? 268 : 270, { font: F.med, size: isLong ? 5 : 5.8, color: C.white, align: "center" });
  if (i > 0) line(bp, 12 + 66 * i, 244, 12 + 66 * i, 282, C.divider, 0.5);
}

// url pill
rect(bp, 54, 292, 180, 20, null, C.yellow, 1, 10).name = "url pill";
ph(bph, 62, 296, 12, 12, "", true, 6);
txt(bt, "www.indiablockchainweek.com", 152, 0, { font: F.med, size: 7.5, color: C.white, align: "center", cy: 302 });

ph(bph, -BLEED, 318, W + 2 * BLEED, 78, "SKYLINE ARTWORK (to bleed)", true);
txt(bt, "Powered by", 144, 399, { font: F.reg, size: 5.5, color: C.white, align: "center" });
ph(bph, 104, 408, 80, 15, "SPONSOR LOGO", true);

// spec note under artboards (non-printing layer)
useArtboard(0);
txt(LGuide, "IBW 2026 BADGE  \u2022  Trim 4 \u00D7 6 in  \u2022  Bleed 0.125 in  \u2022  Safe area 0.125 in (cyan guide)  \u2022  CMYK  \u2022  Corner radius 0.125 in  \u2022  Lanyard slot 0.75 \u00D7 0.15 in on DieCut spot layer\rReplace any [PH] group in \u2018Placeholders\u2019 with final art; all text is live Poppins.", 0, H + 30, { font: F.reg, size: 7, leading: 10, color: cmyk(0, 0, 0, 70) });
LGuide.printable = false;
LDie.printable = false;

// ---------- save + previews ----------
var so = new IllustratorSaveOptions(); so.pdfCompatible = true; so.embedICCProfile = false; so.compressed = true;
doc.saveAs(new File(OUT_DIR + "IBW26_Badge_4x6in.ai"), so);

var po = new ExportOptionsPNG24(); po.artBoardClipping = true; po.antiAliasing = true; po.transparency = false; po.horizontalScale = po.verticalScale = 300;
var names = ["front", "back"];
for (var a = 0; a < 2; a++) {
  doc.artboards.setActiveArtboardIndex(a);
  doc.exportFile(new File(OUT_DIR + "preview_" + names[a] + ".png"), ExportType.PNG24, po);
}
doc.close(SaveOptions.DONOTSAVECHANGES);
"ok";
