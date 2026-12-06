"""Slice P3 (PSD plan 06/12): build the screen PSD in Photoshop; read the saved file back."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from _sprite_helpers import K, hand_in, next_, start, tiny_plan, tiny_png

from gui.psd import build as B
from gui.psd import photoshop as PS


def run_action(kit, action):
    from _export_helpers import run

    assert action["action"] == "run", action
    return run(*action["run"].split('gui.py" ', 1)[1].split(" --kit")[0].split(), *K(kit))


def assembled(kit, tmp_path) -> str:
    """A small kit taken through sprites and assemble: one screen with a button and an icon."""
    action = start(kit, {"Delta.png": tiny_png(("btn_green", "icon_coin"))},
                   lambda names: tiny_plan({names[0]: ["btn_green", "icon_coin"]}), reserve=1)
    assert hand_in(kit, action, tmp_path)[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0                            # sprites
    assert run_action(kit, next_(kit)[0])[1] == 0                            # assemble
    return next(p.stem for p in kit.path("mockups").glob("*.json"))


class FakePhotoshop:
    """Stands in for photoshop.run_photoshop: answers the font list, then 'saves' the PSD the plan names."""

    def __init__(self, fonts=("ArialMT",), fail=False):
        self.fonts, self.fail, self.calls = list(fonts), fail, []

    def __call__(self, jsx, timeout, selected, consent):
        self.calls.append(Path(jsx).name)
        if Path(jsx) == B.FONTS_JSX:
            return {"ok": True, "fonts": self.fonts}
        if self.fail:
            return {"ok": False, "error": "Error: FONT_NOT_INSTALLED X line 1"}
        plan = json.loads(Path(jsx).read_text(encoding="utf-8").split("var PLAN = ", 1)[1].split(";\n", 1)[0])
        from psd_tools import PSDImage

        PSDImage.frompil(Image.new("RGBA", tuple(plan["size"]), (20, 30, 40, 255))).save(plan["psd"])
        Image.new("RGB", tuple(plan["size"])).save(plan["check"])
        return {"ok": True, "smart": 3}


def test_the_psd_is_renamed_only_after_photoshop_saved_it_and_is_read_back(kit, tmp_path):
    layout = assembled(kit, tmp_path)
    ps = FakePhotoshop()
    out = B.build_layout(kit, layout, {"path": "C:/x/Photoshop.exe"}, runner=ps)
    assert ps.calls == ["fonts.jsx", "build.jsx"]                           # the font list first, then one build
    work = B.work_dir(layout)
    assert out["psd"] == f"{work}/{layout}.psd" and kit.path(out["psd"]).is_file()
    assert not kit.path(f"{work}/{layout}.partial.psd").exists()
    assert set(out["gates"]) == set(B.STATIC_GATES) and isinstance(out["tree"], list)
    ops = kit.read_json(f"{work}/ops.json")
    smart = [c for o in ops["ops"] for c in o.get("children", []) if c.get("op") == "smart"]
    assert smart and all(Path(c["file"]).is_file() and "asset" not in c for c in smart)   # images written, paths absolute
    assert out["construction"]["icon_coin"] == "smart_object_by_role"


def test_a_failed_build_leaves_no_psd(kit, tmp_path):
    layout = assembled(kit, tmp_path)
    out = B.build_layout(kit, layout, {"path": "C:/x/Photoshop.exe"}, runner=FakePhotoshop(fail=True))
    assert not out["ok"] and "FONT_NOT_INSTALLED" in out["error"]
    assert not kit.path(f"{B.work_dir(layout)}/{layout}.psd").exists()


def test_ops_problems_stop_before_photoshop_builds(kit, tmp_path, monkeypatch):
    layout = assembled(kit, tmp_path)
    doc = kit.read_json(f"mockups/{layout}.json")
    doc["texts"] = [{"name": "t", "text": "HELLO", "box": [1, 1, 30, 10], "style": {}, "of": None}]
    from gui.state import store

    store.update(kit, lambda tx: tx.write_json(f"mockups/{layout}.json", doc), "test", "export")
    ps = FakePhotoshop(fonts=())                                            # Photoshop knows no font at all
    out = B.build_layout(kit, layout, {"path": "C:/x/Photoshop.exe"}, runner=ps)
    assert out["code"] == "PSD_OPS_BLOCKED" and out["problems"][0]["code"] == "FONT_NOT_FOUND"
    assert ps.calls == ["fonts.jsx"]


def test_the_script_warning_is_only_read_without_consent(tmp_path, monkeypatch):
    cfg = tmp_path / "PSUserConfig.txt"
    cfg.write_text("WarnRunningScripts 1\n", encoding="utf-8")
    monkeypatch.setattr(PS, "script_config_path", lambda selected: cfg)
    monkeypatch.setattr(PS, "selected_process_starts", lambda selected: [])
    out = PS.prepare_script_preferences({"path": "x"})
    assert out["code"] == "PHOTOSHOP_SCRIPT_CONSENT_NEEDED" and cfg.read_text(encoding="utf-8") == "WarnRunningScripts 1\n"
    out = PS.prepare_script_preferences({"path": "x"}, consent=True)
    assert out["ok"] and out["changed"] and PS.script_warning_off(cfg)
    assert (tmp_path / "PSUserConfig.txt.game-ui-kit.bak").read_text(encoding="utf-8") == "WarnRunningScripts 1\n"


@pytest.mark.photoshop
def test_a_real_photoshop_builds_native_layers_and_live_text(kit, tmp_path, photoshop_exe):
    layout = assembled(kit, tmp_path)
    selected = PS.inspect_photoshop(str(photoshop_exe))
    out = B.build_layout(kit, layout, selected, timeout=600)
    assert out["photoshop"]["ok"], out
    kinds = {r["kind"] for r in out["tree"]}
    assert "smartobject" in kinds and "group" in kinds
    assert all(g["ok"] for n, g in out["gates"].items() if n != "psd.effects_baked"), out["gates"]
