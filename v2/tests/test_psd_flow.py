"""Slice P5 (PSD plan 06/12): the screen PSD inside `$export2`, from the form to the delivery."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from _export_helpers import review_in_process, run
from _sprite_helpers import K, hand_in, next_, start, tiny_plan, tiny_png

PS_2027 = "C:/Program Files/Adobe/Adobe Photoshop 2027/Photoshop.exe"


def run_action(kit, action):
    assert action["action"] == "run", action
    return run(*action["run"].split('gui.py" ', 1)[1].split(" --kit")[0].split(), *K(kit))


def to_psd_build(kit, tmp_path, photoshop: str) -> str:
    """Form with "PSD màn hình" -> sprites -> assemble -> the user approves the sprites."""
    action = start(kit, {"Delta.png": tiny_png(("btn_green", "icon_coin"))},
                   lambda names: tiny_plan({names[0]: ["btn_green", "icon_coin"]}), reserve=1,
                   formats=("sprites_png", "screen_psd"),
                   extra={"photoshop": photoshop, "photoshop_script_consent": True, "psd_background": "image"})
    assert hand_in(kit, action, tmp_path)[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0                            # sprites
    assert run_action(kit, next_(kit)[0])[1] == 0                            # assemble
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review")
    return next(p.stem for p in kit.path("mockups").glob("*.json"))


@pytest.mark.skipif(not Path(PS_2027).is_file(), reason="the export form lists only Photoshop installs on this machine")
def test_the_psd_stages_follow_the_sprite_review_when_the_form_asks_for_a_screen_psd(kit, tmp_path, monkeypatch):
    from gui.psd import photoshop as PS
    from test_psd_build import FakePhotoshop

    layout = to_psd_build(kit, tmp_path, PS_2027)
    brief = kit.read_json("briefs/export.json")
    assert "screen_psd" in brief["formats"] and brief["photoshop"]["path"].lower().endswith("photoshop.exe")
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "psd_build"), action
    assert action["recipes_missing"] == ["btn_green"] and "psd recipe draft" in action["recipe_cmds"]["draft"]
    monkeypatch.setattr(PS, "run_photoshop", FakePhotoshop())                # no Photoshop in this test
    from gui.psd import build as B

    monkeypatch.setattr(B, "STATIC_GATES", ())       # the fake PSD is one flat image; gates: test_psd_build/qa
    payload, code = run_action(kit, action)
    assert code == 0 and payload["psds"] == [f"export/work/{layout}/psd/{layout}.psd"], payload
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "psd_qa") and "export psd-qa" in action["run"]


def test_without_screen_psd_the_psd_stages_are_skipped(kit, tmp_path):
    action = start(kit, {"Delta.png": tiny_png(("btn_green", "icon_coin"))},
                   lambda names: tiny_plan({names[0]: ["btn_green", "icon_coin"]}), reserve=1)
    assert hand_in(kit, action, tmp_path)[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0 and run_action(kit, next_(kit)[0])[1] == 0
    review_in_process(kit, "sprite_review")
    action = next_(kit)[0]
    assert (action["action"], action["stage"]) == ("run", "package"), action
    from gui.state import store

    stages = store.load(kit)["runs"]["export"]["stages"]
    assert all(stages[s]["status"] == "skipped" for s in ("psd_build", "psd_qa", "psd_review"))


@pytest.mark.photoshop
def test_a_real_export_delivers_a_screen_psd_built_and_qad_in_photoshop(kit, tmp_path, photoshop_exe, monkeypatch):
    from gui.psd import qa as Q

    layout = to_psd_build(kit, tmp_path, str(photoshop_exe).replace("\\", "/"))
    assert run_action(kit, next_(kit)[0])[1] == 0                            # psd-build
    real = Q.qa_layout

    def qa_with_one_to_look_at(*a, **kw):          # the tiny kit has nothing to look at: the PSD page is built anyway
        out = real(*a, **kw)
        out["needs_review"] = sorted(set(out.get("needs_review") or []) | {"icon_coin"})
        return out

    monkeypatch.setattr(Q, "qa_layout", qa_with_one_to_look_at)
    payload, code = run_action(kit, next_(kit)[0])                         # psd-qa
    assert code == 0 and payload["layouts"][layout]["target"]["path"].startswith("mockups/render/"), payload
    action = next_(kit)[0]
    assert (action["action"], action["stage"]) == ("ask_review", "psd_review"), action
    spec, _ = review_in_process(kit, "psd_review")
    titles = [it["title"] for it in spec["items"]]
    assert titles == [f"PSD màn {layout}", f"icon_coin trong PSD màn {layout}"], titles
    assert [im["label"] for im in spec["items"][0]["images"]] == ["Màn ghép đã duyệt", "PSD (Photoshop render)"]
    assert spec["items"][0]["files"][0]["name"] == f"{layout}.psd"           # the user opens the PSD itself
    assert "icon_coin" in spec["items"][0]["text"]                            # and reads its layer tree
    action = next_(kit)[0]
    assert (action["action"], action["stage"]) == ("run", "package"), action
    payload, code = run_action(kit, action)
    assert code == 0, payload
    assert kit.path(f"export/delivery/PSD/{layout}.psd").is_file()
    report = kit.read_json("export/delivery_report.json")
    assert any(f["path"].endswith(f"PSD/{layout}.psd") and f["kind"] == "psd" for f in report["files"])


def test_a_psd_qa_failure_without_a_blocked_component_says_why():
    """AS94 Shop 07/12: QA failed with `fidelity_measured: false` and no component blocked; the render
    differed from the composite saved in the PSD. The model was only told to fix recipes."""
    from gui.export import psd_stages as PST

    why = PST._why_not_measured({"measured": True, "target_approved": True, "stale": [],
                                 "render_not_of_psd": {"why": "render differs from the composite saved in the PSD",
                                                       "components_below": {"counter_currency#1": 0.9187}}})
    assert [w["code"] for w in why] == ["RENDER_NOT_OF_PSD"]
    assert why[0]["components"] == {"counter_currency#1": 0.9187} and "không sửa recipe" in why[0]["detail"]
    assert PST._why_not_measured({"measured": True, "target_approved": True, "stale": []}) == []
    assert [w["code"] for w in PST._why_not_measured({"measured": True, "target_approved": False,
                                                       "stale": ["render.png"]})] == ["PSD_EVIDENCE_STALE",
                                                                                     "PSD_TARGET_NOT_APPROVED"]
