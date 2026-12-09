"""Slice 4: $export from intake to plan_review (design 3.3 E1-E5, 4.2), and the
joints of slices 1-3: one question record, forms / review pages on the main
CLI, the downgrade guard, signed approvals at review stages.

The "user" acts over HTTP on the form / review page (helpers in
_export_helpers.py); nothing here calls a function that records an approval.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from _ask_helpers import approve_demo, png
from _export_helpers import (SHAPES, Remote, edit, good_plan, review_in_process, run, send_form_in_process,
                             target_png, to_plan_stage, to_review_stage, user_reviews, user_sends_export_form,
                             write_draft)
from gui import cli
from gui.ask import approvals as AP
from gui.ask import hosts, server
from gui.kit import integrity, paths, registry
from gui.kit.errors import EXIT_GATE, GuiError
from gui.runner.run_gate import run_gate
from gui.state import machine, pending, store


@pytest.fixture(autouse=True)
def no_photoshop(monkeypatch):
    monkeypatch.setattr(hosts, "photoshop_installs", lambda: [])


def K(kit):
    return ("--kit", kit.root)


def stages_of(kit) -> dict:
    run_ = store.load(kit)["runs"]["export"]
    return {n: s["status"] for n, s in run_["stages"].items()}


def submit(kit, plan):
    return run("export", "plan", "--from", write_draft(kit, plan), *K(kit))


# =============================================================== full scenario
def test_next_walks_from_begin_to_plan_review(kit):
    """No $setup, no $mockup: begin -> form -> brief -> prepare -> plan -> plan review.
    `next` gives ONE action per call; the form and the review page run as real detached processes."""
    k = K(kit)
    assert not kit.path(paths.BRIEF_SETUP).exists()
    payload, code = run("export", "next", *k)
    assert code == 5 and payload["code"] == "RUN_NOT_ACTIVE"
    payload, code = run("export", "begin", *k)
    assert code == 0 and payload["status"] == "START" and "export next" in payload["then"]

    # E1 intake: the form
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"], payload["form"]) == (3, "ask_form", "intake", "export")
    assert "ask open export" in payload["open"] and "ask wait" in payload["then"]
    chat_image = png(kit.root.parent / "chat" / "Shop Main.png", size=(8, 8))
    chat_image.write_bytes(target_png())
    payload, code = run("export", "add-source", "--file", chat_image, *k)
    assert code == 0 and payload["draft_images"] == [payload["added"][0]["path"]]
    assert not kit.path(paths.BRIEF_EXPORT).exists() and not kit.path(paths.LEDGER).exists()   # a chat image is not a target

    payload, code = run("ask", "open", "export", "--no-browser", *k)
    assert code == 3 and payload["status"] == "OPEN", payload
    url = payload["url"]
    try:
        payload, code = run("export", "next", *k)                     # asked again: the same page, no second form
        assert (code, payload["action"], payload["url"]) == (3, "ask_form", url)
        assert run("ask", "open", "export", "--no-browser", *k)[0]["reused"] is True
        payload, code = run("question", "ask", "--text", "Thử lại?", "--options", "a=A", "b=B", *k)
        assert code == 3 and payload["code"] == "QUESTION_ALREADY_WAITING"          # ONE pending question
        assert run("ask", "wait", "--timeout", "0.3", *k)[0]["status"] == "WAITING"
        assert run("export", "prepare", *k)[1] == 5                    # no jumping ahead of the form
        user_sends_export_form(Remote(url), {}, fields={"shop_main.png": {"note": "bản chốt tuần này"}})
        payload, code = run("ask", "wait", "--timeout", "10", *k)
        assert code == 0 and payload["status"] == "SUBMITTED" and payload["answer"]["out"] == paths.BRIEF_EXPORT
    finally:
        if pending.waiting(kit):
            server.cancel(kit.root, "test cleanup")

    # E2 brief (checked inside next) -> E3 prepare
    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    assert brief["layouts"] == ["shop_main__v1"] and brief["sources"][0]["approval_id"] == "ap_0001"
    assert brief["sources"][0]["note"] == "bản chốt tuần này"
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (0, "run", "prepare") and "export prepare" in payload["run"]
    assert payload["stages"] == {"intake": "passed", "brief": "passed"}
    # the source, and (review 4, A2) the export_brief line that signs the brief itself
    assert store.load(kit)["runs"]["export"]["stages"]["brief"]["approvals"] == ["ap_0001", "ap_0002"]
    L = "shop_main__v1"
    payload, code = submit(kit, good_plan(L))
    assert code == 5 and payload["code"] == "STAGE_NOT_CURRENT"        # plan before prepare
    payload, code = run("export", "prepare", *k)
    assert code == 0 and payload["sources"] == [{"layout": L, "screen": "shop_main", "size": [400, 600],
                                                 "fidelity_mode": "standard", "differs_from_setup": True}]
    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    assert sources["screens"] == {"shop_main": [L]} and sources["layouts"][L]["canvas"] == [400, 600]
    assert sources["setup_canvas"] == [1080, 1920]                     # N12: the source image wins, the gap is recorded

    # E4 plan: author -> blocked -> fix -> passed
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["write"], payload["schema"]) == (4, "author", "drafts/plan.json", "gui.plan/2")
    assert payload["targets"][0]["layout"] == L and Path(payload["targets"][0]["image"]).is_file()
    assert "export plan --from drafts/plan.json" in payload["then"] and payload["requested_states"] == []
    bad = edit(good_plan(L), lambda p: p["components"]["btn_green"].update(states=["normal", "pressed"]))
    payload, code = submit(kit, bad)
    assert code == 2 and payload["codes"] == ["STATE_NOT_REQUESTED"] and payload["problems"][0]["component"] == "btn_green"
    assert not kit.path(paths.PLAN).exists()
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["codes"]) == (2, "fix", ["STATE_NOT_REQUESTED"])
    assert run("review", "open", "--stage", "plan_review", "--no-browser", *k)[1] == 5       # nothing to review yet
    payload, code = submit(kit, good_plan(L))
    assert code == 0 and payload["summary"]["image_gen_total"] == 2 and payload["gate"]["ok"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    assert plan["targets"][L]["sha256"] == brief["sources"][0]["image"]["sha256"]
    assert plan["components"]["btn_green"]["nine_slice"] == {"status": "proposed"}           # S1: never approved by a plan
    assert plan["components"]["btn_green"]["max_placement"] == [280, 72]

    # E5 plan review: the page is built by the script; the user rejects, then approves
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (3, "ask_review", "plan_review")
    assert "review open --stage plan_review" in payload["open"] and payload["summary"]["components"] == 7
    payload, code = run("review", "open", "--stage", "plan_review", "--no-browser", *k)
    assert code == 3 and payload["status"] == "OPEN", payload
    try:
        assert run("export", "next", *k)[0]["url"] == payload["url"]
        spec, _ = user_reviews(Remote(payload["url"]), only={"Màn shop_main": ("reject", "thiếu icon tim ở góc trái")})
        assert run("ask", "wait", "--timeout", "10", *k)[0]["status"] == "SUBMITTED"
    finally:
        if pending.waiting(kit):
            server.cancel(kit.root, "test cleanup")
    assert spec["title"] == "Duyệt kế hoạch sản xuất sprite" and len(spec["items"]) == 2
    # Luồng 09/12: what the machine checked is folded (details); the screen is ONE numbered picture
    assert "Số ảnh sẽ gen: 2" in spec["items"][0]["details"] and "btn_green" in spec["items"][1]["details"]
    assert [im["role"] for im in spec["items"][1]["images"]] == ["build"]
    assert "Lớp đè nhau" in spec["items"][1]["details"] and "DƯỚI bar_track" in spec["items"][1]["details"]
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (2, "fix", "plan")
    assert payload["codes"] == ["PLAN_REJECTED_BY_USER"] and payload["user_notes"] == [f"{L}: thiếu icon tim ở góc trái"]
    # review 4, B5: the very plan the user refused is refused at once by `export plan`, with the user's notes
    payload, code = submit(kit, good_plan(L))
    assert code == 2 and payload["code"] == "PLAN_REJECTED_BY_USER" and payload["user_notes"]
    assert run("export", "next", *k)[0]["codes"] == ["PLAN_REJECTED_BY_USER"]
    better = edit(good_plan(L), lambda p: (
        p["components"].update(icon_heart=dict(p["components"]["icon_coin"], placements=[
            {"layout": L, "box": [300, 480, 48, 48]}])),
        p["sheets"]["s1"]["components"].append("icon_heart")))
    assert submit(kit, better)[1] == 0
    payload, code = run("export", "next", *k)
    assert (code, payload["action"]) == (3, "ask_review")              # a new plan needs a new answer
    review_in_process(kit)
    payload, code = run("export", "next", *k)
    # E6 masters (slice 5): the script asks for ONE image; nothing is generated by the script itself
    assert (code, payload["action"], payload["stage"], payload["request"]) == (4, "generate", "masters", "s1_1__a1")
    assert "export add-image --request s1_1__a1" in payload["then"] and payload["budget"]["left"] == 2
    state = store.load(kit)["runs"]["export"]
    assert {n: s["status"] for n, s in state["stages"].items()} == dict.fromkeys(
        ["intake", "brief", "prepare", "plan", "plan_review"], "passed")
    # Q3 / review 4 (A1, B4): no approved number in the state; the request handed out is counted at once
    assert state["image_gen"]["used"] == 1 and "approved_max" not in state["image_gen"]
    assert state["image_gen"]["requests"]["s1_1__a1"]["status"] == "issued"
    assert len(state["stages"]["plan_review"]["approvals"]) == 2
    review = kit.read_json(paths.PLAN_REVIEW, "gui.plan_review/2")
    assert review["plan_sha256"] == kit.sha(paths.PLAN) and review["image_gen_max"] == 2
    assert AP.verify_ledger(kit.root)["ok"]
    for name in store.FLOW_GATES:
        assert run_gate(name, {"kind": "kit", "path": kit.root}).ok
    payload, code = run("export", "done", *k)
    assert code == 2 and payload["code"] == "STAGE_NOT_PASSED"         # the run is not finished by reaching E5
    info, _ = run("info", *k)
    assert info["ledger"]["status"] == "ok" and info["runs"]["export"]["stage"] == "masters"


# ====================================================================== stale
def test_changed_input_makes_stages_stale_and_next_goes_back(kit):
    to_review_stage(kit)
    k = K(kit)
    assert run("export", "next", *k)[0]["action"] == "ask_review"

    # the plan edited by hand: plan (and later) stale, next goes back to authoring
    doc = kit.read_json(paths.PLAN)
    doc["components"]["btn_green"]["states"] = ["normal", "disabled"]
    kit.write_json(paths.PLAN, doc)
    assert run("review", "open", "--stage", "plan_review", "--no-browser", *k)[1] != 3      # no page for a changed plan
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (4, "author", "plan")
    assert payload["stale"]["stage"] == "plan" and payload["stale"]["files"][0]["path"] == paths.PLAN
    assert stages_of(kit)["plan"] == "stale" and "làm lại" in payload["message"]
    assert submit(kit, good_plan())[1] == 0
    review_in_process(kit)
    assert run("export", "next", *k)[0]["action"] == "generate"        # the plan is approved: production starts
    assert stages_of(kit)["plan_review"] == "passed"

    # the approved target image changed on disk: back to the brief, nothing after it survives
    image = kit.path(kit.read_json(paths.BRIEF_EXPORT)["sources"][0]["image"]["path"])
    image.write_bytes(target_png(variant=2))
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (2, "fix", "brief")
    assert {"BRIEF_IMAGE_CHANGED"} <= set(payload["codes"]) and payload["stale"]["stage"] == "brief"
    assert "ask open export" in payload["open"]
    st = stages_of(kit)
    assert st["brief"] == "blocked" and {st[n] for n in ("prepare", "plan", "plan_review")} == {"stale"}
    assert run("export", "prepare", *k)[1] == 5

    # the user sends the form again: a new brief, every later stage is redone
    send_form_in_process(kit, {"Shop.png": target_png(variant=2)})
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (0, "run", "prepare")
    assert run("export", "prepare", *k)[1] == 0
    assert run("export", "next", *k)[0]["action"] == "author"


def test_brief_of_an_older_run_is_not_reused(kit):
    to_plan_stage(kit)
    store.update(kit, lambda tx: tx.state["runs"]["export"].update(status="reset") or tx.state.update(current=None),
                 "test.reset", check=False)
    assert run("export", "begin", *K(kit))[0]["status"] == "START"
    payload, code = run("export", "next", *K(kit))                     # QT-159: every new $export opens the form
    assert (code, payload["action"], payload["stage"]) == (3, "ask_form", "intake")


# ============================================================== brief gate
def _brief_codes(kit, change) -> list[str]:
    brief = kit.read_json(paths.BRIEF_EXPORT)
    change(brief)
    kit.write_json(paths.BRIEF_EXPORT, brief)
    return run_gate("data.brief_schema", {"kind": "kit", "path": kit.root}).codes


def test_brief_schema_gate(kit):
    to_plan_stage(kit, states=("pressed",))
    assert run_gate("data.brief_schema", {"kind": "kit", "path": kit.root}).ok
    good = kit.path(paths.BRIEF_EXPORT).read_bytes()
    cases = {
        "BRIEF_SCHEMA_INVALID": lambda b: b.pop("submission_id"),
        "BRIEF_LEGACY_FIELD": lambda b: b.update(quality_required=False),
        "BRIEF_FORMAT_INVALID": lambda b: b.update(formats=["unity"]),
        "BRIEF_STATE_INVALID": lambda b: b.update(requested_states=["hover"]),
        "BRIEF_SOURCE_INVALID": lambda b: b["sources"][0].update(approval_id=None),
        "BRIEF_LAYOUT_DUPLICATE": lambda b: (b["sources"].append(dict(b["sources"][0])),
                                             b.update(layouts=b["layouts"] * 2)),
        "BRIEF_IMAGE_MISSING": lambda b: b["sources"][0]["image"].update(path="inputs/export/nope.png"),
        "BRIEF_IMAGE_CHANGED": lambda b: b["sources"][0].update(size=[800, 1200]),
        "BRIEF_PHOTOSHOP_MISSING": lambda b: b.update(formats=["screen_psd"]),
    }
    for code, change in cases.items():
        kit.path(paths.BRIEF_EXPORT).write_bytes(good)
        assert code in _brief_codes(kit, change), code
    assert _brief_codes(kit, lambda b: b.update(formats=["zip"])) == ["BRIEF_FORMAT_INVALID"]
    assert _brief_codes(kit, lambda b: b.update(formats=["sprites_png", "ui_kit"])) == ["BRIEF_FORMAT_INVALID"]
    kit.path(paths.BRIEF_EXPORT).write_bytes(b'{"schema": "gui.brief.export/1"}')
    assert run_gate("data.brief_schema", {"kind": "kit", "path": kit.root}).codes == ["BRIEF_SCHEMA_INVALID"]
    kit.path(paths.BRIEF_EXPORT).unlink()
    assert run_gate("data.brief_schema", {"kind": "kit", "path": kit.root}).codes == ["BRIEF_MISSING"]


# ================================================================ plan gate
def _blocked(kit, plan, code: str, component: str | None = None):
    payload, exit_code = submit(kit, plan)
    assert exit_code == EXIT_GATE and code in payload.get("codes", []), (code, payload.get("codes"), payload.get("message"))
    if component:
        hit = [p for p in payload["problems"] if p["code"] == code]
        assert any(component == p.get("component") or component in (p.get("components") or []) for p in hit), hit
    return payload


def C(name):
    return lambda fn: (lambda p: fn(p["components"][name]))


def test_plan_passes_and_each_wrong_state_plan_is_blocked(kit, monkeypatch):
    """K3 / M4: no state beyond normal unless the form asked for it or the demo shows it."""
    from gui.ask import forms

    monkeypatch.setattr(forms, "NOT_YET", {})       # review 4, B3: the form hides pressed/disabled for now; the rule stays
    to_plan_stage(kit, states=("pressed",))
    base = good_plan()
    assert submit(kit, base)[1] == 0
    btn = C("btn_green")
    _blocked(kit, edit(base, btn(lambda c: c.update(states=["normal", "disabled"]))), "STATE_NOT_REQUESTED", "btn_green")
    _blocked(kit, edit(base, lambda p: p["components"].update(
        btn_green_disabled=dict(p["components"]["icon_coin"], placements=[{"layout": "shop__v1", "box": [300, 480, 48, 48]}]))
        or p["sheets"]["s1"]["components"].append("btn_green_disabled")), "STATE_NOT_REQUESTED", "btn_green_disabled")
    # asked for on the form (pressed), or present in the demo (a locked placement): allowed
    assert submit(kit, edit(base, btn(lambda c: c.update(states=["normal", "pressed"]))))[1] == 0
    locked = edit(base, C("icon_coin")(lambda c: (c.update(states=["normal", "locked"]), c["placements"].append(
        {"layout": "shop__v1", "box": [300, 480, 48, 48], "state": "locked"}))))
    assert submit(kit, locked)[1] == 0
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c["placements"][0].update(state="locked"))), "PLACEMENT_BOX_INVALID")


def test_plan_roles_parts_and_text(kit):
    """SX-051 / SX-052: one role per sprite, ordinary text is never baked in."""
    to_plan_stage(kit)
    base = good_plan()
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(role="sticker"))), "ROLE_INVALID", "icon_coin")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.pop("parts"))), "PARTS_MISSING", "icon_coin")
    # frame + item + badge + text in one card sprite
    _blocked(kit, edit(base, C("panel_popup")(lambda c: c.update(parts=["frame", "item", "badge"]))), "MIXED_ROLES",
             "panel_popup")
    # track + fill + thumb in one slider sprite
    _blocked(kit, edit(base, C("bar_track")(lambda c: c.update(parts=["track", "fill", "thumb"]))), "MIXED_ROLES", "bar_track")
    # icon + its background + a number
    p = _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(parts=["icon", "background", "number"]))),
                 "MIXED_ROLES", "icon_coin")
    assert "TEXT_BAKED_IN_SPRITE" in p["codes"]
    _blocked(kit, edit(base, C("btn_green")(lambda c: c.update(parts=["frame", "surface", "text"]))), "TEXT_BAKED_IN_SPRITE",
             "btn_green")
    _blocked(kit, edit(base, C("btn_green")(lambda c: c.update(text="baked"))), "TEXT_BAKED_IN_SPRITE", "btn_green")
    _blocked(kit, edit(base, C("btn_green")(lambda c: c.update(text="none"))), "LABEL_NOT_LIVE", "btn_green")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(role="lettering", parts=["lettering"], text="lettering"))),
             "LABEL_NOT_LIVE", "icon_coin")                            # lettering without the words it shows
    _blocked(kit, edit(base, C("btn_green")(lambda c: c.update(construction="smart_object_by_role"))), "PLAN_FIELD_INVALID",
             "btn_green")                                             # a button is built from shapes
    lettering = edit(base, C("icon_coin")(lambda c: (c.update(role="lettering", parts=["lettering"], text="lettering"),
                                                     c["placements"][0].update(label="SALE"))))
    assert submit(kit, lettering)[1] == 0


def test_plan_structure_and_script_owned_fields(kit):
    to_plan_stage(kit)
    base = good_plan()
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(placements=[]))), "PLACEMENT_MISSING", "icon_coin")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c["placements"][0].update(layout="bag__v9"))), "PLACEMENT_BOX_INVALID")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c["placements"][0].update(box=[380, 130, 48, 48]))),
             "PLACEMENT_BOX_INVALID")                                 # leaves the canvas with no mask named
    _blocked(kit, edit(base, lambda p: p.update(image_gen_total=1)), "IMAGE_GEN_TOTAL_MISMATCH")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c["master"].update(sheet="nope"))), "SHEET_INVALID", "icon_coin")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(master={"kind": "reuse", "from": "elements/x.png",
                                                                       "sha256": "0" * 64}))), "MASTER_INVALID", "icon_coin")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(layer="base"))), "BASE_WITHOUT_REUSE", "icon_coin")
    _blocked(kit, edit(base, lambda p: p["components"].update(Bad_Name=p["components"].pop("icon_coin"))),
             "COMPONENT_ID_INVALID")
    same = edit(base, lambda p: (p["components"].update(icon_gold=dict(p["components"]["icon_coin"])),
                                 p["sheets"]["s1"]["components"].append("icon_gold")))
    _blocked(kit, same, "REGION_CLAIMED_TWICE")                        # one region, two components
    # fields only the script or a review page may set
    for change in (C("btn_green")(lambda c: c.update(nine_slice={"status": "approved", "approval_id": "ap_0009"})),
                   C("btn_green")(lambda c: c.update(construction="smart_object_fallback"))):
        payload, code = submit(kit, edit(base, change))
        assert code == 2 and payload["code"] == "PLAN_DRAFT_INVALID"
    payload, code = run("export", "plan", "--from", "../outside.json", *K(kit))
    assert code == 1 and payload["code"] in ("PLAN_DRAFT_MISSING", "PATH_OUTSIDE_KIT")
    # the draft cannot choose its targets: they are the brief's sources
    forged = edit(base, lambda p: p.update(targets={"shop__v1": {"sha256": "f" * 64, "size": [1, 1]}}, run_id="exp_x"))
    assert submit(kit, forged)[1] == 0
    plan = kit.read_json(paths.PLAN)
    assert plan["targets"]["shop__v1"]["size"] == [400, 600] and plan["run_id"].startswith("exp_2")
    assert stages_of(kit)["plan"] == "passed" and "codes" not in store.load(kit)["runs"]["export"]["stages"]["plan"]


def test_plan_mask_cut_and_instance_sizes(kit):
    """SX-055 / N8: an item hidden by a mask is planned at its full size."""
    to_plan_stage(kit)
    base = good_plan()
    _blocked(kit, edit(base, lambda p: (p["components"].update(card_teddy_partial=p["components"].pop("icon_coin")),
                                        p["sheets"]["s1"].update(components=sorted(p["components"])))),
             "ITEM_CUT_BY_MASK", "card_teddy_partial")
    # the same card twice, the second cut by the bottom edge of the screen (planned at the visible size)
    cut = edit(base, C("icon_coin")(lambda c: c["placements"].append({"layout": "shop__v1", "box": [40, 570, 48, 30]})))
    _blocked(kit, cut, "ITEM_CUT_BY_MASK", "icon_coin")
    # ... or squeezed somewhere else on the screen
    squeezed = edit(base, C("icon_coin")(lambda c: c["placements"].append({"layout": "shop__v1", "box": [300, 480, 48, 30]})))
    _blocked(kit, squeezed, "INSTANCE_SIZE_MISMATCH", "icon_coin")
    # right: the full box, with the mask that hides the rest; and a uniform smaller copy is fine
    full = edit(base, C("icon_coin")(lambda c: c["placements"].extend([
        {"layout": "shop__v1", "box": [40, 570, 48, 48], "clip": "list_viewport"},
        {"layout": "shop__v1", "box": [300, 480, 24, 24]}])))
    assert submit(kit, full)[1] == 0
    # a stretchable bar keeps its height everywhere
    _blocked(kit, edit(base, C("bar_track")(lambda c: c["placements"].append({"layout": "shop__v1", "box": [110, 300, 200, 40]}))),
             "INSTANCE_SIZE_MISMATCH", "bar_track")


def test_plan_export_size_is_optimal(kit):
    """S2 / N4: fixed = the largest placement padded to 4; stretchable = the compact version + 9-slice."""
    to_plan_stage(kit)
    base = good_plan()
    size = lambda name, wh: edit(base, C(name)(lambda c: c.update(export_size=wh)))
    _blocked(kit, size("icon_coin", [50, 50]), "EXPORT_SIZE_NOT_MULTIPLE_OF_4", "icon_coin")
    _blocked(kit, size("icon_coin", [96, 96]), "EXPORT_SIZE_OVERSIZED", "icon_coin")           # N4: > 1.5x
    _blocked(kit, size("icon_coin", [56, 56]), "EXPORT_SIZE_NOT_OPTIMAL", "icon_coin")         # larger, under 1.5x
    _blocked(kit, size("icon_coin", [40, 40]), "EXPORT_SIZE_NOT_OPTIMAL", "icon_coin")         # would be upscaled
    _blocked(kit, size("btn_green", [280, 72]), "EXPORT_SIZE_NOT_OPTIMAL", "btn_green")        # stretchable, not compact
    _blocked(kit, size("btn_green", [140, 96]), "EXPORT_SIZE_NOT_OPTIMAL", "btn_green")        # its fixed axis is wrong
    _blocked(kit, edit(base, C("btn_green")(lambda c: c.pop("export_size"))), "EXPORT_SIZE_NOT_OPTIMAL", "btn_green")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(stretchable={"axes": "x", "reason": "?"}, export_size=[48, 48]))),
             "STRETCH_ROLE_INVALID", "icon_coin")
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(nine_slice={"status": "proposed"}))),
             "NINE_SLICE_WITHOUT_STRETCH", "icon_coin")
    # a button that does not stretch is exported at its placement
    fixed = edit(base, C("btn_green")(lambda c: c.update(stretchable={"axes": "", "reason": ""}, export_size=[280, 72])))
    assert submit(kit, fixed)[1] == 0
    assert "nine_slice" not in kit.read_json(paths.PLAN)["components"]["btn_green"]
    # two placements of one stretchable: never larger than the smallest one
    two = edit(base, C("btn_green")(lambda c: (c["placements"].append({"layout": "shop__v1", "box": [140, 520, 120, 72], "label": "OK"}),
                                               c.update(export_size=[140, 72]))))
    _blocked(kit, two, "EXPORT_SIZE_NOT_OPTIMAL", "btn_green")
    assert submit(kit, edit(two, C("btn_green")(lambda c: c.update(export_size=[96, 72]))))[1] == 0


def _two_screens(kit) -> dict:
    """shop__v1 and bag__v1: the same popup on two screens, every component shared (layer base)."""
    to_plan_stage(kit, images={"Shop.png": target_png(), "Bag.png": target_png(variant=1)})
    plan = good_plan()
    for c in plan["components"].values():
        c["layer"] = "base"
        c["placements"] += [dict(p, layout="bag__v1") for p in c["placements"]]
    plan["texts"].append({"layout": "bag__v1", "box": [120, 60, 160, 30], "text": "BAG"})
    return plan


def test_plan_same_function_on_two_screens_shares_one_master(kit):
    """S3 / N3: one thing on several screens is ONE component; the name law and near-duplicate crops."""
    base = _two_screens(kit)
    assert submit(kit, base)[1] == 0
    assert kit.read_json(paths.PLAN)["targets"].keys() == {"shop__v1", "bag__v1"}

    def split(plan, old, new):
        """`old` keeps the shop placement; a second component `new` takes the bag one."""
        c = plan["components"][old]
        twin = json.loads(json.dumps(c))
        c["placements"], twin["placements"] = c["placements"][:1], c["placements"][1:]
        c["layer"] = twin["layer"] = "screen"
        plan["components"][new] = twin
        plan["sheets"]["s1"]["components"].append(new)

    # the old habit: icon_close_shop / icon_close_bag (AS94 had icon_close_pause, icon_close_settings, ...)
    named = edit(base, lambda p: (split(p, "icon_close", "icon_close_bag"),
                                  p["components"].update(icon_close_shop=p["components"].pop("icon_close")),
                                  p["sheets"]["s1"]["components"].remove("icon_close"),
                                  p["sheets"]["s1"]["components"].append("icon_close_shop")))
    payload = _blocked(kit, named, "SHARED_MASTER_SPLIT", "icon_close_bag")
    assert [p["by"] for p in payload["problems"] if p["code"] == "SHARED_MASTER_SPLIT"][0] == "name"
    # numbered copies of one bar
    numbered = edit(base, lambda p: split(p, "bar_thumb", "bar_thumb_2"))
    _blocked(kit, numbered, "SHARED_MASTER_SPLIT", "bar_thumb_2")
    # another name, the same picture: caught by the crops of the approved targets (pHash <= 6/64)
    renamed = edit(base, lambda p: split(p, "icon_coin", "icon_money"))
    payload = _blocked(kit, renamed, "SHARED_MASTER_SPLIT", "icon_money")
    hit = next(p for p in payload["problems"] if p["code"] == "SHARED_MASTER_SPLIT")
    assert hit["by"] == "phash" and hit["distance"] <= 6
    # shared but not declared base
    _blocked(kit, edit(base, C("icon_coin")(lambda c: c.update(layer="screen"))), "LAYER_NOT_BASE", "icon_coin")
    # a screen with nothing planned
    empty = edit(base, lambda p: [c.update(placements=c["placements"][:1], layer="screen") for c in p["components"].values()])
    _blocked(kit, empty, "LAYOUT_WITHOUT_COMPONENTS")


def test_plan_gate_reads_the_stored_plan_and_the_brief(kit):
    to_review_stage(kit)
    spec = {"kind": "kit", "path": kit.root}
    assert run_gate("data.component_plan", spec).ok
    doc = kit.read_json(paths.PLAN)
    doc["targets"]["shop__v1"]["sha256"] = "0" * 64                    # a plan made for another image
    kit.write_json(paths.PLAN, doc)
    assert run_gate("data.component_plan", spec).codes == ["PLAN_TARGET_MISMATCH"]
    kit.path(paths.PLAN).write_text("{}", encoding="utf-8")
    assert run_gate("data.component_plan", spec).codes == ["PLAN_SCHEMA_INVALID"]
    kit.path(paths.PLAN).unlink()
    assert run_gate("data.component_plan", spec).codes == ["PLAN_MISSING"]
    doc["targets"]["shop__v1"]["sha256"] = kit.read_json(paths.BRIEF_EXPORT)["sources"][0]["image"]["sha256"]
    kit.write_json(paths.PLAN, edit(doc, lambda p: (p["targets"]["shop__v1"].update(sha256=p["targets"]["shop__v1"]["sha256"]),
                                                    p["components"]["icon_coin"].update(max_placement=[999, 999]))))
    assert "MAX_PLACEMENT_MISMATCH" in run_gate("data.component_plan", spec).codes
    kit.path(paths.PLAN).unlink()
    eff = run_gate("data.component_plan", spec, tighten={"oversize_max_ratio": 3, "phash_max_distance": 2})
    assert sorted(r["param"] for r in eff.rejected) == ["oversize_max_ratio", "phash_max_distance"]   # only tightening


# =============================================================== plan review
def test_plan_review_needs_the_users_signed_answer(kit):
    to_review_stage(kit)
    k = K(kit)
    run_ = store.load(kit)["runs"]["export"]
    # nobody can mark the review stage passed: not by a file, not without the ledger
    kit.write_json(paths.PLAN_REVIEW, {"schema": "gui.plan_review/2", "run_id": run_["run_id"], "approvals": [],
                                       "plan_sha256": kit.sha(paths.PLAN), "image_gen_max": 2})
    with pytest.raises(GuiError) as exc:
        machine.set_stage(kit, "export", "plan_review", "passed", outputs=[paths.PLAN_REVIEW])
    assert exc.value.code == "APPROVAL_NOT_SIGNED" and exc.value.exit_code == EXIT_GATE
    with pytest.raises(GuiError) as exc:
        machine.set_stage(kit, "export", "plan_review", "passed", outputs=[paths.PLAN_REVIEW],
                          approvals=[{"kind": "production_plan", "subject": run_["run_id"]}])
    assert exc.value.code == "APPROVAL_NOT_SIGNED" and exc.value.extra["codes"] == ["APPROVAL_NOT_FOUND"]
    assert run("export", "next", *k)[0]["action"] == "ask_review"
    assert stages_of(kit).get("plan_review") != "passed"

    # the user approves this plan; an approval does not carry over to another plan
    spec, out = review_in_process(kit)
    assert out["approval_ids"] == ["ap_0003", "ap_0004"]                 # after the source and the signed brief (A2)
    rec = AP.effective(kit.root)["records"][("production_plan", "plan", run_["run_id"])]
    # B4: the retry reserve the page proposed (1 per sheet) is signed with the plan
    assert rec["binds"] == {"plan_sha256": kit.sha(paths.PLAN), "image_gen_max": 2, "retry_reserve": 1}
    assert rec["channel"] == "review_page"
    assert all(a["path"].startswith("export/work/plan_review/") for r in AP.verify_ledger(kit.root)["records"][1:]
               for a in r["approved"])
    other = edit(good_plan(), lambda p: p["sheets"]["s1"].update(image_gen=5) or p.update(image_gen_total=5))
    assert submit(kit, other)[1] == 0
    payload, code = run("export", "next", *k)
    assert (code, payload["action"]) == (3, "ask_review") and "5" in payload["message"]      # Q3: more images, ask again
    from gui.export import masters as M

    # A1: the budget is read from the signed record of the plan on disk, never copied into the state
    assert M.budget(kit, store.load(kit)["runs"]["export"])["approved_max"] == 0
    review_in_process(kit)
    assert run("export", "next", *k)[0]["action"] == "generate"
    assert M.budget(kit, store.load(kit)["runs"]["export"])["approved_max"] == 5
    # what delivery will re-check (slice 6 calls this at package time): the brief's sources and the review subjects
    from gui.runner import approval

    require = store.load(kit)["runs"]["export"]["stages"]["plan_review"]["approval_require"]
    assert [r.ok for r in approval.for_delivery(kit, require)] == [True, True]

    # a damaged book stops everything that leans on it
    ledger = kit.path(paths.LEDGER)
    ledger.write_text(ledger.read_text(encoding="utf-8").replace('"approve"', '"reject"', 1), encoding="utf-8")
    info, _ = run("info", *k)
    assert info["ledger"]["status"] == "invalid" and "Sổ duyệt không hợp lệ" in info["message"]
    doctor, code = run("kit", "doctor", *k)
    assert code == 1 and doctor["approvals"]["status"] == "invalid" and "LEDGER_MAC_INVALID" in doctor["approvals"]["codes"]
    assert [r.ok for r in approval.for_delivery(kit, require)] == [False, False]
    payload, code = run("export", "next", *k)
    assert code == 3 and payload["action"] == "stop_report" and payload["code"] == "LEDGER_INVALID"


def test_review_page_cannot_be_given_a_spec(kit, tmp_path):
    to_review_stage(kit)
    spec_file = tmp_path / "page.json"
    spec_file.write_text("{}", encoding="utf-8")
    for argv in (["review", "open", "--spec", spec_file], ["review", "--spec", spec_file], ["ask", "review", "--spec", spec_file],
                 ["review", "open", "--stage", "plan_review", "--image", "a.png"], ["ask", "open", "review"],
                 ["review", "open", "--stage", "brief"]):
        payload, code = run(*argv, *K(kit))
        assert code == 1 and payload["code"] == "USAGE", argv
    code, out = server.open_detached(kit.root, "review", str(spec_file), browser=False)
    assert code == 1 and "internal tests only" in out["message"]
    with pytest.raises(ValueError):
        server.make_page(kit.root, "stage", "sprite_review")           # later slices


# ============================================================== from mockup
def test_export_from_mockup_uses_demos_approved_in_the_ledger(kit):
    k = K(kit)
    png(kit.root / "demos/shop/a.png").write_bytes(target_png())
    payload, code = run("export", "begin", "--from-mockup", "--screen", "shop", *k)
    assert code == 2 and payload["code"] == "MOCKUP_NOT_APPROVED" and store.load(kit)["current"] is None
    approve_demo(kit.root, "shop", "demos/shop/a.png", layout="shop__v2")
    assert run("export", "begin", "--from-mockup", "--screen", "bag", *k)[0]["code"] == "MOCKUP_NOT_APPROVED"
    payload, code = run("export", "begin", "--from-mockup", "--screen", "shop", *k)
    assert code == 0 and store.load(kit)["runs"]["export"]["origin"] == {"command": "mockup", "screens": ["shop"]}
    srv = server.start(kit.root, server.FormPage(kit.root, "export"))
    try:
        from _ask_helpers import Browser

        b = Browser(srv).open()
        form = b.spec()["form"]
        ids = [q["id"] for q in form["questions"]]
        assert "source" not in ids and "screens" not in ids and form["fixed"] == {"source": "existing"}
        assert [o["value"] for o in next(q for q in form["questions"] if q["id"] == "layouts")["options"]] == ["shop__v2"]
        assert b.submit(answers={"layouts": ["shop__v2"], "format": ["ui_kit"]})[0] == 200
    finally:
        srv.stop()
    payload, code = run("export", "next", *k)
    assert (code, payload["action"], payload["stage"]) == (0, "run", "prepare")              # brief passed on the demo approval
    assert run("export", "prepare", *k)[0]["sources"][0]["layout"] == "shop__v2"


# ================================================================ downgrade
def test_registered_kit_without_kit_json_or_ledger_fails_closed(kit, home):
    to_plan_stage(kit)
    k = K(kit)
    reg = json.loads((home / "registry.json").read_text(encoding="utf-8"))
    rec = next(iter(next(iter(reg["projects"].values()))["kits"].values()))
    assert rec["v2"] is True and rec["kit_id"] == kit.kit_id and rec["schema"] == "gui.kit/2"
    assert registry.downgraded(kit.root) is None and run("info", *k)[1] == 0
    spec = {"kind": "kit", "path": kit.root}
    assert run_gate("data.approval_signed", spec).ok

    # 1. kit.json removed: the gates would read the kit with the old-kit rules
    saved = kit.path("kit.json").read_bytes()
    kit.path("kit.json").unlink()
    for name in ("data.approval_signed", "data.approval_record", "delivery.quality_gate", "flow.state_consistent"):
        r = run_gate(name, spec)
        assert not r.ok and r.codes == ["KIT_DOWNGRADED"] and r.details["reason"] == "kit_json_missing", name
    inner = kit.root / "inputs"
    assert run_gate("sprite.trim_margin", {"kind": "png", "path": next(inner.rglob("*.png"))}).codes == ["KIT_DOWNGRADED"]
    for argv in (["info"], ["export", "next"], ["kit", "doctor"], ["kit", "resolve"], ["gate", "run", "data.approval_signed"]):
        payload, code = run(*argv, *k)
        assert code == 2 and payload["code"] == "KIT_DOWNGRADED" and payload["reason"] == "kit_json_missing", argv
    # 2. another kit.json in its place
    kit.path("kit.json").write_text(json.dumps({"schema": "gui.kit/2", "kit_id": "k_other", "project": {},
                                                "created": "2026-12-04T00:00:00Z"}), encoding="utf-8")
    assert run_gate("data.approval_signed", spec).details["reason"] == "kit_json_changed"
    kit.path("kit.json").write_bytes(saved)
    assert run_gate("data.approval_signed", spec).ok
    # 3. the approvals folder removed after approvals were recorded
    shutil.move(str(kit.root / "approvals"), str(kit.root.parent / "approvals_moved"))
    r = run_gate("data.approval_signed", spec)
    assert r.codes == ["KIT_DOWNGRADED"] and r.details["reason"] == "approvals_missing"
    payload, code = run("export", "next", *k)
    assert code == 2 and payload["code"] == "KIT_DOWNGRADED"
    shutil.move(str(kit.root.parent / "approvals_moved"), str(kit.root / "approvals"))
    assert run("export", "next", *k)[0]["action"] == "author"


def test_unregistered_folders_are_not_touched_by_the_downgrade_guard(home, tmp_path):
    old = tmp_path / "old_kit"                                          # an old kit / a fixture: never registered
    (old / ".gui").mkdir(parents=True)
    assert registry.registered(old) is None and registry.downgraded(old) is None
    assert run_gate("data.approval_signed", {"kind": "kit", "path": old}).codes == ["LEDGER_MISSING"]


def test_approval_signed_is_in_the_policy_with_require_as_a_fact(kit):
    from gui.policy import policy as P

    pol = P.load()
    assert pol.knows("data.approval_signed") and pol.entries("data.approval_signed")["require"]["rule"] == "fact"
    eff = pol.effective_params("data.approval_signed", {"require": []})
    assert not eff.ok                                                   # not through tighten: the runner builds it
    assert pol.effective_params("data.approval_signed", None, {"require": [{"kind": "demo", "subject": "s"}]}).ok
    for gate_name in ("data.brief_schema", "data.component_plan"):
        assert pol.knows(gate_name)
    assert pol.value("data.component_plan", "phash_max_distance") == 6 and pol.value("data.component_plan",
                                                                                     "oversize_max_ratio") == 1.5


# ====================================================== _partial via the runner
def test_partial_layer_name_is_caught_through_the_runner(tmp_path):
    """The user's point (04/12): an asset cut by a mask. The policy value used to be null, so the
    name check of psd.truncated_by_mask never ran under the runner."""
    from PIL import Image
    from psd_tools import PSDImage

    def psd(names) -> Path:
        doc = PSDImage.new("RGBA", (128, 128))
        for i, name in enumerate(names):
            doc.append(doc.create_pixel_layer(Image.new("RGBA", (40, 40), (200, 60 + 80 * i, 60, 255)), name=name,
                                              top=10, left=10 + 50 * i))
        path = tmp_path / f"{'-'.join(names)}.psd"
        doc.save(str(path))
        return path

    facts = {"instance_groups": [{"regex": "^card_", "measure": "layer_bbox"}]}
    r = run_gate("psd.truncated_by_mask", {"kind": "psd", "path": psd(["card_rug", "card_teddy_partial"])}, facts=facts)
    assert not r.ok and r.codes == ["PARTIAL_NAME"] and r.details["partial_names"] == ["card_teddy_partial"]
    assert r.params["forbid_name_regex"] == "_partial$"
    assert run_gate("psd.truncated_by_mask", {"kind": "psd", "path": psd(["card_rug", "card_teddy"])}, facts=facts).ok
    r = run_gate("psd.truncated_by_mask", {"kind": "psd", "path": psd(["card_a", "card_b_partial"])},
                 tighten={"forbid_name_regex": "^nothing$"}, facts=facts)
    assert r.codes == ["PARTIAL_NAME"] and r.rejected[0]["reason"] == "locked"               # cannot be switched off
    sprite = png(tmp_path / "card_jacket_partial.png", size=(40, 40))
    assert "PARTIAL_NAME" in run_gate("sprite.truncated_by_mask", {"kind": "png", "path": sprite}).codes


# ======================================================= one question record
def test_there_is_one_question_module_one_file_one_journal(kit):
    scripts = Path(cli.__file__).resolve().parents[2]
    assert not (scripts / "gui" / "ask" / "question.py").exists()
    users = [p.relative_to(scripts).as_posix() for p in (scripts / "gui").rglob("*.py")
             if "paths.QUESTION" in p.read_text(encoding="utf-8")]
    assert users == ["gui/state/store.py"]                              # the one place that reads / writes the file
    assert not any("ask.json" in p.read_text(encoding="utf-8") for p in (scripts / "gui").rglob("*.py"))

    run("export", "begin", *K(kit))
    srv = server.start(kit.root, server.FormPage(kit.root, "export"))
    try:
        q = pending.waiting(kit)
        assert q["id"] == "q_0001" and q["channel"] == "form" and q["url"] == srv.url
        assert kit.read_json(paths.HANDOFF)["pending_question"]["id"] == "q_0001"
        payload, code = run("question", "ask", "--text", "Thử lại?", "--options", "a=A", "b=B", *K(kit))
        assert code == 3 and payload["code"] == "QUESTION_ALREADY_WAITING" and payload["question"]["id"] == "q_0001"
        payload, code = run("question", "answer", "--id", "q_0001", "--value", "a", "--evidence", "ok", *K(kit))
        assert code == 5 and payload["code"] == "QUESTION_CHANNEL_FORBIDDEN"      # a form is answered on the form
        assert run("export", "done", *K(kit))[0]["code"] == "DONE_WITH_PENDING_QUESTION"
        payload, code = run("ask", "cancel", "--evidence", "thôi để mai", *K(kit))
        assert code == 0 and pending.current(kit)["evidence"] == {"channel": "chat", "quote": "thôi để mai"}
    finally:
        srv.stop()
    payload, code = run("question", "ask", "--text", "Thử lại?", "--options", "a=A", "b=B", *K(kit))
    assert payload["question"]["id"] == "q_0002"                        # one counter for both channels
    payload, code = run("export", "next", *K(kit))                      # next gives the waiting question back, no new one
    assert (code, payload["action"], payload["question"]["id"]) == (3, "ask_question", "q_0002")
    assert "question answer --id q_0002" in payload["then"]
    code, out = server.open_detached(kit.root, "form", "export", browser=False)
    assert code == 3 and out["status"] == "WAITING_OTHER"               # and a form does not open over a question
    assert sorted(p.name for p in kit.path(".gui").iterdir() if p.suffix == ".json") == [
        "handoff.json", "question.json", "state.json"]
    ops = [ln["op"] for ln in store.journal(kit) if ln.get("question")]
    assert ops == ["question.open_form", "question.closed_by_page", "question.ask"]


# ==================================================== no free stage command
def test_cli_has_no_command_that_sets_a_stage(kit):
    parser = cli.build_parser()
    groups = next(a for a in parser._actions if a.dest == "group").choices
    assert sorted(groups) == ["ask", "export", "gate", "info", "kit", "mockup", "psd", "question", "reset", "review",
                              "setup", "wireframe"]

    def commands(group):
        return sorted(next(a for a in groups[group]._actions if a.dest == "command").choices)

    assert commands("export") == ["add-image", "add-source", "assemble", "begin", "done", "next", "package", "plan",
                                  "prepare", "psd-build", "psd-qa", "redo", "regen", "report", "sprites"]   # P5 (06/12): psd-build / psd-qa run their stage like assemble   # regen (05/12): like redo, sends a component back to generate; sets no stage
    assert commands("ask") == ["cancel", "open", "revoke-delegation", "wait"] and commands("review") == ["open"]   # Q4: revoke only narrows
    assert commands("psd") == ["recipe"]                     # P2 (06/12): drafts and recipes only; sets no stage
    for name in ("setup", "wireframe", "mockup"):
        assert commands(name) == ["begin", "done"]
    run("export", "begin", *K(kit))
    for argv in (["export", "stage", "--name", "plan", "--status", "passed"], ["export", "step", "--text", "x"],
                 ["export", "set-stage", "plan", "passed"], ["state", "set", "plan=passed"],
                 ["export", "next", "--stage", "masters"], ["export", "plan", "--force"],
                 ["export", "prepare", "--skip-gate"]):
        payload, code = run(*argv, *K(kit))
        assert code == 1 and payload["code"] == "USAGE", argv
    assert stages_of(kit) == {}


# ================================================================ integrity
def test_integrity_file_is_current_and_detects_a_change(tmp_path):
    now = integrity.check()
    assert now["status"] == "ok", ("the skill's scripts/forms changed: run `.venv/Scripts/python.exe tools/make_integrity.py` "
                                  f"in v2/ ({now['changed'] + now['missing'] + now['extra']})")
    skill = tmp_path / "skill"
    (skill / "scripts" / "gui").mkdir(parents=True)
    (skill / "forms").mkdir()
    (skill / "scripts" / "gui" / "a.py").write_bytes(b"x = 1\r\n")
    (skill / "forms" / "f.json").write_text("{}", encoding="utf-8")
    assert integrity.check(skill)["status"] == "missing"
    from gui.kit import io

    io.write_json(skill / "integrity.json", integrity.document(skill))
    (skill / "scripts" / "gui" / "a.py").write_bytes(b"x = 1\n")       # only the line ending differs: same text
    assert integrity.check(skill)["status"] == "ok"
    (skill / "scripts" / "gui" / "a.py").write_bytes(b"x = 2\n")
    (skill / "scripts" / "gui" / "new.py").write_bytes(b"")
    (skill / "forms" / "f.json").unlink()
    r = integrity.check(skill)
    assert (r["status"], r["changed"], r["extra"], r["missing"]) == ("changed", ["scripts/gui/a.py"],
                                                                     ["scripts/gui/new.py"], ["forms/f.json"])


def test_doctor_reports_integrity_and_the_ledger(kit, monkeypatch):
    payload, code = run("kit", "doctor", *K(kit))
    assert code == 0 and payload["integrity"]["status"] == "ok" and payload["approvals"]["status"] == "empty"
    assert payload["kit"]["registered_v2"] is True
    monkeypatch.setattr(integrity, "check", lambda *a, **k: {"status": "changed", "changed": ["scripts/gui/gates/psd.py"],
                                                             "missing": [], "extra": [], "tree_sha256": "x", "files": 1})
    payload, code = run("kit", "doctor", *K(kit))
    assert code == 1 and "integrity.json" in payload["message"] and "gates/psd.py" in payload["message"]


# ============================================= a background scene over the whole canvas
def test_a_scene_over_the_whole_canvas_is_not_cut_at_its_edge(tmp_path):
    """AS94 Shop 07/12: background_world, placed over the whole screen [0, 0, 1671, 941], blocked the PSD
    as ASSET_CUT_AT_CANVAS_EDGE. A family the builder placed over the whole canvas ends there by design;
    an icon that ends at the edge is still cut."""
    from PIL import Image
    from psd_tools import PSDImage

    from gui.psd import build as B

    ops = {"size": [128, 96], "construction": {"background_world": "smart_object_by_role", "icon_coin": "smart_object_by_role"},
           "ops": [{"op": "group", "name": "background_world", "children": [
                       {"op": "smart", "name": "background_world", "box": [0, 0, 128, 96]}]},
                   {"op": "group", "name": "icon_coin", "children": [
                       {"op": "smart", "name": "icon_coin", "box": [100, 10, 28, 28]}]}]}
    groups = {g["regex"]: g.get("canvas", False) for g in B.instance_groups(ops)}
    assert groups == {r"^background_world(#\d+)?$": True, r"^icon_coin(#\d+)?$": False}

    doc = PSDImage.new("RGBA", (128, 96))
    doc.append(doc.create_pixel_layer(Image.new("RGBA", (128, 96), (40, 120, 60, 255)), name="background_world",
                                      top=0, left=0))
    doc.append(doc.create_pixel_layer(Image.new("RGBA", (28, 28), (230, 190, 30, 255)), name="icon_coin",
                                      top=10, left=100))
    path = tmp_path / "shop.psd"
    doc.save(str(path))
    fams = [{**g, "measure": "layer_bbox"} for g in B.instance_groups(ops)]
    r = run_gate("psd.truncated_by_mask", {"kind": "psd", "path": path}, facts={"instance_groups": fams})
    assert r.codes == ["ASSET_CUT_AT_CANVAS_EDGE"]
    assert [c["layer"] for c in r.details["cut_at_edge"]] == ["icon_coin"]
