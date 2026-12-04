"""Flow gates: command state vs pending questions (Q2, G4).

They read the OLD skill's session files (.gui/state.json, .gui/question.json,
.gui/handoff.json; F-scripts.md 6.7) to catch wrong states in old kits. The
rebuilt skill will have its own state schema and these gates will move to it.
"""

from __future__ import annotations

from datetime import datetime

from . import GateResult, gate
from ._params import typed
from ._data_common import first_path, load_json_opt

_DEFAULT_MARKERS = (
    "clarification pending",
    "question pending",
    "pending answer",
    "awaiting answer",
    "awaiting user answer",
    "waiting for answer",
    "chờ trả lời",
    "chờ người dùng trả lời",
)


def _time(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else None


def _session(kit, record: str = ".gui/question.json"):
    """(state, question, handoff); state is None when .gui/state.json is absent or unreadable."""
    state = load_json_opt(kit / ".gui" / "state.json")
    if not isinstance(state, dict) or not isinstance(state.get("runs"), dict):
        state = None
    question = load_json_opt(kit / record)
    handoff = load_json_opt(kit / ".gui" / "handoff.json")
    return state, question, handoff


@gate("flow.no_done_with_pending_question")
def no_done_with_pending_question(spec, params):
    """No command may be marked done while a question is still waiting (QT-047, G4).

    Pending = .gui/question.json status "waiting", or handoff.pending_question set.
    A run with status "done" finished at/after the question was created (or
    with no finish time) -> DONE_WITH_PENDING_QUESTION. No readable
    .gui/state.json with runs -> FLOW_STATE_MISSING.
    """
    kit = first_path(spec["path"])
    state, question, handoff = _session(kit)
    if state is None:
        return GateResult.failed("FLOW_STATE_MISSING", note=".gui/state.json with runs is required")
    pending = []
    if isinstance(question, dict) and question.get("status") == "waiting":
        pending.append({"source": "question.json", "text": question.get("text"), "created": question.get("created")})
    if isinstance(handoff, dict) and handoff.get("pending_question"):
        hq = handoff["pending_question"]
        pending.append({"source": "handoff.json", "text": hq.get("text") if isinstance(hq, dict) else hq,
                        "created": hq.get("created") if isinstance(hq, dict) else None})
    if not pending:
        return GateResult.passed(pending=[])

    bad = []
    for q in pending:
        asked = _time(q.get("created"))
        for name, run in (state.get("runs") or {}).items():
            if (run or {}).get("status") != "done":
                continue
            finished = _time(run.get("finished"))
            if asked is None or finished is None or finished >= asked:
                bad.append({"run": name, "finished": run.get("finished"), "question": q})
    if bad:
        return GateResult.failed("DONE_WITH_PENDING_QUESTION", done_runs=bad)
    return GateResult.passed(pending=pending)


@gate("flow.single_question_record")
@typed(legacy_pending_markers="str_list", question_record="str")
def single_question_record(spec, params):
    """A pending question exists only in the question record (Q2, G4).

    A run step text containing a pending-question marker (params
    legacy_pending_markers plus built-in ones) while the question record
    (params question_record, default .gui/question.json) is not "waiting"
    -> PENDING_QUESTION_OUTSIDE_RECORD. A waiting record not mirrored in
    handoff.pending_question (or the reverse) -> QUESTION_HANDOFF_MISMATCH.
    No readable .gui/state.json with runs -> FLOW_STATE_MISSING.
    """
    kit = first_path(spec["path"])
    record = params.get("question_record", ".gui/question.json")
    state, question, handoff = _session(kit, record)
    if state is None:
        return GateResult.failed("FLOW_STATE_MISSING", note=".gui/state.json with runs is required")
    markers = list(dict.fromkeys([m.lower() for m in params.get("legacy_pending_markers", [])] + list(_DEFAULT_MARKERS)))
    waiting = isinstance(question, dict) and question.get("status") == "waiting"

    outside = []
    for name, run in (state.get("runs") or {}).items():
        step = str((run or {}).get("step", "")).lower()
        hit = [m for m in markers if m in step]
        if hit:
            outside.append({"run": name, "markers": hit, "status": (run or {}).get("status")})

    codes = []
    if outside and not waiting:
        codes.append("PENDING_QUESTION_OUTSIDE_RECORD")
    if isinstance(handoff, dict):
        if waiting != bool(handoff.get("pending_question")):
            codes.append("QUESTION_HANDOFF_MISMATCH")
    details = {
        "question_status": question.get("status") if isinstance(question, dict) else None,
        "markers_in_steps": outside,
        "handoff_pending": (handoff or {}).get("pending_question") if isinstance(handoff, dict) else None,
    }
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)
