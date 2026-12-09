"""The approvals a run stands on, rebuilt from KIT FACTS (review 4, A1).

Nothing here is read from the state: `.gui/state.json` can be edited by hand,
so "stage plan_review is passed" proves nothing. For every review stage the
list of ledger records that must be in force is derived from the files the
stage is about (the brief, the plan, the manifest, the assemble report), and
data.approval_signed then looks for them in the signed book.

    brief             the export_brief line of this run for the brief on disk (A2),
                      plus one export_source / demo line per source (gate default mode)
    plan_review       the plan as it is on disk now, and each of its layouts
    nineslice_review  every element the manifest holds a 9-slice for
    sprite_review     the sprite set, each assembled screen, each component to look at
    psd_review        each screen PSD with components to look at, and each of them (export/psd_qa.json)

Used by `export next` (a review stage the state calls passed is opened again
when its records are not in force), by `export package` and by `export done`
(every stage, whatever the state says).
"""

from __future__ import annotations

from ..kit import paths
from ..kit.errors import GuiError
from ..runner import approval as A
from ..state import stages as S
from . import reviews

STAGES = ("brief", "plan_review", "nineslice_review", "sprite_review", "psd_review")


def of_stage(kit: paths.Kit, run: dict, stage: str) -> tuple[list[dict] | None, str | None]:
    """(require list, None) for a stage, ([], None) when the stage has nothing to approve,
    (None, reason) when the files it is about are missing or unreadable (nothing can be proven)."""
    try:
        if stage == "brief":
            return A.brief_require(kit, run), None
        if stage == "plan_review":                         # signed for this plan, or carried (reviews.plan_carry)
            return reviews.plan_decision(kit, run)["require"], None
        if stage == "nineslice_review":
            return reviews._require(reviews.nine_subjects(kit, run)), None
        if stage == "sprite_review":
            return reviews._require(reviews.sprite_subjects(kit, run)), None
        if stage == "psd_review":
            return reviews._require(reviews.psd_subjects(kit, run)), None
    except (GuiError, ValueError, KeyError, TypeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    return [], None


def check_stage(kit: paths.Kit, run: dict, stage: str) -> dict:
    """{"ok", "codes", "require", "approval_ids", "reason"} of one review stage, from facts and the ledger."""
    require, reason = of_stage(kit, run, stage)
    if require is None:
        return {"ok": False, "codes": ["APPROVAL_FACTS_MISSING"], "require": [], "approval_ids": [], "reason": reason}
    results = []
    if stage == "brief":
        results.append(A.check(kit))                       # every source of the brief
    if require:
        results.append(A.check(kit, require))
    codes = [c for r in results for c in r.codes]
    ids = [c["approval_id"] for r in results for c in r.details.get("checked") or [] if c.get("approval_id")]
    return {"ok": all(r.ok for r in results), "codes": list(dict.fromkeys(codes)), "require": require,
            "approval_ids": list(dict.fromkeys(ids)), "reason": None, "results": results}


def for_delivery(kit: paths.Kit, run: dict) -> list[dict]:
    """One row per review stage of the export: what a delivery must have, whatever the state says."""
    rows = []
    for stage in STAGES:
        row = check_stage(kit, run, stage)
        row["stage"] = stage
        if stage in ("nineslice_review", "psd_review") and row["ok"] and not row["require"]:
            row["skipped"] = True                          # no stretchable sprite / no PSD component to look at
        rows.append(row)
    return rows


def lost(kit: paths.Kit, run: dict) -> dict | None:
    """The first review stage the state calls done whose approvals are NOT in force:
    {"stage", "codes", "reason"}. `skipped` is a claim too (nineslice_review with 9-slices to approve)."""
    stages = run.get("stages") or {}
    for stage in S.REVIEW_STAGES:
        status = (stages.get(stage) or {}).get("status")
        if stage not in STAGES or status not in ("passed", "skipped"):
            continue
        if status == "passed" and S.changed_files(kit.root, stages[stage]):
            continue                                       # its files changed: the stale marking reopens it
        row = check_stage(kit, run, stage)
        if status == "skipped":
            # Luồng (08/12): a merged run answers its 9-slices on the sprite page; they are proven there
            if stage == "nineslice_review" and row["require"] and not reviews.nine_merged(run):
                return {"stage": stage, "codes": ["REVIEW_SKIPPED_WITH_SUBJECTS"], "reason": "có 9-slice chưa duyệt"}
            continue
        if not row["ok"]:
            return {"stage": stage, "codes": row["codes"], "reason": row["reason"]}
    return None
