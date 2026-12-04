"""K8: one retry the same way, one retry another way, then stop and report.

A unit is one component of the run (state: runs.export.units.<id>):

    {"status": "pending" | "cut" | "passed" | "retry" | "stopped",
     "attempts": [{"n": 1, "method": "gen_sheet", "request": "...", "image": "<sha>", "at": "...",
                   "codes": [], "stage": null, "note": ""}],
     "stopped_because": [...], "reported": false}

An attempt is appended when an image is taken in for the unit (or a script
method ran); `fail` writes the codes of the stage that blocked it on the
latest attempt. The numbers (3 attempts, the first 2 the same way) and the
alternate method of each method are policy values; the gate
flow.retry_budget checks the result after every state write.
"""

from __future__ import annotations

from ..kit import io
from ..policy import policy as P

GATE = "flow.retry_budget"
OPEN = ("pending", "retry")            # the unit needs an image / a method run
DONE = ("passed", "stopped")


def limits() -> tuple[int, int]:
    pol = P.load()
    return int(pol.value(GATE, "max_attempts")), int(pol.value(GATE, "same_method_attempts"))


def alternate(method: str) -> str:
    table = P.load().runner("retry.alternate")
    return table.get(method, "gen_single")


def new_unit() -> dict:
    return {"status": "pending", "attempts": []}


def next_attempt(unit: dict | None, base_method: str) -> dict | None:
    """{"n", "method"} of the attempt the unit needs now, or None when the budget is used up."""
    max_attempts, same = limits()
    attempts = (unit or {}).get("attempts") or []
    n = len(attempts) + 1
    if n > max_attempts:
        return None
    if n == 1:
        return {"n": 1, "method": base_method}
    if n <= same:
        return {"n": n, "method": attempts[0]["method"]}
    return {"n": n, "method": alternate(attempts[-1]["method"])}


def left(unit: dict | None) -> int:
    return max(0, limits()[0] - len((unit or {}).get("attempts") or []))


def start(unit: dict, method: str, **more) -> dict:
    """Append the attempt that is being made now (an image came in / a script method ran)."""
    attempt = {"n": len(unit["attempts"]) + 1, "method": method, "at": io.now(), "codes": [], "stage": None,
               **{k: v for k, v in more.items() if v is not None}}
    unit["attempts"].append(attempt)
    unit["status"] = "cut"
    unit.pop("reported", None)
    return attempt


def fail(unit: dict, codes: list[str], stage: str, note: str = "") -> str:
    """The latest attempt was blocked at `stage`. -> the new status: retry, or stopped after the last attempt."""
    attempt = unit["attempts"][-1]
    attempt["codes"] = list(dict.fromkeys(list(attempt.get("codes") or []) + list(codes)))
    attempt["stage"] = stage
    if note:
        attempt["note"] = note
    if len(unit["attempts"]) >= limits()[0]:
        return stop(unit, attempt["codes"])
    unit["status"] = "retry"
    return "retry"


def stop(unit: dict, codes: list[str]) -> str:
    unit["status"] = "stopped"
    unit["stopped_because"] = list(codes)
    unit["reported"] = False
    return "stopped"


def passed(unit: dict) -> None:
    unit["status"] = "passed"


def history(unit: dict) -> list[dict]:
    return [{"n": a["n"], "method": a["method"], "stage": a.get("stage"), "codes": a.get("codes") or [],
             **({"note": a["note"]} if a.get("note") else {})} for a in unit.get("attempts") or []]
