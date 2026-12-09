"""Slice P2 (PSD plan 06/12): shape recipes, checked against the sprite without Photoshop."""

from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw

from _export_helpers import run
from _sprite_helpers import K, hand_in, next_, start, tiny_plan, tiny_png

from gui.kit import paths
from gui.psd import ops as O
from gui.psd import recipe as R


def pill(w=96, h=56, face=(60, 190, 90), rim=(20, 110, 40), border=4) -> np.ndarray:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(*rim, 255))
    d.rounded_rectangle([border, border, w - 1 - border, h - 1 - border], radius=h // 2 - border, fill=(*face, 255))
    return np.asarray(img)


def test_a_simple_button_is_drafted_and_checked_without_photoshop(tmp_path):
    p = tmp_path / "btn.png"
    Image.fromarray(pill()).save(p)
    rec = R.auto_recipe(p, "btn_green")
    assert rec["status"] == "AUTO" and rec["layers"][0]["shape"] == "rect"
    res = R.check(rec, pill())
    assert res["verdict"] in ("pass", "review") and res["ssim"] > 0.85, res


def test_a_wrong_recipe_is_blocked_and_a_bad_one_is_not_drawn():
    wrong = {"size": [96, 56], "layers": [{"name": "face", "shape": "ellipse", "box": [30, 10, 60, 46], "fill": "#ff00ff"}]}
    assert R.check(wrong, pill())["verdict"] == "block"
    bad = {"size": [96, 56], "layers": [{"name": "face", "shape": "star", "box": [0, 0, 96, 56]}]}
    res = R.check(bad, pill())
    assert res["verdict"] == "block" and any("shape must be" in p for p in res["problems"])
    other = {"size": [90, 56], "layers": wrong["layers"]}
    assert any("not the sprite size" in p for p in R.check(other, pill())["problems"])


def test_nine_mapper_keeps_corners_and_stretches_the_middle():
    m = R.nine_mapper({"left": 20, "right": 20, "top": 0, "bottom": 0}, (96, 56), (100, 200, 400, 256))
    assert m(0, 0) == (100.0, 200.0) and m(20, 0)[0] == 120.0 and m(76, 56) == (380.0, 256.0)
    assert m(96, 28) == (400.0, 228.0)


def _to_sprites(kit, tmp_path):
    action = start(kit, {"Delta.png": tiny_png(("btn_green", "icon_coin"))},
                   lambda names: tiny_plan({names[0]: ["btn_green", "icon_coin"]}), reserve=1)
    assert hand_in(kit, action, tmp_path)[1] == 0
    act = next_(kit)[0]
    assert act["action"] == "run"
    assert run(*act["run"].split('gui.py" ', 1)[1].split(" --kit")[0].split(), *K(kit))[1] == 0      # sprites


def test_recipe_draft_check_add_and_a_new_sprite_voids_it(kit, tmp_path):
    _to_sprites(kit, tmp_path)
    k = K(kit)
    payload, code = run("psd", "recipe", "draft", "--component", "icon_coin", *k)
    assert code != 0 and payload["code"] == "RECIPE_NOT_FOR_ROLE"           # icons stay Smart Objects
    payload, code = run("psd", "recipe", "check", "--component", "btn_green", *k)
    assert payload["code"] == "RECIPE_DRAFT_MISSING"
    payload, code = run("psd", "recipe", "draft", "--component", "btn_green", *k)
    assert code == 0 and payload["draft"] == "drafts/recipes/btn_green.json", payload
    draft = json.loads(kit.path("drafts/recipes/btn_green.json").read_text(encoding="utf-8"))
    payload, code = run("psd", "recipe", "check", "--component", "btn_green", *k)
    assert payload["board"] == "drafts/recipes/btn_green.check.png" and kit.path(payload["board"]).is_file()
    # a recipe that is clearly wrong is refused by `add`
    bad = {**draft, "layers": [{"name": "face", "shape": "ellipse", "box": [0, 0, 4, 4], "fill": "#ff00ff"}]}
    kit.path("drafts/recipes/btn_green.json").write_text(json.dumps(bad), encoding="utf-8")
    payload, code = run("psd", "recipe", "add", "--component", "btn_green", *k)
    assert code != 0 and payload["code"] == "RECIPE_BLOCKED" and not kit.path("recipes/btn_green.json").exists()
    # the test kit's button is a few pixels of noise: give it a real pill-shaped sprite of the same size, so the
    # draft is a good recipe and `add` takes it
    entry = next(e for e in kit.read_json(paths.MANIFEST)["elements"].values() if e["component"] == "btn_green")
    with Image.open(kit.path(entry["file"])) as im:
        w, h = im.size
    sprite = pill(w, h, border=max(2, h // 12))
    Image.fromarray(sprite).save(kit.path(entry["file"]))
    assert run("psd", "recipe", "draft", "--component", "btn_green", *k)[1] == 0
    payload, code = run("psd", "recipe", "check", "--component", "btn_green", *k)
    assert code == 0 and payload["verdict"] in ("pass", "review"), payload
    payload, code = run("psd", "recipe", "add", "--component", "btn_green", *k)
    assert code == 0 and payload["recipe"] == "recipes/btn_green.json", payload
    saved = kit.read_json("recipes/btn_green.json")
    assert saved["check"]["sprite_sha256"] == kit.sha(entry["file"]) and R.load_recipe(kit, "btn_green")
    layout = next(iter(kit.read_json(paths.PLAN)["components"]["btn_green"]["placements"]))["layout"]
    # the ops of the screen build it from shapes now (the layout exists after assemble; here: a hand-made one)
    doc = {"layout": layout, "size": [400, 400], "items": [
        {"name": "btn_green", "component": "btn_green", "element": next(
            k for k, e in kit.read_json(paths.MANIFEST)["elements"].items() if e["component"] == "btn_green"),
         "x": 10, "y": 10, "w": w, "h": h, "mode": "fit", "z": 0}], "texts": []}
    out = O.build(doc, kit.read_json(paths.PLAN), kit.read_json(paths.MANIFEST), {}, lambda rel: sprite, {},
                  recipes={"btn_green": R.load_recipe(kit, "btn_green")})
    assert out["construction"]["btn_green"] == "shape" and out["not_native"] == []
    # a new sprite voids the recipe: it was checked against the old pixels
    Image.fromarray(pill(w, h, face=(200, 60, 60), border=max(2, h // 12))).save(kit.path(entry["file"]))
    assert R.load_recipe(kit, "btn_green") is None


def test_effect_sizes_reach_photoshop_in_whole_pixels():
    """AS94 Shop 07/12: a 2 px stroke scaled by 0.96 went to Photoshop as 1.92. The composite saved with
    the file drew 1.92; Photoshop keeps a stroke size whole, so the file opened again drew 1 px and the
    render no longer matched the saved composite (RENDER_NOT_OF_PSD)."""
    from gui.psd import recipe as R

    recipe = {"layers": [{"name": "plate", "shape": "rect", "box": [0, 0, 100, 40], "fill": "#304352",
                          "effects": {"stroke": {"size": 2, "color": "#d9e2e8", "position": "inside"},
                                      "bevel": {"size": 2, "depth": 60},
                                      "drop_shadow": {"size": 0.4, "distance": 3}}}],
              "effects": {"outer_glow": {"size": 5}}}
    op = R.to_photoshop(recipe, "counter", lambda x, y: (10 + 0.96 * x, 20 + 0.96 * y), 100)
    fx = op["children"][0]["effects"]
    assert fx["stroke"]["size"] == 2 and fx["bevel"]["size"] == 2
    assert fx["drop_shadow"] == {"size": 1, "distance": 3}                     # a thin effect is not lost
    assert op["effects"]["outer_glow"]["size"] == 5
    assert all(isinstance(v, int) for f in fx.values() for k, v in f.items() if k in ("size", "distance"))


# ------------------------------------------------- the user's way of building (08/12, "Do all 7")

def stepped_button(w=120, h=48, face=(253, 202, 1), top=(255, 242, 108), bottom=(224, 98, 10), line=(30, 6, 4)):
    """A sprite like the user's yellow button: dark outline, hard light band at the top, thick band at the bottom."""
    a = np.zeros((h, w, 4), np.uint8)
    a[2:h - 2, 2:w - 2] = (*line, 255)
    a[6:h - 6, 6:w - 6] = (*face, 255)
    a[6:10, 6:w - 6] = (*top, 255)
    a[h - 14:h - 6, 6:w - 6] = (*bottom, 255)
    return a


def user_style(w=120, h=48, face="#fdca01"):
    return {"size": [w, h], "layers": [
        {"name": "body", "shape": "rect", "box": [6, 6, w - 6, h - 6], "fill": face,
         "effects": {"stroke": {"size": 4, "position": "outside", "color": "#1e0604"},
                     "inner_shadow": [{"size": 0, "distance": 4, "angle": 90, "color": "#fff26c", "opacity": 100, "blend": "normal"},
                                      {"size": 0, "distance": 8, "angle": -90, "color": "#e0620a", "opacity": 100, "blend": "normal"}]}}]}


def test_one_shape_carries_several_inner_shadows_as_in_the_users_files():
    """User 08/12: a hard light band at the top and a thick band at the bottom are two Inner Shadows (size 0) on
    the one body shape. A list is taken for the effects Photoshop can repeat, never for bevel."""
    rec = user_style()
    assert R.check_recipe(rec) == []
    img = np.asarray(R.render_recipe(rec).convert("RGBA")).astype(int)
    assert abs(img[7, 60, :3] - [255, 242, 108]).max() <= 6          # top band
    assert abs(img[24, 60, :3] - [253, 202, 1]).max() <= 6           # face
    assert abs(img[38, 60, :3] - [224, 98, 10]).max() <= 6           # bottom band, right at the edge
    assert img[3, 60, 3] >= 240 and img[3, 60, :3].max() < 40         # outline
    bad = {"size": [10, 10], "layers": [{"name": "x", "shape": "rect", "box": [0, 0, 10, 10],
                                          "effects": {"bevel": [{"size": 2}, {"size": 3}]}}]}
    assert any("bevel takes one object" in p for p in R.check_recipe(bad))
    op = R.to_photoshop(rec, "surface", R.box_mapper((120, 48), (0, 0, 240, 96)), 100)
    shadows = op["children"][0]["effects"]["inner_shadow"]
    assert [s["distance"] for s in shadows] == [8, 16]               # a list, mapped to the screen size


def test_a_hard_band_reaches_the_edge_of_a_shape_that_touches_the_canvas():
    """Photoshop draws a size-0 Inner Shadow as a band of `distance` px at the edge; the renderer counted what
    lies beyond the canvas as inside the shape, so a band at a shape touching the edge came out short."""
    rec = {"size": [40, 20], "layers": [{"name": "body", "shape": "rect", "box": [0, 0, 40, 20], "fill": "#ffffff",
            "effects": {"inner_shadow": {"size": 0, "distance": 5, "angle": -90, "color": "#000000", "opacity": 100,
                                         "blend": "normal"}}}]}
    img = np.asarray(R.render_recipe(rec).convert("RGBA")).astype(int)
    assert img[19, 20, :3].max() < 20 and img[15, 20, :3].max() < 20 and img[13, 20, :3].min() > 235


def test_a_texture_is_clipped_masked_tinted_and_placed_once():
    """User 08/12: a pattern is one texture Smart Object, blended, clipped to the body, faded by a gradient layer
    mask and tinted, the same one reused; never dozens of tiny shapes."""
    tex = {"name": "checker", "texture": "checker", "box": [0, 0, 64, 64], "cell": 8, "colors": ["#ffffff", "transparent"],
           "blend": "normal", "opacity": 100, "clip": True, "tint": "#8040ff",
           "mask": {"gradient": [[100, 0], [0, 100]], "angle": -90}}
    rec = {"size": [64, 64], "layers": [
        {"name": "body", "shape": "rect", "box": [16, 0, 48, 64], "fill": "#000000"}, tex]}
    assert R.check_recipe(rec) == []
    img = np.asarray(R.render_recipe(rec).convert("RGBA")).astype(int)
    assert img[4, 4, 3] == 0                                          # clipped: nothing outside the body
    assert abs(img[1, 20, :3] - [128, 64, 255]).max() <= 8           # a tinted cell at the top
    assert img[1, 28, :3].max() < 20                                  # the next cell is transparent: body shows
    assert img[60, 20, :3].max() < 40                                 # faded out at the bottom by the mask
    assets = {}
    two = {"size": [64, 64], "layers": [rec["layers"][0], tex, dict(tex, name="checker_2")]}
    op = R.to_photoshop(two, "surface", R.box_mapper((64, 64), (0, 0, 64, 64)), 100, assets=assets)
    smart = [c for c in op["children"] if c["op"] == "smart"]
    assert len(smart) == 2 and smart[0]["asset"] == smart[1]["asset"] and len(assets) == 1   # one texture file
    assert smart[0]["clip"] is True and smart[0]["effects"] == {"color_overlay": {"color": "#8040ff"}}
    assert smart[0]["mask_gradient"]["stops"] == [[100.0, 0.0], [0.0, 100.0]]
    bad = dict(tex, texture="stars", cell=1)
    probs = R.check_recipe({"size": [64, 64], "layers": [bad]})
    assert any("texture must be" in p for p in probs) and any("cell" in p for p in probs)


def test_a_layer_can_clip_to_a_group():
    """The user's folded corner is a square clipped to the header GROUP: the clip cuts it to the group's pixels."""
    rec = {"size": [40, 40], "layers": [
        {"group": "header", "layers": [{"name": "band", "shape": "rect", "box": [0, 0, 40, 20], "fill": "#ffffff"}]},
        {"name": "corner", "shape": "rect", "box": [0, 0, 30, 30], "fill": "#ff6400", "clip": True}]}
    img = np.asarray(R.render_recipe(rec).convert("RGBA")).astype(int)
    assert abs(img[5, 5, :3] - [255, 100, 0]).max() <= 4 and img[25, 5, 3] == 0


def test_a_recipe_is_judged_by_structure_not_by_the_noise_of_the_ai_image():
    """User 08/12 (point 4): a recipe built cleaner than the AI sprite (its glints and crumbs dropped) is not
    blocked; a wrong colour or a wrong silhouette still is. SSIM is only reported."""
    sprite = stepped_button()
    noisy = sprite.copy()
    rng = np.random.default_rng(3)
    for _ in range(60):                                               # AI crumbs and glints on the face
        y, x = rng.integers(12, 32), rng.integers(10, 110)
        noisy[y:y + 2, x:x + 2, :3] = (255, 255, 255)
    clean = R.check(user_style(), noisy)
    assert clean["verdict"] in ("pass", "review") and clean["measure"] == "structure", clean
    green = R.check(user_style(face="#3cc020"), noisy)
    assert green["verdict"] == "block" and any("main colours" in r for r in green["reasons"]), green
    blob = {"size": [120, 48], "layers": [{"name": "b", "shape": "ellipse", "box": [30, 4, 90, 44], "fill": "#fdca01"}]}
    shape = R.check(blob, noisy)
    assert shape["verdict"] == "block" and any("silhouette" in r for r in shape["reasons"]), shape


def test_a_pattern_the_sprite_has_not_is_caught():
    """User 08/12: a checker texture on a plain button passed the colour cells (their means hide a pattern).
    A pattern the sprite does not have blocks; dropping the sprite's own noise never does."""
    sprite = stepped_button()
    plain = user_style()
    checker = json.loads(json.dumps(plain))
    checker["layers"].append({"name": "checker", "texture": "checker", "box": [6, 6, 114, 42], "cell": 4,
                              "colors": ["#ffffff", "transparent"], "blend": "overlay", "opacity": 40, "clip": True})
    assert R.check(plain, sprite)["pattern_added"] == 0
    res = R.check(checker, sprite)
    assert res["verdict"] == "block" and any("pattern the sprite has not" in r for r in res["reasons"]), res


def test_a_variant_recipe_is_refitted_to_its_sprite_by_the_base_nine_slice():
    """User 09/12: the short red close button is the base stretched by its 9-slice; refitted, the corners keep
    their size and only the middle band changes, so the variant is built native, not as a Smart Object."""
    from gui.psd import recipe as R

    rec = {"size": [100, 40], "layers": [{"name": "body", "shape": "rect", "box": [0, 0, 100, 40], "radius": 8,
                                          "fill": "#35a813"},
                                         {"name": "dot", "shape": "path", "points": [[90, 10], [95, 20], [90, 30]],
                                          "fill": "#ffffff"}]}
    out = R.refit(rec, (60, 40), {"left": 20, "right": 20, "top": 0, "bottom": 0})
    assert out["size"] == [60, 40] and out["layers"][0]["box"] == [0, 0, 60, 40]
    assert out["layers"][0]["radius"] == 8                                   # corners keep their scale
    assert out["layers"][1]["points"][0] == [50, 10]                          # the right cap moved, not squeezed
    assert rec["size"] == [100, 40]                                           # the base is untouched


def test_clipped_layers_are_not_covered_by_the_base_overlays_in_photoshop():
    """User 09/12 (Shop PSD): the checker textures clipped to a body with a Gradient Overlay were invisible.
    Every clip sets the base's interior effects as group and its clipped layers apart."""
    from pathlib import Path

    jsx = (Path(__file__).resolve().parents[1] / "game-ui-kit/scripts/gui/psd/jsx/build.jsx").read_text(encoding="utf-8")
    assert jsx.count("clipBaseOptions(layer);") == 2
    assert 'stringIDToTypeID("blendInterior"), true' in jsx and 'stringIDToTypeID("blendClipped"), false' in jsx


def test_a_checker_turns_by_its_angle_in_the_preview_and_the_psd_asset():
    """Shop run 09/12: the gold bar's checker at 45° (a diamond dither on the demo) came out square in the PSD."""
    import numpy as np

    from gui.psd import recipe as R

    layer = {"texture": "checker", "box": [0, 0, 40, 40], "cell": 10, "colors": ["#ffffff", "transparent"]}
    flat = R.texture_image(layer, (40, 40), 1.0)[..., 3]
    turned = R.texture_image({**layer, "angle": 45}, (40, 40), 1.0)[..., 3]
    assert (flat[:10, :10] == flat[0, 0]).all() and not np.array_equal(flat, turned)
    a0 = R.texture_asset(layer, [0, 0, 40, 40], 1.0)
    a45 = R.texture_asset({**layer, "angle": 45}, [0, 0, 40, 40], 1.0)
    assert a0[0] != a45[0] and np.array_equal(a0[1][..., 3] > 0, flat > 0)     # no angle: square, as before
