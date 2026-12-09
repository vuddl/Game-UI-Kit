"""Shape recipes: how to rebuild one sprite in Photoshop from editable shapes and layer effects.

A recipe lives at <kit>/recipes/<component>.json and lists layers bottom to top (ported from
the v1 skill's psd_recipe.py, unchanged in format and drawing):

    {"element": "frames/frame_activity", "size": [240, 240],
     "effects": {...},                       # optional, on the element's own group
     "layers": [
       {"name": "fill_rectangle", "shape": "rect", "box": [0, 0, 240, 240], "radius": 40,
        "fill": {"gradient": [["#f2d9a6", 0], ["#fff6de", 100]], "angle": 90},
        "effects": {"bevel": {"size": 10, "depth": 120}}},
       {"group": "stroke", "effects": {"bevel": {"size": 4}}, "layers": [
         {"name": "stroke_rectangle", "shape": "rect", "box": [0, 0, 240, 240], "radius": 40,
          "fill": "#ffffff", "fill_opacity": 0, "effects": {"stroke": {"size": 8, "color": "#2ec4d6"}}}]},
       {"name": "highlight_top_left", "shape": "ellipse", "box": [20, 14, 90, 40], "fill":
        {"gradient": [["#ffffff", 0, 0], ["#ffffff", 100, 90]], "angle": 90}, "clip": true}
     ]}

Coordinates are pixels of the sprite at its native size. The renderer here approximates Photoshop
closely enough to compare with the source; Photoshop itself draws the final file.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter

SHAPES = {"rect", "ellipse", "path"}
EFFECTS = {"stroke", "bevel", "drop_shadow", "inner_shadow", "outer_glow", "inner_glow", "gradient_overlay", "color_overlay"}
# Photoshop lets a layer carry several of these (the "+" in the Layer Style dialog): a recipe gives a list, the
# first item on top as in that dialog. The user's own files stack 2-3 hard Inner Shadows on one shape (08/12).
MULTI_EFFECTS = {"stroke", "drop_shadow", "inner_shadow", "gradient_overlay", "color_overlay"}
BLENDS = {"normal", "multiply", "screen", "overlay", "soft_light", "hard_light", "color_dodge", "color_burn",
          "darken", "lighten", "linear_dodge", "linear_burn"}
LAYER_KEYS = {"name", "shape", "box", "radius", "points", "subpaths", "fill", "fill_opacity", "opacity", "blend",
              "clip", "effects", "hidden", "mask"}
GROUP_KEYS = {"group", "layers", "effects", "opacity", "blend", "hidden", "mask"}
# A pattern (checker, stripes, dots) drawn once as a Smart Object, then blended, clipped, masked and tinted: the
# user's checker is one texture Smart Object in Overlay, clipped to the body, faded by a gradient mask, the SAME
# texture reused on card and popup and tinted with a Color Overlay (08/12). Never dozens of tiny shapes.
TEXTURES = {"checker", "stripes", "dots"}
TEXTURE_KEYS = {"name", "texture", "box", "cell", "colors", "angle", "blend", "opacity", "clip", "mask", "tint", "hidden"}
SS = 2  # supersampling for the preview render


# ---------- validation ----------

def check_recipe(recipe: dict) -> list[str]:
    """Return problems with a recipe, empty when it is valid."""
    problems = []
    if not isinstance(recipe.get("size"), list) or len(recipe["size"]) != 2:
        problems.append('"size" must be [width, height] of the sprite')
    if not isinstance(recipe.get("layers"), list) or not recipe["layers"]:
        problems.append('"layers" must be a non-empty list')
        return problems
    problems += check_effects(recipe.get("effects"), "recipe")

    def walk(layers, where):
        for i, layer in enumerate(layers):
            at = f"{where}[{i}]"
            problems.extend(check_mask(layer.get("mask"), at))
            if "group" in layer:
                extra = set(layer) - GROUP_KEYS
                if extra:
                    problems.append(f"{at}: unknown group keys {sorted(extra)}")
                problems.extend(check_effects(layer.get("effects"), at))
                walk(layer.get("layers") or [], f"{at}.{layer['group']}")
                continue
            if "texture" in layer:
                extra = set(layer) - TEXTURE_KEYS
                if extra:
                    problems.append(f"{at}: unknown texture keys {sorted(extra)}")
                if layer["texture"] not in TEXTURES:
                    problems.append(f"{at}: texture must be one of {sorted(TEXTURES)}")
                if not (isinstance(layer.get("box"), list) and len(layer["box"]) == 4):
                    problems.append(f"{at}: texture needs box [x0, y0, x1, y1]")
                if not (isinstance(layer.get("cell"), (int, float)) and layer["cell"] >= 2):
                    problems.append(f"{at}: texture needs cell (pixels, at least 2)")
                cols = layer.get("colors")
                if not (isinstance(cols, list) and 1 <= len(cols) <= 2):
                    problems.append(f'{at}: texture colors is ["#rrggbb"] or ["#rrggbb", "#rrggbb" | "transparent"]')
                else:
                    for c in cols:
                        if c != "transparent":
                            try:
                                rgb(c)
                            except ValueError:
                                problems.append(f"{at}: texture color {c!r} is not a color")
                if layer.get("blend", "normal") not in BLENDS:
                    problems.append(f"{at}: blend must be one of {sorted(BLENDS)}")
                continue
            extra = set(layer) - LAYER_KEYS
            if extra:
                problems.append(f"{at}: unknown keys {sorted(extra)}")
            if layer.get("shape") not in SHAPES:
                problems.append(f"{at}: shape must be one of {sorted(SHAPES)}")
            elif layer["shape"] in ("rect", "ellipse") and not (isinstance(layer.get("box"), list) and len(layer["box"]) == 4):
                problems.append(f"{at}: {layer['shape']} needs box [x0, y0, x1, y1]")
            elif layer["shape"] == "path" and not (layer.get("points") or layer.get("subpaths")):
                problems.append(f"{at}: path needs points or subpaths")
            if layer.get("blend", "normal") not in BLENDS:
                problems.append(f"{at}: blend must be one of {sorted(BLENDS)}")
            try:
                parse_fill(layer.get("fill"))
            except ValueError as exc:
                problems.append(f"{at}: {exc}")
            problems.extend(check_effects(layer.get("effects"), at))
    walk(recipe["layers"], "layers")
    return problems


def check_effects(effects, where) -> list[str]:
    if not effects:
        return []
    if not isinstance(effects, dict):
        return [f"{where}: effects must be an object"]
    unknown = set(effects) - EFFECTS
    if unknown:
        return [f"{where}: unknown effects {sorted(unknown)}, use {sorted(EFFECTS)}"]
    problems = []
    for key, fx in effects.items():
        if isinstance(fx, list):
            if key not in MULTI_EFFECTS:
                problems.append(f"{where}: {key} takes one object; a list is allowed for {sorted(MULTI_EFFECTS)}")
            elif not fx or not all(isinstance(x, dict) for x in fx):
                problems.append(f"{where}: {key} list must hold objects")
        elif not isinstance(fx, dict):
            problems.append(f"{where}: {key} must be an object")
    return problems


def check_mask(mask, where) -> list[str]:
    """A layer mask: {"gradient": [[opacity 0-100, position 0-100], ...], "angle": 90}; white (100) shows."""
    if mask is None:
        return []
    stops = mask.get("gradient") if isinstance(mask, dict) else None
    if not (isinstance(stops, list) and len(stops) >= 2 and all(
            isinstance(x, list) and len(x) == 2 and all(isinstance(v, (int, float)) for v in x) for x in stops)):
        return [f'{where}: mask is {{"gradient": [[opacity, position], ...], "angle": 90}} (opacity 100 = shown)']
    return []


def mask_alpha(mask: dict | None, size, box) -> np.ndarray | float:
    """The layer mask as a float (0-1) image over the canvas: the gradient runs across `box`."""
    if not mask:
        return 1.0
    stops = [((255, 255, 255), float(pos), float(op)) for op, pos in mask["gradient"]]
    return gradient_image(sorted(stops, key=lambda x: x[1]), float(mask.get("angle", 90)), size, box)[..., 3]


def texture_image(layer: dict, size, scale: float) -> np.ndarray:
    """A pattern inside its box as float RGBA, before blend, clip and mask."""
    w, h = size
    x0, y0, x1, y1 = [v * scale for v in layer["box"]]
    cell = float(layer["cell"]) * scale
    cols = layer["colors"]
    a = None if cols[0] == "transparent" else np.array(rgb(cols[0])) / 255
    b = None if len(cols) < 2 or cols[1] == "transparent" else np.array(rgb(cols[1])) / 255
    ys, xs = np.mgrid[0:h, 0:w].astype(float) + 0.5
    u, v = xs - x0, ys - y0
    kind = layer["texture"]
    if kind == "checker":
        # Shop run 09/12: the gold bar's checker at 45° (a diamond dither on the demo) was drawn square
        rad = math.radians(float(layer.get("angle", 0)))
        ru, rv = u * math.cos(rad) + v * math.sin(rad), -u * math.sin(rad) + v * math.cos(rad)
        first = ((np.floor(ru / cell) + np.floor(rv / cell)) % 2) == 0
    elif kind == "stripes":
        rad = math.radians(float(layer.get("angle", 45)))
        first = (np.floor((u * math.cos(rad) + v * math.sin(rad)) / cell) % 2) == 0
    else:
        cu, cv = (u % cell) - cell / 2, (v % cell) - cell / 2
        first = cu * cu + cv * cv <= (cell * 0.3) ** 2
    out = np.zeros((h, w, 4))
    for which, col in ((first, a), (~first, b)):
        if col is not None:
            out[which, :3] = col
            out[which, 3] = 1
    inside = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    out[..., 3] *= inside
    if layer.get("tint"):
        out[..., :3] = np.array(rgb(layer["tint"])) / 255           # a Color Overlay on the Smart Object
    return out


def fx_list(effects: dict | None, key: str) -> list[dict]:
    """The enabled instances of one effect, BOTTOM first (a recipe lists them top first)."""
    fx = (effects or {}).get(key)
    items = fx if isinstance(fx, list) else [fx] if fx else []
    return [x for x in reversed(items) if isinstance(x, dict) and x.get("enabled") is not False]


# ---------- colors and fills ----------

def rgb(value, default="#ffffff") -> tuple[int, int, int]:
    return tuple(ImageColor.getrgb(value or default)[:3])


def parse_fill(fill):
    """Return ('solid', rgb) or ('gradient', [(rgb, position, opacity)], angle)."""
    if fill is None:
        return ("solid", (255, 255, 255))
    if isinstance(fill, str):
        try:
            return ("solid", rgb(fill))
        except ValueError:
            raise ValueError(f"fill {fill!r} is not a color")
    if isinstance(fill, dict) and isinstance(fill.get("gradient"), list) and len(fill["gradient"]) >= 2:
        stops = []
        for stop in fill["gradient"]:
            if not isinstance(stop, list) or len(stop) < 2:
                raise ValueError("gradient stops are [color, position 0-100] or [color, position, opacity]")
            stops.append((rgb(stop[0]), float(stop[1]), float(stop[2]) if len(stop) > 2 else 100.0))
        return ("gradient", sorted(stops, key=lambda s: s[1]), float(fill.get("angle", 90)))
    raise ValueError('fill must be "#rrggbb" or {"gradient": [[color, position], ...], "angle": 90}')


def gradient_image(stops, angle: float, size: tuple[int, int], box=None) -> np.ndarray:
    """Linear gradient as float RGBA (0-1). Angle as in Photoshop: 90 runs from the bottom (first stop) to the top."""
    w, h = size
    x0, y0, x1, y1 = box or (0, 0, w, h)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rad = math.radians(angle)
    dx, dy = math.cos(rad), -math.sin(rad)
    half = abs((x1 - x0) / 2 * dx) + abs((y1 - y0) / 2 * dy) or 1
    ys, xs = np.mgrid[0:h, 0:w].astype(float) + 0.5
    t = np.clip((((xs - cx) * dx + (ys - cy) * dy) / half + 1) / 2 * 100, 0, 100)
    positions = [s[1] for s in stops]
    out = np.zeros((h, w, 4))
    for channel in range(3):
        out[..., channel] = np.interp(t, positions, [s[0][channel] / 255 for s in stops])
    out[..., 3] = np.interp(t, positions, [s[2] / 100 for s in stops])
    return out


def fill_image(fill, size, box) -> np.ndarray:
    kind = parse_fill(fill)
    if kind[0] == "solid":
        out = np.zeros((size[1], size[0], 4))
        out[..., :3] = np.array(kind[1]) / 255
        out[..., 3] = 1
        return out
    return gradient_image(kind[1], kind[2], size, box)


# ---------- masks ----------

def shape_mask(layer: dict, size: tuple[int, int], scale: float = SS) -> np.ndarray:
    """The layer's shape as a float mask (0-1) at size, with geometry multiplied by scale."""
    w, h = size
    image = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(image)
    kind = layer["shape"]
    if kind in ("rect", "ellipse"):
        x0, y0, x1, y1 = [v * scale for v in layer["box"]]
        if kind == "ellipse":
            draw.ellipse([x0, y0, x1 - 1, y1 - 1], fill=255)
        else:
            radius = layer.get("radius", 0)
            radius = max(radius) if isinstance(radius, list) else radius
            radius = min(radius * scale, (x1 - x0) / 2, (y1 - y0) / 2)
            draw.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=radius, fill=255)
    else:
        loops = layer.get("subpaths") or [layer["points"]]
        mask = Image.new("1", (w, h), 0)
        for loop in loops:
            piece = Image.new("1", (w, h), 0)
            ImageDraw.Draw(piece).polygon([(x * scale, y * scale) for x, y in loop], fill=1)
            mask = ImageChops.logical_xor(mask, piece)
        image = mask.convert("L")
    return np.asarray(image).astype(float) / 255


def box_blur(a: np.ndarray, width: int, axis: int) -> np.ndarray:
    """Mean over a window of this odd width along one axis, treating outside as empty."""
    half = width // 2
    pad = [(0, 0), (0, 0)]
    pad[axis] = (half + 1, half)
    c = np.cumsum(np.pad(a, pad), axis=axis)
    n = a.shape[axis]
    hi = np.take(c, np.arange(width, width + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return (hi - lo) / width


def blur(mask: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian-like blur in floating point: three box passes per axis."""
    if sigma <= 0.3:
        return mask
    width = max(3, int(round(math.sqrt(4 * sigma * sigma + 1))) | 1)
    out = mask.astype(float)
    for axis in (0, 1):
        for _ in range(3):
            out = box_blur(out, width, axis)
    return out


def grow(mask: np.ndarray, pixels: float) -> np.ndarray:
    """Dilate (positive) or erode (negative) a mask by about this many pixels, with round corners like Photoshop."""
    if abs(pixels) < 0.5:
        return mask
    sigma = abs(pixels) / 2
    soft = blur(mask, sigma)
    # A blurred straight edge reaches 2.3% two sigmas outside it and 97.7% two sigmas inside.
    threshold = 0.023 if pixels > 0 else 0.977
    slope = 0.054 / sigma  # how fast the blurred edge changes per pixel at that point
    return np.clip((soft - threshold) / slope + 0.5, 0, 1)


def shift(mask: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """Move a mask by (dx, dy) pixels; what moves in from outside is empty."""
    image = Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8))
    moved = image.transform(image.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR)
    return np.asarray(moved).astype(float) / 255


def light_vector(angle: float) -> tuple[float, float]:
    rad = math.radians(angle)
    return math.cos(rad), -math.sin(rad)


# ---------- compositing ----------

def over(dst: np.ndarray, src: np.ndarray) -> np.ndarray:
    """Source-over in straight alpha, float RGBA."""
    sa, da = src[..., 3:4], dst[..., 3:4]
    out_a = sa + da * (1 - sa)
    safe = np.where(out_a > 1e-6, out_a, 1)
    rgb_ = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / safe
    return np.concatenate([rgb_, out_a], axis=-1)


def blend_rgb(base: np.ndarray, top: np.ndarray, mode: str) -> np.ndarray:
    if mode == "multiply":
        return base * top
    if mode == "screen":
        return 1 - (1 - base) * (1 - top)
    if mode == "overlay":
        return np.where(base < 0.5, 2 * base * top, 1 - 2 * (1 - base) * (1 - top))
    if mode == "soft_light":
        return (1 - 2 * top) * base ** 2 + 2 * top * base
    if mode == "hard_light":
        return np.where(top < 0.5, 2 * base * top, 1 - 2 * (1 - base) * (1 - top))
    if mode == "darken":
        return np.minimum(base, top)
    if mode == "lighten":
        return np.maximum(base, top)
    if mode == "linear_dodge":
        return np.clip(base + top, 0, 1)
    if mode == "linear_burn":
        return np.clip(base + top - 1, 0, 1)
    if mode == "color_dodge":
        return np.clip(base / np.maximum(1e-3, 1 - top), 0, 1)
    if mode == "color_burn":
        return 1 - np.clip((1 - base) / np.maximum(1e-3, top), 0, 1)
    return top


def blend_over(dst: np.ndarray, src: np.ndarray, mode: str) -> np.ndarray:
    if mode == "normal":
        return over(dst, src)
    mixed = src.copy()
    mixed[..., :3] = np.where(dst[..., 3:4] > 0, blend_rgb(dst[..., :3], src[..., :3], mode), src[..., :3])
    return over(dst, mixed)


def solid(color, alpha: np.ndarray) -> np.ndarray:
    out = np.zeros(alpha.shape + (4,))
    out[..., :3] = np.array(rgb(color)) / 255
    out[..., 3] = np.clip(alpha, 0, 1)
    return out


# ---------- effects ----------

def effect_layers(effects: dict, mask: np.ndarray, body: np.ndarray, scale: float):
    """Return (below, body, above) after applying layer effects to a layer with this shape mask."""
    effects = effects or {}
    h, w = mask.shape
    below = np.zeros((h, w, 4))
    for key, fx in [(k, f) for k in ("outer_glow", "drop_shadow") for f in fx_list(effects, k)]:
        size = fx.get("size", 10 if key == "outer_glow" else 6) * scale
        spread = fx.get("spread", 0) / 100
        source = grow(mask, size * spread)
        if key == "drop_shadow":
            lx, ly = light_vector(fx.get("angle", 120))
            distance = fx.get("distance", 4) * scale
            source = shift(source, -lx * distance, -ly * distance)
        alpha = blur(source, size / 2) * fx.get("opacity", 75 if key == "drop_shadow" else 60) / 100
        default = "#000000" if key == "drop_shadow" else "#ffffbe"
        layer = solid(fx.get("color", default), alpha)
        below = blend_over(below, layer, fx.get("blend", "multiply" if key == "drop_shadow" else "screen"))

    for key, fx in [(k, f) for k in ("gradient_overlay", "color_overlay") for f in fx_list(effects, k)]:
        if key == "color_overlay":
            paint = solid(fx.get("color", "#ff0000"), mask)
        else:
            stops = parse_fill({"gradient": fx.get("gradient", [["#000000", 0], ["#ffffff", 100]]), "angle": fx.get("angle", 90)})
            paint = gradient_image(stops[1], stops[2], (w, h), bbox_of(mask))
            paint[..., 3] *= mask
        paint[..., 3] *= fx.get("opacity", 100) / 100
        body = blend_over(body, paint, fx.get("blend", "normal"))

    fx = effects.get("inner_glow")
    if fx and fx.get("enabled") is not False:
        size = fx.get("size", 10) * scale
        edge = np.clip((1 - blur(mask, size / 2)) * 2, 0, 1) * mask
        layer = solid(fx.get("color", "#ffffbe"), edge * fx.get("opacity", 75) / 100)
        body = blend_over(body, layer, fx.get("blend", "screen"))

    for fx in fx_list(effects, "inner_shadow"):
        size = fx.get("size", 6) * scale
        lx, ly = light_vector(fx.get("angle", 120))
        distance = fx.get("distance", 4) * scale
        # what lies beyond the canvas is outside the shape too: shift the shape, not its complement (a hard
        # size-0 band at a shape that touches the canvas edge came out short, 08/12)
        outside = 1 - shift(mask, -lx * distance, -ly * distance)
        alpha = blur(outside, size / 2) * mask * fx.get("opacity", 75) / 100
        body = blend_over(body, solid(fx.get("color", "#000000"), alpha), fx.get("blend", "multiply"))

    fx = effects.get("bevel")
    if fx and fx.get("enabled") is not False:
        body, extra_below = bevel(fx, mask, body, scale)
        below = over(below, extra_below)

    above = np.zeros((h, w, 4))
    for fx in fx_list(effects, "stroke"):
        size = fx.get("size", 3) * scale
        position = fx.get("position", "outside")
        if position == "inside":
            ring = np.clip(mask - grow(mask, -size), 0, 1)
        elif position == "center":
            ring = np.clip(grow(mask, size / 2) - grow(mask, -size / 2), 0, 1)
        else:
            ring = np.clip(grow(mask, size) - mask, 0, 1)
        if isinstance(fx.get("gradient"), list):
            stops = parse_fill({"gradient": fx["gradient"], "angle": fx.get("angle", 90)})
            paint = gradient_image(stops[1], stops[2], (w, h), bbox_of(mask))
            paint[..., 3] *= ring
        else:
            paint = solid(fx.get("color", "#000000"), ring)
        paint[..., 3] *= fx.get("opacity", 100) / 100
        above = over(above, paint)
    return below, body, above


def bevel(fx: dict, mask: np.ndarray, body: np.ndarray, scale: float):
    """Approximate Photoshop's smooth bevel: light and shade from the slope of a softened mask."""
    size = max(1.0, fx.get("size", 5) * scale)
    soften = fx.get("soften", 0) * scale
    style = fx.get("style", "inner")
    softened = blur(mask, size / 2)
    if style == "inner":
        height = np.clip((softened - 0.5) * 2, 0, 1)
        region = mask
    elif style == "outer":
        height = np.clip(softened * 2, 0, 1)
        region = np.clip(grow(mask, size) - mask, 0, 1)
    else:  # emboss and pillow
        height = softened
        region = np.clip(grow(mask, size / 2), 0, 1)
    if soften:
        height = blur(height, soften / 2)
    gy, gx = np.gradient(height)
    lx, ly = light_vector(fx.get("angle", 120))
    altitude = math.radians(fx.get("altitude", 30))
    depth = fx.get("depth", 100) / 100
    shade = -(gx * lx + gy * ly) * size * depth * math.cos(altitude) * 1.6
    if fx.get("direction", "up") == "down":
        shade = -shade
    if style == "pillow":
        shade = np.where(mask > 0.5, shade, -shade)
    light = np.clip(shade, 0, 1) * region
    dark = np.clip(-shade, 0, 1) * region
    hl = solid(fx.get("highlight", "#ffffff"), light * fx.get("highlight_opacity", 75) / 100)
    sh = solid(fx.get("shadow", "#000000"), dark * fx.get("shadow_opacity", 75) / 100)
    if style == "inner":
        body = blend_over(body, hl, fx.get("highlight_blend", "screen"))
        body = blend_over(body, sh, fx.get("shadow_blend", "multiply"))
        return body, np.zeros(body.shape)
    outside = np.zeros(body.shape)
    inside_hl, inside_sh = hl.copy(), sh.copy()
    inside_hl[..., 3] *= mask
    inside_sh[..., 3] *= mask
    hl[..., 3] *= 1 - mask
    sh[..., 3] *= 1 - mask
    outside = over(over(outside, hl), sh)
    body = blend_over(blend_over(body, inside_hl, "screen"), inside_sh, "multiply")
    return body, outside


def bbox_of(mask: np.ndarray):
    ys, xs = np.nonzero(mask > 0.5)
    if not len(xs):
        return (0, 0, mask.shape[1], mask.shape[0])
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


# ---------- rendering ----------

def render_layers(layers: list[dict], size: tuple[int, int], scale: float):
    """Render a list of layers bottom to top. Return (image, union mask)."""
    w, h = size
    canvas = np.zeros((h, w, 4))
    union = np.zeros((h, w))
    clip_base = None
    for layer in layers:
        if layer.get("hidden"):
            continue
        if "group" in layer:
            image, mask = render_layers(layer.get("layers") or [], size, scale)
            image = apply_effects(image, mask, layer.get("effects"), scale)
            image[..., 3] *= mask_alpha(layer.get("mask"), size, bbox_of(mask))
            image[..., 3] *= layer.get("opacity", 100) / 100
            canvas = blend_over(canvas, image, layer.get("blend", "normal"))
            union = np.maximum(union, mask)
            clip_base = np.clip(image[..., 3] / max(1e-6, layer.get("opacity", 100) / 100), 0, 1)   # a layer can clip to a group
            continue
        if "texture" in layer:
            image = texture_image(layer, size, scale)
            image[..., 3] *= mask_alpha(layer.get("mask"), size, [v * scale for v in layer["box"]])
            if layer.get("clip") and clip_base is not None:
                image[..., 3] *= clip_base
            image[..., 3] *= layer.get("opacity", 100) / 100
            canvas = blend_over(canvas, image, layer.get("blend", "normal"))
            continue
        mask = shape_mask(layer, size, scale)
        content = fill_image(layer.get("fill"), size, [v * scale for v in layer["box"]] if "box" in layer else None)
        content[..., 3] *= mask * layer.get("fill_opacity", 100) / 100
        below, body, above = effect_layers(layer.get("effects"), mask, content, scale)
        image = over(over(below, body), above)
        image[..., 3] *= mask_alpha(layer.get("mask"), size, bbox_of(mask))
        if layer.get("clip") and clip_base is not None:
            image[..., 3] *= clip_base
        else:
            clip_base = mask
        image[..., 3] *= layer.get("opacity", 100) / 100
        canvas = blend_over(canvas, image, layer.get("blend", "normal"))
        union = np.maximum(union, mask)
    return canvas, union


def apply_effects(image: np.ndarray, mask: np.ndarray, effects, scale: float) -> np.ndarray:
    """Effects on a group work on the group's combined pixels."""
    if not effects:
        return image
    alpha = image[..., 3]
    below, body, above = effect_layers(effects, alpha, image.copy(), scale)
    return over(over(below, body), above)


def render_recipe(recipe: dict) -> Image.Image:
    """Render a recipe at the sprite's native size, as RGBA."""
    w, h = recipe["size"]
    size = (int(w * SS), int(h * SS))
    image, mask = render_layers(recipe["layers"], size, SS)
    image = apply_effects(image, mask, recipe.get("effects"), SS)
    out = Image.fromarray((np.clip(image, 0, 1) * 255).astype(np.uint8), "RGBA")
    return out.resize((int(w), int(h)), Image.LANCZOS)


# ---------- automatic first guess ----------

def color_distance(a, b) -> float:
    return float(np.sqrt(((np.asarray(a, float) - np.asarray(b, float)) ** 2).sum()))


def hexcolor(c) -> str:
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c[:3])


def corner_radius(alpha: np.ndarray, box) -> float:
    """Estimate a rounded corner radius from how far the shape starts along each corner's diagonal."""
    x0, y0, x1, y1 = box
    limit = min(x1 - x0, y1 - y0) // 2
    found = []
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1 - 1, y0, -1, 1), (x0, y1 - 1, 1, -1), (x1 - 1, y1 - 1, -1, -1)):
        for d in range(limit):
            if alpha[cy + sy * d, cx + sx * d] >= 128:
                # d steps along the diagonal are d*sqrt(2) pixels; a corner of radius r starts r*(sqrt(2)-1) in.
                found.append(d * math.sqrt(2) / (math.sqrt(2) - 1) if d else 0)
                break
    return float(np.median(found)) if found else 0.0


def iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def auto_recipe(path: Path, element: str) -> dict:
    """First guess for simple UI shapes: a rounded rectangle or ellipse with fill, gradient and border."""
    img = Image.open(path).convert("RGBA")
    pixels = np.asarray(img).astype(float)
    alpha = pixels[..., 3]
    solid_mask = alpha >= 128
    w, h = img.size
    recipe = {"element": element, "size": [w, h], "layers": []}
    if not solid_mask.any():
        recipe["status"] = "EMPTY"
        return recipe
    ys, xs = np.nonzero(solid_mask)
    box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    bw, bh = box[2] - box[0], box[3] - box[1]
    radius = min(corner_radius(alpha, box), bw / 2, bh / 2)
    candidates = []
    for kind in ("rect", "ellipse"):
        layer = {"shape": kind, "box": box, "radius": round(radius, 1)}
        candidates.append((iou(shape_mask(layer, (w, h), 1) > 0.5, solid_mask), kind))
    fit, kind = max(candidates)
    if fit < 0.93:
        recipe["status"] = "NO_SIMPLE_SHAPE"
        recipe["fit"] = round(fit, 3)
        return recipe

    # The fill color: the middle of the shape.
    cx0, cy0 = box[0] + bw * 0.3, box[1] + bh * 0.3
    cx1, cy1 = box[0] + bw * 0.7, box[1] + bh * 0.7
    core = pixels[int(cy0):int(cy1) + 1, int(cx0):int(cx1) + 1]
    core = core[core[..., 3] >= 200][..., :3]
    fill = np.median(core, axis=0) if len(core) else np.array([200, 200, 200])

    # The border: walk in from each side's middle until the color reaches the fill's.
    widths, ring = [], []
    mid_x, mid_y = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    for sx, sy, x, y, steps in ((1, 0, box[0], mid_y, bw // 2), (-1, 0, box[2] - 1, mid_y, bw // 2),
                                (0, 1, mid_x, box[1], bh // 2), (0, -1, mid_x, box[3] - 1, bh // 2)):
        run = []
        for d in range(int(steps * 0.45)):
            px = pixels[y + sy * d, x + sx * d]
            if px[3] < 128:
                continue
            if color_distance(px[:3], fill) < 38:
                break
            run.append(px[:3])
        if 0 < len(run) < min(bw, bh) * 0.25:
            widths.append(len(run))
            # Skip the soft outer pixel and the blend into the fill, keep the border's own color.
            core_run = run[1:max(2, int(len(run) * 0.6))] if len(run) > 2 else run
            ring += core_run
    stroke = None
    if len(widths) >= 3:
        stroke = {"size": int(round(float(np.median(widths)))), "color": hexcolor(np.median(np.array(ring), axis=0)),
                  "position": "inside"}

    # A vertical gradient inside the border.
    inset = stroke["size"] if stroke else 0
    column = []
    for t in (0.08, 0.3, 0.5, 0.7, 0.92):
        y = int(box[1] + inset + (bh - 2 * inset) * t)
        patch = pixels[max(0, y - 1):y + 2, mid_x - 2:mid_x + 3]
        patch = patch[patch[..., 3] >= 200][..., :3]
        column.append(np.median(patch, axis=0) if len(patch) else fill)
    fill_spec = hexcolor(fill)
    if color_distance(column[0], column[-1]) > 16:
        fill_spec = {"gradient": [[hexcolor(column[-1]), 0], [hexcolor(column[2]), 50], [hexcolor(column[0]), 100]], "angle": 90}

    round_ends = kind == "rect" and radius >= min(bw, bh) * 0.48
    if kind == "ellipse" or round_ends:
        shape_name = "circle" if abs(bw - bh) <= max(2, 0.04 * max(bw, bh)) else ("ellipse" if kind == "ellipse" else "pill")
    else:
        shape_name = "rectangle" if radius < 2 else "rounded_rectangle"
    base = {"shape": kind, "box": box}
    if kind == "rect":
        base["radius"] = round(radius, 1)
    recipe["layers"].append({"name": f"fill_{shape_name}", **base, "fill": fill_spec})
    if stroke:
        recipe["layers"].append({"group": "stroke", "layers": [
            {"name": f"stroke_{shape_name}", **base, "fill": "#ffffff", "fill_opacity": 0, "effects": {"stroke": stroke}}]})
    recipe["status"] = "AUTO"
    recipe["fit"] = round(fit, 3)
    return recipe


# ---------- Photoshop operations ----------

def _ops_box(ops: list[dict]):
    """The screen box [x0, y0, x1, y1] that converted ops cover (shapes, paths, Smart Objects)."""
    xs, ys = [], []
    for op in ops:
        if op.get("op") == "group":
            b = _ops_box(op.get("children") or [])
            if b:
                xs += [b[0], b[2]]
                ys += [b[1], b[3]]
        elif "box" in op:
            xs += [op["box"][0], op["box"][2]]
            ys += [op["box"][1], op["box"][3]]
        for loop in op.get("subpaths") or []:
            xs += [p[0] for p in loop]
            ys += [p[1] for p in loop]
    return [min(xs), min(ys), max(xs), max(ys)] if xs else None


def _mask_op(mask: dict | None, box) -> dict | None:
    if not mask or not box:
        return None
    return {"stops": [[float(o), float(p)] for o, p in mask["gradient"]], "angle": float(mask.get("angle", 90)),
            "box": [round(float(v), 2) for v in box]}


def texture_asset(layer: dict, box, unit: float) -> tuple[str, np.ndarray]:
    """The pattern of a texture layer drawn at its screen size (untinted: the tint is a Color Overlay), and the
    asset name; the same pattern at the same size is one file, so Photoshop places it once and reuses it."""
    import hashlib

    bw, bh = max(1, int(round(box[2] - box[0]))), max(1, int(round(box[3] - box[1])))
    cell = round(float(layer["cell"]) * unit, 2)
    local = {"texture": layer["texture"], "box": [0, 0, bw, bh], "cell": cell, "colors": layer["colors"],
             "angle": layer.get("angle", 0 if layer["texture"] == "checker" else 45)}
    img = texture_image(local, (bw, bh), 1.0)
    key = json.dumps([local["texture"], cell, local["colors"], local["angle"], bw, bh])
    return "texture_" + hashlib.sha256(key.encode()).hexdigest()[:10], (np.clip(img, 0, 1) * 255).astype(np.uint8)


def to_photoshop(recipe: dict, name: str, mapper, opacity: float, assets: dict | None = None) -> dict:
    """Turn a recipe into a group of Photoshop operations, mapped from sprite pixels to the screen. Texture
    layers become Smart Objects whose images go into `assets` (name -> RGBA uint8)."""
    ox, oy = mapper(0, 0)
    ax, _ = mapper(1, 0)
    _, by = mapper(0, 1)
    unit = max(0.01, min(abs(ax - ox), abs(by - oy)))  # how many screen pixels one sprite pixel becomes, at the corners

    def scaled_effects(effects):
        if not effects:
            return None
        # Whole pixels: Photoshop keeps an effect's size as a whole number, so a 1.92 px stroke was drawn
        # 1.92 in the composite saved with the file and thinner once the file was opened again (AS94 Shop
        # 07/12: counter_currency and bar_category, render vs saved composite SSIM 0.92).
        def one(fx):
            fx = dict(fx)
            for k in ("size", "distance", "soften"):
                if k in fx:
                    v = float(fx[k]) * unit
                    fx[k] = max(1, int(round(v))) if k == "size" and v > 0 else int(round(v))
            return fx

        return {key: [one(f) for f in fx] if isinstance(fx, list) else one(fx) for key, fx in effects.items()}

    def convert(layers):
        ops = []
        for layer in layers:
            if layer.get("hidden"):
                continue
            if "group" in layer:
                children = convert(layer.get("layers") or [])
                g = {"op": "group", "name": layer["group"], "children": children,
                     "effects": scaled_effects(layer.get("effects")), "opacity": layer.get("opacity", 100),
                     "blend": layer.get("blend", "normal")}
                m = _mask_op(layer.get("mask"), _ops_box(children))
                if m:
                    g["mask_gradient"] = m
                ops.append(g)
                continue
            if "texture" in layer:
                x0, y0 = mapper(layer["box"][0], layer["box"][1])
                x1, y1 = mapper(layer["box"][2], layer["box"][3])
                box = [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)]
                asset, img = texture_asset(layer, box, unit)
                if assets is not None:
                    assets.setdefault(asset, img)
                op = {"op": "smart", "name": layer.get("name") or f"texture_{layer['texture']}", "asset": asset,
                      "box": box, "opacity": layer.get("opacity", 100) * opacity / 100,
                      "blend": layer.get("blend", "normal"), "clip": bool(layer.get("clip"))}
                if layer.get("tint"):
                    op["effects"] = {"color_overlay": {"color": layer["tint"]}}
                m = _mask_op(layer.get("mask"), box)
                if m:
                    op["mask_gradient"] = m
                ops.append(op)
                continue
            op = {"op": "shape", "name": layer.get("name") or f"{layer['shape']}_layer", "shape": layer["shape"],
                  "fill": fill_for_photoshop(layer.get("fill")), "fill_opacity": layer.get("fill_opacity", 100),
                  "opacity": layer.get("opacity", 100) * opacity / 100, "blend": layer.get("blend", "normal"),
                  "clip": bool(layer.get("clip")), "effects": scaled_effects(layer.get("effects"))}
            if layer["shape"] in ("rect", "ellipse"):
                x0, y0 = mapper(layer["box"][0], layer["box"][1])
                x1, y1 = mapper(layer["box"][2], layer["box"][3])
                op["box"] = [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)]
                radius = layer.get("radius", 0)
                radii = radius if isinstance(radius, list) else [radius] * 4
                op["radius"] = [round(r * unit, 2) for r in radii]
            else:
                loops = layer.get("subpaths") or [layer["points"]]
                op["subpaths"] = [[[round(v, 2) for v in mapper(x, y)] for x, y in loop] for loop in loops]
            m = _mask_op(layer.get("mask"), _ops_box([op]))
            if m:
                op["mask_gradient"] = m
            ops.append(op)
        return ops

    return {"op": "group", "name": name, "children": convert(recipe["layers"]),
            "effects": scaled_effects(recipe.get("effects")), "opacity": 100, "blend": "normal"}


def fill_for_photoshop(fill):
    kind = parse_fill(fill)
    if kind[0] == "solid":
        return {"color": list(kind[1])}
    return {"gradient": [[list(c), p, o] for c, p, o in kind[1]], "angle": kind[2]}




# ---------- v2: where recipes live, how they map onto a screen, how they are checked ----------

RECIPES_DIR = "recipes"
BACKDROPS = ((238, 238, 238), (24, 24, 24))      # a recipe is judged on light AND dark ground (alpha counts)


def recipe_path(kit, component: str) -> str:
    return f"{RECIPES_DIR}/{component}.json"


RECIPE_MEASURE = "structure"     # recipes taken by the structure check (user 08/12); older ones are rewritten


def is_old(data: dict | None) -> bool:
    """A recipe taken before the user's way of building (08/12): checked pixel for pixel against the AI image, so
    it copies its noise as stacked shapes. It is not used; the component's recipe is written again."""
    return isinstance(data, dict) and bool(data.get("layers")) and (data.get("check") or {}).get("measure") != RECIPE_MEASURE


def load_recipe(kit, component: str) -> dict | None:
    """The checked recipe of a component, or None. A recipe the `check` refused is never used, nor one taken
    before the structure check (is_old: user 08/12, the Shop PSD was rebuilt from its old stacked recipes)."""
    data = kit.read_json_opt(recipe_path(kit, component))
    if not isinstance(data, dict) or not data.get("layers") or check_recipe(data) or is_old(data):
        return None
    chk = data.get("check") or {}
    if chk.get("verdict") not in ("pass", "review") or not chk.get("sprite"):
        return None
    return data if kit.sha(chk["sprite"]) == chk.get("sprite_sha256") else None   # a new sprite voids it


def nine_mapper(border: dict, native: tuple[int, int], box: tuple[float, float, float, float]):
    """Sprite pixel -> screen pixel for a 9-sliced sprite drawn into `box` (x0, y0, x1, y1), the same
    way sprite/nineslice.render draws it: corners keep their scale, the middle band stretches."""
    from ..sprite.nineslice import nine_scale

    x0, y0, x1, y1 = box
    width, height = x1 - x0, y1 - y0
    w, h = native
    scale = nine_scale(border, w, h, int(round(width)), int(round(height)))
    left, right, top, bottom = (border[k] * scale for k in ("left", "right", "top", "bottom"))

    def axis(value, size, low, high, target_low, target_high, target):
        if value <= low:
            return value * (target_low / low) if low else value * (target / size)
        if value >= size - high:
            return target - (size - value) * (target_high / high) if high else target - (size - value) * (target / size)
        middle = size - low - high
        return target_low + (value - low) * ((target - target_low - target_high) / middle)

    return lambda px, py: (x0 + axis(px, w, border["left"], border["right"], left, right, width),
                           y0 + axis(py, h, border["top"], border["bottom"], top, bottom, height))


def refit(recipe: dict, size: tuple[int, int], border: dict | None = None) -> dict:
    """A copy of `recipe` drawn at `size` (w, h) (user 09/12: the short red close button and the purple tab
    are their base stretched by its 9-slice; built as a Smart Object they were "chưa native"). With the
    base's 9-slice `border` the corners keep their scale and the middle band stretches (nine_mapper), the way
    the variant's sprite was made; without one every coordinate scales. Radii scale with the corners."""
    import copy

    native = (int(recipe["size"][0]), int(recipe["size"][1]))
    w, h = int(size[0]), int(size[1])
    if (w, h) == native:
        return copy.deepcopy(recipe)
    m = nine_mapper(border, native, (0, 0, w, h)) if border else box_mapper(native, (0, 0, w, h))
    ox, oy = m(0, 0)
    ax, _ = m(1, 0)
    _, by = m(0, 1)
    unit = max(0.01, min(abs(ax - ox), abs(by - oy)))

    def box(b):
        x0, y0 = m(b[0], b[1])
        x1, y1 = m(b[2], b[3])
        return [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)]

    def walk(layers):
        out = []
        for layer in layers:
            layer = dict(layer)
            if "group" in layer:
                layer["layers"] = walk(layer.get("layers") or [])
            if isinstance(layer.get("box"), list) and len(layer["box"]) == 4:
                layer["box"] = box(layer["box"])
            if "radius" in layer:
                r = layer["radius"]
                layer["radius"] = [round(v * unit, 2) for v in r] if isinstance(r, list) else round(r * unit, 2)
            for key in ("points",):
                if key in layer:
                    layer[key] = [[round(v, 2) for v in m(x, y)] for x, y in layer[key]]
            if "subpaths" in layer:
                layer["subpaths"] = [[[round(v, 2) for v in m(x, y)] for x, y in loop] for loop in layer["subpaths"]]
            out.append(layer)
        return out

    out = copy.deepcopy(recipe)
    out["layers"] = walk(out["layers"])
    out["size"] = [w, h]
    return out


def box_mapper(native: tuple[int, int], box: tuple[float, float, float, float]):
    x0, y0, x1, y1 = box
    sx, sy = (x1 - x0) / native[0], (y1 - y0) / native[1]
    return lambda px, py: (x0 + px * sx, y0 + py * sy)


def _on(img: np.ndarray, ground) -> np.ndarray:
    a = img[..., 3:4].astype(np.float32) / 255.0
    return img[..., :3].astype(np.float32) * a + np.asarray(ground, np.float32) * (1 - a)


STRUCTURE_GROUND = (128, 128, 128)


def structure_scores(sprite: np.ndarray, drawn: np.ndarray, cells: int = 8) -> dict:
    """How a drawing matches a sprite in STRUCTURE, not pixel for pixel (user 08/12: a recipe is built cleaner
    than the AI image, its glints and crumbs dropped): the silhouette (IoU of alpha > 0.5) and the main
    colours, compared as the mean colour of coarse cells (side = short side / cells, at least 8 px) on a grey
    ground, ΔE76 in Lab; p90 over the cells the sprite covers."""
    from skimage.color import rgb2lab

    a, b = sprite[..., 3] / 255.0, drawn[..., 3] / 255.0
    union = np.logical_or(a > .5, b > .5).sum()
    iou = float(np.logical_and(a > .5, b > .5).sum() / max(1, union))
    h, w = a.shape
    cell = max(8, int(round(min(w, h) / max(1, cells))))
    sa, sb = _on(sprite, STRUCTURE_GROUND), _on(drawn, STRUCTURE_GROUND)
    des = []
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if a[y:y + cell, x:x + cell].mean() < 0.5:
                continue
            ca = sa[y:y + cell, x:x + cell].reshape(-1, 3).mean(0) / 255.0
            cb = sb[y:y + cell, x:x + cell].reshape(-1, 3).mean(0) / 255.0
            la, lb = rgb2lab(ca[None, None]), rgb2lab(cb[None, None])
            des.append(float(np.sqrt(((la - lb) ** 2).sum())))
    p90 = float(np.percentile(des, 90)) if des else 0.0
    return {"iou": round(iou, 4), "cell": cell, "de_p90": round(p90, 2),
            "de_mean": round(float(np.mean(des)), 2) if des else 0.0,
            "pattern_added": pattern_added(sprite, drawn, cell)}


def _detail(img: np.ndarray, cell: int) -> dict:
    """Fine detail per cell the image fully covers: the mean |luma - its 3x3 mean| on a grey ground."""
    rgb = _on(img, STRUCTURE_GROUND)
    y = rgb @ np.array([0.299, 0.587, 0.114])
    p = np.pad(y, 1, mode="edge")
    m = sum(p[1 + dy:1 + dy + y.shape[0], 1 + dx:1 + dx + y.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    d = np.abs(y - m)
    a = img[..., 3] / 255.0
    h, w = y.shape
    return {(yy, xx): float(d[yy:yy + cell, xx:xx + cell].mean())
            for yy in range(0, h, cell) for xx in range(0, w, cell) if a[yy:yy + cell, xx:xx + cell].mean() >= 0.9}


def pattern_added(sprite: np.ndarray, drawn: np.ndarray, cell: int) -> float:
    """Share of cells where the drawing has a fine pattern the sprite has not there (user 08/12: a checker
    texture on a plain button passed the colour cells, whose means hide a pattern). A recipe with LESS detail
    than the sprite (AI noise dropped) is never counted."""
    es, er = _detail(sprite, cell), _detail(drawn, cell)
    keys = [k for k in es if k in er]
    extra = [k for k in keys if er[k] > 2.0 * es[k] + 0.25 and er[k] - es[k] > 0.4]
    return round(len(extra) / max(1, len(keys)), 3)


def structure_verdict(m: dict, th: dict | None = None) -> tuple[str, list[str]]:
    """pass | review | block from structure_scores (policy runner `psd.recipe_structure`)."""
    if th is None:
        from ..policy import policy as P

        th = P.load().runner("psd.recipe_structure")
    block, review = [], []
    if m["iou"] < th["iou_block"]:
        block.append(f"silhouette IoU {m['iou']:.3f} < {th['iou_block']}")
    elif m["iou"] < th["iou_pass"]:
        review.append(f"silhouette IoU {m['iou']:.3f} < {th['iou_pass']}")
    pat = m.get("pattern_added", 0.0)
    if pat >= th.get("pattern_block", 0.2):
        block.append(f"a pattern the sprite has not: {pat:.0%} of the cells (a texture or stripes to remove)")
    elif pat >= th.get("pattern_review", 0.1):
        review.append(f"a pattern the sprite has not: {pat:.0%} of the cells")
    if m["de_p90"] > th["de_p90_block"]:
        block.append(f"main colours ΔE p90 {m['de_p90']:.1f} > {th['de_p90_block']}")
    elif m["de_p90"] > th["de_p90_pass"]:
        review.append(f"main colours ΔE p90 {m['de_p90']:.1f} > {th['de_p90_pass']}")
    return ("block", block) if block else ("review", review) if review else ("pass", [])


def check(recipe: dict, sprite: np.ndarray) -> dict:
    """Draw the recipe at the sprite's size and judge it by STRUCTURE against the sprite (user 08/12, point
    4): silhouette and main colours (structure_scores), never SSIM to the AI image, whose noise a clean
    recipe drops on purpose. SSIM is still reported, for information. {"verdict": pass|review|block,
    "reasons", "iou", "de_p90", "ssim", "problems"}. A recipe with schema problems is "block" without drawing."""
    from ..gates import _fidelity as FID

    problems = check_recipe(recipe)
    h, w = sprite.shape[:2]
    if [int(v) for v in recipe.get("size") or []] != [w, h]:
        problems.append(f'"size" {recipe.get("size")} is not the sprite size {[w, h]}')
    if problems:
        return {"verdict": "block", "reasons": problems, "problems": problems}
    drawn = np.asarray(render_recipe(recipe).convert("RGBA"))
    from ..policy import policy as P

    th = P.load().runner("psd.recipe_structure")
    m = structure_scores(sprite, drawn, int(th.get("cells", 8)))
    verdict, reasons = structure_verdict(m, th)
    ssim = min(FID.scores(_on(sprite, g), _on(drawn, g))["ssim"] for g in BACKDROPS)
    return {"verdict": verdict, "reasons": reasons, "iou": m["iou"], "de_p90": m["de_p90"], "cell": m["cell"],
            "pattern_added": m["pattern_added"],
            "ssim": round(float(ssim), 4), "measure": "structure", "problems": []}
