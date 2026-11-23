var d=app.activeDocument, o=[];
var g=d.gradients.getByName("JAPAP Gold Metal");
var t=null; for(var i=0;i<d.textFrames.length;i++) if(d.textFrames[i].contents=="MESSENGER") t=d.textFrames[i];
var gc=new GradientColor(); gc.gradient=g; t.textRange.characterAttributes.fillColor=gc;
var f=t.textRange.characterAttributes.fillColor; o.push("angle "+f.angle+" len "+f.length+" origin "+f.origin+" matrix "+[f.matrix.mValueA,f.matrix.mValueB,f.matrix.mValueC,f.matrix.mValueD]);
var x=new ExportOptionsPNG24(); x.artBoardClipping=true; x.horizontalScale=x.verticalScale=40;
d.exportFile(new File("C:/Users/USER/japap-kiosk/work/ai_export2.png"), ExportType.PNG24, x);
var ff=new File("C:/Users/USER/japap-kiosk/work/probe4.txt"); ff.open("w"); ff.write(o.join("\n")); ff.close();
