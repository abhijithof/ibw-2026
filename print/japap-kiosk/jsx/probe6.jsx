var d=app.activeDocument, o=[];
var t=null; for(var i=0;i<d.textFrames.length;i++) if(d.textFrames[i].contents=="MESSENGER") t=d.textFrames[i];
var sw=d.swatches.getByName("JAPAP Gold Metal");
d.selection=null; t.selected=true; d.defaultFillColor=sw.color;
var f=t.textRange.characterAttributes.fillColor; o.push("after select: "+f.typename+" angle "+f.angle+" len "+f.length+" origin "+f.origin);
d.selection=null;
var x=new ExportOptionsPNG24(); x.artBoardClipping=true; x.horizontalScale=x.verticalScale=40;
d.exportFile(new File("C:/Users/USER/japap-kiosk/work/ai_export4.png"), ExportType.PNG24, x);
var ff=new File("C:/Users/USER/japap-kiosk/work/probe6.txt"); ff.open("w"); ff.write(o.join("\n")); ff.close();
