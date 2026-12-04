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


def extract_alpha(rgba: np.ndarray, tolerance: int = 24, ramp: int = 0, min_flat_share: float = 0.9) -> dict:
    """{"rgba" (float), "key" (colour or None), "source": "alpha" | "key" | "opaque", "flat_share"}.

    Real transparency is kept (alpha below ALPHA_FLOOR becomes 0). Otherwise the
    flat border colour is the key: it becomes transparent and is unmixed from the
    soft edge pixels. No transparency and no flat border -> the image stays opaque.
    """
    rgba = rgba.copy()
    if (rgba[..., 3] < 16).mean() > 0.02:
        rgba[rgba[..., 3] < ALPHA_FLOOR] = 0
        return {"rgba": rgba, "key": None, "source": "alpha", "flat_share": None}
    rgb = rgba[..., :3]
    key, share = border_key(rgb)
    if share < min_flat_share:
        return {"rgba": rgba, "key": None, "source": "opaque", "flat_share": round(share, 4)}
    dist = np.abs(rgb - key).max(axis=2)
    alpha = (dist > tolerance).astype(float) if ramp == 0 else np.clip((dist - tolerance) / ramp, 0, 1)
    soft = (alpha > 0.03) & (alpha < 1)
    source = rgb.copy()
    rgb[soft] = np.clip((rgb[soft] - (1 - alpha[soft, None]) * key) / alpha[soft, None], 0, 255)
    clean_edges(source, rgb, alpha, dist, key, tolerance=tolerance)
    rgba[..., 3] = alpha * 255
    rgba[alpha <= 0.03] = 0
    return {"rgba": rgba, "key": key, "source": "key", "flat_share": round(share, 4)}


def clean_edges(source: np.ndarray, rgb: np.ndarray, alpha: np.ndarray, dist: np.ndarray,
                key: np.ndarray, radius: int = 2, tolerance: float = 24) -> None:
    """Unmix the pixels next to the background, in place.

    An edge pixel is a blend of the key and a colour of the sprite. It is unmixed
    against the neighbour (within `radius`) that EXPLAINS it: the pixel must lie on
    the line from the key to that neighbour's colour (within `tolerance` per
    channel); among those, the neighbour furthest from the key is the unblended
    colour. A pixel no neighbour explains is a colour of its own (a thin outline
    in another colour than the inside) and stays opaque. The old rule took the
    neighbour furthest from the key whatever its colour, which turned such an
    outline into a half-transparent copy of the inside.
    """
    background = Image.fromarray(((alpha <= 0.03) * 255).astype(np.uint8))
    near = background.filter(ImageFilter.MaxFilter(radius * 2 + 1))
    edge = (np.asarray(near) > 0) & (alpha > 0.03)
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
            cand = source[np.clip(ny, 0, H - 1), np.clip(nx, 0, W - 1)]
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
    out[~mixed] = src[~mixed]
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
    return [b for row in rows for b in sorted(row["boxes"], key=lambda b: b["x0"])]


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
