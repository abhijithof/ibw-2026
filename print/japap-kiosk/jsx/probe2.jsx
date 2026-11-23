var a=app.tracingPresetsList, s=[]; for(var i=0;i<a.length;i++) s.push(a[i]);
var seg=[]; for(var i=0;i<app.textFonts.length;i++){var f=app.textFonts[i]; if(/^Segoe/i.test(f.family)) seg.push(f.name);}
var fl=new File("C:/Users/USER/japap-kiosk/work/probe2.txt"); fl.open("w"); fl.write(s.join("|")+"\n"+seg.join("|")); fl.close();
