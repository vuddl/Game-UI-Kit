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


def brief_require(kit: paths.Kit, run: dict) -> list[dict]:
    """The `export_brief` line the brief ON DISK needs (A2): the form of THIS run signed exactly this
    content. Built from the file, so a brief edited by hand (fidelity_mode, formats, requested
    states, submitted, run_id) or left by an earlier run finds no matching line."""
    from ..ask.normalize import export as NE

    brief = kit.read_json_opt(paths.BRIEF_EXPORT)
    brief = brief if isinstance(brief, dict) else {}
    binds = NE.brief_binds(brief)
    binds["run_id"] = run.get("run_id")                   # the brief must be the one of this run
    if brief.get("run_id") != run.get("run_id"):
        binds["brief_sha256"] = "brief-of-another-run"    # never matches a line
    return [{"kind": "export_brief", "subject": str(run.get("run_id")), "binds": binds}]


def check_brief(kit: paths.Kit, run: dict) -> RunResult:
    return check(kit, brief_require(kit, run))


def require_brief(kit: paths.Kit, run: dict) -> None:
    """Called wherever the brief's choices are acted on (prepare, plan, assemble, package)."""
    r = check_brief(kit, run)
    if not r.ok:
        codes = ["BRIEF_NOT_SIGNED"] + [c for c in r.codes if c.startswith("LEDGER_")]
        raise GuiError("BRIEF_NOT_SIGNED",
                       "briefs/export.json không khớp bản người dùng đã gửi qua form của lượt này (sổ duyệt). "
                       "Brief chỉ do form ghi; không dùng tiếp được.", EXIT_GATE, codes=codes, gate=r.gate,
                       details=r.details,
                       fix="Gọi `export next`: form export sẽ được mở lại để người dùng gửi.")


def for_delivery(kit: paths.Kit, extra: list[dict] | None = None) -> list[RunResult]:
    """Every approval a delivery stands on, re-checked at package time: the brief's
    sources, then the subjects of every review stage (`extra`, rebuilt from kit facts by
    export/required.py, never read from the state)."""
    out = [check(kit)]
    if extra:
        out.append(check(kit, extra))
    return out
