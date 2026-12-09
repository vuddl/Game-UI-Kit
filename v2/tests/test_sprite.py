"""Slices 5-6, the cases around the main run: K8 stops at the third attempt, the image
budget (Q3), a screen that is not delivered (Đ6), a square crop that never reaches the
review page, the user's refusals on the sprite page, and the gates added in these slices."""

from __future__ import annotations

import json

import numpy as np

from _export_helpers import review_in_process, run, write_draft
from _sprite_helpers import K, generate_all, hand_in, next_, shape, start, tiny_plan, tiny_png

from gui import gates
from gui.kit import paths
from gui.policy import policy as P
from gui.runner import retry
from gui.runner.run_gate import run_gate
from gui.state import store


def units_of(kit) -> dict:
    return store.load(kit)["runs"]["export"]["units"]


def stages_of(kit) -> dict:
    return {n: s["status"] for n, s in store.load(kit)["runs"]["export"]["stages"].items()}


def answer(kit, action, value, words="người dùng trả lời trong chat"):
    assert action["action"] == "ask_question", action
    payload, code = run("question", "answer", "--id", action["question"]["id"], "--value", value, "--evidence", words, *K(kit))
    assert code == 0, payload


def run_action(kit, action):
    assert action["action"] == "run", action
    # docs note (6): the command is complete, `py -3 "<abs gui.py>" export sprites --kit "<kit>"`
    return run(*action["run"].split('gui.py" ', 1)[1].split(" --kit")[0].split(), *K(kit))


# ============================================== K8, the image budget, Đ6, ui_kit
def test_k8_stops_at_the_third_attempt_and_the_other_screen_is_delivered(kit, tmp_path):
    """An icon generated on an opaque plate is blocked by the sprite gates every time: second
    attempt the same way, third another way, then stop and report. Each extra image is asked
    for. The screen that needs the icon is not delivered; the other one is (ui_kit)."""
    k = K(kit)
    action = start(kit, {"Alpha.png": tiny_png(("icon_coin",)), "Beta.png": tiny_png(("icon_coin", "icon_close"), (70, 50, 60))},
                   lambda names: tiny_plan({names[0]: ["icon_coin"], names[1]: ["icon_coin", "icon_close"]}),
                   formats=("ui_kit",), reserve=0)                       # B4: no spare image, so every retry asks
    bad = {"icon_close": "plate"}
    assert (action["request"], action["method"], action["expect"]["names"]) == ("s1_1__a1", "gen_sheet", ["icon_coin", "icon_close"])
    assert hand_in(kit, action, tmp_path, variants=bad)[1] == 0
    payload, code = run_action(kit, next_(kit)[0])
    assert code == 2 and payload["code"] == "SPRITES_BLOCKED" and "OPAQUE_BACKGROUND" in payload["codes"]
    assert payload["passed"] == ["icon_coin"] and payload["blocked"]["icon_close"]["status"] == "retry"
    assert payload["blocked"]["icon_close"]["attempts_left"] == 2
    assert not kit.path("elements/icons/icon_close.png").exists()             # a blocked sprite is not kept
    assert "icons/icon_close" not in kit.read_json(paths.MANIFEST)["elements"]

    # Q3: the approved number (1) is used up -> the user is asked; nothing is generated meanwhile
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_question", "masters")
    assert action["budget"] == {"approved_max": 1, "retry_reserve": 0, "extra_granted": 0, "used": 1, "left": 0}
    assert [o["value"] for o in action["question"]["options"]] == ["allow", "stop"]
    spare = tmp_path / "spare.png"
    spare.write_bytes(tiny_png(("icon_close",)))
    payload, code = run("export", "add-image", "--request", "s1_1__a2__icon_close", "--file", spare, *k)
    assert code == 3 and payload["code"] == "IMAGE_BUDGET_EXCEEDED"
    assert next_(kit)[0]["question"]["id"] == action["question"]["id"]         # the same question, not a second one
    answer(kit, action, "allow", "ừ gen thêm 1 ảnh đi")

    action, code = next_(kit)                                                 # attempt 2: the same way
    assert (code, action["action"], action["request"], action["method"]) == (4, "generate", "s1_1__a2__icon_close", "gen_sheet")
    assert action["expect"]["names"] == ["icon_close"] and "cut out" in action["prompt"]
    # B4: the image counts when its request is handed out (here), not when it is handed in
    assert action["attempts_left"] == {"icon_close": 2} and action["budget"]["left"] == 0
    assert hand_in(kit, action, tmp_path, variants=bad)[1] == 0
    payload, code = run_action(kit, next_(kit)[0])
    assert code == 2 and payload["blocked"]["icon_close"] == {**payload["blocked"]["icon_close"], "status": "retry", "attempts_left": 1}
    action = next_(kit)[0]
    answer(kit, action, "allow")
    action, code = next_(kit)                                                 # attempt 3: another way
    assert (action["request"], action["method"], action["expect"]["kind"]) == ("icon_close__a3", "gen_single", "single")
    payload, code = hand_in(kit, action, tmp_path, variants=bad)
    assert code == 2 and payload["code"] == "IMAGE_ALREADY_USED"               # the image of attempt 2 handed in again
    assert hand_in(kit, action, tmp_path, variants=bad, scale=1.5)[1] == 0
    payload, code = run_action(kit, next_(kit)[0])
    assert code == 2 and payload["blocked"]["icon_close"]["status"] == "stopped"

    # stop and report, once; the review page is never reached with the blocked sprite
    action, code = next_(kit)
    assert (code, action["action"], action["code"]) == (3, "stop_report", "RETRY_BUDGET_USED") and action["ok"] is False
    tries = action["components"]["icon_close"]["attempts"]
    assert [(a["n"], a["method"], a["stage"]) for a in tries] == [(1, "gen_sheet", "sprites"), (2, "gen_sheet", "sprites"),
                                                                 (3, "gen_single", "sprites")]
    assert all("OPAQUE_BACKGROUND" in a["codes"] for a in tries)
    assert [d["layout"] for d in action["not_delivered"]] == ["beta__v1"] and action["still_in_progress"] == ["alpha__v1"]
    assert run("review", "open", "--stage", "sprite_review", "--no-browser", *k)[1] == 5
    assert run_gate("flow.retry_budget", {"kind": "kit", "path": kit.root}).ok
    state = kit.read_json(paths.STATE)
    state["runs"]["export"]["units"]["icon_close"]["attempts"].append({"n": 4, "method": "gen_sheet", "codes": []})
    saved = kit.path(paths.STATE).read_bytes()
    kit.path(paths.STATE).write_text(json.dumps(state), encoding="utf-8")       # a fourth attempt written by hand
    assert "RETRY_BUDGET_EXCEEDED" in run_gate("flow.retry_budget", {"kind": "kit", "path": kit.root}).codes
    kit.path(paths.STATE).write_bytes(saved)

    # Đ6: the run goes on with the screen that does not need the stopped component
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites")
    assert run_action(kit, action)[1] == 0
    action, code = next_(kit)
    assert (action["action"], action["stage"], action["layouts"], action["not_delivered"]) == ("run", "assemble", ["alpha__v1"], ["beta__v1"])
    assert stages_of(kit)["nineslice_review"] == "skipped"
    payload, code = run_action(kit, action)
    assert code == 0 and list(payload["layouts"]) == ["alpha__v1"] and payload["not_delivered"][0]["layout"] == "beta__v1"
    assert not kit.path("mockups/beta__v1.json").exists()
    assert next_(kit)[0]["action"] == "ask_review"
    spec, _ = review_in_process(kit, "sprite_review")
    assert [i["title"] for i in spec["items"]] == ["Bảng sprite (1 sprite)", "Màn alpha ghép từ sprite"]
    payload, code = run_action(kit, next_(kit)[0])
    assert code == 0 and payload["sprites"] == 1 and payload["not_delivered"][0]["layout"] == "beta__v1"
    root = kit.path(paths.DELIVERY_DIR)
    assert sorted(f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()) == [
        "UI/Base/icons/icon_coin.png", "UI/alpha/demo/alpha__v1.png", "UI/manifest.json"]          # ui_kit: the assembled screen too
    assert not [d for d in root.rglob("*") if d.is_dir() and not any(d.iterdir())]
    rep = kit.read_json(paths.DELIVERY_REPORT, "gui.delivery_report/2")
    assert rep["formats"] == ["ui_kit"] and rep["layouts"] == ["alpha__v1"]
    assert {k: rep["image_gen"][k] for k in ("approved_max", "retry_reserve", "used", "extra_granted")} == {
        "approved_max": 1, "retry_reserve": 0, "used": 3, "extra_granted": 2}
    assert [a["quote"] for a in rep["user_answers"]] == ["ừ gen thêm 1 ảnh đi", "người dùng trả lời trong chat"]
    lost = rep["not_delivered"][0]
    assert lost["layout"] == "beta__v1" and lost["components"][0]["component"] == "icon_close"
    assert len(lost["components"][0]["attempts"]) == 3 and "OPAQUE_BACKGROUND" in lost["reason"]
    action = next_(kit)[0]
    assert action["action"] == "done"
    text = kit.path(paths.REPORT_TEXT).read_text(encoding="utf-8")
    assert "Màn beta (beta__v1)" in text and "lần 3 (gen_single)" in text and "Không có bản chưa đạt nào được giao kèm" in text
    assert "cho thêm 2 ảnh" in text and "ừ gen thêm 1 ảnh đi" in text              # B4: the quote, with its time
    assert run("export", "done", *k)[1] == 0


# ====================================== a square crop is blocked, never "please look"
def test_square_crop_is_blocked_at_assemble_and_budget_stop_ends_the_run(kit, tmp_path):
    """A button drawn on an opaque plate passes the file gates (a button need not be cut out)
    but the assembled screen shows straight edges the demo does not have: blocked, back to
    masters, never on the review page. The user then refuses more images: nothing deliverable."""
    k = K(kit)
    action = start(kit, {"Gamma.png": tiny_png(("btn_green",))}, lambda names: tiny_plan({names[0]: ["btn_green"]}),
                   reserve=0)
    assert hand_in(kit, action, tmp_path, variants={"btn_green": "plate"})[1] == 0
    payload, code = run_action(kit, next_(kit)[0])
    assert code == 0 and payload["passed"] == ["btn_green"], payload
    action = next_(kit)[0]
    assert (action["action"], action["stage"]) == ("run", "assemble")
    payload, code = run_action(kit, action)
    assert code == 2 and payload["code"] == "ASSEMBLE_BLOCKED" and "CUT_EDGE" in payload["codes"], payload
    assert payload["blocked"]["btn_green"]["status"] == "retry" and payload["layouts"]["gamma__v1"]["needs_review"] == []
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    assert report["components"]["btn_green"]["verdict"] == "block"
    last = units_of(kit)["btn_green"]["attempts"][-1]
    assert last["stage"] == "assemble" and "CUT_EDGE" in last["codes"]
    assert run("review", "open", "--stage", "sprite_review", "--no-browser", *k)[1] == 5      # no page for a block
    assert run("export", "package", *k)[1] == 5
    action = next_(kit)[0]                                                    # a new image needs the user's word (Q3)
    answer(kit, action, "stop", "thôi dừng, không gen thêm")
    action, code = next_(kit)
    assert (code, action["action"], action["code"]) == (3, "stop_report", "RETRY_BUDGET_USED")
    assert action["components"]["btn_green"]["codes"][0] == "IMAGE_BUDGET_DENIED" and "CUT_EDGE" in action["components"]["btn_green"]["codes"]
    for _ in range(2):                                                        # and it stays stopped
        action, code = next_(kit)
        assert (code, action["action"], action["code"]) == (3, "stop_report", "NOTHING_DELIVERABLE")
    assert run("export", "done", *k)[1] == 2 and not kit.path(paths.DELIVERY_DIR).exists()


# ================================================= the user's refusals on the sprite page
def test_refusals_on_the_sprite_page_send_components_back(kit, tmp_path):
    k = K(kit)
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=0)
    L = "delta__v1"
    payload, code = hand_in(kit, action, tmp_path, extra_blob=True)           # one element too many on the sheet
    assert code == 2 and payload["codes"] == ["SHEET_COUNT_MISMATCH"] and payload["cut"]["found"] == 3
    assert payload["components"] == {"icon_coin": "retry", "icon_close": "retry"} and payload["budget"]["used"] == 1
    action = next_(kit)[0]
    answer(kit, action, "allow")
    action = next_(kit)[0]
    assert action["request"] == "s1_1__a2" and "exactly the listed elements" in action["prompt"]
    assert hand_in(kit, action, tmp_path, variants={"icon_coin": "tint"})[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0

    # a state sprite nobody asked for (K3 / M4) blocks the set, whoever put it there
    extra = kit.path("elements/icons/icon_close_pressed.png")
    extra.write_bytes(kit.path("elements/icons/icon_close.png").read_bytes())
    stale = next_(kit)[0]
    payload, code = run("export", "sprites", *k)
    assert code == 2 and payload["code"] == "SPRITE_SET_BLOCKED" and "STATE_NOT_REQUESTED" in payload["codes"], (stale, payload)
    action, code = next_(kit)
    # docs note (4): a file the script did not make is never deleted by the model: the user is told
    assert (code, action["action"], action["stage"], action["code"]) == (3, "stop_report", "sprites", "STATE_NOT_REQUESTED")
    assert action["files"] == ["elements/icons/icon_close_pressed.png"] and extra.exists()
    extra.unlink()                                                            # the user moves it away
    assert run("export", "sprites", *k)[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0                             # assemble
    assert kit.read_json(paths.ASSEMBLE_REPORT)["components"]["icon_coin"]["verdict"] == "review"

    # the user refuses the component the measurement asked them to look at, with words: the words decide
    # (real run 05/12: "ghép lại thôi không gen lại hình" must never spend an image); here they ask a redraw
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review", only={"icon_coin": ("reject", "coin phải vàng hơn")})
    action, code = next_(kit)
    assert (code, action["action"], action["codes"]) == (2, "fix", ["SPRITES_REJECTED_BY_USER"]), action
    assert action["components"] == ["icon_coin"] and "plan_then" in action and "không gen lại" in action["message"]
    assert units_of(kit)["icon_coin"]["status"] == "passed"                  # nothing went back on its own
    payload, code = run("export", "redo", "--component", "icon_coin", "--note", "coin phải vàng hơn", *k)
    assert code == 0 and payload["status"] == {"icon_coin": "retry"}
    action = next_(kit)[0]
    answer(kit, action, "allow")
    action = next_(kit)[0]
    assert (action["action"], action["request"], action["expect"]["names"]) == ("generate", "icon_coin__a3", ["icon_coin"])
    assert action["method"] == "gen_single" and "coin phải vàng hơn" in action["prompt"]
    assert action["user_notes"] == ["icon_coin (trang duyệt sprite, người dùng yêu cầu làm lại): coin phải vàng hơn"]
    assert action["user_notes_from"][0]["page"] == "sprite_review" and action["message"].startswith("NGƯỜI DÙNG ĐÃ GHI CHÚ")
    tries = units_of(kit)["icon_coin"]["attempts"]
    assert tries[-1]["codes"] == ["REJECTED_BY_USER"] and tries[-1]["stage"] == "sprite_review"
    assert hand_in(kit, action, tmp_path)[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0 and run_action(kit, next_(kit)[0])[1] == 0     # sprites, assemble
    assert kit.read_json(paths.ASSEMBLE_REPORT)["components"]["icon_coin"]["verdict"] == "pass"

    # the user refuses the whole table: the model names the component from the user's words
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review", only={"Bảng sprite": ("reject", "nút đóng bị răng cưa")})
    action, code = next_(kit)
    assert (code, action["action"], action["codes"]) == (2, "fix", ["SPRITES_REJECTED_BY_USER"])
    assert action["user_notes"] == [f"{store.load(kit)['runs']['export']['run_id']}: nút đóng bị răng cưa"]
    assert run("export", "package", *k)[1] == 5
    payload, code = run("export", "redo", "--component", "icon_nope", "--note", "x", *k)
    assert code == 1 and payload["code"] == "COMPONENT_UNKNOWN"
    payload, code = run("export", "redo", "--component", "icon_close", "--note", "nút đóng bị răng cưa", *k)
    assert code == 0 and payload["status"] == {"icon_close": "retry"}
    assert run("export", "redo", "--component", "icon_coin", "--note", "x", *k)[1] == 5      # only while the refusal stands
    action = next_(kit)[0]
    answer(kit, action, "allow")
    action = next_(kit)[0]
    assert (action["request"], action["method"]) == ("icon_close__a3", "gen_single") and "nút đóng bị răng cưa" in action["prompt"]
    assert hand_in(kit, action, tmp_path, scale=2.0)[1] == 0                   # drawn larger: the script scales it down
    assert run_action(kit, next_(kit)[0])[1] == 0 and run_action(kit, next_(kit)[0])[1] == 0
    assert kit.read_json(paths.MANIFEST)["elements"]["icons/icon_close"]["normalize"]["scale"] == 0.5
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review")
    payload, code = run_action(kit, next_(kit)[0])
    assert code == 0 and payload["sprites"] == 2, payload
    rep = kit.read_json(paths.DELIVERY_REPORT)
    assert {k: rep["image_gen"][k] for k in ("approved_max", "used", "extra_granted")} == {
        "approved_max": 1, "used": 4, "extra_granted": 3}
    assert next_(kit)[0]["action"] == "done" and run("export", "done", *k)[1] == 0


# ============================================================ reset, by the journal
def test_reset_removes_form_images_review_crops_and_requests(kit, tmp_path):
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}))
    assert hand_in(kit, action, tmp_path)[1] == 0
    image = kit.read_json(paths.BRIEF_EXPORT)["sources"][0]["image"]["path"]
    made = [image, paths.PLAN, paths.MASTERS, "components/gen/s1_1__a1.png", "components/masters/icon_coin.png",
            "export/requests/s1_1__a1.json", "export/requests/s1_1__a1/icon_coin.png"]
    crops = [f for f in kit.path("export/work/plan_review").rglob("*.png")]
    assert all(kit.path(p).is_file() for p in made) and len(crops) == 1          # one numbered picture (09/12)
    payload, code = run("reset", *K(kit))
    assert code == 0, payload
    assert not [p for p in made if kit.path(p).exists()] and not [f for f in crops if f.exists()]
    assert not kit.path("inputs").exists() and not kit.path("export").exists() and not kit.path("components").exists()
    assert kit.path(paths.LEDGER).is_file()                                    # the approval book is never undone


# ================================================================= pieces and gates
def test_cutting_keeps_a_thin_outline_and_reads_one_line_as_one_row():
    from PIL import Image

    from gui.sprite import slice as SL

    sheet = Image.new("RGBA", (420, 240), (0, 255, 0, 255))
    sheet.alpha_composite(shape("panel_popup", 120, 160), (20, 20))            # tall, then two short ones on the same line
    sheet.alpha_composite(shape("icon_coin", 40, 40), (180, 20))
    sheet.alpha_composite(shape("icon_close", 32, 32), (300, 20))
    got = SL.extract_alpha(np.asarray(sheet).astype(float))
    assert got["source"] == "key"
    boxes, labels, _ = SL.regions(got["rgba"])
    assert [(b["x0"], b["y1"] - b["y0"] + 1) for b in boxes] == [(20, 160), (180, 40), (300, 32)]
    coin = SL.cut(got["rgba"], labels, boxes[1])
    assert np.array_equal(coin, np.asarray(shape("icon_coin", 40, 40)))        # the brown outline is not unmixed into gold
    opaque = SL.extract_alpha(np.asarray(Image.effect_noise((64, 64), 80).convert("RGBA")).astype(float))
    assert opaque["source"] == "opaque" and opaque["key"] is None


def test_stretchable_without_a_uniform_middle_cannot_be_nine_sliced():
    from gui.sprite import normalize as N

    rng = np.random.default_rng(3)
    noisy = np.dstack([rng.integers(0, 255, (56, 200, 3), dtype=np.uint8), np.full((56, 200), 255, np.uint8)])
    canvas, border, info = N.compact(noisy, "x", [200, 56], [100, 56])     # the plan needs it to stretch
    assert canvas is None and info["error"] == "NINESLICE_NO_UNIFORM_BAND"
    # A3: one placement size only -> the axis is not compacted, the sprite keeps its size there
    canvas, border, info = N.compact(noisy, "x", [200, 56])
    assert border is None and info["mode"] == "fixed" and "x" in info["skipped_axes"]
    assert canvas.shape[1] >= 200
    canvas, border, info = N.compact(np.asarray(shape("btn_green", 520, 112)), "x", [260, 56])   # drawn at 2x
    assert canvas.shape[0] == 56 and canvas.shape[1] % 4 == 0 and canvas.shape[1] <= 64 and info["scale"] == 0.5
    assert border["left"] >= 6 and border["top"] == 0
    small, info = N.fixed(np.asarray(shape("icon_coin", 20, 20)), [40, 40])    # never scaled up
    assert small.shape[:2] == (20, 20) and info["upscale_needed"]


def test_retry_rules_and_the_retry_gate(tmp_path):
    assert retry.limits() == (3, 2) and P.load().entries("flow.retry_budget")["max_attempts"]["decision"] == "K8"
    unit = retry.new_unit()
    assert retry.next_attempt(unit, "gen_sheet") == {"n": 1, "method": "gen_sheet"}
    retry.start(unit, "gen_sheet")
    assert retry.fail(unit, ["TRIM"], "sprites") == "retry" and retry.next_attempt(unit, "gen_sheet") == {"n": 2, "method": "gen_sheet"}
    retry.start(unit, "gen_sheet")
    assert retry.fail(unit, ["TRIM"], "sprites") == "retry" and retry.next_attempt(unit, "gen_sheet") == {"n": 3, "method": "gen_single"}
    retry.start(unit, "gen_single")
    assert retry.fail(unit, ["TRIM"], "assemble") == "stopped" and retry.next_attempt(unit, "gen_sheet") is None

    def check(units):
        kit = tmp_path / f"k{len(list(tmp_path.iterdir()))}"
        (kit / ".gui").mkdir(parents=True)
        (kit / ".gui" / "state.json").write_text(json.dumps({"runs": {"export": {"units": units}}}), encoding="utf-8")
        return gates.get("flow.retry_budget")({"kind": "kit", "path": kit}, {})

    def u(status, *attempts):
        return {"status": status, "attempts": [{"n": n + 1, "method": m, "codes": c} for n, (m, c) in enumerate(attempts)]}

    assert check({}).ok and check({"a": unit}).ok and check({"a": u("passed", ("gen_sheet", []))}).ok
    assert check({"a": u("retry", ("gen_sheet", ["X"]), ("gen_single", []))}).codes == ["RETRY_METHOD_CHANGED_EARLY"]
    assert check({"a": u("cut", ("gen_sheet", ["X"]), ("gen_sheet", ["X"]), ("gen_sheet", []))}).codes == ["RETRY_METHOD_NOT_CHANGED"]
    assert check({"a": u("retry", ("gen_sheet", ["X"]), ("gen_sheet", ["X"]), ("gen_single", ["X"]))}).codes == ["RETRY_NOT_STOPPED"]
    assert check({"a": u("cut", ("gen_sheet", []), ("gen_sheet", []))}).codes == ["RETRY_WITHOUT_FAILURE"]
    assert check({"a": u("passed", ("gen_sheet", ["X"]))}).codes == ["UNIT_PASSED_WITH_CODES"]
    four = u("stopped", ("gen_sheet", ["X"]), ("gen_sheet", ["X"]), ("gen_single", ["X"]), ("gen_sheet", ["X"]))
    assert "RETRY_BUDGET_EXCEEDED" in check({"a": four}).codes
    assert check({"a": {"status": "weird", "attempts": []}}).codes == ["RETRY_RECORD_INVALID"]
    assert gates.get("flow.retry_budget")({"kind": "kit", "path": tmp_path}, {}).codes == ["FLOW_STATE_MISSING"]
    r = run_gate("flow.retry_budget", {"kind": "kit", "path": tmp_path}, tighten={"max_attempts": 5})
    assert r.rejected and r.params["max_attempts"] == 3                        # K8 cannot be loosened by a caller


def test_visual_review_gate_needs_a_ledger_kit(tmp_path):
    old = tmp_path / "old"
    (old / "export" / "delivery").mkdir(parents=True)
    assert gates.get("sprite.visual_review_signed")({"kind": "kit", "path": old}, {}).codes == ["LEDGER_MISSING"]
    assert "sprites_png" in __import__("gui.gates._psd_delivery", fromlist=["x"]).SPRITE_FORMATS


def test_backdrop_must_be_derived_from_an_approved_parent(kit):
    from _sprite_helpers import home_png, pause_png, two_screen_plan

    assert run("export", "begin", *K(kit))[1] == 0
    from _export_helpers import send_form_in_process

    send_form_in_process(kit, {"Home.png": home_png(), "Pause.png": pause_png()})
    assert next_(kit)[0]["action"] == "run" and run("export", "prepare", *K(kit))[1] == 0

    def codes(change):
        plan = two_screen_plan()
        change(plan["components"]["backdrop_pause"])
        payload, code = run("export", "plan", "--from", write_draft(kit, plan), *K(kit))
        return payload.get("codes") if code else []

    assert codes(lambda c: c.update(master={"kind": "generate", "sheet": "s1"})) == ["BACKDROP_PARENT_INVALID"]
    assert codes(lambda c: c.update(master={"kind": "derived", "parent_layout": "pause__v1"})) == ["BACKDROP_PARENT_INVALID"]
    assert codes(lambda c: c.update(master={"kind": "derived", "parent": {"path": "kit.json", "sha256": "0" * 64}})) == ["BACKDROP_PARENT_INVALID"]
    assert codes(lambda c: c["placements"][0].update(box=[0, 0, 400, 300])) != []
    image = kit.read_json(paths.BRIEF_EXPORT)["sources"][0]["image"]
    assert codes(lambda c: c.update(master={"kind": "derived", "parent": image})) == []      # an image approved in the ledger
    assert codes(lambda c: None) == []


# ============================================== formats this version cannot deliver, lost approvals, --names
def test_psd_or_zip_stops_right_after_the_form(kit, monkeypatch):
    from _export_helpers import send_form_in_process
    from gui.ask import forms

    monkeypatch.setattr(forms, "NOT_YET", {})      # B3: the form hides zip now; a brief that has it still stops here
    assert run("export", "begin", *K(kit))[1] == 0
    send_form_in_process(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))}, formats=("sprites_png", "zip"))
    for _ in range(2):
        action, code = next_(kit)
        assert (code, action["action"], action["stage"], action["code"], action["formats"]) == (
            3, "stop_report", "prepare", "FORMAT_NOT_IMPLEMENTED", ["zip"])
    assert stages_of(kit) == {"intake": "passed", "brief": "passed"}           # nothing planned, nothing generated
    assert not kit.path(paths.REQUESTS_DIR).exists()


def test_an_approval_answered_again_reopens_its_stage(kit, tmp_path):
    """`next` re-checks the signed approvals of every passed review stage: when the record in
    force is no longer the approval the stage stands on, the stage is open again."""
    from gui.ask import approvals as AP

    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}))
    assert action["action"] == "generate" and stages_of(kit)["plan_review"] == "passed"
    old = next(r for r in AP.verify_ledger(kit.root)["records"] if r["subject"]["type"] == "plan")
    AP.append(kit.root, [{**{k: old[k] for k in ("kind", "subject", "binds", "shown")}, "approved": [],
                          "answer": {"question": "x", "value": "reject", "label": "Yêu cầu sửa kế hoạch", "note": "đổi ý"},
                          "channel": "review_page", "page_id": "rv_later", "nonce": "n2"}])   # what the review server writes
    action, code = next_(kit)
    assert (code, action["action"], action["stage"], action["codes"]) == (2, "fix", "plan", ["PLAN_REJECTED_BY_USER"])
    st = stages_of(kit)
    assert st["plan"] == "blocked" and st["plan_review"] != "passed"
    payload, code = run("export", "add-image", "--request", "s1_1__a1", "--file", tmp_path / "x.png", *K(kit))
    assert code == 5                                                          # production waits for the plan again


def test_add_image_names_give_the_order_seen_on_the_image(kit, tmp_path):
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}))
    request = json.loads(open(action["request_file"], encoding="utf-8").read())
    request["expect"]["names"] = ["icon_close", "icon_coin"]                  # the image came out in the other order
    from _sprite_helpers import gen_image

    image = tmp_path / "swapped.png"
    image.write_bytes(gen_image(request))
    payload, code = run("export", "add-image", "--request", action["request"], "--file", image, "--names", "icon_coin", *K(kit))
    assert code == 1 and payload["code"] == "NAMES_MISMATCH"
    payload, code = run("export", "add-image", "--request", action["request"], "--file", image,
                        "--names", "icon_close,icon_coin", *K(kit))
    assert code == 0, payload
    from PIL import Image

    with Image.open(kit.path("components/masters/icon_coin.png")) as im:
        assert im.convert("RGB").getpixel((20, 8)) == (245, 200, 40)          # the gold one is the coin
