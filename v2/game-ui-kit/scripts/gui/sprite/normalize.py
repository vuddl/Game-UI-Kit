"""ONE normalisation for every sprite, whatever its source (SX-148): clean alpha,
trim, size by the plan (S2 / N4), pad to a multiple of 4 (N1).

Fixed component (icon, item, art...): the master is scaled DOWN to its largest
placement, never up. Stretchable component: scaled so the axis that does not
stretch matches the largest placement, then the uniform middle is collapsed to
a few pixels and the ends / corners are kept (the compact 9-slice source).
Thresholds come from the policy (gate values for N1/N2, `runner` values for the
rest); nothing is hard-coded here.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from ..policy import policy as P
from . import nineslice as NS


def ceil4(v: int, multiple: int = 4) -> int:
    return int(v) + (-int(v)) % multiple


def resize(arr: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """LANCZOS resize of uint8 RGBA with premultiplied alpha (no dark fringe).

    The colour of a partly transparent pixel is taken from a BILINEAR resize (a kernel without
    negative lobes), weighted by how transparent it is: LANCZOS rings at a sharp alpha edge,
    and un-premultiplying a faint pixel divides that ringing by a small alpha. A pale outline over a cyan key came out as
    (188, 255, 230) at alpha 41 instead of (219, 239, 227), and sprite.key_spill blocked a
    clean image (AS94 Shop bar_category, 06/12). Opaque pixels keep the LANCZOS result."""
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    if (arr.shape[1], arr.shape[0]) == (w, h):
        return arr
    src = Image.fromarray(arr, "RGBA").convert("RGBa")
    sharp = np.asarray(src.resize((w, h), Image.LANCZOS).convert("RGBA")).astype(np.float32)
    if sharp[..., 3].min() >= 255:
        return sharp.astype(np.uint8)
    soft = np.asarray(src.resize((w, h), Image.BILINEAR).convert("RGBA")).astype(np.float32)
    k = np.where(soft[..., 3:4] > 0, sharp[..., 3:4] / 255.0, 1.0)     # no colour there: keep LANCZOS
    out = sharp.copy()
    out[..., :3] = k * sharp[..., :3] + (1 - k) * soft[..., :3]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def clean(arr: np.ndarray) -> np.ndarray:
    """Clear what is not a pixel of the sprite: fully transparent colour, faint stray specks
    by the definition of N2 (sprite.alpha_specks), and fragments smaller than N2's area that
    touch the border of the cut (a piece of a neighbour or of the background, any alpha)."""
    from scipy import ndimage

    pol = P.load()
    thr = int(pol.value("sprite.alpha_specks", "alpha_threshold"))
    min_area = int(pol.value("sprite.alpha_specks", "min_component_area_px"))
    max_alpha = int(pol.value("sprite.alpha_specks", "speck_max_alpha"))
    out = arr.copy()
    alpha = out[..., 3]
    labels, n = ndimage.label(alpha > thr, structure=np.ones((3, 3), bool))
    if n > 1:
        idx = np.arange(1, n + 1)
        areas = ndimage.sum_labels(np.ones_like(alpha), labels, idx)
        peaks = ndimage.maximum(alpha, labels, idx)
        body = int(np.argmax(areas))
        objs = ndimage.find_objects(labels)
        h, w = alpha.shape
        for i, (a, m) in enumerate(zip(areas, peaks)):
            if i == body or a >= min_area:
                continue
            sl = objs[i]
            edge = sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == h or sl[1].stop == w
            # N2: a faint speck. Also, whatever its alpha, a fragment under min_area that touches the
            # border of the cut: a piece of what lay outside the cut, not of the sprite (real run 05/12:
            # one pixel of alpha 45 in a corner of the popup master widened its box by 46 px and every
            # size and aspect measured from it was wrong).
            if m <= max_alpha or edge:
                out[labels == i + 1] = 0
    out[out[..., 3] == 0] = 0
    return out


def trim(arr: np.ndarray) -> np.ndarray | None:
    """Crop to bbox(alpha > 0): shadow and glow are content (N1). None when nothing is visible."""
    mask = arr[..., 3] > 0
    if not mask.any():
        return None
    ys, xs = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    return arr[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


def pad4(arr: np.ndarray) -> tuple[np.ndarray, tuple[int, int]]:
    """Transparent padding so both sides divide by the policy multiple (4): at most
    multiple-1 px per axis, split between the two edges. -> (canvas, (left, top))."""
    m = int(P.load().value("sprite.canvas_multiple_of_4", "multiple"))
    h, w = arr.shape[:2]
    W, H = ceil4(w, m), ceil4(h, m)
    left, top = (W - w) // 2, (H - h) // 2
    out = np.zeros((H, W, 4), np.uint8)
    out[top:top + h, left:left + w] = arr
    return out, (left, top)


def cover(master: np.ndarray | None, placement: list[int], upscale_max: float) -> tuple[np.ndarray | None, dict]:
    """A full-screen background scene (user 06/12): scaled to COVER its placement (at most
    `upscale_max`), then cropped around the centre to the placement's proportions, the way a screen
    shows a background (v1 photoshop.md: "the uniform cover crop"). Never stretched on one axis."""
    if master is None or master.size == 0:
        return None, {"error": "EMPTY_SPRITE"}
    src = np.asarray(master[..., :4], dtype=np.uint8)
    h, w = src.shape[:2]
    mw, mh = ceil4(int(placement[0])), ceil4(int(placement[1]))   # a multiple of 4 by cropping, never a clear pad
    need = max(mw / w, mh / h)
    s = min(need, max(1.0, float(upscale_max)))
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    big = resize(src, (tw, th))
    cw, ch = min(tw, mw), min(th, mh)
    x0, y0 = (tw - cw) // 2, (th - ch) // 2
    out = np.ascontiguousarray(big[y0:y0 + ch, x0:x0 + cw])
    out[..., 3] = 255
    canvas, _ = pad4(out)                                         # only when the image fell short (upscale_needed)
    return canvas, {"mode": "cover", "master_size": [w, h], "scale": round(s, 4), "content": [cw, ch],
                    "cropped": [tw - cw, th - ch], "upscale_needed": bool(need > max(1.0, float(upscale_max)) + 1e-6),
                    **({"upscaled": round(s, 4)} if s > 1 else {})}


def fixed(master: np.ndarray | None, max_placement: list[int], upscale_max: float = 1.0) -> tuple[np.ndarray | None, dict]:
    """A component that does not stretch: its largest placement, scaled down only (S2), or up to
    `upscale_max` (a background scene larger than one generated image, user 06/12).
    A master whose aspect is within the policy snap ratio of the placement is fitted
    exactly; otherwise it keeps its aspect and the size gate judges the result."""
    snap = float(P.load().runner("normalize.aspect_snap_ratio"))
    if master is None:
        return None, {"error": "EMPTY_SPRITE"}
    src = trim(clean(master))
    if src is None:
        return None, {"error": "EMPTY_SPRITE"}
    h, w = src.shape[:2]
    mw, mh = int(max_placement[0]), int(max_placement[1])
    s = min(mw / w, mh / h, max(1.0, float(upscale_max)))
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    snapped = False
    up = max(1.0, float(upscale_max))
    if w * up >= mw and h * up >= mh and abs(tw - mw) <= snap * mw and abs(th - mh) <= snap * mh:
        tw, th, snapped = mw, mh, (tw, th) != (mw, mh)
    out = trim(clean(resize(src, (tw, th))))
    if out is None:
        return None, {"error": "EMPTY_SPRITE"}
    canvas, _ = pad4(out)
    return canvas, {"mode": "fixed", "master_size": [w, h], "scale": round(s, 4), "content": [out.shape[1], out.shape[0]],
                    "aspect_snapped": snapped, "upscale_needed": bool(w * up < mw or h * up < mh),
                    **({"upscaled": round(s, 4)} if s > 1 else {})}


def _collapse(arr: np.ndarray, axis: int, band: tuple[int, int], keep: int, inset: int) -> tuple[np.ndarray, int, int]:
    """Replace the uniform lines [band[0]+1 .. band[1]] along `axis` by `keep` copies of
    their mean line. -> (array, border before, border after)."""
    size = arr.shape[axis]
    a0, a1 = band[0] + 1 + inset, band[1] - inset            # first / last line of the middle
    before, after = a0, size - a1 - 1
    keep = keep + (-(before + keep + after)) % 4
    if a1 - a0 + 1 <= keep:                                  # already compact: keep it as drawn
        return arr, band[0] + 1, size - band[1] - 1
    take = (lambda s: arr[:, s]) if axis == 1 else (lambda s: arr[s])
    mid = take(slice(a0, a1 + 1)).astype(np.float64)
    weight = mid[..., 3:4] / 255.0                           # alpha-weighted mean colour of the middle
    mean_a = mid[..., 3:4].mean(axis=axis, keepdims=True)
    rgb = (mid[..., :3] * weight).sum(axis=axis, keepdims=True) / np.maximum(weight.sum(axis=axis, keepdims=True), 1e-6)
    line = np.clip(np.round(np.concatenate([rgb, mean_a], axis=-1)), 0, 255).astype(np.uint8)
    middle = np.repeat(line, keep, axis=axis)
    out = np.concatenate([take(slice(0, a0)), middle, take(slice(a1 + 1, size))], axis=axis)
    return out, before, after


GATE_RT = "sprite.nineslice_roundtrip"


def roundtrip_limits() -> dict:
    """The locked limits of the 9-slice round trip (the gate sprite.nineslice_roundtrip uses the same)."""
    pol = P.load()
    return {k: pol.value(GATE_RT, k) for k in ("diff_level", "max_bad_share", "max_bad_run_px")}


def roundtrip_ok(check: dict, limits: dict) -> bool:
    return (check["bad_share"] <= float(limits["max_bad_share"])
            and check["worst_run"] <= int(limits["max_bad_run_px"]))


def scaled_source(master: np.ndarray, scale: float) -> np.ndarray | None:
    """The master as the compact sprite saw it: cleaned, trimmed, at `scale` (before the middle was collapsed)."""
    src = trim(clean(master))
    if src is None:
        return None
    h, w = src.shape[:2]
    return trim(clean(resize(src, (round(w * scale), round(h * scale)))))


def _axis_border(axis_name: str, before: int, after: int) -> dict:
    border = {"left": 0, "right": 0, "top": 0, "bottom": 0}
    a, b = ("left", "right") if axis_name == "x" else ("top", "bottom")
    border[a], border[b] = int(before), int(after)
    return border


def compact(master: np.ndarray | None, axes: str, max_placement: list[int],
            min_placement: list[int] | None = None) -> tuple[np.ndarray | None, dict | None, dict]:
    """A stretchable component: (canvas, borders {left, right, top, bottom}, info).

    Per stretch axis: find the band of lines that are really one line (NS.stretch_band),
    collapse it, then CHECK: the result drawn 9-sliced at the size of the master must give
    the master back (NS.roundtrip, limits of the gate sprite.nineslice_roundtrip). A band
    that fails is narrowed twice; an axis that still fails is not compacted
    (`info["skipped_axes"]`): the sprite keeps its full size on that axis and has no border
    there. That is only allowed when no placement needs the axis to stretch
    (`min_placement` == `max_placement` on it); otherwise
    (None, None, {"error": "NINESLICE_NO_UNIFORM_BAND"}): the component cannot be 9-sliced
    as drawn. No axis left -> the sprite is built as a fixed one (borders None)."""
    pol = P.load()
    tol = float(pol.runner("nineslice.band_tolerance"))
    ref_tol = float(pol.runner("nineslice.band_ref_tolerance"))
    ref_max = max(ref_tol, float(pol.runner("nineslice.band_ref_tolerance_max")))
    share = float(pol.runner("nineslice.band_min_share"))
    keep = int(pol.runner("nineslice.center_keep_px"))
    inset = int(pol.runner("nineslice.band_inset_px"))
    slack = float(pol.runner("nineslice.same_size_ratio"))
    limits = roundtrip_limits()
    if master is None:
        return None, None, {"error": "EMPTY_SPRITE"}
    src = trim(clean(master))
    if src is None:
        return None, None, {"error": "EMPTY_SPRITE"}
    h, w = src.shape[:2]
    mw, mh = int(max_placement[0]), int(max_placement[1])
    lw, lh = (int(min_placement[0]), int(min_placement[1])) if min_placement else (mw, mh)
    must = ("x" if mw - lw > max(2, slack * mw) else "") + ("y" if mh - lh > max(2, slack * mh) else "")
    s = {"x": mh / h, "y": mw / w}.get(axes, min(mw / w, mh / h))
    s = min(s, 1.0)
    out = trim(clean(resize(src, (round(w * s), round(h * s)))))
    if out is None:
        return None, None, {"error": "EMPTY_SPRITE"}
    source = out
    border = {"left": 0, "right": 0, "top": 0, "bottom": 0}
    bands, skipped = {}, {}
    for axis_name, axis, a, b in (("x", 1, "left", "right"), ("y", 0, "top", "bottom")):
        if axis_name not in axes:
            continue
        # The widest band (over the tolerance levels) whose 9-slice still gives the master back: a slow texture or gradient
        # inside a panel may collapse when the round trip holds; an arc never does (A3).
        done, check, band, found = None, {"bad_share": None, "worst_run": None}, None, False
        for level in sorted({ref_max, (ref_max + ref_tol) / 2, ref_tol}, reverse=True):
            band = NS.stretch_band(out.astype(np.float64), axis, tol, share, level)
            if band is None:
                continue
            for attempt in range(3):                            # the band as found, then narrowed twice
                cut = attempt * max(2, (band[1] - band[0]) // 8)
                b0, b1 = band[0] + cut, band[1] - cut
                if b1 - b0 < max(4, keep):
                    break
                cand, before, after = _collapse(out, axis, (b0, b1), keep, inset)
                check = NS.roundtrip(out, cand, _axis_border(axis_name, before, after), float(limits["diff_level"]))
                if roundtrip_ok(check, limits):
                    if done is None or b1 - b0 > done[3][1] - done[3][0]:
                        done = (cand, before, after, [int(b0), int(b1)])
                    break
            found = found or band is not None
        if not found:
            skipped[axis_name] = {"reason": "no band of identical lines"}
            continue
        if done is None:
            band = band or (0, 0)
            skipped[axis_name] = {"reason": "the 9-slice does not give the master back", "band": [int(band[0]), int(band[1])],
                                  "bad_share": check["bad_share"], "worst_run": check["worst_run"]}
            continue
        out, border[a], border[b], bands[axis_name] = done
    blocked = [x for x in skipped if x in must]
    if blocked:
        return None, None, {"error": "NINESLICE_NO_UNIFORM_BAND", "axis": blocked[0], "skipped_axes": skipped,
                            "must_stretch": must, "scaled": [source.shape[1], source.shape[0]]}
    if skipped:
        left_axes = "".join(x for x in axes if x not in skipped)
        if left_axes:
            canvas, border, info = compact(master, left_axes, max_placement, min_placement)
        else:
            (canvas, info), border = fixed(master, max_placement), None
        info = dict(info, requested_axes=axes, skipped_axes=skipped)
        info.setdefault("axes", "")
        return canvas, border, info
    sizes = [[lw, lh], [mw, mh]]
    check = NS.roundtrip(source, out, border, float(limits["diff_level"]), sizes)
    if not roundtrip_ok(check, limits):                         # both axes together (corners): never ship it unchecked
        return None, None, {"error": "NINESLICE_NO_UNIFORM_BAND", "axis": axes, "roundtrip": check,
                            "scaled": [source.shape[1], source.shape[0]]}
    content_border = dict(border)
    canvas, (left, top) = pad4(out)
    H, W = canvas.shape[:2]
    if "x" in axes:
        border["left"] += left
        border["right"] += W - out.shape[1] - left
    if "y" in axes:
        border["top"] += top
        border["bottom"] += H - out.shape[0] - top
    return canvas, {k: int(v) for k, v in border.items()}, {
        "mode": "nine", "axes": axes, "master_size": [w, h], "scale": round(s, 4), "bands": bands,
        "scale_exact": s, "source_size": [source.shape[1], source.shape[0]],
        "content": [out.shape[1], out.shape[0]], "content_border": {k: int(v) for k, v in content_border.items()},
        "roundtrip": check,
        "upscale_needed": bool(("x" not in axes and w < mw) or ("y" not in axes and h < mh))}
