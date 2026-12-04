"""9-slice: find the stretch band, render at a size, previews at the smallest and the
largest real placement (S1). Moved from the old uikit.py (stretch_band, nine_scale,
render_nine_slice). A proposal is only a proposal: status `proposed` until the user
approves the min/max preview on the review page; nothing here can set `approved`.
"""

from __future__ import annotations

import numpy as np
from PIL import Image


def stretch_band(image: np.ndarray, axis: int, tolerance: float, min_share: float):
    """The longest run of near-identical lines along `axis` (1 = columns, 0 = rows) of a
    float RGBA array. -> (start, end) such that lines start+1 .. end are the middle, or None."""
    alpha = image[..., 3:] / 255
    premultiplied = np.concatenate([image[..., :3] * alpha, image[..., 3:]], axis=2)
    other = 1 - axis
    # Average along each line first, so image noise does not read as detail between lines.
    kernel = np.ones(9) / 9
    smoothed = np.apply_along_axis(lambda line: np.convolve(line, kernel, mode="same"), other, premultiplied)
    diff = np.abs(np.diff(smoothed, axis=axis)).max(axis=2)
    profile = np.percentile(diff, 99, axis=other)
    size = image.shape[axis]
    best, start = None, None
    for i, value in enumerate(list(profile) + [tolerance + 1]):
        if value <= tolerance:
            start = i if start is None else start
        elif start is not None:
            length = i - start
            distance = abs((start + i - 1) / 2 - size / 2)
            if best is None or (length, -distance) > best[0]:
                best = ((length, -distance), (start, i - 1))
            start = None
    if best is None or best[0][0] < max(4, size * min_share):
        return None
    return best[1]


def nine_scale(border: dict, w: int, h: int, width: int, height: int) -> float:
    across = border["left"] + border["right"]
    down = border["top"] + border["bottom"]
    # A sprite cut on one axis scales normally on the other, so its end caps follow that scale.
    if not down:
        scale = height / h
    elif not across:
        scale = width / w
    else:
        scale = min(1.0, width / w, height / h)
    # Shrink corners rather than let them overlap when the target is smaller than the borders.
    return min(scale, width / across if across else scale, height / down if down else scale)


def render(img: Image.Image, border: dict, width: int, height: int) -> Image.Image:
    """The sprite drawn 9-sliced at width x height."""
    w, h = img.size
    width, height = max(1, int(round(width))), max(1, int(round(height)))
    xs = [0, border["left"], w - border["right"], w]
    ys = [0, border["top"], h - border["bottom"], h]
    scale = nine_scale(border, w, h, width, height)
    left, right = round(border["left"] * scale), round(border["right"] * scale)
    top, bottom = round(border["top"] * scale), round(border["bottom"] * scale)
    tx = [0, left, width - right, width]
    ty = [0, top, height - bottom, height]
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pre = img.convert("RGBa")
    for row in range(3):
        for col in range(3):
            source = (xs[col], ys[row], xs[col + 1], ys[row + 1])
            size = (tx[col + 1] - tx[col], ty[row + 1] - ty[row])
            if min(size) <= 0 or source[0] >= source[2] or source[1] >= source[3]:
                continue
            out.paste(pre.crop(source).resize(size, Image.BILINEAR).convert("RGBA"), (tx[col], ty[row]))
    return out


def on_checker(img: Image.Image, cell: int = 10) -> Image.Image:
    """RGB preview over a grey checker, so transparent corners are visible to the user."""
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    tone = np.where(((xx // cell) + (yy // cell)) % 2 == 0, 150, 110).astype(np.uint8)
    back = Image.fromarray(np.dstack([tone, tone, tone, np.full_like(tone, 255)]), "RGBA")
    back.alpha_composite(img.convert("RGBA"))
    return back.convert("RGB")


def previews(sprite: Image.Image, border: dict, smallest: list[int], largest: list[int]) -> dict[str, Image.Image]:
    """{"min", "max"}: the sprite 9-sliced at the smallest and the largest real placement."""
    return {"min": on_checker(render(sprite, border, *smallest)),
            "max": on_checker(render(sprite, border, *largest))}
