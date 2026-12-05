"""info: ONE source for "where are we" — the state plus the normalised briefs (G13)."""

from __future__ import annotations

from ..kit import io, paths
from ..kit.errors import EXIT_OK
from ..state import delegation, pending, store
from ..state import stages as S


def register(groups, common) -> None:
    p = groups.add_parser("info", help="tình trạng kit")
    common(p)
    p.set_defaults(handler=info)


def _brief_export(kit: paths.Kit) -> dict | None:
    b = kit.read_json_opt(paths.BRIEF_EXPORT)
    if not isinstance(b, dict):
        return None
    return {"schema": b.get("schema"), "submitted": b.get("submitted"), "formats": b.get("formats"),
            "requested_states": b.get("requested_states"),
            "sources": [{k: s.get(k) for k in ("screen", "layout", "fidelity_mode", "size", "approval_id")}
                        for s in b.get("sources") or [] if isinstance(s, dict)]}


def _brief_setup(kit: paths.Kit) -> dict | None:
    b = kit.read_json_opt(paths.BRIEF_SETUP)
    if not isinstance(b, dict):
        return None
    keep = ("schema", "submitted", "name", "genre", "style", "size", "orientation")
    return {k: b[k] for k in keep if k in b}


def _approvals(kit: paths.Kit) -> list[dict]:
    """Approval lines, shown with their time so the user can spot one they never gave (design 4.5)."""
    path = kit.path("approvals/ledger.jsonl")
    if not path.is_file():
        return []
    try:
        lines = io.read_lines(path)
    except Exception:
        return []                                   # the book is damaged: `ledger` below says so
    return [{"id": a.get("id"), "kind": a.get("kind"), "subject": (a.get("subject") or {}).get("id"),
             "value": (a.get("answer") or {}).get("value"), "at": a.get("at")} for a in lines]


def _ledger(kit: paths.Kit) -> dict:
    """Is the book intact (signatures, chain, shown copies)? Lines of a damaged book prove nothing."""
    from ..ask import approvals as AP

    st = AP.status(kit.root)
    return {"status": st["status"], "lines": st["lines"], "codes": st["codes"],
            "in_force": len(st["in_force"])}


def _budget(kit: paths.Kit, cmd: str, run: dict) -> dict | None:
    """The image budget as masters reads it (Q3: from the signed plan record, not from the state)."""
    if cmd != "export":
        return run.get("image_gen")
    from ..export import masters as M

    try:
        return M.budget(kit, run)
    except Exception:                               # a damaged plan or ledger: info still answers
        return {"used": M.counted(run)}


def info(args):
    from . import open_kit
    from ..policy import policy as P

    kit = open_kit(args)
    state = store.load(kit)
    question = pending.current(kit)
    waiting = question if question and question.get("status") == "waiting" else None
    runs = {}
    for cmd, run in state["runs"].items():
        stale_now = S.find_stale(kit.root, cmd, run) if run.get("status") in ("active", "paused") else None
        runs[cmd] = {"run_id": run.get("run_id"), "status": run.get("status"), "stage": run.get("stage"),
                     "step": run.get("step"), "started": run.get("started"), "finished": run.get("finished"),
                     "origin": run.get("origin"),
                     "stages": {n: (run["stages"].get(n) or {}).get("status", "pending")
                                for n in S.order(cmd, run)},
                     "image_gen": _budget(kit, cmd, run),
                     "inputs_changed": stale_now,
                     "external_stale": (run.get("external") or {}).get("stale") or []}
        if cmd == "export" and run.get("status") == "done":
            from ..export import package

            runs[cmd]["delivery_changed_after_done"] = package.delivery_changed(kit, run)
    active = delegation.verified_active(kit, state)          # Q4: read from the signed ledger, not the state
    expired = [d for d in state["delegations"] if d.get("id") not in {a["id"] for a in active}]
    pol = P.load()
    cur = state.get("current")
    ledger = _ledger(kit)
    if ledger["status"] == "invalid":
        message = "Sổ duyệt không hợp lệ (" + ", ".join(ledger["codes"]) + "): không lần duyệt nào còn được tính."
    elif waiting:
        message = f"Đang chờ người dùng trả lời: {waiting.get('text')}"
    elif cur:
        message = f"Đang chạy ${cur}, stage {runs[cur]['stage']}: {runs[cur]['step']}"
    elif runs:
        message = "Không có lệnh nào đang chạy."
    else:
        message = "Kit mới, chưa chạy lệnh nào."
    payload = {
        "ok": True,
        "kit": {"path": str(kit.root).replace("\\", "/"), "kit_id": kit.kit_id, "name": kit.meta.get("name"),
                "project": (kit.meta.get("project") or {}).get("path"), "canvas": kit.meta.get("canvas")},
        "rev": state["rev"], "current": cur, "runs": runs,
        "question": pending.public(waiting),
        "last_question": pending.public(question) if question and not waiting else None,
        "delegations": {"active": active, "expired": [d.get("id") for d in expired]},
        "briefs": {"setup": _brief_setup(kit), "export": _brief_export(kit)},
        "approvals": _approvals(kit),
        "ledger": ledger,
        "policy": {"version": pol.version, "sha256": pol.sha256},
        "message": message,
    }
    return payload, EXIT_OK
