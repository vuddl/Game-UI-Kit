"""Composite gates: popup backdrop and per-region fidelity of an assembled screen."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._params import typed
from . import _cut_edges as CE
from ._data_common import (
    gray,
    hex_rgb,
    item_box,
    item_name,
    laplacian_variance,
    layout_items,
    load_json,
    load_rgb,
    sobel_sum,
    ssim_gray,
    context,
    pair_paths,
)


# ------------------------------------------------------------ popup backdrop

_BLUR_SIGMAS = (0.5, 1, 2, 4, 8, 14, 24)


def _backdrop_measure(cand: np.ndarray, parent: np.ndarray, params: dict) -> dict:
    """N13 measures plus diagnosis measures (the latter never decide pass/fail)."""
    from scipy import ndimage

    opacity = float(params.get("dim_opacity", 0.8))
    color = hex_rgb(params.get("dim_color", "#000000"))
    tol = float(params.get("tolerance_per_channel", 1))
    noise_tol = float(params.get("noise_tolerance_per_channel", 8))
    expected = np.round(parent * (1.0 - opacity) + color * opacity)

    dev = np.abs(cand - expected).max(axis=-1)
    within = float((dev <= tol).mean())
    within_noise = float((dev <= noise_tol).mean())
    mae = float(np.abs(cand - expected).mean())

    # N13 detail metric: Laplacian variance of candidate / of the expected image.
    lv_exp = laplacian_variance(gray(expected))
    gc, gp = gray(cand - color * opacity), gray(parent)
    lv_cand = laplacian_variance(gray(cand))  # a constant dim colour does not change it
    hf_ratio = lv_cand / lv_exp if lv_exp > 1e-9 else 1.0

    # Diagnosis: model the candidate as  k * blur_sigma(parent)  (sigma 0 = no blur).
    # k is the median ratio over non-dark pixels, robust to a local mismatch
    # (e.g. a popup left in the crop) that would bias a least-squares fit.
    def model(src: np.ndarray) -> tuple[float, float, float]:
        m = src > 8.0
        if m.sum() >= 100:
            k = float(np.median(gc[m] / src[m]))
        else:
            k = float((src * gc).sum() / max((src * src).sum(), 1e-9))
        r = np.abs(gc - k * src)
        return k, float(r.mean()), float((r <= noise_tol).mean())

    k0, resid0, expl0 = model(gp)
    best = (None, k0, resid0, expl0)
    for sigma in _BLUR_SIGMAS:
        k, r, e = model(ndimage.gaussian_filter(gp, sigma))
        if r < best[2]:
            best = (sigma, k, r, e)
    sigma, k_best, resid_best, expl_best = best
    lv_par = laplacian_variance(gp)
    norm_detail = lv_cand / (k_best * k_best * lv_par) if k_best > 1e-6 and lv_par > 1e-9 else 1.0

    bad = dev > noise_tol
    bbox = None
    if bad.any():
        ys, xs = np.nonzero(bad)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    return {
        "within_tolerance": round(within, 5),
        "within_noise_tolerance": round(within_noise, 5),
        "mae": round(mae, 3),
        "highfreq_ratio": round(hf_ratio, 4),
        "dim_factor": round(k_best, 4),
        "dim_factor_unblurred": round(k0, 4),
        "expected_factor": round(1.0 - opacity, 4),
        "detail_ratio_scale_normalised": round(norm_detail, 4),
        "residual_unblurred": round(resid0, 3),
        "best_blur_sigma": sigma,
        "residual_best_model": round(resid_best, 3),
        "explained_by_parent": round(expl_best, 4),
        "deviating_fraction": round(float(bad.mean()), 5),
        "deviating_bbox": bbox,
    }


def _backdrop_codes(m: dict, params: dict) -> list[str]:
    """Pass/fail strictly by N13; the codes only say which cause fits best.

    The candidate is "explained by the parent" when >= min_explained_fraction
    (0.9) of its pixels sit within the noise tolerance of k * blur(parent) for
    the best k and blur. Only then can the difference be a dim factor or a blur;
    otherwise the backdrop was built from another/rebuilt parent, or something
    covers part of it (deviating_bbox says where).
    """
    min_frac = float(params.get("min_fraction_within_tolerance", 0.99))
    min_hf = float(params.get("min_highfreq_ratio", 0.9))
    factor_tol = float(params.get("dim_factor_tolerance", 0.01))
    blur_allowed = bool(params.get("blur_allowed", False))
    min_explained = float(params.get("min_explained_fraction", 0.9))

    passes = m["within_tolerance"] >= min_frac and (blur_allowed or m["highfreq_ratio"] >= min_hf)
    if passes:
        return []
    explained = m["explained_by_parent"] >= min_explained
    codes: list[str] = []
    if not blur_allowed:
        # A blur must explain at least half of the unblurred residual, or the
        # pixels already match and only the detail is lost.
        blur_fits = m["best_blur_sigma"] is not None and m["residual_best_model"] <= 0.5 * m["residual_unblurred"]
        detail_lost = m["detail_ratio_scale_normalised"] < min_hf or m["highfreq_ratio"] < min_hf
        if detail_lost and ((explained and blur_fits) or m["within_tolerance"] >= min_frac):
            codes.append("BACKDROP_BLURRED")
    if explained and abs(m["dim_factor"] - m["expected_factor"]) > factor_tol:
        codes.append("BACKDROP_DIM_MISMATCH")
    if codes:
        return codes
    if explained and m["within_noise_tolerance"] >= min_frac:
        # Right parent, right factor, no blur, only small deviations everywhere
        # (re-encoding / compression / noise).
        return ["BACKDROP_PIXEL_NOISE"]
    return ["BACKDROP_PARENT_MISMATCH"]


@gate("composite.popup_backdrop")
def popup_backdrop(spec, params):
    """Popup backdrop = approved parent screen x (1 - dim), no blur (T5, N13).

    Pass/fail is N13 only: >= 99% of pixels within ±1 per channel of
    round(parent*(1-opacity) + dim_color*opacity) (default black, 0.8) and the
    Laplacian variance keeps >= 0.9x that of the expected image.
    On failure the cause is diagnosed from a model candidate ≈ k·blur(parent):
    BACKDROP_BLURRED (detail lost and a blur explains the pixels),
    BACKDROP_DIM_MISMATCH (parent explains the pixels but k is off by > 0.01,
    e.g. stacked dim 0.04), BACKDROP_PIXEL_NOISE (right parent, factor and
    sharpness; >= 99% within ±noise_tolerance_per_channel (8) but not ±1:
    compression or noise), BACKDROP_PARENT_MISMATCH (the parent does not
    explain the pixels: rebuilt/other parent or content covering part of it),
    BACKDROP_SIZE_MISMATCH. Input: pair [candidate, parent] (or one path plus
    `parent`/`reference`); optional full_candidate/full_reference checked too.
    """
    pair = pair_paths(spec, ("parent", "reference"))
    if pair is None:
        return GateResult.failed("BACKDROP_PARENT_MISSING", note="input needs [candidate, parent]")
    pairs = [("crop", pair[0], pair[1])]
    if spec.get("full_candidate") is not None and spec.get("full_reference") is not None:
        pairs.append(("full", spec["full_candidate"], spec["full_reference"]))

    codes: list[str] = []
    details: dict = {}
    for label, cp, pp in pairs:
        cand, parent = load_rgb(Path(cp)), load_rgb(Path(pp))
        if cand.shape != parent.shape:
            codes.append("BACKDROP_SIZE_MISMATCH")
            details[label] = {"candidate": cand.shape[:2], "parent": parent.shape[:2]}
            continue
        m = _backdrop_measure(cand, parent, params)
        details[label] = m
        for c in _backdrop_codes(m, params):
            if c not in codes:
                codes.append(c)
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)


# ----------------------------------------------------------- region fidelity

def _regions(spec: dict, params: dict, size: tuple[int, int]) -> dict[str, tuple[int, int, int, int]]:
    """Regions as [x0, y0, x1, y1] clipped to the image.

    From the layout given as input context `layout` (one region per item box)
    and from params `extra_text_regions` ({name: [x0, y0, x1, y1]}).
    """
    w, h = size
    out: dict[str, tuple[int, int, int, int]] = {}
    skip_families = tuple(params.get("exclude_families", ["guides/"]))
    layout_path = context(spec, "layout")
    if layout_path is not None:
        layout = load_json(layout_path)
        for i, item in enumerate(layout_items(layout)):
            element = str(item.get("element", ""))
            group = str(item.get("group", "")).lower()
            if element.startswith(skip_families) or "placeholder" in group or item.get("role") == "guide":
                continue  # ad/guide placeholders are not UI content
            box = item_box(item)
            if box is None:
                continue
            x, y, bw, bh = box
            out[item_name(item, i)] = (int(round(x)), int(round(y)), int(round(x + bw)), int(round(y + bh)))
    for name, box in (params.get("extra_text_regions") or {}).items():
        out[name] = tuple(int(v) for v in box)
    clipped = {}
    for name, (x0, y0, x1, y1) in out.items():
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        if x1 - x0 >= 2 and y1 - y0 >= 2:
            clipped[name] = (x0, y0, x1, y1)
    return clipped


def _aligned(gc: np.ndarray, gr: np.ndarray, box: tuple[int, int, int, int], max_shift: int, top_k: int = 4):
    """Best SSIM of the reference region against the candidate shifted by up to ±max_shift px.

    Shifts are ranked by mean absolute difference; SSIM is computed for the
    unshifted window and the top_k ranked shifts. Returns
    (ssim, (dx, dy), candidate window, reference window); windows are cropped to
    the part that stays inside the candidate image.
    """
    x0, y0, x1, y1 = box
    h, w = gc.shape

    def window(dx: int, dy: int):
        cx0, cy0 = max(0, x0 + dx), max(0, y0 + dy)
        cx1, cy1 = min(w, x1 + dx), min(h, y1 + dy)
        if cx1 - cx0 < 2 or cy1 - cy0 < 2:
            return None
        a = gc[cy0:cy1, cx0:cx1]
        b = gr[cy0 - dy:cy1 - dy, cx0 - dx:cx1 - dx]
        return a, b

    def mad(dx: int, dy: int) -> float:
        wnd = window(dx, dy)
        return float(np.abs(wnd[0] - wnd[1]).mean()) if wnd is not None else float("inf")

    # Rank every shift by mean absolute difference (cheap), then take the best
    # SSIM among the unshifted window and the few closest shifts.
    shifts = [(dx, dy) for dy in range(-max_shift, max_shift + 1) for dx in range(-max_shift, max_shift + 1)]
    ranked = sorted(shifts, key=lambda d: mad(*d))[:top_k]
    best = (-2.0, 0, 0)
    for dx, dy in dict.fromkeys([(0, 0), *ranked]):
        wnd = window(dx, dy)
        if wnd is not None:
            best = max(best, (ssim_gray(*wnd), dx, dy))
    s, dx, dy = best
    a, b = window(dx, dy)
    return s, (dx, dy), a, b


@gate("composite.region_fidelity")
@typed(exclude_families="str_list", extra_text_regions="dict", edge_ratio_range="number_pair", cut_edge="dict")
def region_fidelity(spec, params):
    """Assembled screen vs approved image, measured per region, never globally (K2, N6).

    Regions come from the layout (input context `layout`, one per item box)
    plus params `extra_text_regions` ([x0,y0,x1,y1]). Per region, grayscale,
    after searching the candidate shift within ±max_shift_px (6) that gives the
    best SSIM (an element moved by a few px is not missing content):
    - Sobel edge-sum ratio below edge_ratio_range[0] (0.8) -> REGION_CONTENT_MISSING;
      above range[1] (1.25) -> REGION_CONTENT_ADDED.
    - aligned SSIM < ssim_floor (0.80): REGION_MISALIGNED when the best shift is
      not zero and gained >= min_alignment_gain (0.02) over the unshifted SSIM
      (content present but placed off and still too different), else
      REGION_CONTENT_MISSING.
    - aligned SSIM in [0.80, 0.95): passes, listed under details.needs_review
      (REGION_NEEDS_REVIEW). A region that only reaches its score after a
      shift is listed under details.misaligned (review code REGION_MISALIGNED,
      not blocking, N6 decides).
    - CUT_EDGE (blocks, whatever the SSIM): a long pixel-straight edge in the
      candidate that the approved image does not have at that place (an opaque
      rectangular crop pasted over a shape; method and thresholds, chưa được
      người dùng chốt: _cut_edges). A blocked region is never in needs_review.
    details.region_verdicts: one final verdict per region (pass / review /
    block) with its reasons.
    Whole-image metrics are not used. Ad/guide placeholders (element family in
    params.exclude_families, default "guides/", or group containing
    "placeholder") are not UI regions. Input: pair [candidate, approved] (or one
    path plus `reference`).
    """
    pair = pair_paths(spec, ("reference", "approved"))
    if pair is None:
        return GateResult.failed("REGION_REFERENCE_MISSING", note="input needs [candidate, approved image]")
    cand, ref = load_rgb(pair[0]), load_rgb(pair[1])
    if cand.shape != ref.shape:
        return GateResult.failed("REGION_SIZE_MISMATCH", candidate=cand.shape[:2], reference=ref.shape[:2])
    regions = _regions(spec, params, (ref.shape[1], ref.shape[0]))
    if not regions:
        return GateResult.failed("REGIONS_MISSING", note="no layout context and no extra regions")

    floor = float(params.get("ssim_floor", 0.80))
    review = float(params.get("ssim_review", 0.95))
    lo, hi = (float(v) for v in params.get("edge_ratio_range", (0.8, 1.25)))
    max_shift = int(params.get("max_shift_px", 6))
    min_gain = float(params.get("min_alignment_gain", 0.02))
    gc, gr = gray(cand), gray(ref)

    measures, missing, added, misaligned_fail, misaligned, needs_review = {}, [], [], [], [], []
    for name, box in regions.items():
        x0, y0, x1, y1 = box
        s0 = ssim_gray(gc[y0:y1, x0:x1], gr[y0:y1, x0:x1])
        if s0 >= review or max_shift <= 0:
            s, shift, a, b = s0, (0, 0), gc[y0:y1, x0:x1], gr[y0:y1, x0:x1]
        else:
            s, shift, a, b = _aligned(gc, gr, box, max_shift)
        er_ref = sobel_sum(b)
        ratio = sobel_sum(a) / er_ref if er_ref > 1e-6 else 1.0
        shifted = shift != (0, 0) and s - s0 >= min_gain
        measures[name] = {"ssim": round(s, 4), "ssim_unshifted": round(s0, 4), "shift": list(shift),
                          "edge_ratio": round(ratio, 4), "box": [x0, y0, x1, y1]}
        if ratio < lo:
            missing.append(name)
        elif ratio > hi:
            added.append(name)
        elif s < floor:
            (misaligned_fail if shifted else missing).append(name)
        else:
            if shifted:
                misaligned.append(name)
            if s < review:
                needs_review.append(name)

    cfg = CE.settings(params)
    cuts = {}
    for name, box in regions.items():
        e = CE.find_cut_edges(cand, ref, box, cfg)
        if e:
            cuts[name] = e
    verdicts = {}
    for name in regions:
        reasons = [f"CUT_EDGE: straight {e['orientation']} edge at {e['at'] + 1} "
                   f"({e['length']} px) not in the approved image (opaque rectangular crop)" for e in cuts.get(name, [])]
        for lst, why in ((missing, "REGION_CONTENT_MISSING"), (added, "REGION_CONTENT_ADDED"),
                         (misaligned_fail, "REGION_MISALIGNED")):
            if name in lst:
                reasons.append(why)
        if reasons:
            verdicts[name] = {"verdict": "block", "reasons": reasons}
        elif name in needs_review:
            verdicts[name] = {"verdict": "review", "reasons": ["REGION_NEEDS_REVIEW"]}
        else:
            verdicts[name] = {"verdict": "pass", "reasons": []}
    needs_review = [n for n in needs_review if verdicts[n]["verdict"] != "block"]
    misaligned = [n for n in misaligned if verdicts[n]["verdict"] != "block"]

    codes = []
    if missing:
        codes.append("REGION_CONTENT_MISSING")
    if added:
        codes.append("REGION_CONTENT_ADDED")
    if misaligned_fail:
        codes.append("REGION_MISALIGNED")
    if cuts:
        codes.append("CUT_EDGE")
    details = {"regions": measures, "missing": missing, "added": added, "misaligned_below_floor": misaligned_fail,
               "misaligned": misaligned, "needs_review": needs_review, "max_shift_px": max_shift,
               "cut_edges": cuts, "region_verdicts": verdicts,
               "blocked": sorted(n for n, v in verdicts.items() if v["verdict"] == "block"),
               "cut_edge_thresholds": {**cfg, "status": CE.THRESHOLD_STATUS}}
    review_codes = (["REGION_NEEDS_REVIEW"] if needs_review else []) + (["REGION_MISALIGNED"] if misaligned else [])
    if review_codes:
        details["review_codes"] = review_codes
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)
