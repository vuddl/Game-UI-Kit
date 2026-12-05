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


# Raw OCR detections per (pixels, background), kept for the life of the
# process: baked_text and composite_parts read the same sprite, and OCR is
# the slow part (about 1 s per sprite and background).
_OCR_CACHE: dict[tuple, list[dict]] = {}
_OCR_CACHE_MAX = 4096


def _ocr_on_background(rgba: np.ndarray, bg: tuple) -> list[dict]:
    """Detections holding at least one letter/digit, for the sprite over `bg`.
    Cached by sha256 of the pixels (shape included) and the background."""
    rgba = np.ascontiguousarray(rgba)
    key = (hashlib.sha256(rgba.tobytes()).hexdigest(), rgba.shape, tuple(bg))
    hit = _OCR_CACHE.get(key)
    if hit is not None:
        return [dict(d) for d in hit]
    im = Image.fromarray(rgba, "RGBA")
    canvas = Image.new("RGBA", im.size, (*bg, 255))
    canvas.alpha_composite(im)
    arr = np.asarray(canvas.convert("RGB"))[..., ::-1].copy()
    result, _ = ocr_engine()(arr)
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
    if len(_OCR_CACHE) >= _OCR_CACHE_MAX:
        _OCR_CACHE.clear()
    _OCR_CACHE[key] = dets
    return [dict(d) for d in dets]


_SHAPE_CHARS = frozenset("0Oo1Il")


def _shape_chars_only(text: str) -> bool:
    """'00011', 'OO', '1001': two or more letters/digits, every one a circle or a bar."""
    chars = _ALNUM.findall(text)
    return len(chars) >= 2 and all(c in _SHAPE_CHARS for c in chars)


def _one_repeated_char(text: str) -> bool:
    """'111', '77', 'AA': every letter/digit is the same character."""
    chars = {c.upper() for c in _ALNUM.findall(text)}
    return len(chars) == 1


def ocr_text(
    rgba: np.ndarray,
    backgrounds=((128, 128, 128), (0, 0, 0)),
    min_conf: float = 0.6,
    min_chars: int = 2,
    single_char_min_conf: float = 0.85,
    single_char_classes: str = "digit",
    require_all_backgrounds: bool = False,
    allow_single_char: bool = True,
    repeat_char_min_conf: float = 0.0,
    confirm_min_conf: float = 0.5,
    shape_char_min_conf: float = 0.0,
) -> list[dict]:
    """Run OCR on the sprite composited over each background; return text hits.

    A detection is a hit when it holds:
    - at least `min_chars` (2) letters/digits with confidence >= `min_conf`;
      with `require_all_backgrounds` (the sprite gates pass True), also on
      EVERY background a reading of >= 2 letters/digits at the same place
      (boxes overlap, IoU > 0.3) with confidence >= `confirm_min_conf` (0.5;
      the reading may differ, OCR garbles decorated lettering differently per
      backdrop); a string of one repeated character ('111', '77', 'AA') needs
      confidence >= `repeat_char_min_conf` (the sprite gates pass 0.95; the
      default 0 keeps the old rule for other callers), since vents, stripes
      and pixel steps read as runs of 1/7/A; a string made ONLY of the glyphs
      that plain shapes look like, circles and bars (0 O o 1 I l: '00011',
      'OO', '1001'), needs confidence >= `shape_char_min_conf` (the sprite
      gates pass 0.9; default 0 = old rule): bubbles in a spray bottle read as
      '00011' at 0.53-0.67 on the real AS94 run of 05/12, while drawn digits
      ('100') read above it; or
    - with `allow_single_char`, exactly one letter/digit of an allowed class
      (`single_char_classes`: "digit", "alnum"; default digit) with
      confidence >= `single_char_min_conf` (0.85) on EVERY background, same
      character, overlapping boxes.
    Real text is drawn to read on any backdrop, while pixel texture read as
    letters usually shows on one backdrop only. Lone symbols ('+', star) are
    never text. A single letter is usually an icon glyph read as text (X of a
    close icon, a bump read as 'C'), hence digits only by default.
    The defaults (`require_all_backgrounds=False`, `repeat_char_min_conf=0`)
    keep the old any-background rule for other callers (PSD delivery OCR).
    Not user-approved thresholds: the every-background rule for
    multi-character hits with its 0.5 confirmation floor, 0.95 for
    repeated-character strings, 0.9 for circle/bar-only strings, and digits-only
    0.85 for single characters ("chưa được người dùng chốt").
    Raw OCR results are cached per process by sha256 of the pixels.
    """
    def multi(d, floor=min_conf):
        if d["chars"] < min_chars or d["confidence"] < floor:
            return False
        if _shape_chars_only(d["text"]) and d["confidence"] < shape_char_min_conf:
            return False
        return not (_one_repeated_char(d["text"]) and d["confidence"] < repeat_char_min_conf)

    per_bg: list[list[dict]] = []
    for bg in backgrounds:
        per_bg.append(_ocr_on_background(rgba, bg))
        if not require_all_backgrounds and any(multi(d) for d in per_bg[-1]):
            break  # any-background rule: a multi-character hit needs no second background

    found: list[dict] = []
    for dets in per_bg:
        for d in dets:
            if not multi(d):
                continue
            if require_all_backgrounds and not all(
                any(multi(o, confirm_min_conf) and _iou(o["box"], d["box"]) > 0.3 for o in other)
                for other in per_bg
            ):
                continue
            if not any(f["text"] == d["text"] and _iou(f["box"], d["box"]) > 0.5 for f in found):
                found.append(d)
    if found or not allow_single_char or len(per_bg) < len(backgrounds):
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


def kit_root_of(png: Path, max_up: int = 8) -> Path | None:
    """The kit a sprite file belongs to, also for a delivered copy under export/delivery/:
    the nearest ancestor holding components/masters.json and manifest.json."""
    d = Path(png).resolve().parent
    for _ in range(max_up):
        if (d / "components" / "masters.json").is_file() and (d / "manifest.json").is_file():
            return d
        if d.parent == d:
            break
        d = d.parent
    return None


def kit_entry_of(spec: dict, png: Path) -> tuple[Path | None, dict | None]:
    """(kit, the manifest entry whose pixels are this file, else whose `file` it is)."""
    ctx = spec.get("context") or {}
    kit = Path(ctx["kit"]) if ctx.get("kit") else kit_root_of(png)
    if kit is None:
        return None, None
    elements = manifest_elements(kit)
    sha = sha256_file(png)
    entry = next((e for e in elements.values() if isinstance(e, dict) and e.get("pixel_sha256") == sha), None)
    if entry is None:
        tail = Path(png).as_posix().lower()
        entry = next((e for e in elements.values() if isinstance(e, dict) and e.get("file")
                      and tail.endswith("/" + str(e["file"]).lower().lstrip("./"))), None)
    return kit, entry


def kit_master_of(kit: Path, entry: dict) -> dict | None:
    """The components/masters.json record of the entry's component, or None."""
    try:
        masters = read_json(Path(kit) / "components" / "masters.json").get("components") or {}
    except (ValueError, OSError):
        return None
    rec = masters.get(entry.get("component"))
    return rec if isinstance(rec, dict) else None


def dup_features(rgba: np.ndarray, side: int = 64, alpha_cut: int = 128) -> dict:
    """What the near-duplicate rule compares (S3/N3, review B6): pHash (as `phash`), the aspect
    of the bbox(alpha >= alpha_cut), the sprite stretched to side x side, and `detail`: the
    share of interior pixels (alpha mask eroded 2 px) whose luminance changes by more than 8
    levels to a neighbour. A flat shape (one colour, no drawing inside) has detail near 0:
    its pHash only reads the silhouette, so two flat shapes of different colours collide."""
    from scipy import ndimage

    box = alpha_bbox(rgba, alpha_cut - 1)
    crop = rgba[box[1]:box[3], box[0]:box[2]] if box else rgba
    small = np.asarray(Image.fromarray(np.ascontiguousarray(crop), "RGBA").resize((side, side), Image.LANCZOS)).astype(float)
    mask = small[..., 3] >= alpha_cut
    lum = small[..., :3].mean(axis=2)
    grad = np.maximum(np.abs(np.diff(lum, axis=0, append=lum[-1:])), np.abs(np.diff(lum, axis=1, append=lum[:, -1:])))
    inner = ndimage.binary_erosion(mask, iterations=2)
    detail = float((grad[inner] > 8).mean()) if inner.any() else 0.0
    return {"phash": phash(rgba, alpha_cut=alpha_cut), "aspect": crop.shape[1] / max(1, crop.shape[0]),
            "small": small, "mask": mask, "detail": detail}


def mean_delta_e(a: dict, b: dict) -> float | None:
    """Mean CIEDE2000 between two dup_features over the pixels opaque in both (None: no overlap)."""
    from skimage.color import deltaE_ciede2000, rgb2lab

    both = a["mask"] & b["mask"]
    if not both.any():
        return None
    la, lb = rgb2lab(a["small"][..., :3] / 255.0), rgb2lab(b["small"][..., :3] / 255.0)
    return float(deltaE_ciede2000(la, lb)[both].mean())


def mask_iou(a: dict, b: dict) -> float:
    inter = (a["mask"] & b["mask"]).sum()
    union = (a["mask"] | b["mask"]).sum()
    return float(inter / union) if union else 0.0
