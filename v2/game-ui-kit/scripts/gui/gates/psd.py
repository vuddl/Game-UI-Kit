"""PSD gates: static checks on a saved PSD (psd-tools) and component fidelity.

Input spec: {"kind": "psd", "path": Path} for structural gates; "pair" or
"json" for psd.fidelity_component. Thresholds come from params; defaults are
the decisions of 04/12/2026 (rebuild/inventory/5-quyet-dinh.md).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import GateResult, gate
from . import _psd_checks as C
from . import _psd_doc as D
from . import _psd_evidence as E


def _psd_path(spec) -> Path:
    p = spec["path"]
    return p[0] if isinstance(p, list) else p


# ---------------------------------------------------------------------------
@gate("psd.hidden_editable_text")
def hidden_editable_text(spec, params):
    """SX-121/SX-052: live text must be visible type layers.

    HIDDEN_TYPE_LAYER  a type layer is hidden (layer or any parent group), unless
                       its name matches params.allow_hidden_type_regex.
    TEXT_AS_ARTWORK    a hidden type layer has a visible raster/Smart Object in its
                       place (bbox IoU >= raster_in_place_min_iou, default 0.5).
    NO_VISIBLE_TYPE    the file has type layers but fewer than min_visible_type
                       (default 1) are visible.
    """
    doc = D.load(_psd_path(spec))
    min_iou = float(params.get("raster_in_place_min_iou", 0.5))
    allow = D.compile_re(params.get("allow_hidden_type_regex"))
    t = C.type_layers(doc, min_iou)
    hidden = [h for h in t["hidden"] if not (allow and allow.search(h["name"].split("/")[-1]))]
    in_place = [h for h in hidden if h["raster_in_place"]]
    codes = []
    if hidden:
        codes.append("HIDDEN_TYPE_LAYER")
    if in_place:
        codes.append("TEXT_AS_ARTWORK")
    if t["total"] and t["visible"] < int(params.get("min_visible_type", 1)):
        codes.append("NO_VISIBLE_TYPE")
    details = {"type_total": t["total"], "type_visible": t["visible"], "type_hidden": len(hidden),
               "hidden": hidden[:20], "text_as_artwork": len(in_place)}
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.material_over_shape")
def material_over_shape(spec, params):
    """SX-117 / N7: a raster layer above a visible shape must not cover >= 50%
    (min_coverage) of the shape's still-visible area.

    Measured in global z-order: shape alpha >= 128 minus shapes above it
    (alpha >= occluder_alpha), then each raster above (opacity >= min_layer_opacity,
    blend in blend_modes, alpha >= raster_alpha; if clipped to another base, limited
    to that base) is intersected. Shapes covering >= skip_shape_canvas_ratio of the
    canvas and window shapes (name matches window_name_regex and no effects) are
    exempt: a picture clipped into a window is the intended use (SX-120).
    Embedded PSB smart objects are checked too (include_embedded_psd).
    Code RASTER_OVER_SHAPE.
    """
    doc = D.load(_psd_path(spec))
    hits = C.covered_shapes(doc, params)
    details = {"min_coverage": C.merged(C.MATERIAL_DEFAULTS, params)["min_coverage"],
               "covered_shapes": len(hits),
               "shapes": [{"shape": h["shape"], "doc": h["doc"], "coverage": h["max_coverage"],
                           "by": h["pairs"][0]["raster"] if h["pairs"] else None} for h in hits[:25]]}
    return GateResult.failed("RASTER_OVER_SHAPE", **details) if hits else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.effects_baked")
def effects_baked(spec, params):
    """SX-116/SX-117: depth and lighting must be live layer effects on shapes,
    not baked into pixels.

    effective = visible shape whose own or parent-group effects are enabled AND
    not covered by a raster >= hidden_coverage (same measure as
    psd.material_over_shape). Applies when the file has >= min_visible_shapes.
    EFFECTS_RATIO_LOW         effective / visible shapes < min_effective_fx_shape_ratio (0.3)
    EFFECTS_HIDDEN_BY_RASTER  covered fx shapes / fx shapes > max_hidden_fx_shape_ratio (0.1)
    """
    doc = D.load(_psd_path(spec))
    hidden_cov = float(params.get("hidden_coverage", 0.5))
    material = dict(params.get("material_params") or {})
    material.setdefault("include_embedded_psd", params.get("include_embedded_psd", True))
    r = C.shape_effects(doc, hidden_cov, material, bool(params.get("include_embedded_psd", True)))
    vis, fx, hid, eff = r["visible_shapes"], r["fx_shapes"], r["fx_hidden"], r["effective"]
    ratio = eff / vis if vis else 0.0
    hidden_ratio = hid / fx if fx else 0.0
    details = {**r, "effective_ratio": round(ratio, 3), "hidden_ratio": round(hidden_ratio, 3)}
    codes = []
    if vis >= int(params.get("min_visible_shapes", 5)):
        if hidden_ratio > float(params.get("max_hidden_fx_shape_ratio", 0.1)):
            codes.append("EFFECTS_HIDDEN_BY_RASTER")
        if ratio < float(params.get("min_effective_fx_shape_ratio", 0.3)):
            codes.append("EFFECTS_RATIO_LOW")
    else:
        details["note"] = f"only {vis} visible shapes; ratio not applied"
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.smart_object_crop_only")
def smart_object_crop_only(spec, params):
    """SX-118/SX-120: a Smart Object must hold isolated artwork, not an opaque
    rectangular crop of the demo (art with its background baked in).

    SO_OPAQUE_RECT_CROP  raster Smart Object whose source has >= min_border_opaque of
                         border pixels and >= min_opaque_frac of all pixels with
                         alpha >= opaque_alpha. Exempt: scene backgrounds (placed bbox
                         >= background_min_canvas_ratio of the canvas) and pictures
                         clipped into a window shape (name matches window_name_regex,
                         no effects when window_requires_no_fx). Embedded PSD smart
                         objects are native content and skipped (skip_embedded_psd).
    """
    doc = D.load(_psd_path(spec))
    oa = int(params.get("opaque_alpha", 250))
    rows = C.so_rasters(doc, oa)
    rx = D.compile_re(params.get("window_name_regex", "window|viewport|mask"))
    need_no_fx = params.get("window_requires_no_fx", True)
    canvas_area = doc.width * doc.height
    bad, exempt = [], []
    for r in rows:
        if params.get("visible_only", True) and not r["visible"]:
            continue
        if r["content"] != "raster":
            continue
        if r["border_opaque"] < params.get("min_border_opaque", 0.95) or \
                r["opaque_frac"] < params.get("min_opaque_frac", 0.95):
            continue
        b = r["bbox"]
        if D.area(D.inter(b, doc.canvas)) >= params.get("background_min_canvas_ratio", 0.9) * canvas_area:
            exempt.append({"layer": r["layer"], "why": "background"})
            continue
        cb = r["clip_base"]
        if cb and cb["kind"] == "shape" and rx and rx.search(cb["name"]) and not (need_no_fx and cb["fx"]):
            exempt.append({"layer": r["layer"], "why": f"clipped into window {cb['layer']}"})
            continue
        bad.append({"layer": r["layer"], "source": r["source"], "placed": r["placed"],
                    "border_opaque": r["border_opaque"], "opaque_frac": r["opaque_frac"],
                    "clipped_to": cb["layer"] if cb else None})
    details = {"raster_smart_objects": sum(r["content"] == "raster" for r in rows),
               "opaque_rect_crops": len(bad), "crops": bad[:25], "exempt": exempt}
    return GateResult.failed("SO_OPAQUE_RECT_CROP", **details) if bad else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.truncated_by_mask")
def truncated_by_mask(spec, params):
    """SX-055/SX-057 / N8: repeated instances of one component keep the same size;
    nothing is cut by a viewport or the canvas edge.

    Families come from params.instance_groups: {regex, measure: group_bbox |
    layer_bbox, visible_only}.
    INSTANCE_SIZE_MISMATCH    (max - min) / max of width or height within a family
                              > size_tolerance (N8: 0.05).
    ASSET_CUT_AT_CANVAS_EDGE  a raster family member (or a raster inside a group
                              member) ends exactly at the canvas edge (within
                              canvas_edge_px) with opaque pixels on that edge.
    PARTIAL_NAME              a layer name matches forbid_name_regex (e.g. _partial$).
    """
    doc = D.load(_psd_path(spec))
    tol = float(params.get("size_tolerance", 0.05))
    edge_px = int(params.get("canvas_edge_px", 0))
    codes, families, cut = [], [], []
    by_z = {x.z: x for x in doc.layers}
    for fam in params.get("instance_groups") or []:
        members = C.instance_family(doc, fam)
        rec = {"regex": fam["regex"], "members": len(members)}
        if len(members) >= 2:
            sp = C.size_spread(members)
            rec.update(sp)
            if sp["spread_w"] > tol or sp["spread_h"] > tol:
                mw, mh = sp["median"]
                rec["outliers"] = [{"layer": m["layer"], "size": [m["w"], m["h"]], "layers": m["n_layers"]}
                                   for m in members
                                   if abs(m["w"] - mw) / max(mw, 1) > tol or abs(m["h"] - mh) / max(mh, 1) > tol]
                rec["sizes"] = sorted({(m["w"], m["h"]) for m in members})
                codes.append("INSTANCE_SIZE_MISMATCH")
        for m in members:
            x = by_z[m["z"]]
            rasters = C.descendants_of(doc, x) if x.is_group else [x]
            for r in rasters:
                if r.is_group or r.kind not in D.RASTER_KINDS or not r.visible:
                    continue
                sides = C.edge_cut(doc, r, edge_px)
                if sides:
                    cut.append({"layer": r.path, "bbox": list(r.bbox), "sides": sides})
        families.append(rec)
    if cut:
        codes.append("ASSET_CUT_AT_CANVAS_EDGE")
    rx = D.compile_re(params.get("forbid_name_regex"))
    partial = [x.path for x in doc.layers if rx and rx.search(x.name)]
    if partial:
        codes.append("PARTIAL_NAME")
    details = {"canvas": [doc.width, doc.height], "families": families, "cut_at_edge": cut[:20],
               "partial_names": partial[:20]}
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
def _component_boxes(spec, params) -> dict:
    boxes = params.get("components")
    if isinstance(boxes, dict) and boxes:
        return {k: [int(v) for v in b] for k, b in boxes.items()}
    psd = (spec.get("context") or {}).get("psd")
    if psd:  # top-level visible groups of the built PSD are the components
        doc = D.load(psd)
        return {g.name: list(D.inter(g.bbox, doc.canvas)) for g in doc.groups()
                if not g.parents and g.visible and D.area(D.inter(g.bbox, doc.canvas)) > 0}
    return {}


@gate("psd.fidelity_component")
def fidelity_component(spec, params):
    """K2 / N6 / SX-131: fidelity is judged per component, never on the whole screen.

    pair input (approved demo, Photoshop render of the saved PSD): SSIM RGB
    (skimage, data_range 255) on each component crop; boxes from params.components
    or the top-level groups of context.psd.
    json input (a fidelity/psd/delivery report): reads per-component numbers.
    COMPONENT_BELOW_FLOOR  a component < floor (N6: 0.80) -> blocks.
    needs_review           floor <= score < review_below (0.95): ok, listed in details.
    NO_COMPONENT_METRICS   json report with a screen lacking per-component numbers.
    NO_COMPONENTS          pair input without any component box.
    IMAGE_SIZE_MISMATCH    the two images differ in size.
    """
    floor = float(params.get("floor", E.FIDELITY_DEFAULTS["floor"]))
    review_below = float(params.get("review_below", E.FIDELITY_DEFAULTS["review_below"]))
    if spec.get("kind") == "pair":
        from PIL import Image

        a_path, b_path = spec["path"][0], spec["path"][1]
        a = np.asarray(Image.open(a_path).convert("RGB"))
        b = np.asarray(Image.open(b_path).convert("RGB"))
        if a.shape != b.shape:
            return GateResult.failed("IMAGE_SIZE_MISMATCH", a=list(a.shape), b=list(b.shape))
        boxes = _component_boxes(spec, params)
        if not boxes:
            return GateResult.failed("NO_COMPONENTS", note="no component boxes in params or context.psd")
        scores = {}
        for name, (x0, y0, x1, y1) in boxes.items():
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(a.shape[1], x1), min(a.shape[0], y1)
            if x1 - x0 < 3 or y1 - y0 < 3:
                continue
            scores[name] = E.ssim_rgb(a[y0:y1, x0:x1], b[y0:y1, x0:x1])
        g = E.grade(scores, floor, review_below)
        full = E.ssim_rgb(a, b)
        details = {"metric": "ssim_rgb per component crop", "floor": floor, "review_below": review_below,
                   "full_screen_ssim": round(full, 4), **g}
        if g["below_floor"]:
            return GateResult.failed("COMPONENT_BELOW_FLOOR", **details)
        return GateResult.passed(**details)

    report = E.read_json(spec["path"])
    entries = E.fidelity_entries(report)
    missing, below, review = [], {}, {}
    for screen, fid in entries.items():
        scores = E.component_scores(fid)
        if scores is None:
            missing.append(screen)
            continue
        g = E.grade(scores, floor, review_below)
        if g["below_floor"]:
            below[screen] = g["below_floor"]
        if g["needs_review"]:
            review[screen] = g["needs_review"]
    codes = []
    if missing or not entries:
        codes.append("NO_COMPONENT_METRICS")
    if below:
        codes.append("COMPONENT_BELOW_FLOOR")
    details = {"screens": len(entries), "without_component_metrics": missing, "below_floor": below,
               "needs_review": review, "ignored_flags": E.declared_flags(report)}
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)
