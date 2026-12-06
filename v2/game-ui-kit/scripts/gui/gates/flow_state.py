"""flow.state_consistent: the v2 state file agrees with the files on disk.

Reads .gui/state.json of the rebuilt skill (schema gui.state/2, design
3.5.1). A stage marked `passed` is a claim; this gate checks the claim
against the artifacts: nothing is trusted because the state says so.
"""

from __future__ import annotations

from . import GateResult, gate
from ._data_common import first_path, load_json_opt
from ..state import stages as S   # pure stdlib: stage order, digests, changed files


# The ledger kinds a passed review stage must point to (every kind listed is required).
REVIEW_KINDS = {"brief": ("export_brief",), "plan_review": ("production_plan",),
                "nineslice_review": ("nineslice",), "sprite_review": ("sprite_review",), "psd_review": ("psd_review",)}


def _review_unsigned(kit, run: dict, st: dict, kinds: tuple) -> str | None:
    from ..ask import approvals as AP

    ids = st.get("approvals") if isinstance(st.get("approvals"), list) else []
    if not ids:
        return "no approvals"
    if not AP.is_ledger_kit(kit):
        return "no ledger"
    eff = AP.effective(kit)
    if not eff["ok"]:
        return "ledger invalid"
    in_force = {r["id"]: r for r in eff["records"].values()}
    run_id = run.get("run_id")
    got = set()
    for aid in ids:
        rec = in_force.get(aid)
        if rec is None:
            return f"{aid} not in force"
        if rec["answer"]["value"] != "approve":
            return f"{aid} is not an approval"
        sub, binds = rec.get("subject") or {}, rec.get("binds") or {}
        if run_id not in (sub.get("run_id"), binds.get("run_id"), sub.get("id")) \
                and not str(sub.get("id", "")).startswith(f"{run_id}/") \
                and rec["kind"] not in ("export_source", "demo", "photoshop_script_consent"):   # Đ5: per install
            return f"{aid} belongs to another run"
        got.add(rec["kind"])
    missing = [k for k in kinds if k not in got]
    return f"no {', '.join(missing)} record" if missing else None


@gate("flow.state_consistent")
def state_consistent(spec, params):
    """Every `passed` stage has its artifacts with the recorded sha (design 3.4).

    Kit input. Codes:
    FLOW_STATE_MISSING      no readable .gui/state.json.
    STATE_SCHEMA_INVALID    not schema gui.state/2, or rev / runs / current /
                            delegations of the wrong type, or an unknown run or
                            stage status.
    CURRENT_NOT_ACTIVE      `current` names a run that is missing or not active.
    ACTIVE_NOT_CURRENT      a run is active but is not `current` (so two runs
                            active at once is this code too).
    DONE_RUN_UNFINISHED     a run is done without `finished`, or with a stage that
                            is neither passed nor skipped.
    SKIP_WITHOUT_REASON     a skipped stage without a reason.
    For runs that are active or paused (a finished run's files may be replaced
    by a later run):
    PASSED_WITHOUT_ARTIFACT a passed stage with no outputs.
    ARTIFACT_OUTSIDE_KIT    an input/output path that leaves the kit.
    ARTIFACT_MISSING        an output file of a passed stage does not exist.
    ARTIFACT_SHA_MISMATCH   an output file has another sha256 than recorded.
    INPUTS_SHA_MISMATCH     inputs_sha is not the digest of the recorded inputs.
    STAGE_INPUTS_STALE      an input file changed or disappeared after the stage
                            passed (the stage must become `stale`).
    STAGE_ORDER_BROKEN      a passed stage comes after a stage that is neither
                            passed nor skipped.
    REVIEW_NOT_SIGNED       (review 4, A1) a review stage (brief, plan_review,
                            nineslice_review, sprite_review, psd_review) is passed
                            but its `approvals` do not name, for each kind the stage
                            needs, a record IN FORCE in the signed ledger, approving,
                            of this run. A state edited by hand claims nothing.
    The full list a stage needs is rebuilt from the kit's files by the runner
    (export/required.py) at every `next`, `package` and `done`; this gate is
    the cheap check that runs after every state write.
    """
    kit = first_path(spec["path"])
    state = load_json_opt(kit / ".gui" / "state.json")
    if not isinstance(state, dict):
        return GateResult.failed("FLOW_STATE_MISSING", note=".gui/state.json is required")
    runs = state.get("runs")
    rev = state.get("rev")
    current = state.get("current")
    schema_bad = []
    if state.get("schema") != "gui.state/2":
        schema_bad.append(f"schema {state.get('schema')!r}")
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 0:
        schema_bad.append("rev")
    if not isinstance(runs, dict) or not all(isinstance(r, dict) for r in (runs or {}).values()):
        schema_bad.append("runs")
    if current is not None and not isinstance(current, str):
        schema_bad.append("current")
    if not isinstance(state.get("delegations"), list):
        schema_bad.append("delegations")
    if schema_bad:
        return GateResult.failed("STATE_SCHEMA_INVALID", problems=schema_bad)

    codes: list[str] = []
    problems: list[dict] = []

    def add(code: str, **info) -> None:
        codes.append(code)
        problems.append({"code": code, **info})

    for name, run in runs.items():
        status = run.get("status")
        stages = run.get("stages") if isinstance(run.get("stages"), dict) else None
        if status not in S.RUN_STATUSES or stages is None or name not in S.COMMANDS:
            add("STATE_SCHEMA_INVALID", run=name, status=status)
            continue
        if status == "active" and current != name:
            add("ACTIVE_NOT_CURRENT", run=name, current=current)
        order = S.order(name, run)
        seen_open = None
        for stage in order:
            st = stages.get(stage)
            s = st.get("status") if isinstance(st, dict) else None
            if st is not None and s not in S.STAGE_STATUSES:
                add("STATE_SCHEMA_INVALID", run=name, stage=stage, status=s)
                continue
            if s == "skipped" and not str(st.get("reason") or "").strip():
                add("SKIP_WITHOUT_REASON", run=name, stage=stage)
            if s == "passed" and seen_open is not None and status in ("active", "paused"):
                add("STAGE_ORDER_BROKEN", run=name, stage=stage, after=seen_open)
            if s not in ("passed", "skipped") and seen_open is None:
                seen_open = stage
            if s != "passed" or status not in ("active", "paused"):
                continue
            outputs = st.get("outputs")
            if not isinstance(outputs, list) or not outputs:
                add("PASSED_WITHOUT_ARTIFACT", run=name, stage=stage)
            inputs = st.get("inputs") if isinstance(st.get("inputs"), list) else []
            escaped = False
            for item in list(inputs) + list(outputs or []):
                p = item.get("path") if isinstance(item, dict) else None
                if not isinstance(p, str) or not p or p.startswith(("/", "\\")) or ":" in p \
                        or ".." in p.replace("\\", "/").split("/"):
                    add("ARTIFACT_OUTSIDE_KIT", run=name, stage=stage, path=p)
                    escaped = True
            if escaped:
                continue
            if st.get("inputs_sha") != S.inputs_sha(inputs):
                add("INPUTS_SHA_MISMATCH", run=name, stage=stage)
            for f in S.changed_files(kit, st):
                if f["kind"] == "inputs":
                    add("STAGE_INPUTS_STALE", run=name, stage=stage, path=f["path"], problem=f["problem"])
                else:
                    add("ARTIFACT_MISSING" if f["problem"] == "missing" else "ARTIFACT_SHA_MISMATCH",
                        run=name, stage=stage, path=f["path"])
        if status == "done":
            unfinished = [s for s in order
                          if (stages.get(s) or {}).get("status") not in ("passed", "skipped")]
            if not run.get("finished") or unfinished:
                add("DONE_RUN_UNFINISHED", run=name, unfinished=unfinished, finished=run.get("finished"))
    for name, run in runs.items():
        if name != "export" or run.get("status") not in ("active", "paused") or not isinstance(run.get("stages"), dict):
            continue
        for stage, kinds in REVIEW_KINDS.items():
            st = run["stages"].get(stage)
            if isinstance(st, dict) and st.get("status") == "passed":
                why = _review_unsigned(kit, run, st, kinds)
                if why:
                    add("REVIEW_NOT_SIGNED", run=name, stage=stage, problem=why)
    if current is not None and (runs.get(current) or {}).get("status") != "active":
        add("CURRENT_NOT_ACTIVE", current=current, status=(runs.get(current) or {}).get("status"))

    details = {"rev": rev, "current": current, "runs": {n: r.get("status") for n, r in runs.items()}}
    if codes:
        return GateResult.failed(*dict.fromkeys(codes), problems=problems, **details)
    return GateResult.passed(**details)
