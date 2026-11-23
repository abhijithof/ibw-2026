var d=app.activeDocument, o=[d.name];
for(var i=0;i<d.textFrames.length;i++){var t=d.textFrames[i]; o.push(t.contents.substr(0,20)+" | "+t.textRange.characterAttributes.fillColor.typename);}
var f=new File("C:/Users/USER/japap-kiosk/work/probe3.txt"); f.open("w"); f.write(o.join("\n")); f.close();
