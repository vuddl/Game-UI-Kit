"""User 07/12 (real run, Shop): the fifth product card is cut by the catalog's scroll view. The plan
declares that visible area in `masks` ({layout, name, box}); a placement with `clip` names it. The
assembled screen, the label of the item and the PSD keep only what lies inside the mask, and the
fidelity gate measures only that part against the demo (before: the full card was drawn over the
panel edge and the background, and the gate blocked CUT_EDGE / REGION_MISALIGNED)."""

from __future__ import annotations

import numpy as np
from PIL import Image

from _export_helpers import to_review_stage

from gui.gates import composite as CG
from gui.kit import paths
from gui.layout import model as LM
from gui.layout import render as LR
from gui.psd import ops as OPS
from gui.runner.run_gate import run_gate

LAYOUT = "shop__v1"
VIEW = [30, 120, 300, 200]                      # the scroll view: icon_coin [40, 130, 48, 48] lies inside


def _plan_with(kit, fn) -> list[str]:
    doc = kit.read_json(paths.PLAN)
    fn(doc)
    kit.write_json(paths.PLAN, doc)
    return run_gate("data.component_plan", {"kind": "kit", "path": kit.root}).codes


def _coin(doc) -> dict:
    return doc["components"]["icon_coin"]["placements"][0]


def test_a_clip_names_a_declared_mask_of_its_layout(kit):
    to_review_stage(kit)
    # a clip inside the canvas with no mask: nothing says where the visible area ends
    assert "CLIP_MASK_UNDECLARED" in _plan_with(kit, lambda d: _coin(d).update(clip="list_view"))
    ok = _plan_with(kit, lambda d: d.update(masks=[{"layout": LAYOUT, "name": "list_view", "box": VIEW}]))
    assert not {"CLIP_MASK_UNDECLARED", "MASK_INVALID"} & set(ok), ok
    # a mask the box does not touch: nothing of the item would show
    far = [{"layout": LAYOUT, "name": "list_view", "box": [200, 400, 100, 100]}]
    assert "CLIP_MASK_UNDECLARED" in _plan_with(kit, lambda d: d.update(masks=far))
    for bad in ({"layout": LAYOUT, "name": "list_view"},
                [{"layout": "nope", "name": "list_view", "box": VIEW}],
                [{"layout": LAYOUT, "name": "List View", "box": VIEW}],
                [{"layout": LAYOUT, "name": "list_view", "box": [300, 120, 300, 200]}],       # past the canvas
                [{"layout": LAYOUT, "name": "list_view", "box": VIEW}] * 2):
        assert "MASK_INVALID" in _plan_with(kit, lambda d, b=bad: d.update(masks=b)), bad


def test_the_layout_carries_the_mask_and_the_renderer_cuts_to_it(kit):
    to_review_stage(kit)
    plan = kit.read_json(paths.PLAN)
    _coin(plan).update(clip="list_view", box=[300, 130, 48, 48])                 # half of it past the view
    plan["masks"] = [{"layout": LAYOUT, "name": "list_view", "box": VIEW}]
    doc = LM.build(plan, LAYOUT, {"elements": {}}, {"kind": "flat", "color": "#000000"}, "r1")
    coin = next(i for i in doc["items"] if i["component"] == "icon_coin")
    assert coin["clip_box"] == [float(v) for v in VIEW] and doc["masks"] == [{"name": "list_view", "box": coin["clip_box"]}]
    assert CG._seen_box(coin) == (300.0, 130.0, 30.0, 48.0)                     # measured where it shows

    sprite = Image.new("RGBA", (48, 48), (245, 200, 40, 255))
    part, x, y = LR.clipped(sprite, 300, 130, coin["clip_box"])
    assert (part.size, x, y) == ((30, 48), 300, 130)
    none, _, _ = LR.clipped(sprite, 340, 130, coin["clip_box"])                 # all of it outside
    assert none.size == (0, 0)
    # past the edge of the screen without a mask: the canvas is the mask
    del plan["masks"]
    _coin(plan).update(box=[380, 130, 48, 48])
    doc = LM.build(plan, LAYOUT, {"elements": {}}, {"kind": "flat", "color": "#000000"}, "r1")
    assert next(i for i in doc["items"] if i["component"] == "icon_coin")["clip_box"] == [0.0, 0.0, 400.0, 600.0]


def test_a_label_of_a_masked_item_is_cut_with_it():
    layer = Image.new("RGBA", (100, 50), (255, 255, 255, 255))
    LR._clip_layer(layer, [10, 0, 30, 50])
    a = np.asarray(layer.getchannel("A"))
    assert a[:, 10:40].min() == 255 and a[:, :10].max() == 0 and a[:, 40:].max() == 0


def test_the_psd_group_of_a_masked_item_gets_a_layer_mask(kit):
    to_review_stage(kit)
    plan = kit.read_json(paths.PLAN)
    _coin(plan).update(clip="list_view")
    plan["masks"] = [{"layout": LAYOUT, "name": "list_view", "box": VIEW}]
    key = "icons/icon_coin"
    manifest = {"elements": {key: {"file": "elements/icons/icon_coin.png"}}}
    doc = LM.build(plan, LAYOUT, manifest, {"kind": "flat", "color": "#000000"}, "r1")
    doc["items"] = [i for i in doc["items"] if i["component"] == "icon_coin"]
    doc["texts"] = []
    res = OPS.build(doc, plan, manifest, {}, lambda rel: np.full((48, 48, 4), 255, np.uint8), {})
    group = next(op for op in res["ops"] if op.get("op") == "group" and op["name"] == "icon_coin")
    x, y, w, h = VIEW
    assert group["mask_polygon"] == [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def test_assemble_asks_for_the_mask_of_a_plan_approved_before_masks(kit):
    """The Shop plan (approved 07/12) names `product_viewport` in `clip` with no `masks`: the assembly
    stops with a plan fix (no image, no attempt) instead of judging the full card against the demo."""
    from gui.export import assemble as A

    to_review_stage(kit)
    plan = kit.read_json(paths.PLAN)
    _coin(plan).update(clip="list_view")
    hit = A.undeclared_clips(plan, [LAYOUT])
    assert [(p["component"], p["codes"]) for p in hit] == [("icon_coin", ["CLIP_MASK_UNDECLARED"])]
    assert "masks" in hit[0]["fix"]
    plan["masks"] = [{"layout": LAYOUT, "name": "list_view", "box": VIEW}]
    assert A.undeclared_clips(plan, [LAYOUT]) == []
    _coin(plan).update(clip="edge", box=[380, 130, 48, 48])                  # past the screen edge: no mask needed
    assert A.undeclared_clips(plan, [LAYOUT]) == []
