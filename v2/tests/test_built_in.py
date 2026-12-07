"""User 07/12 (real run, Shop): "tôi muốn gộp cả title tím và nền panel vào thành 1 sprite". A panel's
placement declares the region of its inside that its own sprite draws (`built_in`); the coverage of the
plan counts it as claimed by the panel instead of asking for a component there."""

from __future__ import annotations

from _export_helpers import to_review_stage

from gui.gates import _plan_coverage as PC
from gui.kit import paths
from gui.runner.run_gate import run_gate

LAYOUT = "shop__v1"
BAND = [24, 104, 352, 40]                     # inside panel_popup [20, 100, 360, 440]


def _codes(kit, fn) -> list[str]:
    doc = kit.read_json(paths.PLAN)
    fn(doc)
    kit.write_json(paths.PLAN, doc)
    return run_gate("data.component_plan", {"kind": "kit", "path": kit.root}).codes


def _placement(doc, cid):
    return doc["components"][cid]["placements"][0]


def test_a_band_merged_into_the_panel_is_declared_on_its_placement(kit):
    to_review_stage(kit)
    ok = _codes(kit, lambda d: _placement(d, "panel_popup").update(built_in=[{"box": BAND, "note": "title band"}]))
    assert "BUILT_IN_INVALID" not in ok, ok
    for bad in ([{"box": [24, 104, 400, 40]}],                 # past the panel
                [{"box": BAND, "note": 3}], [], {"box": BAND}):
        assert "BUILT_IN_INVALID" in _codes(kit, lambda d, b=bad: _placement(d, "panel_popup").update(built_in=b)), bad
    _codes(kit, lambda d: _placement(d, "panel_popup").pop("built_in"))
    assert "BUILT_IN_INVALID" in _codes(kit, lambda d: _placement(d, "icon_coin").update(
        built_in=[{"box": [40, 130, 20, 20], "note": "x"}]))     # only a container draws a part of its inside


def test_coverage_counts_the_built_in_region_as_the_panels():
    plan = {"components": {"panel": {"role": "panel", "placements": [
        {"layout": LAYOUT, "box": [20, 100, 360, 440], "built_in": [{"box": BAND, "note": "title band"}]}]}}}
    full, rings = PC._boxes(plan, LAYOUT)
    assert rings == [[20.0, 100.0, 360.0, 440.0]] and full == [[float(v) for v in BAND]]
    plan["components"]["panel"]["role"] = "icon"                     # not a container: no built-in region
    assert PC._boxes(plan, LAYOUT)[0] == [[20.0, 100.0, 360.0, 440.0]]
