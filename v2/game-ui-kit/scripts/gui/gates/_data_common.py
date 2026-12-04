"""Shared helpers for the data / flow / composite / layout gates.

Most readers here understand the OLD skill's file layout (briefs/, mockups/,
.gui/, export/ reports; see rebuild/inventory/raw/F-scripts.md section 6).
They exist to catch wrong states in old kits. The rebuilt skill will define
its own schema and these readers will move to it.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Iterable

import numpy as np


# --------------------------------------------------------------------- files

def load_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_json_opt(path: Path) -> Any:
    p = Path(path)
    if not p.is_file():
        return None
    try:
        return load_json(p)
    except (OSError, ValueError):
        return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def first_path(value: Any) -> Path | None:
    """The input `path` may be a Path or a list of Paths; return the first."""
    if isinstance(value, (list, tuple)):
        return Path(value[0]) if value else None
    return Path(value) if value is not None else None


def context(spec: dict, name: str) -> Path | None:
    ctx = spec.get("context") or {}
    value = ctx.get(name)
    return Path(value) if value is not None else None


def kit_root_of_layout(layout_path: Path) -> Path:
    """A layout lives at <kit>/<dir>/<name>.json; the kit is two levels up."""
    return Path(layout_path).resolve().parent.parent


# ------------------------------------------------------------------- layouts

def layout_items(layout: dict) -> list[dict]:
    items = layout.get("items") if isinstance(layout, dict) else None
    return [i for i in items or [] if isinstance(i, dict)]


def item_name(item: dict, index: int) -> str:
    for key in ("name", "element", "text", "wf", "label"):
        value = item.get(key)
        if isinstance(value, str) and value:
            return value
    return f"item_{index}"


_ANCHOR = {
    "top-left": (0.0, 0.0), "top": (0.5, 0.0), "top-right": (1.0, 0.0),
    "left": (0.0, 0.5), "center": (0.5, 0.5), "right": (1.0, 0.5),
    "bottom-left": (0.0, 1.0), "bottom": (0.5, 1.0), "bottom-right": (1.0, 1.0),
}


def item_box(item: dict) -> tuple[float, float, float, float] | None:
    """[x, y, w, h] of a layout item; x/y follow its anchor (default top-left)."""
    try:
        x, y = float(item["x"]), float(item["y"])
        w, h = float(item["w"]), float(item["h"])
    except (KeyError, TypeError, ValueError):
        return None
    ax, ay = _ANCHOR.get(str(item.get("anchor", "top-left")).replace("_", "-"), (0.0, 0.0))
    return (x - ax * w, y - ay * h, w, h)


def is_box(value: Any) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) == 4
        and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)
    )


# ---------------------------------------------------------------------- text

def word_re(token: str) -> re.Pattern:
    """Match `token` not glued to other letters/digits (underscores allowed)."""
    return re.compile(r"(?<![0-9a-z])" + re.escape(token.lower()) + r"(?![0-9a-z])")


def clauses(text: str) -> Iterable[str]:
    for part in re.split(r"[;\n]|\.(?:\s|$)", text or ""):
        part = part.strip()
        if part:
            yield part


# -------------------------------------------------------------------- images

def load_rgb(path: Path) -> np.ndarray:
    from PIL import Image

    with Image.open(path) as im:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            arr = np.asarray(im, dtype=np.float64)
            # Composite over black only where alpha < 255; opaque images unchanged.
            a = arr[..., 3:4] / 255.0
            return arr[..., :3] * a
        return np.asarray(im.convert("RGB"), dtype=np.float64)


def gray(rgb: np.ndarray) -> np.ndarray:
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def laplacian_variance(g: np.ndarray) -> float:
    from scipy import ndimage

    return float(ndimage.laplace(g).var())


def sobel_sum(g: np.ndarray) -> float:
    from scipy import ndimage

    gx = ndimage.sobel(g, axis=1)
    gy = ndimage.sobel(g, axis=0)
    return float(np.hypot(gx, gy).sum())


def ssim_gray(a: np.ndarray, b: np.ndarray) -> float:
    from skimage.metrics import structural_similarity

    if min(a.shape) < 7:
        # Too small for the default window; fall back to a normalised MAE score.
        return float(1.0 - np.abs(a - b).mean() / 255.0)
    return float(structural_similarity(a, b, data_range=255.0))


def hex_rgb(value: str) -> np.ndarray:
    v = value.lstrip("#")
    return np.array([int(v[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


# -------------------------------------------------------------------- inputs

def pair_paths(spec: dict, reference_keys: tuple[str, ...] = ("reference",)) -> tuple[Path, Path] | None:
    """(candidate, reference) from a pair input.

    `path` may be a list [candidate, reference] or one Path; with one Path the
    reference comes from the first of `reference_keys` found in the spec or
    its context. None when no reference is given.
    """
    raw = spec.get("path")
    if isinstance(raw, (list, tuple)):
        if len(raw) >= 2:
            return Path(raw[0]), Path(raw[1])
        raw = raw[0] if raw else None
    if raw is None:
        return None
    for key in reference_keys:
        ref = spec.get(key)
        if isinstance(ref, dict):
            ref = ref.get("path")
        if ref is None:
            ref = (spec.get("context") or {}).get(key)
        if ref is not None:
            return Path(raw), Path(ref)
    return None
