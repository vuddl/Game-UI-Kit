"""The real `$export2` run on the AS94 Pause screen (Codex + image_gen, 05/12) from the moment it stopped.

That run used 12 of 12 approved images, passed 17 of 22 components and asked the user for 5 more
images for components whose generated image was CLEAN: the plan did not describe them (boxes drawn
around the visible part of objects that cover each other, a thumb box 4 px too wide, a popup with a
notch planned as a 9-slice). A new image could never repair that.

The kit here is brought to that state with the real data (regression/fixtures/e2e/as94_pause_trial:
the plan Codex wrote, the units and the image book of the state, the masters the script had cut
from the real sheets; see fixture.json for what was scaled down). The form, the plan review and
every later review are done by the "user" over HTTP; the "model" does what the actions say.
"""

from __future__ import annotations

import copy
import json
import shlex
from pathlib import Path

import pytest

from _export_helpers import review_in_process, run, write_draft
from _sprite_helpers import before_families, K, made_whole, next_, start

from gui.export import masters as M
from gui.export import triage as T
from gui.kit import paths
from gui.runner.run_gate import run_gate
from gui.state import store

HERE = Path(__file__).resolve().parent / "regression" / "fixtures" / "e2e"
FIX, TARGETS = HERE / "as94_pause_trial", HERE / "as94_pause"
FOCUS = ("art_spray", "art_sponge", "art_cloth", "slider_thumb", "panel_popup")
pytestmark = pytest.mark.skipif(not (FIX / "fixture.json").is_file() or not (TARGETS / "pause.png").is_file(),
                                reason="fixture missing")


@pytest.fixture(autouse=True)
def _before_families(monkeypatch):
    before_families(monkeypatch)


def _argv(line: str) -> list[str]:
    toks = [t.strip('"') for t in shlex.split(line, posix=False)]
    rest = toks[next(n for n, t in enumerate(toks) if t.endswith("gui.py")) + 1:]
    if "--kit" in rest:
        j = rest.index("--kit")
        rest = rest[:j] + rest[j + 2:]
    return rest


LAYER_Z = ("art_spray", "art_brush", "art_sponge", "panel_title", "art_cloth")     # bottom to top, as on the demo


def trial_plan() -> dict:
    """The plan Codex wrote. Revision (M9, user 05/12): the plan gate now wants `z` on a component that
    partly covers another one (LAYER_ORDER_MISSING: this very plan drew three cleaning tools above the
    title plaque they sit behind), so the order the demo shows is written here; nothing else changes."""
    plan = json.loads((FIX / "plan.json").read_text(encoding="utf-8"))
    for z, cid in enumerate(LAYER_Z):
        plan["components"][cid]["placements"][0]["z"] = z
    return plan


def stuck_kit(kit, whole_popup: bool = False) -> dict:
    """The kit at the moment the real run stopped. -> the fixture document.
    `whole_popup`: the popup master as it SHOULD have been generated (M9: a complete outline, the area
    behind the title filled), for the tests that follow the run past the sprite gates; the real master
    has the title's shape cut out of it and is blocked there (OCCLUDER_BAKED_IN)."""
    fx = json.loads((FIX / "fixture.json").read_text(encoding="utf-8"))
    plan = trial_plan()
    images = {"pause.png": (TARGETS / "pause.png").read_bytes(), "kitchen.png": (TARGETS / "kitchen.png").read_bytes()}
    action = start(kit, images, lambda layouts: plan, reserve=fx["budget"]["retry_reserve"])
    assert action["action"] == "generate" and action["budget"]["approved_max"] == fx["budget"]["approved_max"]
    run_id = store.load(kit)["runs"]["export"]["run_id"]

    def inject(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        index = kit.read_json(paths.MASTERS)
        for cid, row in fx["masters_index"].items():
            data = (FIX / "masters" / f"{cid}.png").read_bytes()
            if whole_popup and cid == "panel_popup":
                import io as _io

                from PIL import Image

                buf = _io.BytesIO()
                made_whole(Image.open(_io.BytesIO(data))).save(buf, "PNG")
                data = buf.getvalue()
                row = {**row, "sha256": __import__("hashlib").sha256(data).hexdigest()}
            tx.write_bytes(row["path"], data)
            index["components"][cid] = row
        tx.write_json(paths.MASTERS, index)
        for f in (FIX / "gen").glob("*.png"):
            tx.write_bytes(f"{paths.GEN_DIR}/{f.name}", f.read_bytes())
        for f in (FIX / "requests").glob("*.json"):
            doc = json.loads(f.read_text(encoding="utf-8"))
            tx.write_json(f"{paths.REQUESTS_DIR}/{f.name}", {**doc, "run_id": run_id})
        for cid, unit in copy.deepcopy(fx["units"]).items():
            if unit["status"] == "passed":
                unit["status"] = "cut"                      # its sprite is built again here, from the real master
            r["units"][cid] = unit
        r["image_gen"] = {**copy.deepcopy(fx["image_gen"]), "grants": []}

    store.update(kit, inject, "test.inject_trial_state", "export")
    return fx


def test_the_stopped_run_goes_on_with_a_plan_fix_and_only_the_cut_out_popup_is_drawn_again(kit, tmp_path, monkeypatch):
    k = K(kit)
    fx = stuck_kit(kit)
    units = store.load(kit)["runs"]["export"]["units"]
    assert sorted(c for c, u in units.items() if u["status"] == "retry") == sorted(FOCUS)
    assert M.budget(kit, store.load(kit)["runs"]["export"]) == {
        "approved_max": 7, "retry_reserve": 5, "extra_granted": 0, "used": 12, "left": 0}

    # what the run did at this point before the fix: ONE question for five more images
    with monkeypatch.context() as m:
        m.setattr(M, "recover", lambda kit: [])
        m.setattr(M, "plan_fixes", lambda kit, run: [])
        asked, code = next_(kit)
    assert (code, asked["action"], asked["stage"]) == (3, "ask_question", "masters")
    assert len(asked["waiting_requests"]) == 5 and "thiếu 5 ảnh" in asked["question"]["text"]

    # now: the images already handed in are used, the question is taken back, the PLAN is to be corrected
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (2, "fix", "plan"), action
    assert action["codes"] == [T.BOX_CODE, T.STRETCH_CODE] and action["write"] == paths.PLAN_DRAFT
    assert "export plan --from" in action["then"] and "export regen" in action["regen"]
    assert action["budget"]["used"] == 12
    q = kit.read_json(".gui/question.json")
    assert q["status"] == "cancelled" and q["evidence"]["channel"] == "script"
    problems = {p["component"]: p for p in action["problems"]}
    assert sorted(problems) == sorted(FOCUS)
    units = store.load(kit)["runs"]["export"]["units"]
    assert all(units[c]["status"] == "cut" and len(units[c]["attempts"]) == 2 for c in FOCUS)
    # the second spray sheet was blocked for bubbles read as digits; the first one only by the box: it is cut again
    assert units["art_spray"]["use"] == 1 and units["art_spray"]["recovered"]["recut"] is True
    assert kit.read_json(paths.MASTERS)["components"]["art_spray"]["request"] == "cleaning_art_1__a1"
    # x cannot be made compact (the tab in the top side); the plain body collapses on y once the resize keeps the
    # colour of the faint edge (07/12: LANCZOS ringing had split it into two plain zones, user 07/12: "y")
    assert problems["panel_popup"]["codes"] == [T.STRETCH_CODE] and problems["panel_popup"]["suggest"]["axes"] == "y"
    assert sorted(problems["panel_popup"]["not_compact"]) == ["x"]
    assert problems["slider_thumb"]["suggest"]["fit"]["boxes"][0]["box"] == [664, 1193, 108, 108]
    assert problems["slider_thumb"]["measured"]["needed_snap"] == pytest.approx(0.0357, abs=1e-4)
    assert next_(kit)[0]["problems"] == action["problems"]                  # asked again: the same, nothing spent
    (tmp_path / "fix_action.json").write_text(json.dumps(action, ensure_ascii=False, indent=1), encoding="utf-8")

    # the model corrects the draft as the action says: the cleaning tools cover each other on the demo
    # (the box was the visible part): the whole object, behind what covers it; the thumb is a circle;
    # the popup has a notch, so it is one fixed sprite
    draft = trial_plan()
    comps = draft["components"]
    for cid in ("art_spray", "art_sponge", "art_cloth"):
        cover = problems[cid]["suggest"]["cover"]
        for p, b in zip(comps[cid]["placements"], cover["boxes"]):
            x, y = p["box"][:2]
            p["box"] = [x, y, b["box"][2], b["box"][3]]                     # the visible top-left stays where it is
        comps[cid]["export_size"] = cover["export_size"]
    for z, cid in enumerate(("art_spray", "art_brush", "art_sponge", "panel_title", "art_cloth")):
        comps[cid]["placements"][0]["z"] = z                                 # the title plaque covers three of them
    fit = problems["slider_thumb"]["suggest"]["fit"]
    for p, b in zip(comps["slider_thumb"]["placements"], fit["boxes"]):
        p["box"] = b["box"]
    comps["slider_thumb"]["export_size"] = fit["export_size"]
    popup = problems["panel_popup"]["suggest"]
    comps["panel_popup"]["stretchable"] = {"axes": popup["axes"], "reason": "co theo nội dung"}
    comps["panel_popup"]["export_size"] = [912, comps["panel_popup"]["export_size"][1]]   # x no longer stretches
    payload, code = run(*_argv(action["then"])[:-1], write_draft(kit, draft), *k)
    assert code == 0, payload

    # the plan changed: the user approves it again (the page says nothing new is generated)
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "plan_review"), action
    spec, _ = review_in_process(kit, "plan_review", inputs={"Tổng quan": {"retry_reserve": fx["budget"]["retry_reserve"]}})
    # a correction that names components to fix is asked (the box of panel_popup changed its master's cut)
    assert "cần gen thêm 0 ảnh (đã gen 12)" in spec["items"][0]["question"]
    assert "Component cần sửa theo yêu cầu: " in spec["items"][0]["text"]

    # every sprite is built from the masters the kit already has; not one of the five is generated again for
    # the reasons the run asked five images for. Revision (M9, user 05/12, after seeing the popup of this
    # very run): the generated popup has the title plaque's shape CUT OUT of its top edge. That is "không
    # dựng lại đối tượng", a hard block: the popup alone goes back to `generate`, with the reason.
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    payload, code = run(*_argv(action["run"]), *k)
    assert code == 2 and payload["code"] == "SPRITES_BLOCKED" and payload["codes"] == ["OCCLUDER_BAKED_IN"], payload
    assert list(payload["blocked"]) == ["panel_popup"] and payload["plan_fix"] == {}
    assert set(FOCUS) - {"panel_popup"} <= set(payload["passed"]) and len(payload["passed"]) == 21
    qa = kit.read_json(paths.SPRITE_QA)["components"]["panel_popup"]
    assert qa["gates"]["sprite.layer_whole"]["baked_by"] == ["panel_title"] and qa["verdict"] == "block"
    assert qa["gates"]["sprite.optimal_size"]["ok"]            # the box fix worked: only the cut-out is left
    run_ = kit.read_json(paths.STATE)["runs"]["export"]
    assert run_["units"]["panel_popup"]["status"] == "retry" and run_["units"]["panel_popup"]["attempts"][-1]["codes"] == [
        "OCCLUDER_BAKED_IN"]
    for cid in set(FOCUS) - {"panel_popup"}:
        unit = run_["units"][cid]
        assert unit["status"] == "passed" and len(unit["attempts"]) == 2 and "plan_fix" not in unit, (cid, unit)
    assert run_["units"]["art_spray"]["use"] == 1

    # the budget is used up (12 of 12): ONE more image needs the user's word (Q3), nothing is generated before
    asked, code = next_(kit)
    assert (code, asked["action"], asked["stage"]) == (3, "ask_question", "masters"), asked
    assert [r["components"] for r in asked["waiting_requests"]] == [["panel_popup"]] and "thiếu 1 ảnh" in asked["question"]["text"]
    assert M.counted(kit.read_json(paths.STATE)["runs"]["export"]) == 12
    payload, code = run("question", "answer", "--id", asked["question"]["id"], "--value", "allow", "--evidence",
                        "cho gen thêm 1 ảnh", *k)
    assert code == 0, payload
    action, code = next_(kit)
    assert (code, action["action"], action["expect"]["names"]) == (4, "generate", ["panel_popup"]), action
    line = next(x for x in action["prompt"].split(chr(10)) if "panel_popup:" in x)
    assert "lies UNDER art_spray, art_sponge, panel_title, art_cloth: draw it WHOLE, as if nothing covered it" in line
    assert "no notch, no cut-out, no transparent hole" in line and "Fix from the last attempt: draw the WHOLE element" in line
    # measured on the demo: the blue around the title plaque is the popup's own rim
    assert "The band that shows around panel_title (colour #2" in line and "keep that area solid" in line
    request = json.loads(Path(action["request_file"]).read_text(encoding="utf-8"))
    under = {c["component"]: c["around"] for c in request["expect"]["cells"]["panel_popup"]["covered_by"]}
    assert under == {"art_spray": "unknown", "art_sponge": "unknown", "panel_title": "below", "art_cloth": "unknown"}
    assert action["budget"]["used"] == 13 and action["budget"]["extra_granted"] == 1
    for name in store.FLOW_GATES:
        r = run_gate(name, {"kind": "kit", "path": kit.root})
        assert r.ok, (name, r.codes, r.details)


# ------------------------------------------------- S5: the ad slot of the demo is not exported (05/12)

USER_NOTE = "riêng các demo về ads không cần phải xuất"       # typed next to "Không dùng 9-slice" on the real run
AD = "panel_ad_placeholder"
AD_BOX = [90, 40, 900, 750]


def _to_nineslice_review(kit) -> dict:
    """The stopped run brought to the 9-slice review, had the popup been generated WHOLE (M9; the real
    one is blocked at the sprite gates, first test). -> the draft in force."""
    k = K(kit)
    fx = stuck_kit(kit, whole_popup=True)
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (2, "fix", "plan"), action
    problems = {p["component"]: p for p in action["problems"]}
    draft = trial_plan()
    comps = draft["components"]
    for cid in ("art_spray", "art_sponge", "art_cloth"):
        cover = problems[cid]["suggest"]["cover"]
        for p, b in zip(comps[cid]["placements"], cover["boxes"]):
            p["box"] = [p["box"][0], p["box"][1], b["box"][2], b["box"][3]]
        comps[cid]["export_size"] = cover["export_size"]
    for z, cid in enumerate(("art_spray", "art_brush", "art_sponge", "panel_title", "art_cloth")):
        comps[cid]["placements"][0]["z"] = z
    popup = problems["panel_popup"]["suggest"]              # the whole popup has a tab in its top side: the script
    comps["panel_popup"]["stretchable"] = {"axes": popup["axes"] or "", "reason": "co theo nội dung" if popup["axes"] else ""}
    if not popup["axes"]:                                   # measured which axes can stretch (nothing is assumed)
        comps["panel_popup"].pop("nine_slice", None)
    if popup.get("fit"):
        comps["panel_popup"]["placements"][0]["box"] = popup["fit"]["boxes"][0]["box"]
        comps["panel_popup"]["export_size"] = popup["fit"]["export_size"]
    # the two blue knobs are ONE drawing at two sizes (108 and 120 px). N3: one master; N8: the placements of
    # one component share one size. So: two components, the larger one owns the master, the smaller one is
    # derived of it (merging the placements into one component is COMPONENT_SIZE_MISMATCH at assemble)
    comps["slider_thumb"]["placements"] = [
        {**p, "box": b["box"]} for p, b in zip(comps["slider_thumb"]["placements"],
                                               problems["slider_thumb"]["suggest"]["fit"]["boxes"])]
    comps["slider_thumb"]["export_size"] = problems["slider_thumb"]["suggest"]["fit"]["export_size"]
    comps["slider_thumb"]["master"] = {"kind": "derived", "of": "toggle_thumb"}
    draft["sheets"]["bars"]["components"].remove("slider_thumb")
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "plan_review", inputs={"Tổng quan": {"retry_reserve": fx["budget"]["retry_reserve"]}})
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    payload, code = run(*_argv(action["run"]), *k)
    assert code == 0, {x: payload.get(x) for x in ("code", "codes", "problems", "blocked", "plan_fix")}
    action, code = next_(kit)                    # Luồng (08/12): the 9-slices are asked on the sprite page
    assert (code, action["action"], action["stage"]) == (0, "run", "assemble"), action
    return draft


def test_the_ad_slot_is_a_placeholder_and_the_users_note_reaches_the_model(kit, monkeypatch):
    # Luồng 09/12: a 9-slice the machine proves is approved without a page; here it is shown, made so
    from gui.export import reviews as RV

    monkeypatch.setattr(RV, "nine_auto", lambda *a, **kw: {})
    k = K(kit)
    draft = _to_nineslice_review(kit)
    before = kit.read_json(paths.STATE)["runs"]["export"]
    manifest = kit.read_json(paths.MANIFEST)["elements"]
    assert f"backgrounds/{AD}" in manifest and manifest[f"backgrounds/{AD}"]["nine_slice"]
    sprites_before = {key: e["pixel_sha256"] for key, e in manifest.items()}

    # the user, on the sprite page: "Không dùng 9-slice" for the ad plate, with the words of the real run
    payload, code = run("export", "assemble", *k)
    assert code == 0, {x: payload.get(x) for x in ("code", "codes", "blocked", "problems")}
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review", only={f"9-slice · {AD}": ("reject", USER_NOTE)})
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites"), action
    assert action["user_notes"] == [f"{AD} (9-slice, người dùng chọn \"Không dùng 9-slice\"): {USER_NOTE}"]
    note = action["user_notes_from"][0]
    assert (note["page"], note["component"], note["note"], note["answer"]) == (
        "nineslice_review", AD, USER_NOTE, "Không dùng 9-slice") and note["approval_id"].startswith("ap_")
    assert action["message"].startswith("NGƯỜI DÙNG ĐÃ GHI CHÚ") and "TRƯỚC" in action["message"]
    assert "export plan --from" in action["plan_then"] and action["plan_write"] == paths.PLAN_DRAFT

    # what the real run did (the note never reached it): the fixed sprite, off by 2.46% -> a box fix. The
    # thresholds are untouched; the problem now says WHY it is fixed, and the note still travels with it
    payload, code = run(*_argv(action["run"]), *k)
    assert code == 2 and payload["code"] == "SPRITES_PLAN_FIX" and list(payload["plan_fix"]) == [AD], payload
    action, code = next_(kit)
    assert (code, action["action"], action["stage"], action["codes"]) == (2, "fix", "plan", [T.BOX_CODE]), action
    problem = action["problems"][0]
    assert problem["component"] == AD and problem["because"] == "nineslice_declined"
    assert problem["fix"].startswith("Người dùng đã chọn \"Không dùng 9-slice\"") and "user_notes" in problem["fix"]
    assert problem["measured"]["aspect_off"] == pytest.approx(0.0246, abs=2e-3)
    assert problem["measured"]["policy"] == {"aspect_snap_ratio": 0.02, "placement_tolerance": 0.02, "placement_pad_px": 4}
    assert USER_NOTE in action["user_notes"][0] and action["message"].startswith("NGƯỜI DÙNG ĐÃ GHI CHÚ")

    # the model follows the note: the ad plate and its two captions leave the plan, the slot is declared
    comps = draft["components"]
    comps.pop(AD)
    draft["sheets"]["panels"]["components"].remove(AD)
    draft["texts"] = [t for t in draft["texts"] if t["text"] not in ("MREC AD", "300 x 250 dp")]
    draft["placeholders"] = [{"layout": "pause__v1", "box": AD_BOX, "kind": "ad", "note": "MREC 300 x 250 dp"}]
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    assert payload["summary"]["placeholders"] == 1 and "placeholder_hints" not in payload
    gate = run_gate("data.component_plan", {"kind": "kit", "path": kit.root})
    assert gate.ok and gate.details["coverage"]["pause__v1"]["coverage"] >= 0.92, gate.details
    assert gate.details["placeholders"] == [{"layout": "pause__v1", "box": [float(v) for v in AD_BOX], "kind": "ad"}]

    # the user reads the plan page: the slot is shown as NOT exported; nothing new is generated
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "plan_review"), action
    assert "user_notes" not in action                        # the component the note was about is gone
    spec, _ = review_in_process(kit, "plan_review", inputs={"Tổng quan": {"retry_reserve": 5}})
    overview, pause = spec["items"][0]["text"], next(i for i in spec["items"] if "pause" in i["title"])
    assert "Vùng giữ chỗ KHÔNG xuất: 1" in overview and "cần gen thêm 0 ảnh" in spec["items"][0]["question"]
    assert "Vùng giữ chỗ quảng cáo (gạch chéo trên ảnh): KHÔNG xuất" in pause["text"]
    # Luồng (08/12): the screen's change since the approved plan is listed; nowhere else is the ad plate
    assert f"− bỏ {AD}" in pause["text"]
    assert "CẢNH BÁO" not in pause["text"] and AD not in pause["text"].replace(f"− bỏ {AD}", "")
    assert any("KHÔNG xuất" in i["label"] for i in pause["images"])

    # production goes on with the images the kit has: no sprite is built again, the ad sprite is gone
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    payload, code = run(*_argv(action["run"]), *k)
    assert code == 0, {x: payload.get(x) for x in ("code", "codes", "problems", "blocked", "plan_fix")}
    assert payload["built"] == [] and len(payload["passed"]) == 20
    manifest = kit.read_json(paths.MANIFEST)["elements"]
    assert f"backgrounds/{AD}" not in manifest and not kit.path(f"elements/backgrounds/{AD}.png").exists()
    assert {key: e["pixel_sha256"] for key, e in manifest.items()} == {
        key: sha for key, sha in sprites_before.items() if key != f"backgrounds/{AD}"}
    run_ = kit.read_json(paths.STATE)["runs"]["export"]
    assert M.counted(run_) == 12 and M.budget(kit, run_) == M.budget(kit, before)
    assert sorted(run_["image_gen"]["requests"]) == sorted(before["image_gen"]["requests"])
    assert M.open_requests(kit.read_json(paths.PLAN), run_["units"]) == []
    for name in store.FLOW_GATES:
        r = run_gate(name, {"kind": "kit", "path": kit.root})
        assert r.ok, (name, r.codes, r.details)

    # the 9-slice answers the user already gave stand: the run goes on to assemble, where the layout
    # lists the slot and holds no item for it (measured on a small kit in test_placeholder.py; on this
    # fixture `export assemble` blocks other components with or without the slot: masters scaled down)
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "assemble"), action
    from gui.layout import model as LM

    layout = LM.build(kit.read_json(paths.PLAN), "pause__v1", kit.read_json(paths.MANIFEST), {"kind": "flat"}, "r")
    assert layout["placeholders"] == [{"name": "placeholder_1", "kind": "ad", "box": [float(v) for v in AD_BOX],
                                       "note": "MREC 300 x 250 dp"}]
    assert AD not in {i["component"] for i in layout["items"]}
    assert not [t for t in layout["texts"] if t["text"] in ("MREC AD", "300 x 250 dp")]


# ------------------------------- M8: the assembled screen no longer blocks clean generated sprites (05/12)

def test_assemble_shows_the_clean_generated_components_to_the_user_and_spends_nothing(kit, tmp_path):
    """Where the real run stopped the second time: `export assemble` blocked ten clean generated
    components for differing from the demo (ASSEMBLE_BLOCKED, back to K8 with the budget used up). The
    user looked at the two screens side by side and decided "đủ giống, đưa tôi xem" (M8). From the
    state after the plan and the 9-slices are approved: nothing is blocked for its drawing, no image is
    asked for, the budget does not move, and the sprite review page shows each such component with the
    demo crop, the assembled crop and the reason in plain words."""
    k = K(kit)
    _to_nineslice_review(kit)
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "assemble"), action
    before = kit.read_json(paths.STATE)["runs"]["export"]
    payload, code = run(*_argv(action["run"]), *k)
    assert code == 0, {x: payload.get(x) for x in ("code", "codes", "blocked", "problems")}      # not ASSEMBLE_BLOCKED
    row = payload["layouts"]["pause__v1"]
    assert row["blocked"] == [] and payload["not_delivered"] == []
    # the components the real run blocked for their drawing or their place are shown, each with its reason
    shown = row["shown"]
    assert {"art_brush", "art_cloth", "art_sponge", "art_spray", "btn_close", "btn_resume", "divider", "panel_title",
            "toggle_track"} <= set(shown) <= set(row["needs_review"])
    assert all(lines and all(": " in x and ("vẽ lại khác nét" in x or "lệch vị trí" in x) for x in lines)
               for lines in shown.values())
    assert "lệch vị trí khoảng" in shown["art_cloth"][0] and "độ giống" in shown["art_cloth"][0]
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    assert not [c for c, v in report["components"].items() if v["verdict"] == "block"]
    codes = {g["gate"]: g["codes"] for g in report["layouts"]["pause__v1"]["gates"]}
    assert codes["composite.region_fidelity"] == [] and codes["composite.popup_backdrop"] == []
    # N3 with N8: the two blue knobs are two components on one master; no COMPONENT_SIZE_MISMATCH
    assert all(g["ok"] for g in report["layouts"]["pause__v1"]["gates"])
    layout = kit.read_json(f"{paths.MOCKUPS_DIR}/pause__v1.json")
    knobs = {i["name"]: (i["element"], i["w"]) for i in layout["items"] if "thumb" in i["name"]}
    assert knobs == {"slider_thumb#1": ("bars/toggle_thumb", 108.0), "slider_thumb#2": ("bars/toggle_thumb", 108.0),
                     "toggle_thumb": ("bars/toggle_thumb", 120.0)}
    # nothing was spent: the budget, the image book, the attempts of every unit are what they were
    after = kit.read_json(paths.STATE)["runs"]["export"]
    assert M.budget(kit, after) == M.budget(kit, before) and M.counted(after) == 12
    assert sorted(after["image_gen"]["requests"]) == sorted(before["image_gen"]["requests"])
    assert M.open_requests(kit.read_json(paths.PLAN), after["units"]) == []
    assert {c: (u["status"], len(u["attempts"])) for c, u in after["units"].items()} == {
        c: (u["status"], len(u["attempts"])) for c, u in before["units"].items()}

    # the run goes on to the user's sprite review; the page shows every such component side by side with the demo
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "sprite_review"), action
    assert set(shown) <= set(action["needs_review"]["pause__v1"]) and "ask wait" in action["then"]
    spec, _ = review_in_process(kit, "sprite_review")
    pages = {i["title"]: i for i in spec["items"]}
    for cid, lines in shown.items():
        item = next(v for t, v in pages.items() if t.startswith(f"ĐƯA BẠN XEM · {cid}"))
        assert [im["label"] for im in item["images"]] == [f"Demo đã duyệt — vùng {cid}", f"Ghép từ sprite gen lại — vùng {cid}"]
        assert lines[0] in item["verdict"] and item["group"] == "shown"
    assert "cắt sạch" in spec["groups"]["shown"]["title"] and "Bạn quyết" in spec["groups"]["shown"]["text"]
    music = next(v for t, v in pages.items() if t.split(" · ")[0] == "icon_music")
    assert music.get("group") == "look"
    after = kit.read_json(paths.STATE)["runs"]["export"]
    assert M.counted(after) == 12 and M.open_requests(kit.read_json(paths.PLAN), after["units"]) == []
    for name in store.FLOW_GATES:
        r = run_gate(name, {"kind": "kit", "path": kit.root})
        assert r.ok, (name, r.codes, r.details)
