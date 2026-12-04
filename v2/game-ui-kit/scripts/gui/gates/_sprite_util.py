"""Pixel helpers shared by the sprite gates (gates/sprite.py).

Everything here measures pixels; nothing reads case ids or file names.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from PIL import Image

# ---------------------------------------------------------------- loading


def as_paths(value: Any) -> list[Path]:
    """`spec['path']` is one Path or a list of Paths."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [Path(v) for v in value]
    return [Path(value)]


def load_rgba(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- geometry


def alpha_bbox(rgba: np.ndarray, threshold: int = 0) -> tuple[int, int, int, int] | None:
    """(x0, y0, x1, y1) exclusive of pixels with alpha > threshold, or None."""
    mask = rgba[..., 3] > threshold
    if not mask.any():
        return None
    ys = np.flatnonzero(mask.any(axis=1))
    xs = np.flatnonzero(mask.any(axis=0))
    return int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1


def margins(rgba: np.ndarray, threshold: int = 0) -> dict[str, int] | None:
    box = alpha_bbox(rgba, threshold)
    if box is None:
        return None
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = box
    return {"left": x0, "top": y0, "right": w - x1, "bottom": h - y1}


def components(mask: np.ndarray, connectivity: int = 8) -> tuple[np.ndarray, int]:
    from scipy import ndimage

    structure = np.ones((3, 3), bool) if connectivity == 8 else None
    labels, n = ndimage.label(mask, structure=structure)
    return labels, int(n)


def longest_run(flags: Iterable[bool]) -> int:
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


# ---------------------------------------------------------------- colour

HUE_BIN_DEG = 15
N_HUE_BINS = 360 // HUE_BIN_DEG


def hue_data(rgba: np.ndarray, sat_min: int = 90, val_min: int = 80):
    """Return (visible mask, chromatic mask, hue bin per pixel)."""
    rgb = Image.fromarray(np.ascontiguousarray(rgba[..., :3]), "RGB")
    hsv = np.asarray(rgb.convert("HSV")).astype(np.int32)
    visible = rgba[..., 3] >= 128
    chroma = visible & (hsv[..., 1] >= sat_min) & (hsv[..., 2] >= val_min)
    hue_deg = hsv[..., 0] * 360 // 256
    return visible, chroma, hue_deg // HUE_BIN_DEG


def hue_clusters(rgba: np.ndarray, bin_floor: float = 0.02, min_mass: float = 0.10) -> list[dict]:
    """Group saturated pixels into hue families.

    Histogram of hue in 15-degree bins (fraction of visible pixels); bins at or
    above `bin_floor` that touch each other (circularly) form one cluster.
    Clusters below `min_mass` of visible pixels are dropped. Two clusters are
    therefore always separated by at least one near-empty hue bin.
    """
    visible, chroma, bins = hue_data(rgba)
    n_vis = int(visible.sum())
    if n_vis == 0:
        return []
    hist = np.bincount(bins[chroma].ravel(), minlength=N_HUE_BINS)[:N_HUE_BINS] / n_vis
    on = hist >= bin_floor
    if on.all():
        groups = [list(range(N_HUE_BINS))]
    else:
        start = int(np.flatnonzero(~on)[0])
        groups, cur = [], []
        for k in range(N_HUE_BINS):
            i = (start + k) % N_HUE_BINS
            if on[i]:
                cur.append(i)
            elif cur:
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
    out = []
    for g in groups:
        mass = float(hist[g].sum())
        if mass < min_mass:
            continue
        ang = np.deg2rad(np.array(g) * HUE_BIN_DEG + HUE_BIN_DEG / 2)
        w = hist[g]
        centre = math.degrees(math.atan2((np.sin(ang) * w).sum(), (np.cos(ang) * w).sum())) % 360
        out.append({"bins": g, "hue_deg": round(centre, 1), "fraction": round(mass, 4)})
    out.sort(key=lambda c: -c["fraction"])
    return out


def fraction_in_bins(rgba: np.ndarray, bin_ids: list[int]) -> float:
    visible, chroma, bins = hue_data(rgba)
    n_vis = int(visible.sum())
    if n_vis == 0:
        return 0.0
    return float((chroma & np.isin(bins, bin_ids)).sum()) / n_vis


# ---------------------------------------------------------------- pHash


def phash(rgba: np.ndarray, size: int = 128, alpha_cut: int = 128):
    """crop bbox(alpha>=128); resize 128 LANCZOS; over RGB(128,128,128); L; phash 8."""
    import imagehash

    box = alpha_bbox(rgba, alpha_cut - 1)
    im = Image.fromarray(rgba, "RGBA")
    if box is not None:
        im = im.crop(box)
    im = im.resize((size, size), Image.LANCZOS)
    bg = Image.new("RGBA", im.size, (128, 128, 128, 255))
    bg.alpha_composite(im)
    return imagehash.phash(bg.convert("L"), hash_size=8)


# ---------------------------------------------------------------- OCR

_OCR = None


def ocr_engine():
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR

        _OCR = RapidOCR()
    return _OCR


_ALNUM = re.compile(r"[0-9A-Za-z]")


def ocr_text(rgba: np.ndarray, backgrounds=((128, 128, 128), (0, 0, 0)), min_conf: float = 0.6) -> list[dict]:
    """Run OCR on the sprite composited over each background.

    Keeps detections with confidence >= min_conf that contain at least one
    letter or digit (lone symbols like '+' or a star are not text).
    """
    eng = ocr_engine()
    found: list[dict] = []
    im = Image.fromarray(rgba, "RGBA")
    for bg in backgrounds:
        canvas = Image.new("RGBA", im.size, (*bg, 255))
        canvas.alpha_composite(im)
        arr = np.asarray(canvas.convert("RGB"))[..., ::-1].copy()
        result, _ = eng(arr)
        for box, text, conf in result or []:
            conf = float(conf)
            if conf < min_conf or not _ALNUM.search(text):
                continue
            pts = np.array(box, dtype=float)
            found.append(
                {
                    "text": text,
                    "confidence": round(conf, 3),
                    "box": [int(pts[:, 0].min()), int(pts[:, 1].min()), int(pts[:, 0].max()), int(pts[:, 1].max())],
                    "background": list(bg),
                }
            )
        if found:
            break
    return found
