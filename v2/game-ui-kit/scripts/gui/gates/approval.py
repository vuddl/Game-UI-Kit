"""data.approval_signed: an approval counts only when the user gave it on a
form or review page (review 3, C2; design 01, 4.5).

The approval ledger (approvals/ledger.jsonl) is written by the form / review
server while it handles the browser's submit, signed with a key kept outside
the kit. This gate reads it with gui.ask.approvals and never trusts a file
dropped in a folder, a JSON field or a state step.
"""

from __future__ import annotations

from pathlib import Path

from . import GateResult, gate
from ._data_common import first_path, load_json_opt, sha256_file
from ._params import typed


@gate("data.approval_signed")
@typed(require="list")
def approval_signed(spec, params):
    """The kit's approvals are signed ledger records still matching the files (R3-C2).

    Kit input. Always checks the whole ledger:
    - kit without kit.json / approvals ledger (an old kit) -> LEDGER_MISSING
    - key missing, bad kit id, key inside the kit -> LEDGER_KEY_MISSING
    - line not a record / signed with another key / edited -> LEDGER_LINE_INVALID / LEDGER_MAC_INVALID
    - line removed, inserted, reordered -> LEDGER_CHAIN_BROKEN; lines cut off the end -> LEDGER_TRUNCATED
      (LEDGER_HEAD_MISSING when the head kept beside the key is gone)
    - approved image that the server never served in that session -> APPROVED_NOT_SHOWN
    - image served after the answer -> SHOWN_AFTER_ANSWER
    - the kept copy of a shown image missing / changed -> SHOWN_FILE_MISSING / SHOWN_FILE_CHANGED

    Then the subjects. params.require is a list of
      {"kind", "subject", "sha256"?, "approval_id"?, "binds"?}
    (`subject` is the subject id; the runner builds this list from the kit, an
    agent does not pass it). For each one the record in force (the newest of
    that kind and subject) must exist (APPROVAL_NOT_FOUND), be an approval
    (APPROVAL_REJECTED), have the given id (APPROVAL_ID_MISMATCH), list the
    given sha256 among its approved images (APPROVED_SHA_MISMATCH) and carry
    the given binds (APPROVAL_BINDS_MISMATCH).

    Without params.require the subjects come from briefs/export.json: every
    source needs its `approval_id` to be the export_source/demo record in force
    for its layout, approving the sha256 the image file has NOW
    (APPROVED_IMAGE_MISSING / APPROVED_IMAGE_CHANGED), and photoshop.consent_id
    must be a photoshop_script_consent in force (skipped when consent_kit_id says
    the consent was given in another kit: Đ5, once per Photoshop install). Nothing to check (no require, no brief source) -> APPROVAL_UNVERIFIED.
    """
    from ..ask import approvals as AP

    kit = first_path(spec["path"])
    if not Path(kit).is_dir():
        return GateResult.failed("INPUT_MISSING", note="data.approval_signed needs a kit folder")
    if not AP.is_ledger_kit(kit):
        return GateResult.failed("LEDGER_MISSING", note="old kit: no kit.json and no approvals/ ledger; "
                                 "nothing in it was approved on a form or review page")
    eff = AP.effective(kit)
    if not eff["ok"]:
        return GateResult.failed(*eff["codes"], errors=eff["errors"][:20])
    records = eff["records"]
    codes: list[str] = []
    checked: list[dict] = []

    def add(code: str) -> None:
        if code not in codes:
            codes.append(code)

    def in_force(kind, subject_id):
        return next((r for (k, _t, sid), r in records.items()
                     if k == kind and subject_id in (sid, r["subject"].get("layout"))), None)

    def check(kind, subject_id, sha=None, approval_id=None, binds=None, where=None) -> None:
        item = {"kind": kind, "subject": subject_id, "where": where, "codes": []}
        checked.append(item)
        kinds = kind if isinstance(kind, (list, tuple)) else [kind]
        rec = next((r for r in (in_force(k, subject_id) for k in kinds) if r is not None), None)
        if rec is None:
            item["codes"].append("APPROVAL_NOT_FOUND")
        else:
            item["approval_id"], item["at"] = rec["id"], rec["at"]
            if rec["answer"]["value"] != "approve":
                item["codes"].append("APPROVAL_REJECTED")
            if approval_id is not None and rec["id"] != approval_id:
                item["codes"].append("APPROVAL_ID_MISMATCH")
            if sha is not None and sha not in {a["sha256"] for a in rec["approved"]}:
                item["codes"].append("APPROVED_SHA_MISMATCH")
            if isinstance(binds, dict) and any(rec.get("binds", {}).get(k) != v for k, v in binds.items()):
                item["codes"].append("APPROVAL_BINDS_MISMATCH")
        for c in item["codes"]:
            add(c)

    require = params.get("require")
    if require is not None:
        for n, req in enumerate(require):
            if not (isinstance(req, dict) and isinstance(req.get("kind"), str) and isinstance(req.get("subject"), str)):
                return GateResult.failed("PARAMS_INVALID", note=f"require[{n}] needs kind and subject")
            check(req["kind"], req["subject"], req.get("sha256"), req.get("approval_id"), req.get("binds"),
                  where=f"require[{n}]")
    else:
        brief = load_json_opt(Path(kit) / "briefs" / "export.json") or {}
        sources = brief.get("sources") if isinstance(brief, dict) else None
        for n, src in enumerate(sources if isinstance(sources, list) else []):
            where = f"briefs/export.json sources[{n}]"
            image = src.get("image") if isinstance(src, dict) else None
            layout = src.get("layout") if isinstance(src, dict) else None
            if not isinstance(image, dict) or not isinstance(layout, str) or not isinstance(src.get("approval_id"), str):
                checked.append({"where": where, "codes": ["APPROVAL_NOT_FOUND"]})
                add("APPROVAL_NOT_FOUND")
                continue
            f = Path(kit) / str(image.get("path"))
            if not f.is_file():
                checked.append({"where": where, "codes": ["APPROVED_IMAGE_MISSING"]})
                add("APPROVED_IMAGE_MISSING")
                continue
            actual = sha256_file(f)
            if actual != image.get("sha256"):
                checked.append({"where": where, "codes": ["APPROVED_IMAGE_CHANGED"], "sha256": actual})
                add("APPROVED_IMAGE_CHANGED")
            check(("export_source", "demo"), layout, actual, src["approval_id"], where=where)
        ps = brief.get("photoshop") if isinstance(brief, dict) else None
        own = (load_json_opt(Path(kit) / "kit.json") or {}).get("kit_id")
        if isinstance(ps, dict) and ps.get("consent_kit_id", own) == own:
            from ..ask import hosts

            check("photoshop_script_consent", hosts.norm_path(str(ps.get("path"))), None, ps.get("consent_id") or "",
                  binds={"version": ps.get("version")}, where="briefs/export.json photoshop")
    if not checked:
        return GateResult.failed("APPROVAL_UNVERIFIED", note="no params.require and no source in briefs/export.json",
                                 ledger_lines=len(records))
    if codes:
        return GateResult.failed(*codes, checked=checked)
    return GateResult.passed(checked=checked)
