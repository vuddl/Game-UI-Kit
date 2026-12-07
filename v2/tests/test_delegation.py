"""Q4: a time-limited delegation the user grants on the page `ask open delegate`.

    - it exists only as a signed ledger line written by the page's server (kind `delegation`);
      a delegation, a larger limit or an image grant typed into the state counts for nothing
    - scope is the closed list of the policy; the kinds that block delivery are never in it
    - expired / withdrawn -> `export next` asks the user again
    - every use is in the final report
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import _export_helpers as EH
from _ask_helpers import Browser
from _sprite_helpers import K, hand_in, next_

from gui.ask import approvals as AP
from gui.ask import server
from gui.ask.forms import FormError
from gui.ask.normalize import delegate as N
from gui.kit import paths
from gui.kit.errors import GuiError
from gui.state import delegation as D
from gui.state import machine, store

BLOCKING = ("demo", "nineslice", "sprite_review", "psd_review", "export_source", "export_brief", "production_plan")


def _err(fn, *a, **k) -> GuiError:
    with pytest.raises(GuiError) as exc:
        fn(*a, **k)
    return exc.value


def _later(hours=8.0) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sign(kit, answers: dict | None = None, run_id: str | None = None, binds: dict | None = None) -> dict:
    """What the page's server does at the submit: normalizer -> one signed ledger line."""
    run_id = run_id or store.load(kit)["runs"]["export"]["run_id"]
    a = {"action": "grant", "scope": ["exceed_image_budget"], "hours": "8", "image_gen_extra": "2", "confirm": True,
         "note": ""} | (answers or {})
    _, entries = N.build(SimpleNamespace(answers=a, run_id=run_id))
    line = {k: v for k, v in entries[0].items() if k != "slot"}
    if binds is not None:
        line["binds"] = binds
    return AP.append(kit.root, [line | {"channel": "form", "page_id": "fm_test", "nonce": "n" * 32}])[0]


# ------------------------------------------------------------------ terms

def test_policy_scope_is_closed_and_never_holds_an_approval():
    rules = D.rules()
    assert rules["status"] == "unconfirmed"
    assert set(BLOCKING) <= set(rules["forbidden_kinds"])
    assert not set(rules["scopes"]) & set(rules["forbidden_kinds"])
    assert set(rules["offered"]) <= set(rules["scopes"])
    assert "reject_nineslice_to_fixed" not in rules["scopes"]              # it would replace the 9-slice page


def test_terms_refusals():
    assert _err(D.check_terms, ["exceed_image_budget"], {}, "2020-01-01T00:00:00Z").code == "DELEGATION_EXPIRY_INVALID"
    assert _err(D.check_terms, ["exceed_image_budget"], {}, None).code == "DELEGATION_EXPIRY_INVALID"
    assert _err(D.check_terms, ["exceed_image_budget"], {}, "tomorrow").code == "DELEGATION_EXPIRY_INVALID"
    for kind in BLOCKING:
        assert _err(D.check_terms, ["exceed_image_budget", kind], {}, _later()).code == "DELEGATION_SCOPE_FORBIDDEN"
    assert _err(D.check_terms, ["anything"], {}, _later()).code == "DELEGATION_SCOPE_UNKNOWN"
    assert _err(D.check_terms, [], {}, _later()).code == "DELEGATION_SCOPE_UNKNOWN"
    assert _err(D.check_terms, ["exceed_image_budget"], {"skip_review": 1}, _later()).code == "DELEGATION_LIMIT_INVALID"
    assert _err(D.check_terms, ["exceed_image_budget"], {"image_gen_extra": -1}, _later()).code \
        == "DELEGATION_LIMIT_INVALID"
    assert D.check_terms(["exceed_image_budget"], {"image_gen_extra": 2}, _later())[1] == {"image_gen_extra": 2}


def test_the_page_refuses_what_the_policy_does_not_offer(kit):
    machine.begin(kit, "export")
    run_id = store.load(kit)["runs"]["export"]["run_id"]
    with pytest.raises(FormError):
        N.build(SimpleNamespace(answers={"action": "grant", "scope": ["nineslice"], "hours": "8"}, run_id=run_id))
    with pytest.raises(FormError):
        N.build(SimpleNamespace(answers={"action": "grant", "scope": ["exceed_image_budget"], "hours": "8"}, run_id=None))


# ------------------------------------------------------------- the ledger

def test_only_the_signed_line_grants(kit):
    machine.begin(kit, "export")
    run_id = store.load(kit)["runs"]["export"]["run_id"]

    # the agent types a delegation into the state: nothing is allowed
    def forge(tx):
        tx.state["delegations"].append({"id": "dg_99", "scope": ["exceed_image_budget"], "run_id": run_id,
                                        "limits": {"image_gen_extra": 50}, "expires_at": _later(),
                                        "evidence": {"approval_id": "ap_0001", "quote": "cứ làm"}})
    store.update(kit, forge, "test")
    state = store.load(kit)
    assert D.allows(state, "exceed_image_budget", kit=kit) is None
    assert D.allows(state, "exceed_image_budget") is None                  # nothing to verify against: no
    assert D.verified_active(kit) == []

    rec = _sign(kit)                                                       # the user's submit on the page
    assert rec["kind"] == "delegation" and rec["subject"] == {"type": "run", "id": run_id}
    assert rec["binds"]["scope"] == ["exceed_image_budget"] and rec["binds"]["limits"] == {"image_gen_extra": 2}
    assert "8 giờ" in rec["answer"]["question"] and "tối đa 2 ảnh" in rec["answer"]["question"]
    d = D.allows(store.load(kit), "exceed_image_budget", kit=kit)
    assert d["id"] == f"dg_{rec['id']}" and d["limits"] == {"image_gen_extra": 2}   # the signed limit, not 50
    assert D.allows(store.load(kit), "retry_generation", kit=kit) is None            # not in this grant
    for kind in BLOCKING:
        assert D.allows(store.load(kit), kind, kit=kit) is None

    # the mirror: the forged entry is marked superseded, the signed one is shown
    active = D.sync(kit)
    assert [x["id"] for x in active] == [d["id"]]
    state = store.load(kit)
    assert next(x for x in state["delegations"] if x["id"] == "dg_99")["superseded_at"]
    assert [x["id"] for x in kit.read_json(paths.HANDOFF)["delegations_active"]] == [d["id"]]

    # a larger limit typed into the mirror changes nothing
    def widen(tx):
        for x in tx.state["delegations"]:
            x["limits"] = {"image_gen_extra": 99}
    store.update(kit, widen, "test")
    assert D.allows(store.load(kit), "exceed_image_budget", kit=kit)["limits"] == {"image_gen_extra": 2}


def test_expiry_and_withdrawal_ask_again(kit):
    machine.begin(kit, "export")
    rec = _sign(kit, {"hours": "1"})
    assert [x["id"] for x in D.sync(kit)] == [f"dg_{rec['id']}"]
    state = store.load(kit)
    d = D.allows(state, "exceed_image_budget", kit=kit)
    assert d and D.allows(state, "exceed_image_budget", d["expires_at"], kit=kit) is None   # the deadline is expired
    after = datetime.now(timezone.utc) + timedelta(hours=2)
    assert D.allows(state, "exceed_image_budget", after, kit=kit) is None
    assert D.verified_active(kit, at=after) == []

    # the user withdraws it on the page: a `reject` line for the same run
    _sign(kit, {"action": "revoke"})
    assert D.allows(store.load(kit), "exceed_image_budget", kit=kit) is None
    D.sync(kit)
    old = next(x for x in store.load(kit)["delegations"] if x["id"] == f"dg_{rec['id']}")
    assert old["revoked_at"]
    # a new grant replaces it
    rec2 = _sign(kit, {"image_gen_extra": "4"})
    assert D.allows(store.load(kit), "exceed_image_budget", kit=kit)["id"] == f"dg_{rec2['id']}"
    # the user says "thôi" in chat: narrowing needs no signature
    assert _err(D.revoke, kit, None, "").code == "EVIDENCE_MISSING"
    assert [x["id"] for x in D.revoke(kit, None, "thôi đừng tự gen nữa")] == [f"dg_{rec2['id']}"]
    assert D.allows(store.load(kit), "exceed_image_budget", kit=kit) is None
    assert _err(D.revoke, kit, None, "thôi").code == "DELEGATION_NOT_FOUND"


def test_a_line_of_another_run_or_with_bad_terms_grants_nothing(kit):
    machine.begin(kit, "export")
    run_id = store.load(kit)["runs"]["export"]["run_id"]
    _sign(kit, run_id="exp_other_run")
    assert D.allows(store.load(kit), "exceed_image_budget", kit=kit) is None
    # a line whose binds name a blocking kind (written by anything but the page) grants nothing
    _sign(kit, binds={"scope": ["exceed_image_budget", "nineslice"], "limits": {}, "hours": 8,
                      "expires_at": _later(), "run_id": run_id})
    assert D.allows(store.load(kit), "exceed_image_budget", kit=kit) is None


def test_grants_count_only_when_signed(kit):
    machine.begin(kit, "export")
    run = store.load(kit)["runs"]["export"]
    rec = _sign(kit)
    did = f"dg_{rec['id']}"
    from gui.kit import io

    now = io.now()
    run["image_gen"] = {"grants": [{"extra": 1, "question_id": "q_0001", "at": now},
                                   {"extra": 2, "delegation": did, "at": now},
                                   {"extra": 2, "delegation": did, "at": now},        # one grant per delegation
                                   {"extra": 9, "delegation": "dg_ap_0099", "at": now},   # no such line
                                   {"extra": 2, "delegation": did, "at": "2020-01-01T00:00:00Z"}]}
    got = D.counted_grants(kit, run)
    assert [g.get("extra") for g in got] == [1, 2]
    assert [g.get("extra") for g in D.counted_grants(None, run)] == [1]
    run["image_gen"]["grants"] = [{"extra": 3, "delegation": did, "at": now}]           # above the signed limit
    assert D.counted_grants(kit, run) == []


# --------------------------------------------------------- the real page

def test_the_page_writes_the_line_and_ask_open_needs_a_run(kit):
    k = K(kit)
    payload, code = EH.run("ask", "open", "delegate", "--no-browser", *k)
    assert code == 5 and payload["code"] == "RUN_NOT_ACTIVE"
    assert EH.run("export", "begin", *k)[1] == 0
    srv = server.start(kit.root, server.FormPage(kit.root, "delegate"))
    try:
        b = Browser(srv).open()
        spec = b.spec()
        qs = {q["id"]: q for q in spec["form"]["questions"]}
        assert [o["value"] for o in qs["scope"]["options"]] == D.rules()["offered"]
        assert not {o["value"] for o in qs["scope"]["options"]} & set(BLOCKING)
        code, data = b.submit(answers={"action": "grant", "scope": ["nineslice"], "hours": "8", "confirm": True})
        assert code == 400                                                   # not an option of the page
        code, data = b.submit(answers={"action": "grant", "scope": ["exceed_image_budget"], "hours": "8",
                                       "image_gen_extra": "2"})
        assert code == 400 and "confirm" in data["fields"]
        assert not AP.ledger_path(kit.root).exists()
        code, data = b.submit(answers={"action": "grant", "scope": ["exceed_image_budget"], "hours": "4",
                                       "image_gen_extra": "2", "confirm": True, "note": "tới sáng mai"})
        assert code == 200, data
    finally:
        srv.stop()
    rec = AP.effective(kit.root)["records"][("delegation", "run", store.load(kit)["runs"]["export"]["run_id"])]
    assert rec["channel"] == "form" and rec["binds"]["hours"] == 4 and rec["answer"]["note"] == "tới sáng mai"
    action, _ = next_(kit)
    assert action["delegation"][0]["id"] == f"dg_{rec['id']}"
    info, code = EH.run("info", *k)
    assert code == 0 and info["delegations"]["active"][0]["id"] == f"dg_{rec['id']}"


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


def _short_of_one_image(kit, tmp_path) -> None:
    """Plan approved with no spare image; the first sheet fails: one image more is needed."""
    EH.to_review_stage(kit)
    _approve_plan(kit, 0)
    action, _ = next_(kit)
    payload, code = hand_in(kit, action, tmp_path, extra_blob=True)
    assert code == 2


def test_budget_question_skipped_while_delegated_and_back_after_expiry(kit, tmp_path, monkeypatch):
    _short_of_one_image(kit, tmp_path)
    run_id = store.load(kit)["runs"]["export"]["run_id"]

    # forged in the state: a delegation and an image grant -> nothing changes, the user is asked
    def forge(tx):
        tx.state["delegations"].append({"id": "dg_ap_0042", "scope": ["exceed_image_budget"], "run_id": run_id,
                                        "limits": {"image_gen_extra": 9}, "expires_at": _later(),
                                        "evidence": {"approval_id": "ap_0042", "quote": "x"}})
        tx.state["runs"]["export"]["image_gen"].setdefault("grants", []).append(
            {"extra": 9, "delegation": "dg_ap_0042", "at": "2026-12-05T00:00:00Z"})
    store.update(kit, forge, "test")
    from gui.export import masters as M

    assert M.budget(kit, store.load(kit)["runs"]["export"])["extra_granted"] == 0
    action, code = next_(kit)
    assert (code, action["action"]) == (3, "ask_question"), action
    assert EH.run("question", "cancel", "--evidence", "để tôi cấp quyền tự quyết", *K(kit))[1] == 0

    # the user grants 2 more images for one hour on the page
    rec = _sign(kit, {"image_gen_extra": "2", "hours": "1"})
    did = f"dg_{rec['id']}"

    # read after the deadline: expired, so `next` asks the user again (Q3/Q4)
    later = datetime.now(timezone.utc) + timedelta(hours=2)
    with monkeypatch.context() as m:
        m.setattr(D, "_now", lambda at=None: at if isinstance(at, datetime) else later)
        assert D.allows(store.load(kit), "exceed_image_budget", kit=kit) is None
        action, code = next_(kit)
        assert (code, action["action"]) == (3, "ask_question"), action
        assert "delegation" not in action
    assert EH.run("question", "cancel", "--evidence", "khoan, quyền vẫn còn hạn", *K(kit))[1] == 0

    # within the deadline: the next request goes out without a question, and the use is recorded
    action, code = next_(kit)
    assert (code, action["action"]) == (4, "generate"), action
    assert action["budget"]["extra_granted"] == 2 and action["delegation"][0]["id"] == did
    grants = store.load(kit)["runs"]["export"]["image_gen"]["grants"]
    assert grants[-1]["delegation"] == did and grants[-1]["extra"] == 2
    assert D.uses(kit, store.load(kit)["runs"]["export"]) == [
        {"delegation": did, "scope": "exceed_image_budget", "at": grants[-1]["at"], "detail": "thêm 2 ảnh gen"}]
    # a grant made in time keeps counting after the deadline
    with monkeypatch.context() as m:
        m.setattr(D, "_now", lambda at=None: at if isinstance(at, datetime) else later)
        assert M.budget(kit, store.load(kit)["runs"]["export"])["extra_granted"] == 2


def test_a_budget_answer_counts_after_another_question_took_the_record(kit, tmp_path):
    """Real run Shop 07/12: the user allowed one more image, then the corrected plan's review page opened
    before the answer was applied; the page's question took the record's place, and after the review the
    user was asked the same thing again. The answer the run kept is applied."""
    from gui.export import masters as M
    from gui.state import pending

    _short_of_one_image(kit, tmp_path)
    action, code = next_(kit)
    assert (code, action["action"]) == (3, "ask_question"), action
    qid = action["question"]["id"]
    assert EH.run("question", "answer", "--id", qid, "--value", "allow", "--evidence", "Cho gen thêm 1 ảnh",
                  *K(kit))[1] == 0
    pending.ask(kit, "question", "Một câu hỏi khác", ["a=A", "b=B"], command="export", stage="sprites")
    assert M.check_budget(kit) is None
    grants = store.load(kit)["runs"]["export"]["image_gen"]["grants"]
    assert [(g["extra"], g["question_id"], g["evidence"]) for g in grants] == [(1, qid, "Cho gen thêm 1 ảnh")]
    assert "question" not in store.load(kit)["runs"]["export"]["image_gen"]
