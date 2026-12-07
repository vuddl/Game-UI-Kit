"""Background removal and cutting of a generated sheet or a single image.

Moved from the old uikit.py (extract_alpha, clean_edges, label_regions,
reading_order). Two rules changed, each explained at its function: clean_edges
(a thin outline is not unmixed into the inside colour) and the rows of
reading_order. The CLI and the manifest writes are gone. An image without transparency and without a flat border is NOT an
error here: it is returned opaque (`key` None, `flat` False) and the sprite
gates decide (an icon with its background is blocked by
sprite.opaque_background; a full-canvas background is fine).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ALPHA_FLOOR = 8


def load(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA")).astype(float)


def border_key(rgb: np.ndarray) -> tuple[np.ndarray, float]:
    """(most common border colour, share of the border within 20 of it)."""
    edge = np.concatenate([rgb[:4].reshape(-1, 3), rgb[-4:].reshape(-1, 3),
                           rgb[:, :4].reshape(-1, 3), rgb[:, -4:].reshape(-1, 3)])
    # The most common colour: a median falls between the two tones of a fake checkerboard.
    bins, counts = np.unique((edge // 16).astype(int), axis=0, return_counts=True)
    dominant = bins[counts.argmax()] * 16 + 8
    near = edge[np.abs(edge - dominant).max(axis=1) <= 24]
    key = np.median(near, axis=0)
    return key, float((np.abs(edge - key).max(axis=1) <= 20).mean())


def key_share(rgb: np.ndarray, key) -> np.ndarray:
    """How much of the key's colour a pixel carries, 0..1 (can be < 0 for the opposite hue).

    The chroma of a pixel (its colour minus its grey level) is projected on the chroma of
    the key. A mix of the key with grey, black or white (a shadow, a glow, a highlight)
    carries exactly the key's share; a colour of another hue carries little or none. Key
    colours are saturated, so their chroma is never zero."""
    key = np.asarray(key, dtype=float)
    kc = key - key.mean()
    norm = float((kc ** 2).sum())
    rgb = np.asarray(rgb, dtype=float)
    chroma = rgb - rgb.mean(axis=-1, keepdims=True)
    return (chroma @ kc) / max(norm, 1e-6)


def _key_cos(rgb: np.ndarray, key) -> np.ndarray:
    """Cosine between each pixel's chroma and the key's: 1 for the key's own hue, near 0 or below for
    a colour that only shares one channel with it. A grey pixel (no chroma) gives 0."""
    kc = np.asarray(key, dtype=float) - float(np.mean(key))
    rgb = np.asarray(rgb, dtype=float)
    chroma = rgb - rgb.mean(axis=-1, keepdims=True)
    norm = np.linalg.norm(chroma, axis=-1) * max(float(np.linalg.norm(kc)), 1e-6)
    return np.where(norm > 1e-6, (chroma @ kc) / np.maximum(norm, 1e-6), 0.0)


def _touching(mask: np.ndarray, seed: np.ndarray) -> np.ndarray:
    """Pixels of `mask` 8-connected (through `mask | seed`) to a `seed` pixel."""
    from scipy import ndimage

    labels, n = ndimage.label(mask | seed, structure=np.ones((3, 3), bool))
    if n == 0:
        return np.zeros_like(mask)
    hit = np.zeros(n + 1, bool)
    hit[np.unique(labels[seed])] = True
    hit[0] = False
    return mask & hit[labels]


def _absorb(body: np.ndarray, soft: np.ndarray, colour: np.ndarray, tol: float, steps: int) -> np.ndarray:
    """Grow `body` into `soft` through pixels of the same colour (max channel within `tol`
    of an 8-neighbour already in the body), at most `steps` pixels deep. -> the new body."""
    body = body.copy()
    H, W = body.shape
    for _ in range(max(0, steps)):
        grow = np.zeros_like(body)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not (dy or dx):
                    continue
                ys, yd = slice(max(0, dy), H + min(0, dy)), slice(max(0, -dy), H + min(0, -dy))
                xs, xd = slice(max(0, dx), W + min(0, dx)), slice(max(0, -dx), W + min(0, -dx))
                near = body[ys, xs] & soft[yd, xd] & ~body[yd, xd]
                same = np.abs(colour[ys, xs] - colour[yd, xd]).max(axis=-1) <= tol
                grow[yd, xd] |= near & same
        if not grow.any():
            break
        body |= grow
    return body


def extract_alpha(rgba: np.ndarray, tolerance: int = 24, ramp: int = 0, min_flat_share: float = 0.9,
                  soft_min: float = 0.1, soft_max_px: int = 24, absorb_tol: float = 16,
                  conflict_min_cos: float = 0.5) -> dict:
    """{"rgba" (float), "key" (colour or None), "source": "alpha" | "key" | "opaque", "flat_share",
    "soft_px"}.

    Real transparency is kept (alpha below ALPHA_FLOOR becomes 0). Otherwise the
    flat border colour is the key and is removed:
    - background: within `tolerance` of the key.
    - soft zone (review A4): pixels that still carry part of the key's colour (key_share >
      `soft_min`) and touch the background through such pixels: a soft shadow, a glow, an
      anti-aliased edge drawn over the key. Each is UNMIXED: alpha = 1 - its key share and the
      key is taken out of its colour (despill), so a shadow over green becomes a
      half-transparent dark pixel, not a band of dark green. The old rule made alpha binary.
    - edges: a soft pixel next to the solid body that lies on the line from the key to a body
      colour is unmixed against that colour instead (clean_edges), which is exact for
      anti-aliasing of a coloured outline.
    - key-coloured art: a soft-zone pixel deeper than `soft_max_px` from the background is
      not a shadow but art drawn in (or near) the key's hue (a purple gem on magenta). It is
      kept opaque, the body grows from it through pixels of the same colour
      (`absorb_tol`), and `key_conflict_px` counts such pixels: the caller blocks the image
      when the key was too close to the art (the background must then be another colour).
      Only a pixel whose colour leans the key's way (cosine of its chroma with the key's at least
      `conflict_min_cos`) is counted: a dark navy carries a little of cyan's blue by projection but
      is no cyan art (AS94 Shop panel_catalog 07/12: its navy header line blocked a clean image).
    No transparency and no flat border -> the image stays opaque. `ramp` is kept for callers
    of the old signature and ignored.
    """
    from scipy import ndimage

    rgba = rgba.copy()
    if (rgba[..., 3] < 16).mean() > 0.02:
        rgba[rgba[..., 3] < ALPHA_FLOOR] = 0
        return {"rgba": rgba, "key": None, "source": "alpha", "flat_share": None, "soft_px": 0, "key_conflict_px": 0,
                "key_conflict_share": 0.0}
    rgb = rgba[..., :3]
    key, share = border_key(rgb)
    if share < min_flat_share:
        return {"rgba": rgba, "key": None, "source": "opaque", "flat_share": round(share, 4), "soft_px": 0,
                "key_conflict_px": 0, "key_conflict_share": 0.0}
    source = rgb.copy()
    dist = np.abs(rgb - key).max(axis=2)
    background = dist <= tolerance
    ks = np.clip(key_share(source, key), 0, 1)
    soft = _touching((ks > soft_min) & ~background, background)
    depth = ndimage.distance_transform_edt(~background)
    deep = soft & (depth > soft_max_px)
    body = (~background & ~soft) | deep
    if deep.any():
        body = _absorb(body, soft, source, absorb_tol, int(soft_max_px))
    soft &= ~body
    alpha = np.where(background, 0.0, 1.0)
    a = 1 - ks[soft]
    alpha[soft] = a
    live = a > 0.03
    unmixed = (source[soft] - (1 - a[:, None]) * key) / np.maximum(a[:, None], 1e-6)
    rgb[soft] = np.where(live[:, None], np.clip(unmixed, 0, 255), 0)
    clean_edges(source, rgb, alpha, dist, key, tolerance=tolerance, body=body, soft=soft)
    rgba[..., 3] = alpha * 255
    rgba[alpha <= 0.03] = 0
    visible = int((~background).sum())
    conflict = int((deep & (_key_cos(source, key) >= conflict_min_cos)).sum())
    return {"rgba": rgba, "key": key, "source": "key", "flat_share": round(share, 4), "soft_px": int(soft.sum()),
            "key_conflict_px": conflict, "key_conflict_share": round(conflict / max(visible, 1), 4)}


def clean_edges(source: np.ndarray, rgb: np.ndarray, alpha: np.ndarray, dist: np.ndarray,
                key: np.ndarray, radius: int = 2, tolerance: float = 24,
                body: np.ndarray | None = None, soft: np.ndarray | None = None) -> None:
    """Unmix the pixels next to the background, in place.

    An edge pixel is a blend of the key and a colour of the sprite. It is unmixed
    against the neighbour (within `radius`) that EXPLAINS it: the pixel must lie on
    the line from the key to that neighbour's colour (within `tolerance` per
    channel); among those, the neighbour furthest from the key is the unblended
    colour. A pixel no neighbour explains is a colour of its own (a thin outline
    in another colour than the inside) and stays as it is (opaque, or unmixed by
    its key share in the soft zone). The old rule took the neighbour furthest from
    the key whatever its colour, which turned such an outline into a half-transparent
    copy of the inside. `body`: pixels whose colour may explain a neighbour (default:
    every visible pixel); `soft`: soft-zone pixels, edges too.
    """
    background = Image.fromarray(((alpha <= 0.03) * 255).astype(np.uint8))
    near = background.filter(ImageFilter.MaxFilter(radius * 2 + 1))
    edge = (np.asarray(near) > 0) & (alpha > 0.03)
    if soft is not None:
        edge |= soft & (alpha > 0.03)
    ys, xs = np.nonzero(edge)
    if len(ys) == 0:
        return
    H, W = dist.shape
    src = source[ys, xs]
    rel = src - key
    best_len = np.zeros(len(ys))
    amount = np.ones(len(ys))
    pure = src.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if not (dy or dx):
                continue
            ny, nx = ys + dy, xs + dx
            ok = (ny >= 0) & (ny < H) & (nx >= 0) & (nx < W)      # a neighbour across the canvas edge is not adjacent
            cy, cx = np.clip(ny, 0, H - 1), np.clip(nx, 0, W - 1)
            if body is not None:
                ok &= body[cy, cx]
            cand = source[cy, cx]
            direction = cand - key
            length = (direction ** 2).sum(axis=1)
            a = (rel * direction).sum(axis=1) / np.maximum(length, 1)
            resid = np.abs(rel - a[:, None] * direction).max(axis=1)
            good = ok & (length > 1600) & (a >= 0) & (a <= 1.02) & (resid <= tolerance) & (length > best_len)
            best_len[good] = length[good]
            amount[good] = a[good]
            pure[good] = cand[good]
    found = best_len > 0
    new_alpha = alpha[ys, xs]
    new_alpha[found] = np.clip(amount[found], 0, 1)
    alpha[ys, xs] = new_alpha
    mixed = found & (new_alpha < 0.98)
    out = rgb[ys, xs]
    out[mixed] = pure[mixed]
    keep = found & ~mixed                                    # explained as the body colour itself: opaque, as drawn
    out[keep] = src[keep]
    if soft is None:
        out[~found] = src[~found]
    rgb[ys, xs] = out


def label_regions(mask: np.ndarray, gap: int) -> tuple[np.ndarray, int]:
    """Label 8-connected regions on a grid of gap-sized cells, so near parts stay together."""
    from scipy import ndimage

    h, w = mask.shape
    rows, cols = np.arange(0, h, gap), np.arange(0, w, gap)
    grid = np.logical_or.reduceat(np.logical_or.reduceat(mask, rows, axis=0), cols, axis=1)
    labels, count = ndimage.label(grid, structure=np.ones((3, 3), bool))
    full = np.repeat(np.repeat(labels, gap, axis=0), gap, axis=1)[:h, :w]
    return full, int(count)


def reading_order(boxes: list[dict]) -> list[dict]:
    """Rows top to bottom, then left to right. A box belongs to the current row when its
    vertical centre lies inside the row (the row grows to its tallest box), so elements of
    different heights drawn on one line stay one row. (The old rule compared with the first
    box of the row only and split such a line.)"""
    rows: list[dict] = []
    for box in sorted(boxes, key=lambda b: (b["y0"], b["x0"])):
        center = (box["y0"] + box["y1"]) / 2
        if rows and rows[-1]["y0"] <= center <= rows[-1]["y1"]:
            rows[-1]["boxes"].append(box)
            rows[-1]["y1"] = max(rows[-1]["y1"], box["y1"])
        else:
            rows.append({"y0": box["y0"], "y1": box["y1"], "boxes": [box]})
    import functools

    def before(a: dict, b: dict) -> int:
        # In a row grown by a tall element, two boxes stacked in one column (they overlap
        # horizontally by half the narrower one) read top to bottom (review B8).
        overlap = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]) + 1
        if overlap >= 0.5 * min(a["x1"] - a["x0"] + 1, b["x1"] - b["x0"] + 1):
            return -1 if a["y0"] < b["y0"] else 1 if a["y0"] > b["y0"] else 0
        return -1 if a["x0"] < b["x0"] else 1 if a["x0"] > b["x0"] else 0

    return [b for row in rows for b in sorted(row["boxes"], key=functools.cmp_to_key(before))]


def match_cells(boxes: list[dict], expected: list[tuple[float, float]], margin: float) -> dict:
    """Do the regions, in reading order, have the proportions of the elements asked for in
    that order (review B8)? `expected`: (w, h) of each requested element, in request order.

    Cost of pairing a region with an element: |ln(region aspect / element aspect)|. The
    reading-order pairing is compared with the cheapest pairing (Hungarian). -> {"ok",
    "order_cost", "best_cost", "best": [index of the region for each element]}; ok is
    False when the cheapest pairing is another one and cheaper by more than `margin`
    (then the names cannot be given by reading order alone)."""
    from scipy.optimize import linear_sum_assignment

    n = len(boxes)
    if n != len(expected) or n == 0:
        return {"ok": False, "order_cost": None, "best_cost": None, "best": []}
    box_ar = np.array([(b["x1"] - b["x0"] + 1) / max(1, b["y1"] - b["y0"] + 1) for b in boxes], float)
    exp_ar = np.array([w / max(h, 1e-6) for w, h in expected], float)
    cost = np.abs(np.log(box_ar[None, :] / exp_ar[:, None]))        # [element, region]
    rows, cols = linear_sum_assignment(cost)
    best = [int(c) for _, c in sorted(zip(rows, cols))]
    order_cost = float(cost[np.arange(n), np.arange(n)].sum())
    best_cost = float(cost[rows, cols].sum())
    ok = best == list(range(n)) or order_cost - best_cost <= margin
    return {"ok": bool(ok), "order_cost": round(order_cost, 3), "best_cost": round(best_cost, 3), "best": best}


def numbered_preview(rgba: np.ndarray, boxes: list[dict], names: list[str], max_side: int = 1024) -> Image.Image:
    """The cut sheet over a grey checker with every region boxed, numbered in reading
    order and labelled with the name it will get: for the model to check before the
    masters are written (review B8)."""
    from PIL import ImageDraw, ImageFont

    img = Image.fromarray(np.clip(np.round(rgba), 0, 255).astype(np.uint8), "RGBA")
    h, w = rgba.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    tone = np.where(((xx // 16) + (yy // 16)) % 2 == 0, 170, 130).astype(np.uint8)
    back = Image.fromarray(np.dstack([tone, tone, tone, np.full_like(tone, 255)]), "RGBA")
    back.alpha_composite(img)
    draw = ImageDraw.Draw(back)
    size = max(14, min(w, h) // 40)
    try:
        font = ImageFont.truetype("arial.ttf", size)
    except OSError:
        font = ImageFont.load_default()
    for i, box in enumerate(boxes):
        draw.rectangle((box["x0"], box["y0"], box["x1"], box["y1"]), outline=(255, 0, 0, 255), width=max(2, size // 6))
        label = f"{i + 1}. {names[i] if i < len(names) else '?'}"
        tw = draw.textlength(label, font=font)
        y = max(0, box["y0"] - size - 6)
        draw.rectangle((box["x0"], y, box["x0"] + tw + 8, y + size + 6), fill=(255, 255, 255, 230))
        draw.text((box["x0"] + 4, y + 2), label, fill=(200, 0, 0, 255), font=font)
    out = back.convert("RGB")
    if max(out.size) > max_side:
        out.thumbnail((max_side, max_side), Image.LANCZOS)
    return out


def regions(rgba: np.ndarray, gap: int = 6, min_area: int = 64) -> tuple[list[dict], np.ndarray, int]:
    """(boxes in reading order, label image, number of dropped specks). Each box:
    {"index", "area", "x0", "y0", "x1", "y1"} (inclusive)."""
    from scipy import ndimage

    mask = rgba[..., 3] >= ALPHA_FLOOR
    labels, count = label_regions(mask, max(1, int(gap)))
    labels = np.where(mask, labels, 0)
    boxes, dropped = [], 0
    for index, sl in enumerate(ndimage.find_objects(labels), 1):
        if sl is None:
            continue
        area = int((labels[sl] == index).sum())
        if area < min_area:
            dropped += 1
            continue
        boxes.append({"index": index, "area": area, "x0": sl[1].start, "y0": sl[0].start,
                      "x1": sl[1].stop - 1, "y1": sl[0].stop - 1})
    return reading_order(boxes), labels, dropped


def _box_gap(a: dict, b: dict) -> int:
    """Pixels of background between two boxes (0 when they touch or overlap): the larger of the
    horizontal and the vertical gap."""
    dx = max(0, max(a["x0"], b["x0"]) - min(a["x1"], b["x1"]) - 1)
    dy = max(0, max(a["y0"], b["y0"]) - min(a["y1"], b["y1"]) - 1)
    return max(dx, dy)


def merge_parts(boxes: list[dict], labels: np.ndarray, want: int, max_gap: int) -> tuple[list[dict], np.ndarray, list]:
    """An element drawn in separate pieces (a speaker and its sound waves, a phone between two
    vibration brackets) is found as several regions. When there are MORE regions than requested
    elements, the two closest regions are joined while their gap is at most `max_gap` px (well
    under the gap the request asks between elements), until the count matches.
    -> (boxes in reading order, label image, [[kept index, joined index, gap], ...])."""
    boxes = [dict(b) for b in boxes]
    labels = labels.copy()
    joined = []
    while len(boxes) > want:
        best = None
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                g = _box_gap(boxes[i], boxes[j])
                if best is None or g < best[0]:
                    best = (g, i, j)
        if best is None or best[0] > max_gap:
            break
        g, i, j = best
        a, b = boxes[i], boxes.pop(j)
        labels[labels == b["index"]] = a["index"]
        a.update(area=a["area"] + b["area"], x0=min(a["x0"], b["x0"]), y0=min(a["y0"], b["y0"]),
                 x1=max(a["x1"], b["x1"]), y1=max(a["y1"], b["y1"]))
        joined.append([a["index"], b["index"], int(g)])
    return reading_order(boxes), labels, joined


def cut(rgba: np.ndarray, labels: np.ndarray, box: dict) -> np.ndarray:
    """The pixels of one region as uint8 RGBA (other regions inside its box are cleared)."""
    ys, xs = slice(box["y0"], box["y1"] + 1), slice(box["x0"], box["x1"] + 1)
    crop = rgba[ys, xs].copy()
    crop[labels[ys, xs] != box["index"]] = 0
    return np.clip(np.round(crop), 0, 255).astype(np.uint8)


def whole(rgba: np.ndarray) -> np.ndarray | None:
    """Everything visible as ONE sprite (single-image methods), cropped to its bbox, or None when empty."""
    mask = rgba[..., 3] >= ALPHA_FLOOR
    if not mask.any():
        return None
    ys, xs = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    crop = rgba[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1].copy()
    return np.clip(np.round(crop), 0, 255).astype(np.uint8)
