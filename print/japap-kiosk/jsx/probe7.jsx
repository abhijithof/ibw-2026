var d=app.activeDocument, o=[];
var t=null; for(var i=0;i<d.textFrames.length;i++) if(d.textFrames[i].contents=="MESSENGER") t=d.textFrames[i];
function c(a,b,cc,k){var x=new CMYKColor();x.cyan=a;x.magenta=b;x.yellow=cc;x.black=k;return x;}
var g=d.gradients.add(); g.name="probe cmyk"; g.type=GradientType.LINEAR;
g.gradientStops[0].color=c(25,58,100,22); g.gradientStops[1].color=c(2,14,62,0);
var gc=new GradientColor(); gc.gradient=g;
t.textRange.characterAttributes.fillColor=gc; app.redraw();
var f=t.textRange.characterAttributes.fillColor; o.push(f.typename+" len "+f.length);
var x=new ExportOptionsPNG24(); x.artBoardClipping=true; x.horizontalScale=x.verticalScale=40;
d.exportFile(new File("C:/Users/USER/japap-kiosk/work/ai_export5.png"), ExportType.PNG24, x);
var ff=new File("C:/Users/USER/japap-kiosk/work/probe7.txt"); ff.open("w"); ff.write(o.join("\n")); ff.close();
