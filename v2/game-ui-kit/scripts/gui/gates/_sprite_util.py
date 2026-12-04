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


def _iou(a, b) -> float:
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def ocr_text(
    rgba: np.ndarray,
    backgrounds=((128, 128, 128), (0, 0, 0)),
    min_conf: float = 0.6,
    min_chars: int = 2,
    single_char_min_conf: float = 0.85,
    single_char_classes: str = "digit",
    require_all_backgrounds: bool = False,
) -> list[dict]:
    """Run OCR on the sprite composited over each background; return text hits.

    A detection is a hit when it holds:
    - at least `min_chars` (2) letters/digits with confidence >= `min_conf`, on
      any background; or
    - exactly one letter/digit of an allowed class (`single_char_classes`:
      "digit", "alnum"; default digit) with confidence >= `single_char_min_conf`
      (0.85) on EVERY background, same character, overlapping boxes.
    With `require_all_backgrounds`, multi-character hits must also be read on
    every background (same place). Lone symbols ('+', star) are never text. A single letter is usually an icon
    glyph read as text (X of a close icon, a bump read as 'C'), hence digits
    only by default; that default is not a user-approved threshold.
    """
    eng = ocr_engine()
    im = Image.fromarray(rgba, "RGBA")
    per_bg: list[list[dict]] = []
    for bg in backgrounds:
        canvas = Image.new("RGBA", im.size, (*bg, 255))
        canvas.alpha_composite(im)
        arr = np.asarray(canvas.convert("RGB"))[..., ::-1].copy()
        result, _ = eng(arr)
        dets = []
        for box, text, conf in result or []:
            n = len(_ALNUM.findall(text))
            if n == 0:
                continue
            pts = np.array(box, dtype=float)
            dets.append(
                {
                    "text": text,
                    "chars": n,
                    "confidence": round(float(conf), 3),
                    "box": [int(pts[:, 0].min()), int(pts[:, 1].min()), int(pts[:, 0].max()), int(pts[:, 1].max())],
                    "background": list(bg),
                }
            )
        per_bg.append(dets)
        if not require_all_backgrounds and any(d["chars"] >= min_chars and d["confidence"] >= min_conf for d in dets):
            break  # a multi-character hit needs no second background

    def multi(d):
        return d["chars"] >= min_chars and d["confidence"] >= min_conf

    found: list[dict] = []
    for dets in per_bg:
        for d in dets:
            if not multi(d):
                continue
            if require_all_backgrounds and not all(
                any(multi(o) and _iou(o["box"], d["box"]) > 0.3 for o in other) for other in per_bg
            ):
                continue
            if not any(f["text"] == d["text"] and _iou(f["box"], d["box"]) > 0.5 for f in found):
                found.append(d)
    if found or len(per_bg) < len(backgrounds):
        return found
    for d in per_bg[0]:
        if d["chars"] != 1 or d["confidence"] < single_char_min_conf:
            continue
        ch = _ALNUM.findall(d["text"])[0]
        if single_char_classes == "digit" and not ch.isdigit():
            continue
        if all(
            any(o["chars"] == 1 and _ALNUM.findall(o["text"])[0].upper() == ch.upper()
                and o["confidence"] >= single_char_min_conf and _iou(o["box"], d["box"]) > 0.3 for o in other)
            for other in per_bg[1:]
        ):
            found.append({**d, "single_char": True})
    return found


# ---------------------------------------------------------------- kit context

# Kit category folders (manifest key `<category>/<name>`, file
# `elements/<category>/<name>.png`) and the role they imply. Categories not
# listed give no role.
CATEGORY_ROLE = {
    "labels": "label", "label": "label", "texts": "text", "captions": "caption",
    "titles": "title_art", "lettering": "lettering", "logos": "logo",
    "icons": "icon", "items": "item", "symbols": "symbol",
    "art": "art", "illustrations": "illustration", "portraits": "portrait", "avatars": "avatar",
    "backgrounds": "background", "badges": "badge", "decor": "decor", "materials": "material",
    "buttons": "button", "controls": "control", "cards": "card", "panels": "panel",
    "popups": "popup", "bars": "bar", "frames": "frame", "ribbons": "ribbon",
    "navigation": "navigation", "offers": "offer",
}


def find_kit(spec: dict, png: Path | None = None, max_up: int = 6) -> Path | None:
    """The kit a sprite belongs to: `context.kit`, else the nearest ancestor
    folder of the PNG holding a manifest.json."""
    ctx = spec.get("context") or {}
    if ctx.get("kit"):
        return Path(ctx["kit"])
    if png is not None:
        d = Path(png).resolve().parent
        for _ in range(max_up):
            if (d / "manifest.json").is_file():
                return d
            if d.parent == d:
                break
            d = d.parent
    return None


def manifest_elements(kit: Path | None) -> dict:
    if kit is None or not (Path(kit) / "manifest.json").is_file():
        return {}
    try:
        data = read_json(Path(kit) / "manifest.json")
    except (ValueError, OSError):
        return {}
    els = data.get("elements", {}) if isinstance(data, dict) else {}
    return els if isinstance(els, dict) else {}


def element_for(png: Path, kit: Path | None) -> tuple[str | None, dict]:
    """Manifest key and entry whose `file` is this PNG (same path under the kit,
    or the PNG path ends with the entry's relative `file`)."""
    png = Path(png)
    tail = png.as_posix().lower()
    for key, el in manifest_elements(kit).items():
        f = el.get("file") if isinstance(el, dict) else None
        if not f:
            continue
        rel = Path(f).as_posix().lower().lstrip("./")
        if tail.endswith("/" + rel) or tail == rel:
            return key, el
    return None, {}


def infer_role(png: Path, params: dict, kit: Path | None) -> tuple[str | None, str]:
    """(role, source). Order: params.declared_role; manifest entry `role`; the
    manifest key category; the `elements/<category>/` folder of the file."""
    if params.get("declared_role"):
        return params["declared_role"], "params"
    key, el = element_for(png, kit)
    if el.get("role"):
        return str(el["role"]), "manifest.role"
    if key and "/" in key:
        cat = key.split("/", 1)[0].lower()
        if cat in CATEGORY_ROLE:
            return CATEGORY_ROLE[cat], f"manifest key {key}"
    parent = Path(png).parent
    if parent.parent.name.lower() == "elements" and parent.name.lower() in CATEGORY_ROLE:
        return CATEGORY_ROLE[parent.name.lower()], f"folder elements/{parent.name}"
    return None, "unknown"
