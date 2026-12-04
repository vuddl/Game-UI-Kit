"""Data gates: briefs, layouts, approval records and export bookkeeping.

These gates read the OLD skill's schema (briefs/*.json, mockups/*.json,
briefs/mockup/demos.json, export/*_report.json, .gui/state.json; see
rebuild/inventory/raw/F-scripts.md section 6) to catch wrong states in old
kits. The rebuilt skill will have its own schema and the gates will be moved
to it; the rules and thresholds stay.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import GateResult, gate
from ._data_common import (
    clauses,
    context,
    first_path,
    layout_items,
    load_json,
    load_json_opt,
    sha256_file,
    word_re,
)


# ------------------------------------------------- reference roles per source

def _screen_sources(screen: dict) -> list[str]:
    out: list[str] = []
    for f in screen.get("files") or []:
        if isinstance(f, dict):
            p = f.get("path") or f.get("file")
            if p:
                out.append(p)
        elif isinstance(f, str):
            out.append(f)
    for key in ("file", "path", "image", "url"):
        if isinstance(screen.get(key), str) and screen[key]:
            out.append(screen[key])
    for ref in screen.get("function_references") or []:
        if isinstance(ref, dict) and ref.get("file"):
            out.append(ref["file"])
    return out


@gate("data.reference_roles_per_source")
def reference_roles_per_source(spec, params):
    """Each reference source carries its own role; no role stamped on a whole screen (TK-100, TK-104).

    A screen-level `reference_role` is allowed only when every source of that
    screen (files[].path, file, function_references[].file) is a prototype
    capture (path starts with a `capture_prefixes` entry, default "captures/").
    A non-capture source must have its own role in `source_roles` (screen or
    brief level). A non-capture source without a role under a screen-level
    role -> REFERENCE_ROLE_SCREEN_LEVEL; with no role at all -> REFERENCE_ROLE_MISSING.
    """
    brief = load_json(first_path(spec["path"]))
    prefixes = tuple(params.get("capture_prefixes", ["captures/"]))
    brief_roles = brief.get("source_roles") if isinstance(brief.get("source_roles"), dict) else {}
    role_paths = {str(v) for v in brief_roles.values()} | set(brief_roles)

    screens = [s for s in brief.get("screens") or [] if isinstance(s, dict)]
    screens += [s for s in brief.get("prototype") or [] if isinstance(s, dict)]
    screen_level, no_role = [], []
    for s in screens:
        roles = s.get("source_roles") if isinstance(s.get("source_roles"), dict) else {}
        covered = role_paths | {str(v) for v in roles.values()} | set(roles)
        sources = _screen_sources(s)
        unroled = [p for p in sources if not p.startswith(prefixes) and p not in covered]
        if not unroled:
            continue
        entry = {"screen": s.get("screen"), "sources_without_role": unroled}
        if s.get("reference_role"):
            entry["screen_role"] = s["reference_role"]
            screen_level.append(entry)
        else:
            no_role.append(entry)
    codes = []
    if screen_level:
        codes.append("REFERENCE_ROLE_SCREEN_LEVEL")
    if no_role:
        codes.append("REFERENCE_ROLE_MISSING")
    if codes:
        return GateResult.failed(*codes, screen_level=screen_level, missing=no_role)
    return GateResult.passed(screens=len(screens), brief_source_roles=len(brief_roles))


# --------------------------------------------------- export quality report (N9)

def _numeric_scores(fid: dict) -> dict[str, float]:
    """Per-region similarity scores in a fidelity record (whole-screen excluded)."""
    scores: dict[str, float] = {}
    if not isinstance(fid, dict):
        return scores
    regions = fid.get("regions")
    if isinstance(regions, dict):
        for k, v in regions.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and "full" not in k:
                scores[k] = float(v)
    for k, v in fid.items():
        if (
            isinstance(v, (int, float))
            and not isinstance(v, bool)
            and "ssim" in k
            and "full" not in k
            and 0.0 <= v <= 1.0
        ):
            scores[k] = float(v)
    return scores


@gate("data.export_quality_report")
def export_quality_report(spec, params):
    """Quality check always runs; an export is not complete without its QA record (N9, N6).

    There is no `quality_required` switch any more. When the export run is
    marked done (.gui/state.json runs.export.status == "done"), every layout of
    the latest export (export/delivery_report.json layouts, else
    briefs/export.json layouts) needs per-region similarity scores in
    export/psd_report.json[<layout>].fidelity or export/fidelity_report.json[<layout>]
    (whole-screen scores do not count).
    - no scores for a delivered layout -> EXPORT_QA_MISSING
    - a score < floor (0.80) -> EXPORT_QA_BELOW_FLOOR
    - QA source sha differs from the export source sha -> EXPORT_QA_WRONG_SOURCE
    Scores in [0.80, 0.95) pass but are listed under needs_review. An export
    not marked done passes (work in progress), with the same measures reported.
    """
    kit = first_path(spec["path"])
    floor = float(params.get("floor", 0.80))
    review = float(params.get("review", 0.95))
    state = load_json_opt(kit / ".gui" / "state.json") or {}
    run = ((state.get("runs") or {}).get("export")) or {}
    claimed_done = run.get("status") == "done"

    brief = load_json_opt(kit / "briefs" / "export.json") or {}
    delivery = load_json_opt(kit / "export" / "delivery_report.json") or {}
    layouts = list(delivery.get("layouts") or brief.get("layouts") or [])
    psd_report = load_json_opt(kit / "export" / "psd_report.json") or {}
    fid_report = load_json_opt(kit / "export" / "fidelity_report.json") or {}
    source_sha = {
        s.get("layout"): s.get("sha256")
        for s in brief.get("sources") or []
        if isinstance(s, dict) and s.get("layout")
    }

    missing, below, wrong_source, needs_review, measures = [], [], [], [], {}
    for stem in layouts:
        records = [r for r in ((psd_report.get(stem) or {}).get("fidelity"), fid_report.get(stem)) if isinstance(r, dict)]
        scores: dict[str, float] = {}
        for r in records:
            scores.update(_numeric_scores(r))
            qa_src = r.get("source_sha256") or r.get("target_sha256")
            if qa_src and source_sha.get(stem) and qa_src != source_sha[stem]:
                wrong_source.append(stem)
        measures[stem] = scores
        if not scores:
            missing.append(stem)
            continue
        low = {k: v for k, v in scores.items() if v < floor}
        if low:
            below.append({stem: low})
        elif min(scores.values()) < review:
            needs_review.append(stem)

    details = {
        "export_status": run.get("status"),
        "layouts": layouts,
        "scores": measures,
        "needs_review": needs_review,
    }
    if not layouts and claimed_done:
        return GateResult.failed("EXPORT_QA_MISSING", note="export done but no exported layouts recorded", **details)
    if not claimed_done:
        return GateResult.passed(note="export not marked done", missing=missing, below_floor=below, **details)
    codes = []
    if missing:
        codes.append("EXPORT_QA_MISSING")
    if below:
        codes.append("EXPORT_QA_BELOW_FLOOR")
    if wrong_source:
        codes.append("EXPORT_QA_WRONG_SOURCE")
    if codes:
        return GateResult.failed(*codes, missing=missing, below_floor=below, wrong_source=wrong_source, **details)
    return GateResult.passed(**details)


# ------------------------------------------------------ canvas matches setup

@gate("data.canvas_matches_setup")
def canvas_matches_setup(spec, params):
    """Layout canvas equals the setup canvas, unless an export source justifies it (TK-052, N12).

    Missing `size` -> CANVAS_SIZE_MISSING (no silent 1920x1080 default).
    size != setup.size -> CANVAS_SIZE_MISMATCH, except when the export brief
    (input context `export`) records a source for this layout stem with that
    exact size AND the source image (context `source_image`) measures that size
    and matches the recorded sha256 (N12). Recorded but unmeasurable ->
    CANVAS_SOURCE_UNVERIFIED.
    """
    layout_path = first_path(spec["path"])
    layout = load_json(layout_path)
    setup_path = context(spec, "setup")
    if setup_path is None:
        return GateResult.failed("SETUP_MISSING")
    setup = load_json(setup_path)
    setup_size = setup.get("size")
    size = layout.get("size")
    details = {"layout_size": size, "setup_size": setup_size, "orientation": setup.get("orientation")}
    if not (isinstance(size, list) and len(size) == 2):
        return GateResult.failed("CANVAS_SIZE_MISSING", **details)
    if not (isinstance(setup_size, list) and len(setup_size) == 2):
        return GateResult.failed("SETUP_SIZE_MISSING", **details)
    if list(size) == list(setup_size):
        return GateResult.passed(**details)

    stem = layout_path.stem
    export_path = context(spec, "export")
    export = load_json_opt(export_path) if export_path else None
    record = None
    for s in (export or {}).get("sources") or []:
        if isinstance(s, dict) and s.get("layout") == stem:
            record = s
    if record is None or list(record.get("size") or []) != list(size):
        return GateResult.failed("CANVAS_SIZE_MISMATCH", export_source=record, **details)

    img_path = context(spec, "source_image")
    if img_path is None or not img_path.is_file():
        return GateResult.failed("CANVAS_SOURCE_UNVERIFIED", export_source=record, **details)
    from PIL import Image

    with Image.open(img_path) as im:
        measured = list(im.size)
    actual_sha = sha256_file(img_path)
    details.update(export_source=record, measured_source_size=measured, source_sha256=actual_sha)
    if measured != list(size) or (record.get("sha256") and record["sha256"] != actual_sha):
        return GateResult.failed("CANVAS_SOURCE_MISMATCH", **details)
    return GateResult.passed(justified_by="export source image (N12)", **details)


# ----------------------------------------------------------- approval record

_APPROVAL_WORDS = re.compile(r"\b(approved|approve|locked|lock)\b|chốt|duyệt", re.IGNORECASE)
_NEGATION = re.compile(r"\b(not|no|un|chưa|không)\b\s*(yet\s*)?(approved|chốt|duyệt)", re.IGNORECASE)


def _approval_claims(kit: Path, screen: str) -> list[str]:
    state = load_json_opt(kit / ".gui" / "state.json") or {}
    out = []
    pat = word_re(screen)
    for name, run in (state.get("runs") or {}).items():
        for clause in clauses(str((run or {}).get("step", ""))):
            low = clause.lower()
            if pat.search(low) and _APPROVAL_WORDS.search(clause) and not _NEGATION.search(clause):
                out.append(f"{name}: {clause}")
    return out


@gate("data.approval_record")
def approval_record(spec, params):
    """An approved screen has one consistent, verifiable approval record (QT-150, N11).

    Kit input, params.screen. Reads briefs/mockup/demos.json, briefs/mockup/<screen>.json,
    mockups/confirmed.json, style/approvals/<screen>/; images under input
    context `image_root` (default: the kit).
    - approved image missing / sha256 differs -> APPROVED_IMAGE_MISSING / APPROVED_IMAGE_HASH_MISMATCH
    - snapshot missing or not that sha -> APPROVAL_SNAPSHOT_MISSING
    - verified approval but status != "approved" -> APPROVAL_STATUS_CONFLICT (N11, blocking)
    - status "approved" without approved image/sha -> APPROVAL_RECORD_MISSING
    - brief of the screen lacks approved_concept/approved_sha256 -> APPROVED_CONCEPT_LOST;
      differs -> APPROVED_CONCEPT_MISMATCH
    - state steps claim the screen approved/locked but no record exists
      (demos approval, confirmed.json entry with matching hash, approvals snapshot)
      -> APPROVAL_RECORD_MISSING
    - confirmed.json hash differs from the file -> CONFIRMED_HASH_STALE
    """
    kit = first_path(spec["path"])
    screen = params["screen"]
    image_root = context(spec, "image_root") or kit
    codes: list[str] = []
    details: dict = {"screen": screen}

    def add(code: str) -> None:
        if code not in codes:
            codes.append(code)

    demos = load_json_opt(kit / "briefs" / "mockup" / "demos.json") or {}
    entry = next(
        (s for s in demos.get("screens") or [] if isinstance(s, dict) and s.get("screen") == screen),
        None,
    )
    has_record = False
    verified = False
    if entry:
        details["status"] = entry.get("status")
        demo, sha = entry.get("approved_demo"), entry.get("approved_sha256")
        if demo and sha:
            has_record = True
            img = image_root / demo
            if not img.is_file():
                add("APPROVED_IMAGE_MISSING")
            else:
                actual = sha256_file(img)
                details["approved_image_sha256"] = actual
                if actual != sha:
                    add("APPROVED_IMAGE_HASH_MISMATCH")
                else:
                    verified = True
            snap = entry.get("approval_snapshot")
            snap_ok = bool(snap) and (image_root / snap).is_file() and sha256_file(image_root / snap) == sha
            details["snapshot_ok"] = snap_ok
            if not snap_ok:
                add("APPROVAL_SNAPSHOT_MISSING")
            if verified and entry.get("status") != "approved":
                add("APPROVAL_STATUS_CONFLICT")
        elif entry.get("status") == "approved":
            add("APPROVAL_RECORD_MISSING")

        brief = load_json_opt(kit / "briefs" / "mockup" / f"{screen}.json")
        if brief is not None and demo and sha:
            if not brief.get("approved_concept") or not brief.get("approved_sha256"):
                add("APPROVED_CONCEPT_LOST")
            elif brief["approved_concept"] != demo or brief["approved_sha256"] != sha:
                add("APPROVED_CONCEPT_MISMATCH")

    confirmed = load_json_opt(kit / "mockups" / "confirmed.json") or {}
    for section in ("wireframe", "screens"):
        rec = (confirmed.get(section) or {}).get(screen)
        if not isinstance(rec, dict):
            continue
        layout = rec.get("layout")
        candidates = [kit / d / f"{layout}.json" for d in ("wireframes", "mockups")]
        target = next((p for p in candidates if p.is_file()), None)
        if target is not None and sha256_file(target) == rec.get("hash"):
            has_record = True
        else:
            add("CONFIRMED_HASH_STALE")

    snaps_dir = image_root / "style" / "approvals" / screen
    if snaps_dir.is_dir() and any(snaps_dir.iterdir()):
        has_record = True

    claims = _approval_claims(kit, screen)
    details["claims"] = claims
    if claims and not has_record:
        add("APPROVAL_RECORD_MISSING")

    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)


# --------------------------------------------- wireframe kept apart (Q5, G1)

@gate("data.wireframe_path_separate")
def wireframe_path_separate(spec, params):
    """Wireframe layouts live in their own folder and are never overwritten (Q5, G1).

    - a layout in mockup_dir ("mockups/") with any item keyed by
      wireframe_item_key ("wf") -> WIREFRAME_IN_MOCKUPS_DIR
    - a confirmed wireframe (mockups/confirmed.json "wireframe") whose file now
      hashes differently -> WIREFRAME_LAYOUT_OVERWRITTEN; whose file sits in
      mockup_dir -> WIREFRAME_IN_MOCKUPS_DIR; missing -> WIREFRAME_LAYOUT_MISSING
    """
    kit = first_path(spec["path"])
    wf_dir = kit / params.get("wireframe_dir", "wireframes/").strip("/")
    mk_dir = kit / params.get("mockup_dir", "mockups/").strip("/")
    key = params.get("wireframe_item_key", "wf")

    codes: list[str] = []
    in_mockups = {}
    if mk_dir.is_dir():
        for f in sorted(mk_dir.glob("*.json")):
            data = load_json_opt(f)
            items = layout_items(data) if isinstance(data, dict) else []
            wf = [i for i in items if key in i]
            if wf:
                in_mockups[f.name] = f"{len(wf)}/{len(items)}"
    if in_mockups:
        codes.append("WIREFRAME_IN_MOCKUPS_DIR")

    overwritten, missing = {}, []
    confirmed = load_json_opt(mk_dir / "confirmed.json") or load_json_opt(wf_dir / "confirmed.json") or {}
    for screen, rec in (confirmed.get("wireframe") or {}).items():
        if not isinstance(rec, dict):
            continue
        stem = rec.get("layout")
        path = next((p for p in (wf_dir / f"{stem}.json", mk_dir / f"{stem}.json") if p.is_file()), None)
        if path is None:
            missing.append(stem)
            continue
        if path.parent == mk_dir and "WIREFRAME_IN_MOCKUPS_DIR" not in codes:
            codes.append("WIREFRAME_IN_MOCKUPS_DIR")
        actual = sha256_file(path)
        if actual != rec.get("hash"):
            overwritten[stem] = {"recorded": rec.get("hash"), "actual": actual}
    if overwritten:
        codes.append("WIREFRAME_LAYOUT_OVERWRITTEN")
    if missing:
        codes.append("WIREFRAME_LAYOUT_MISSING")
    details = {"wireframe_items_in_mockups": in_mockups, "overwritten": overwritten, "missing": missing}
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)


# ----------------------------------------------------- export key consistent

_DEFAULT_ARTIFACTS = [
    "briefs/export.json:layouts",
    "export/psd_report.json:keys",
    "export/delivery_report.json:layouts",
    "export/delivery_report.json:fidelity.keys",
    "export/fidelity_report.json:keys",
]


def _select(data, selector: str):
    parts = selector.split(".")
    cur = data
    for part in parts:
        if part == "keys":
            return list(cur.keys()) if isinstance(cur, dict) else None
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    if isinstance(cur, list):
        return [c for c in cur if isinstance(c, str)]
    return None


@gate("data.export_key_consistent")
def export_key_consistent(spec, params):
    """Every export artifact is keyed by the same layout stem (SX-127, G10).

    The reference set is the first artifact (briefs/export.json layouts).
    Each other artifact "<file>:<selector>" (selector: a list field, or
    `keys` / `a.b.keys` for dict keys) must use only stems from that set ->
    else EXPORT_KEY_MISMATCH. Each stem must have a layout file
    mockups/<stem>.json -> else EXPORT_LAYOUT_MISSING. Absent files are skipped.
    """
    kit = first_path(spec["path"])
    specs = params.get("artifacts") or _DEFAULT_ARTIFACTS
    seen: dict[str, list[str]] = {}
    for item in specs:
        file, _, selector = item.partition(":")
        data = load_json_opt(kit / file)
        if data is None:
            continue
        keys = _select(data, selector or "keys")
        if keys is not None:
            seen[item] = keys
    if not seen:
        return GateResult.failed("EXPORT_RECORD_MISSING", artifacts=specs)
    ref_name = next(iter(seen))
    ref = set(seen[ref_name])
    mismatched = {k: sorted(set(v) - ref) for k, v in seen.items() if set(v) - ref}
    missing_layouts = sorted(s for s in ref if not (kit / "mockups" / f"{s}.json").is_file())
    codes = []
    if mismatched:
        codes.append("EXPORT_KEY_MISMATCH")
    if missing_layouts:
        codes.append("EXPORT_LAYOUT_MISSING")
    details = {"reference": ref_name, "stems": sorted(ref), "foreign_keys": mismatched, "missing_layouts": missing_layouts}
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)
