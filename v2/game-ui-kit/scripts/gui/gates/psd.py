"""PSD gates: static checks on a saved PSD (psd-tools) and component fidelity.

Input spec: {"kind": "psd", "path": Path} for structural gates; "pair" or
"json" for psd.fidelity_component. Thresholds come from params; defaults are
the decisions of 04/12/2026 (rebuild/inventory/5-quyet-dinh.md).
"""

from __future__ import annotations

from pathlib import Path

from . import GateResult, gate
from ._params import typed
from . import _psd_checks as C
from . import _psd_doc as D
from . import _psd_evidence as E
from . import _cut_edges as CE


AD_PLACEHOLDER_REGEX = r"\b(banner|mrec|interstitial)[\s_-]*ads?\b|\b(ads?|banner|mrec)[\s_-]*placeholder\b"


class InputError(Exception):
    """Missing or malformed input/params: the gate fails closed with PARAMS_INVALID."""


def _psd_path(spec) -> Path:
    p = (spec or {}).get("path") if isinstance(spec, dict) else None
    if isinstance(p, list):
        p = p[0] if p else None
    if p is None:
        raise InputError("input.path missing")
    return Path(p)


def _safe(fn):
    """Missing keys or wrong types in spec/params give ok=False, never an exception."""
    import functools

    @functools.wraps(fn)
    def run(spec, params):
        try:
            return fn(spec, params or {})
        except (InputError, KeyError, TypeError, IndexError) as e:
            return GateResult.failed("PARAMS_INVALID", error=f"{type(e).__name__}: {e}")
    return run


# ---------------------------------------------------------------------------
@gate("psd.hidden_editable_text")
@typed(allow_hidden_type_regex="str")
@_safe
def hidden_editable_text(spec, params):
    """SX-121/SX-052: live text must be visible type layers.

    HIDDEN_TYPE_LAYER  a type layer is hidden (layer or any parent group), unless
                       its name matches params.allow_hidden_type_regex. Absent or
                       null = AD_PLACEHOLDER_REGEX (hidden "BANNER AD" / "MREC
                       placeholder" text is a reserved ad slot, not lost live
                       text); "" disables the allowance.
    TEXT_AS_ARTWORK    a hidden type layer has a visible raster/Smart Object in its
                       place (bbox IoU >= raster_in_place_min_iou, default 0.5).
    NO_VISIBLE_TYPE    the file has type layers but fewer than min_visible_type
                       (default 1) are visible.
    """
    doc = D.load(_psd_path(spec))
    min_iou = float(params.get("raster_in_place_min_iou", 0.5))
    allow_rx = params.get("allow_hidden_type_regex")
    allow = D.compile_re(AD_PLACEHOLDER_REGEX if allow_rx is None else allow_rx)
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
    allowed = [h["name"] for h in t["hidden"] if h not in hidden]
    details = {"type_total": t["total"], "type_visible": t["visible"], "type_hidden": len(hidden),
               "hidden": hidden[:20], "text_as_artwork": len(in_place), "allowed_hidden": allowed[:20],
               "allow_hidden_type_regex": allow.pattern if allow else None}
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.material_over_shape")
@typed(material_params="dict", blend_modes="str_list")
@_safe
def material_over_shape(spec, params):
    """SX-117 / N7: material rasters above a visible shape must not cover >= 50%
    (min_coverage) of the shape's still-visible area.

    Measured in global z-order: shape alpha >= 128 minus shapes and native
    embedded PSBs above it (alpha >= occluder_alpha). Each raster above
    (opacity >= min_layer_opacity, blend in blend_modes, alpha >= raster_alpha,
    layer mask applied; if clipped to another base, limited to that base) is a
    *material* of the shape when its bbox IoU with the shape >= 0.9
    (material_min_bbox_iou) or it covers >= 0.2 (material_min_rim_coverage, not
    yet decided by the user) of the shape's outer rim. Coverage = union of all material rasters (several
    pieces add up). Content placed inside a frame (an illustration in a card
    window, not touching its rim) is not material.
    Exempt: shapes covering >= skip_shape_canvas_ratio of the canvas, and window
    shapes (name matches window_name_regex AND no effects on the shape or a
    parent group: window_requires_no_fx, True by default as in
    psd.smart_object_crop_only) where a picture clipped in is the intended use
    (SX-120). A name alone never exempts a shape with effects (N7).
    Embedded PSB smart objects are checked too (include_embedded_psd).
    Code RASTER_OVER_SHAPE.
    """
    doc = D.load(_psd_path(spec))
    hits = C.covered_shapes(doc, params)
    details = {"min_coverage": C.merged(C.MATERIAL_DEFAULTS, params)["min_coverage"],
               "covered_shapes": len(hits),
               "measure": "union of material rasters / visible shape px",
               "shapes": [{"shape": h["shape"], "doc": h["doc"], "coverage": h["coverage"],
                           "max_single": h["max_coverage"],
                           "by": [r["raster"] for r in h["pairs"] if r["material"]][:3]} for h in hits[:25]]}
    return GateResult.failed("RASTER_OVER_SHAPE", **details) if hits else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.effects_baked")
@typed(material_params="dict", surface_name_regex="str")
@_safe
def effects_baked(spec, params):
    """SX-116/SX-117: depth and lighting must be live layer effects on shapes,
    not baked into pixels.

    Only *surface* shapes count: visible shapes whose bbox covers >=
    surface_min_canvas_ratio (default 0.005) of the canvas (embedded PSB shapes
    scaled by their placement), or whose path matches surface_name_regex
    (default none). Small flat parts (pixel-art icons built from many shapes,
    dividers) are native vector work (K9) and are not judged.
    NGƯỠNG CHƯA ĐƯỢC NGƯỜI DÙNG CHỐT: surface_min_canvas_ratio 0.005 and the
    ratio 0.3 below were set from the AS98/AS94/AS39 corpus, not decided.
    effective = surface shape whose own or parent-group effects are enabled AND
    not covered by material >= hidden_coverage (same measure as
    psd.material_over_shape). Applies when the file has >= min_visible_shapes
    surface shapes.
    EFFECTS_RATIO_LOW         effective / surface shapes < min_effective_fx_shape_ratio (0.3)
    EFFECTS_HIDDEN_BY_RASTER  covered fx shapes / fx shapes > max_hidden_fx_shape_ratio (0.1)
    """
    doc = D.load(_psd_path(spec))
    hidden_cov = float(params.get("hidden_coverage", 0.5))
    material = dict(params.get("material_params") or {})
    material.setdefault("include_embedded_psd", params.get("include_embedded_psd", True))
    surf = float(params.get("surface_min_canvas_ratio", 0.005))
    r = C.shape_effects(doc, hidden_cov, material, bool(params.get("include_embedded_psd", True)),
                        surf, params.get("surface_name_regex"))
    vis, fx, hid, eff = r["visible_shapes"], r["fx_shapes"], r["fx_hidden"], r["effective"]
    ratio = eff / vis if vis else 0.0
    hidden_ratio = hid / fx if fx else 0.0
    details = {**r, "effective_ratio": round(ratio, 3), "hidden_ratio": round(hidden_ratio, 3),
               "surface_min_canvas_ratio": surf, "threshold_status": "chưa được người dùng chốt"}
    codes = []
    if vis >= int(params.get("min_visible_shapes", 5)):
        if hidden_ratio > float(params.get("max_hidden_fx_shape_ratio", 0.1)):
            codes.append("EFFECTS_HIDDEN_BY_RASTER")
        if ratio < float(params.get("min_effective_fx_shape_ratio", 0.3)):
            codes.append("EFFECTS_RATIO_LOW")
    else:
        details["note"] = f"only {vis} surface shapes; ratio not applied"
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("psd.smart_object_crop_only")
@typed(window_name_regex="str")
@_safe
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
@typed(instance_groups="list", forbid_name_regex="str")
@_safe
def truncated_by_mask(spec, params):
    """SX-055/SX-057 / N8: repeated instances of one component keep the same size;
    nothing is cut by a viewport or the canvas edge.

    Families come from params.instance_groups: [{regex, measure: group_bbox |
    layer_bbox, visible_only}]. Without families nothing can be compared:
    INSTANCE_GROUPS_MISSING   params.instance_groups absent/empty (fail-closed).
    PARAMS_INVALID            a family without a regex.
    INSTANCE_SIZE_MISMATCH    (max - min) / max of width or height within a family
                              > size_tolerance (N8: 0.05).
    ASSET_CUT_AT_CANVAS_EDGE  a raster family member (or a raster inside a group
                              member) ends exactly at the canvas edge (within
                              canvas_edge_px) with opaque pixels on that edge;
                              not for a family marked `canvas` (placed over the
                              whole canvas: the background scene).
    PARTIAL_NAME              a layer name matches forbid_name_regex (default
                              _partial$: an asset cut by a mask, SX-055).
    """
    fams = params.get("instance_groups")
    if not isinstance(fams, list) or not fams:
        return GateResult.failed("INSTANCE_GROUPS_MISSING",
                                 note="params.instance_groups is required: which layers are instances of one component")
    bad = [f for f in fams if not isinstance(f, dict) or not f.get("regex")]
    if bad:
        return GateResult.failed("PARAMS_INVALID", note="each instance_groups entry needs a regex", entries=bad)
    doc = D.load(_psd_path(spec))
    tol = float(params.get("size_tolerance", 0.05))
    edge_px = int(params.get("canvas_edge_px", 0))
    codes, families, cut = [], [], []
    by_z = {x.z: x for x in doc.layers}
    for fam in fams:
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
        for m in members if not fam.get("canvas") else []:     # a family over the whole canvas ends there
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
    rx = D.compile_re(params.get("forbid_name_regex", r"_partial$"))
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
        return E.component_boxes(D.load(psd), float(params.get("container_canvas_ratio", 0.9)))
    return {}


def _pair_mode(spec) -> tuple[str, str]:
    """M2: fidelity mode from the export brief given as input.context.brief
    (briefs/export.json); the layout is input.layout or the stem of context.psd."""
    from . import _fidelity as F

    ctx = spec.get("context") or {}
    brief = ctx.get("brief")
    if not brief:
        return "standard", "default (no brief in input.context)"
    layout = spec.get("layout") or (Path(ctx["psd"]).stem if ctx.get("psd") else None)
    return F.fidelity_mode(E.read_json(brief), layout)


@gate("psd.fidelity_component")
@typed(components="dict", cut_edge="dict")
@_safe
def fidelity_component(spec, params):
    """K2 / N6 / SX-131: fidelity is judged per component, never on the whole screen.

    pair input (approved demo, Photoshop render / composite of the saved PSD):
    metric M1, decided by the user 04/12/2026 (_fidelity): SSIM of the luma after
    aligning the demo (±4% of the component's sides, scale 0.95-1.05, NCC), on
    crops capped to 512 px, blurred σ1.5 and halved, plus the mean ΔE00 of the
    same aligned blurred pair. Boxes from params.components or the top-level
    visible groups / layers of context.psd (a group covering >= 0.9 of the canvas
    is a container: its children are used). Components < 0.1% of the canvas are
    not measured. With context.psd (same canvas as the images) a component whose
    type layers cover > 50% of it is a text component: OCR is required, SSIM
    never blocks it, ΔE00 or an OCR mismatch does.
    M2 (user, 04/12/2026): input.context.brief (briefs/export.json) may declare
    fidelity_mode "redraw" for the layout (input.layout or context.psd stem):
    block floor SSIM < 0.45 or ΔE00 > 25 instead of 0.80 / 10; review unchanged.
    The mode used is in details.fidelity (fidelity_mode, fidelity_mode_source).
    json input (a fidelity/psd/delivery report): NEVER a pass (N1 of review 2):
    a number written in a report is not a measurement. The gate still reads the
    per-component numbers so declared negatives are reported, and always adds
    EVIDENCE_UNVERIFIABLE (re-measure with the pair input or the delivery gates).
    COMPONENT_BELOW_FLOOR  the metric blocks a component (SSIM < floor, ΔE00 >
                           delta_e_block, or OCR reads another text) -> blocks;
                           also COMPONENT_DELTA_E_HIGH / OCR_TEXT_MISMATCH.
    CUT_EDGE               pair input: a long pixel-straight edge in the render that
                           the demo does not have (an opaque rectangular crop pasted
                           over the shape, _cut_edges; thresholds chưa được người dùng
                           chốt) -> blocks in every mode, whatever the score (user,
                           04/12: a square cut is never "review"). In redraw mode
                           with context.psd (same canvas) an edge counts only on a
                           square-cut opaque raster side of the PSD (structural
                           evidence; others in details.cut_edges_unconfirmed).
    needs_review           SSIM < review_below (0.95) or ΔE00 > delta_e_review (5)
                           and no blocker: ok, listed in details (never a blocked
                           component).
    details.component_verdicts: one final verdict per component (pass / review /
    block) with its reasons, all checks together; details.blocked lists blocks.
    NO_COMPONENT_METRICS   json report with a screen lacking per-component numbers.
    NO_COMPONENTS          pair input without any component box.
    IMAGE_SIZE_MISMATCH    the two images differ in size.
    """
    from . import _fidelity as F

    floor = float(params.get("floor", E.FIDELITY_DEFAULTS["floor"]))
    review_below = float(params.get("review_below", E.FIDELITY_DEFAULTS["review_below"]))
    if spec.get("kind") == "pair":
        paths = spec.get("path")
        if not isinstance(paths, list) or len(paths) < 2:
            return GateResult.failed("PARAMS_INVALID", note="pair input needs [demo, render]")
        a = E.load_rgb(paths[0])
        b = E.load_rgb(paths[1])
        if a.shape != b.shape:
            return GateResult.failed("IMAGE_SIZE_MISMATCH", a=list(a.shape), b=list(b.shape))
        boxes = _component_boxes(spec, params)
        if not boxes:
            return GateResult.failed("NO_COMPONENTS", note="no component boxes in params or context.psd")
        mode, source = _pair_mode(spec)
        th = F.thresholds(mode, params)
        psd = (spec.get("context") or {}).get("psd")
        doc = D.load(psd) if psd else None
        ev = F.evaluate(a, b, boxes, doc)
        native = E.native_structure(a, b, boxes, E.native_keys(doc, boxes))             if doc is not None and (doc.height, doc.width) == b.shape[:2] else None
        cfg = CE.settings(params)
        cuts = CE.scan(b, a, boxes, cfg)
        # redraw mode with the PSD: a cut edge needs structural evidence (an opaque
        # square-cut raster side on it, _cut_edges.structural_split); without the
        # PSD, or in standard mode, every edge counts (fail-safe).
        unconfirmed: dict = {}
        if mode == "redraw" and doc is not None and (doc.height, doc.width) == b.shape[:2]:
            cuts, unconfirmed = CE.structural_split(doc, cuts, cfg)
            structure = "redraw: CUT_EDGE only on a square-cut opaque raster side of the PSD"
        else:
            structure = "image only: every straight edge counts" + (
                " (redraw mode without a PSD of the same canvas: fail-safe)" if mode == "redraw" else "")
        verdicts = E.component_verdicts(
            ev["measures"], th, {n: [E.cut_edge_reason(e) for e in es] for n, es in cuts.items()}, ev["texts"],
            native=native)
        lists = E.verdict_lists(verdicts)
        g = E.metric_lists(verdicts)
        full = E.ssim_rgb(a, b)
        details = {"fidelity": F.describe(th, source), "floor": th["floor"], "review_below": th["review_below"],
                   "components": F.public_measures(ev["measures"]), "skipped_small": ev["skipped"],
                   "text_components": {n: {k: v for k, v in t.items()} for n, t in ev["texts"].items()},
                   "full_screen_ssim_rgb": round(full, 4), **g, "cut_edges": cuts,
                   "cut_edges_unconfirmed": unconfirmed, "cut_edge_structure": structure,
                   "cut_edge_thresholds": {**cfg, "status": CE.THRESHOLD_STATUS},
                   "component_verdicts": verdicts, "blocked": lists["blocked"]}
        reasons = [r for v in verdicts.values() if v.get("metric_block") for r in v["reasons"]]
        codes = (["COMPONENT_BELOW_FLOOR"] if g["below_floor"] else [])             + (["COMPONENT_DELTA_E_HIGH"] if any(r.startswith("ΔE00") for r in reasons) else [])             + (["OCR_TEXT_MISMATCH"] if any(r.startswith("OCR_TEXT_MISMATCH") for r in reasons) else [])             + (["CUT_EDGE"] if cuts else [])
        if codes:
            return GateResult.failed(*codes, **details)
        return GateResult.passed(**details)

    report = E.read_json(_psd_path(spec))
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
    codes = ["EVIDENCE_UNVERIFIABLE"]
    if missing or not entries:
        codes.append("NO_COMPONENT_METRICS")
    if below:
        codes.append("COMPONENT_BELOW_FLOOR")
    details = {"screens": len(entries), "without_component_metrics": missing, "below_floor": below,
               "needs_review": review, "ignored_flags": E.declared_flags(report),
               "evidence": "report JSON only: numbers are claimed, not measured"}
    return GateResult.failed(*codes, **details)
