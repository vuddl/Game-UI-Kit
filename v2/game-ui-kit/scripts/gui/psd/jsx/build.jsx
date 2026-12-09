#target photoshop
// v2: ported from the v1 skill (uikit.py PSD_JSX). Changes: no ArialMT fallback (FONT_NOT_INSTALLED),
// text stroke colour from the ops, Smart Object clip (SX-120) and polygon layer mask (`front`).
var PLAN = __PLAN__;
function s(n) { return stringIDToTypeID(n); }
function rgb(c) { var d = new ActionDescriptor(); d.putDouble(s("red"), c[0]); d.putDouble(s("green"), c[1]); d.putDouble(s("blue"), c[2]); return d; }
var missingFonts = {}, placed = {}, doc, kinds = {shape: 0, text: 0, smart: 0, group: 0, live: 0, effects: 0, effects_failed: 0};
function hasFont(n) { try { app.fonts.getByName(n); return true; } catch (e) { return false; } }
function solidLayer(color) {
  var make = new ActionDescriptor(), ref = new ActionReference();
  ref.putClass(s("contentLayer")); make.putReference(s("null"), ref);
  var content = new ActionDescriptor(), fill = new ActionDescriptor();
  fill.putObject(s("color"), s("RGBColor"), rgb(color));
  content.putObject(s("type"), s("solidColorLayer"), fill);
  make.putObject(s("using"), s("contentLayer"), content);
  executeAction(s("make"), make, DialogModes.NO);
}
function drawPath(op, parent) {
  var infos = [];
  for (var i = 0; i < op.subpaths.length; i++) {
    var points = [], loop = op.subpaths[i];
    for (var j = 0; j < loop.length; j++) {
      var p = new PathPointInfo(); p.kind = PointKind.CORNERPOINT;
      p.anchor = loop[j]; p.leftDirection = loop[j]; p.rightDirection = loop[j];
      points.push(p);
    }
    var sub = new SubPathInfo(); sub.closed = true; sub.operation = ShapeOperation.SHAPEXOR; sub.entireSubPath = points;
    infos.push(sub);
  }
  var path = doc.pathItems.add("tmp_path", infos);
  path.select();
  solidLayer(op.color);
  path.remove();
  var layer = doc.activeLayer; layer.name = op.name;
  if (op.opacity < 100) layer.opacity = op.opacity;
  kinds.shape++;
}
function hex(v) { if (!v) return null; if (v.length) { if (typeof v === "string") { var n = parseInt(v.replace("#", ""), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; } return v; } return null; }
var BLEND = {normal: "normal", multiply: "multiply", screen: "screen", overlay: "overlay", soft_light: "softLight",
  hard_light: "hardLight", color_dodge: "colorDodge", color_burn: "colorBurn", darken: "darken", lighten: "lighten",
  linear_dodge: "linearDodge", linear_burn: "linearBurn"};
var DOM_BLEND = {multiply: "MULTIPLY", screen: "SCREEN", overlay: "OVERLAY", soft_light: "SOFTLIGHT", hard_light: "HARDLIGHT",
  color_dodge: "COLORDODGE", color_burn: "COLORBURN", darken: "DARKEN", lighten: "LIGHTEN", linear_dodge: "LINEARDODGE",
  linear_burn: "LINEARBURN", normal: "NORMAL"};
function val(v, d) { return (v === undefined || v === null) ? d : v; }
function gradientDesc(stops) {
  var g = new ActionDescriptor(), colors = new ActionList(), alphas = new ActionList();
  g.putString(s("name"), "Custom");
  g.putEnumerated(s("gradientForm"), s("gradientForm"), s("customStops"));
  g.putDouble(s("interfaceIconFrameDimmed"), 4096);
  for (var i = 0; i < stops.length; i++) {
    var c = new ActionDescriptor(), a = new ActionDescriptor(), at = Math.round(stops[i][1] / 100 * 4096);
    c.putObject(s("color"), s("RGBColor"), rgb(hex(stops[i][0])));
    c.putEnumerated(s("type"), s("colorStopType"), s("userStop"));
    c.putInteger(s("location"), at); c.putInteger(s("midpoint"), 50);
    colors.putObject(s("colorStop"), c);
    a.putUnitDouble(s("opacity"), s("percentUnit"), val(stops[i][2], 100));
    a.putInteger(s("location"), at); a.putInteger(s("midpoint"), 50);
    alphas.putObject(s("transferSpec"), a);
  }
  g.putList(s("colors"), colors); g.putList(s("transparency"), alphas);
  return g;
}
function contentType(fill) {
  var d = new ActionDescriptor();
  if (fill.gradient) {
    d.putEnumerated(s("type"), s("gradientType"), s("linear"));
    d.putUnitDouble(s("angle"), s("angleUnit"), val(fill.angle, 90));
    d.putObject(s("gradient"), s("gradientClassEvent"), gradientDesc(fill.gradient));
    return [s("gradientLayer"), d];
  }
  d.putObject(s("color"), s("RGBColor"), rgb(hex(fill.color)));
  return [s("solidColorLayer"), d];
}
function makeContent(fill, shape) {
  var make = new ActionDescriptor(), ref = new ActionReference(), layer = new ActionDescriptor(), type = contentType(fill);
  ref.putClass(s("contentLayer")); make.putReference(s("null"), ref);
  layer.putObject(s("type"), type[0], type[1]);
  if (shape) layer.putObject(s("shape"), shape[0], shape[1]);
  make.putObject(s("using"), s("contentLayer"), layer);
  executeAction(s("make"), make, DialogModes.NO);
}
function roundedLoop(b, r) {
  var pts = [], k = 8, corners = [[b[2] - r[1], b[1] + r[1], -90, r[1]], [b[2] - r[2], b[3] - r[2], 0, r[2]],
                                   [b[0] + r[3], b[3] - r[3], 90, r[3]], [b[0] + r[0], b[1] + r[0], 180, r[0]]];
  for (var c = 0; c < 4; c++) {
    var cx = corners[c][0], cy = corners[c][1], a0 = corners[c][2], rad = corners[c][3];
    for (var i = 0; i <= k; i++) {
      var a = (a0 + 90 * i / k) * Math.PI / 180;
      pts.push([cx + rad * Math.cos(a), cy + rad * Math.sin(a)]);
      if (rad <= 0) break;
    }
  }
  return pts;
}
function ellipseLoop(b) {
  var pts = [], cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, rx = (b[2] - b[0]) / 2, ry = (b[3] - b[1]) / 2;
  for (var i = 0; i < 48; i++) { var a = i / 48 * 2 * Math.PI; pts.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); }
  return pts;
}
function pathFromLoops(loops) {
  var infos = [];
  for (var i = 0; i < loops.length; i++) {
    var points = [], loop = loops[i];
    for (var j = 0; j < loop.length; j++) {
      var p = new PathPointInfo(); p.kind = PointKind.CORNERPOINT;
      p.anchor = loop[j]; p.leftDirection = loop[j]; p.rightDirection = loop[j];
      points.push(p);
    }
    var sub = new SubPathInfo(); sub.closed = true; sub.operation = ShapeOperation.SHAPEXOR; sub.entireSubPath = points;
    infos.push(sub);
  }
  return doc.pathItems.add("tmp_path", infos);
}
function drawShape(op, parent) {
  var b = op.box, made = false;
  if (op.shape === "rect" || op.shape === "ellipse") {
    try {
      var shape = new ActionDescriptor();
      shape.putInteger(s("unitValueQuadVersion"), 1);
      shape.putUnitDouble(s("top"), s("pixelsUnit"), b[1]); shape.putUnitDouble(s("left"), s("pixelsUnit"), b[0]);
      shape.putUnitDouble(s("bottom"), s("pixelsUnit"), b[3]); shape.putUnitDouble(s("right"), s("pixelsUnit"), b[2]);
      if (op.shape === "rect") {
        var r = op.radius || [0, 0, 0, 0], lim = Math.min(b[2] - b[0], b[3] - b[1]) / 2;
        shape.putUnitDouble(s("topLeft"), s("pixelsUnit"), Math.min(r[0], lim));
        shape.putUnitDouble(s("topRight"), s("pixelsUnit"), Math.min(r[1], lim));
        shape.putUnitDouble(s("bottomRight"), s("pixelsUnit"), Math.min(r[2], lim));
        shape.putUnitDouble(s("bottomLeft"), s("pixelsUnit"), Math.min(r[3], lim));
      }
      makeContent(op.fill, [s(op.shape === "rect" ? "rectangle" : "ellipse"), shape]);
      made = true; kinds.live = (kinds.live || 0) + 1;
    } catch (liveFailed) { made = false; }
  }
  if (!made) {
    var loops = op.subpaths;
    if (op.shape === "rect") { var lim2 = Math.min(b[2] - b[0], b[3] - b[1]) / 2, rr = op.radius || [0, 0, 0, 0];
      loops = [roundedLoop(b, [Math.min(rr[0], lim2), Math.min(rr[1], lim2), Math.min(rr[2], lim2), Math.min(rr[3], lim2)])]; }
    if (op.shape === "ellipse") loops = [ellipseLoop(b)];
    var path = pathFromLoops(loops);
    path.select();
    makeContent(op.fill, null);
    path.remove();
  }
  var layer = doc.activeLayer;
  if (parent !== doc && layer.parent !== parent) layer.move(parent, ElementPlacement.PLACEATBEGINNING);
  layer.name = op.name;
  setEffects(op.effects);
  if (op.fill_opacity !== undefined && op.fill_opacity < 100) layer.fillOpacity = op.fill_opacity;
  if (op.opacity !== undefined && op.opacity < 100) layer.opacity = op.opacity;
  if (op.blend && op.blend !== "normal") layer.blendMode = BlendMode[DOM_BLEND[op.blend]];
  if (op.clip) { try { layer.grouped = true; clipBaseOptions(layer); } catch (noBase) {} }
  if (op.mask_gradient) maskGradient(layer, op.mask_gradient);
  kinds.shape++;
}
// User 09/12 (Shop run: the checker textures clipped to the panel, the card and the bar were invisible in the
// PSD): with Photoshop's defaults the base's interior effects (Gradient/Color Overlay, Inner Shadow) paint over
// every layer clipped to it. The base gets "Blend Interior Effects as Group" on and "Blend Clipped Layers as
// Group" off: its overlays stay its own colour and each clipped layer blends on top with its own mode, as the
// recipe preview draws it (tried in Photoshop 2027 on the Shop PSD).
function clipBaseOptions(layer) {
  var sib = layer.parent.layers, i, base = null;
  for (i = 0; i < sib.length; i++) if (sib[i] === layer) break;
  for (var j = i + 1; j < sib.length; j++) { if (!sib[j].grouped) { base = sib[j]; break; } }
  if (!base || base.typename === "LayerSet") return;
  var keep = doc.activeLayer;
  try {
    doc.activeLayer = base;
    var d = new ActionDescriptor(), r = new ActionReference();
    r.putEnumerated(charIDToTypeID("Lyr "), charIDToTypeID("Ordn"), charIDToTypeID("Trgt"));
    d.putReference(charIDToTypeID("null"), r);
    var o = new ActionDescriptor();
    o.putBoolean(stringIDToTypeID("blendInterior"), true);
    o.putBoolean(stringIDToTypeID("blendClipped"), false);
    d.putObject(charIDToTypeID("T   "), charIDToTypeID("Lyr "), o);
    executeAction(charIDToTypeID("setd"), d, DialogModes.NO);
  } finally { doc.activeLayer = keep; }
}
// A gradient layer mask (white shows): a mask that reveals all, then a linear gradient across `box` at `angle`
// (as the recipe's fills: 90 runs from the bottom, first stop, to the top). The user's checker fades this way.
function maskGradient(layer, m) {
  doc.activeLayer = layer;
  // a Smart Object placed again (copyToLayer) carries the first one's mask: drop it, then make this one
  var drop = new ActionDescriptor(), dref = new ActionReference();
  dref.putEnumerated(s("channel"), s("channel"), s("mask")); drop.putReference(s("null"), dref);
  try { executeAction(s("delete"), drop, DialogModes.NO); } catch (noMask) {}
  var make = new ActionDescriptor(), ref = new ActionReference();
  make.putClass(s("new"), s("channel"));
  ref.putEnumerated(s("channel"), s("channel"), s("mask"));
  make.putReference(s("at"), ref);
  make.putEnumerated(s("using"), s("userMaskEnabled"), s("revealAll"));
  executeAction(s("make"), make, DialogModes.NO);
  var b = m.box, cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, rad = m.angle * Math.PI / 180;
  var dx = Math.cos(rad), dy = -Math.sin(rad), half = Math.abs((b[2] - b[0]) / 2 * dx) + Math.abs((b[3] - b[1]) / 2 * dy);
  var stops = [];
  for (var i = 0; i < m.stops.length; i++) { var g = Math.round(m.stops[i][0] * 2.55); stops.push([[g, g, g], m.stops[i][1], 100]); }
  function pt(x, y) { var d = new ActionDescriptor(); d.putUnitDouble(charIDToTypeID("Hrzn"), charIDToTypeID("#Pxl"), x);
    d.putUnitDouble(charIDToTypeID("Vrtc"), charIDToTypeID("#Pxl"), y); return d; }
  var d = new ActionDescriptor();
  d.putObject(charIDToTypeID("From"), charIDToTypeID("Pnt "), pt(cx - dx * half, cy - dy * half));
  d.putObject(charIDToTypeID("T   "), charIDToTypeID("Pnt "), pt(cx + dx * half, cy + dy * half));
  d.putEnumerated(charIDToTypeID("Type"), charIDToTypeID("GrdT"), charIDToTypeID("Lnr "));
  d.putBoolean(charIDToTypeID("Dthr"), false);
  d.putBoolean(charIDToTypeID("UsMs"), true);
  d.putObject(charIDToTypeID("Grad"), charIDToTypeID("Grdn"), gradientDesc(stops));
  executeAction(charIDToTypeID("Grdn"), d, DialogModes.NO);
  // back to the layer's pixels, not its mask
  var sel = new ActionDescriptor(), r2 = new ActionReference();
  r2.putEnumerated(s("channel"), s("channel"), s("RGB"));
  sel.putReference(s("null"), r2);
  try { executeAction(s("select"), sel, DialogModes.NO); } catch (rgbOnly) {}
  kinds.masked = (kinds.masked || 0) + 1;
}
function shadowDesc(fx, mode, color, opacity, angle) {
  var d = new ActionDescriptor();
  d.putBoolean(s("enabled"), true);
  d.putEnumerated(s("mode"), s("blendMode"), s(BLEND[val(fx.blend, mode)]));
  d.putObject(s("color"), s("RGBColor"), rgb(hex(val(fx.color, color))));
  d.putUnitDouble(s("opacity"), s("percentUnit"), val(fx.opacity, opacity));
  d.putBoolean(s("useGlobalAngle"), false);
  d.putUnitDouble(s("localLightingAngle"), s("angleUnit"), val(fx.angle, angle));
  d.putUnitDouble(s("distance"), s("pixelsUnit"), val(fx.distance, 4));
  d.putUnitDouble(s("chokeMatte"), s("pixelsUnit"), val(fx.spread, 0));
  d.putUnitDouble(s("blur"), s("pixelsUnit"), val(fx.size, 6));
  d.putUnitDouble(s("noise"), s("percentUnit"), 0);
  d.putBoolean(s("antiAlias"), false);
  return d;
}
function glowDesc(fx, inner) {
  var d = new ActionDescriptor();
  d.putBoolean(s("enabled"), true);
  d.putEnumerated(s("mode"), s("blendMode"), s(BLEND[val(fx.blend, "screen")]));
  d.putObject(s("color"), s("RGBColor"), rgb(hex(val(fx.color, "#ffffbe"))));
  d.putUnitDouble(s("opacity"), s("percentUnit"), val(fx.opacity, 75));
  d.putEnumerated(s("glowTechnique"), s("matteTechnique"), s("softMatte"));
  d.putUnitDouble(s("chokeMatte"), s("pixelsUnit"), val(fx.spread, 0));
  d.putUnitDouble(s("blur"), s("pixelsUnit"), val(fx.size, 10));
  d.putUnitDouble(s("noise"), s("percentUnit"), 0);
  d.putUnitDouble(s("shadingNoise"), s("percentUnit"), 0);
  d.putBoolean(s("antiAlias"), false);
  d.putUnitDouble(s("inputRange"), s("percentUnit"), 50);
  if (inner) d.putEnumerated(s("innerGlowSource"), s("innerGlowSourceType"), s("edgeGlow"));
  return d;
}
function bevelDesc(fx) {
  var d = new ActionDescriptor();
  var tech = {smooth: "softMatte", chisel_hard: "preciseMatte", chisel_soft: "slopeLimitMatte"}[val(fx.technique, "smooth")] || "softMatte";
  var style = {inner: "innerBevel", outer: "outerBevel", emboss: "emboss", pillow: "pillowEmboss", stroke: "strokeEmboss"}[val(fx.style, "inner")] || "innerBevel";
  d.putBoolean(s("enabled"), true);
  d.putEnumerated(s("highlightMode"), s("blendMode"), s(BLEND[val(fx.highlight_blend, "screen")]));
  d.putObject(s("highlightColor"), s("RGBColor"), rgb(hex(val(fx.highlight, "#ffffff"))));
  d.putUnitDouble(s("highlightOpacity"), s("percentUnit"), val(fx.highlight_opacity, 75));
  d.putEnumerated(s("shadowMode"), s("blendMode"), s(BLEND[val(fx.shadow_blend, "multiply")]));
  d.putObject(s("shadowColor"), s("RGBColor"), rgb(hex(val(fx.shadow, "#000000"))));
  d.putUnitDouble(s("shadowOpacity"), s("percentUnit"), val(fx.shadow_opacity, 75));
  d.putEnumerated(s("bevelTechnique"), s("bevelTechnique"), s(tech));
  d.putEnumerated(s("bevelStyle"), s("bevelEmbossStyle"), s(style));
  d.putBoolean(s("useGlobalAngle"), false);
  d.putUnitDouble(s("localLightingAngle"), s("angleUnit"), val(fx.angle, 120));
  d.putUnitDouble(s("localLightingAltitude"), s("angleUnit"), val(fx.altitude, 30));
  d.putUnitDouble(s("strengthRatio"), s("percentUnit"), val(fx.depth, 100));
  d.putUnitDouble(s("blur"), s("pixelsUnit"), val(fx.size, 5));
  d.putEnumerated(s("bevelDirection"), s("bevelEmbossStampStyle"), s(val(fx.direction, "up") === "down" ? "stampOut" : "stampIn"));
  d.putUnitDouble(s("softness"), s("pixelsUnit"), val(fx.soften, 0));
  d.putBoolean(s("useShape"), false); d.putBoolean(s("useTexture"), false);
  return d;
}
function strokeDesc(fx) {
  var d = new ActionDescriptor();
  d.putBoolean(s("enabled"), true);
  d.putEnumerated(s("style"), s("frameStyle"), s({inside: "insetFrame", center: "centeredFrame"}[fx.position] || "outsetFrame"));
  d.putEnumerated(s("mode"), s("blendMode"), s(BLEND[val(fx.blend, "normal")]));
  d.putUnitDouble(s("opacity"), s("percentUnit"), val(fx.opacity, 100));
  d.putUnitDouble(s("size"), s("pixelsUnit"), val(fx.size, 3));
  if (fx.gradient) {
    d.putEnumerated(s("paintType"), s("frameFill"), s("gradientFill"));
    d.putObject(s("gradient"), s("gradientClassEvent"), gradientDesc(fx.gradient));
    d.putUnitDouble(s("angle"), s("angleUnit"), val(fx.angle, 90));
    d.putEnumerated(s("type"), s("gradientType"), s("linear"));
  } else {
    d.putEnumerated(s("paintType"), s("frameFill"), s("solidColor"));
    d.putObject(s("color"), s("RGBColor"), rgb(hex(val(fx.color, "#000000"))));
  }
  return d;
}
// A recipe may give a list for these (several Inner Shadows on one shape, the user's own files 08/12):
// Photoshop keeps them under "<key>Multi", the first item on top as in the Layer Style dialog.
function putFx(all, key, value, make) {
  if (!value) return;
  var items = (value instanceof Array) ? value : [value], keep = [];
  for (var i = 0; i < items.length; i++) if (items[i] && items[i].enabled !== false) keep.push(items[i]);
  if (!keep.length) return;
  if (keep.length === 1) { all.putObject(s(key), s(key), make(keep[0])); return; }
  var list = new ActionList();
  for (var j = 0; j < keep.length; j++) list.putObject(s(key), make(keep[j]));
  all.putList(s(key + "Multi"), list);
}
function colorOverlayDesc(c) {
  var co = new ActionDescriptor();
  co.putBoolean(s("enabled"), true); co.putEnumerated(s("mode"), s("blendMode"), s(BLEND[val(c.blend, "normal")]));
  co.putUnitDouble(s("opacity"), s("percentUnit"), val(c.opacity, 100));
  co.putObject(s("color"), s("RGBColor"), rgb(hex(val(c.color, "#ff0000"))));
  return co;
}
function gradientOverlayDesc(g) {
  var go = new ActionDescriptor();
  go.putBoolean(s("enabled"), true); go.putEnumerated(s("mode"), s("blendMode"), s(BLEND[val(g.blend, "normal")]));
  go.putUnitDouble(s("opacity"), s("percentUnit"), val(g.opacity, 100));
  go.putObject(s("gradient"), s("gradientClassEvent"), gradientDesc(val(g.gradient, [["#000000", 0], ["#ffffff", 100]])));
  go.putUnitDouble(s("angle"), s("angleUnit"), val(g.angle, 90));
  go.putEnumerated(s("type"), s("gradientType"), s("linear"));
  go.putBoolean(s("reverse"), false); go.putBoolean(s("dither"), false); go.putBoolean(s("align"), true);
  go.putUnitDouble(s("scale"), s("percentUnit"), val(g.scale, 100));
  return go;
}
function setEffects(fx) {
  if (!fx) return;
  var any = false;
  for (var k in fx) { if (fx[k] && fx[k].enabled !== false) any = true; }
  if (!any) return;
  var set = new ActionDescriptor(), ref = new ActionReference(), all = new ActionDescriptor();
  ref.putProperty(s("property"), s("layerEffects")); ref.putEnumerated(s("layer"), s("ordinal"), s("targetEnum"));
  set.putReference(s("null"), ref);
  all.putUnitDouble(s("scale"), s("percentUnit"), 100);
  putFx(all, "dropShadow", fx.drop_shadow, function (f) { return shadowDesc(f, "multiply", "#000000", 75, 120); });
  putFx(all, "innerShadow", fx.inner_shadow, function (f) { return shadowDesc(f, "multiply", "#000000", 75, 120); });
  if (fx.outer_glow) all.putObject(s("outerGlow"), s("outerGlow"), glowDesc(fx.outer_glow, false));
  if (fx.inner_glow) all.putObject(s("innerGlow"), s("innerGlow"), glowDesc(fx.inner_glow, true));
  if (fx.bevel) all.putObject(s("bevelEmboss"), s("bevelEmboss"), bevelDesc(fx.bevel));
  putFx(all, "solidFill", fx.color_overlay, colorOverlayDesc);
  putFx(all, "gradientFill", fx.gradient_overlay, gradientOverlayDesc);
  putFx(all, "frameFX", fx.stroke, strokeDesc);
  set.putObject(s("to"), s("layerEffects"), all);
  try { executeAction(s("set"), set, DialogModes.NO); kinds.effects = (kinds.effects || 0) + 1; }
  catch (fxFailed) { kinds.effects_failed = (kinds.effects_failed || 0) + 1; }
}
function drawSmart(op) {
  var layer;
  if (placed[op.file]) {
    doc.activeLayer = placed[op.file];
    var d = new ActionDescriptor(), ref = new ActionReference();
    ref.putEnumerated(s("layer"), s("ordinal"), s("targetEnum")); d.putReference(s("null"), ref);
    executeAction(s("copyToLayer"), undefined, DialogModes.NO);
    layer = doc.activeLayer;
    layer.move(current, ElementPlacement.PLACEATBEGINNING);
  } else {
    var place = new ActionDescriptor();
    place.putPath(s("null"), new File(op.file));
    executeAction(s("placeEvent"), place, DialogModes.NO);
    layer = doc.activeLayer;
    placed[op.file] = layer; if (current !== doc && layer.parent !== current) layer.move(current, ElementPlacement.PLACEATBEGINNING);
  }
  layer.name = op.name;
  var b = layer.bounds, w = b[2].as("px") - b[0].as("px"), h = b[3].as("px") - b[1].as("px");
  var tw = op.box[2] - op.box[0], th = op.box[3] - op.box[1];
  layer.resize(tw / w * 100, th / h * 100, AnchorPosition.TOPLEFT);
  b = layer.bounds;
  layer.translate(new UnitValue(op.box[0] - b[0].as("px"), "px"), new UnitValue(op.box[1] - b[1].as("px"), "px"));
  if (op.opacity < 100) layer.opacity = op.opacity;
  if (op.blend && op.blend !== "normal") layer.blendMode = BlendMode[DOM_BLEND[op.blend]];
  if (op.effects) { doc.activeLayer = layer; setEffects(op.effects); }
  // v2 (SX-120): an image in a window is clipped to the shape right below it
  if (op.clip) { layer.grouped = true; if (!layer.grouped) throw new Error("CLIP_FAILED " + op.name); clipBaseOptions(layer); kinds.clipped = (kinds.clipped || 0) + 1; }
  // v2 (`front`): a layer mask that shows only the polygon (screen pixels)
  if (op.mask_polygon) { maskPolygon(layer, op.mask_polygon); kinds.masked = (kinds.masked || 0) + 1; }
  if (op.mask_gradient) maskGradient(layer, op.mask_gradient);
  kinds.smart++;
}
function maskPolygon(layer, points) {
  doc.activeLayer = layer;
  var region = [];
  for (var i = 0; i < points.length; i++) region.push([new UnitValue(points[i][0], "px"), new UnitValue(points[i][1], "px")]);
  doc.selection.select(region, SelectionType.REPLACE, 0, true);
  var make = new ActionDescriptor(), ref = new ActionReference();
  make.putClass(s("new"), s("channel"));
  ref.putEnumerated(s("channel"), s("channel"), s("mask"));
  make.putReference(s("at"), ref);
  make.putEnumerated(s("using"), s("userMaskEnabled"), s("revealSelection"));
  executeAction(s("make"), make, DialogModes.NO);
  doc.selection.deselect();
}
function drawText(op, parent) {
  var font = op.font;
  // v2 (SX-121): never a silent ArialMT. The ops chose an installed font; one Photoshop does not know stops the build.
  if (!font || !hasFont(font)) { missingFonts[font] = true; throw new Error("FONT_NOT_INSTALLED " + font + " (" + op.name + ")"); }
  var layer = parent.artLayers.add(); layer.kind = LayerKind.TEXT; layer.name = op.name;
  var t = layer.textItem;
  t.contents = op.text; t.font = font; t.size = new UnitValue(op.size, "px");
  t.justification = Justification.CENTER;
  var c = new SolidColor(); c.rgb.red = op.color[0]; c.rgb.green = op.color[1]; c.rgb.blue = op.color[2]; t.color = c;
  t.position = [new UnitValue(op.center[0], "px"), new UnitValue(op.center[1], "px")];
  var size = op.size, b = layer.bounds;
  while (b[2].as("px") - b[0].as("px") > op.max_width && size > 8) {
    size -= 1; t.size = new UnitValue(size, "px"); b = layer.bounds;
  }
  layer.translate(new UnitValue(op.center[0] - (b[0].as("px") + b[2].as("px")) / 2, "px"),
                  new UnitValue(op.center[1] - (b[1].as("px") + b[3].as("px")) / 2, "px"));
  if (op.stroke > 0) {
    var set = new ActionDescriptor(), ref = new ActionReference();
    ref.putProperty(s("property"), s("layerEffects")); ref.putEnumerated(s("layer"), s("ordinal"), s("targetEnum"));
    set.putReference(s("null"), ref);
    var fx = new ActionDescriptor(), f = new ActionDescriptor();
    fx.putUnitDouble(s("scale"), s("percentUnit"), 100);
    f.putBoolean(s("enabled"), true);
    f.putEnumerated(s("style"), s("frameStyle"), s("outsetFrame"));
    f.putEnumerated(s("paintType"), s("frameFill"), s("solidColor"));
    f.putEnumerated(s("mode"), s("blendMode"), s("normal"));
    f.putUnitDouble(s("opacity"), s("percentUnit"), 100);
    f.putUnitDouble(s("size"), s("pixelsUnit"), op.stroke);
    var lum = 0.299 * op.color[0] + 0.587 * op.color[1] + 0.114 * op.color[2];
    f.putObject(s("color"), s("RGBColor"), rgb(op.stroke_color || (lum > 128 ? [20, 20, 20] : [245, 245, 245])));
    fx.putObject(s("frameFX"), s("frameFX"), f);
    set.putObject(s("to"), s("layerEffects"), fx);
    doc.activeLayer = layer;
    executeAction(s("set"), set, DialogModes.NO);
  }
  kinds.text++;
}
var current;
function buildOps(ops, parent) {
  for (var i = 0; i < ops.length; i++) {
    var op = ops[i];
    current = parent;
    if (parent !== doc && parent.layers.length) { doc.activeLayer = parent.layers[0]; }
    else if (parent !== doc) { doc.activeLayer = parent; }
    else if (doc.layers.length) { doc.activeLayer = doc.layers[0]; }
    if (op.op === "group") {
      var g = parent.layerSets.add(); g.name = op.name; kinds.group++;
      doc.activeLayer = g;
      buildOps(op.children, g);
      current = parent;
      if (op.mask_polygon) { maskPolygon(g, op.mask_polygon); kinds.masked = (kinds.masked || 0) + 1; }
      if (op.mask_gradient) maskGradient(g, op.mask_gradient);
      if (op.effects) { doc.activeLayer = g; setEffects(op.effects); }
      if (op.opacity !== undefined && op.opacity < 100) g.opacity = op.opacity;
      if (op.blend && op.blend !== "normal") g.blendMode = BlendMode[DOM_BLEND[op.blend]];
    } else if (op.op === "path") drawPath(op, parent);
    else if (op.op === "shape") drawShape(op, parent);
    else if (op.op === "smart") drawSmart(op);
    else if (op.op === "text") drawText(op, parent);
  }
}
var savedUnits = app.preferences.rulerUnits, savedDialogs = app.displayDialogs, result = {};
app.preferences.rulerUnits = Units.PIXELS; app.displayDialogs = DialogModes.NO;
try {
  doc = app.documents.add(PLAN.size[0], PLAN.size[1], 72, PLAN.title, NewDocumentMode.RGB, DocumentFill.TRANSPARENT);
  var base = doc.artLayers[0]; base.name = "tmp_base";
  if (PLAN.guides) {
    doc.guides.add(Direction.VERTICAL, new UnitValue(PLAN.guides.left, "px"));
    doc.guides.add(Direction.VERTICAL, new UnitValue(PLAN.size[0] - PLAN.guides.right, "px"));
    doc.guides.add(Direction.HORIZONTAL, new UnitValue(PLAN.guides.top, "px"));
    doc.guides.add(Direction.HORIZONTAL, new UnitValue(PLAN.size[1] - PLAN.guides.bottom, "px"));
  }
  buildOps(PLAN.ops, doc);
  try {
    var bottom = doc.layers[doc.layers.length - 1];
    if (bottom.name !== "tmp_base") throw new Error("already gone");
    doc.activeLayer = bottom;
    var del = new ActionDescriptor(), delRef = new ActionReference();
    delRef.putEnumerated(s("layer"), s("ordinal"), s("targetEnum"));
    del.putReference(s("null"), delRef);
    executeAction(s("delete"), del, DialogModes.NO);
  } catch (ignoredBase) { result.base_left = true; }
  var options = new PhotoshopSaveOptions(); options.layers = true; options.embedColorProfile = true; options.maximizeCompatibility = true;
  doc.saveAs(new File(PLAN.psd), options, true);
  doc.saveAs(new File(PLAN.check), new PNGSaveOptions(), true);
  doc.close(SaveOptions.DONOTSAVECHANGES);
  result.ok = true;
} catch (error) {
  result.ok = false; result.error = String(error) + " line " + error.line;
  try { if (doc) doc.close(SaveOptions.DONOTSAVECHANGES); } catch (ignored) {}
}
app.preferences.rulerUnits = savedUnits; app.displayDialogs = savedDialogs;
var names = []; for (var key in missingFonts) names.push('"' + key + '"');
'{"ok":' + (result.ok ? "true" : "false") + ',"error":"' + String(result.error || "").replace(/[\r\n"\\]/g, " ") + '","shape":' + kinds.shape + ',"live_shapes":' + kinds.live + ',"effects":' + kinds.effects + ',"effects_failed":' + kinds.effects_failed + ',"text":' + kinds.text + ',"smart":' + kinds.smart + ',"group":' + kinds.group + ',"clipped":' + (kinds.clipped || 0) + ',"masked":' + (kinds.masked || 0) + ',"missing_fonts":[' + names.join(",") + "]}";
