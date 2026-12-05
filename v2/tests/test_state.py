"""Slice 2: state, journal, pending question, delegation, reset, flow.state_consistent."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from gui.kit import io, paths
from gui.kit.errors import EXIT_GATE, EXIT_ROLE, EXIT_USER, GuiError
from gui.runner.run_gate import run_gate
from gui.state import delegation, machine, pending, reset, stages, store

SCRIPTS = Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"


def _err(fn, *a, **k) -> GuiError:
    with pytest.raises(GuiError) as exc:
        fn(*a, **k)
    return exc.value


def _gate(kit, name="flow.state_consistent"):
    return run_gate(name, {"kind": "kit", "path": kit.root})


def _write(kit, command, files: dict, external=None):
    """Write kit files as the run would (through the journal)."""
    def mutate(tx):
        for rel, text in files.items():
            tx.write_bytes(rel, text.encode("utf-8"))
        for target in external or []:
            tx.external_copy(str(target), "folder")
    return store.update(kit, mutate, "write", command)


@pytest.fixture
def approvals_ok(monkeypatch):
    """These tests are about the state machine. A review stage passes only through the signed
    ledger (runner/approval.py); that check has its own tests (test_export.py), so it is
    stubbed here and the stages are given a placeholder `approvals` list."""
    from types import SimpleNamespace

    from gui.runner import approval

    monkeypatch.setattr(approval, "require_signed",
                        lambda kit, require=None, stage=None: SimpleNamespace(details={"checked": []}))
    # review 4 (A1): flow.state_consistent also wants a passed review stage to point at records in force
    # in the ledger; that part is tested in test_review4_trust.py and stubbed here for the same reason
    from gui.gates import flow_state

    monkeypatch.setattr(flow_state, "_review_unsigned", lambda *a, **kw: None)


_SIGNED = [{"kind": "sprite_review", "subject": "stub"}]


def _pass_all(kit, command="export", upto=None):
    for name in stages.EXPORT_STAGES:
        if name in ("psd_build", "psd_qa", "psd_review"):
            machine.set_stage(kit, command, name, "skipped", reason="chỉ sprite PNG")
        else:
            _write(kit, command, {f"work/{name}.txt": name})
            machine.set_stage(kit, command, name, "passed", outputs=[f"work/{name}.txt"],
                              approvals=_SIGNED if name in stages.REVIEW_STAGES else None)
        if name == upto:
            break


def _setup_brief(kit):
    kit.write_json(paths.BRIEF_SETUP, {"schema": "gui.brief.setup/2", "name": "Game"})


# ----------------------------------------------------------------------- begin
def test_begin_start_continue_resume(kit):
    out = machine.begin(kit, "export")
    assert out["status"] == "START" and out["run_id"].startswith("exp_") and out["stage"] == "intake"
    assert machine.begin(kit, "export")["status"] == "CONTINUE"
    _setup_brief(kit)
    out = machine.begin(kit, "mockup")                       # the newest command wins
    assert out["status"] == "START" and out["left"] == "export"
    state = store.load(kit)
    assert state["current"] == "mockup" and state["runs"]["export"]["status"] == "paused"
    out = machine.begin(kit, "export")
    assert out["status"] == "RESUME" and out["left"] == "mockup"
    state = store.load(kit)
    assert state["runs"]["mockup"]["status"] == "paused" and state["runs"]["export"]["periods"] == 2
    assert state["runs"]["export"]["run_id"] == out["run_id"]


def test_needs_setup_only_for_wireframe_and_mockup(kit):
    for command in ("wireframe", "mockup"):
        err = _err(machine.begin, kit, command)
        assert err.code == "NEEDS_SETUP" and err.exit_code == EXIT_USER and err.extra["status"] == "NEEDS_SETUP"
    assert not kit.path(paths.STATE).exists()                # a refused begin writes nothing
    assert machine.begin(kit, "export")["status"] == "START"  # export is independent (QT-155)
    assert machine.begin(kit, "setup")["status"] == "START"
    assert _err(machine.begin, kit, "deploy").code == "COMMAND_UNKNOWN"


def test_state_file_schema_rev_journal_and_handoff(kit):
    machine.begin(kit, "export", {"command": "mockup", "screens": ["shop"]})
    machine.step(kit, "export", "đang đo ảnh nguồn")
    state = json.loads(kit.path(paths.STATE).read_text(encoding="utf-8"))
    assert state["schema"] == "gui.state/2" and state["rev"] == 2 and state["kit_id"] == kit.kit_id
    run = state["runs"]["export"]
    assert run["origin"] == {"command": "mockup", "screens": ["shop"]}        # G11: same write as begin
    assert run["step"] == "đang đo ảnh nguồn" and "baseline" not in run       # no mtime baseline (G14)
    assert state["writer"]["role"] == "main" and state["delegations"] == []
    lines = store.journal(kit)
    assert [(ln["seq"], ln["rev"], ln["op"]) for ln in lines] == [(1, 1, "begin"), (2, 2, "step")]
    assert all(ln["run_id"] == run["run_id"] and ln["state_sha256"] for ln in lines)
    assert lines[-1]["state_sha256"] == kit.sha(paths.STATE)
    handoff = kit.read_json(paths.HANDOFF)
    assert handoff["schema"] == "gui.handoff/2" and handoff["rev"] == 2 and handoff["pending_question"] is None
    assert handoff["runs"]["export"]["step"] == "đang đo ảnh nguồn"


def test_begin_after_done_starts_a_new_run(kit):
    first = machine.begin(kit, "setup")["run_id"]
    machine.done(kit, "setup")
    out = machine.begin(kit, "setup")
    assert out["status"] == "START" and out["run_id"] != first


# ------------------------------------------------------------------------ done
def test_done_is_blocked_while_a_question_waits(kit, approvals_ok):
    machine.begin(kit, "export")
    _pass_all(kit)
    q = pending.ask(kit, "question", "Giao luôn hay xem lại?", ["ship=Giao", "look=Xem lại"])
    err = _err(machine.done, kit, "export")
    assert err.code == "DONE_WITH_PENDING_QUESTION" and err.exit_code == EXIT_USER
    assert err.extra["question"]["id"] == q["id"]
    assert store.load(kit)["runs"]["export"]["status"] == "active"
    pending.answer(kit, q["id"], "ship", "giao luôn đi")
    out = machine.done(kit, "export")
    assert out["status"] == "DONE"
    state = store.load(kit)
    assert state["current"] is None and state["runs"]["export"]["finished"]
    for name in store.FLOW_GATES:
        assert _gate(kit, name).ok


def test_done_needs_the_last_stage_passed(kit, approvals_ok):
    machine.begin(kit, "export")
    err = _err(machine.done, kit, "export")
    assert err.code == "STAGE_NOT_PASSED" and err.exit_code == EXIT_GATE and err.extra["last_stage"] == "report"
    _pass_all(kit, upto="package")
    err = _err(machine.done, kit, "export")
    assert err.extra["unfinished"] == ["report"]
    assert _err(machine.done, kit, "mockup").code == "RUN_NOT_ACTIVE"


def test_a_question_asked_after_done_does_not_trip_the_flow_gates(kit):
    machine.begin(kit, "setup")
    machine.done(kit, "setup")
    machine.begin(kit, "export")
    pending.ask(kit, "question", "Thử lại hay dừng?", ["retry=Thử lại", "stop=Dừng"])
    assert _gate(kit, "flow.no_done_with_pending_question").ok
    assert _gate(kit, "flow.single_question_record").ok


# ---------------------------------------------------------------------- stages
def test_stage_rules(kit):
    machine.begin(kit, "export")
    assert _err(machine.set_stage, kit, "export", "deploy", "passed").code == "STAGE_UNKNOWN"
    err = _err(machine.set_stage, kit, "export", "intake", "passed")
    assert err.code == "STAGE_WITHOUT_ARTIFACT" and err.exit_code == EXIT_GATE      # a claim needs a file
    assert _err(machine.set_stage, kit, "export", "intake", "passed", outputs=["nope.txt"]).code == "FILE_MISSING"
    assert _err(machine.set_stage, kit, "export", "psd_build", "skipped").code == "SKIP_REASON_MISSING"
    _write(kit, "export", {"work/plan.txt": "plan"})
    err = _err(machine.set_stage, kit, "export", "plan", "passed", outputs=["work/plan.txt"])
    assert err.code == "STAGE_ORDER" and err.exit_code == EXIT_ROLE                 # no jumping ahead
    assert err.extra["unfinished"] == ["intake", "brief", "prepare"]
    _write(kit, "export", {"work/intake.txt": "a"})
    out = machine.set_stage(kit, "export", "intake", "passed", outputs=["work/intake.txt"])
    assert out["next_stage"] == "brief"
    rec = store.load(kit)["runs"]["export"]["stages"]["intake"]
    assert rec["outputs"] == [{"path": "work/intake.txt", "sha256": kit.sha("work/intake.txt")}]
    assert rec["inputs_sha"] == stages.inputs_sha([])


def test_changed_input_makes_the_stage_and_later_ones_stale(kit, approvals_ok):
    machine.begin(kit, "export")
    _write(kit, "export", {"inputs/shop.png": "v1", "work/a.txt": "a", "work/b.txt": "b", "work/c.txt": "c"})
    machine.set_stage(kit, "export", "intake", "passed", inputs=["inputs/shop.png"], outputs=["work/a.txt"])
    machine.set_stage(kit, "export", "brief", "passed", inputs=["work/a.txt"], outputs=["work/b.txt"],
                      approvals=_SIGNED)
    machine.set_stage(kit, "export", "prepare", "passed", inputs=["work/b.txt"], outputs=["work/c.txt"])
    machine.set_stage(kit, "export", "plan", "running")
    rec = store.load(kit)["runs"]["export"]["stages"]["brief"]
    assert rec["inputs_sha"] == stages.inputs_sha([{"path": "work/a.txt", "sha256": kit.sha("work/a.txt")}])
    assert _gate(kit).ok

    kit.write_bytes("work/b.txt", b"edited by hand")          # brief's output = prepare's input
    r = _gate(kit)                                            # the gate sees it before any write
    assert not r.ok and {"ARTIFACT_SHA_MISMATCH", "STAGE_INPUTS_STALE"} <= set(r.codes)
    out = machine.begin(kit, "export")                        # every state write re-checks inputs_sha
    assert out["status"] == "CONTINUE" and out["stale"]["stage"] == "brief"
    run = store.load(kit)["runs"]["export"]
    assert {n: s["status"] for n, s in run["stages"].items()} == {
        "intake": "passed", "brief": "stale", "prepare": "stale", "plan": "stale"}
    assert run["stage"] == "brief"
    assert store.journal(kit)[-1]["stale"]["export"]["marked"] == ["brief", "prepare", "plan"]
    assert _gate(kit).ok                                      # stale is an honest state


def test_inputs_sha_ignores_order():
    a = [{"path": "a", "sha256": "1"}, {"path": "b", "sha256": "2"}]
    assert stages.inputs_sha(a) == stages.inputs_sha(a[::-1]) != stages.inputs_sha(a[:1])


# --------------------------------------------------------------------- pending
def test_one_pending_question_at_a_time(kit):
    machine.begin(kit, "export")
    q = pending.ask(kit, "question", "Thử lại hay dừng?", ["retry=Thử lại", "stop=Dừng"], stage="masters")
    assert q["id"] == "q_0001" and q["status"] == "waiting" and q["blocks"] == {"command": "export",
                                                                                 "stage": "masters"}
    record = kit.read_json(paths.QUESTION)
    assert record["schema"] == "gui.question/2" and record["channel"] == "question"
    assert not kit.path(".gui/ask.json").exists()                       # one mechanism (Q2)
    assert kit.read_json(paths.HANDOFF)["pending_question"]["id"] == "q_0001"
    # a second chat asking again gets the SAME question back
    err = _err(pending.ask, kit, "question", "Câu khác?", ["a", "b"])
    assert err.code == "QUESTION_ALREADY_WAITING" and err.exit_code == EXIT_USER
    assert err.extra["question"]["id"] == "q_0001"
    assert kit.read_json(paths.QUESTION)["text"] == "Thử lại hay dừng?"
    assert _gate(kit, "flow.single_question_record").ok


def test_answer_needs_the_users_words_and_a_listed_option(kit):
    machine.begin(kit, "export")
    q = pending.ask(kit, "question", "Thử lại hay dừng?", ["retry=Thử lại", "stop=Dừng"])
    assert _err(pending.answer, kit, q["id"], "retry", "  ").code == "EVIDENCE_MISSING"
    assert _err(pending.answer, kit, q["id"], "maybe", "chắc vậy").code == "ANSWER_NOT_AN_OPTION"
    assert _err(pending.answer, kit, "q_9999", "retry", "thử lại").code == "QUESTION_NOT_FOUND"
    assert pending.waiting(kit)["id"] == q["id"]
    out = pending.answer(kit, q["id"], "retry", "thử lại đi")
    assert out["status"] == "answered" and out["answer"] == {"value": "retry", "label": "Thử lại"}
    record = kit.read_json(paths.QUESTION)
    assert record["evidence"] == "thử lại đi" and kit.read_json(paths.HANDOFF)["pending_question"] is None
    # the second chat answering the same question changes nothing
    again = pending.answer(kit, q["id"], "stop", "dừng")
    assert again["already"] == "answered" and kit.read_json(paths.QUESTION)["answer"]["value"] == "retry"
    assert pending.ask(kit, "question", "Tiếp?", ["y=Có", "n=Không"])["id"] == "q_0002"
    assert [ln["question"] for ln in store.journal(kit) if ln.get("question")] == [
        {"id": "q_0001", "status": "waiting"}, {"id": "q_0001", "status": "answered"},
        {"id": "q_0002", "status": "waiting"}]


def test_question_channel_limits(kit):
    machine.begin(kit, "export")
    assert _err(pending.ask, kit, "question", "Chọn?", ["a"]).code == "OPTIONS_INVALID"
    assert _err(pending.ask, kit, "question", "Chọn?", list("abcde")).code == "OPTIONS_INVALID"
    assert _err(pending.ask, kit, "question", "", ["a", "b"]).code == "QUESTION_EMPTY"
    assert _err(pending.ask, kit, "chat", "Chọn?", ["a", "b"]).code == "CHANNEL_INVALID"
    for stage in ("nineslice_review", "sprite_review", "psd_review", "plan_review", "brief"):
        err = _err(pending.ask, kit, "question", "Duyệt 9-slice?", ["ok=Duyệt", "no=Không"], stage=stage)
        assert err.code == "QUESTION_CHANNEL_FORBIDDEN" and err.exit_code == EXIT_ROLE
    assert pending.current(kit) is None


def test_form_question_cannot_be_answered_through_the_cli(kit):
    machine.begin(kit, "export")
    q = pending.ask(kit, "form", "Duyệt 9-slice", stage="nineslice_review", form="review", page_id="rv_55",
                    url="http://127.0.0.1:53124/", pid=4242)
    assert kit.read_json(paths.QUESTION)["url"] == "http://127.0.0.1:53124/"
    err = _err(pending.answer, kit, q["id"], "approve", "duyệt")
    assert err.code == "QUESTION_CHANNEL_FORBIDDEN" and pending.waiting(kit)
    assert pending.close_page(kit, "rv_other", "answered", answer={}) is None                   # not this page
    out = pending.close_page(kit, "rv_55", "answered", answer={"value": "approve", "approval_id": "ap_0021"})   # the form process
    assert out["status"] == "answered"


def test_cancel_needs_evidence(kit):
    machine.begin(kit, "export")
    pending.ask(kit, "question", "Thử lại hay dừng?", ["retry=Thử lại", "stop=Dừng"])
    assert _err(pending.cancel, kit, "").code == "EVIDENCE_MISSING"
    out = pending.cancel(kit, "thôi bỏ câu này")
    assert out["status"] == "cancelled" and kit.read_json(paths.QUESTION)["evidence"] == "thôi bỏ câu này"


# ------------------------------------------------------------------ delegation
def _later(hours=8.0) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


EVIDENCE = {"question_id": "q_0001", "quote": "cứ tự làm tới sáng mai, thêm tối đa 4 ảnh"}


def test_delegation_grant_and_expiry(kit):
    machine.begin(kit, "export")
    d = delegation.grant(kit, ["retry_generation", "reject_nineslice_to_fixed"], _later(8), EVIDENCE,
                         {"image_gen_extra": 4})
    assert d["id"] == "dg_01" and d["limits"] == {"image_gen_extra": 4} and d["evidence"]["quote"]
    state = store.load(kit)
    assert state["delegations"] == [d]
    assert delegation.allows(state, "retry_generation")["id"] == "dg_01"
    assert delegation.allows(state, "exceed_image_budget") is None                 # not in this grant
    assert kit.read_json(paths.HANDOFF)["delegations_active"][0]["id"] == "dg_01"
    # the same state read after the deadline: the permission is gone, the runner asks again
    after = datetime.now(timezone.utc) + timedelta(hours=9)
    assert delegation.allows(state, "retry_generation", after) is None
    assert delegation.active(state, after) == []
    assert delegation.allows(state, "retry_generation", d["expires_at"]) is None   # the deadline itself is expired


def test_expired_delegation_on_disk_is_not_active(kit):
    machine.begin(kit, "export")
    delegation.grant(kit, ["retry_generation"], _later(1), EVIDENCE)

    def expire(tx):
        tx.state["delegations"][0]["expires_at"] = "2026-01-01T00:00:00Z"
    store.update(kit, expire, "test")
    state = store.load(kit)
    assert delegation.allows(state, "retry_generation") is None
    assert kit.read_json(paths.HANDOFF)["delegations_active"] == []
    assert len(state["delegations"]) == 1                                          # kept as a record


def test_delegation_refusals(kit):
    machine.begin(kit, "export")
    assert _err(delegation.grant, kit, ["retry_generation"], "2020-01-01T00:00:00Z", EVIDENCE).code \
        == "DELEGATION_EXPIRY_INVALID"
    assert _err(delegation.grant, kit, ["retry_generation"], None, EVIDENCE).code == "DELEGATION_EXPIRY_INVALID"
    assert _err(delegation.grant, kit, ["retry_generation"], "tomorrow", EVIDENCE).code \
        == "DELEGATION_EXPIRY_INVALID"
    for kind in ("demo", "nineslice", "sprite_review", "psd_review", "export_source"):
        assert _err(delegation.grant, kit, ["retry_generation", kind], _later(), EVIDENCE).code \
            == "DELEGATION_SCOPE_FORBIDDEN"
    assert _err(delegation.grant, kit, ["anything"], _later(), EVIDENCE).code == "DELEGATION_SCOPE_UNKNOWN"
    assert _err(delegation.grant, kit, [], _later(), EVIDENCE).code == "DELEGATION_SCOPE_UNKNOWN"
    assert _err(delegation.grant, kit, ["retry_generation"], _later(), {"quote": "cứ làm"}).code \
        == "EVIDENCE_MISSING"
    assert _err(delegation.grant, kit, ["retry_generation"], _later(), {"approval_id": "ap_1"}).code \
        == "EVIDENCE_MISSING"
    assert _err(delegation.grant, kit, ["retry_generation"], _later(), EVIDENCE, {"skip_review": 1}).code \
        == "DELEGATION_LIMIT_INVALID"
    assert store.load(kit)["delegations"] == []
    d = delegation.grant(kit, ["retry_generation"], _later(), EVIDENCE)
    delegation.revoke(kit, d["id"])
    assert delegation.allows(store.load(kit), "retry_generation") is None


# ------------------------------------------------------------- role, rev, lock
def test_task_role_cannot_write_state(kit):
    machine.begin(kit, "export")
    task = paths.Kit(kit.root, role="task", task_id="t_0001")
    for call in (lambda: machine.begin(task, "export"), lambda: machine.step(task, "export", "x"),
                 lambda: pending.ask(task, "question", "?", ["a", "b"]), lambda: reset.reset(task)):
        err = _err(call)
        assert err.code == "ROLE_FORBIDDEN" and err.exit_code == EXIT_ROLE
    assert store.load(kit)["rev"] == 1


def test_rev_conflict(kit):
    machine.begin(kit, "export")
    rev = store.load(kit)["rev"]
    machine.step(kit, "export", "chat khác vừa ghi")
    err = _err(store.update, kit, lambda tx: None, "test", expect_rev=rev)
    assert err.code == "REV_CONFLICT" and store.load(kit)["rev"] == rev + 1


def test_lock_blocks_then_recovers_from_a_dead_writer(kit, monkeypatch):
    machine.begin(kit, "export")
    lock = kit.path(paths.LOCK)
    lock.write_text("999999 someone", encoding="utf-8")
    monkeypatch.setattr(store, "LOCK_TIMEOUT_S", 0.2)
    with pytest.raises(GuiError) as exc:
        with store.Lock(kit, 0.2):
            pass
    assert exc.value.code == "STATE_LOCKED" and lock.exists()
    old = time.time() - store.LOCK_STALE_S - 5
    os.utime(lock, (old, old))                               # the writer died long ago
    machine.step(kit, "export", "tiếp tục")
    assert not lock.exists() and store.load(kit)["runs"]["export"]["step"] == "tiếp tục"


WORKER = r"""
import sys
sys.path.insert(0, sys.argv[1])
from gui.kit import paths
from gui.state import store
kit = paths.Kit(sys.argv[2])
name, n = sys.argv[3], int(sys.argv[4])
for i in range(n):
    def bump(tx):
        c = tx.state["counters"]
        c["shared"] = c.get("shared", 0) + 1
        c[name] = c.get(name, 0) + 1
        tx.write_bytes(f"work/{name}_{i}.txt", name.encode())
    store.update(kit, bump, "bump", "export", check=(i == 0))
"""


def test_two_processes_writing_interleaved_lose_nothing(kit, tmp_path):
    machine.begin(kit, "export")
    n = 15
    script = tmp_path / "worker.py"
    script.write_text(WORKER, encoding="utf-8")
    procs = [subprocess.Popen([sys.executable, str(script), str(SCRIPTS), str(kit.root), name, str(n)],
                              stderr=subprocess.PIPE) for name in ("chat_a", "chat_b")]
    for p in procs:
        _, err = p.communicate(timeout=180)
        assert p.returncode == 0, err.decode("utf-8", "replace")
    state = store.load(kit)
    assert state["counters"]["shared"] == 2 * n and state["counters"]["chat_a"] == n == state["counters"]["chat_b"]
    assert state["rev"] == 1 + 2 * n
    lines = store.journal(kit)
    assert [ln["seq"] for ln in lines] == list(range(1, 2 * n + 2))
    assert [ln["rev"] for ln in lines] == list(range(1, 2 * n + 2))            # no rev written twice
    written = sorted(f["path"] for ln in lines for f in ln["files"])
    assert written == sorted(f"work/{c}_{i}.txt" for c in ("chat_a", "chat_b") for i in range(n))
    assert not kit.path(paths.LOCK).exists() and _gate(kit).ok


# ----------------------------------------------------------------------- reset
def test_reset_follows_the_journal(kit, tmp_path):
    kit.write_bytes("manifest.json", b'{"old": true}')                # exists before the run
    kit.write_bytes("fonts/keep.ttf", b"font")
    machine.begin(kit, "export")
    outside = tmp_path / "designer_folder"
    outside.mkdir()
    (outside / "shop.png").write_bytes(b"copy handed to the user")
    _write(kit, "export", {"manifest.json": '{"new": 1}', "elements/buttons/btn.png": "png1",
                           "components/plan.json": "plan"}, external=[outside])
    _write(kit, "export", {"manifest.json": '{"new": 2}', "elements/buttons/btn.png": "png2",
                           "mockups/shop__v1.json": "{}"})
    kit.write_bytes("components/plan.json", b"edited by the user after the run wrote it")
    pending.ask(kit, "question", "Thử lại hay dừng?", ["retry=Thử lại", "stop=Dừng"])
    old = time.time() - 86400 * 30
    os.utime(kit.path("elements/buttons/btn.png"), (old, old))        # mtime says "old": reset must not care
    os.utime(kit.path("fonts/keep.ttf"), None)                        # mtime says "new": not in the journal

    preview = reset.reset(kit, dry_run=True)
    assert preview["status"] == "DRY_RUN" and kit.path("mockups/shop__v1.json").exists()
    assert store.load(kit)["runs"]["export"]["status"] == "active"

    out = reset.reset(kit)
    assert out["status"] == "RESET" and out["removed"] == preview["removed"]
    assert sorted(out["removed"]) == ["elements/buttons/btn.png", "mockups/shop__v1.json"]
    assert out["restored"] == ["manifest.json"]
    assert out["kept"] == [{"path": "components/plan.json", "reason": "changed_after_run"}]
    assert kit.path("manifest.json").read_bytes() == b'{"old": true}'
    assert not kit.path("elements").exists() and not kit.path("mockups").exists()
    assert kit.path("components/plan.json").read_bytes().startswith(b"edited by the user")
    assert kit.path("fonts/keep.ttf").read_bytes() == b"font"
    # Q1: nothing outside the kit is deleted, only marked stale
    assert (outside / "shop.png").read_bytes() == b"copy handed to the user"
    state = store.load(kit)
    run = state["runs"]["export"]
    assert out["external_stale"] == [{"target": str(outside), "kind": "folder"}]
    assert [e["target"] for e in run["external"]["stale"]] == [str(outside)]
    assert run["status"] == "reset" and state["current"] is None
    assert kit.read_json(paths.QUESTION)["status"] == "superseded"
    assert store.journal(kit)[-1]["op"] == "reset"
    assert _gate(kit).ok and _gate(kit, "flow.single_question_record").ok
    assert _err(reset.reset, kit).code == "NOTHING_TO_RESET"
    assert machine.begin(kit, "export")["status"] == "START"


def test_reset_touches_only_the_run_it_resets(kit):
    _setup_brief(kit)
    machine.begin(kit, "mockup")
    _write(kit, "mockup", {"demos/shop/a.png": "demo"})
    machine.begin(kit, "export")
    _write(kit, "export", {"elements/a.png": "sprite"})
    out = reset.reset(kit)                                            # current = export
    assert out["command"] == "export" and out["removed"] == ["elements/a.png"]
    assert kit.path("demos/shop/a.png").exists()
    assert store.load(kit)["runs"]["mockup"]["status"] == "paused"
    out = reset.reset(kit, "mockup")
    assert out["removed"] == ["demos/shop/a.png"]


def test_reset_never_undoes_the_approval_ledger(kit):
    machine.begin(kit, "export")
    _write(kit, "export", {"approvals/ledger.jsonl": '{"id": "ap_0001"}\n', "elements/a.png": "x"})
    out = reset.reset(kit)
    assert out["kept"] == [{"path": "approvals/ledger.jsonl", "reason": "protected"}]
    assert kit.path("approvals/ledger.jsonl").exists() and not kit.path("elements/a.png").exists()


def test_run_files_cannot_be_written_under_gui(kit):
    machine.begin(kit, "export")
    assert _err(_write, kit, "export", {".gui/state.json": "{}"}).code == "PATH_RESERVED"


# ------------------------------------------------- gate flow.state_consistent
def _edit_state(kit, fn):
    state = json.loads(kit.path(paths.STATE).read_text(encoding="utf-8"))
    fn(state)
    kit.write_json(paths.STATE, state)        # by hand, around the store


def test_state_consistent_gate(kit):
    r = _gate(kit)
    assert not r.ok and r.codes == ["FLOW_STATE_MISSING"]
    machine.begin(kit, "export")
    _write(kit, "export", {"work/a.txt": "a"})
    machine.set_stage(kit, "export", "intake", "passed", outputs=["work/a.txt"])
    assert _gate(kit).ok

    cases = {
        "PASSED_WITHOUT_ARTIFACT": lambda s: s["runs"]["export"]["stages"].update(brief={"status": "passed"}),
        "STAGE_ORDER_BROKEN": lambda s: s["runs"]["export"]["stages"].update(
            plan={"status": "passed", "inputs": [], "inputs_sha": stages.inputs_sha([]),
                  "outputs": [{"path": "work/a.txt", "sha256": kit.sha("work/a.txt")}]}),
        "ARTIFACT_SHA_MISMATCH": lambda s: s["runs"]["export"]["stages"]["intake"]["outputs"][0].update(
            sha256="0" * 64),
        "ARTIFACT_MISSING": lambda s: s["runs"]["export"]["stages"]["intake"]["outputs"].append(
            {"path": "work/ghost.txt", "sha256": "0" * 64}),
        "ARTIFACT_OUTSIDE_KIT": lambda s: s["runs"]["export"]["stages"]["intake"]["outputs"].append(
            {"path": "../other/a.txt", "sha256": "0" * 64}),
        "INPUTS_SHA_MISMATCH": lambda s: s["runs"]["export"]["stages"]["intake"].update(inputs_sha="x"),
        "SKIP_WITHOUT_REASON": lambda s: s["runs"]["export"]["stages"].update(brief={"status": "skipped"}),
        "ACTIVE_NOT_CURRENT": lambda s: s["runs"].update(setup={"status": "active", "stages": {}}),
        "CURRENT_NOT_ACTIVE": lambda s: s["runs"]["export"].update(status="paused"),
        "DONE_RUN_UNFINISHED": lambda s: (s["runs"]["export"].update(status="done", finished=io.now()),
                                          s.update(current=None)),
        "STATE_SCHEMA_INVALID": lambda s: s.update(schema="gui.state/1"),
    }
    good = kit.path(paths.STATE).read_bytes()
    for code, edit in cases.items():
        _edit_state(kit, edit)
        r = _gate(kit)
        assert not r.ok and code in r.codes, (code, r.codes)
        kit.write_bytes(paths.STATE, good)
    assert _gate(kit).ok


def test_state_consistent_rejects_the_old_state_format():
    old = Path(__file__).resolve().parent / "regression" / "fixtures" / "data" / "kits" / "as94"
    r = run_gate("flow.state_consistent", {"kind": "kit", "path": old})
    assert not r.ok and r.codes == ["STATE_SCHEMA_INVALID"]


def test_a_write_that_breaks_the_flow_gates_is_rolled_back(kit):
    machine.begin(kit, "export")
    before = {p: kit.path(p).read_bytes() for p in (paths.STATE, paths.HANDOFF, paths.JOURNAL)}

    def cheat(tx):                          # "done" without the stages, and a file written on the way
        tx.write_bytes("export/delivery_report.json", b"{}")
        tx.state["runs"]["export"].update(status="done", finished=io.now())
        tx.state["current"] = None
    err = _err(store.update, kit, cheat, "cheat", "export")
    assert err.code == "STATE_GATE_BLOCKED" and err.exit_code == EXIT_GATE
    assert "DONE_RUN_UNFINISHED" in err.extra["codes"]
    assert {p: kit.path(p).read_bytes() for p in before} == before
    assert not kit.path("export/delivery_report.json").exists() and not kit.path(paths.LOCK).exists()

    def waiting_in_step(tx):                # G4: a pending question written as a step text
        tx.state["runs"]["export"]["step"] = "chờ trả lời của người dùng"
    err = _err(store.update, kit, waiting_in_step, "cheat", "export")
    assert "PENDING_QUESTION_OUTSIDE_RECORD" in err.extra["codes"]
    assert store.load(kit)["rev"] == 1
