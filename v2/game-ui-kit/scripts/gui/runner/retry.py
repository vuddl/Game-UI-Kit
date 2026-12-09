"""K8: one retry the same way, one retry another way, then stop and report.

A unit is one component of the run (state: runs.export.units.<id>):

    {"status": "pending" | "cut" | "passed" | "retry" | "stopped",
     "attempts": [{"n": 1, "method": "gen_sheet", "request": "...", "image": "<sha>", "at": "...",
                   "codes": [], "stage": null, "note": ""}],
     "stopped_because": [...], "reported": false}

Two more fields exist for a sprite that is clean but that the PLAN does not describe (export/triage.py):
`plan_fix` on a unit that waits for the plan to be corrected (status stays `cut`: no attempt and no
image is spent), and `plan_codes` on the attempt whose sprite the plan blocked. `use: n` names the
attempt whose image the master comes from when it is not the latest (an earlier image taken again).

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


# user 09/12 ("Sửa cả 3"): a variant is the base recoloured. The same recolour gives the same pixels, so a
# second try changes nothing, and it never falls back to drawing a new image (the Shop run spent 6 images on
# two variants that way). Its one attempt either passes, goes to the user (a clean recolour that differs from
# the demo is shown, composite M8), or stops for the user to look at; never an image.
ONE_ATTEMPT = ("variant",)


def alternate(method: str) -> str:
    table = P.load().runner("retry.alternate")
    return table.get(method, "gen_single")


def counted(unit: dict | None) -> list[dict]:
    """The attempts K8 counts: not the ones the user excused (user 06/12: attempts that failed because
    of the skill, fixed since, reopened with the user's own words: `excused` {quote, at, why})."""
    return [a for a in (unit or {}).get("attempts") or [] if not a.get("excused")]


def new_unit() -> dict:
    return {"status": "pending", "attempts": []}


def next_attempt(unit: dict | None, base_method: str) -> dict | None:
    """{"n", "method"} of the attempt the unit needs now, or None when the budget is used up."""
    max_attempts, same = limits()
    attempts = counted(unit)
    k = len(attempts) + 1                              # the K8 count; the attempt number goes on after excused ones
    n = len((unit or {}).get("attempts") or []) + 1
    if k > max_attempts:
        return None
    if k == 1:
        return {"n": n, "method": base_method}
    if base_method in ONE_ATTEMPT:
        return None
    if k <= same:
        return {"n": n, "method": attempts[0]["method"]}
    return {"n": n, "method": alternate(attempts[-1]["method"])}


def left(unit: dict | None) -> int:
    return max(0, limits()[0] - len(counted(unit)))


def start(unit: dict, method: str, **more) -> dict:
    """Append the attempt that is being made now (an image came in / a script method ran)."""
    attempt = {"n": len(unit["attempts"]) + 1, "method": method, "at": io.now(), "codes": [], "stage": None,
               **{k: v for k, v in more.items() if v is not None}}
    unit["attempts"].append(attempt)
    unit["status"] = "cut"
    unit.pop("reported", None)
    unit.pop("use", None)
    unit.pop("plan_fix", None)
    return attempt


def fail(unit: dict, codes: list[str], stage: str, note: str = "") -> str:
    """The latest attempt was blocked at `stage`. -> the new status: retry, or stopped after the last attempt."""
    attempt = unit["attempts"][-1]
    unit.pop("use", None)                      # the master in use failed: the next attempt is a new image
    attempt["codes"] = list(dict.fromkeys(list(attempt.get("codes") or []) + list(codes)))
    attempt["stage"] = stage
    if note:
        attempt["note"] = note
    if len(counted(unit)) >= limits()[0]:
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


def excuse(unit: dict, quote: str, why: str) -> int:
    """User 06/12: a stopped unit whose failed attempts were the skill's fault is opened again with the
    user's own words. Every failed attempt is marked excused (kept, shown in the report); K8 starts again."""
    n = 0
    for a in unit.get("attempts") or []:
        if (a.get("codes") or a.get("plan_codes")) and not a.get("excused"):
            a["excused"] = {"quote": quote, "at": io.now(), "why": why}
            n += 1
    unit["status"] = "retry"
    unit.pop("stopped_because", None)
    unit.pop("reported", None)
    unit.pop("use", None)
    return n


def history(unit: dict) -> list[dict]:
    return [{"n": a["n"], "method": a["method"], "stage": a.get("stage"), "codes": a.get("codes") or [],
             **({"excused": a["excused"]} if a.get("excused") else {}),
             **({"plan_codes": a["plan_codes"]} if a.get("plan_codes") else {}),
             **({"note": a["note"]} if a.get("note") else {})} for a in unit.get("attempts") or []]
