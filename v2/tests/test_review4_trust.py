"""Review 4 (rebuild/reviews/2026-12-05-slices-1-6-review.md), trust and flow group.

The reviewer played a cheating agent (c1.py ... c9.py): these tests replay each of those moves
on the small sample kit and expect the script to refuse it now.

    A1  a review stage marked passed by editing .gui/state.json; the image budget set in the state
    A2  briefs/export.json edited after the form, or the brief of an earlier run reused
    B1  two GETs of the same bytes at once; an exception in do_GET
    B2  package / done with a skill that differs from integrity.json
    B3  PSD / zip / pressed / disabled are not offered by the form
    B4  the retry reserve on the plan page, counting at `generate`, ONE question, quotes in the report
    B5  `export plan` refuses the very plan the user refused
    B10 the state lock is kept fresh while it is held
    B12 a plan that leaves visible UI out (PLAN_COVERAGE_LOW)
    B13 the form sent again mid-run opens with the earlier answers
    docs notes (1) (4) (5) (6) (7) (9) (10) (11) and the small items
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest

import _export_helpers as EH
from _ask_helpers import Browser, keyhome, vkit  # noqa: F401
from _sprite_helpers import K, home_png, next_, pause_png, start, two_screen_plan

from gui.ask import approvals as AP
from gui.ask import server
from gui.kit import paths
from gui.kit.errors import GuiError
from gui.runner.run_gate import run_gate
from gui.state import stages as S
from gui.state import store

SKILL = Path(__file__).resolve().parents[1] / "game-ui-kit"


def gate(kit, name):
    return run_gate(name, {"kind": "kit", "path": kit.root})


def state_file(kit) -> dict:
    return json.loads(kit.path(paths.STATE).read_text(encoding="utf-8"))


def write_state(kit, state: dict) -> None:
    kit.path(paths.STATE).write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")


def at_masters(kit) -> dict:
    """begin -> form -> plan -> the user approves it: the first `generate` action."""
    return start(kit, {"Home.png": home_png(), "Pause.png": pause_png()}, lambda names: two_screen_plan(*names))


# ======================================================================= A1

def test_a1_forged_plan_review_and_budget_in_the_state_are_refused(kit):
    """c4.py: plan_review set to passed in state.json (right inputs_sha) and approved_max = 50."""
    EH.to_review_stage(kit)
    k = K(kit)
    assert next_(kit)[0]["action"] == "ask_review"
    run_ = store.load(kit)["runs"]["export"]
    kit.write_json(paths.PLAN_REVIEW, {"schema": "gui.plan_review/2", "run_id": run_["run_id"], "approvals": [],
                                       "plan_sha256": kit.sha(paths.PLAN), "image_gen_max": 50})
    state = state_file(kit)
    r = state["runs"]["export"]
    ins = [{"path": paths.PLAN, "sha256": kit.sha(paths.PLAN)}]
    r["stages"]["plan_review"] = {"status": "passed", "at": "2026-12-04T19:00:00Z", "inputs": ins,
                                  "inputs_sha": S.inputs_sha(ins),
                                  "outputs": [{"path": paths.PLAN_REVIEW, "sha256": kit.sha(paths.PLAN_REVIEW)}]}
    r["image_gen"]["approved_max"] = 50
    r["stage"] = "masters"
    write_state(kit, state)
    assert "REVIEW_NOT_SIGNED" in gate(kit, "flow.state_consistent").codes

    from gui.export import masters as M
    from gui.export import required

    assert M.allowed(kit, store.load(kit)["runs"]["export"]) == 0          # the state's number means nothing
    assert required.lost(kit, store.load(kit)["runs"]["export"])["stage"] == "plan_review"
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "plan_review"), action
    assert store.load(kit)["runs"]["export"]["stages"]["plan_review"]["status"] == "running"
    assert gate(kit, "flow.state_consistent").ok
    payload, code = EH.run("export", "add-image", "--request", "s1_1__a1", "--file", kit.path(paths.PLAN), *k)
    assert code == 5                                                       # no image can be handed in


def test_a1_budget_comes_from_the_signed_plan_record(kit):
    """c1.py C: approved_max = 99 written into the state after the plan was approved changes nothing."""
    action = at_masters(kit)
    assert action["budget"] == {"approved_max": 2, "retry_reserve": 1, "extra_granted": 0, "used": 1, "left": 2}
    state = state_file(kit)
    state["runs"]["export"]["image_gen"]["approved_max"] = 99
    write_state(kit, state)
    from gui.export import masters as M

    assert M.budget(kit, store.load(kit)["runs"]["export"])["left"] == 2
    action, _ = next_(kit)
    assert action["action"] == "generate" and action["budget"]["left"] == 2   # the same request, counted once


# ======================================================================= A2

def test_a2_a_brief_edited_after_the_form_is_not_used(kit):
    """c2.py D: every source set to redraw (looser thresholds) and pressed added, by hand."""
    at_masters(kit)
    brief = kit.read_json(paths.BRIEF_EXPORT)
    for s in brief["sources"]:
        s["fidelity_mode"] = "redraw"
    brief["requested_states"] = ["pressed"]
    kit.write_json(paths.BRIEF_EXPORT, brief)
    from gui.runner import approval as A

    assert not A.check_brief(kit, store.load(kit)["runs"]["export"]).ok
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (2, "fix", "brief"), action
    assert action["codes"][0] == "BRIEF_NOT_SIGNED" and "ask open export" in action["open"]
    with pytest.raises(GuiError) as exc:
        A.require_brief(kit, store.load(kit)["runs"]["export"])
    assert exc.value.code == "BRIEF_NOT_SIGNED"


def test_a2_the_brief_of_an_earlier_run_is_not_reused(kit):
    """c3.py F: a new run, the old brief put back with a fresh `submitted` (and even this run's id)."""
    at_masters(kit)
    old = kit.read_json(paths.BRIEF_EXPORT)
    images = {s["image"]["path"]: kit.path(s["image"]["path"]).read_bytes() for s in old["sources"]}
    assert EH.run("reset", *K(kit))[1] == 0
    assert EH.run("export", "begin", *K(kit))[1] == 0
    run_ = store.load(kit)["runs"]["export"]
    assert next_(kit)[0]["action"] == "ask_form"
    kit.write_json(paths.BRIEF_EXPORT, old)                   # the old brief as it was: not of this run
    assert next_(kit)[0]["action"] == "ask_form"
    for rel, data in images.items():                          # ... then with its images and this run's id and time
        kit.path(rel).parent.mkdir(parents=True, exist_ok=True)
        kit.path(rel).write_bytes(data)
    old.update(submitted=run_["started"], run_id=run_["run_id"])
    kit.write_json(paths.BRIEF_EXPORT, old)
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (2, "fix", "brief"), action
    assert action["codes"][0] == "BRIEF_NOT_SIGNED"           # no export_brief line of this run signs it


def test_a2_plan_page_shows_the_redraw_screens(kit):
    EH.to_plan_stage(kit, fields={"Shop.png": {"fidelity_redraw": True}})
    payload, code = EH.run("export", "plan", "--from", EH.write_draft(kit, EH.good_plan()), *K(kit))
    assert code == 0, payload
    from gui.export import reviews

    spec = reviews.build(kit.root, "plan_review")
    assert "chế độ vẽ lại (ngưỡng nới)" in spec["items"][1]["title"]
    assert "vẽ lại" in spec["items"][0]["details"] and spec["items"][1]["verdict"]


# ======================================================================= B1

def test_b1_two_requests_for_the_same_bytes_at_once(tmp_path):
    kit = tmp_path / "kit"
    kit.mkdir()
    data = b"\x89PNG same bytes" * 5000
    out, errors = [], []

    def go():
        try:
            out.append(AP.shown_copy(kit, data, ".png"))
        except Exception as exc:                 # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors and len({o["path"] for o in out}) == 1
    target = kit / out[0]["path"]
    assert target.read_bytes() == data and not list(target.parent.glob("*.tmp"))


def test_b1_two_parallel_gets_on_a_review_page_and_no_empty_reply(vkit, monkeypatch):
    from _ask_helpers import png, review_spec

    png(vkit / "a/min.png", (10, 20, 30))
    png(vkit / "a/max.png", (10, 20, 30))                  # min == max: the same bytes
    srv = server.start(vkit, server.ReviewPage(vkit, review_spec([{
        "subject": {"type": "element", "id": "x"}, "images": [{"role": "build", "path": "a/min.png"},
                                                              {"role": "build", "path": "a/max.png"}]}])))
    try:
        b = Browser(srv).open()
        keys = [i["key"] for i in b.spec()["items"][0]["images"]]
        got = []
        threads = [threading.Thread(target=lambda key=key: got.append(b.img(key))) for key in keys * 3]
        [t.start() for t in threads]
        [t.join() for t in threads]
        assert [c for c, _ in got] == [200] * 6 and all(len(d) > 50 for _, d in got)
        monkeypatch.setattr(AP, "shown_copy", lambda *a, **kw: (_ for _ in ()).throw(OSError("disk")))
        code, data = b.img(keys[0])
        assert code == 500 and "error" in data                # an answer, never an empty reply
    finally:
        srv.stop()


# ======================================================================= B2

def test_b2_package_and_done_check_the_skill_integrity(kit, monkeypatch):
    from gui.export import package as PK
    from gui.kit import integrity

    monkeypatch.setattr(integrity, "check", lambda *a, **kw: {"status": "changed", "changed": ["scripts/gui/x.py"],
                                                               "missing": [], "extra": [], "tree_sha256": "0"})
    with pytest.raises(GuiError) as exc:
        PK.check_integrity()
    assert exc.value.code == "SKILL_INTEGRITY_FAILED"
    assert EH.run("export", "begin", *K(kit))[1] == 0
    payload, code = EH.run("export", "done", *K(kit))
    assert code == 2 and payload["code"] == "STAGE_NOT_PASSED"     # nothing delivered yet: the stage answers first
    payload, code = EH.run("export", "package", *K(kit))
    assert code == 5                                       # not at package: the stage guard answers first


    def packaged(tx):
        tx.state["runs"]["export"]["stages"]["package"] = {"status": "passed"}

    store.update(kit, packaged, "test.packaged", "export", check=False)
    with pytest.raises(GuiError) as exc:
        PK.verify(kit)                                     # `export done` after a delivery
    assert exc.value.code == "SKILL_INTEGRITY_FAILED"


def test_b2_next_stops_instead_of_sending_the_model_back_to_package(kit, monkeypatch):
    """AS94 trial 05/12: with a changed skill `package` refused and `next` answered "run package" for ever."""
    from gui.export import flow
    from gui.kit import integrity

    monkeypatch.setattr(integrity, "check", lambda *a, **kw: {"status": "changed", "changed": ["scripts/gui/x.py"],
                                                               "missing": [], "extra": [], "tree_sha256": "0"})
    assert EH.run("export", "begin", *K(kit))[1] == 0
    action, code = flow._package(kit, store.load(kit)["runs"]["export"])
    assert action["action"] == "stop_report" and action["code"] == "SKILL_INTEGRITY_FAILED" and code == 2
    assert action["integrity"]["changed"] == ["scripts/gui/x.py"]


# ======================================================================= B3

def test_b3_form_does_not_offer_what_cannot_be_delivered(vkit):
    from gui.ask import forms

    form = forms.load_form("export", vkit)
    ids = {q["id"]: q for q in form["questions"]}
    assert [o["value"] for o in ids["format"]["options"]] == ["sprites_png", "ui_kit", "screen_psd"]   # screen PSD: P5
    assert "requested_states" not in ids
    assert set(forms.NOT_YET["export"]["format"]) == {"components_psd", "zip"}


# ======================================================================= B4

def test_b4_reserve_set_on_the_plan_page_is_signed(kit):
    EH.to_review_stage(kit)
    srv = server.start(kit.root, server.make_page(kit.root, "stage", "plan_review"))
    try:
        b = Browser(srv).open()
        spec = b.spec()
        b.view_all(spec)
        first = spec["items"][0]
        assert first["inputs"][0]["id"] == "retry_reserve" and first["inputs"][0]["default"] == 1
        decisions = {it["id"]: {"value": "approve", "note": ""} for it in spec["items"]}
        decisions[first["id"]]["inputs"] = {"retry_reserve": 999}
        code, data = b.submit(decisions=decisions)
        assert code == 400 and first["id"] in data["fields"]
        decisions[first["id"]]["inputs"] = {"retry_reserve": 0}
        assert b.submit(decisions=decisions)[0] == 200
    finally:
        srv.stop()
    run_ = store.load(kit)["runs"]["export"]
    rec = AP.effective(kit.root)["records"][("production_plan", "plan", run_["run_id"])]
    assert rec["binds"]["retry_reserve"] == 0 and rec["binds"]["image_gen_max"] == 2
    action, _ = next_(kit)
    assert action["action"] == "generate" and action["budget"] == {
        "approved_max": 2, "retry_reserve": 0, "extra_granted": 0, "used": 1, "left": 1}
    assert action["read"] == ["references/sprite.md#sinh-anh"]


def _approve_plan(kit, reserve: int) -> None:
    srv = server.start(kit.root, server.make_page(kit.root, "stage", "plan_review"))
    try:
        b = Browser(srv).open()
        spec = b.spec()
        b.view_all(spec)
        decisions = {it["id"]: {"value": "approve", "note": ""} for it in spec["items"]}
        decisions[spec["items"][0]["id"]]["inputs"] = {"retry_reserve": reserve}
        assert b.submit(decisions=decisions)[0] == 200
    finally:
        srv.stop()


def test_b4_counted_at_generate_one_question_and_the_quote_in_the_run(kit, tmp_path):
    from _sprite_helpers import hand_in

    EH.to_review_stage(kit)
    _approve_plan(kit, 0)                                  # no spare image: 2 in all
    action, _ = next_(kit)                                 # s1_1__a1 handed out: counted now
    assert (action["request"], action["budget"]["used"]) == ("s1_1__a1", 1)
    assert next_(kit)[0]["budget"]["used"] == 1            # asking again does not count it twice
    payload, code = hand_in(kit, action, tmp_path, extra_blob=True)
    assert code == 2 and payload["budget"]["used"] == 1    # a failed cut: counted once, at generate
    action, code = next_(kit)                              # retry a2 + s1_2__a1 still to come: 2 more, 1 left
    assert (code, action["action"]) == (3, "ask_question"), action
    assert len(action["waiting_requests"]) == 2 and "thiếu 1" in action["question"]["text"]
    assert next_(kit)[0]["question"]["id"] == action["question"]["id"]                       # ONE question
    assert EH.run("question", "answer", "--id", action["question"]["id"], "--value", "allow",
                  "--evidence", "ừ cho gen thêm đi", *K(kit))[1] == 0
    run_ = store.load(kit)["runs"]["export"]
    assert run_["answers"][-1]["quote"] == "ừ cho gen thêm đi" and run_["answers"][-1]["value"] == "allow"
    action, _ = next_(kit)
    assert action["action"] == "generate" and action["budget"]["extra_granted"] == 1
    from gui.export import masters as M

    assert M.sync_requests(kit) == []                      # nothing handed out is cancelled while still needed


# ======================================================================= B5

def test_b5_the_refused_plan_is_refused_at_once(kit):
    EH.to_review_stage(kit)
    EH.review_in_process(kit, value="reject", note="thiếu icon tim")
    assert next_(kit)[0]["codes"] == ["PLAN_REJECTED_BY_USER"]
    payload, code = EH.run("export", "plan", "--from", EH.write_draft(kit, EH.good_plan()), *K(kit))
    assert code == 2 and payload["code"] == "PLAN_REJECTED_BY_USER"
    assert any("thiếu icon tim" in n for n in payload["user_notes"])


# ======================================================================= B10

def test_b10_a_held_lock_is_not_taken_for_a_dead_one(kit, monkeypatch):
    monkeypatch.setattr(store, "LOCK_STALE_S", 0.6)
    held = threading.Event()
    release = threading.Event()

    def holder():
        with store.Lock(kit):
            held.set()
            release.wait(5)

    t = threading.Thread(target=holder)
    t.start()
    held.wait(5)
    time.sleep(1.0)                                         # longer than LOCK_STALE_S: only the heartbeat keeps it
    with pytest.raises(GuiError) as exc:
        with store.Lock(kit, timeout=0.8):
            pass
    assert exc.value.code == "STATE_LOCKED"
    release.set()
    t.join()
    with store.Lock(kit, timeout=2):
        pass
    lock = kit.path(paths.LOCK)
    lock.write_text("99999 dead")                           # a writer that died: no heartbeat, taken over
    old = time.time() - 5
    import os

    os.utime(lock, (old, old))
    with store.Lock(kit, timeout=2):
        pass


# ======================================================================= B12

def test_b12_a_plan_that_leaves_ui_out_is_refused(kit):
    """c8.py "drop 4 components": the bar (track, fill, thumb) and the close icon left out of the popup."""
    EH.to_plan_stage(kit, {"Home.png": home_png(), "Pause.png": pause_png()})

    def drop(p):
        for c in ("bar_track", "bar_fill", "bar_thumb", "icon_close"):
            p["components"].pop(c)
        p["sheets"]["s1"]["components"] = [c for c in p["sheets"]["s1"]["components"] if c in p["components"]]

    payload, code = EH.run("export", "plan", "--from", EH.write_draft(kit, EH.edit(two_screen_plan(), drop)), *K(kit))
    assert code == 2 and payload["codes"] == ["PLAN_COVERAGE_LOW"], payload
    prob = payload["problems"][0]
    assert prob["layout"] == "pause__v1" and prob["coverage"] < prob["minimum"] and prob["largest_gap"]
    x, y, w, h = prob["largest_gap"]
    assert x < 320 and x + w > 120 and y < 234 and y + h > 208          # it points at the bar that is missing
    payload, code = EH.run("export", "plan", "--from", EH.write_draft(kit, two_screen_plan()), *K(kit))
    assert code == 0 and payload["gate"]["ok"]


def test_b12_coverage_measure_on_the_sample_and_on_a_textured_panel(tmp_path):
    from gui.gates import _plan_coverage as PC

    (tmp_path / "pause.png").write_bytes(pause_png())
    full = PC.measure(tmp_path / "pause.png", two_screen_plan(), "pause__v1", 40)
    no_title = PC.measure(tmp_path / "pause.png", {**two_screen_plan(), "texts": []}, "pause__v1", 40)
    assert full["coverage"] > 0.98 and no_title["coverage"] < full["coverage"]
    (tmp_path / "shop.png").write_bytes(EH.target_png())           # a panel striped all over: its own texture
    assert PC.measure(tmp_path / "shop.png", EH.good_plan(), "shop__v1", 40)["coverage"] == 1.0


# ======================================================================= B13

def test_b13_the_form_sent_again_opens_with_the_earlier_answers(kit):
    at_masters(kit)
    page = server.FormPage(kit.root, "export")
    spec = page.public_spec()
    assert spec["prefill_answers"]["format"] == ["sprites_png"]
    files = spec["prefill"]["screens"]
    assert [f["name"].lower() for f in files] == ["home.png", "pause.png"] and all("fields" in f for f in files)
    srv = server.start(kit.root, page)
    try:
        b = Browser(srv).open()
        sp = b.spec()
        keys = [f["key"] for f in sp["prefill"]["screens"]]
        for key in keys:
            assert b.img(key)[0] == 200
        code, data = b.submit(answers={**sp["prefill_answers"], "source": "provided",
                                       "screens": [{"key": key, "fields": f.get("fields") or {}}
                                                   for key, f in zip(keys, sp["prefill"]["screens"])]})
        assert code == 200, data
    finally:
        srv.stop()
    brief = kit.read_json(paths.BRIEF_EXPORT)
    assert [s["screen"] for s in brief["sources"]] == ["home", "pause"]


# ================================================================== docs notes

def test_note1_an_earlier_delivery_is_moved_to_the_archive_not_asked(kit):
    from gui.export import flow, package as PK

    assert EH.run("export", "begin", *K(kit))[1] == 0
    kit.path(f"{paths.DELIVERY_DIR}/UI/x.png").parent.mkdir(parents=True)
    kit.path(f"{paths.DELIVERY_DIR}/UI/x.png").write_bytes(b"old")
    kit.write_json(paths.DELIVERY_REPORT, {"run_id": "exp_old"})
    run_ = store.load(kit)["runs"]["export"]
    assert PK.old_delivery(kit, run_) == {"files": 1, "run_id": "exp_old"}
    assert PK.archive_dir(kit, PK.old_delivery(kit, run_)) == "export/archive/exp_old"
    action, code = flow._package(kit, run_)
    assert (code, action["action"]) == (0, "run") and action["run"].split(" --kit")[0].endswith("export package")
    assert "export/archive/exp_old" in action["message"]
    kit.path("export/archive/exp_old").mkdir(parents=True)          # a folder already taken gets a number
    assert PK.archive_dir(kit, PK.old_delivery(kit, run_)) == "export/archive/exp_old_2"


def test_note4_unrequested_state_files_the_script_made_are_removed_by_it(kit):
    from gui.export import flow

    assert EH.run("export", "begin", *K(kit))[1] == 0

    def mine(tx):
        tx.write_bytes("elements/buttons/btn_ok_pressed.png", b"x")

    store.update(kit, mine, "test.write", "export")
    foreign = kit.path("art/icon_back_disabled.png")
    foreign.parent.mkdir(parents=True)
    foreign.write_bytes(b"y")

    def blocked(tx):
        tx.state["runs"]["export"]["stages"]["sprites"] = {
            "status": "blocked", "codes": ["STATE_NOT_REQUESTED"], "at": "x",
            "problems": [{"gate": "sprite.unrequested_states", "offenders": [
                {"name": "btn_ok_pressed", "state": "pressed"}, {"name": "icon_back_disabled", "state": "disabled"}]}]}

    store.update(kit, blocked, "test.block", "export", check=False)
    action, code = flow._sprites(kit, store.load(kit)["runs"]["export"])
    assert (code, action["action"], action["files"]) == (3, "stop_report", ["art/icon_back_disabled.png"])
    assert not kit.path("elements/buttons/btn_ok_pressed.png").exists() and foreign.exists()


def test_note5_6_wait_default_and_runnable_commands(kit):
    from gui import cli
    from gui.policy import policy as P

    args = cli.build_parser().parse_args(["ask", "wait"])
    pol = P.load()
    # one call is short (a shell command of Codex is cut off after a few minutes); the loop gives up after the total
    assert args.timeout is None and pol.runner("ask.wait_default_s") <= 100 and pol.runner("ask.wait_give_up_s") >= 300
    payload, _ = EH.run("export", "begin", *K(kit))
    gui_py = (SKILL / "scripts" / "gui.py").as_posix()
    assert payload["then"].startswith(f'py -3 "{gui_py}" export next --kit "')
    assert Path(gui_py).is_file()


def test_note7_a_kit_without_a_project(home, tmp_path):
    payload, code = EH.run("kit", "init", "--name", "chi co mockup")
    assert code == 0 and payload["status"] == "CREATED" and payload["project"] is None
    kit = paths.Kit(payload["kit"])
    assert kit.project is None
    assert EH.run("export", "begin", "--kit", kit.root)[1] == 0
    assert EH.run("export", "next", "--kit", kit.root)[0]["action"] == "ask_form"


def test_note9_a_constant_offset_is_a_plan_box_problem():
    from gui.export import assemble as A

    regs = {"a#1": {"verdict": "block"}, "a#2": {"verdict": "block"}}
    measures = {"a#1": {"align": [3, -2, 1.0]}, "a#2": {"align": [3, -2, 1.0]}}
    assert A._box_shift(regs, measures, ["REGION_MISALIGNED"]) == [3, -2]
    assert A._box_shift(regs, {"a#1": {"align": [3, -2, 1.0]}, "a#2": {"align": [0, 1, 1.0]}}, ["REGION_MISALIGNED"]) is None
    assert A._box_shift(regs, measures, ["REGION_MISALIGNED", "CUT_EDGE"]) is None


def test_note10_11_requirements_doctor_and_agent_yaml(kit, monkeypatch):
    from gui.cli import kit_cmd

    req = (SKILL / "requirements.txt").read_text(encoding="utf-8").split()
    assert {"pillow", "numpy", "scipy", "imagehash", "psd-tools", "rapidocr-onnxruntime"} <= set(req)
    monkeypatch.setitem(kit_cmd.LIBRARIES, "no_such_module_xyz", "no-such-package")
    payload, code = EH.run("kit", "doctor")
    assert code == 1 and "pip install -r" in payload["install"] and "requirements.txt" in payload["install"]
    yaml = (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8")
    assert "display_name:" in yaml and "$game-ui-kit-v2" in yaml


# ================================================================ small items

def test_small_run_id_local_day_and_backups_pruned(kit):
    from datetime import datetime

    from gui.state import reset as R

    payload, _ = EH.run("export", "begin", *K(kit))
    assert payload["run_id"].startswith("exp_" + datetime.now().astimezone().strftime("%Y%m%d"))

    def write(tx, data=b"1"):
        tx.write_bytes("drafts/a.txt", data)

    store.update(kit, write, "test.a", "export")
    store.update(kit, lambda tx: write(tx, b"2"), "test.b", "export")
    backup = kit.path(paths.BACKUP_DIR)
    orphan = backup / ("0" * 64)
    orphan.write_bytes(b"nobody needs me")
    kept = sorted(p.name for p in backup.iterdir() if p != orphan)
    assert R.prune_backups(kit) == 1 and sorted(p.name for p in backup.iterdir()) == kept


def test_small_slug_strips_vietnamese_marks():
    from gui.ask._util import slug as ask_slug
    from gui.kit.paths import slug as kit_slug

    assert ask_slug("Cửa hàng") == kit_slug("Cửa hàng") == "cua_hang"


def test_small_other_commands_say_not_implemented(kit):
    for command in ("setup", "wireframe", "mockup"):
        payload, code = EH.run(command, "begin", *K(kit))
        assert code == 1 and payload["code"] == "NOT_IMPLEMENTED", payload
