// v2 (plan P4): edit trials and the render of a built PSD. Copied from tests/regression/fixtures/psd/
// make_trial_kit.jsx, which ran on Photoshop 2027; psd/qa.py prepends `var CFG = {...};`.
// Photoshop side of make_trial_kit.py. Runs inside Photoshop (ExtendScript).
// The Python script prepends `var CFG = {...};` (jobs, paths) and runs it with -r.
// Every job opens a COPY of the delivered PSD, applies its edits, saves the
// edited PSD (Maximize Compatibility on, so the composite is stored, unless the
// job says compat:false) and a PNG of the composite, then closes the document
// without saving (the copy on disk is never overwritten: saveAs ... asCopy).
// Returns a JSON string (the last expression is the script result).

function q(s) {
    return '"' + String(s).replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/[\r\n]/g, " ") + '"';
}

function findLayer(container, parts) {
    var name = parts[0];
    var hits = [];
    for (var i = 0; i < container.layers.length; i++) {
        if (container.layers[i].name === name) hits.push(container.layers[i]);
    }
    if (hits.length !== 1) throw new Error("layer path part '" + name + "' matched " + hits.length + " layers");
    if (parts.length === 1) return hits[0];
    if (hits[0].typename !== "LayerSet") throw new Error("'" + name + "' is not a group");
    return findLayer(hits[0], parts.slice(1));
}

function setShapeFill(rgb) {
    var desc = new ActionDescriptor();
    var ref = new ActionReference();
    ref.putEnumerated(stringIDToTypeID("contentLayer"), charIDToTypeID("Ordn"), charIDToTypeID("Trgt"));
    desc.putReference(charIDToTypeID("null"), ref);
    var fill = new ActionDescriptor();
    var color = new ActionDescriptor();
    color.putDouble(charIDToTypeID("Rd  "), rgb[0]);
    color.putDouble(charIDToTypeID("Grn "), rgb[1]);
    color.putDouble(charIDToTypeID("Bl  "), rgb[2]);
    fill.putObject(charIDToTypeID("Clr "), charIDToTypeID("RGBC"), color);
    desc.putObject(charIDToTypeID("T   "), stringIDToTypeID("solidColorLayer"), fill);
    executeAction(charIDToTypeID("setd"), desc, DialogModes.NO);
}

function applyEdit(doc, e) {
    var layer = findLayer(doc, e.layer.split("/"));
    doc.activeLayer = layer;
    if (e.op === "fill") {
        if (layer.kind !== LayerKind.SOLIDFILL) throw new Error(e.layer + " is not a shape/solid fill layer (" + layer.kind + ")");
        setShapeFill(e.rgb);
    } else if (e.op === "text") {
        if (layer.kind !== LayerKind.TEXT) throw new Error(e.layer + " is not a type layer");
        layer.textItem.contents = e.text;
    } else if (e.op === "move") {
        layer.translate(new UnitValue(e.dx, "px"), new UnitValue(e.dy, "px"));
    } else if (e.op === "opacity") {
        layer.opacity = e.value;
    } else if (e.op === "visible") {
        layer.visible = e.value;
    } else {
        throw new Error("unknown op " + e.op);
    }
}

function runJobs() {
    var out = [];
    var oldUnits = app.preferences.rulerUnits;
    var oldCompat = app.preferences.maximizeCompatibility;
    var oldDialogs = app.displayDialogs;
    app.preferences.rulerUnits = Units.PIXELS;
    app.preferences.maximizeCompatibility = QueryStateType.ALWAYS;
    app.displayDialogs = DialogModes.NO;
    try {
        for (var j = 0; j < CFG.jobs.length; j++) {
            var job = CFG.jobs[j];
            var doc = app.open(new File(CFG.source));
            try {
                for (var k = 0; k < job.edits.length; k++) applyEdit(doc, job.edits[k]);
                app.preferences.maximizeCompatibility = (job.compat === false) ? QueryStateType.NEVER : QueryStateType.ALWAYS;
                if (job.psd) {
                    var so = new PhotoshopSaveOptions();
                    so.layers = true;
                    so.embedColorProfile = true;
                    doc.saveAs(new File(job.psd), so, true, Extension.LOWERCASE);
                }
                var po = new PNGSaveOptions();
                po.compression = 6;
                po.interlaced = false;
                doc.saveAs(new File(job.png), po, true, Extension.LOWERCASE);
                out.push('{"name":' + q(job.name) + ',"ok":true}');
            } finally {
                doc.close(SaveOptions.DONOTSAVECHANGES);
            }
        }
    } finally {
        app.preferences.rulerUnits = oldUnits;
        app.preferences.maximizeCompatibility = oldCompat;
        app.displayDialogs = oldDialogs;
    }
    return '{"ok":true,"photoshop":' + q(app.version) + ',"app_path":' + q(app.path.fsName) + ',"jobs":[' + out.join(",") + ']}';
}

runJobs();
