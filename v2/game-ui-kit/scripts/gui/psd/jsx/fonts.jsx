#target photoshop
// v2: the PostScript names of every font this Photoshop knows (the font chooser picks only among them).
var names = [];
for (var i = 0; i < app.fonts.length; i++) {
  var n = String(app.fonts[i].postScriptName);
  if (n.indexOf('"') < 0 && n.indexOf("\\") < 0) names.push('"' + n + '"');
}
'{"ok":true,"fonts":[' + names.join(",") + ']}';
