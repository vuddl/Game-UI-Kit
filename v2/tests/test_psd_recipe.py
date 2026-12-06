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
