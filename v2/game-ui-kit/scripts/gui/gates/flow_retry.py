"""flow.retry_budget: K8 on the state file (design 3.4, 5.3).

K8 (user, 04/12): one retry the same way, one retry another way, then stop
and report. The runner records every attempt of every unit in the state; this
gate checks that record after every state write, so a loop that keeps
generating for one component cannot be written down as a normal run.
"""

from __future__ import annotations

from . import GateResult, gate
from ._data_common import first_path, load_json_opt

_STATUSES = ("pending", "cut", "passed", "retry", "stopped")


def _units(run: dict):
    """(where, id, unit) for run.units and every stage's units."""
    if isinstance(run.get("units"), dict):
        for uid, unit in run["units"].items():
            yield "units", uid, unit
    for name, st in (run.get("stages") or {}).items() if isinstance(run.get("stages"), dict) else []:
        if isinstance(st, dict) and isinstance(st.get("units"), dict):
            for uid, unit in st["units"].items():
                yield f"stages.{name}.units", uid, unit


@gate("flow.retry_budget")
def retry_budget(spec, params):
    """Every unit of every run follows K8.

    Kit input; reads .gui/state.json (runs.<cmd>.units and runs.<cmd>.stages.<s>.units).
    A unit: {"status", "attempts": [{"n", "method", "codes"}]}. No unit at all passes.
    FLOW_STATE_MISSING        no readable state.
    RETRY_RECORD_INVALID      a unit / attempt of the wrong form, an unknown status, attempt
                              numbers that are not 1, 2, 3... in order.
    RETRY_BUDGET_EXCEEDED     more than max_attempts (3) attempts.
    RETRY_METHOD_CHANGED_EARLY  an attempt up to same_method_attempts (2) with another method
                              than the first ("lần 2 cùng cách").
    RETRY_METHOD_NOT_CHANGED  the attempt after those with the same method as the one before
                              ("lần 3 đổi cách").
    RETRY_WITHOUT_FAILURE     a new attempt although the one before has no codes and no plan_codes
                              (nothing blocked it).
    RETRY_NOT_STOPPED         max_attempts attempts, the attempt in use blocked, and the unit is not `stopped`.
    UNIT_PASSED_WITH_CODES    status passed although the attempt in use was blocked.
    The attempt in use is the latest one, or attempt `use` of the unit (an earlier image taken again
    because only the plan had blocked it; `use` must be the number of an attempt). An attempt with
    `excused` {quote, at, why} (user 06/12: it failed because of the skill, fixed since, and the user
    reopened it in their own words) is kept but not counted by K8. `plan_codes` of an
    attempt are the codes a wrong plan raised on its clean sprite: they are history, not a block of the
    image (export/triage.py).
    """
    kit = first_path(spec["path"])
    state = load_json_opt(kit / ".gui" / "state.json")
    if not isinstance(state, dict) or not isinstance(state.get("runs"), dict):
        return GateResult.failed("FLOW_STATE_MISSING", note=".gui/state.json with runs is required")
    max_attempts = int(params.get("max_attempts", 3))
    same = int(params.get("same_method_attempts", 2))
    codes: list[str] = []
    problems: list[dict] = []
    count = 0

    def add(code: str, **info) -> None:
        codes.append(code)
        problems.append({"code": code, **info})

    for cmd, run in state["runs"].items():
        if not isinstance(run, dict):
            continue
        for where, uid, unit in _units(run):
            count += 1
            at = {"run": cmd, "where": where, "unit": uid}
            attempts = unit.get("attempts") if isinstance(unit, dict) else None
            if not isinstance(unit, dict) or unit.get("status") not in _STATUSES or not isinstance(attempts, list) \
                    or not all(isinstance(a, dict) and isinstance(a.get("method"), str) and a["method"]
                               and isinstance(a.get("codes", []), list) for a in attempts) \
                    or [a.get("n") for a in attempts] != list(range(1, len(attempts) + 1)):
                add("RETRY_RECORD_INVALID", **at)
                continue
            use = unit.get("use")
            bad_use = use is not None and (not isinstance(use, int) or isinstance(use, bool)
                                           or not 1 <= use <= len(attempts))
            if bad_use or not all(isinstance(a.get("plan_codes", []), list) for a in attempts):
                add("RETRY_RECORD_INVALID", **at)
                continue
            excused = [a for a in attempts if a.get("excused")]
            if any(not isinstance(a["excused"], dict) or not str(a["excused"].get("quote") or "").strip()
                   or not (a.get("codes") or a.get("plan_codes")) for a in excused):
                add("RETRY_RECORD_INVALID", reason="an excused attempt needs the user's words and a failure", **at)
                continue
            all_attempts = attempts
            attempts = [a for a in attempts if not a.get("excused")]       # K8 counts these (user 06/12)
            if len(attempts) > max_attempts:
                add("RETRY_BUDGET_EXCEEDED", attempts=len(attempts), max_attempts=max_attempts, **at)
            for i, a in enumerate(all_attempts[1:], 1):
                if not all_attempts[i - 1].get("codes") and not all_attempts[i - 1].get("plan_codes"):
                    add("RETRY_WITHOUT_FAILURE", attempt=a["n"], **at)
            for i, a in enumerate(attempts[1:], 1):
                if i < same:
                    if a["method"] != attempts[0]["method"]:
                        add("RETRY_METHOD_CHANGED_EARLY", attempt=a["n"], method=a["method"],
                            first=attempts[0]["method"], **at)
                elif a["method"] == attempts[i - 1]["method"]:
                    add("RETRY_METHOD_NOT_CHANGED", attempt=a["n"], method=a["method"], **at)
            last = (all_attempts[use - 1] if use else all_attempts[-1]) if all_attempts else None
            if last and last.get("codes"):
                if unit["status"] == "passed":
                    add("UNIT_PASSED_WITH_CODES", codes=last["codes"], **at)
                elif len(attempts) >= max_attempts and unit["status"] != "stopped":
                    add("RETRY_NOT_STOPPED", status=unit["status"], **at)
    details = {"units": count, "max_attempts": max_attempts, "same_method_attempts": same}
    if codes:
        return GateResult.failed(*dict.fromkeys(codes), problems=problems[:100], **details)
    return GateResult.passed(**details)
