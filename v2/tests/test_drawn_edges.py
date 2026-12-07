"""User 07/12 (real run, Shop, "Hình vẽ lại → đưa bạn xem"): a regenerated pixel-art sprite has long
pixel-straight strokes the demo does not have at that place. Such an edge is a cut only when a sprite as
drawn has a square-cut side on it (an opaque rectangle pasted over the screen); otherwise the region is
shown to the user. A real square crop still blocks."""

from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw

from gui.gates import _cut_edges as CE
from gui.runner.run_gate import run_gate

GROUND = (100, 100, 100)
BOX = [50, 50, 100, 100]


def _blob() -> Image.Image:
    im = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([0, 0, 99, 99], fill=(220, 40, 40, 255))
    return im


def _screen(sprite: Image.Image) -> Image.Image:
    im = Image.new("RGBA", (200, 200), GROUND + (255,))
    im.alpha_composite(sprite, (BOX[0], BOX[1]))
    return im.convert("RGB")


def _gate(tmp_path, cand: Image.Image, sprite: Image.Image, kind: str = "generate"):
    ref = _screen(_blob())
    cand.save(tmp_path / "cand.png")
    ref.save(tmp_path / "ref.png")
    layout = {"items": [{"name": "blob", "element": "icons/blob", "x": BOX[0], "y": BOX[1], "w": BOX[2], "h": BOX[3],
                         "z": 0, "master_kind": kind}], "texts": []}
    (tmp_path / "lay.json").write_text(json.dumps(layout), encoding="utf-8")
    sides = [["blob", *sd] for sd in CE.placed_square_sides(np.asarray(sprite.getchannel("A")), BOX[0], BOX[1])]
    return run_gate("composite.region_fidelity",
                    {"kind": "pair", "path": [str(tmp_path / "cand.png"), str(tmp_path / "ref.png")],
                     "context": {"layout": str(tmp_path / "lay.json")}},
                    facts={"sprite_square_sides": sides})


def test_a_straight_stroke_drawn_inside_a_regenerated_sprite_is_shown_not_blocked(tmp_path):
    sprite = _blob()
    ImageDraw.Draw(sprite).rectangle([10, 48, 89, 53], fill=(20, 20, 20, 255))      # a pixel-art band
    g = _gate(tmp_path, _screen(sprite), sprite)
    assert "CUT_EDGE" not in g.codes, g.details.get("cut_edges")
    assert g.details["cut_edges_drawn"]["blob"]
    v = g.details["region_verdicts"]["blob"]
    assert v["verdict"] == "review" and v["reasons"][0] == "REGION_SHOWN_TO_USER"
    assert any(r.startswith("CUT_EDGE_UNCONFIRMED") for r in v["reasons"])


def test_the_same_stroke_in_a_sprite_cut_from_the_demo_still_blocks(tmp_path):
    sprite = _blob()
    ImageDraw.Draw(sprite).rectangle([10, 48, 89, 53], fill=(20, 20, 20, 255))
    g = _gate(tmp_path, _screen(sprite), sprite, kind="cut")
    assert "CUT_EDGE" in g.codes and g.details["region_verdicts"]["blob"]["verdict"] == "block"


def test_an_opaque_square_crop_blocks_even_when_regenerated(tmp_path):
    crop = Image.new("RGBA", (100, 100), (60, 60, 60, 255))                          # the blob with its square ground
    crop.alpha_composite(_blob())
    g = _gate(tmp_path, _screen(crop), crop)
    assert "CUT_EDGE" in g.codes, g.details
    assert all(e.get("layer") == "blob" for e in g.details["cut_edges"]["blob"])
    assert g.details["region_verdicts"]["blob"]["verdict"] == "block"


def test_square_sides_are_measured_on_the_visible_content():
    a = np.zeros((40, 60), np.uint8)
    a[5:35, 10:50] = 255                                     # an opaque plate inside a transparent pad
    sides = CE.placed_square_sides(a, 100, 200)
    assert ("horizontal", 204, 110, 150) in sides and ("vertical", 149, 205, 235) in sides and len(sides) == 4
    a[5, 10] = a[5, 49] = 0                                  # a rounded corner: that side is drawn, not cut
    assert ("horizontal", 204, 110, 150) not in CE.placed_square_sides(a, 100, 200)
