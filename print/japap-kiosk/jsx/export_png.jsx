var d=app.activeDocument; var o=new ExportOptionsPNG24(); o.artBoardClipping=true; o.horizontalScale=o.verticalScale=40; o.antiAliasing=true;
d.exportFile(new File("C:/Users/USER/japap-kiosk/work/ai_export.png"), ExportType.PNG24, o);
