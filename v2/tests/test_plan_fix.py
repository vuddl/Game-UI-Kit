"""A clean sprite that the PLAN does not describe is repaired in the plan, not generated again
(AS94 Pause trial, 05/12: five components were sent back to `generate` twice for a box of the plan
and the run asked the user for five more images).

- triage: which sprite codes a plan can cause, and when the image is to blame after all;
- the flow: `fix` on the plan with a proposal computed from the sprite, no request, no attempt, no
  image counted; after the plan is handed in and approved again, the image already there is used;
- `export regen`: the model's way back to `generate` when the image really is wrong;
- the K8 gate with the two new fields (`plan_codes`, `use`).
The real data of the trial is replayed in test_as94_trial_replay.py.
"""

from __future__ import annotations

import copy
import json

from _export_helpers import review_in_process, run, write_draft
from _sprite_helpers import K, gen_image, next_, start, tiny_plan, tiny_png

from gui import gates
from gui.export import masters as M
from gui.export import triage as T
from gui.ask import approvals as AP
from gui.kit import paths
from gui.policy import policy as P
from gui.runner import retry
from gui.runner.run_gate import run_gate
from gui.state import store


def _comp(boxes, axes=""):
    return {"role": "panel" if axes else "art", "stretchable": {"axes": axes, "reason": ""},
            "placements": [{"layout": "a__v1", "box": b} for b in boxes]}


# ---------------------------------------------------------------------- triage

def test_triage_tells_a_plan_problem_from_a_bad_image():
    spray = _comp([[296, 831, 196, 240]])
    clean = {"mode": "fixed", "master_size": [462, 605], "upscale_needed": False}
    p = T.plan_problem("art_spray", spray, "", ["ASPECT_MISMATCH", "UPSCALED_IN_PLACEMENT"], clean)
    assert p["codes"] == [T.BOX_CODE] and p["gate_codes"] == ["ASPECT_MISMATCH", "UPSCALED_IN_PLACEMENT"]
    # fit: the side that touches the box stays (240 high), same centre; cover: the box inside the whole object
    assert p["suggest"]["fit"]["boxes"][0]["box"] == [302, 831, 183, 240] and p["suggest"]["fit"]["export_size"] == [184, 240]
    assert p["suggest"]["cover"]["size"] == [196, 257] and p["suggest"]["cover"]["export_size"] == [196, 260]
    assert "regen" in p["fix"] and "z" in p["fix"] and "drafts/plan.json" in p["fix"]
    # the image is to blame: another defect next to it, a master smaller than its placement, an unknown code
    assert T.plan_problem("a", spray, "", ["ASPECT_MISMATCH", "OPAQUE_BACKGROUND"], clean) is None
    assert T.plan_problem("a", spray, "", ["UPSCALED_IN_PLACEMENT"], {**clean, "upscale_needed": True}) is None
    assert T.plan_problem("a", spray, "", ["UPSCALED_IN_PLACEMENT"], {**clean, "master_size": [150, 196]}) is None
    assert T.plan_problem("a", spray, "", ["CUT_EDGE"], clean) is None and T.plan_problem("a", spray, "", [], clean) is None
    assert T.plan_problem("a", spray, "", ["COMPOSITE_SPRITE", "LETTERING_WITHOUT_LABEL", "ASPECT_MISMATCH"], clean) is None

    # the slider thumb of the trial: a perfect circle in a 112x108 box; the numbers the user decides on
    thumb = T.plan_problem("slider_thumb", _comp([[662, 1193, 112, 108], [662, 1309, 112, 108]]), "",
                           ["UPSCALED_IN_PLACEMENT"], {"mode": "fixed", "master_size": [485, 484], "upscale_needed": False})
    assert [b["box"] for b in thumb["suggest"]["fit"]["boxes"]] == [[664, 1193, 108, 108], [664, 1309, 108, 108]]
    m = thumb["measured"]
    assert m["short"] == {"x": 0.9643} and m["needed_snap"] == 0.0358 and m["needed_tolerance"] == 0.0371
    pol = P.load()
    assert m["policy"] == {"aspect_snap_ratio": pol.runner("normalize.aspect_snap_ratio"),
                           "placement_tolerance": pol.value("sprite.optimal_size", "placement_tolerance"),
                           "placement_pad_px": pol.value("sprite.optimal_size", "placement_pad_px")}
    assert T.fixed_fit([485, 484], [108, 108])["blocks"] is False            # the proposed box passes

    # stretch: one placement, both axes not compact -> a fixed sprite, with its box when the proportions differ
    popup = _comp([[84, 1036, 912, 836]], "xy")
    nine = {"mode": "nine", "axes": "xy", "master_size": [1240, 1090], "upscale_needed": False}
    p = T.plan_problem("panel_popup", popup, "xy", ["NOT_COMPACT_STRETCH"], nine, {"uniform_run_x": 47, "uniform_run_y": 76})
    assert p["codes"] == [T.STRETCH_CODE] and p["suggest"]["axes"] == "" and sorted(p["not_compact"]) == ["x", "y"]
    assert p["suggest"]["fit"]["boxes"][0]["box"] == [84, 1053, 912, 802] and "cố định" in p["fix"]
    # only one axis is not compact: that axis is dropped, the other one still stretches
    p = T.plan_problem("panel_popup", popup, "xy", ["NOT_COMPACT_STRETCH"], nine, {"uniform_run_x": 47, "uniform_run_y": 8})
    assert p["suggest"]["axes"] == "y" and "fit" not in p["suggest"]
    # placements of two widths MUST stretch on x: no axis to drop, the component is split (or regen)
    wide = _comp([[0, 0, 400, 80], [0, 100, 200, 80]], "x")
    p = T.plan_problem("btn", wide, "x", ["NINESLICE_NO_UNIFORM_BAND"],
                       {"error": "NINESLICE_NO_UNIFORM_BAND", "axis": "x", "scaled": [400, 80], "must_stretch": "x"})
    assert p["codes"] == [T.STRETCH_CODE] and p["suggest"]["axes"] is None and p["must_stretch"] == "x" and "tách" in p["fix"]
    assert T.plan_problem("btn", wide, "", ["NOT_COMPACT_STRETCH"], nine) is None      # no stretch in force: not a plan matter
    assert T.max_rounds() == pol.runner("plan_fix.max_rounds") and pol.data["runner"]["plan_fix.max_rounds"]["status"] == "unconfirmed"


def test_rounds_of_plan_fix_are_limited_and_cost_no_attempt():
    unit = retry.new_unit()
    retry.start(unit, "gen_sheet", request="s1_1__a1", image="x")
    problem = {"codes": [T.BOX_CODE], "gate_codes": ["UPSCALED_IN_PLACEMENT"], "component": "a"}
    assert M.wait_for_plan(unit, problem, "sha1", 3) == "plan_fix" and unit["plan_fix"]["rounds"] == 1
    assert M.wait_for_plan(unit, problem, "sha1", 3) == "plan_fix" and unit["plan_fix"]["rounds"] == 1   # same plan: same round
    assert M.wait_for_plan(unit, problem, "sha2", 3) == "plan_fix" and M.wait_for_plan(unit, problem, "sha3", 3) == "plan_fix"
    assert unit["status"] == "cut" and len(unit["attempts"]) == 1 and unit["attempts"][0]["codes"] == []
    assert unit["attempts"][0]["plan_codes"] == ["UPSCALED_IN_PLACEMENT"] and unit["plan_fix"]["rounds"] == 3
    assert M.wait_for_plan(unit, problem, "sha4", 3) == "stopped"
    assert unit["status"] == "stopped" and unit["stopped_because"] == [T.STOP_CODE, "UPSCALED_IN_PLACEMENT"]
    assert "plan_fix" not in unit and len(unit["attempts"]) == 1


def test_retry_gate_reads_plan_codes_and_the_attempt_in_use(tmp_path):
    def check(units):
        kit = tmp_path / f"k{len(list(tmp_path.iterdir()))}"
        (kit / ".gui").mkdir(parents=True)
        (kit / ".gui" / "state.json").write_text(json.dumps({"runs": {"export": {"units": units}}}), encoding="utf-8")
        return gates.get("flow.retry_budget")({"kind": "kit", "path": kit}, {})

    def u(status, *attempts, **more):
        return {"status": status, **more, "attempts": [{"n": n + 1, "method": m, "codes": c, **x}
                                                       for n, (m, c, x) in enumerate(attempts)]}

    plan = {"plan_codes": ["ASPECT_MISMATCH"]}
    # a sprite the plan blocked, then passed after the plan was corrected: no code of the image is left
    assert check({"a": u("passed", ("gen_sheet", [], plan))}).ok
    # an older run retried for a plan reason; its first image is used again (`use`): that attempt has no image code
    back = u("passed", ("gen_sheet", [], plan), ("gen_sheet", ["COMPOSITE_SPRITE"], {}), use=1)
    assert check({"a": back}).ok
    assert check({"a": {**back, "use": 2}}).codes == ["UNIT_PASSED_WITH_CODES"]      # the blocked attempt cannot pass
    assert check({"a": {k: v for k, v in back.items() if k != "use"}}).codes == ["UNIT_PASSED_WITH_CODES"]
    assert check({"a": {**back, "use": 3}}).codes == ["RETRY_RECORD_INVALID"]
    assert check({"a": {**back, "use": True}}).codes == ["RETRY_RECORD_INVALID"]
    # the old rules stand: a retry needs a reason (an image code or a plan code), three attempts end the unit
    assert check({"a": u("cut", ("gen_sheet", [], {}), ("gen_sheet", [], {}))}).codes == ["RETRY_WITHOUT_FAILURE"]
    three = u("retry", ("gen_sheet", ["X"], {}), ("gen_sheet", ["X"], {}), ("gen_single", ["X"], {}))
    assert check({"a": three}).codes == ["RETRY_NOT_STOPPED"]
    assert check({"a": u("cut", ("gen_sheet", [], {"plan_codes": "X"}))}).codes == ["RETRY_RECORD_INVALID"]


# ------------------------------------------------------------------------ flow

def _to_plan_fix(kit, tmp_path):
    """One screen, two icons. The plan gives icon_close a 48x40 box; the demo and the generated image
    show a square icon. -> (the fix action, the draft, the layout)."""
    k = K(kit)
    holder = {}

    def plan_for(layouts):
        plan = tiny_plan({layouts[0]: ["icon_coin", "icon_close"]})
        c = plan["components"]["icon_close"]
        c["placements"][0]["box"] = [96, 80, 48, 40]
        c["export_size"] = [48, 40]
        holder.update(plan=plan, layout=layouts[0])
        return plan

    action = start(kit, {"Alpha.png": tiny_png(("icon_coin", "icon_close"))}, plan_for)
    assert action["action"] == "generate" and action["expect"]["names"] == ["icon_coin", "icon_close"]
    request = json.loads(open(action["request_file"], encoding="utf-8").read())
    drawn = copy.deepcopy(request)                          # image_gen draws the icon as it is on the demo: square, large
    drawn["expect"]["cells"]["icon_coin"]["min_size"] = [80, 80]
    drawn["expect"]["cells"]["icon_close"]["min_size"] = [120, 120]
    out = tmp_path / "sheet.png"
    out.write_bytes(gen_image(drawn))
    payload, code = run("export", "add-image", "--request", action["request"], "--file", out,
                        "--names", "icon_coin,icon_close", *k)
    assert code == 0, payload
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites")
    payload, code = run("export", "sprites", *k)
    assert code == 2 and payload["code"] == "SPRITES_PLAN_FIX" and payload["codes"] == [T.BOX_CODE], payload
    assert payload["passed"] == ["icon_coin"] and payload["blocked"] == {}
    assert payload["plan_fix"]["icon_close"]["gate_codes"] == ["UPSCALED_IN_PLACEMENT"]
    action, code = next_(kit)
    assert (code, action["action"], action["stage"], action["codes"]) == (2, "fix", "plan", [T.BOX_CODE]), action
    return action, holder["plan"], holder["layout"]


def _state(kit) -> dict:
    return store.load(kit)["runs"]["export"]


def test_a_clean_sprite_in_a_wrong_box_is_a_plan_fix_and_its_image_is_kept(kit, tmp_path):
    k = K(kit)
    action, draft, layout = _to_plan_fix(kit, tmp_path)
    run_ = _state(kit)
    # nothing was spent: one image, one attempt, no request open, the master is still there
    unit = run_["units"]["icon_close"]
    assert unit["status"] == "cut" and len(unit["attempts"]) == 1 and unit["attempts"][0]["codes"] == []
    assert unit["attempts"][0]["plan_codes"] == ["UPSCALED_IN_PLACEMENT"] and unit["plan_fix"]["rounds"] == 1
    assert list(run_["image_gen"]["requests"]) == ["s1_1__a1"] and M.counted(run_) == 1
    assert M.open_requests(kit.read_json(paths.PLAN), run_["units"]) == []
    master = kit.read_json(paths.MASTERS)["components"]["icon_close"]
    assert kit.sha(master["path"]) == master["sha256"]
    assert not kit.path("elements/icons/icon_close.png").exists()             # a blocked sprite is not kept
    assert run_gate("flow.retry_budget", {"kind": "kit", "path": kit.root}).ok
    # the action: the plan draft, a proposal from the sprite itself, a command that runs
    assert action["write"] == paths.PLAN_DRAFT and action["then"].endswith(f'--kit "{kit.root.as_posix()}"')
    assert "export plan --from drafts/plan.json" in action["then"] and "export regen --component" in action["regen"]
    assert action["read"][0] == "references/sprite.md#sua-plan-khi-sprite-sach" and action["budget"]["used"] == 1
    problem = action["problems"][0]
    assert problem["component"] == "icon_close" and problem["sprite"]["master_size"] == [120, 120]
    # revision (user 05/12, real run: "same centre" put a popup 17 px off): the proposal also says how the
    # box was anchored, measured on the demo. Here the centre matches best, so the box is the same as before
    fit = problem["suggest"]["fit"]["boxes"][0]
    assert {k: fit[k] for k in ("placement", "layout", "box_now", "box")} == {
        "placement": 0, "layout": layout, "box_now": [96, 80, 48, 40], "box": [100, 80, 40, 40]}
    assert fit["anchor"] == "center" and set(fit["anchor_scores"]) == {"left", "center", "right"}
    assert fit["off_px"] == {"left": 4, "top": 0, "right": -4, "bottom": 0}
    assert next_(kit)[0]["action"] == "fix" and M.counted(_state(kit)) == 1    # asked again: the same, nothing spent
    payload, code = run("export", "add-image", "--request", "s1_1__a2__icon_close", "--file", tmp_path / "sheet.png", *k)
    assert code != 0 and payload["code"] in ("REQUEST_NOT_OPEN", "STAGE_NOT_CURRENT")       # no new image is wanted

    # the model corrects the box as proposed and hands the plan in. Luồng (09/12, approved by the user): only the
    # box and the size changed, no image is needed, so the approval the user signed carries over: no page, one
    # line for the user; the evidence is derived from the files, nothing new is written in the ledger
    fit = problem["suggest"]["fit"]
    draft["components"]["icon_close"]["placements"][0]["box"] = fit["boxes"][0]["box"]
    draft["components"]["icon_close"]["export_size"] = fit["export_size"]
    lines = len(AP.verify_ledger(kit.root)["records"])
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    before = kit.sha("elements/icons/icon_coin.png")
    action, code = next_(kit)
    # masters has nothing to ask for; the sprite is cut again from the SAME master, the other one is not touched
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    assert action["auto_passed"][0].startswith("Kế hoạch sửa giữa chừng: 1 component") and action["stages"]["plan_review"] == "passed"
    assert len(AP.verify_ledger(kit.root)["records"]) == lines
    doc = kit.read_json(paths.PLAN_REVIEW)
    assert doc["auto"]["changed"] == {"icon_close": ["export_size", "max_placement", "placements"]} and doc["auto"]["images_needed"] == 0
    assert M.plan_budget(kit, _state(kit))["plan"] == doc["image_gen_max"] > 0      # the signed budget holds
    payload, code = run("export", "sprites", *k)
    assert code == 0 and payload["built"] == ["icon_close"] and payload["passed"] == ["icon_close", "icon_coin"], payload
    assert kit.sha("elements/icons/icon_coin.png") == before
    entry = kit.read_json(paths.MANIFEST)["elements"]["icons/icon_close"]
    assert entry["master_sha256"] == master["sha256"] and (entry["width"], entry["height"]) == (40, 40)
    assert entry["source"]["request"] == "s1_1__a1" and entry["placement"] == {"min": [40, 40], "max": [40, 40]}

    seen = []
    for _ in range(12):
        action, code = next_(kit)
        seen.append(action["action"])
        if action["action"] == "run":
            payload, code = run(*action["run"].split('gui.py" ', 1)[1].split(" --kit")[0].split(), *k)
            assert code == 0, payload
        elif action["action"] == "ask_review":
            review_in_process(kit, action["stage"])
        elif action["action"] == "done":
            break
        else:
            raise AssertionError(action)
    assert seen[-1] == "done" and "generate" not in seen
    run_ = _state(kit)
    unit = run_["units"]["icon_close"]
    assert unit["status"] == "passed" and len(unit["attempts"]) == 1 and "plan_fix" not in unit
    assert M.counted(run_) == 1 and len(run_["image_gen"]["images"]) == 1
    rep = kit.read_json(paths.DELIVERY_REPORT, "gui.delivery_report/2")
    assert rep["image_gen_used"] == 1 and rep["not_delivered"] == []
    for name in store.FLOW_GATES:
        assert run_gate(name, {"kind": "kit", "path": kit.root}).ok, name
    assert run("export", "done", *k)[1] == 0


def test_regen_is_the_way_back_to_generate_when_the_image_is_wrong(kit, tmp_path):
    k = K(kit)
    action, draft, layout = _to_plan_fix(kit, tmp_path)
    payload, code = run("export", "regen", "--component", "icon_coin", "--note", "x", *k)
    assert code != 0 and payload["code"] == "COMPONENT_UNKNOWN" and payload["components"] == ["icon_close"]
    payload, code = run("export", "regen", "--component", "icon_close", "--note", " ", *k)
    assert code != 0 and payload["code"] == "EVIDENCE_MISSING"
    payload, code = run("export", "regen", "--component", "icon_close", "--note", "the icon is wider on the demo", *k)
    assert code == 0 and payload["status"] == {"icon_close": "retry"} and payload["attempts_left"] == {"icon_close": 2}
    unit = _state(kit)["units"]["icon_close"]
    assert "plan_fix" not in unit and unit["attempts"][0]["stage"] == "regen"
    assert unit["attempts"][0]["codes"] == ["UPSCALED_IN_PLACEMENT"] and unit["attempts"][0]["triage"] == "image"
    action, code = next_(kit)                               # K8 and the image budget as for any failed image
    assert (code, action["action"], action["request"], action["attempt"]) == (4, "generate", "s1_1__a2__icon_close", 2)
    assert "Why it is drawn again: the icon is wider on the demo" in action["prompt"] and action["budget"]["used"] == 2
    assert M.recover(kit) == []                             # an attempt the model sent back is never taken again
    assert run_gate("flow.retry_budget", {"kind": "kit", "path": kit.root}).ok


def test_a_plan_handed_in_again_keeps_images_unless_the_kind_of_master_changes(kit, tmp_path):
    k = K(kit)
    action, draft, layout = _to_plan_fix(kit, tmp_path)
    fit = action["problems"][0]["suggest"]["fit"]
    draft["components"]["icon_close"]["placements"][0]["box"] = fit["boxes"][0]["box"]
    draft["components"]["icon_close"]["export_size"] = fit["export_size"]
    draft["components"]["icon_coin"]["master"] = {"kind": "crop_clean", "layout": layout}    # a new decision of the plan
    draft["sheets"]["s1"]["components"] = ["icon_close"]
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "plan_review")
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    units = _state(kit)["units"]
    assert [a["method"] for a in units["icon_coin"]["attempts"]] == ["crop_clean"]     # started again, by the script
    assert [a["method"] for a in units["icon_close"]["attempts"]] == ["gen_sheet"]      # keeps its image
    assert M.counted(_state(kit)) == 1 and kit.read_json(paths.MASTERS)["components"]["icon_coin"]["method"] == "crop_clean"


def test_what_the_sprite_set_needs_of_the_plan_comes_in_the_same_fix(kit, tmp_path, monkeypatch):
    """A clean sprite that only the plan blocks is part of the sprite set: its near duplicate is found
    in the same run, and one `fix` on the plan carries both (one approval of the user, not two)."""
    from gui.export import sprites as SP

    k = K(kit)
    _to_plan_fix(kit, tmp_path)
    sets = []
    real = SP._set_gates

    def spy(kit_, files, sources):
        sets.append(sorted(files))
        results, per_comp, plan_level = real(kit_, files, sources)
        return results, per_comp, plan_level + [{"gate": "sprite.near_duplicate_masters", "codes": ["NEAR_DUPLICATE_NO_MASTER"],
                                                 "near_pairs": [["icon_close", "icon_coin", 3]], "fix": "gộp"}]

    monkeypatch.setattr(SP, "_set_gates", spy)
    payload, code = run("export", "sprites", *k)
    assert sets == [["icon_close", "icon_coin"]]             # the sprite the plan blocks is looked at with the others
    assert code == 2 and payload["code"] == "SPRITES_PLAN_FIX"
    assert payload["codes"] == ["NEAR_DUPLICATE_NO_MASTER", T.BOX_CODE]
    action, code = next_(kit)
    assert (action["action"], action["stage"], action["codes"]) == ("fix", "plan", ["NEAR_DUPLICATE_NO_MASTER", T.BOX_CODE])
    assert [p.get("component") or p["gate"] for p in action["problems"]] == ["icon_close", "sprite.near_duplicate_masters"]
    assert "cùng lần sửa" in action["message"] and M.counted(_state(kit)) == 1


def test_a_colour_variant_is_its_base_master_recoloured_and_costs_no_image(kit, tmp_path):
    """User 08/12: components with one structure that differ only in colour are a family. A `variant` gets
    the base master recoloured by the script: no request, no image counted; the sprite review says so."""
    import numpy as np
    from PIL import Image

    k = K(kit)
    action, draft, layout = _to_plan_fix(kit, tmp_path)
    fit = action["problems"][0]["suggest"]["fit"]
    draft["components"]["icon_close"]["placements"][0]["box"] = fit["boxes"][0]["box"]
    draft["components"]["icon_close"]["export_size"] = fit["export_size"]
    bad = copy.deepcopy(draft)
    bad["components"]["icon_coin"]["master"] = {"kind": "variant", "of": "icon_close", "colors": [["red", "#00ff00"]]}
    bad["sheets"]["s1"]["components"] = ["icon_close"]
    payload, code = run("export", "plan", "--from", write_draft(kit, bad, "drafts/bad.json"), *k)
    assert code != 0 and "MASTER_INVALID" in json.dumps(payload, ensure_ascii=False)
    base = Image.open(kit.path(kit.read_json(paths.MASTERS)["components"]["icon_close"]["path"])).convert("RGBA")
    h, s_, v = np.asarray(base.convert("HSV")).reshape(-1, 3).astype(float).T
    a = np.asarray(base)[..., 3].reshape(-1)
    hue = np.median(h[(a > 128) & (s_ > 60)]) * 360 / 255           # the base's main colour, to swap
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(hue / 360, 0.9, 0.9)
    src = "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    draft["components"]["icon_coin"]["master"] = {"kind": "variant", "of": "icon_close", "colors": [[src, "#2080ff"]]}
    draft["sheets"]["s1"]["components"] = ["icon_close"]
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    assert next_(kit)[0]["action"] == "ask_review"              # a family declared: never carried, the user sees it
    spec, _ = review_in_process(kit, "plan_review")
    screen = spec["items"][1]
    assert "Họ màu mới: icon_close → icon_coin" in screen["text"]
    assert [i["label"] for i in screen["images"] if i["label"].startswith("Họ ")] == [
        "Họ icon_close: hình gốc (gen)", "Họ icon_close: icon_coin (đổi màu, không gen)"]
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    units = _state(kit)["units"]
    assert [a["method"] for a in units["icon_coin"]["attempts"]] == ["variant"]
    assert M.counted(_state(kit)) == 1                                # no image for the variant
    rec = kit.read_json(paths.MASTERS)["components"]["icon_coin"]
    assert rec["method"] == "variant"
    got = np.asarray(Image.open(kit.path(rec["path"])).convert("RGBA"))
    assert got.shape == np.asarray(base).shape and (got[..., 3] == np.asarray(base)[..., 3]).all()   # same drawing
    assert not np.array_equal(got[..., :3], np.asarray(base)[..., :3])                              # other colours


def test_one_shape_in_other_colours_must_be_a_declared_variant():
    """User 08/12: the yellow claim button and the green purchase button are one family. Planned as two drawings
    they are VARIANT_NOT_DECLARED; declared as a variant, or of another shape or size, they are not."""
    from PIL import Image, ImageDraw

    from gui.gates import data_export as DX

    img = Image.new("RGB", (400, 120), (240, 140, 20))
    d = ImageDraw.Draw(img)
    for x0, face, dark in ((10, (253, 202, 1), (224, 98, 10)), (140, (46, 186, 28), (3, 102, 1))):
        d.rectangle([x0, 20, x0 + 110, 80], fill=(30, 6, 4))
        d.rectangle([x0 + 4, 24, x0 + 106, 76], fill=face)
        d.rectangle([x0 + 4, 66, x0 + 106, 76], fill=dark)
        d.rectangle([x0 + 4, 24, x0 + 106, 30], fill=(255, 255, 200))
    d.ellipse([280, 20, 340, 80], fill=(220, 30, 40))                        # another shape
    short = (355, 20, 395, 80)                                                # the claim button shortened (9-slice)
    d.rectangle(short, fill=(30, 6, 4))
    d.rectangle([short[0] + 4, 24, short[2] - 4, 76], fill=(230, 40, 50))
    d.rectangle([short[0] + 4, 66, short[2] - 4, 76], fill=(140, 10, 20))
    d.rectangle([short[0] + 4, 24, short[2] - 4, 30], fill=(255, 200, 200))
    btn = lambda: {"role": "button", "parts": ["frame", "surface"], "master": {"kind": "generate"}}
    comps = {"button_claim": {**btn(), "placements": [{}, {}]}, "button_buy": btn(), "button_round": btn(),
             "button_close": btn()}
    crops = {"button_claim": ("L", [10, 20, 111, 61]), "button_buy": ("L", [140, 20, 111, 61]),
             "button_round": ("L", [280, 20, 61, 61]), "button_close": ("L", [355, 20, 41, 61])}

    class Collect:
        def __init__(self):
            self.found = []

        def add(self, code, msg, **kw):
            self.found.append((code, kw))
    P = Collect()
    DX._variants_not_declared(P, comps, crops, {"L": img}, {})
    got = {k["suggest"]["variant"]: k["suggest"] for c, k in P.found}
    assert sorted(got) == ["button_buy", "button_close"]                     # one family, one base; the round one is not in it
    assert got["button_buy"]["base"] == got["button_close"]["base"] == "button_claim"
    assert got["button_close"]["stretch"] == "x" and got["button_buy"]["stretch"] == ""
    comps["button_buy"]["master"] = {"kind": "variant", "of": "button_claim", "colors": [["#fdca01", "#2eba1c"]]}
    comps["button_close"]["master"] = {"kind": "variant", "of": "button_claim", "colors": [["#fdca01", "#e62832"]]}
    P = Collect()
    DX._variants_not_declared(P, comps, crops, {"L": img}, {})
    assert P.found == []


def test_a_plan_reopened_for_review_with_an_undeclared_family_goes_back_to_the_plan(monkeypatch):
    """Real Shop run 08/12: the plan approval was lost and the old plan (claim/close as their own drawings) was
    shown for review again. A family not declared sends it to the plan first; the page is not opened."""
    from gui.export import flow as F, psd_stages as PSDS, reviews as RV

    monkeypatch.setattr(RV, "decision", lambda kit, run: {"status": "pending"})
    fix = ({"action": "fix", "stage": "plan", "codes": ["VARIANT_NOT_DECLARED"]}, 2)
    monkeypatch.setattr(PSDS, "family_fix", lambda kit, cmd: fix)
    assert F._plan_review(object(), {"run_id": "r"}) is fix


def test_a_recolour_follows_each_band_of_the_base():
    """User 09/12: the green purchase button made yellow came out lemon with an olive lower band. Each colour
    band of the base (face, dark lower band) takes its own pair; black outline and white shine stay."""
    import numpy as np

    from gui.sprite import recolor as RC

    face, low, out, shine = (53, 168, 19), (0, 92, 25), (10, 10, 10), (250, 250, 250)
    img = np.zeros((4, 4, 4), np.uint8)
    img[..., 3] = 255
    for row, c in enumerate((face, low, out, shine)):
        img[row, :, :3] = c
    pairs = [["#35A813", "#FECB01"], ["#005C19", "#F97003"]]
    got = RC.recolor(img, pairs)[:, 0, :3].astype(int)
    assert np.abs(got[0] - (254, 203, 1)).max() <= 6                  # the face: the face pair's colour
    assert np.abs(got[1] - (249, 112, 3)).max() <= 6                  # the lower band: orange, not olive
    assert (got[2] == out).all() and (got[3] == shine).all()


def test_a_variant_has_one_attempt_and_never_falls_back_to_an_image():
    """User 09/12: the same recolour gives the same pixels; a failed variant is shown or stopped, never redrawn
    (the Shop run spent 6 images on two variants through the gen_single fallback)."""
    from gui.runner import retry

    unit = {"attempts": [{"method": "variant", "codes": ["REGION_MISALIGNED"]}]}
    assert retry.next_attempt({"attempts": []}, "variant")["method"] == "variant"
    assert retry.next_attempt(unit, "variant") is None
    assert retry.next_attempt({"attempts": [{"method": "gen_sheet"}]}, "gen_sheet")["method"] == "gen_sheet"


def test_a_clean_recolour_that_differs_from_its_demo_is_shown_not_blocked():
    """User 09/12: composite M8 treats a variant like a drawing made again (shown with its demo)."""
    from gui.policy.policy import load

    kinds = load().value("composite.region_fidelity", "shown_master_kinds")
    assert "variant" in kinds and "generate" in kinds


def test_a_recipe_colour_takes_its_band_hue_and_black_stays_black():
    """User 09/12 (Shop PSD): the claim button's bottom band #075600 came out red-orange and its dark outline
    brown; a recipe colour takes the band's hue exactly and near-black is left as it is."""
    import colorsys

    from gui.sprite import recolor as RC

    pairs = [["#35A813", "#FECB01"], ["#91F160", "#FDF173"], ["#005C19", "#F97003"]]
    out = RC.recolor_hex("#075600", pairs)
    h = colorsys.rgb_to_hsv(*(int(out[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0] * 360
    th = colorsys.rgb_to_hsv(0xF9 / 255, 0x70 / 255, 0x03 / 255)[0] * 360
    assert abs(h - th) < 2
    assert RC.recolor_hex("#071b00", pairs) == "#071b00"
