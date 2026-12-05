"""Runs and stages (design 3.2, 3.3): begin / stage / done.

begin returns START | RESUME | CONTINUE | NEEDS_SETUP. The newest command
wins; the command it replaces is paused. `done` succeeds only when no
question is waiting AND the last stage of the run has passed (G4).
"""

from __future__ import annotations

from datetime import datetime

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_ROLE, EXIT_USER, GuiError
from . import stages as S
from . import store

_PREFIX = {"setup": "set", "wireframe": "wf", "mockup": "mock", "export": "exp"}


def _check_command(command: str) -> None:
    if command not in S.COMMANDS:
        raise GuiError("COMMAND_UNKNOWN", f"Lệnh không hợp lệ: {command}. Dùng: {', '.join(S.COMMANDS)}.")


def needs_setup(kit: paths.Kit) -> bool:
    return not kit.path(paths.BRIEF_SETUP).is_file()


def _new_run(state: dict, command: str, origin: dict | None) -> dict:
    n = state["counters"].get("run", 0) + 1
    state["counters"]["run"] = n
    day = datetime.now().astimezone().strftime("%Y%m%d")          # the user's local day
    return {"run_id": f"{_PREFIX[command]}_{day}_{n:02d}", "status": "active", "origin": origin,
            "stage": (S.STAGE_ORDER.get(command) or [None])[0], "step": "bắt đầu", "started": io.now(),
            "finished": None, "periods": 1, "stages": {}, "image_gen": {"used": 0, "requests": {}},
            "external": {"stale": []}}


def begin(kit: paths.Kit, command: str, origin: dict | None = None) -> dict:
    _check_command(command)
    if command in ("wireframe", "mockup") and needs_setup(kit):
        raise GuiError("NEEDS_SETUP", "Cần chạy $setup trước $wireframe hoặc $mockup. $export chạy độc lập được.",
                       EXIT_USER, status="NEEDS_SETUP", command=command)

    def mutate(tx: store.Tx) -> dict:
        state = tx.state
        runs, current = state["runs"], state.get("current")
        run = runs.get(command)
        if current == command and run and run["status"] == "active":
            status = "CONTINUE"
        else:
            if current and current != command and runs.get(current, {}).get("status") == "active":
                runs[current]["status"] = "paused"
                runs[current]["paused_at"] = io.now()
            if run and run["status"] == "paused":
                run["status"], run["periods"] = "active", run.get("periods", 1) + 1
                status = "RESUME"
            else:
                run = runs[command] = _new_run(state, command, origin)
                status = "START"
            state["current"] = command
        if origin and status != "START":
            run["origin"] = run.get("origin") or origin
        return {"status": status, "command": command, "run_id": run["run_id"], "stage": run.get("stage"),
                "step": run.get("step"), "left": current if current and current != command else None}

    tx = store.update(kit, mutate, "begin", command)
    out = dict(tx.result)
    if tx.data.get("stale", {}).get(command):
        out["stale"] = tx.data["stale"][command]
    return out


def _active_run(state: dict, command: str) -> dict:
    run = state["runs"].get(command)
    if not run or run.get("status") != "active" or state.get("current") != command:
        raise GuiError("RUN_NOT_ACTIVE", f"Lệnh {command} không phải lệnh đang chạy; gọi `{command} begin` trước.",
                       EXIT_ROLE, command=command, current=state.get("current"),
                       status=(run or {}).get("status"))
    return run


def require_stage(run: dict, command: str, stage: str) -> None:
    """A business command of `stage` may run only when every earlier stage is passed or skipped (exit 5)."""
    names = S.order(command, run)
    early = [n for n in names[:names.index(stage)]
             if (run["stages"].get(n) or {}).get("status") not in ("passed", "skipped")]
    if early:
        raise GuiError("STAGE_NOT_CURRENT", f"Chưa tới bước {stage}: còn bước {early[0]} chưa xong.", EXIT_ROLE,
                       stage=stage, unfinished=early, fix=f"Gọi `{command} next` và làm theo action.")


def reopen(run: dict, command: str, stage: str, why: str) -> list[str]:
    """Inside a state write: `stage` must be done again (a unit is retried, the user asked for a
    change). It becomes `running`; every later stage that was started becomes `stale`, so no
    passed stage is left after an open one. -> the stages that changed."""
    names = S.order(command, run)
    changed = []
    for n, name in enumerate(names[names.index(stage):]):
        st = run["stages"].get(name)
        if not isinstance(st, dict) or st.get("status") not in ("passed", "running", "blocked", "stale"):
            continue
        new = "running" if n == 0 else "stale"
        if st["status"] != new:
            changed.append(name)
        st["status"] = new
        if n:
            st["stale_because"] = {"stage": stage, "files": [], "reason": why}
        else:
            st.pop("stale_because", None)
            st["reason"] = why
    if stage not in run["stages"]:
        run["stages"][stage] = {"status": "running", "at": io.now(), "reason": why}
        changed.append(stage)
    run["stage"] = stage
    return changed


def step(kit: paths.Kit, command: str, text: str) -> dict:
    _check_command(command)

    def mutate(tx: store.Tx) -> dict:
        run = _active_run(tx.state, command)
        run["step"] = str(text)
        return {"command": command, "step": run["step"]}

    return store.update(kit, mutate, "step", command).result


def _records(kit: paths.Kit, rels: list[str] | None, what: str) -> list[dict]:
    out = []
    for rel in rels or []:
        rel = kit.rel(kit.path(rel))
        sha = kit.sha(rel)
        if sha is None:
            raise GuiError("FILE_MISSING", f"Không tìm thấy file {what} của stage: {rel}", path=rel)
        out.append({"path": rel, "sha256": sha})
    return out


def set_stage(kit: paths.Kit, command: str, stage: str, status: str, inputs: list[str] | None = None,
              outputs: list[str] | None = None, reason: str | None = None, step_text: str | None = None,
              tx_hook=None, approvals: list[dict] | None = None, brief_approvals: bool = False,
              extra: dict | None = None) -> dict:
    """Record a stage result. `passed` needs artifacts (outputs) and every earlier stage passed/skipped.

    A review stage (S.REVIEW_STAGES) passes only through the signed ledger:
    `approvals` is the `require` list of data.approval_signed (built by the
    caller from kit facts), or `brief_approvals=True` for the brief stage (the
    subjects are the brief's sources). The gate runs here, every time.
    Only business commands call this function; the CLI has no command that
    sets a stage."""
    _check_command(command)
    fixed = S.STAGE_ORDER.get(command)
    if fixed and stage not in fixed:
        raise GuiError("STAGE_UNKNOWN", f"Stage không có trong lệnh {command}: {stage}", EXIT_ROLE, stage=stage)
    if status not in S.STAGE_STATUSES:
        raise GuiError("STAGE_STATUS_INVALID", f"Trạng thái stage không hợp lệ: {status}")
    if status == "skipped" and not (reason or "").strip():
        raise GuiError("SKIP_REASON_MISSING", "Stage bỏ qua phải ghi lý do.")
    ins, outs = _records(kit, inputs, "đầu vào"), _records(kit, outputs, "kết quả")
    if status == "passed" and not outs:
        raise GuiError("STAGE_WITHOUT_ARTIFACT", "Stage đạt phải có file kết quả (outputs).", EXIT_GATE,
                       codes=["PASSED_WITHOUT_ARTIFACT"], stage=stage)

    approval_ids: list[str] = []
    if status == "passed" and stage in S.REVIEW_STAGES:
        from ..runner import approval as A

        if not approvals and not brief_approvals:
            raise GuiError("APPROVAL_NOT_SIGNED", "Stage duyệt chỉ đạt khi có bản ghi duyệt có chữ ký.", EXIT_GATE,
                           codes=["APPROVAL_UNVERIFIED"], stage=stage)
        checked = []
        if brief_approvals:
            checked += A.require_signed(kit, None, stage).details.get("checked") or []
            # A2: the brief itself is signed by the form of THIS run (export_brief line)
            run_now = _active_run(store.load(kit), command)
            checked += A.require_signed(kit, A.brief_require(kit, run_now), stage).details.get("checked") or []
        if approvals:
            checked += A.require_signed(kit, approvals, stage).details.get("checked") or []
        approval_ids = list(dict.fromkeys(c["approval_id"] for c in checked if c.get("approval_id")))

    def mutate(tx: store.Tx) -> dict:
        run = _active_run(tx.state, command)
        names = S.order(command, run)
        if stage not in names:
            names.append(stage)
        if status in ("passed", "running"):
            early = [n for n in names[:names.index(stage)]
                     if (run["stages"].get(n) or {}).get("status") not in ("passed", "skipped")]
            if early:
                raise GuiError("STAGE_ORDER", "Chưa xong stage trước nên chưa vào được stage này.", EXIT_ROLE,
                               stage=stage, unfinished=early)
        rec = run["stages"].setdefault(stage, {})
        rec.pop("stale_because", None)
        rec["status"] = status
        rec["at"] = io.now()
        if ins or status == "passed":
            rec["inputs"], rec["inputs_sha"] = ins, S.inputs_sha(ins)
        if outs or status == "passed":
            rec["outputs"] = outs
        if reason:
            rec["reason"] = reason
        elif status != "skipped":
            rec.pop("reason", None)
        for key in ("codes", "problems", "review_notes", "rejected_plan_sha256", "gate"):
            rec.pop(key, None)
        if extra:
            rec.update(extra)
        if approval_ids:
            rec["approvals"] = approval_ids
            if approvals:
                rec["approval_require"] = approvals
        if tx_hook:
            tx_hook(tx, run, rec)
        after = names[names.index(stage) + 1:] if status in ("passed", "skipped") else []
        run["stage"] = after[0] if after else stage
        if step_text is not None:
            run["step"] = step_text
        return {"command": command, "stage": stage, "status": status, "next_stage": run["stage"]}

    return store.update(kit, mutate, "stage", command).result


def done(kit: paths.Kit, command: str, delivered: dict | None = None) -> dict:
    """`delivered` (export): the digest of export/delivery at this moment, kept so `info` and `kit doctor`
    see a delivery edited after the run ended."""
    _check_command(command)

    def mutate(tx: store.Tx) -> dict:
        run = _active_run(tx.state, command)
        q = tx.question
        if q and q.get("status") == "waiting":
            raise GuiError("DONE_WITH_PENDING_QUESTION",
                           "Còn câu hỏi đang chờ người dùng trả lời nên chưa kết thúc lệnh được.", EXIT_USER,
                           codes=["DONE_WITH_PENDING_QUESTION"],
                           question={k: q.get(k) for k in ("id", "channel", "text", "options", "url")})
        names = S.order(command, run)
        open_ = [n for n in names if (run["stages"].get(n) or {}).get("status") not in ("passed", "skipped")]
        last = names[-1] if names else None
        if open_ or (last and (run["stages"].get(last) or {}).get("status") != "passed"):
            raise GuiError("STAGE_NOT_PASSED", "Chưa kết thúc được: còn stage chưa đạt.", EXIT_GATE,
                           codes=["STAGE_NOT_PASSED"], unfinished=open_, last_stage=last,
                           fix=f"Gọi `{command} next` và làm tiếp stage {open_[0] if open_ else last}.")
        run["status"], run["finished"], run["step"] = "done", io.now(), "xong"
        if delivered is not None:
            run["delivered"] = delivered
        tx.state["current"] = None
        return {"status": "DONE", "command": command, "run_id": run["run_id"], "finished": run["finished"]}

    return store.update(kit, mutate, "done", command).result
