"""sprite.visual_review_signed: a sprite was "looked at" only when the user said so on a
review page (review 3, S4; M3; design 3.4 E10).

The old check accepted any record that named a preview file: a preview that
is the sprite itself, `reviewed_at: "x"`, no sprite hash. Here the record must
point at a signed ledger line: the answer the review server wrote when the
user pressed the button, for images that server showed, bound to the bytes of
the sprites that were on the page. delivery.quality_gate applies the same
rule to every kit with a ledger (`signed_review`, called from _psd_delivery).
"""

from __future__ import annotations

from pathlib import Path

from . import GateResult, gate
from ._data_common import first_path, load_json_opt, sha256_file

KIND = "sprite_review"


def signed_review(kit: Path, entry: dict, file_hashes: set[str], eff: dict | None = None) -> tuple[bool, str, str]:
    """(ok, why, code) for one sprite_quality_report entry of a kit with a ledger.

    entry.visual_review = {"preview": {"path", "sha256"}, "reviewed_at", "sprite_sha256", "approval_id"}.
    VISUAL_REVIEW_UNSIGNED        no visual_review record or no approval_id (a self-declared review).
    VISUAL_REVIEW_LEDGER_INVALID  the approval ledger does not verify (nothing in it counts).
    VISUAL_REVIEW_NOT_IN_FORCE    approval_id is not the record in force of its subject (unknown id,
                                  or the user answered again later).
    VISUAL_REVIEW_NOT_APPROVED    the record is not a sprite_review approval (another kind, or a reject).
    VISUAL_REVIEW_PREVIEW_NOT_SHOWN  the preview is not one of the images that record approved.
    VISUAL_REVIEW_PREVIEW_IS_SPRITE  the "preview" is the sprite file itself.
    VISUAL_REVIEW_OTHER_PIXELS    the record does not bind the bytes of this sprite (binds.sprites).
    VISUAL_REVIEW_TIME_MISMATCH   reviewed_at is not the time of the record.
    """
    from ..ask import approvals as AP

    vr = entry.get("visual_review") if isinstance(entry, dict) else None
    if not isinstance(vr, dict) or not isinstance(vr.get("approval_id"), str) or not vr["approval_id"]:
        return False, "visual review without a signed approval record (self-declared)", "VISUAL_REVIEW_UNSIGNED"
    eff = eff or AP.effective(kit)
    if not eff["ok"]:
        return False, "approval ledger invalid: " + ", ".join(eff["codes"]), "VISUAL_REVIEW_LEDGER_INVALID"
    rec = next((r for r in eff["records"].values() if r["id"] == vr["approval_id"]), None)
    if rec is None:
        return False, f"{vr['approval_id']} is not an approval in force", "VISUAL_REVIEW_NOT_IN_FORCE"
    if rec["kind"] != KIND or rec["answer"]["value"] != "approve":
        return False, f"{rec['id']} is not a sprite_review approval", "VISUAL_REVIEW_NOT_APPROVED"
    preview = vr.get("preview") if isinstance(vr.get("preview"), dict) else {}
    if preview.get("sha256") not in {a["sha256"] for a in rec["approved"]}:
        return False, "the preview is not an image the user approved on that page", "VISUAL_REVIEW_PREVIEW_NOT_SHOWN"
    if preview.get("sha256") in file_hashes:
        return False, "the preview is the sprite file itself", "VISUAL_REVIEW_PREVIEW_IS_SPRITE"
    bound = (rec.get("binds") or {}).get("sprites")
    if not isinstance(bound, dict) or not (set(bound.values()) & file_hashes):
        return False, "the approval does not bind the bytes of this sprite", "VISUAL_REVIEW_OTHER_PIXELS"
    if vr.get("reviewed_at") != rec["at"]:
        return False, "reviewed_at is not the time of the approval record", "VISUAL_REVIEW_TIME_MISMATCH"
    return True, "ok", ""


@gate("sprite.visual_review_signed")
def visual_review_signed(spec, params):
    """Every delivered sprite has a visual review that is a signed answer of the user (R3-S4).

    Kit input. Delivered sprites: the PNGs under export/delivery outside a demo/ folder.
    LEDGER_MISSING      an old kit (no kit.json, no approvals/): nothing in it was reviewed on a page.
    NO_SPRITES          nothing delivered to check.
    QA_REPORT_MISSING   no export/sprite_quality_report.json with `elements`.
    QA_ENTRY_MISSING    a delivered sprite without an entry bound to its bytes (pixel_sha256).
    VISUAL_REVIEW_*     see `signed_review` (one code per defect, details.sprites lists the files).
    """
    from ..ask import approvals as AP
    from ._psd_delivery import _is_sprite_file, _pixel_hashes

    kit = first_path(spec["path"])
    if not Path(kit).is_dir():
        return GateResult.failed("INPUT_MISSING", note="sprite.visual_review_signed needs a kit folder")
    if not AP.is_ledger_kit(kit):
        return GateResult.failed("LEDGER_MISSING", note="old kit: no review page ever recorded an answer in it")
    root = Path(kit) / "export" / "delivery"
    files = sorted(p for p in root.rglob("*.png") if p.is_file()
                   and _is_sprite_file(p.relative_to(kit).as_posix())) if root.is_dir() else []
    if not files:
        return GateResult.failed("NO_SPRITES", note="no sprite under export/delivery")
    report = load_json_opt(Path(kit) / "export" / "sprite_quality_report.json")
    elements = report.get("elements") if isinstance(report, dict) else None
    if not isinstance(elements, dict):
        return GateResult.failed("QA_REPORT_MISSING", note="export/sprite_quality_report.json has no elements")
    by_hash = {e["pixel_sha256"]: (name, e) for name, e in elements.items()
               if isinstance(e, dict) and isinstance(e.get("pixel_sha256"), str)}
    eff = AP.effective(kit)
    codes: list[str] = []
    bad, used = [], set()
    for f in files:
        rel = f.relative_to(kit).as_posix()
        hashes = _pixel_hashes(f) | {sha256_file(f)}
        hit = next((by_hash[h] for h in hashes if h in by_hash), None)
        if hit is None:
            codes.append("QA_ENTRY_MISSING")
            bad.append({"file": rel, "code": "QA_ENTRY_MISSING"})
            continue
        ok, why, code = signed_review(Path(kit), hit[1], hashes, eff)
        if not ok:
            codes.append(code)
            bad.append({"file": rel, "element": hit[0], "code": code, "why": why})
        else:
            used.add(hit[1]["visual_review"]["approval_id"])
    details = {"sprites": len(files), "approvals": sorted(used)}
    if codes:
        return GateResult.failed(*dict.fromkeys(codes), failed=bad[:100], **details)
    return GateResult.passed(**details)
