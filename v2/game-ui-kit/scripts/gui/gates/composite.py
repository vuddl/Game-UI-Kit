"""Composite gates: popup backdrop and per-region fidelity of an assembled screen."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import GateResult, gate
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
)


# ------------------------------------------------------------ popup backdrop

def _backdrop_measure(cand: np.ndarray, parent: np.ndarray, params: dict) -> dict:
    opacity = float(params.get("dim_opacity", 0.8))
    color = hex_rgb(params.get("dim_color", "#000000"))
    tol = float(params.get("tolerance_per_channel", 1))
    expected = np.round(parent * (1.0 - opacity) + color * opacity)

    within = float((np.abs(cand - expected) <= tol).all(axis=-1).mean())
    mae = float(np.abs(cand - expected).mean())

    # Least-squares dim factor k in  cand - color*opacity ≈ k * parent.
    p = parent.reshape(-1)
    c = (cand - color * opacity).reshape(-1)
    k = float((p * c).sum() / max((p * p).sum(), 1e-9))

    # N13 detail metric: Laplacian variance of candidate / of the expected image.
    lv_exp = laplacian_variance(gray(expected))
    lv_cand = laplacian_variance(gray(cand))
    hf_ratio = lv_cand / lv_exp if lv_exp > 1e-9 else 1.0

    # Diagnosis only (which code to report). Detail normalised by the fitted
    # factor, so a wrong dim amount alone does not look like blur; and whether
    # some Gaussian blur of the parent explains the candidate much better.
    from scipy import ndimage

    gc, gp = gray(cand - color * opacity), gray(parent)

    def fit(src: np.ndarray) -> tuple[float, float]:
        kk = float((src * gc).sum() / max((src * src).sum(), 1e-9))
        return kk, float(np.abs(gc - kk * src).mean())

    k_gray, resid0 = fit(gp)
    lv_par = laplacian_variance(gp)
    norm_detail = lv_cand / (k_gray * k_gray * lv_par) if k_gray > 1e-6 and lv_par > 1e-9 else 1.0
    best_sigma, best_resid = None, resid0
    for sigma in (0.5, 1, 2, 4, 8, 14, 24):
        _, r = fit(ndimage.gaussian_filter(gp, sigma))
        if r < best_resid:
            best_sigma, best_resid = sigma, r
    return {
        "within_tolerance": round(within, 5),
        "mae": round(mae, 3),
        "dim_factor": round(k, 4),
        "expected_factor": round(1.0 - opacity, 4),
        "highfreq_ratio": round(hf_ratio, 4),
        "detail_ratio_scale_normalised": round(norm_detail, 4),
        "residual_unblurred": round(resid0, 3),
        "best_blur_sigma": best_sigma,
        "residual_best_blur": round(best_resid, 3),
    }


def _backdrop_codes(m: dict, params: dict) -> list[str]:
    min_frac = float(params.get("min_fraction_within_tolerance", 0.99))
    min_hf = float(params.get("min_highfreq_ratio", 0.9))
    factor_tol = float(params.get("dim_factor_tolerance", 0.01))
    blur_allowed = bool(params.get("blur_allowed", False))

    passes = m["within_tolerance"] >= min_frac and (blur_allowed or m["highfreq_ratio"] >= min_hf)
    if passes:
        return []
    codes: list[str] = []
    blur_explains = (
        m["best_blur_sigma"] is not None
        and m["residual_unblurred"] > 0.3  # above pure rounding noise (~0.16)
        and m["residual_best_blur"] < 0.6 * m["residual_unblurred"]
    )
    if not blur_allowed and m["detail_ratio_scale_normalised"] < min_hf and (
        blur_explains or m["within_tolerance"] >= min_frac or m["residual_unblurred"] < 1.0
    ):  # < 1.0: only slight softening everywhere, not different content
        codes.append("BACKDROP_BLURRED")
    if abs(m["dim_factor"] - m["expected_factor"]) > factor_tol:
        codes.append("BACKDROP_DIM_MISMATCH")
    elif not codes:
        # Right factor, not a blur, yet pixels disagree: dimmed from another parent.
        codes.append("BACKDROP_PARENT_MISMATCH")
    return codes


@gate("composite.popup_backdrop")
def popup_backdrop(spec, params):
    """Popup backdrop = approved parent screen x (1 - dim), no blur (T5, N13).

    Pass when >= 99% of pixels are within ±1 per channel of
    round(parent*(1-opacity) + dim_color*opacity) (default black, 0.8) and the
    Laplacian variance keeps >= 0.9x that of the expected image.
    On failure the cause is diagnosed: BACKDROP_BLURRED (detail ratio,
    normalised by the fitted dim factor, < 0.9 and a Gaussian blur of the
    parent explains the candidate at < half the residual), BACKDROP_DIM_MISMATCH
    (least-squares dim factor off by > 0.01, e.g. stacked dim 0.04),
    BACKDROP_PARENT_MISMATCH (factor right, no blur, pixels still differ: built
    from a rebuilt/other parent), BACKDROP_SIZE_MISMATCH. Input: pair
    [candidate, parent]; optional full_candidate/full_reference checked too.
    """
    pairs = []
    cand_path, parent_path = spec["path"][0], spec["path"][1]
    pairs.append(("crop", cand_path, parent_path))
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


@gate("composite.region_fidelity")
def region_fidelity(spec, params):
    """Assembled screen vs approved image, measured per region, never globally (K2, N6).

    Regions come from the layout (input context `layout`, one per item box)
    plus params `extra_text_regions` ([x0,y0,x1,y1]). Per region, grayscale:
    SSIM < ssim_floor (0.80) or Sobel edge-sum ratio below edge_ratio_range[0]
    (0.8) -> REGION_CONTENT_MISSING; ratio above range[1] (1.25) ->
    REGION_CONTENT_ADDED. SSIM in [0.80, 0.95) passes but is listed under
    details.needs_review (REGION_NEEDS_REVIEW). Whole-image metrics are not used.
    Ad/guide placeholders (element family in params.exclude_families, default
    "guides/", or group containing "placeholder") are not UI regions.
    """
    cand_path, ref_path = spec["path"][0], spec["path"][1]
    cand, ref = load_rgb(Path(cand_path)), load_rgb(Path(ref_path))
    if cand.shape != ref.shape:
        return GateResult.failed("REGION_SIZE_MISMATCH", candidate=cand.shape[:2], reference=ref.shape[:2])
    regions = _regions(spec, params, (ref.shape[1], ref.shape[0]))
    if not regions:
        return GateResult.failed("REGIONS_MISSING", note="no layout context and no extra regions")

    floor = float(params.get("ssim_floor", 0.80))
    review = float(params.get("ssim_review", 0.95))
    lo, hi = (float(v) for v in params.get("edge_ratio_range", (0.8, 1.25)))
    gc, gr = gray(cand), gray(ref)

    measures, missing, added, needs_review = {}, [], [], []
    for name, (x0, y0, x1, y1) in regions.items():
        a, b = gc[y0:y1, x0:x1], gr[y0:y1, x0:x1]
        s = ssim_gray(a, b)
        er_ref = sobel_sum(b)
        ratio = sobel_sum(a) / er_ref if er_ref > 1e-6 else 1.0
        measures[name] = {"ssim": round(s, 4), "edge_ratio": round(ratio, 4), "box": [x0, y0, x1, y1]}
        if s < floor or ratio < lo:
            missing.append(name)
        elif ratio > hi:
            added.append(name)
        elif s < review:
            needs_review.append(name)

    codes = []
    if missing:
        codes.append("REGION_CONTENT_MISSING")
    if added:
        codes.append("REGION_CONTENT_ADDED")
    details = {"regions": measures, "missing": missing, "added": added, "needs_review": needs_review}
    if needs_review:
        details["review_codes"] = ["REGION_NEEDS_REVIEW"]
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)
