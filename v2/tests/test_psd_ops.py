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
    title = next(o for o in out["ops"] if o.get("text") == "PAUSE")
    assert title["name"] == "PAUSE"                             # named by its words (user 08/12)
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


# ------------------------------------------------------------------ structure (user 08/12, point 5 and 6)

def _shop(**over):
    """A panel with two cards in a scroll viewport (the second crosses its edge), a button and an icon in the
    first card, texts on them, and an opaque scene over the whole canvas."""
    images = {"elements/panels/panel.png": rgba(100, 80), "elements/frames/card.png": rgba(30, 50),
              "elements/buttons/btn.png": rgba(20, 8), "elements/icons/coin.png": rgba(8, 8),
              "elements/backgrounds/scene.png": np.full((120, 200, 4), 255, np.uint8),
              "elements/items/ribbon.png": rgba(60, 10)}
    plan = {"components": {"panel": {"role": "panel", "master": {"kind": "generate"}},
                           "card": {"role": "frame", "master": {"kind": "generate"}},
                           "btn": {"role": "button", "master": {"kind": "generate"}},
                           "coin": {"role": "icon", "master": {"kind": "generate"}},
                           "scene": {"role": "background_scene", "master": {"kind": "generate"}},
                           "ribbon": {"role": "item", "master": {"kind": "generate"}}}}
    manifest = {"elements": {e: {"file": f"elements/{e}.png"} for e in
                             ("panels/panel", "frames/card", "buttons/btn", "icons/coin", "backgrounds/scene", "items/ribbon")}}
    vp = [20, 20, 140, 80]

    def item(name, comp, el, box, z, **kw):
        return {"name": name, "component": comp, "element": el, "x": box[0], "y": box[1], "w": box[2], "h": box[3],
                "mode": "fit", "z": z, **kw}
    items = [item("scene", "scene", "backgrounds/scene", [0, 0, 200, 120], 0),
             item("panel", "panel", "panels/panel", [10, 10, 160, 100], 1),
             item("card#1", "card", "frames/card", [30, 25, 40, 70], 2),
             item("card#2", "card", "frames/card", [120, 25, 40, 70], 3, clip_box=vp, clip="viewport"),
             item("btn", "btn", "buttons/btn", [35, 75, 30, 12], 4),
             item("coin", "coin", "icons/coin", [40, 30, 10, 10], 5)]
    doc = {"layout": L, "size": [200, 120], "background": {"kind": "flat", "color": "#8f5126"}, "items": items,
           "masks": [{"name": "viewport", "box": vp}],
           "texts": [{"name": "text_1", "text": "Claim", "box": [37, 77, 26, 8], "style": {"size": 8}, "of": None},
                     {"name": "text_2", "text": "Gold", "box": [32, 50, 30, 10], "style": {"size": 9}, "of": None}]}
    args = dict(doc=doc, plan=plan, manifest=manifest, masters={}, images=lambda rel: images[rel].copy(), fonts={},
                recipes=None)
    args.update(over)
    return args


def _tree(ops):
    out = []
    for op in ops:
        if op["op"] == "group":
            out.append((op["name"], _tree(op["children"])))
        else:
            out.append(op["name"])
    return out


def test_components_texts_and_scrolled_cards_are_nested_as_the_user_builds():
    """User 08/12: text and icons in their component's group, cards in the panel, the scrolled cards in ONE
    group with one mask, text layers named by their words, no hidden background layer."""
    res = O.build(**_shop())
    assert _tree(res["ops"]) == [
        ("scene", ["scene"]),                                                         # no `background` under it
        ("panel", ["panel | chưa native",
                   ("viewport" + O.WRAPPER_SUFFIX, [
                       ("card#1", ["card | chưa native", ("btn", ["btn | chưa native", "Claim"]), ("coin", ["coin"]),
                                   "Gold"]),
                       ("card#2", ["card | chưa native"])])])]
    panel = next(o for o in res["ops"] if o["name"] == "panel")
    vp = next(c for c in panel["children"] if c["name"].startswith("viewport"))
    assert vp["mask_polygon"] and not any(c.get("mask_polygon") for c in vp["children"])       # one mask


def test_nesting_never_changes_what_is_drawn_on_top():
    """An item drawn between a container and a would-be child, over the child and not part of the container,
    keeps the flat order: the child is not moved under it."""
    args = _shop()
    args["doc"]["items"].append({"name": "ribbon", "component": "ribbon", "element": "items/ribbon",
                                 "x": 20, "y": 72, "w": 120, "h": 10, "mode": "fit", "z": 3.5})
    res = O.build(**args)
    assert "btn" in [op["name"] for op in res["ops"]]          # the ribbon covers the button: it stays on top
    assert "ribbon" not in [op["name"] for op in res["ops"]]     # the ribbon itself belongs inside the panel


def test_texts_of_one_style_get_one_font(monkeypatch):
    """User 08/12: two identical badges ("+25%", "+50%") came out in two fonts. Texts with one style are
    chosen together: each would pick another font alone, together they get one."""
    from pathlib import Path

    from gui.psd import fonts as F

    scores = {"a": {"A": 0.90, "B": 0.50}, "b": {"A": 0.50, "B": 0.95}}
    monkeypatch.setattr(F, "demo_ink", lambda crop, color: crop)
    monkeypatch.setattr(F, "score", lambda ink, p, words: scores[ink][p.stem])
    monkeypatch.setattr(F, "_usable", lambda p: 0)
    alone = F.choose([{"name": n, "text": "+25%", "crop": n, "color": None} for n in scores],
                     [Path("A.ttf"), Path("B.ttf")], lambda p: p.stem)
    assert alone["a"]["postscript"] != alone["b"]["postscript"]
    style = ("#FFFFFF", 2, "#AF0005", 25)
    got = F.choose([{"name": n, "text": "+25%", "crop": n, "color": None, "style": style} for n in scores],
                   [Path("A.ttf"), Path("B.ttf")], lambda p: p.stem)
    assert got["a"]["postscript"] == got["b"]["postscript"] and got["a"]["style_group"] == 2
