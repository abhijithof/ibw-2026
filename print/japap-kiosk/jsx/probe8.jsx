var o=[];
for(var i=0;i<app.documents.length;i++){var d=app.documents[i]; if(d.name!="Untitled-1") continue;
 var r=d.artboards[0].artboardRect; o.push("ab in "+((r[2]-r[0])/72)+" x "+((r[1]-r[3])/72)+" items "+d.pageItems.length+" text "+d.textFrames.length);
 for(var j=0;j<d.layers.length;j++) o.push("layer "+d.layers[j].name+" items "+d.layers[j].pageItems.length);
 for(var k=0;k<Math.min(8,d.textFrames.length);k++) o.push("tf "+d.textFrames[k].contents.substr(0,30));}
var f=new File("C:/Users/USER/japap-kiosk/work/probe8.txt"); f.open("w"); f.write(o.join("\n")); f.close();
