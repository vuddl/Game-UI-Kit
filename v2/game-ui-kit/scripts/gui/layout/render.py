"""Draw a gui.layout/2 from the kit's sprites, and derive the popup backdrop.

Backdrop (T5 / N13, SX-089..091): the approved parent screen with the policy's
dim colour at the policy's opacity (black, 0.8), applied once, no blur. It is
computed from the approved PNG itself; it is never generated or rebuilt from
sprites. Without a planned backdrop the screen is assembled over ONE flat
colour measured from the approved image outside every component: a neutral
ground that cannot hide a hole or a square cut in a sprite (the approved image
itself is never used as the ground).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from ..gates import _cut_edges as CE
from ..kit import paths
from ..policy import policy as P
from ..sprite import nineslice as NS
from . import text as T

BACKDROP_GATE = "composite.popup_backdrop"


def backdrop(parent: Image.Image) -> Image.Image:
    pol = P.load()
    opacity = float(pol.value(BACKDROP_GATE, "dim_opacity"))
    color = str(pol.value(BACKDROP_GATE, "dim_color")).lstrip("#")
    dim = np.array([int(color[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
    arr = np.asarray(parent.convert("RGB"), dtype=np.float64)
    out = np.round(arr * (1.0 - opacity) + dim * opacity)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def flat_ground(demo: Image.Image, boxes: list[list[float]]) -> str:
    """Median colour of the approved image outside every component box."""
    arr = np.asarray(demo.convert("RGB"))
    free = np.ones(arr.shape[:2], bool)
    for x, y, w, h in boxes:
        free[max(0, int(y)):max(0, int(y + h)), max(0, int(x)):max(0, int(x + w))] = False
    px = arr[free] if free.sum() >= 16 else arr.reshape(-1, 3)
    r, g, b = (int(v) for v in np.median(px, axis=0))
    return f"#{r:02X}{g:02X}{b:02X}"


def _composite(canvas: Image.Image, sprite: Image.Image, x: int, y: int) -> None:
    """alpha_composite at any position (the part outside the canvas is cut)."""
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(canvas.width, x + sprite.width), min(canvas.height, y + sprite.height)
    if x1 <= x0 or y1 <= y0:
        return
    canvas.alpha_composite(sprite.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def clipped(sprite: Image.Image, x: int, y: int, clip_box) -> tuple[Image.Image, int, int]:
    """The part of `sprite` (drawn at x, y) inside `clip_box` [x, y, w, h] (layout coordinates): what
    the game's mask shows of an item in a scroll view. An empty part is a 0-size image."""
    if not clip_box:
        return sprite, x, y
    cx, cy, cw, ch = (float(v) for v in clip_box)
    x0, y0 = max(x, int(round(cx))), max(y, int(round(cy)))
    x1, y1 = min(x + sprite.width, int(round(cx + cw))), min(y + sprite.height, int(round(cy + ch)))
    if x1 <= x0 or y1 <= y0:
        return Image.new("RGBA", (0, 0)), x0, y0
    return sprite.crop((x0 - x, y0 - y, x1 - x, y1 - y)), x0, y0


def _clip_layer(layer: Image.Image, clip_box) -> None:
    """Clear a full-canvas layer outside `clip_box` (the label of a masked item)."""
    cx, cy, cw, ch = (int(round(float(v))) for v in clip_box)
    keep = Image.new("L", layer.size, 0)
    keep.paste(255, (max(0, cx), max(0, cy), min(layer.width, cx + cw), min(layer.height, cy + ch)))
    alpha = np.asarray(layer.getchannel("A"), dtype=np.uint16) * (np.asarray(keep, dtype=np.uint16) // 255)
    layer.putalpha(Image.fromarray(alpha.astype(np.uint8), "L"))


def front_mask(size: tuple[int, int], x: int, y: int, polygon) -> Image.Image:
    """L mask over a sprite drawn at (x, y): 255 inside `polygon` (layout coordinates)."""
    from PIL import ImageDraw

    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon([(float(px) - x, float(py) - y) for px, py in polygon], fill=255)
    return mask


def front_piece(sprite: Image.Image, x: int, y: int, polygon) -> Image.Image:
    """The part of `sprite` (drawn at x, y) inside `polygon`: what a sprite mask shows in front."""
    alpha = np.asarray(sprite.getchannel("A"), dtype=np.uint16)
    keep = np.asarray(front_mask(sprite.size, x, y, polygon), dtype=np.uint16)
    out = sprite.copy()
    out.putalpha(Image.fromarray((alpha * keep // 255).astype(np.uint8), "L"))
    return out


def _sprite_at(img: Image.Image, entry: dict, item: dict) -> tuple[Image.Image, int, int]:
    w, h = int(round(item["w"])), int(round(item["h"]))
    x, y = int(round(item["x"])), int(round(item["y"]))
    ns = entry.get("nine_slice")
    near = int(P.load().runner("layout.native_paste_max_px"))
    if item.get("mode") == "nine" and ns:
        border = {k: int(ns[k]) for k in ("left", "right", "top", "bottom")}
        # an axis that does not stretch keeps the file's size when only the pad to a multiple of 4
        # differs from the box (a 5 px divider is an 8 px file: drawn 8 px high, centred, not squashed)
        if border["left"] == border["right"] == 0 and 0 <= img.width - w <= near:
            x, w = x - (img.width - w) // 2, img.width
        if border["top"] == border["bottom"] == 0 and 0 <= img.height - h <= near:
            y, h = y - (img.height - h) // 2, img.height
        return NS.render(img, border, w, h), x, y
    if 0 <= img.width - w <= near and 0 <= img.height - h <= near:      # only the padding to a multiple of 4 differs
        return img, x - (img.width - w) // 2, y - (img.height - h) // 2
    return img.convert("RGBa").resize((max(1, w), max(1, h)), Image.LANCZOS).convert("RGBA"), x, y


def nearest_fonts(kit: paths.Kit, doc: dict, demo: Image.Image) -> dict[str, dict]:
    """{text name: {"file", "postscript", "score", "shared"}}: for the texts with no font of the kit,
    the installed font nearest the demo, chosen as the PSD chooses it (psd/fonts.choose; user 07/12:
    a live text in Arial lowered the score of the sprite under it). {} when none can be chosen."""
    from ..psd import fonts as F
    from ..psd import ops as O

    rows = []
    arr = np.asarray(demo)
    for t in doc.get("texts") or []:
        style = t.get("style") or {}
        if style.get("font") and kit.path(f"fonts/{Path(str(style['font'])).name}").is_file():
            continue
        x, y, w, h = (int(round(float(v))) for v in t["box"])
        rows.append({"name": t["name"], "text": t["text"], "crop": arr[max(0, y):y + h, max(0, x):x + w],
                     "color": O._rgb(style["color"]) if style.get("color") else None})
    if not rows:
        return {}
    try:
        return F.choose(rows, F.installed(), O.postscript_name)
    except Exception:                       # never stops the assembly: the common substitute is drawn
        return {}


def render(kit: paths.Kit, doc: dict, manifest: dict) -> tuple[Image.Image, dict]:
    """(RGB image of the assembled screen, {"texts": {...}, "missing": [...], "square_sides": [...]}).
    square_sides: [item name, orientation, at, from, to] of each square-cut side of a sprite as drawn
    (_cut_edges.placed_square_sides): what can make a CUT_EDGE real."""
    W, H = (int(v) for v in doc["size"])
    bg = doc.get("background") or {}
    if bg.get("kind") == "backdrop":
        with Image.open(kit.path(bg["file"])) as im:
            canvas = im.convert("RGBA")
    else:
        canvas = Image.new("RGBA", (W, H), bg.get("color") or "#000000")
    info: dict = {"texts": {}, "missing": [], "square_sides": []}
    cache: dict[str, Image.Image] = {}
    drawn: dict[str, tuple[Image.Image, int, int]] = {}
    order = sorted(doc["items"], key=lambda i: i.get("z", 0))
    fronts = [i for i in order if isinstance(i.get("front"), dict)]
    last_of = {i["component"]: i["name"] for i in order}          # `over` is drawn: its last placement
    for item in order:
        entry = manifest["elements"].get(item["element"])
        if entry is None or not kit.path(entry["file"]).is_file():
            info["missing"].append(item["name"])
            continue
        if item["element"] not in cache:
            with Image.open(kit.path(entry["file"])) as im:
                cache[item["element"]] = im.convert("RGBA")
        sprite, x, y = clipped(*_sprite_at(cache[item["element"]], entry, item), item.get("clip_box"))
        if sprite.width and sprite.height:           # all of it outside its mask: nothing shows
            _composite(canvas, sprite, x, y)
            drawn[item["name"]] = (sprite, x, y)
            info["square_sides"] += [[item["name"], *sd] for sd in
                                     CE.placed_square_sides(np.asarray(sprite.getchannel("A")), x, y)]
        for f in fronts:              # the part of a layer below that shows IN FRONT of this one (a mask)
            if f["front"].get("over") == item.get("component") and last_of.get(item["component"]) == item["name"] \
                    and f["name"] in drawn:
                _composite(canvas, front_piece(*drawn[f["name"]], f["front"]["polygon"]), *drawn[f["name"]][1:])
    if doc.get("texts"):
        with Image.open(kit.path(doc["target"]["path"])) as im:
            demo = im.convert("RGB")
        nearest = nearest_fonts(kit, doc, demo)
        for t in doc["texts"]:
            style = dict(t.get("style") or {})
            x, y, w, h = t["box"]
            if not style.get("color"):
                style["color"] = T.auto_color(demo.crop((max(0, int(x)), max(0, int(y)), min(W, int(x + w)),
                                                         min(H, int(y + h)))))
            font = kit.path(f"fonts/{Path(str(style['font'])).name}") if style.get("font") else None
            owner = next((i for i in doc.get("items") or [] if i.get("name") == t.get("of")), {})
            layer, got = T.draw((W, H), t["text"], t["box"], style, font, owner.get("role") or t.get("name"),
                                (nearest.get(t["name"]) or {}).get("file"))
            if owner.get("clip_box"):
                _clip_layer(layer, owner["clip_box"])
            canvas.alpha_composite(layer)
            info["texts"][t["name"]] = got
    return canvas.convert("RGB"), info
