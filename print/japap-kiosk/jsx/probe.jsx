#target illustrator
var o=[];
try{ for(var i=0;i<app.documents.length;i++){var d=app.documents[i]; o.push("DOC "+d.name+" saved="+d.saved);} }catch(e){o.push("err "+e)}
for(var i=0;i<app.textFonts.length;i++){var f=app.textFonts[i]; if(/Bahnschrift|Segoe UI|Montserrat|Poppins|Oswald|Anton|Bebas/i.test(f.name)) o.push(f.name+" | "+f.family+" | "+f.style);}
var fl=new File("C:/Users/USER/japap-kiosk/work/probe.txt"); fl.encoding="UTF-8"; fl.open("w"); fl.write(o.join("\n")); fl.close();
