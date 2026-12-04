"""Delivery gates: nothing is packaged without measured QA evidence.

Inputs: a kit directory, or a report JSON (psd_report, delivery_report, or a
{brief, delivery_report} bundle) plus optional spec["context"] reports
(psd_report, delivery_report, brief, fidelity_report, sprite_report) and file
mounts (context name = kit-relative path, value = the real file).
Self-declared flags (verified, structure_verified, fidelity_verified,
editability_verified, threshold_95_met, quality_required, visual_reviewed, a
trial's "ok") are never accepted as proof; they are echoed in
details.ignored_flags. Reported numbers are never accepted either: the gate
re-measures them from the files (see _psd_delivery for the full method and
the thresholds not yet decided by the user). A report JSON without a kit is
never a pass (EVIDENCE_UNVERIFIABLE).
N9: quality checks always run; there is no opt-in flag.
One definition of a valid QA report (review 3, S2/S3): quality_gate. qa_evidence
runs quality_gate too (same spec, params) and fails with QUALITY_GATE_FAILED
when it fails; data.export_quality_report passes exactly when quality_gate
passes. A runner may call any of them; it should still run both delivery gates
to get every code.
Formats other than screen_psd / components_psd / ui_kit / sprites_png cannot be verified
yet and fail closed (UNSUPPORTED_FORMAT_UNVERIFIED).

What a valid QA report looks like (kit mode, per delivered PSD layout):

  export/psd_report.json
  {"<layout>": {
     "psd_sha256": "<sha256 of export/delivery/.../<layout>.psd>",
     "fidelity": {"target": {"path": "<approved demo>", "sha256": "..."},   # = approval record sha
                  "render": {"path": "...", "sha256": "..."},               # optional
                  "components": {"<component>": {"ssim": 0.97}, ...}},     # optional, re-measured
     "editability": {"trials": [
        {"component": "<layer path or unique name>", "property": "fill_color" | "text" | "size" | "position",
         "before": {"path", "sha256"}, "after": {"path", "sha256"},
         "after_psd": {"path", "sha256"},            # the PSD saved in Photoshop after the edit
         "expected_text": "...",                     # text trials
         "bbox": [x0, y0, x1, y1]}]}}}               # optional, must lie on the component
  plus an approval record of the screen (briefs/mockup/demos.json ...) whose
  approved image sha256 is the target's.
  A trial component is visible (opacity > 0, ancestors included) in the
  delivered PSD, and a fill/text trial's after_psd changes only that property
  inside it (C3, review 3); components is optional.
  ui_kit: export/sprite_quality_report.json {"elements": {"<name>": {
     "pixel_sha256": "...", "visual_review": {"preview": {"path", "sha256"},
     "reviewed_at": "...", "sprite_sha256": "..."}}}}; the sprite gates run on
  every delivered PNG regardless of the report.
  A delivery_report.files list, when present, must list exactly the files under
  export/delivery.
"""

from __future__ import annotations

import functools

from . import GateResult, gate
from ._params import typed
from . import _psd_checks as C
from . import _psd_delivery as P
from . import _psd_doc as D


def _safe(fn):
    @functools.wraps(fn)
    def run(spec, params):
        try:
            return fn(spec, params or {})
        except (KeyError, TypeError, IndexError, FileNotFoundError, ValueError) as e:
            return GateResult.failed("PARAMS_INVALID", error=f"{type(e).__name__}: {e}")
    return run


def _has_psd(ctx: P.Ctx) -> bool:
    return any(f in P.PSD_FORMATS for f in ctx.formats) or bool(ctx.psd_report) or \
        any(P._is_psd_file(f) for f in (ctx.files() if ctx.kit else []))


def _has_sprites(ctx: P.Ctx) -> bool:
    return any(f in P.SPRITE_FORMATS for f in ctx.formats) or \
        any(P._is_sprite_file(f) for f in (ctx.files() if ctx.kit else []))


def _common(ctx: P.Ctx, codes: list, details: dict) -> None:
    """Fail-closed checks shared by every delivery gate (B5, N5)."""
    bad = ctx.unsupported_formats()
    if bad:
        codes.append("UNSUPPORTED_FORMAT_UNVERIFIED")
        details["unsupported_formats"] = bad
    if ctx.json_only:
        codes.append("EVIDENCE_UNVERIFIABLE")
        details["evidence"] = "report JSON only: no delivered file or render to measure"
    if ctx.formats_conflict:
        codes.append("FORMATS_CONFLICT")
        details["formats_conflict"] = ctx.formats_conflict
    listing = ctx.delivery_listing()
    details["delivery_listing"] = listing
    if listing.get("unlisted"):
        codes.append("UNLISTED_DELIVERY_FILE")
    if listing.get("missing"):
        codes.append("DELIVERED_FILE_MISSING")
    und = ctx.undeclared_formats()
    if und:
        codes.append("UNDECLARED_FORMAT")
        details["undeclared_formats"] = und
    if any(f in P.PSD_FORMATS for f in ctx.formats) and not ctx.psd_layouts():
        codes.append("NO_LAYOUTS")
    if ctx.kit and any(f in P.SPRITE_FORMATS for f in ctx.formats) and \
            not any(P._is_sprite_file(f) for f in ctx.files()):
        codes.append("NO_SPRITES")


def _binding_codes(r: dict, codes: list) -> None:
    if r.get("wrong_source"):
        codes.append("QA_WRONG_SOURCE")
    if r.get("unbound"):
        codes.append("QA_UNBOUND")
    if r.get("stale"):
        codes.append("QA_STALE")


def _fidelity_codes(r: dict, codes: list) -> None:
    f = r.get("fidelity") or {}
    if f.get("render_not_of_psd"):
        codes.append("RENDER_NOT_OF_PSD")
    if f.get("unknown_components"):
        codes.append("FIDELITY_COMPONENT_UNKNOWN")
    if f.get("report_mismatch"):
        codes.append("FIDELITY_REPORT_MISMATCH")
    if f.get("composite_missing") or r.get("composite_missing"):
        codes.append("PSD_COMPOSITE_MISSING")
    if f.get("approval") is not None and not f.get("target_approved"):
        codes.append("TARGET_NOT_APPROVED")
    if f.get("target_is_render"):
        codes.append("TARGET_IS_RENDER")
    if f.get("target_size_mismatch"):
        codes.append("TARGET_SIZE_MISMATCH")


_TRIAL_CODES = (
    ("trial_mismatch", "EDIT_TRIAL_MISMATCH"),
    ("trial_component_unknown", "EDIT_COMPONENT_UNKNOWN"),
    ("trial_component_ambiguous", "COMPONENT_AMBIGUOUS"),
    ("trial_component_invalid", "EDIT_COMPONENT_INVALID"),
    ("trial_after_psd_missing", "EDIT_AFTER_PSD_MISSING"),
    ("trial_psd_outside_changed", "EDIT_OUTSIDE_COMPONENT_CHANGED"),
    ("trial_property_not_changed", "EDIT_PROPERTY_NOT_CHANGED"),
    ("trial_after_not_of_psd", "EDIT_IMAGE_NOT_OF_PSD"),
    ("trial_before_not_of_psd", "EDIT_IMAGE_NOT_OF_PSD"),
    ("trial_property_unsupported", "EDIT_PROPERTY_UNSUPPORTED"),
    ("trial_extra_changes", "EDIT_EXTRA_CHANGES"),
    ("trial_component_hidden", "EDIT_COMPONENT_HIDDEN"),
)


def _trial_codes(r: dict, codes: list) -> None:
    for key, code in _TRIAL_CODES:
        if r.get(key):
            codes.append(code)


def _sprite_codes(s: dict, codes: list, gate_name: str) -> None:
    if gate_name == "quality_gate":
        if not s["report"] or s["missing"] or s["stale"] or s["not_reviewed"] or s["gate_failures"]:
            codes.append("SPRITE_QA_FAILED")
        return
    if not s["report"]:
        codes.append("QA_REPORT_MISSING")
    if s["missing"]:
        codes.append("QA_ENTRY_MISSING")
    if s["stale"]:
        codes.append("QA_STALE")
    if s["not_reviewed"]:
        codes.append("QA_EVIDENCE_MISSING")
    if s["gate_failures"]:
        codes.append("SPRITE_QA_FAILED")


# ---------------------------------------------------------------------------
@gate("delivery.qa_evidence")
@typed(formats="str_list", sprite_params="dict", cut_edge="dict", instance_groups="list")
@_safe
def qa_evidence(spec, params):
    """N9 / SX-049 / SX-143: every delivered item is backed by a real, bound,
    re-measurable QA report.

    PSD formats: each delivered layout needs a psd_report entry whose
    psd_sha256 equals the delivered file, a fidelity block naming the approved
    demo (target, path + sha256 = the screen's approval record) that the gate
    compares with the composite saved in the PSD, per component, and >= 1 edit
    trial made in Photoshop (after_psd + before/after images) that the gate
    re-measures (module docstring: the valid report format).
    ui_kit: every delivered PNG passes the sprite gates (run here), and
    export/sprite_quality_report.json has an entry per sprite bound to its
    current pixels with a visual review bound to the preview image looked at.
    QA_REPORT_MISSING        no report for a delivered format (or no format at all)
    QA_ENTRY_MISSING         a delivered layout/sprite has no report entry
    QA_EVIDENCE_MISSING      fidelity cannot be re-measured or no trial is verified
                             (flags like verified:true do not count)
    QA_UNBOUND               the report or one of its images carries no sha256
    QA_STALE                 a recorded sha256 differs from the file on disk
    FIDELITY_REPORT_MISMATCH / FIDELITY_COMPONENT_UNKNOWN / RENDER_NOT_OF_PSD
    EDIT_TRIAL_MISMATCH / EDIT_COMPONENT_UNKNOWN   (see delivery.quality_gate)
    DELIVERED_FILE_MISSING   a listed or declared delivery file is not on disk
    EVIDENCE_UNVERIFIABLE    report JSON without a kit: never a pass
    UNSUPPORTED_FORMAT_UNVERIFIED  a delivered format this gate cannot check
    TARGET_NOT_APPROVED / TARGET_IS_RENDER / PSD_COMPOSITE_MISSING / COMPONENT_AMBIGUOUS
    EDIT_* / SPRITE_QA_FAILED / UNLISTED_DELIVERY_FILE / UNDECLARED_FORMAT /
    NO_LAYOUTS / NO_SPRITES / FORMATS_CONFLICT / QA_WRONG_SOURCE / EDIT_EXTRA_CHANGES /
    EDIT_COMPONENT_HIDDEN   as in delivery.quality_gate
    QUALITY_GATE_FAILED      delivery.quality_gate (run here with the same spec and
                             params) fails: details.quality_gate lists its codes.
    S2 (review 3): qa_evidence passes only when quality_gate passes too, so the
    runner may call either; data.export_quality_report gives the quality_gate
    verdict as well (one definition of a valid QA report).
    """
    ctx = P.Ctx(spec, params)
    codes, details = [], {"formats": ctx.formats, "ignored_flags": ctx.ignored_flags()}
    _common(ctx, codes, details)
    if not ctx.formats and not ctx.psd_report:
        codes.append("QA_REPORT_MISSING")
        details["note"] = "no formats and no report found"
        return GateResult.failed(*dict.fromkeys(codes), **details)
    if _has_psd(ctx):
        if not ctx.psd_report:
            codes.append("QA_REPORT_MISSING")
        layouts = P.assess_psd(ctx, {**params, "static_checks": False})
        details["psd"] = layouts
        for lay, r in layouts.items():
            if not r["report_entry"]:
                codes.append("QA_ENTRY_MISSING")
            if not r.get("fidelity_measured") or not r.get("editability_verified"):
                codes.append("QA_EVIDENCE_MISSING")
            _binding_codes(r, codes)
            _fidelity_codes(r, codes)
            _trial_codes(r, codes)
            if ctx.kit and r.get("delivered_file") is None:
                codes.append("DELIVERED_FILE_MISSING")
    if _has_sprites(ctx):
        s = P.assess_sprites(ctx, params)
        details["sprites"] = s
        _sprite_codes(s, codes, "qa_evidence")
    # S2 (review 3): evidence that is real but below the quality bar is not a
    # pass either. qa_evidence also runs quality_gate (same spec and params) and
    # fails when it fails, so a runner that calls only one of them cannot ship.
    qg = quality_gate(spec, params)
    details["quality_gate"] = {"ok": qg.ok, "codes": qg.codes}
    if not qg.ok:
        codes.append("QUALITY_GATE_FAILED")
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("delivery.quality_gate")
@typed(formats="str_list", sprite_params="dict", cut_edge="dict", instance_groups="list")
@_safe
def quality_gate(spec, params):
    """K2 / SX-136 / SX-143: block packaging until PSD quality is measured and met.

    Per delivered layout (kit mode; everything below is re-measured, reported
    numbers only have to agree with the measurement):
    PSD_FIDELITY_NOT_VERIFIED    fidelity cannot be re-measured (target missing,
                                 stale, not approved, the render itself; render not
                                 of this PSD; no saved composite), or the fidelity
                                 metric blocks a component / the whole screen (M1,
                                 user 04/12/2026: SSIM luma aligned < 0.80 or ΔE00 >
                                 10, text components by ΔE00 / OCR only; M2 redraw
                                 declared in the brief: < 0.45 or > 25; also
                                 COMPONENT_BELOW_FLOOR). Review band (SSIM < 0.95 or
                                 ΔE00 > 5) is listed as needs_review (ok unless
                                 block_on_review).
    PSD_COMPOSITE_MISSING        the delivered PSD (or a trial's after_psd) has no
                                 saved composite: nothing to measure (fail-closed).
    TARGET_NOT_APPROVED          the target's sha256 is not an approved image of the
                                 screen's approval record (B1), or the record is
                                 inconsistent (data.approval_record codes, N11).
    TARGET_IS_RENDER             target == render (sha256) or whole-image SSIM
                                 >= 0.999 with the PSD composite / the render.
    TARGET_SIZE_MISMATCH         target size != PSD canvas.
    FIDELITY_REPORT_MISMATCH     a reported component SSIM differs from the M1
                                 measurement by > fidelity_report_tolerance (0.01).
    FIDELITY_COMPONENT_UNKNOWN   a reported component is not a measured component
                                 (top-level group or layer) of the delivered PSD.
    RENDER_NOT_OF_PSD            an external render differs from the composite saved
                                 in the PSD on ANY component or the whole screen
                                 (SSIM < 0.98), or has another size (B3).
    PSD_EDITABILITY_NOT_VERIFIED no valid trial (min_trials, default 1), a required
                                 kind missing (M6: one fill and one text trial;
                                 also EDIT_TRIAL_KINDS_MISSING), or any trial
                                 is unverifiable or invalid (B2, see _psd_delivery).
    EDIT_TRIAL_MISMATCH          a trial does not hold: after_psd changes more than
                                 the component, does not change the property, the
                                 images are not the PSD composites, reported ΔE /
                                 ocr_after / bbox disagree with the measurement.
    EDIT_AFTER_PSD_MISSING       a trial without after_psd (the PSD saved after the edit).
    EDIT_OUTSIDE_COMPONENT_CHANGED  layers or pixels outside the component changed.
    EDIT_PROPERTY_NOT_CHANGED    the named property of the component did not change.
    EDIT_IMAGE_NOT_OF_PSD        after image != after_psd composite, or before image
                                 != delivered composite (SSIM < 0.98 / ΔE > 2).
    EDIT_PROPERTY_UNSUPPORTED    property not one of fill/text/size/position.
    EDIT_EXTRA_CHANGES           a fill/text trial changes something else inside the
                                 component: visibility, opacity, fill opacity, blend,
                                 effects, bbox (> 2 px), raster/Smart Object content,
                                 text in a fill trial, fill in a text trial (C3).
    EDIT_COMPONENT_HIDDEN        the trial component (ancestors included) is hidden or
                                 at opacity 0 in the delivered PSD, or the layer whose
                                 property changed is hidden before/after (C3).
    QA_WRONG_SOURCE              the fidelity block's source_sha256/target_sha256 is not
                                 the export source recorded in briefs/export.json sources.
    EDIT_COMPONENT_UNKNOWN       a trial names a component that is not in the PSD.
    COMPONENT_AMBIGUOUS          the component name matches several layers.
    EDIT_COMPONENT_INVALID       not a shape/type layer (or group holding one), or its
                                 bbox covers >= 0.5 of the canvas.
    QA_UNBOUND / QA_STALE        psd_sha256 (or an image sha256) missing / differs.
                                 PSD_HASH_MISMATCH is kept for a stale psd_sha256.
    PSD_STATIC_CHECK_FAILED      delivered PSD fails psd.hidden_editable_text,
                                 psd.material_over_shape, psd.effects_baked or
                                 psd.smart_object_crop_only (psd.truncated_by_mask
                                 too when params.instance_groups is given).
    CUT_EDGE                     a component of the PSD composite has a long
                                 pixel-straight edge the approved demo does not have
                                 (opaque rectangular crop over the shape; _cut_edges,
                                 thresholds chưa được người dùng chốt, params.cut_edge).
    COMPONENT_BLOCKED            a component's final verdict is block: below floor,
                                 CUT_EDGE, or a layer in it / over it fails a structural
                                 check (SO_OPAQUE_RECT_CROP, RASTER_OVER_SHAPE, hidden
                                 text...). details.component_verdicts =
                                 {layout: {component: {verdict pass|review|block,
                                 reasons, similarity}}}; details.needs_review never
                                 names a blocked component (user, 04/12: a square cut is
                                 never "review").
    QUALITY_NEEDS_REVIEW         the delivery declares quality_status != "pass"
                                 (a declared negative is believed; a declared pass is not
                                 needed and not trusted).
    SPRITE_QA_FAILED             a delivered PNG fails a sprite gate run here
                                 (trim_margin, canvas_multiple_of_4, alpha_specks,
                                 opaque_background, near_duplicate_masters; details
                                 in sprites.gate_failures), or lacks a bound QA entry /
                                 a visual review bound to its preview (B4).
    UNLISTED_DELIVERY_FILE       a file under export/delivery is not in
                                 delivery_report.files (B5: the files are the truth).
    DELIVERED_FILE_MISSING       a listed / declared delivery file is not on disk.
    UNDECLARED_FORMAT            a PSD or PNG is delivered but its format is not declared.
    NO_LAYOUTS / NO_SPRITES      a PSD / ui_kit format is declared with nothing delivered.
    FORMATS_CONFLICT             params.formats, brief and delivery report disagree (N5);
                                 the union is checked.
    EVIDENCE_UNVERIFIABLE        report JSON without a kit: never a pass (also
                                 PSD_FIDELITY_NOT_VERIFIED + PSD_EDITABILITY_NOT_VERIFIED).
    UNSUPPORTED_FORMAT_UNVERIFIED / FORMATS_MISSING   fail closed.
    """
    ctx = P.Ctx(spec, params)
    codes, details = [], {"formats": ctx.formats, "ignored_flags": ctx.ignored_flags()}
    _common(ctx, codes, details)
    if not ctx.formats:
        codes.append("FORMATS_MISSING")
    status = ctx.quality_status()
    details["quality_status"] = status
    if status is not None and status != "pass":
        codes.append("QUALITY_NEEDS_REVIEW")
    if _has_psd(ctx):
        layouts = P.assess_psd(ctx, params)
        details["psd"] = layouts
        review, verdicts = {}, {}
        for lay, r in layouts.items():
            if r.get("component_verdicts") is not None:
                verdicts[lay] = r["component_verdicts"]
            if r.get("cut_edges"):
                codes.append("CUT_EDGE")
            if r.get("blocked_components"):
                codes.append("COMPONENT_BLOCKED")
            below = r.get("below_floor") or r.get("reported_below_floor")
            if not r.get("fidelity_measured") or below:
                codes.append("PSD_FIDELITY_NOT_VERIFIED")
            if below:
                codes.append("COMPONENT_BELOW_FLOOR")
            if r.get("needs_review"):
                review[lay] = r["needs_review"]
            if not r.get("editability_verified"):
                codes.append("PSD_EDITABILITY_NOT_VERIFIED")
            if r.get("missing_trial_kinds"):
                codes.append("EDIT_TRIAL_KINDS_MISSING")
            _fidelity_codes(r, codes)
            _trial_codes(r, codes)
            _binding_codes(r, codes)
            if r.get("hash") == "stale":
                codes.append("PSD_HASH_MISMATCH")
            if ctx.kit and r.get("delivered_file") is None:
                codes.append("DELIVERED_FILE_MISSING")
            if r.get("static_failures"):
                codes.append("PSD_STATIC_CHECK_FAILED")
        if verdicts:
            # one final verdict per component: {layout: {component: {verdict, reasons}}}
            details["component_verdicts"] = verdicts
            details["blocked_components"] = {lay: r["blocked_components"] for lay, r in layouts.items()
                                             if r.get("blocked_components")}
        if review:
            details["needs_review"] = review
            if params.get("block_on_review"):
                codes.append("FIDELITY_REVIEW_PENDING")
    if _has_sprites(ctx):
        s = P.assess_sprites(ctx, params)
        details["sprites"] = s
        _sprite_codes(s, codes, "quality_gate")
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("delivery.background_scope")
@typed(formats="str_list")
@_safe
def background_scope(spec, params):
    """SX-088: when the export brief chose background "redraw", the delivered PSDs
    must not keep the scene as a full-canvas raster.

    BRIEF_MISSING                 no export brief / no background choice: the
                                  scope cannot be judged (fail-closed).
    Kit mode measures each delivered PSD: a visible pixel layer or raster Smart
    Object (embedded PSB counted as raster only if it holds one) covering
    >= background_min_canvas_ratio (0.9) of the canvas = BACKGROUND_REDRAW_INCOMPLETE.
    A report that declares background_redraw_complete=false is believed (same code);
    without a PSD to measure it is BACKGROUND_REDRAW_UNVERIFIED.
    Choice "image" passes: keeping the image is what was asked.
    UNSUPPORTED_FORMAT_UNVERIFIED a delivered format this gate cannot check.
    N5: an upscaled Smart Object is not an error here.
    """
    ctx = P.Ctx(spec, params)
    choice = ctx.background_choice()
    declared = (ctx.delivery or {}).get("background_redraw_complete")
    details = {"background_choice": choice, "declared_complete": declared}
    codes = []
    bad = ctx.unsupported_formats()
    if bad:
        codes.append("UNSUPPORTED_FORMAT_UNVERIFIED")
        details["unsupported_formats"] = bad
    if choice is None:
        codes.append("BRIEF_MISSING")
        if declared is False:
            codes.append("BACKGROUND_REDRAW_INCOMPLETE")
        return GateResult.failed(*codes, **details)
    if choice != "redraw":
        return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)
    ratio = float(params.get("background_min_canvas_ratio", 0.9))
    if declared is False:
        codes.append("BACKGROUND_REDRAW_INCOMPLETE")
    measured = {}
    if ctx.kit:
        for layout in ctx.psd_layouts():
            p = ctx.delivered_psd(layout)
            if p is None or not p.is_file():
                continue
            measured[layout] = C.canvas_rasters(D.load(p), ratio)
        details["full_canvas_rasters"] = measured
        if any(measured.values()):
            codes.append("BACKGROUND_REDRAW_INCOMPLETE")
    if not measured and declared is not False:
        codes.append("BACKGROUND_REDRAW_UNVERIFIED")
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)
