"""Fixes found by running `$export` (sprite PNG) end to end on the real AS94 Pause screen (05/12).

Each test holds one defect the run hit, on a small synthetic sample:
- a popup's parent screen that is only a scene could never pass PLAN_COVERAGE_LOW;
- a panel larger than 1024 - gaps was SHEET_OVER_CAPACITY with "raise image_gen to 1";
- a 5 px divider could never be planned (8 px export > 1.5 x 5: EXPORT_SIZE_OVERSIZED; the
  sprite gate said OVERSIZED for the same pad);
- a speaker icon with its sound waves (one element in pieces) was SHEET_COUNT_MISMATCH;
- a 9-slice drawn into a box only the pad-to-4 smaller was squashed (the divider);
- the fidelity of a component was judged on the live label drawn over it (substitute font):
  regenerating the sprite could never fix that.
The whole run on the real files is tests/test_as94_pause_e2e.py.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from gui import gates


# ------------------------------------------------------------- plan: popup parent scene
def _scene(path: Path, text: str | None = None) -> Path:
    """A 'gameplay' scene: cupboards and knobs everywhere (local contrast the coverage reads as UI)."""
    rng = np.random.default_rng(3)
    im = Image.new("RGB", (400, 600), (40, 44, 60))
    d = ImageDraw.Draw(im)
    for _ in range(60):
        x, y = int(rng.integers(0, 380)), int(rng.integers(0, 580))
        d.rectangle([x, y, x + int(rng.integers(10, 60)), y + int(rng.integers(10, 60))],
                    outline=tuple(int(v) for v in rng.integers(90, 200, 3)), width=3)
    if text:
        from gui.layout import text as T

        layer, _ = T.draw((400, 600), text, [100, 240, 200, 80], {"color": "#FFFFFF"}, None, "button")
        im = Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")
    im.save(path)
    return path


def _parent_plan() -> dict:
    return {"components": {
        "backdrop_pause": {"role": "backdrop", "master": {"kind": "derived", "parent_layout": "kitchen__v1"},
                           "placements": [{"layout": "pause__v1", "box": [0, 0, 400, 600]}]},
        "bg_kitchen": {"role": "background_scene", "master": {"kind": "crop_clean", "layout": "kitchen__v1"},
                       "placements": [{"layout": "kitchen__v1", "box": [0, 0, 400, 600]}]}}}


def test_a_popup_parent_that_is_only_a_scene_is_covered_by_its_scene(tmp_path):
    from gui.gates import _plan_coverage as PC

    plan = _parent_plan()
    f = _scene(tmp_path / "kitchen.png")
    assert PC.measure(f, plan, "kitchen__v1", 40)["coverage"] < 0.5               # what refused the real AS94 plan
    assert PC.scene_only_parent(plan, "kitchen__v1", [400, 600])
    assert not PC.scene_only_parent(plan, "pause__v1", [400, 600])             # the popup itself is not a parent
    m = PC.measure(f, plan, "kitchen__v1", 40, scene_parent=True)
    assert m["coverage"] == 1.0 and m["scene_only_parent"]
    assert PC.shows_text(f) == []
    # a parent with UI on it (a label) is a screen: planned as one scene it stays refused
    assert PC.shows_text(_scene(tmp_path / "home.png", "PLAY"))
    # not a parent (no backdrop names it): the scene claims nothing, as before
    plan["components"].pop("backdrop_pause")
    assert not PC.scene_only_parent(plan, "kitchen__v1", [400, 600])
    # a parent planned with something else than full-canvas backgrounds is measured as usual
    plan = _parent_plan()
    plan["components"]["icon_coin"] = {"role": "icon", "placements": [{"layout": "kitchen__v1", "box": [10, 10, 40, 40]}]}
    assert not PC.scene_only_parent(plan, "kitchen__v1", [400, 600])


# ------------------------------------------------------------- plan: sheet capacity
def test_a_large_panel_fits_a_landscape_or_portrait_image_and_a_too_large_one_says_so():
    from gui.gates.data_export import _sheet_over_capacity

    panel = {"panel": {"placements": [{"box": [0, 0, 938, 862]}]}}
    params = {"sheet_side_px": 1024, "sheet_long_side_px": 1536, "sheet_gap_px": 48}
    assert _sheet_over_capacity(["panel"], 1, panel, params) is None
    # without the long side the old rule refused it and asked for "at least 1" image
    over = _sheet_over_capacity(["panel"], 1, panel, {"sheet_side_px": 1024, "sheet_gap_px": 48})
    assert over["too_large"] == [["panel", 938, 862]] and over["need_images"] is None
    huge = {"bg": {"placements": [{"box": [0, 0, 1080, 1920]}]}}
    over = _sheet_over_capacity(["bg"], 1, huge, params)
    assert over["too_large"] == [["bg", 1080, 1920]] and over["need_images"] is None
    # several elements: the short-side rule and the packing are unchanged (test_sprite_quality B9)
    three = {f"p{i}": {"placements": [{"box": [0, 0, 900, 700]}]} for i in range(3)}
    over = _sheet_over_capacity(list(three), 1, three, params)
    assert over and over["need_images"] == 3 and over["too_large"] == []


# ------------------------------------------------------------- size: the pad to 4 of a thin element
def test_a_thin_divider_padded_to_4_is_not_oversized(tmp_path):
    rgba = np.zeros((8, 756, 4), np.uint8)
    rgba[1:6, :755] = (150, 100, 60, 255)                      # a 5 px rule, padded to 8 (N1)
    f = tmp_path / "divider.png"
    Image.fromarray(rgba, "RGBA").save(f)
    r = gates.get("sprite.optimal_size")({"kind": "png", "path": f}, {"max_placement": [755, 5], "stretchable_axes": ""})
    assert "OVERSIZED" not in r.codes, r.details
    # a real oversize of a thin element is still one: 12 px for a 5 px placement
    big = np.zeros((12, 756, 4), np.uint8)
    big[:, :755] = (150, 100, 60, 255)
    Image.fromarray(big, "RGBA").save(f)
    r = gates.get("sprite.optimal_size")({"kind": "png", "path": f}, {"max_placement": [755, 5], "stretchable_axes": ""})
    assert "OVERSIZED" in r.codes


# ------------------------------------------------------------- cutting: one element in pieces
def _speaker_sheet(gap_waves: int = 10, gap_elements: int = 96) -> np.ndarray:
    im = Image.new("RGBA", (900, 260), (0, 255, 0, 255))
    d = ImageDraw.Draw(im)
    x = 96
    d.polygon([(x, 100), (x + 40, 100), (x + 90, 60), (x + 90, 200), (x + 40, 160), (x, 160)], fill=(190, 100, 70))
    x += 90 + gap_waves
    d.arc([x - 30, 90, x + 20, 170], -60, 60, fill=(190, 100, 70), width=10)        # wave 1
    d.arc([x - 20 + gap_waves, 70, x + 50 + gap_waves, 190], -60, 60, fill=(190, 100, 70), width=10)   # wave 2
    x = 96 + 90 + 3 * gap_waves + 50 + gap_elements
    d.ellipse([x, 70, x + 120, 190], fill=(230, 60, 60))                                # the next element
    return np.asarray(im).astype(np.float64)


def test_an_icon_drawn_in_pieces_is_one_element():
    got = SL_extract(_speaker_sheet())
    boxes, labels, _ = SL.regions(got, 6, 64)
    assert len(boxes) >= 3                                       # speaker, waves, circle: more than asked
    merged, labels2, joined = SL.merge_parts(boxes, labels, 2, 24)
    assert len(merged) == 2 and joined
    assert merged[0]["x1"] < merged[1]["x0"]                     # the speaker group, then the circle
    cut = SL.cut(got, labels2, merged[0])
    assert (cut[..., 3] > 0).sum() > 0.9 * sum(b["area"] for b in boxes[:-1])
    # parts that far apart are separate elements: nothing is joined, the count still decides
    merged, _, joined = SL.merge_parts(boxes, labels, 2, 4)
    assert len(merged) == len(boxes) and not joined


def SL_extract(arr):
    return SL.extract_alpha(arr)["rgba"]


from gui.sprite import slice as SL  # noqa: E402


# ------------------------------------------------------------- render: a padded 9-slice
def test_a_nine_slice_box_smaller_only_by_the_pad_is_not_squashed(tmp_path):
    from gui.layout import render as LR

    img = Image.new("RGBA", (64, 8), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle([0, 2, 63, 4], fill=(150, 100, 60, 255))          # 3 px line in an 8 px file
    entry = {"nine_slice": {"left": 8, "right": 8, "top": 0, "bottom": 0}}
    sprite, x, y = LR._sprite_at(img, entry, {"mode": "nine", "x": 10, "y": 100, "w": 300, "h": 5})
    assert sprite.size == (300, 8) and (x, y) == (10, 99)
    a = np.asarray(sprite)[..., 3]
    assert (a[:, 150] > 0).sum() == 3                                                # the line keeps its 3 px
    # a box that really differs on the fixed axis is still drawn at the box
    sprite, x, y = LR._sprite_at(img, entry, {"mode": "nine", "x": 10, "y": 100, "w": 300, "h": 20})
    assert sprite.size == (300, 20) and y == 100


# ------------------------------------------------------------- fidelity: a component on its own pixels
DEMO_FONT = next((f for f in (Path("C:/Windows/Fonts/impact.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"))
                  if f.is_file()), None)                     # the demo's heavy lettering; the candidate gets the substitute


def _button_scene(label_font: str | None, thumb: bool = True, strip: bool = False):
    """A green button with a label, a blue thumb drawn over it; the label drawn in another font in
    the candidate. Returns (candidate, demo, layout)."""
    from gui.layout import text as T

    def draw(font_name, with_thumb, bad_strip=False):
        im = Image.new("RGBA", (400, 300), (245, 232, 214, 255))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([40, 100, 360, 200], radius=50, fill=(30, 200, 160), outline=(20, 120, 90), width=4)
        d.line([60, 190, 340, 190], fill=(20, 150, 110), width=3)
        if with_thumb:
            d.ellipse([290, 90, 370, 210], fill=(40, 130, 240))
        if bad_strip:                      # the dark outline of the thumb spills 3 px past its box
            d.ellipse([287, 87, 373, 213], outline=(20, 60, 140), width=4)
        if font_name:
            layer, _ = T.draw((400, 300), "RESUME", [80, 120, 200, 60], {"color": "#FFFFFF", "stroke": 3},
                              DEMO_FONT if font_name == "demo" else None, "button")
            im.alpha_composite(layer)
        return np.asarray(im.convert("RGB"))

    demo = draw("demo", True)
    cand = draw("default", thumb, strip)
    layout = {"items": [{"name": "btn", "x": 40, "y": 100, "w": 320, "h": 100, "z": 0},
                        {"name": "thumb", "x": 290, "y": 90, "w": 80, "h": 120, "z": 1}],
              "texts": [{"name": "btn.label", "box": [80, 120, 200, 60], "of": "btn"}]}
    return cand, demo, layout


def _fidelity(tmp_path, cand, demo, layout, **params):
    c, d, lay = tmp_path / "cand.png", tmp_path / "demo.png", tmp_path / "layout.json"
    Image.fromarray(cand).save(c)
    Image.fromarray(demo).save(d)
    lay.write_text(json.dumps(layout), encoding="utf-8")
    return gates.get("composite.region_fidelity")({"kind": "pair", "path": [c, d], "context": {"layout": lay}}, params)


def test_a_live_label_in_another_font_does_not_judge_the_sprite_under_it(tmp_path):
    import pytest

    if DEMO_FONT is None:
        pytest.skip("no second font on this machine")
    cand, demo, layout = _button_scene("default")
    r = _fidelity(tmp_path, cand, demo, layout)
    assert r.details["region_verdicts"]["btn"]["verdict"] != "block", r.details["regions"]["btn"]
    assert r.details["regions"]["btn"]["visible_share"] < 1.0
    old = _fidelity(tmp_path, cand, demo, layout, visible_only=False)                 # the whole box, as before
    assert r.details["region_verdicts"]["btn"]["verdict"] == "pass"
    assert old.details["region_verdicts"]["btn"]["verdict"] != "pass"                 # judged on the font
    assert old.details["regions"]["btn"]["ssim"] < r.details["regions"]["btn"]["ssim"]


def test_what_the_sprite_itself_lacks_still_blocks(tmp_path):
    cand, demo, layout = _button_scene("default")
    cand = cand.copy()
    cand[150:198, 60:280] = (245, 232, 214)                       # the lower half of the body missing, outside the label
    r = _fidelity(tmp_path, cand, demo, layout)
    assert r.details["region_verdicts"]["btn"]["verdict"] == "block"


def test_items_on_top_stay_in_the_region_unless_asked(tmp_path):
    """Default: only live text is left out; the thumb over the button is measured with it (as before,
    regression CMP-009). "all" (diagnosis) also leaves out items drawn later, with the margin."""
    cand, demo, layout = _button_scene("default", thumb=True, strip=True)
    r = _fidelity(tmp_path, cand, demo, layout)
    share = r.details["regions"]["btn"]["visible_share"]
    allr = _fidelity(tmp_path, cand, demo, layout, visible_only="all")
    assert allr.details["regions"]["btn"]["visible_share"] < share
    assert allr.details["region_verdicts"]["btn"]["verdict"] != "block", allr.details["regions"]["btn"]
    r0 = _fidelity(tmp_path, cand, demo, layout, visible_only="all", occluder_margin_px=0)
    assert r0.details["regions"]["btn"]["visible_share"] > allr.details["regions"]["btn"]["visible_share"]


def test_elements_left_out_of_a_popup_are_not_its_texture():
    """Coverage (review of 05/12): bars, a toggle and a button left out of the plan fill the inside of
    the popup in clumps. They were taken for the popup's own texture and the plan passed at 97%."""
    import copy
    import json
    from pathlib import Path

    from gui.gates import _plan_coverage as PC

    fx = Path(__file__).parent / "regression" / "fixtures" / "e2e" / "as94_pause"
    plan = json.loads((fx / "plan.json").read_text(encoding="utf-8"))
    full = PC.measure(fx / "pause.png", plan, "pause__v1", 40)["coverage"]
    cut = copy.deepcopy(plan)
    for name in list(cut["components"]):
        if name.startswith(("bar_", "toggle_", "btn_resume")):
            del cut["components"][name]
    missing = PC.measure(fx / "pause.png", cut, "pause__v1", 40)["coverage"]
    assert full > 0.92 and missing < 0.8
