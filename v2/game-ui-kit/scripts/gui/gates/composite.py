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

def _seen_box(item: dict) -> tuple[float, float, float, float] | None:
    """item_box, cut to the item's `clip_box` (its mask in a scroll view) when it has one: the part of
    the item the screen shows. None when nothing of it shows."""
    box = item_box(item)
    cb = item.get("clip_box")
    if box is None or not (isinstance(cb, list) and len(cb) == 4 and all(isinstance(v, (int, float)) for v in cb)):
        return box
    x0, y0 = max(box[0], float(cb[0])), max(box[1], float(cb[1]))
    x1, y1 = min(box[0] + box[2], float(cb[0] + cb[2])), min(box[1] + box[3], float(cb[1] + cb[3]))
    return (x0, y0, x1 - x0, y1 - y0) if x1 > x0 and y1 > y0 else None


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
            box = _seen_box(item)                     # an item under a mask is measured where it shows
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


def _visible_masks(spec: dict, regions: dict, size: tuple[int, int], margin: int = 4,
                   items_too: bool = True) -> dict[str, np.ndarray]:
    """{region name: bool mask over its clipped box}: the pixels of the region that are not under a
    live text box (texts are drawn over every item) and, with `items_too`, not under the box of an
    item drawn after it (a higher z, else a later item). A sprite is not judged on a live label
    drawn over it (in a substitute font when the kit has none: regenerating the sprite cannot change
    that). Each covering box is grown by `margin` px (the stroke, shadow or outline that spills past
    it). The boxes of the layout's `placeholders` (S5: regions of the approved image that are not
    exported, an ad slot) are left out the same way, in every mode: nothing is assembled there, so
    a panel that holds an ad slot is not judged on it. Only for regions that come from the layout context."""
    layout_path = context(spec, "layout")
    if layout_path is None:
        return {}
    layout = load_json(layout_path)
    items = layout_items(layout)
    order = []
    for i, item in enumerate(items):
        box = _seen_box(item)
        z = item.get("z")
        order.append((item_name(item, i), (float(z) if isinstance(z, (int, float)) and not isinstance(z, bool) else float(i)),
                      i, box))
    texts = []
    for t in (layout.get("texts") if isinstance(layout, dict) else None) or []:
        b = t.get("box") if isinstance(t, dict) else None
        if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b):
            texts.append([float(v) for v in b])
    for ph in (layout.get("placeholders") if isinstance(layout, dict) else None) or []:
        b = ph.get("box") if isinstance(ph, dict) else None
        if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b):
            texts.append([float(v) for v in b])
    out = {}
    for name, z, i, _ in order:
        if name not in regions:
            continue
        x0, y0, x1, y1 = regions[name]
        mask = np.ones((y1 - y0, x1 - x0), bool)
        above = ([b for n2, z2, i2, b in order if b is not None and n2 != name and (z2, i2) > (z, i)]
                 if items_too else []) + texts
        for bx, by, bw, bh in above:
            ax0, ay0 = max(x0, int(round(bx)) - margin), max(y0, int(round(by)) - margin)
            ax1, ay1 = min(x1, int(round(bx + bw)) + margin), min(y1, int(round(by + bh)) + margin)
            if ax1 > ax0 and ay1 > ay0:
                mask[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = False
        out[name] = mask
    return out


def _layout_extras(spec: dict, kinds: list[str]) -> tuple[list[list[float]], set[str]]:
    """(boxes [x, y, w, h] of the live texts of the layout context, names of the items whose master is
    of a kind in `kinds`): what the script draws itself, and what was drawn again by image_gen."""
    layout_path = context(spec, "layout")
    if layout_path is None:
        return [], set()
    layout = load_json(layout_path)
    texts = []
    for t in (layout.get("texts") if isinstance(layout, dict) else None) or []:
        b = t.get("box") if isinstance(t, dict) else None
        if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b):
            texts.append([float(v) for v in b])
    names = {item_name(item, i) for i, item in enumerate(layout_items(layout))
             if isinstance(item, dict) and item.get("master_kind") in kinds}
    return texts, names


def _edge_owners(spec: dict):
    """f(cut edge) -> names of the layout items whose visible box the edge runs through (the sprites
    whose pixels make it)."""
    layout_path = context(spec, "layout")
    boxes = []
    if layout_path is not None:
        for i, item in enumerate(layout_items(load_json(layout_path))):
            b = _seen_box(item)
            if b is not None:
                boxes.append((item_name(item, i), b))

    def owners(e: dict) -> set[str]:
        f, t = e["span"]
        line = e["at"] + 0.5
        out = set()
        for name, (x, y, w, h) in boxes:
            (a0, a1), (b0, b1) = ((x, x + w), (y, y + h)) if e["orientation"] == "horizontal" else ((y, y + h), (x, x + w))
            if b0 - 1 <= line <= b1 + 1 and min(t, a1) > max(f, a0):
                out.add(name)
        return out

    return owners


def _in_text(e: dict, texts: list[list[float]], margin: int) -> float:
    """Largest share of the span of cut edge `e` that lies inside one live text box (grown by margin)."""
    f, t = e["span"]
    best = 0.0
    for x, y, w, h in texts:
        x0, y0, x1, y1 = x - margin, y - margin, x + w + margin, y + h + margin
        (a0, a1), (b0, b1) = ((x0, x1), (y0, y1)) if e["orientation"] == "horizontal" else ((y0, y1), (x0, x1))
        if b0 <= e["at"] + 0.5 <= b1:
            best = max(best, (min(t, a1) - max(f, a0)) / max(1, t - f))
    return best


def _sobel_map(g: np.ndarray) -> np.ndarray:
    from scipy import ndimage

    return np.hypot(ndimage.sobel(g, axis=1), ndimage.sobel(g, axis=0))


@gate("composite.region_fidelity")
@typed(exclude_families="str_list", extra_text_regions="dict", edge_ratio_range="number_pair", cut_edge="dict",
       shown_master_kinds="str_list", sprite_square_sides="list")
def region_fidelity(spec, params):
    """Assembled screen vs approved image, measured per region, never globally (K2, N6).

    Regions come from the layout (input context `layout`, one per item box)
    plus params `extra_text_regions` ([x0,y0,x1,y1]). Similarity is the shared
    metric M1 decided by the user 04/12/2026 (_fidelity, same as
    psd.fidelity_component and the delivery gates): SSIM of the luma after
    aligning the approved image on the region (±4% of its sides, scale
    0.95-1.05, NCC; replaces the old ±6 px gray search), cap 512 px, blur σ1.5,
    half resolution, plus mean ΔE00 of the same pair. Regions < 0.1% of the
    canvas are not measured. There is no PSD here, so no region counts as a text
    component (the SSIM rule applies to every region: fail-safe).
    M2: input.context.brief (briefs/export.json) declaring fidelity_mode "redraw"
    for the layout (input.layout or the stem of context.layout) lowers the block
    floor to SSIM < 0.45 / ΔE00 > 25 (review unchanged). Kept on top of M1, from
    the old gate (structure checks, every mode):
    - Sobel edge-sum ratio candidate / aligned reference below
      edge_ratio_range[0] (0.8) -> REGION_CONTENT_MISSING; above range[1] (1.25)
      -> REGION_CONTENT_ADDED (a label erased on a flat plaque keeps a fair SSIM
      but loses its edges).
    - M1 blocks (SSIM < floor or ΔE00 > delta_e_block): REGION_MISALIGNED when the
      alignment moved the region and gained >= min_alignment_gain (0.02) over the
      unaligned score, else REGION_CONTENT_MISSING.
    - review (SSIM < 0.95 or ΔE00 > 5): passes, listed under details.needs_review
      (REGION_NEEDS_REVIEW). A region that only reaches its score after alignment
      is listed under details.misaligned (review code REGION_MISALIGNED, not
      blocking).
    - live text left out (thử AS94 05/12; param `visible_only`: "text" default, "all", false):
      a region from the layout is measured without the boxes of the live texts over it, each
      grown by `occluder_margin_px` (4): SSIM map, ΔE00 and edge sums are taken over the rest.
      The label of a button is drawn by the script, in a substitute font when the kit has none:
      it is not the sprite, and a new image cannot change it. "all" also leaves out the boxes of
      the items drawn after the region's item (diagnosis only: on real screens the thin strips
      left between boxes judge the spill of the item on top, and an item resized in the plan
      shows only through it). A region with less than `min_visible_share` (0.1) of its box left
      is not measured (details.occluded); CUT_EDGE still runs on it.
    - placeholders left out (S5, user 05/12): the boxes of the layout's `placeholders` (an ad slot
      drawn on the approved image, declared in the plan and not exported) are left out of every
      region the same way as live texts. The assembled screen draws nothing there, so no
      REGION_CONTENT_MISSING is raised for the ad slot, and CUT_EDGE (edges of the CANDIDATE only)
      has nothing to find.
    - CUT_EDGE (blocks, whatever the score, every mode): a long pixel-straight edge
      in the candidate that the approved image does not have at that place (an
      opaque rectangular crop pasted over a shape; method and thresholds, chưa
      được người dùng chốt: _cut_edges). A blocked region is never in needs_review.
      An edge of which >= `text_cut_edge_share` (0.5) lies inside a live text box (grown by the
      occluder margin) is a stroke of the label the script drew, not a cut: listed under
      details.cut_edges_in_live_text, not blocking (real run 05/12: the stem of the "N" of "ON").
      The displaced-edge search reaches max(parallel_px, `cut_edge_side_ratio` (0.04) x the side
      of the region across the edge): a clean sprite a few percent off its place is not a cut.
    - M8 (user, 05/12, "đủ giống, đưa tôi xem"): a region whose layout item says `master_kind`
      in params `shown_master_kinds` (policy: ["generate", "variant"], an image drawn again by image_gen or
      a colour variant recoloured from its base, user 09/12;
      the item reached the layout only after every sprite file gate passed) is NOT blocked by
      REGION_MISALIGNED / REGION_CONTENT_MISSING / REGION_CONTENT_ADDED: its verdict is `review`
      with reason REGION_SHOWN_TO_USER and the codes it would have had (details.shown_to_user);
      the gate does not fail for it. CUT_EDGE on such a region still blocks. Regions without
      that field (a master cut from the demo, a reused file, every other caller) are as before.
    - drawn edges (user 07/12, "Hình vẽ lại → đưa bạn xem"): with fact `sprite_square_sides`
      ([item, orientation, at, from, to]: the square-cut sides of each sprite as the assembly drew
      it, _cut_edges.placed_square_sides), a CUT_EDGE is kept only when such a side lies on it
      (_cut_edges.confirm_by_sides, the redraw-mode thresholds). An unconfirmed edge in a region
      shown to the user (M8), or whose items under it are all such, is a stroke drawn inside a
      regenerated sprite (a pixel-art step): details.cut_edges_drawn, verdict review with reason
      REGION_SHOWN_TO_USER + CUT_EDGE_UNCONFIRMED. Without the fact every edge blocks, as before.
    - masks (user 07/12): an item with `clip_box` (layout/model) is measured, and covers the items
      under it, only inside that box: the part a scroll view shows.
    params ssim_floor / ssim_review are floor / review_below; max_shift_px 0 turns
    the alignment off. details.region_verdicts: one final verdict per region
    (pass / review / block) with its reasons.
    Whole-image metrics are not used. Ad/guide placeholders (element family in
    params.exclude_families, default "guides/", or group containing
    "placeholder") are not UI regions. Input: pair [candidate, approved] (or one
    path plus `reference`).
    """
    from . import _fidelity as F

    pair = pair_paths(spec, ("reference", "approved"))
    if pair is None:
        return GateResult.failed("REGION_REFERENCE_MISSING", note="input needs [candidate, approved image]")
    cand, ref = load_rgb(pair[0]), load_rgb(pair[1])
    if cand.shape != ref.shape:
        return GateResult.failed("REGION_SIZE_MISMATCH", candidate=cand.shape[:2], reference=ref.shape[:2])
    regions = _regions(spec, params, (ref.shape[1], ref.shape[0]))
    if not regions:
        return GateResult.failed("REGIONS_MISSING", note="no layout context and no extra regions")

    fp = dict(params)
    if "ssim_floor" in params:
        fp["floor"] = params["ssim_floor"]
    if "ssim_review" in params:
        fp["review_below"] = params["ssim_review"]
    mode, source = _region_mode(spec)
    th = F.thresholds(mode, fp)
    lo, hi = (float(v) for v in params.get("edge_ratio_range", (0.8, 1.25)))
    do_align = int(params.get("max_shift_px", 6)) > 0
    min_gain = float(params.get("min_alignment_gain", 0.02))
    P = F.Pair(ref, cand)
    H, W = cand.shape[:2]
    vis_mode = params.get("visible_only", "text")
    masks = _visible_masks(spec, regions, (W, H), int(params.get("occluder_margin_px", 4)), vis_mode != "text")         if vis_mode else {}
    min_visible = float(params.get("min_visible_share", 0.1))

    measures, missing, added, misaligned_fail, misaligned, needs_review, skipped = {}, [], [], [], [], [], []
    occluded = []
    for name, box in regions.items():
        x0, y0, x1, y1 = box
        if (x1 - x0) * (y1 - y0) < F.M1["min_canvas_frac"] * W * H:
            skipped.append(name)
            continue
        mask = masks.get(name)
        if mask is not None and mask.all():
            mask = None
        if mask is not None and mask.mean() < min_visible:
            occluded.append(name)
            continue
        m0 = P.measure(box, align=False, mask=mask)
        m = P.measure(box, align=True, mask=mask) if do_align else m0
        if m0["ssim"] >= m["ssim"]:
            m = m0
        gc = gray(P.C[y0:y1, x0:x1])
        gr = gray(np.clip(m["_patch"], 0, 255))
        if mask is None:
            er_ref = sobel_sum(gr)
            ratio = sobel_sum(gc) / er_ref if er_ref > 1e-6 else 1.0
        else:
            er_ref = float(_sobel_map(gr)[mask].sum())
            ratio = float(_sobel_map(gc)[mask].sum()) / er_ref if er_ref > 1e-6 else 1.0
        moved = m is not m0 and (m["align"][0] != 0 or m["align"][1] != 0 or m["align"][2] != 1.0)
        shifted = moved and m["ssim"] - m0["ssim"] >= min_gain
        measures[name] = {"ssim": round(m["ssim"], 4), "delta_e": round(m["delta_e"], 2),
                          "ssim_unaligned": round(m0["ssim"], 4), "align": m["align"],
                          "edge_ratio": round(ratio, 4), "box": [x0, y0, x1, y1],
                          "visible_share": 1.0 if mask is None else round(float(mask.mean()), 3)}
        verdict, why, _ = F.judge(m, th)
        measures[name]["metric"] = {"verdict": verdict, "reasons": why}
        if ratio < lo:
            missing.append(name)
        elif ratio > hi:
            added.append(name)
        elif verdict == "block":
            (misaligned_fail if shifted else missing).append(name)
        else:
            if shifted:
                misaligned.append(name)
            if verdict == "review":
                needs_review.append(name)

    cfg = CE.settings(params)
    texts, soft = _layout_extras(spec, list(params.get("shown_master_kinds", ["generate", "variant"])))
    side_ratio = float(params.get("cut_edge_side_ratio", 0.04))
    text_share = float(params.get("text_cut_edge_share", 0.5))
    margin = int(params.get("occluder_margin_px", 4))
    cuts, text_edges = {}, {}
    for name, box in regions.items():
        found = CE.find_cut_edges(cand, ref, box, cfg, side_ratio)
        # a straight stroke of a LIVE text (the stem of an "N" in the substitute font) is drawn by the
        # script, not cut out of anything: an edge that lies inside a live text box is not a cut edge
        mine = [e for e in found if vis_mode and texts and _in_text(e, texts, margin) >= text_share]
        e = [x for x in found if x not in mine]
        if mine:
            text_edges[name] = mine
        if e:
            cuts[name] = e
    # user 07/12 ("Hình vẽ lại → đưa bạn xem"): with the sides of the sprites as drawn at hand, an edge
    # no square-cut side lies on is a stroke drawn inside a sprite (a pixel-art step), not a crop.
    # Where every sprite under it was drawn again by image_gen it is shown to the user, not blocked.
    drawn_edges: dict[str, list[dict]] = {}
    sides = params.get("sprite_square_sides")
    if isinstance(sides, list) and cuts:
        rows = [tuple(r) for r in sides if isinstance(r, (list, tuple)) and len(r) == 5]
        confirmed, unconfirmed = CE.confirm_by_sides(cuts, rows, cfg)
        owners = _edge_owners(spec)
        cuts = confirmed
        for name, es in unconfirmed.items():
            for e in es:
                under = owners(e)
                if name in soft or (under and under <= soft):
                    drawn_edges.setdefault(name, []).append(e)
                else:
                    cuts.setdefault(name, []).append(e)
    verdicts, shown = {}, {}
    for name in regions:
        reasons = [f"CUT_EDGE: straight {e['orientation']} edge at {e['at'] + 1} "
                   f"({e['length']} px) not in the approved image (opaque rectangular crop)" for e in cuts.get(name, [])]
        metric_reasons = []
        for lst, why in ((missing, "REGION_CONTENT_MISSING"), (added, "REGION_CONTENT_ADDED"),
                         (misaligned_fail, "REGION_MISALIGNED")):
            if name in lst:
                metric = (measures.get(name) or {}).get("metric") or {}
                metric_reasons.append(why + (": " + "; ".join(metric["reasons"]) if metric.get("verdict") == "block" else
                                             f": edge ratio {measures[name]['edge_ratio']}" if name in measures else ""))
        drawn = [f"CUT_EDGE_UNCONFIRMED: straight {e['orientation']} edge at {e['at'] + 1} ({e['length']} px), "
                 "no square-cut side of a sprite on it (a drawn stroke)" for e in drawn_edges.get(name, [])]
        if not reasons and (metric_reasons or drawn) and (name in soft or not metric_reasons):
            # M8 (user, 05/12): a component drawn again by image_gen, cleanly cut, that differs from the
            # demo in its drawing or sits a little off is SHOWN to the user, not blocked. A confirmed cut
            # edge (above) still blocks; an unconfirmed one over regenerated sprites is shown (07/12).
            shown[name] = [r.split(":", 1)[0] for r in metric_reasons + drawn]
            for lst in (missing, added, misaligned_fail):
                if name in lst:
                    lst.remove(name)
            verdicts[name] = {"verdict": "review", "reasons": ["REGION_SHOWN_TO_USER"] + metric_reasons + drawn}
            needs_review.append(name)
            continue
        reasons += drawn
        reasons += metric_reasons
        if reasons:
            verdicts[name] = {"verdict": "block", "reasons": reasons}
        elif name in needs_review:
            verdicts[name] = {"verdict": "review", "reasons": ["REGION_NEEDS_REVIEW"] + measures[name]["metric"]["reasons"]}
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
    details = {"fidelity": F.describe(th, source), "regions": measures, "skipped_small": skipped,
               "occluded": occluded,
               "missing": missing, "added": added, "misaligned_below_floor": misaligned_fail,
               "misaligned": misaligned, "needs_review": needs_review,
               "cut_edges": cuts, "cut_edges_in_live_text": text_edges, "cut_edges_drawn": drawn_edges,
               "shown_to_user": shown,
               "region_verdicts": verdicts,
               "blocked": sorted(n for n, v in verdicts.items() if v["verdict"] == "block"),
               "cut_edge_thresholds": {**cfg, "status": CE.THRESHOLD_STATUS}}
    review_codes = (["REGION_NEEDS_REVIEW"] if needs_review else []) + (["REGION_MISALIGNED"] if misaligned else []) \
        + (["REGION_SHOWN_TO_USER"] if shown else [])
    if review_codes:
        details["review_codes"] = review_codes
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)


def _region_mode(spec) -> tuple[str, str]:
    """M2: fidelity mode from input.context.brief for input.layout or the stem of
    context.layout."""
    from . import _fidelity as F

    ctx = spec.get("context") or {}
    brief = ctx.get("brief")
    if not brief:
        return "standard", "default (no brief in input.context)"
    layout = spec.get("layout") or (Path(ctx["layout"]).stem if ctx.get("layout") else None)
    return F.fidelity_mode(load_json(brief), layout)
