"""User 06/12 (AS94-style Shop, 1671x941 blurred scene): a full-screen background scene larger than one
generated image is generated alone and scaled up to its placement, at most 1.25 times."""

from __future__ import annotations

import numpy as np

from gui.gates import data_export as G
from gui.policy import policy as P
from gui.sprite import normalize as N


def comp(role, w, h):
    return {"role": role, "placements": [{"layout": "s", "box": [0, 0, w, h]}]}


def test_a_full_screen_scene_alone_fits_one_image_when_it_may_be_scaled_up():
    params = {"sheet_side_px": 1024, "sheet_long_side_px": 1536, "sheet_gap_px": 48,
              "background_upscale_max_ratio": float(P.load().value("data.component_plan", "background_upscale_max_ratio"))}
    scene = {"bg": comp("background_scene", 1671, 941)}
    assert G._sheet_over_capacity(["bg"], 1, scene, params) is None
    huge = {"bg": comp("background_scene", 2400, 1350)}                  # more than 1.25x: still too large
    assert G._sheet_over_capacity(["bg"], 1, huge, params)["too_large"] == [["bg", 2400, 1350]]
    panel = {"p": comp("panel", 1671, 941)}                               # only a scene is drawn edge to edge
    assert G._sheet_over_capacity(["p"], 1, panel, params)["too_large"]
    two = {"bg": comp("background_scene", 1671, 941), "i": comp("icon", 40, 40)}
    assert G._sheet_over_capacity(["bg", "i"], 1, two, params)            # not alone in its sheet


def test_normalize_scales_a_scene_up_to_its_placement_and_nothing_else():
    master = np.zeros((864, 1536, 4), np.uint8)
    master[..., :3], master[..., 3] = (60, 120, 80), 255
    up = float(P.load().runner("normalize.background_upscale_max_ratio"))
    canvas, info = N.fixed(master, [1671, 941], up)
    assert (canvas.shape[1], canvas.shape[0]) == (1672, 944) and info["upscaled"] > 1   # padded to a multiple of 4
    assert info["content"] == [1671, 941] and not info["upscale_needed"]
    canvas, info = N.fixed(master, [1671, 941])                            # any other role: never scaled up
    assert canvas.shape[1] <= 1536 and info["upscale_needed"] and "upscaled" not in info


def test_a_wide_panel_and_its_header_share_one_image_when_drawn_a_little_smaller():
    """User 06/12 (Shop): "header và panel gộp làm 1 ảnh thôi": 768 + 125 + 3 gaps of 48 is 1037 px, 13 px over
    a 1024 px image; drawn up to 1.05x smaller and scaled back, they share it."""
    params = {"sheet_side_px": 1024, "sheet_long_side_px": 1536, "sheet_gap_px": 48, "sheet_pack_ratio": 0.5,
              "sheet_upscale_max_ratio": float(P.load().value("data.component_plan", "sheet_upscale_max_ratio"))}
    two = {"panel": comp("panel", 1258, 768), "header": comp("panel", 1242, 125)}
    assert G._sheet_over_capacity(["panel", "header"], 1, two, params) is None
    tight = {**params, "sheet_upscale_max_ratio": 1.0}
    assert G._sheet_over_capacity(["panel", "header"], 1, two, tight)["need_images"] == 2
    icons = {f"i{n}": comp("icon", 200, 200) for n in range(12)}           # small elements: the old rule, unchanged
    assert G._sheet_over_capacity(list(icons), 1, icons, params)["need_images"] > 1


def test_a_fixed_element_of_a_shared_sheet_is_scaled_up_at_most_five_percent():
    master = np.zeros((120, 1183, 4), np.uint8)
    master[..., 3] = 255
    canvas, info = N.fixed(master, [1242, 125], float(P.load().runner("normalize.sheet_upscale_max_ratio")))
    assert info["content"] == [1242, 125] and not info["upscale_needed"]
    _, info = N.fixed(master[:, :1100], [1242, 125], 1.05)                  # 13% short: not hidden, a new image
    assert info["upscale_needed"]


def test_a_scene_covers_its_placement_and_is_cropped_around_the_centre():
    # the real Shop run (06/12): the generated scene had other proportions (ASPECT_MISMATCH) and a cyan key border
    master = np.zeros((1024, 1536, 4), np.uint8)
    master[..., 0] = np.arange(1536, dtype=np.uint8)[None, :] % 251        # a gradient: the crop is centred
    master[..., 3] = 255
    canvas, info = N.cover(master, [1671, 941], 1.25)
    assert info["mode"] == "cover" and info["content"] == [1672, 944] and not info["upscale_needed"]
    assert canvas.shape[:2] == (944, 1672) and canvas[..., 3].min() == 255      # no clear pad on the screen's edge
    assert info["scale"] == round(1672 / 1536, 4) and info["cropped"][1] > 0
    _, info = N.cover(master[:600, :900], [1671, 941], 1.25)               # needs 1.86x: a larger image, said
    assert info["upscale_needed"]


def test_a_scene_image_is_taken_whole_without_a_key(tmp_path):
    from PIL import Image

    from gui.export import masters as M

    img = np.zeros((864, 1536, 3), np.uint8)
    img[:, :, 2] = 230                                                     # a blue sky: it would be a key conflict
    p = tmp_path / "scene.png"
    Image.fromarray(img).save(p)
    got, codes, info = M._cut_sheet(p, ["background_world"], True, scene=True)
    assert codes == [] and info["key_color"] is None
    with Image.open(__import__("io").BytesIO(got["background_world"])) as im:
        assert im.size == (1536, 864) and im.getchannel("A").getextrema() == (255, 255)


def test_k8_counts_again_only_after_the_user_excuses_attempts_that_failed_because_of_the_skill(tmp_path):
    """User 06/12: background_world failed 3 times because of the skill (key colour, aspect), fixed since;
    the user's words reopen it. The failed attempts stay, marked excused, and K8 starts over."""
    import json

    from gui.gates import get
    from gui.runner import retry

    unit = {"status": "stopped", "stopped_because": ["ASPECT_MISMATCH"], "reported": True, "attempts": [
        {"n": 1, "method": "gen_single", "codes": ["KEY_CONFLICT"]},
        {"n": 2, "method": "gen_single", "codes": ["ASPECT_MISMATCH"]},
        {"n": 3, "method": "gen_sheet", "codes": ["ASPECT_MISMATCH"]}]}
    assert retry.next_attempt(unit, "gen_single") is None and retry.left(unit) == 0
    assert retry.excuse(unit, "Cho mở lại", "lỗi skill đã sửa") == 3
    assert unit["status"] == "retry" and retry.left(unit) == 3
    assert retry.next_attempt(unit, "gen_single") == {"n": 4, "method": "gen_single"}   # numbering goes on

    def gate(u):
        (tmp_path / ".gui").mkdir(exist_ok=True)
        (tmp_path / ".gui" / "state.json").write_text(json.dumps({"runs": {"export": {"units": {"bg": u}}}}))
        return get("flow.retry_budget")({"path": tmp_path}, {})

    assert gate(unit).ok
    unit["attempts"].append({"n": 4, "method": "gen_single", "codes": []})
    assert gate(unit).ok
    forged = json.loads(json.dumps(unit))
    forged["attempts"][0]["excused"] = {"quote": "", "at": "x"}               # no words of the user: refused
    assert gate(forged).codes == ["RETRY_RECORD_INVALID"]
    plain = json.loads(json.dumps(unit))
    for a in plain["attempts"]:
        a.pop("excused", None)
    assert "RETRY_BUDGET_EXCEEDED" in gate(plain).codes                      # without the excuse: K8 as decided
