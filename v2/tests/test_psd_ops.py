"""Slice P1 (PSD plan 06/12): every layout item takes exactly one Photoshop route. No Photoshop."""

from __future__ import annotations

import numpy as np
import pytest

from gui.psd import ops as O

L = "pause__v1"


def rgba(w, h, color=(200, 80, 40)):
    a = np.zeros((h, w, 4), np.uint8)
    a[2:-2, 2:-2] = (*color, 255)
    return a


def fixture(**over):
    images = {
        "elements/panels/panel_popup.png": rgba(40, 60),
        "elements/buttons/btn_home.png": rgba(24, 24),
        "elements/art/art_cloth.png": rgba(20, 12),
        "components/masters/art_cloth.png": np.pad(rgba(100, 60), ((10, 10), (10, 10), (0, 0))),
        "elements/icons/icon_home.png": rgba(16, 16),
        "backgrounds/backdrop.png": rgba(200, 300),
    }
    plan = {"components": {
        "panel_popup": {"role": "panel", "master": {"kind": "generate"}},
        "btn_home": {"role": "button", "master": {"kind": "generate"}},
        "art_cloth": {"role": "art", "master": {"kind": "generate"}},
        "icon_home": {"role": "icon", "master": {"kind": "generate"}},
        "icon_home_small": {"role": "icon", "master": {"kind": "derived", "of": "icon_home"}},
    }}
    manifest = {"elements": {
        "panels/panel_popup": {"file": "elements/panels/panel_popup.png",
                               "nine_slice": {"status": "approved", "left": 0, "right": 0, "top": 20, "bottom": 20}},
        "buttons/btn_home": {"file": "elements/buttons/btn_home.png"},
        "art/art_cloth": {"file": "elements/art/art_cloth.png"},
        "icons/icon_home": {"file": "elements/icons/icon_home.png"},
    }}
    masters = {"art_cloth": {"path": "components/masters/art_cloth.png"}}
    item = lambda name, comp, el, box, mode="fit", z=0, **kw: {"name": name, "component": comp, "element": el,
                                                                "x": box[0], "y": box[1], "w": box[2], "h": box[3],
                                                                "mode": mode, "z": z, **kw}
    doc = {"layout": L, "size": [200, 300], "background": {"kind": "backdrop", "file": "backgrounds/backdrop.png"},
           "items": [item("panel_popup", "panel_popup", "panels/panel_popup", [10, 50, 40, 200], "nine", 2),
                     item("btn_home", "btn_home", "buttons/btn_home", [20, 220, 24, 24], z=1),
                     item("art_cloth", "art_cloth", "art/art_cloth", [100, 20, 50, 30], z=0,
                          front={"over": "panel_popup", "polygon": [[120, 40], [150, 40], [150, 50], [120, 50]]}),
                     item("icon_home", "icon_home", "icons/icon_home", [24, 224, 16, 16], z=3),
                     item("icon_home_small", "icon_home_small", "icons/icon_home", [60, 224, 40, 40], z=4)],
           "texts": [{"name": "btn_home.label", "text": "HOME", "box": [20, 250, 60, 20], "style": {"font": "Fun.ttf", "size": 18,
                      "color": "#112233"}, "of": "btn_home"},
                     {"name": "text_1", "text": "PAUSE", "box": [50, 10, 80, 30], "style": {"size": 24}, "of": None}],
           "placeholders": [{"name": "placeholder_1", "kind": "ad", "box": [0, 0, 50, 40]}]}
    args = dict(doc=doc, plan=plan, manifest=manifest, masters=masters, images=lambda rel: images[rel].copy(),
                fonts={}, recipes=None)
    args.update(over)
    return args


def test_each_role_takes_one_route_and_nothing_is_traced():
    out = O.build(**fixture())
    assert out["construction"] == {"panel_popup": "smart_object_fallback", "btn_home": "smart_object_fallback",
                                   "art_cloth": "smart_object_by_role", "icon_home": "smart_object_by_role",
                                   "icon_home_small": "smart_object_by_role"}
    assert sorted(out["not_native"]) == ["btn_home", "panel_popup"]          # K9: said plainly
    kinds = {c["op"] for g in out["ops"] for c in ([g] + g.get("children", []))}
    assert kinds <= {"group", "smart", "text"}                               # no path trace, no pixel text
    assert out["placeholders_skipped"] == ["placeholder_1"]                  # S5: the ad slot is not built
    assert out["ops"][0] == {"op": "smart", "name": "backdrop", "asset": "backdrop", "box": [0, 0, 200, 300],
                             "opacity": 100}


def test_a_structural_component_with_a_recipe_is_native_shapes():
    rec = {"size": [24, 24], "layers": [{"name": "face", "shape": "ellipse", "box": [2, 2, 22, 22], "fill": "#F07A2A",
                                         "effects": {"stroke": {"size": 2, "color": "#ffffff"}}}]}
    out = O.build(**fixture(recipes={"btn_home": rec, "panel_popup": {
        "size": [40, 60], "layers": [{"name": "face", "shape": "rect", "box": [0, 0, 40, 60], "radius": 8, "fill": "#FBEBD8"}]}}))
    assert out["construction"]["btn_home"] == "shape" and "btn_home" not in out["not_native"]
    surface = next(o for o in out["ops"] if o.get("name") == "btn_home")["children"][0]
    assert surface["op"] == "group" and surface["children"][0]["box"] == [22.0, 222.0, 42.0, 242.0]   # sprite px -> screen
    assert surface["children"][0]["effects"]["stroke"]["size"] == 2.0
    # a 9-slice keeps its corners: the 8 px radius stays 8 px on a 200 px tall panel, the face fills the box
    face = next(o for o in out["ops"] if o.get("name") == "panel_popup")["children"][0]["children"][0]
    assert face["box"] == [10.0, 50.0, 50.0, 250.0] and face["radius"] == [8.0] * 4


def test_art_is_the_full_resolution_master_trimmed_and_a_nine_slice_is_drawn_at_its_box():
    out = O.build(**fixture())
    assert out["assets"]["art_cloth"].shape[:2] == (56, 96)                 # the master (100x60, cut 2 px), not the 20x12 sprite
    assert out["assets"]["panel_popup__40x200"].shape[:2] == (200, 40)      # 9-sliced to the box, not scaled
    assert out["upscaled"] == [{"component": "icon_home_small", "source": [16, 16], "box": [40, 40]}]   # N5: recorded


def test_a_derived_component_reuses_its_source_image():
    out = O.build(**fixture())
    small = next(o for o in out["ops"] if o.get("name") == "icon_home_small")
    assert small["children"][0]["asset"] == "icon_home"


def test_front_is_a_masked_copy_just_above_its_over_layer():
    out = O.build(**fixture())
    names = [o["name"] for o in out["ops"]]
    front = next(o for o in out["ops"] if o.get("mask_polygon"))
    assert front["asset"] == "art_cloth" and front["mask_polygon"][0] == [120.0, 40.0]
    # the cloth (z 0) lies under the panel (z 2); its front piece is drawn right after the panel
    assert names.index("art_cloth") < names.index("panel_popup") == names.index(front["name"]) - 1
    assert not [p for p in out["problems"] if p["code"] == "FRONT_NOT_BELOW_OVER"]


def test_front_on_a_layer_drawn_above_over_is_reported_not_dropped():
    args = fixture()
    next(i for i in args["doc"]["items"] if i["name"] == "art_cloth")["z"] = 9
    out = O.build(**args)
    assert {"code": "FRONT_NOT_BELOW_OVER", "component": "art_cloth", "over": "panel_popup"} in out["problems"]
    assert not any(o.get("mask_polygon") for o in out["ops"])


def test_text_without_a_kit_font_gets_the_nearest_installed_font_and_stays_live():
    # user 06/12: no kit font -> the nearest installed font, chosen without asking; never a blind Arial
    picks = {"text_1": {"file": "C:/f/Nunito-Black.ttf", "postscript": "Nunito-Black", "score": 0.7, "shared": True}}
    seen = []
    out = O.build(**fixture(match_fonts=lambda texts: seen.extend(t["name"] for t in texts) or picks))
    assert seen == ["text_1"]                                   # only texts without a font of their own
    title = next(o for o in out["ops"] if o.get("name") == "text_1")
    assert title["op"] == "text" and title["font"] == "Nunito-Black"
    assert out["font_substituted"] == {"text_1": picks["text_1"]}
    assert {(p["code"], p["text"]) for p in out["problems"]} == {("FONT_UNREADABLE", "btn_home.label")}
    out = O.build(**fixture(match_fonts=lambda texts: {}))           # nothing found at all: said, not guessed
    assert ("FONT_NOT_FOUND", "text_1") in {(p["code"], p["text"]) for p in out["problems"]}
    assert all(op.get("font") != "ArialMT" for op in out["ops"] if op.get("op") == "text")


def test_text_keeps_its_group():
    out = O.build(**fixture())
    label = next(c for o in out["ops"] if o.get("name") == "btn_home" for c in o["children"] if c["op"] == "text")
    assert label["color"] == [0x11, 0x22, 0x33] and label["center"] == [50.0, 260.0]     # inside its control's group


@pytest.mark.parametrize("name", ["arial.ttf", "arialbd.ttf", "segoeui.ttf"])
def test_postscript_name_is_read_from_the_font_file(name):
    from pathlib import Path

    f = Path("C:/Windows/Fonts") / name
    if not f.is_file():
        pytest.skip("font not on this machine")
    ps = O.postscript_name(f)
    assert ps and " " not in ps and ps.isascii()
    assert O.postscript_name(Path(__file__)) is None


def test_choose_finds_the_font_a_text_was_drawn_with_and_shares_one_per_screen():
    from pathlib import Path

    from PIL import Image, ImageDraw, ImageFont

    from gui.psd import fonts as F

    lib = Path("C:/Windows/Fonts")
    cands = [lib / n for n in ("arial.ttf", "ariblk.ttf", "times.ttf", "cour.ttf", "georgia.ttf") if (lib / n).is_file()]
    if len(cands) < 4 or not (lib / "ariblk.ttf").is_file():
        pytest.skip("Windows fonts not on this machine")

    def demo(text, font):
        f = ImageFont.truetype(str(lib / font), 64)
        img = Image.new("RGB", (60 * len(text), 100), (240, 230, 210))
        ImageDraw.Draw(img).text((10, 10), text, font=f, fill=(0, 90, 170))
        return np.asarray(img)

    texts = [{"name": n, "text": s, "crop": demo(s, "ariblk.ttf"), "color": [0, 90, 170]}
             for n, s in (("a", "PAUSE"), ("b", "RESUME"), ("c", "ON"))]
    got = F.choose(texts, cands, O.postscript_name)
    assert {Path(v["file"]).name for v in got.values()} == {"ariblk.ttf"}
    assert all(v["shared"] for v in got.values())
    ink = F.demo_ink(texts[0]["crop"], [0, 90, 170])
    right = F.score(ink, lib / "ariblk.ttf", "PAUSE")
    assert right > 5 * max(F.score(ink, p, "PAUSE") for p in cands if p.name != "ariblk.ttf")    # far apart
    assert F.choose([{"name": "x", "text": "  ", "crop": demo("A", "arial.ttf"), "color": None}], cands,
                    O.postscript_name) == {}
