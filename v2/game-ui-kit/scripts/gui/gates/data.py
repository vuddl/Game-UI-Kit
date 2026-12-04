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
from ._params import typed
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
@typed(capture_prefixes="str_list")
def reference_roles_per_source(spec, params):
    """Each reference source carries its own role; no role stamped on a whole screen (TK-100, TK-104).

    A screen-level `reference_role` is allowed only when every source of that
    screen (files[].path, file, function_references[].file) is a prototype
    capture (path starts with a `capture_prefixes` entry, default "captures/").
    A non-capture source must have its own role in `source_roles` (screen or
    brief level). A non-capture source without a role under a screen-level
    role -> REFERENCE_ROLE_SCREEN_LEVEL; with no role at all -> REFERENCE_ROLE_MISSING.
    A per-screen brief (top-level "screen") is checked as one entry; a brief
    with no screen entry at all -> REFERENCE_SOURCES_MISSING.
    """
    brief = load_json(first_path(spec["path"]))
    prefixes = tuple(params.get("capture_prefixes", ["captures/"]))
    brief_roles = brief.get("source_roles") if isinstance(brief.get("source_roles"), dict) else {}
    role_paths = {str(v) for v in brief_roles.values()} | set(brief_roles)

    screens = [s for s in brief.get("screens") or [] if isinstance(s, dict)]
    screens += [s for s in brief.get("prototype") or [] if isinstance(s, dict)]
    if not screens and isinstance(brief.get("screen"), str):
        screens = [brief]  # a per-screen brief (briefs/mockup/<screen>.json) is its own entry
    if not screens:
        return GateResult.failed("REFERENCE_SOURCES_MISSING", note="brief has no screens/prototype entries to check")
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

_PSD_EXT = (".psd", ".psb")


def _delivered_files(kit: Path, delivery: dict, spec: dict) -> dict[str, list[str]]:
    """Delivered files by source: on disk under export/delivery, listed in the
    delivery report, and (fixtures without the large files) a listing given as
    input context `delivery_listing` ({"files": [path | {"path": ...}]})."""
    out: dict[str, list[str]] = {}
    d = kit / "export" / "delivery"
    if d.is_dir():
        out["disk"] = sorted(str(p.relative_to(kit)).replace("\\", "/") for p in d.rglob("*") if p.is_file())
    mounted = sorted(str(k).replace("\\", "/") for k, v in (spec.get("context") or {}).items()
                     if str(k).replace("\\", "/").startswith("export/delivery/") and v is not None and Path(v).is_file())
    if mounted:
        out["mounted"] = mounted
    listed = [f for f in delivery.get("files") or [] if isinstance(f, str)]
    if listed:
        out["delivery_report"] = listed
    listing_path = context(spec, "delivery_listing")
    if listing_path is not None:
        listing = load_json_opt(listing_path) or {}
        files = listing.get("files") if isinstance(listing, dict) else listing
        names = [f.get("path") if isinstance(f, dict) else f for f in files or []]
        out["listing"] = [n for n in names if isinstance(n, str)]
    return out


def _ignored_numbers(block, prefix: str = "") -> list[str]:
    """Numeric similarity-like fields of a fidelity block that are not per component."""
    out: list[str] = []
    if not isinstance(block, dict):
        return out
    for k, v in block.items():
        if k == "components":
            continue
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0.0 <= v <= 1.0:
            out.append(prefix + str(k))
        elif isinstance(v, dict):
            out += _ignored_numbers(v, f"{prefix}{k}.")
    return out


@gate("data.export_quality_report")
@typed(qa_sources="str_list", not_counted="str_list", formats="str_list")
def export_quality_report(spec, params):
    """Every delivered screen has QA that delivery.quality_gate accepts (N9, N6).

    S3 (review 3): one definition of a valid QA report. When anything is
    delivered, this gate runs delivery.quality_gate itself on the same kit
    (same reports, same file mounts; floor/review passed as floor/review_below)
    and passes exactly when it passes. The codes below only say, in export
    terms, why it failed; details.delivery_quality_gate holds the delivery
    codes. A kit without a `components` block that quality_gate accepts
    (components are optional there) passes here; a format quality_gate
    cannot check (unity, zip...) fails here too.

    Delivered = a file exists under export/delivery (or is mounted there), or
    the delivery report (or input context `delivery_listing`, an export-only
    input for fixtures without the large files) lists one; the run status in
    .gui/state.json does not matter. Reports are read as delivery reads them
    (kit files, overridden by context psd_report / delivery_report /
    fidelity_report / brief).
    When quality_gate fails:
    - a delivered layout with no per-component numbers in any report
      (`_psd_evidence.component_scores`) -> EXPORT_QA_MISSING
    - a reported or measured component < floor (0.80) -> EXPORT_QA_BELOW_FLOOR
    - QA target sha differs from the export source sha -> EXPORT_QA_WRONG_SOURCE
    - the delivered PSD is not in the kit (only listed) -> EXPORT_QA_UNVERIFIABLE
    - reported numbers disagree with the measurement or name components the
      PSD does not have -> EXPORT_QA_MISMATCH
    - always -> EXPORT_QA_UNVERIFIED (the delivery is not verified)
    Whole-screen numbers, `ui_region_ssim` and `regions` never count as
    per-component QA; they are listed under details.ignored_numbers.
    A delivered layout listed only (delivery_listing / delivery_report.files)
    and not in the kit fails in both gates (delivery: DELIVERED_FILE_MISSING).
    Nothing delivered: run marked done -> EXPORT_DELIVERY_MISSING; otherwise
    pass (no export yet: there is no delivery for quality_gate to judge).
    """
    from . import _psd_delivery as P
    from . import delivery as DG
    from ._psd_evidence import component_scores, find_for_layout

    kit = first_path(spec["path"])
    floor = float(params.get("floor", 0.80))
    review = float(params.get("review", 0.95))
    state = load_json_opt(kit / ".gui" / "state.json") or {}
    run = ((state.get("runs") or {}).get("export")) or {}

    # the same report sources as the delivery gates
    dspec = {"path": kit, "context": dict(spec.get("context") or {})}
    ctx = P.Ctx(dspec, {})
    brief = ctx.brief if isinstance(ctx.brief, dict) else {}
    delivery = ctx.delivery if isinstance(ctx.delivery, dict) else {}
    psd_report = ctx.psd_report if isinstance(ctx.psd_report, dict) else {}
    fid_report = ctx.fidelity_report if isinstance(ctx.fidelity_report, dict) else {}
    delivery_fid = delivery.get("fidelity") if isinstance(delivery.get("fidelity"), dict) else {}

    by_source = _delivered_files(kit, delivery, spec)
    files = sorted({f for fs in by_source.values() for f in fs})
    layouts = list(dict.fromkeys(Path(f).stem for f in files if f.lower().endswith(_PSD_EXT)))
    if files:
        layouts += [str(x) for x in delivery.get("layouts") or [] if str(x) not in layouts]

    source_sha = {
        s.get("layout"): s.get("sha256")
        for s in brief.get("sources") or []
        if isinstance(s, dict) and s.get("layout")
    }

    def public(d: dict) -> dict:
        return {k: v for k, v in d.items() if not str(k).startswith("_")} if isinstance(d, dict) else {}

    missing, below, wrong_source, needs_review, measures, ignored = [], [], [], [], {}, {}
    for stem in layouts:
        entry = find_for_layout(public(psd_report), stem)
        blocks = {
            "psd_report": entry.get("fidelity") if isinstance(entry, dict) else None,
            "fidelity_report": find_for_layout(public(fid_report), stem),
            "delivery_report.fidelity": find_for_layout(public(delivery_fid), stem),
        }
        scores: dict[str, float] = {}
        for src, block in blocks.items():
            if not isinstance(block, dict):
                continue
            comp = component_scores(block)
            if comp:
                for k, v in comp.items():
                    scores[k] = min(v, scores.get(k, v))
            skipped = _ignored_numbers(block)
            if skipped:
                ignored.setdefault(stem, {})[src] = skipped
            qa_src = block.get("source_sha256") or block.get("target_sha256")
            if qa_src and source_sha.get(stem) and qa_src != source_sha[stem] and stem not in wrong_source:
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
        "delivered_files": by_source,
        "layouts": layouts,
        "component_scores": measures,
        "ignored_numbers": ignored,
        "needs_review": needs_review,
    }
    if not files:
        if run.get("status") == "done":
            return GateResult.failed("EXPORT_DELIVERY_MISSING", note="export marked done but nothing delivered", **details)
        return GateResult.passed(note="nothing delivered yet", **details)

    qg = DG.quality_gate(dspec, {"floor": floor, "review_below": review})
    details["delivery_quality_gate"] = {"ok": qg.ok, "codes": qg.codes}
    unverifiable, mismatch = _measured_qa(qg.details.get("psd") or {}, layouts, below, details)
    if qg.ok and not unverifiable:
        return GateResult.passed(**details)
    codes = []
    if missing:
        codes.append("EXPORT_QA_MISSING")
    if below:
        codes.append("EXPORT_QA_BELOW_FLOOR")
    if wrong_source or "QA_WRONG_SOURCE" in qg.codes:
        codes.append("EXPORT_QA_WRONG_SOURCE")
    if unverifiable:
        codes.append("EXPORT_QA_UNVERIFIABLE")
    codes.append("EXPORT_QA_UNVERIFIED")
    if mismatch:
        codes.append("EXPORT_QA_MISMATCH")
    return GateResult.failed(*codes, missing=missing, below_floor=below, wrong_source=wrong_source,
                             unverifiable=unverifiable, mismatch=mismatch, **details)


def _measured_qa(assessed: dict, layouts: list[str], below: list, details: dict) -> tuple[list, list]:
    """Summarise quality_gate's per-layout assessment (delivery's assess_psd) for
    the delivered layouts: (not in the kit, reported numbers disagreeing)."""
    unverifiable, mismatch, summary = [], [], {}
    for stem in layouts:
        r = assessed.get(stem)
        if r is None:
            r = next((v for k, v in assessed.items() if k == stem or k.startswith(stem + "__")), None)
        if r is None or not r.get("delivered_file"):
            unverifiable.append(stem)
            summary[stem] = {"delivered_file": None}
            continue
        fr = r.get("fidelity") or {}
        summary[stem] = {"fidelity_measured": bool(r.get("fidelity_measured")),
                         "editability_verified": bool(r.get("editability_verified")),
                         "components": fr.get("components"), "below_floor": r.get("below_floor"),
                         "target_approved": fr.get("target_approved"), "hash": r.get("hash"),
                         "trials": [t.get("status") for t in r.get("trials") or []],
                         "component_verdicts": r.get("component_verdicts"),
                         "blocked_components": r.get("blocked_components")}
        if r.get("blocked_components") and stem in details.get("needs_review", []):
            details["needs_review"] = [s for s in details["needs_review"] if s != stem]
        if r.get("below_floor") and not any(stem in b for b in below):
            below.append({stem: r["below_floor"]})
        if fr.get("report_mismatch") or fr.get("unknown_components"):
            mismatch.append(stem)
    details["assessment"] = summary
    return unverifiable, mismatch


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
@typed(screen="str")
def approval_record(spec, params):
    """An approved screen has one consistent, verifiable approval record (QT-150, N11).

    Kit input, params.screen. Without it every screen named in demos.json,
    confirmed.json or style/approvals/ is checked (none found -> PARAMS_MISSING).
    Reads briefs/mockup/demos.json, briefs/mockup/<screen>.json, mockups/confirmed.json, style/approvals/<screen>/; images under input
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
    - a v2 kit (kit.json or approvals/ present): only a signed record of
      approvals/ledger.jsonl approves a screen (review 3, C2). Ledger not
      verifying -> APPROVAL_LEDGER_INVALID; demos.json / style/approvals/ / a
      state step claiming approval without such a record ->
      APPROVAL_RECORD_MISSING; approved image gone / changed since ->
      APPROVED_IMAGE_MISSING / APPROVED_IMAGE_HASH_MISMATCH
    - params.screen that the kit knows nothing about (not in demos.json,
      confirmed.json, style/approvals/, no briefs/mockup/<screen>.json, no state
      claim) -> SCREEN_NOT_FOUND (S6, review 3: never a pass)
    """
    kit = first_path(spec["path"])
    image_root = context(spec, "image_root") or kit
    screen = params.get("screen")
    if screen is not None and not screen:
        return GateResult.failed("PARAMS_INVALID", note="params.screen is empty")
    if screen:
        # S6 (review 3): a screen the kit knows nothing about has no record to
        # check; it is not a pass.
        known = _known_screens(kit, image_root)
        brief = kit / "briefs" / "mockup" / f"{screen}.json"
        if screen not in known and not brief.is_file() and not _approval_claims(kit, str(screen)):
            return GateResult.failed("SCREEN_NOT_FOUND", screen=screen, known_screens=known)
        codes, details = _approval_one(kit, image_root, str(screen))
        return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)

    screens = _known_screens(kit, image_root)
    if not screens:
        return GateResult.failed("PARAMS_MISSING", note="no params.screen and no screen found in the kit records")
    per_screen, all_codes = {}, []
    for name in screens:
        codes, details = _approval_one(kit, image_root, name)
        per_screen[name] = {"codes": codes, **details}
        all_codes += [c for c in codes if c not in all_codes]
    if all_codes:
        return GateResult.failed(*all_codes, screens=per_screen)
    return GateResult.passed(screens=per_screen)


def _ledger_kit(kit: Path) -> bool:
    """A v2 kit (kit.json or approvals/): approval is proven only by the signed
    ledger (review 3, C2). Old kits of the corpus keep the old reader."""
    from ..ask import approvals as AP

    return AP.is_ledger_kit(kit)


def _known_screens(kit: Path, image_root: Path) -> list[str]:
    names: list[str] = []
    if _ledger_kit(kit):
        from ..ask import approvals as AP

        names += AP.screens(kit)
    demos = load_json_opt(kit / "briefs" / "mockup" / "demos.json") or {}
    names += [s["screen"] for s in demos.get("screens") or [] if isinstance(s, dict) and isinstance(s.get("screen"), str)]
    confirmed = load_json_opt(kit / "mockups" / "confirmed.json") or {}
    for section in ("wireframe", "screens"):
        sec = confirmed.get(section)
        if isinstance(sec, dict):
            names += [str(k) for k in sec]
    approvals = image_root / "style" / "approvals"
    if approvals.is_dir():
        names += [p.name for p in approvals.iterdir() if p.is_dir()]
    return list(dict.fromkeys(names))


def _approval_one_ledger(kit: Path, image_root: Path, screen: str) -> tuple[list[str], dict]:
    """v2 kit: only a signed ledger record approves a screen. A file in
    style/approvals/, an entry in demos.json or a state step claiming approval
    without such a record is APPROVAL_RECORD_MISSING, never an approval."""
    from ..ask import approvals as AP

    codes: list[str] = []
    got = AP.approved_for(kit, screen)
    details: dict = {"screen": screen, "source": "approvals/ledger.jsonl",
                     "approval_ids": [r["id"] for r in got["approved"]]}
    if not got["ok"]:
        details["ledger_codes"] = got["codes"]
        return ["APPROVAL_LEDGER_INVALID"], details
    for rec in got["approved"]:
        for img in rec["approved"]:
            f = kit / img["path"]
            if not f.is_file():
                codes.append("APPROVED_IMAGE_MISSING")
            elif sha256_file(f) != img["sha256"]:
                codes.append("APPROVED_IMAGE_HASH_MISMATCH")
            else:
                details["approved_image_sha256"] = img["sha256"]
    demos = load_json_opt(kit / "briefs" / "mockup" / "demos.json") or {}
    entry = next((s for s in demos.get("screens") or [] if isinstance(s, dict) and s.get("screen") == screen), None)
    snaps_dir = image_root / "style" / "approvals" / screen
    unsigned = []
    if entry and (entry.get("status") == "approved" or entry.get("approved_demo") or entry.get("approved_sha256")):
        unsigned.append("briefs/mockup/demos.json")
    if snaps_dir.is_dir() and any(snaps_dir.iterdir()):
        unsigned.append(f"style/approvals/{screen}/")
    claims = _approval_claims(kit, screen)
    details["claims"] = claims
    if not got["approved"] and (unsigned or claims):
        details["unsigned_records"] = unsigned
        codes.append("APPROVAL_RECORD_MISSING")
    return list(dict.fromkeys(codes)), details


def _approval_one(kit: Path, image_root: Path, screen: str) -> tuple[list[str], dict]:
    if _ledger_kit(kit):
        return _approval_one_ledger(kit, image_root, screen)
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
    return codes, details


# --------------------------------------------- wireframe kept apart (Q5, G1)

@gate("data.wireframe_path_separate")
@typed(wireframe_dir="str", mockup_dir="str", wireframe_item_key="str")
def wireframe_path_separate(spec, params):
    """Wireframe layouts live in their own folder and are never overwritten (Q5, G1).

    - a layout in mockup_dir ("mockups/") with any item keyed by
      wireframe_item_key ("wf") -> WIREFRAME_IN_MOCKUPS_DIR
    - a confirmed wireframe (mockups/confirmed.json "wireframe") whose file now
      hashes differently -> WIREFRAME_LAYOUT_OVERWRITTEN; whose file sits in
      mockup_dir -> WIREFRAME_IN_MOCKUPS_DIR; missing -> WIREFRAME_LAYOUT_MISSING
    - neither folder exists (nothing to inspect) -> WIREFRAME_UNVERIFIED
    """
    kit = first_path(spec["path"])
    wf_dir = kit / params.get("wireframe_dir", "wireframes/").strip("/")
    mk_dir = kit / params.get("mockup_dir", "mockups/").strip("/")
    key = params.get("wireframe_item_key", "wf")
    if not wf_dir.is_dir() and not mk_dir.is_dir():
        return GateResult.failed("WIREFRAME_UNVERIFIED", note="neither the wireframe nor the mockup folder exists",
                                 wireframe_dir=str(wf_dir), mockup_dir=str(mk_dir))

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
@typed(artifacts="str_list")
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
