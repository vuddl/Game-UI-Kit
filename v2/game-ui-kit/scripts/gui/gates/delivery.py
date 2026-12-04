"""Delivery gates: nothing is packaged without measured QA evidence.

Inputs: a kit directory, or a report JSON (psd_report, delivery_report, or a
{brief, delivery_report} bundle) plus optional spec["context"] reports
(psd_report, delivery_report, brief, fidelity_report, sprite_report) and file
mounts (context name = kit-relative path, value = the real file).
Self-declared flags (verified, structure_verified, fidelity_verified,
editability_verified, threshold_95_met, quality_required, a trial's "ok") are
never accepted as proof; they are echoed in details.ignored_flags. Reported
numbers are never accepted either: the gate re-measures them from the files
the report points to (see _psd_delivery). A report JSON without a kit is
never a pass (EVIDENCE_UNVERIFIABLE).
N9: quality checks always run; there is no opt-in flag.
Formats other than screen_psd / components_psd / ui_kit cannot be verified
yet and fail closed (UNSUPPORTED_FORMAT_UNVERIFIED).
"""

from __future__ import annotations

import functools

from . import GateResult, gate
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
    return any(f in P.PSD_FORMATS for f in ctx.formats) or bool(ctx.psd_report)


def _has_sprites(ctx: P.Ctx) -> bool:
    return any(f in P.SPRITE_FORMATS for f in ctx.formats)


def _common(ctx: P.Ctx, codes: list, details: dict) -> None:
    """Fail-closed checks shared by every delivery gate."""
    bad = ctx.unsupported_formats()
    if bad:
        codes.append("UNSUPPORTED_FORMAT_UNVERIFIED")
        details["unsupported_formats"] = bad
    if ctx.json_only:
        codes.append("EVIDENCE_UNVERIFIABLE")
        details["evidence"] = "report JSON only: no delivered file or render to measure"


def _binding_codes(r: dict, codes: list) -> None:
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


def _trial_codes(r: dict, codes: list) -> None:
    if r.get("trial_mismatch"):
        codes.append("EDIT_TRIAL_MISMATCH")
    if r.get("trial_component_unknown"):
        codes.append("EDIT_COMPONENT_UNKNOWN")


# ---------------------------------------------------------------------------
@gate("delivery.qa_evidence")
@_safe
def qa_evidence(spec, params):
    """N9 / SX-049 / SX-143: every delivered item is backed by a real, bound,
    re-measurable QA report.

    PSD formats: each delivered layout needs a psd_report entry whose
    psd_sha256 equals the delivered file, a fidelity block pointing at the
    Photoshop render and the approved demo (path + sha256) from which the gate
    recomputes per-component SSIM, and >= 1 edit trial with before/after
    renders (path + sha256) + bbox + component that the gate re-measures.
    ui_kit: export/sprite_quality_report.json with an entry per delivered sprite,
    bound to its current pixels, with a recorded visual review.
    QA_REPORT_MISSING        no report for a delivered format (or no format at all)
    QA_ENTRY_MISSING         a delivered layout/sprite has no report entry
    QA_EVIDENCE_MISSING      fidelity cannot be re-measured or no trial is verified
                             (flags like verified:true do not count)
    QA_UNBOUND               the report or one of its images carries no sha256
    QA_STALE                 a recorded sha256 differs from the file on disk
    FIDELITY_REPORT_MISMATCH / FIDELITY_COMPONENT_UNKNOWN / RENDER_NOT_OF_PSD
    EDIT_TRIAL_MISMATCH / EDIT_COMPONENT_UNKNOWN   (see delivery.quality_gate)
    DELIVERED_FILE_MISSING   kit lists a delivered PSD that is not on disk
    EVIDENCE_UNVERIFIABLE    report JSON without a kit: never a pass
    UNSUPPORTED_FORMAT_UNVERIFIED  a delivered format this gate cannot check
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
        s = P.assess_sprites(ctx)
        details["sprites"] = s
        if not s["report"]:
            codes.append("QA_REPORT_MISSING")
        if s["missing"]:
            codes.append("QA_ENTRY_MISSING")
        if s["stale"]:
            codes.append("QA_STALE")
        if s["not_reviewed"]:
            codes.append("QA_EVIDENCE_MISSING")
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("delivery.quality_gate")
@_safe
def quality_gate(spec, params):
    """K2 / SX-136 / SX-143: block packaging until PSD quality is measured and met.

    Per delivered layout (kit mode; everything below is re-measured, reported
    numbers only have to agree with the measurement):
    PSD_FIDELITY_NOT_VERIFIED    fidelity cannot be re-measured (render/target
                                 missing, stale, or not of this PSD), or a measured
                                 component is below floor (N6: 0.80; also
                                 COMPONENT_BELOW_FLOOR). floor..0.95 is listed as
                                 needs_review (gate stays ok unless block_on_review).
    FIDELITY_REPORT_MISMATCH     a reported component SSIM differs from the
                                 measurement by > fidelity_report_tolerance (0.01).
    FIDELITY_COMPONENT_UNKNOWN   a reported component is not a top-level group of
                                 the delivered PSD.
    RENDER_NOT_OF_PSD            render size != PSD canvas, or render differs from
                                 the composite saved in the PSD (SSIM < 0.98).
    PSD_EDITABILITY_NOT_VERIFIED no trial verified (min_trials, default 1), or any
                                 trial lacks before/after images, bbox or a
                                 component of the PSD. A fill trial needs measured
                                 ΔE00 >= min_region_delta_e (10) in its bbox; a text
                                 trial (expected_text) needs OCR of the after image
                                 to read the new text.
    EDIT_TRIAL_MISMATCH          the measured trial differs from the report: reported
                                 ΔE off by > max(1.0, 10%), reported ocr_after
                                 contradicts OCR, the before image is not the
                                 delivered render in the bbox (ΔE > 2), or the bbox
                                 lies outside the named component.
    EDIT_COMPONENT_UNKNOWN       a trial names a component that is not in the PSD.
    QA_UNBOUND / QA_STALE        psd_sha256 (or an image sha256) missing / differs.
                                 PSD_HASH_MISMATCH is kept for a stale psd_sha256.
    PSD_STATIC_CHECK_FAILED      delivered PSD fails psd.hidden_editable_text,
                                 psd.material_over_shape or psd.effects_baked.
    QUALITY_NEEDS_REVIEW         the delivery declares quality_status != "pass"
                                 (a declared negative is believed; a declared pass is not
                                 needed and not trusted).
    SPRITE_QA_FAILED             ui_kit sprites without bound, reviewed QA entries.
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
        review = {}
        for lay, r in layouts.items():
            below = r.get("below_floor") or r.get("reported_below_floor")
            if not r.get("fidelity_measured") or below:
                codes.append("PSD_FIDELITY_NOT_VERIFIED")
            if below:
                codes.append("COMPONENT_BELOW_FLOOR")
            if r.get("needs_review"):
                review[lay] = r["needs_review"]
            if not r.get("editability_verified"):
                codes.append("PSD_EDITABILITY_NOT_VERIFIED")
            _fidelity_codes(r, codes)
            _trial_codes(r, codes)
            _binding_codes(r, codes)
            if r.get("hash") == "stale":
                codes.append("PSD_HASH_MISMATCH")
            if ctx.kit and r.get("delivered_file") is None:
                codes.append("DELIVERED_FILE_MISSING")
            if r.get("static_failures"):
                codes.append("PSD_STATIC_CHECK_FAILED")
        if review:
            details["needs_review"] = review
            if params.get("block_on_review"):
                codes.append("FIDELITY_REVIEW_PENDING")
    if _has_sprites(ctx):
        s = P.assess_sprites(ctx)
        details["sprites"] = s
        if not s["report"] or s["missing"] or s["stale"] or s["not_reviewed"]:
            codes.append("SPRITE_QA_FAILED")
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("delivery.background_scope")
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
