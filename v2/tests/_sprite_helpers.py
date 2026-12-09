"""Helpers for the slice 5-6 tests: a SMALL sample kit drawn with PIL.

Two approved screens of 400x600: `home` (a button and a coin on a flat scene)
and the popup `pause` opened from it (the parent dimmed by black 0.8, a panel,
two buttons, a slider made of track + fill + thumb, a close icon, a coin, a
title). The "generated" images are drawn here too, on the key colour the
request asks for, with the same shapes as the demo — so a correct pipeline
reproduces the demo, and every defect a test injects (an opaque plate behind an
icon, a square crop, another colour) is the only difference.

The "model" of these tests does what commands/export.md tells it: call
`export next`, do the ONE thing the action says, call the hand-in command.
The "user" presses buttons over HTTP (_export_helpers), never through the CLI.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from _export_helpers import review_in_process, run, send_form_in_process, write_draft

W, H = 400, 600
SCENE = (60, 90, 150)
INK = (24, 26, 34)


# --------------------------------------------------------------------- shapes

def shape(name: str, w: int, h: int, variant: str = ""):
    """One component drawn at w x h on transparent, hard edges. `variant`: "" (as in the demo),
    "plate" (an opaque square behind it: a square crop), "redrawn" (the coin drawn again with another
    inner drawing, cleanly cut out: far from the demo, M8), "tint" (the same drawing in a greener
    gold: same structure, mean colour off by about dE 8, the review band)."""
    from PIL import Image, ImageDraw

    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if variant == "plate":                                   # the component with a rectangle of "screen" around it
        d.rectangle([0, 0, w - 1, h - 1], fill=(250, 250, 250, 255))
        inner = shape(name, w - 2 * (w // 8), h - 2 * (h // 8))
        im.alpha_composite(inner, (w // 8, h // 8))
        return im
    if name == "panel_popup":
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=24, fill=(240, 228, 205), outline=INK, width=4)
        d.rounded_rectangle([4, 4, w - 5, 30], radius=20, fill=(120, 84, 60))           # the header band
        d.rectangle([4, 20, w - 5, 30], fill=(120, 84, 60))
    elif name == "btn_green":
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=14, fill=(30, 190, 140), outline=(16, 70, 54), width=3)
        d.rounded_rectangle([3, h // 2, w - 4, h - 4], radius=11, fill=(18, 120, 90))   # the darker lower half
    elif name == "bar_track":
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(70, 62, 52), outline=INK, width=2)
        d.ellipse([3, 3, h - 4, h - 4], fill=(230, 220, 200))                          # a light stud at the left end
    elif name == "bar_fill":
        d.rectangle([0, 0, w - 1, h - 1], fill=(250, 208, 40))
        d.polygon([(0, 0), (6, 0), (0, h // 2)], fill=(0, 0, 0, 0))
        d.polygon([(w - 1, 0), (w - 7, 0), (w - 1, h // 2)], fill=(0, 0, 0, 0))
        d.rectangle([w - 8, 4, w - 3, h - 1], fill=(160, 110, 10))                      # a dark tip at the right end
    elif name == "bar_thumb":
        d.polygon([(w // 2, 0), (w - 1, h // 2), (w // 2, h - 1), (0, h // 2)], fill=(40, 130, 240), outline=INK)
        d.ellipse([w // 2 - 5, h // 2 - 5, w // 2 + 5, h // 2 + 5], fill=(230, 240, 255))
    elif name == "icon_close":
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=max(6, w // 5), fill=(220, 60, 60), outline=INK, width=max(2, w // 16))
        d.line([w // 4, h // 4, w - 1 - w // 4, h - 1 - h // 4], fill=(255, 240, 240), width=max(5, w // 6))
        d.line([w // 4, h - 1 - h // 4, w - 1 - w // 4, h // 4], fill=(255, 240, 240), width=max(5, w // 6))
    elif name == "icon_coin":
        gold, shade = ((225, 210, 20), (130, 110, 5)) if variant == "tint" else ((245, 200, 40), (150, 100, 10))
        d.ellipse([0, 0, w - 1, h - 1], fill=gold, outline=shade, width=3)
        if variant == "redrawn":                             # the same coin drawn again by another hand (M8): clean
            d.ellipse([w // 4, h // 4, w - 1 - w // 4, h - 1 - h // 4], fill=shade)     # cut-out, other inner drawing
            d.ellipse([w // 2 - 4, h // 2 - 4, w // 2 + 4, h // 2 + 4], fill=gold)      # (round shapes: no straight edge)
        else:
            d.pieslice([5, 5, w - 6, h - 6], 20, 200, fill=shade)                       # the shaded lower half
    else:
        raise KeyError(name)
    return im


def _text(canvas, text: str, box, color="#FFFFFF"):
    from gui.layout import text as T

    layer, _ = T.draw(canvas.size, text, box, {"color": color})
    canvas.alpha_composite(layer)


def _png(im) -> bytes:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


# name -> placements [x, y, w, h, label?] per screen
HOME = {"icon_coin": [[20, 20, 40, 40]], "btn_green": [[100, 500, 200, 56, "PLAY"]]}
PAUSE = {"panel_popup": [[40, 120, 320, 360]],
         "icon_close": [[316, 132, 32, 32]],
         "icon_coin": [[64, 204, 40, 40]],
         "bar_track": [[120, 214, 200, 20]],
         "bar_fill": [[120, 214, 120, 20]],
         "bar_thumb": [[224, 208, 32, 32]],
         "btn_green": [[70, 330, 260, 56, "RESUME"], [120, 404, 160, 56, "QUIT"]]}
PAUSE_TITLE = {"box": [120, 140, 160, 40], "text": "PAUSED", "color": "#3A2A1A"}


def _screen(ground, placements: dict, title: dict | None = None):
    for name, boxes in placements.items():
        for b in boxes:
            x, y, w, h = b[:4]
            ground.alpha_composite(shape(name, w, h), (x, y))
            if len(b) > 4:
                _text(ground, b[4], [x, y, w, h])
    if title:
        _text(ground, title["text"], title["box"], title["color"])
    return ground


def home_image():
    from PIL import Image

    return _screen(Image.new("RGBA", (W, H), SCENE + (255,)), HOME)


def home_png() -> bytes:
    return _png(home_image().convert("RGB"))


def pause_png() -> bytes:
    """The popup over its parent: the home screen x 0.2 (black 0.8, no blur), then the popup."""
    import numpy as np
    from PIL import Image

    parent = np.asarray(home_image().convert("RGB"), dtype=np.float64)
    ground = Image.fromarray(np.round(parent * 0.2).astype(np.uint8), "RGB").convert("RGBA")
    return _png(_screen(ground, PAUSE, PAUSE_TITLE).convert("RGB"))


TINY_SIZE = {"btn_green": (120, 56)}


def _tiny_boxes(names) -> dict[str, list[int]]:
    x, out = 30, {}
    for name in names:
        w, h = TINY_SIZE.get(name, (40, 40))
        out[name] = [x, 100 - h // 2, w, h]
        x += w + 30
    return out


def tiny_png(names=("icon_coin",), ground=(46, 52, 70)) -> bytes:
    """A 240x200 screen with the given components in a row (the K8 / Đ6 / review tests)."""
    from PIL import Image

    im = Image.new("RGBA", (240, 200), ground + (255,))
    for name, (x, y, w, h) in _tiny_boxes(names).items():
        im.alpha_composite(shape(name, w, h), (x, y))
    return _png(im.convert("RGB"))


# ----------------------------------------------------------------------- plans

def _comp(role, family, parts, places, export, layer="screen", axes="", sheet="s1", text="none"):
    return {"role": role, "layer": layer, "family": family, "parts": parts,
            "master": {"kind": "generate", "sheet": sheet},
            "stretchable": {"axes": axes, "reason": "co theo nội dung" if axes else ""},
            "construction": "smart_object_by_role" if role in ("icon", "item", "art", "lettering") else "shape",
            "states": ["normal"], "text": text, "placements": places, "export_size": export}


def _places(layout: str, boxes: list) -> list[dict]:
    return [dict({"layout": layout, "box": b[:4]}, **({"label": b[4], "label_style": {"color": "#FFFFFF"}}
                                                       if len(b) > 4 else {})) for b in boxes]


def two_screen_plan(home="home__v1", pause="pause__v1") -> dict:
    """The plan of the sample kit: the coin and the green button are shared (layer base), the
    backdrop of the popup is derived from the home screen, text is live."""
    comps = {
        "backdrop_pause": {**_comp("backdrop", "backgrounds", ["background"], _places(pause, [[0, 0, W, H]]), [W, H]),
                           "master": {"kind": "derived", "parent_layout": home}},
        "panel_popup": _comp("panel", "panels", ["frame", "surface"], _places(pause, PAUSE["panel_popup"]), [96, 96], axes="xy"),
        "btn_green": _comp("button", "buttons", ["frame", "surface"],
                           _places(home, HOME["btn_green"]) + _places(pause, PAUSE["btn_green"]), [96, 56],
                           layer="base", axes="x", text="live"),
        "icon_close": _comp("icon", "icons", ["icon"], _places(pause, PAUSE["icon_close"]), [32, 32]),
        "icon_coin": _comp("icon", "icons", ["icon"], _places(home, HOME["icon_coin"]) + _places(pause, PAUSE["icon_coin"]),
                           [40, 40], layer="base"),
        "bar_track": _comp("bar", "bars", ["track"], _places(pause, PAUSE["bar_track"]), [64, 20], axes="x"),
        "bar_fill": _comp("bar", "bars", ["fill"], _places(pause, PAUSE["bar_fill"]), [64, 20], axes="x"),
        "bar_thumb": _comp("bar", "bars", ["thumb"], _places(pause, PAUSE["bar_thumb"]), [32, 32]),
    }
    gen = [c for c in comps if c != "backdrop_pause"]
    return {"schema": "gui.plan/2", "components": comps,
            "texts": [{"layout": pause, **PAUSE_TITLE}],
            "sheets": {"s1": {"components": gen, "image_gen": 2}}, "image_gen_total": 2}


def tiny_plan(layouts: dict[str, list[str]]) -> dict:
    """{layout: [component names]} on tiny_png screens; a component on two screens is layer base.
    Everything is a fixed sprite (the button too: no 9-slice in these tests)."""
    comps = {}
    for layout, names in layouts.items():
        for name, box in _tiny_boxes(names).items():
            if name == "btn_green":
                c = comps.setdefault(name, _comp("button", "buttons", ["frame", "surface"], [], [box[2], box[3]]))
            else:
                c = comps.setdefault(name, _comp("icon", "icons", ["icon"], [], [40, 40]))
            c["placements"].append({"layout": layout, "box": box})
    for c in comps.values():
        if len({p["layout"] for p in c["placements"]}) > 1:
            c["layer"] = "base"
    return {"schema": "gui.plan/2", "components": comps, "texts": [],
            "sheets": {"s1": {"components": list(comps), "image_gen": 1}}, "image_gen_total": 1}


# ------------------------------------------------------------- the "image_gen"

def gen_image(request: dict, variants: dict[str, str] | None = None, scale: float = 1.0, extra_blob: bool = False) -> bytes:
    """What image_gen would return for a request: the expected elements in reading order on the
    key colour, each at its largest placement (x scale). `variants`: {component: "plate" | "tint"}."""
    from PIL import Image

    variants = variants or {}
    key = tuple(int(request["key_color"][i:i + 2], 16) for i in (1, 3, 5))
    cells = [(name, [round(v * scale) for v in request["expect"]["cells"][name]["min_size"]])
             for name in request["expect"]["names"]]
    gap = 64
    width = max(640, sum(w for _, (w, _) in cells) + gap * (len(cells) + 1))
    height = max(h for _, (_, h) in cells) + 2 * gap + (120 if extra_blob else 0)
    sheet = Image.new("RGBA", (width, height), key + (255,))
    x = gap
    for name, (w, h) in cells:
        sheet.alpha_composite(shape(name, w, h, variants.get(name, "")), (x, gap))
        x += w + gap
    if extra_blob:
        sheet.alpha_composite(shape("icon_close", 40, 40), (gap, height - 90))
    return _png(sheet.convert("RGB"))


# -------------------------------------------------------------------- driving

def K(kit):
    return ("--kit", kit.root)


def next_(kit):
    return run("export", "next", *K(kit))


def start(kit, images: dict[str, bytes], plan_for, formats=("sprites_png",), reserve: int | None = None,
          extra: dict | None = None) -> dict:
    """begin -> the user sends the form -> prepare -> plan handed in -> the user approves it.
    `plan_for(layouts)` gets the layout stems in form order. Returns the first production action.
    `reserve`: the spare images the user allows on the plan page (None: the proposed default)."""
    k = K(kit)
    assert run("export", "begin", *k)[1] == 0
    send_form_in_process(kit, images, formats=formats, extra=extra)
    assert next_(kit)[0]["action"] == "run"
    assert run("export", "prepare", *k)[1] == 0
    payload, code = next_(kit)
    assert (code, payload["action"]) == (4, "author"), payload
    layouts = [t["layout"] for t in payload["targets"]]
    payload, code = run("export", "plan", "--from", write_draft(kit, plan_for(layouts)), *k)
    assert code == 0, payload
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "plan_review",
                      inputs={"Tổng quan": {"retry_reserve": reserve}} if reserve is not None else None)
    return next_(kit)[0]


def hand_in(kit, action: dict, tmp: Path, **gen) -> tuple[dict, int]:
    """The model's part of a `generate` action: "generate" the image and hand it in."""
    assert action["action"] == "generate", action
    request = json.loads(Path(action["request_file"]).read_text(encoding="utf-8"))
    assert request["expect"] == action["expect"] and all(Path(r["path"]).is_file() for r in action["references"])
    tmp.mkdir(parents=True, exist_ok=True)
    out = tmp / f"{action['request']}.png"
    out.write_bytes(gen_image(request, **gen))
    return run("export", "add-image", "--request", action["request"], "--file", out, *K(kit))


def generate_all(kit, action: dict, tmp: Path, variants: dict | None = None) -> dict:
    """Answer every `generate` action in a row; returns the first action that is not one."""
    for _ in range(12):
        if action["action"] != "generate":
            return action
        payload, code = hand_in(kit, action, tmp, variants=variants)
        assert code == 0, payload
        action = next_(kit)[0]
    raise AssertionError("too many generate actions")


def made_whole(im, fill_color=None):
    """A stand-in for an element drawn WHOLE (M9): the shape of `im` (PIL RGBA) with every notch and
    bite of its outline filled up to its convex hull, each filled pixel taking the colour of the
    nearest pixel of the shape (or `fill_color`, one opaque colour, when the colours at the cut are
    close to a key colour). What image_gen is asked for when the element lies under another one;
    the fixtures cut from a demo only hold the part that was visible."""
    import cv2
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    arr = np.asarray(im.convert("RGBA")).copy()
    shape = arr[..., 3] >= 128
    hull = np.zeros(shape.shape, np.uint8)
    cv2.fillConvexPoly(hull, cv2.convexHull(cv2.findNonZero(shape.astype(np.uint8))), 1)
    fill = hull.astype(bool) & ~shape
    # the soft contour the cut left next to a filled part is drawn over too (a half-transparent rim inside
    # the object would be read as background showing through)
    fill = ndimage.binary_dilation(fill, iterations=3) & hull.astype(bool) & (arr[..., 3] < 250) | fill
    _, (iy, ix) = ndimage.distance_transform_edt(~(shape & ~fill), return_indices=True)
    arr[fill, :3] = arr[iy[fill], ix[fill], :3] if fill_color is None else fill_color
    arr[fill, 3] = 255
    # the colour under the transparent pixels is the colour of the nearest opaque one (a resize must
    # not mix whatever the file kept there into the new edge)
    solid = arr[..., 3] >= 128
    _, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
    clear = arr[..., 3] == 0
    arr[clear, :3] = arr[iy[clear], ix[clear], :3]
    return Image.fromarray(arr, "RGBA")



def before_families(monkeypatch) -> None:
    """A replay of a run made before the family rule (user 08/12, VARIANT_NOT_DECLARED): its plan, written then,
    plans the AS94 Pause buttons and tracks as separate drawings. The replay checks other behaviour, so it runs
    without that one check; the rule itself is tested in test_plan_fix.py."""
    from gui.gates import data_export as DX

    monkeypatch.setattr(DX, "_variants_not_declared", lambda *a, **k: None)
