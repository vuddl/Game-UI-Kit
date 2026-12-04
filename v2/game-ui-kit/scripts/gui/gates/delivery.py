"""Delivery gates: nothing is packaged without measured QA evidence.

Inputs: a kit directory, or a report JSON (psd_report, delivery_report, or a
{brief, delivery_report} bundle) plus optional spec["context"] reports
(psd_report, delivery_report, brief, fidelity_report, sprite_report).
Self-declared flags (verified, structure_verified, fidelity_verified,
editability_verified, threshold_95_met, quality_required, a trial's "ok") are
never accepted as proof; they are echoed in details.ignored_flags.
N9: quality checks always run; there is no opt-in flag.
"""

from __future__ import annotations

from . import GateResult, gate
from . import _psd_checks as C
from . import _psd_delivery as P
from . import _psd_doc as D


def _has_psd(ctx: P.Ctx) -> bool:
    return any(f in P.PSD_FORMATS for f in ctx.formats) or bool(ctx.psd_report)


def _has_sprites(ctx: P.Ctx) -> bool:
    return any(f in P.SPRITE_FORMATS for f in ctx.formats)


# ---------------------------------------------------------------------------
@gate("delivery.qa_evidence")
def qa_evidence(spec, params):
    """N9 / SX-049 / SX-143: every delivered item is backed by a real QA report.

    PSD formats: each delivered layout needs a psd_report entry with per-component
    fidelity numbers and at least one measured edit trial (region ΔE or OCR of the
    new text); in kit mode the entry's psd_sha256 must equal the delivered file.
    ui_kit: export/sprite_quality_report.json with an entry per delivered sprite,
    bound to its current pixels, with a recorded visual review.
    QA_REPORT_MISSING   no report for a delivered format
    QA_ENTRY_MISSING    a delivered layout/sprite has no report entry
    QA_EVIDENCE_MISSING an entry lacks measured fidelity or editability evidence
                        (flags like verified:true do not count)
    QA_STALE            report hash differs from the delivered file
    DELIVERED_FILE_MISSING  kit lists a delivered PSD that is not on disk
    """
    ctx = P.Ctx(spec, params)
    codes, details = [], {"formats": ctx.formats, "ignored_flags": ctx.ignored_flags()}
    if not ctx.formats and not ctx.psd_report:
        return GateResult.failed("QA_REPORT_MISSING", note="no formats and no report found", **details)
    if _has_psd(ctx):
        if not ctx.psd_report:
            codes.append("QA_REPORT_MISSING")
        params = {**params, "static_checks": False}
        layouts = P.assess_psd(ctx, params)
        details["psd"] = layouts
        for lay, r in layouts.items():
            if not r["report_entry"]:
                codes.append("QA_ENTRY_MISSING")
            if not r["component_metrics"] or not r["edit_trials"]:
                codes.append("QA_EVIDENCE_MISSING")
            if r.get("hash_match") is False:
                codes.append("QA_STALE")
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
def quality_gate(spec, params):
    """K2 / SX-136 / SX-143: block packaging until PSD quality is measured and met.

    Per delivered layout:
    PSD_FIDELITY_NOT_VERIFIED    no per-component fidelity numbers, or a component
                                 below floor (N6: 0.80; also COMPONENT_BELOW_FLOOR).
                                 floor..0.95 is listed as needs_review (gate stays ok
                                 unless params.block_on_review).
    PSD_EDITABILITY_NOT_VERIFIED no measured edit trial (region ΔE >= min_region_delta_e,
                                 default 10, or OCR reads the new text). The real
                                 trial needs Photoshop; until its report exists the
                                 delivery is blocked.
    EDIT_TRIAL_MISMATCH          kit mode: re-measured ΔE from the trial's before/after
                                 renders is below threshold or differs from the report.
    PSD_HASH_MISMATCH            kit mode: report psd_sha256 != delivered file.
    PSD_STATIC_CHECK_FAILED      kit mode: delivered PSD fails psd.hidden_editable_text,
                                 psd.material_over_shape or psd.effects_baked.
    QUALITY_NEEDS_REVIEW         the delivery declares quality_status != "pass"
                                 (a declared negative is believed; a declared pass is not
                                 needed and not trusted).
    SPRITE_QA_FAILED             ui_kit sprites without bound, reviewed QA entries.
    """
    ctx = P.Ctx(spec, params)
    min_de = float(params.get("min_region_delta_e", 10.0))
    codes, details = [], {"formats": ctx.formats, "ignored_flags": ctx.ignored_flags()}
    status = ctx.quality_status()
    details["quality_status"] = status
    if status is not None and status != "pass":
        codes.append("QUALITY_NEEDS_REVIEW")
    if _has_psd(ctx):
        layouts = P.assess_psd(ctx, params)
        details["psd"] = layouts
        review = {}
        for lay, r in layouts.items():
            if not r["component_metrics"] or r.get("below_floor"):
                codes.append("PSD_FIDELITY_NOT_VERIFIED")
            if r.get("below_floor"):
                codes.append("COMPONENT_BELOW_FLOOR")
            if r.get("needs_review"):
                review[lay] = r["needs_review"]
            if not r["edit_trials"]:
                codes.append("PSD_EDITABILITY_NOT_VERIFIED")
            for m in r.get("edit_remeasured", []):
                if "measured_delta_e" not in m or m["measured_delta_e"] < min_de:
                    codes.append("EDIT_TRIAL_MISMATCH")
            if r.get("hash_match") is False:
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
    if not _has_psd(ctx) and not _has_sprites(ctx):
        details["note"] = "no PSD or ui_kit format in this delivery"
    codes = list(dict.fromkeys(codes))
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


# ---------------------------------------------------------------------------
@gate("delivery.background_scope")
def background_scope(spec, params):
    """SX-088: when the export brief chose background "redraw", the delivered PSDs
    must not keep the scene as a full-canvas raster.

    Kit mode measures each delivered PSD: a visible pixel layer or raster Smart
    Object (embedded PSB counted as raster only if it holds one) covering
    >= background_min_canvas_ratio (0.9) of the canvas = BACKGROUND_REDRAW_INCOMPLETE.
    A report that declares background_redraw_complete=false is believed (same code);
    a declared true without a PSD to measure is BACKGROUND_REDRAW_UNVERIFIED.
    Choice "image" (or none) passes: keeping the image is what was asked.
    N5: an upscaled Smart Object is not an error here.
    """
    ctx = P.Ctx(spec, params)
    choice = ctx.background_choice()
    declared = (ctx.delivery or {}).get("background_redraw_complete")
    details = {"background_choice": choice, "declared_complete": declared}
    if choice != "redraw":
        return GateResult.passed(**details)
    ratio = float(params.get("background_min_canvas_ratio", 0.9))
    codes = []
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
