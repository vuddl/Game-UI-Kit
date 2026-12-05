"""`ask wait` is a short call the model repeats (Codex ended its turn on one long blocking wait).

One call waits a short time (policy runner `ask.wait_default_s`). While the page still waits the answer
says `wait_again` with the runnable command; after `ask.wait_give_up_s` of back-to-back calls it says
`tell_user_and_stop`. Running out of time is never an answer, and the question record is never written.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

import _export_helpers as EH
from gui.ask import server
from gui.cli import ask_cmd
from gui.policy import policy as P
from gui.state import pending

SKILL = Path(__file__).resolve().parents[1] / "game-ui-kit"


@pytest.fixture
def page(kit):
    """The export form of an active run, served in this process and waiting for the user."""
    assert EH.run("export", "begin", "--kit", kit.root)[1] == 0
    srv = server.start(kit.root, server.FormPage(kit.root, "export"))
    yield srv
    srv.stop()


def wait(kit, *more):
    return EH.run("ask", "wait", "--kit", kit.root, *more)


def test_waiting_page_answers_wait_again_with_a_runnable_command(kit, page):
    before = pending.current(kit)
    out, code = wait(kit, "--timeout", "0.2")
    assert code == 3 and out["ok"] is False and out["status"] == "WAITING"
    assert out["action"] == "wait_again" and out["wait_calls"] == 1 and 0 <= out["waited_s"] < 60
    assert out["give_up_after_s"] == P.load().runner("ask.wait_give_up_s")
    gui_py = (SKILL / "scripts" / "gui.py").as_posix()
    assert out["then"] == f'py -3 "{gui_py}" ask wait --kit "{kit.root.as_posix()}"'
    assert "KHÔNG kết thúc lượt" in out["message"] and "không tự chọn thay" in out["message"]
    out2, code2 = wait(kit, "--timeout", "0.2")
    assert code2 == 3 and out2["action"] == "wait_again" and out2["wait_calls"] == 2
    assert out2["waited_s"] >= out["waited_s"]
    assert pending.current(kit) == before                     # waiting wrote nothing into the question record


def test_gives_up_after_the_policy_total_then_counts_from_zero(kit, page):
    give_up = P.load().runner("ask.wait_give_up_s")
    first, _ = wait(kit, "--timeout", "0.1")
    assert first["action"] == "wait_again"
    f = kit.path(ask_cmd.WAIT_FILE)
    session = json.loads(f.read_text(encoding="utf-8"))
    now = time.time()
    session.update(started=now - give_up - 1, last=now)        # the calls have been going on for the whole give-up time
    f.write_text(json.dumps(session), encoding="utf-8")
    out, code = wait(kit, "--timeout", "0.1")
    assert code == 3 and out["status"] == "WAITING" and out["action"] == "tell_user_and_stop"
    assert out["waited_s"] >= give_up and out["wait_calls"] == 2 and "then" not in out
    assert out["when_user_returns"].endswith(f'export next --kit "{kit.root.as_posix()}"')
    assert "ask open export" in out["reopen"]
    assert "nhắn tôi khi đã duyệt xong" in out["message"] and "KẾT THÚC lượt" in out["message"]
    assert pending.current(kit)["status"] == "waiting" and not f.exists()
    again, _ = wait(kit, "--timeout", "0.1")                   # the user wrote again: a fresh count
    assert again["action"] == "wait_again" and again["wait_calls"] == 1


def test_a_break_between_calls_or_another_question_starts_a_new_count(kit, page):
    wait(kit, "--timeout", "0.1")
    f = kit.path(ask_cmd.WAIT_FILE)
    session = json.loads(f.read_text(encoding="utf-8"))
    idle = P.load().runner("ask.wait_default_s")
    old = time.time() - 10 * idle
    f.write_text(json.dumps({**session, "started": old - 5000, "last": old, "calls": 7}), encoding="utf-8")
    out, _ = wait(kit, "--timeout", "0.1")
    assert out["action"] == "wait_again" and out["wait_calls"] == 1 and out["waited_s"] < 60
    f.write_text(json.dumps({**session, "question": "q_9999", "started": time.time() - 5000, "last": time.time()}),
                 encoding="utf-8")
    assert wait(kit, "--timeout", "0.1")[0]["wait_calls"] == 1
    f.write_text("not json", encoding="utf-8")
    assert wait(kit, "--timeout", "0.1")[0]["action"] == "wait_again"


def test_submitted_answers_exit_zero_and_points_to_next(kit):
    assert EH.run("export", "begin", "--kit", kit.root)[1] == 0
    srv = server.start(kit.root, server.FormPage(kit.root, "export"))
    try:
        assert wait(kit, "--timeout", "0.1")[0]["action"] == "wait_again"
        EH.user_sends_export_form(srv, {"shop.png": EH.target_png()})
        out, code = wait(kit, "--timeout", "5")
    finally:
        srv.stop()
    assert code == 0 and out["ok"] is True and out["status"] == "SUBMITTED" and "action" not in out
    assert out["then"].endswith(f'export next --kit "{kit.root.as_posix()}"')
    assert not kit.path(ask_cmd.WAIT_FILE).exists()
    assert EH.run("export", "next", "--kit", kit.root)[0]["action"] != "ask_form"


def test_no_question_and_closed_page_keep_their_meaning(kit, page):
    page.stop()
    out, code = wait(kit, "--timeout", "0.1")
    assert code == 3 and out["status"] == "TIMEOUT" and "action" not in out and "then" not in out


def test_no_question(kit):
    out, code = wait(kit, "--timeout", "0.1")
    assert code == 1 and out["status"] == "NO_QUESTION" and "action" not in out


def test_policy_one_call_is_short_and_the_total_is_bounded():
    pol = P.load()
    assert 0 < pol.runner("ask.wait_default_s") <= 100          # under the time limit of one shell command
    assert 300 <= pol.runner("ask.wait_give_up_s") <= 1800
    assert pol.runner("ask.wait_progress_s") < pol.runner("ask.wait_default_s")
    table = pol.data["runner"]
    assert table["ask.wait_give_up_s"]["status"] == "unconfirmed" and table["ask.wait_default_s"]["status"] == "unconfirmed"


def test_skill_md_teaches_the_loop():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "wait_again" in text and "tell_user_and_stop" in text
    assert "do NOT end your turn" in text and "waits several minutes" not in text
