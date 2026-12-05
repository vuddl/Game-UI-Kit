"""Delegation page (`ask open delegate`, Q4) -> ONE signed ledger line of kind `delegation`.

No brief: the ledger line IS the grant. Its binds carry the terms the user chose
(scope, limits, hours) and the deadline, computed here, by the server, at the
moment of the submit. "Thu hồi" writes a `reject` line for the same subject, which
ends the delegation in force (the newest line of a subject wins).
"""

from __future__ import annotations

from ...kit.errors import GuiError
from ...state import delegation as D
from ..forms import FormError


def build(ctx) -> tuple[None, list[dict]]:
    a = ctx.answers
    run_id = getattr(ctx, "run_id", None)
    if not run_id:
        raise FormError("Không có lượt export nào đang chạy; quyền tự quyết chỉ gắn với một lượt đang chạy.")
    subject = {"type": D.SUBJECT, "id": str(run_id)}
    note = a.get("note") or ""
    if a.get("action") == "revoke":
        return None, [{"slot": ("delegation",), "kind": D.KIND, "subject": subject, "approved": [], "shown": [],
                       "binds": {"run_id": run_id},
                       "answer": {"question": "Thu hồi quyền tự quyết đang có", "value": "reject",
                                  "label": "Thu hồi", "note": note}}]
    scope = list(a.get("scope") or [])
    try:
        hours = int(a.get("hours") or 0)
        extra = int(a.get("image_gen_extra") or 0) if "exceed_image_budget" in scope else 0
    except (TypeError, ValueError):
        raise FormError("Thời hạn hoặc số ảnh không hợp lệ.") from None
    if hours <= 0:
        raise FormError("Cần chọn thời hạn.", {"hours": "Mục này bắt buộc."})
    limits = {"image_gen_extra": extra} if extra else {}
    try:
        scope, limits, expires = D.check_terms(scope, limits, D.expiry_after(hours))
    except GuiError as exc:
        raise FormError(exc.message, {"scope": exc.message}) from None
    text = D.sentence(scope, hours, limits)
    return None, [{"slot": ("delegation",), "kind": D.KIND, "subject": subject, "approved": [], "shown": [],
                   "binds": {"scope": scope, "limits": limits, "hours": hours, "expires_at": expires, "run_id": run_id},
                   "answer": {"question": text, "value": "approve", "label": "Cho phép tự quyết", "note": note}}]


def bind(brief, entry: dict, record: dict, kit_id: str) -> None:
    """Nothing to bind: this page writes no brief."""
