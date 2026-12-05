"""9-slice: find the stretch band, render at a size, previews at the smallest and the
largest real placement (S1). Moved from the old uikit.py (stretch_band, nine_scale,
render_nine_slice). A proposal is only a proposal: status `proposed` until the user
approves the min/max preview on the review page; nothing here can set `approved`.
"""

from __future__ import annotations

import numpy as np
from PIL import Image


def premultiplied(image: np.ndarray) -> np.ndarray:
    """Float RGBA -> premultiplied RGB + alpha, so a transparent pixel has no colour to compare."""
    image = np.asarray(image, dtype=np.float64)
    alpha = image[..., 3:] / 255
    return np.concatenate([image[..., :3] * alpha, image[..., 3:]], axis=2)


def _runs(flags) -> list[tuple[int, int]]:
    out, start = [], None
    for i, ok in enumerate(list(flags) + [False]):
        if ok:
            start = i if start is None else start
        elif start is not None:
            out.append((start, i - 1))
            start = None
    return out


def stretch_band(image: np.ndarray, axis: int, tolerance: float, min_share: float,
                 ref_tolerance: float | None = None):
    """The longest band of lines along `axis` (1 = columns, 0 = rows) of a float RGBA array
    that are all the SAME line. -> (start, end) such that lines start+1 .. end are the middle,
    or None.

    Two neighbouring lines of a slow arc (a round corner, a pill end) differ by almost
    nothing, so comparing neighbours takes the arc for a uniform band (review A3). Here a
    band is measured against ONE reference line of its own: every line of the band, in
    colour and in alpha, stays within `ref_tolerance` of that line at EVERY pixel (the
    deviation is cumulative, not line to line). Neighbour differences within `tolerance`
    only propose where to look. Image noise is averaged along each line (9 px) and across
    3 lines before comparing, which can only shorten the band.
    """
    from scipy import ndimage

    ref_tolerance = float(tolerance if ref_tolerance is None else ref_tolerance)
    other = 1 - axis
    pm = premultiplied(image)
    smooth = ndimage.uniform_filter1d(pm, 9, axis=other, mode="nearest")
    smooth = ndimage.uniform_filter1d(smooth, 3, axis=axis, mode="nearest")
    lines = np.moveaxis(smooth, axis, 0)                    # [line, position on the line, channel]
    size = lines.shape[0]
    need = max(4, size * min_share)
    step = np.abs(np.diff(lines, axis=0)).max(axis=(1, 2))
    best = None
    for s0, s1 in _runs(step <= tolerance):
        a, b = s0, s1 + 1                                   # candidate lines a..b
        if b - a + 1 < need:
            continue
        for q in (0.5, 0.35, 0.65, 0.2, 0.8):
            r = int(round(a + (b - a) * q))
            lo, hi = max(a, r - 2), min(b, r + 2)
            ref = np.median(lines[lo:hi + 1], axis=0)
            dev = np.abs(lines[a:b + 1] - ref).max(axis=(1, 2))
            ok = dev <= ref_tolerance
            if not ok[r - a]:
                continue
            i0 = r - a
            while i0 > 0 and ok[i0 - 1]:
                i0 -= 1
            i1 = r - a
            while i1 < b - a and ok[i1 + 1]:
                i1 += 1
            length = i1 - i0 + 1
            if length < need:
                continue
            distance = abs((a + i0 + a + i1) / 2 - size / 2)
            if best is None or (length, -distance) > best[0]:
                best = ((length, -distance), (a + i0, a + i1))
    return best[1] if best else None


def unpad(canvas: np.ndarray, border: dict, content: list | None = None) -> tuple[np.ndarray, dict]:
    """(the sprite without its transparent padding, its borders counted from the content).
    `content` [w, h]: the size of the content before normalize.pad4 centred it on the canvas
    (exact: a collapsed edge line may be fully transparent); else the alpha bbox."""
    H, W = canvas.shape[:2]
    if content:
        cw, ch = int(content[0]), int(content[1])
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        x1, y1 = x0 + cw - 1, y0 + ch - 1
    else:
        mask = canvas[..., 3] > 0
        if not mask.any():
            return canvas, dict(border)
        ys, xs = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
        x0, x1, y0, y1 = int(xs[0]), int(xs[-1]), int(ys[0]), int(ys[-1])
    pad = {"left": x0, "right": int(W - 1 - x1), "top": y0, "bottom": int(H - 1 - y1)}
    inner = canvas[y0:y1 + 1, x0:x1 + 1]
    return inner, {k: (max(0, int(border.get(k) or 0) - pad[k]) if border.get(k) else 0) for k in pad}


def roundtrip(source: np.ndarray, sprite: np.ndarray, border: dict, level: float = 32.0,
              sizes: list | None = None) -> dict:
    """Does the compact sprite, drawn 9-sliced, give back the image it was made from?

    `source` is the master at the scale of the sprite, before its middle was collapsed;
    `sprite` the compact sprite and `border` its borders, both without padding (uint8
    RGBA). The sprite is rendered at the size of `source` and compared with it pixel by
    pixel (premultiplied, largest channel difference). Then, for every extra size in
    `sizes` (the smallest and the largest placement), against the SOURCE itself 9-sliced
    with the same end caps: what a lossless 9-slice of the master would draw there.
    -> {"sizes": [{"size", "bad_px", "bad_share", "max_diff", "worst_run"}], "bad_share",
        "max_diff", "worst_run"}
    `bad_px`: pixels that differ by more than `level`; `worst_run`: the longest straight
    run of such pixels (a cut arc shows as a line or a notch, noise as scattered dots).
    """
    sh, sw = source.shape[:2]
    src_img, spr_img = Image.fromarray(source, "RGBA"), Image.fromarray(sprite, "RGBA")
    rows, seen = [], set()
    for width, height in [[sw, sh]] + [list(s) for s in (sizes or [])]:
        width, height = max(1, int(round(width))), max(1, int(round(height)))
        if (width, height) in seen:
            continue
        seen.add((width, height))
        scale = nine_scale(border, sprite.shape[1], sprite.shape[0], width, height)
        got = premultiplied(np.asarray(render(spr_img, border, width, height)))
        want = source if (width, height) == (sw, sh) else np.asarray(render(src_img, border, width, height, scale))
        diff = np.abs(got - premultiplied(want)).max(axis=2)
        bad = diff > level
        rows.append({"size": [width, height], "bad_px": int(bad.sum()), "bad_share": round(float(bad.mean()), 5),
                     "max_diff": round(float(diff.max()), 1), "worst_run": max(_longest(bad, 0), _longest(bad, 1))})
    return {"sizes": rows, "bad_share": max(r["bad_share"] for r in rows), "max_diff": max(r["max_diff"] for r in rows),
            "worst_run": max(r["worst_run"] for r in rows)}


def _longest(mask: np.ndarray, axis: int) -> int:
    """The longest run of True along `axis` anywhere in the mask."""
    if not mask.any():
        return 0
    m = np.moveaxis(mask, axis, 0).astype(np.int32)
    run = np.zeros(m.shape[1:], np.int32)
    best = 0
    for line in m:
        run = (run + 1) * line
        best = max(best, int(run.max()))
    return best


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


def render(img: Image.Image, border: dict, width: int, height: int, scale: float | None = None) -> Image.Image:
    """The sprite drawn 9-sliced at width x height. `scale` (of the end caps) is the sprite's
    own unless given: the round trip draws the uncollapsed master with the caps of the sprite."""
    w, h = img.size
    width, height = max(1, int(round(width))), max(1, int(round(height)))
    xs = [0, border["left"], w - border["right"], w]
    ys = [0, border["top"], h - border["bottom"], h]
    scale = nine_scale(border, w, h, width, height) if scale is None else scale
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


def preview_sizes(border: dict, size: list[int], axes: str, smallest: list[int], largest: list[int],
                  low: float = 0.6, high: float = 1.6) -> dict:
    """{"min", "max"[, "synthetic"]}: the sizes to show the 9-slice at. When the plan places the
    component at one size only on a stretch axis (min == max), the user would see no stretch at
    all (review B14): that axis gets `low` x and `high` x the placement instead, never below the
    two end caps. `synthetic` lists those axes."""
    lo, hi, synth = [int(smallest[0]), int(smallest[1])], [int(largest[0]), int(largest[1])], []
    for i, axis, a, b in ((0, "x", "left", "right"), (1, "y", "top", "bottom")):
        if axis not in axes or hi[i] - lo[i] > 2:
            continue
        caps = int(border.get(a) or 0) + int(border.get(b) or 0)
        base = max(lo[i], 1)
        lo[i] = max(int(round(base * low)), min(base, caps + 4))
        hi[i] = max(int(round(base * high)), base + 1)
        synth.append(axis)
    return {"min": lo, "max": hi, **({"synthetic": synth} if synth else {})}


def corner_zoom(sprite: Image.Image, border: dict, size: list[int], factor: int = 4, span: int = 48) -> Image.Image:
    """The top-left corner of the sprite drawn 9-sliced at `size`, enlarged `factor` x with
    nearest neighbour, past the end of the caps so a notch or a cut arc shows (review B14)."""
    img = render(sprite, border, *size)
    w = min(img.width, max(int(border.get("left") or 0), 8) + span)
    h = min(img.height, max(int(border.get("top") or 0), 8) + span)
    crop = img.crop((0, 0, w, h))
    k = max(1, min(factor, 640 // max(w, h, 1)))
    return on_checker(crop.resize((w * k, h * k), Image.NEAREST), 10 * k)


def previews(sprite: Image.Image, border: dict, smallest: list[int], largest: list[int]) -> dict[str, Image.Image]:
    """{"min", "max", "corner"}: the sprite 9-sliced at the smallest and the largest size, and
    the corner of the largest enlarged."""
    return {"min": on_checker(render(sprite, border, *smallest)),
            "max": on_checker(render(sprite, border, *largest)),
            "corner": corner_zoom(sprite, border, largest)}
