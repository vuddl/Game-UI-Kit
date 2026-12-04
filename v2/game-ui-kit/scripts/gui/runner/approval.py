"""Signed approvals, checked by the runner (M3, R3-C2; design 4.5).

`require_signed` is the one call that decides "the user approved this": it
runs data.approval_signed through run_gate (so a downgraded kit fails closed
with KIT_DOWNGRADED) with `require` built here from kit facts. It is called
when a review stage is recorded as passed (state/machine.set_stage refuses a
review stage without it) and again at delivery (`for_delivery`).
"""

from __future__ import annotations

from ..kit import paths
from ..kit.errors import EXIT_GATE, GuiError
from .run_gate import RunResult, run_gate


def check(kit: paths.Kit, require: list[dict] | None = None) -> RunResult:
    """require=None: the subjects come from briefs/export.json (every source, Photoshop consent)."""
    facts = {"require": require} if require is not None else None
    return run_gate("data.approval_signed", {"kind": "kit", "path": kit.root}, facts=facts)


def require_signed(kit: paths.Kit, require: list[dict] | None = None, stage: str | None = None) -> RunResult:
    r = check(kit, require)
    if not r.ok:
        raise GuiError("APPROVAL_NOT_SIGNED",
                       "Chưa có bản ghi duyệt hợp lệ của người dùng cho bước này (sổ duyệt có chữ ký).", EXIT_GATE,
                       codes=r.codes, gate=r.gate, stage=stage, details=r.details,
                       fix="Mở lại form/trang duyệt để người dùng bấm duyệt; không có lệnh nào ghi duyệt thay.")
    return r


def for_delivery(kit: paths.Kit, extra: list[dict] | None = None) -> list[RunResult]:
    """Every approval a delivery stands on, re-checked at package time: the brief's
    sources, then the subjects the run recorded for its review stages (`extra`)."""
    out = [check(kit)]
    if extra:
        out.append(check(kit, extra))
    return out
