"""Straight cut edges: an opaque rectangular crop pasted over a shape.

Shared by psd.fidelity_component (pair), composite.region_fidelity and the
delivery fidelity measure (_psd_delivery). A similarity score cannot tell "a
little different" from "the coin was cut out as a square with its background":
the crop keeps most pixels right, so SSIM / ΔE stay in the review band
(user, 04/12: "sai hoàn toàn như thế mà vẫn chấm là đưa tôi review làm gì? cái
đó phải chấm không đạt luôn"). A cut leaves what a drawn shape never has: a
long, pixel-straight horizontal or vertical step in the candidate where the
approved image has no edge at all.

Method (per component box, candidate vs reference, same size):
  1. align: integer shift of the reference within ±align_max_shift px that
     minimises the mean absolute luma difference on the box;
  2. across every horizontal / vertical pixel boundary of the box (padded by
     box_pad px so a crop whose edge is the bbox edge is seen): the mean colour
     of the k = 2 px on each side and the step = max over RGB of their difference;
  3. a boundary pixel is a cut pixel when the candidate step >= min_step, is
     the largest step across the line there (a curve's tangent moves off a
     straight line within a few px; a cut stays on it), and the reference step
     within ±ref_tolerance_px across the line (after alignment) is <
     ref_max_ratio x the candidate step;
  4. cut pixels along one row (column), joined over gaps <= max_gap_px, form a
     run; a run of length >= max(min_len_px, min_len_ratio x the component's
     side parallel to it) is a CUT_EDGE, unless it is a displaced edge: on >=
     parallel_max_share of the run the reference has the same edge (step >=
     parallel_min_ratio x the candidate step, same colour within
     max(min_step, parallel_color_ratio x step) on at least one side) at one
     offset (±1) within ±parallel_px. That is a rebuilt shape drawn a few px off
     or a re-typeset stroke, judged by the similarity score, not a cut. A cut a
     few px outside a straight frame is still a cut: neither side has the
     frame's colours. Runs on neighbouring lines (<= 2 px) are one edge.

Thresholds set here, NOT decided by the user (chưa được người dùng chốt),
calibrated 04/12 on the composites of AS94 album/pause/no_ads/reception, AS39
main_menu and the colleague PSDs D:/HONGLANH/AS94 (Album, No-Ads, Pause) against
their approved demos, plus synthetic opaque crops of every component pasted on
other content of the same screen:
  min_len_ratio 0.25, min_len_px 16, ref_tolerance_px 2, min_step 24 (0..255),
  ref_max_ratio 0.35, align_max_shift 4, box_pad 3, max_gap_px 2,
  parallel_px 16, parallel_min_ratio 0.5, parallel_max_share 0.6,
  parallel_color_ratio 0.3.
  find_cut_edges(side_ratio=...) (05/12, real run AS94 Pause; 0 = off, the PSD gates;
  composite.region_fidelity passes its param cut_edge_side_ratio, 0.04): the
  displaced-edge search reaches max(parallel_px, ratio x the side of the component
  across the edge).
Override with params.cut_edge = {name: value}.

Redraw mode (M2) with the PSD at hand: structural evidence required.
A screen redrawn on purpose (pixel art rebuilt from the demo, layout moved,
text re-typeset, frames widened) has long straight edges everywhere the demo
has none, all drawn by native shapes / type / cleanly cut-out sprites (checked
04/12 on every AS98 screen: guns, shop, no_ads_offers, pre_fight_upgrades,
defeat, level_complete, weapon_unlocked, settings and the user's edited PSDs;
no edge was a crop). There the image test alone cannot tell a cut from a
redrawn edge, so `structural_split` keeps an edge as CUT_EDGE only when the PSD
shows the cut: a visible raster leaf (pixel layer, or a smart object that is not
built natively, _psd_doc.so_native) has a bbox side on the edge line (within
±redraw_side_px, sharing >= redraw_span_share of the edge span) and that side
is a square cut: opaque (alpha >= redraw_opaque_alpha) on >= redraw_side_cover
of its length AND at both corners. A drawn sprite with pixel-bevelled corners,
a padded raster or a shape is not. Other edges are returned as unconfirmed
(listed in the details, not blocking). In standard mode, or without the PSD
(composite.region_fidelity, a pair without context.psd), every edge counts
(unchanged, fail-safe). Limitation: a crop baked into a larger raster has no
structural trace and is not caught in redraw mode.
Thresholds, chưa được người dùng chốt (04/12, calibrated on the AS98 screens
above and on the AS94 reception crops Coin_original / Add_currency):
  redraw_side_px 2, redraw_span_share 0.5, redraw_side_cover 0.95,
  redraw_opaque_alpha 250.
"""

from __future__ import annotations

import numpy as np

CUT_EDGE_DEFAULTS = {
    "min_len_ratio": 0.25,
    "min_len_px": 16,
    "ref_tolerance_px": 2,
    "min_step": 24.0,
    "ref_max_ratio": 0.35,
    "align_max_shift": 4,
    "box_pad": 3,
    "max_gap_px": 2,
    "parallel_px": 16,
    "parallel_min_ratio": 0.5,
    "parallel_max_share": 0.6,
    "parallel_color_ratio": 0.3,
    # redraw mode only (structural_split)
    "redraw_side_px": 2,
    "redraw_span_share": 0.5,
    "redraw_side_cover": 0.95,
    "redraw_opaque_alpha": 250,
}
THRESHOLD_STATUS = "chưa được người dùng chốt"
_K = 2  # px averaged on each side of a boundary


def settings(params: dict | None) -> dict:
    """CUT_EDGE_DEFAULTS overridden by params.cut_edge (a dict), typed like the defaults."""
    over = (params or {}).get("cut_edge") or {}
    if not isinstance(over, dict):
        raise TypeError("params.cut_edge must be an object")
    return {k: type(v)(over.get(k, v)) for k, v in CUT_EDGE_DEFAULTS.items()}


def _luma(x: np.ndarray) -> np.ndarray:
    return x[..., 0] * 0.299 + x[..., 1] * 0.587 + x[..., 2] * 0.114


def _align(c: np.ndarray, r: np.ndarray, box, m: int) -> tuple[int, int]:
    """Shift (dx, dy) of the reference that best matches the candidate on the box."""
    x0, y0, x1, y1 = box
    h, w = c.shape[:2]
    if m <= 0:
        return 0, 0
    lc = _luma(c[y0:y1, x0:x1])
    best = (np.inf, 0, 0)
    for dy in range(-m, m + 1):
        for dx in range(-m, m + 1):
            if y0 + dy < 0 or x0 + dx < 0 or y1 + dy > h or x1 + dx > w:
                continue
            d = float(np.abs(lc - _luma(r[y0 + dy:y1 + dy, x0 + dx:x1 + dx])).mean())
            if d < best[0] - 1e-9 or (abs(d - best[0]) <= 1e-9 and abs(dx) + abs(dy) < abs(best[1]) + abs(best[2])):
                best = (d, dx, dy)
    return best[1], best[2]


def _steps(a: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Across the boundary between rows i and i+1 (i = 0..n-2): the mean colour
    of the _K rows before and after it, and the step = max over channels of
    |after - before|. Boundaries without _K rows on both sides get step 0."""
    n, w = a.shape[:2]
    before = np.zeros((max(n - 1, 0), w, a.shape[2]), np.float32)
    after = np.zeros_like(before)
    if n >= 2 * _K:
        cs = np.pad(np.cumsum(a, axis=0, dtype=np.float64), ((1, 0), (0, 0), (0, 0)))
        i = np.arange(_K - 1, n - _K)
        after[i] = (cs[i + 1 + _K] - cs[i + 1]) / _K
        before[i] = (cs[i + 1] - cs[i + 1 - _K]) / _K
    step = np.abs(after - before).max(axis=-1)
    if n >= 2 * _K:
        step[:_K - 1] = 0
        step[n - _K:] = 0
    return step, before, after


def _runs(mask_line: np.ndarray, gap: int) -> list[tuple[int, int]]:
    idx = np.flatnonzero(mask_line)
    if idx.size == 0:
        return []
    runs, s, p = [], idx[0], idx[0]
    for v in idx[1:]:
        if v - p > gap + 1:
            runs.append((int(s), int(p) + 1))
            s = v
        p = v
    runs.append((int(s), int(p) + 1))
    return runs


def _shift_max(a: np.ndarray, d: int) -> np.ndarray:
    """max over offsets -d..d along axis 0 (out-of-range rows count 0)."""
    out = a.copy()
    n = a.shape[0]
    for k in range(1, d + 1):
        out[k:] = np.maximum(out[k:], a[:n - k])
        out[:n - k] = np.maximum(out[:n - k], a[k:])
    return out


def parallel_reach(s: dict, side: int) -> int:
    """How far (px) the same edge is looked for in the reference: parallel_px, or parallel_side_ratio x
    the side of the component ACROSS the edge when that is more (real run AS94 Pause 05/12: a clean
    regenerated popup 802 px high sat 17 px above its place on the demo; its own drawn bottom edge,
    the same blue-on-dark edge as the demo's 18 px lower, was reported as two cut edges. A component
    a few percent off its place is a matter of position, judged by the score and shown to the user,
    not a square cut). The ratio is the alignment range of M1 (4% of the side)."""
    return max(int(s["parallel_px"]), int(np.ceil(float(s.get("_side_ratio", 0.0)) * max(0, side))))


def _horizontal_cuts(c: np.ndarray, r: np.ndarray, x0: int, x1: int, b_lo: int, b_hi: int,
                     s: dict, side: int = 0) -> list[dict]:
    """Horizontal cut edges of crop `c` (reference `r`, aligned, same crop):
    boundaries b in [b_lo, b_hi), pixels x in [x0, x1) of the crop. `side`: the side of the
    component across the edge (its height here), for parallel_side_ratio."""
    sc, bc, ac = _steps(c)       # (rows-1, cols): across boundary b (between rows b, b+1)
    sr, br, ar = _steps(r)
    n = sc.shape[0]
    tol, par = s["ref_tolerance_px"], parallel_reach(s, side)
    # non-maximum suppression across the line: a straight cut is the sharpest
    # boundary right there; the tangent of a curve moves off it within a few px
    up = np.vstack([sc[1:], np.zeros((1, sc.shape[1]))])
    dn = np.vstack([np.zeros((1, sc.shape[1])), sc[:-1]])
    peak = (sc >= up) & (sc >= dn)
    rmax = _shift_max(sr, tol)
    hit = (sc >= s["min_step"]) & peak & (rmax < s["ref_max_ratio"] * sc)
    need = max(int(s["min_len_px"]), int(np.ceil(s["min_len_ratio"] * (x1 - x0))))
    found = []
    for b in range(max(0, b_lo), min(n, b_hi)):
        for a0, a1 in _runs(hit[b, x0:x1], int(s["max_gap_px"])):
            if a1 - a0 < need:
                continue
            xs = np.arange(x0 + a0, x0 + a1)
            seg = sc[b, xs]
            # a displaced straight edge (a rebuilt shape drawn a few px off, a
            # re-typeset stroke) has the same straight edge in the reference at
            # ONE offset along most of the run; a cut does not (at most the
            # curved outline of the object it was cut around).
            # Same edge = strong step AND the same colour on at least one side
            # (a cut a few px outside a straight frame is not the frame's edge:
            # neither side has the frame's colours).
            lo, hi = max(0, b - par), min(n, b + par + 1)
            ctol = np.maximum(s["min_step"], s["parallel_color_ratio"] * seg)
            same = (sr[lo:hi, xs] >= s["parallel_min_ratio"] * seg)                 & ((np.abs(br[lo:hi, xs] - bc[b, xs]).max(axis=-1) <= ctol)
                   | (np.abs(ar[lo:hi, xs] - ac[b, xs]).max(axis=-1) <= ctol))
            win = np.where(same, sr[lo:hi, xs], -1.0)
            arg = win.argmax(axis=0) + lo - b
            strong = same.any(axis=0)
            parallel = 0.0
            if strong.any():
                offs = arg[strong]
                vals, cnt = np.unique(offs, return_counts=True)
                mode = vals[cnt.argmax()]
                parallel = float((np.abs(offs - mode) <= 1).sum()) / len(xs)
            if parallel >= s["parallel_max_share"]:
                continue
            found.append({"b": b, "a0": int(x0 + a0), "a1": int(x0 + a1), "step": float(np.median(seg)),
                          "ratio": float(np.median(rmax[b, xs] / np.maximum(seg, 1e-6))),
                          "parallel_share": round(parallel, 3), "need": need})
    found.sort(key=lambda e: -e["step"] * (e["a1"] - e["a0"]))
    kept: list[dict] = []
    for e in found:   # one edge per straight line
        if any(abs(e["b"] - k["b"]) <= 2 and min(e["a1"], k["a1"]) > max(e["a0"], k["a0"]) for k in kept):
            continue
        kept.append(e)
    return sorted(kept, key=lambda e: (e["b"], e["a0"]))


def find_cut_edges(cand: np.ndarray, ref: np.ndarray, box, cfg: dict | None = None,
                   side_ratio: float = 0.0) -> list[dict]:
    """Straight cut edges of `cand` inside `box` ([x0, y0, x1, y1]) that `ref`
    does not have. Both images RGB, same shape. Returns one dict per edge:
    orientation (horizontal / vertical), at (boundary between pixel `at` and
    `at`+1, image coordinates), span [from, to), length, min_length, candidate
    step (median), reference/candidate step ratio (median), parallel_share,
    ref_shift (the shift applied to the reference)."""
    s = {k: type(v)((cfg or {}).get(k, v)) for k, v in CUT_EDGE_DEFAULTS.items()}
    s["_side_ratio"] = float(side_ratio)          # not a cut_edge.* threshold: see parallel_reach
    h, w = cand.shape[:2]
    x0, y0, x1, y1 = (int(v) for v in box)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    if x1 - x0 < 3 or y1 - y0 < 3:
        return []
    c = cand.astype(np.float32)
    r = ref.astype(np.float32)
    dx, dy = _align(c, r, (x0, y0, x1, y1), s["align_max_shift"])
    rs = np.zeros_like(r)   # the reference moved by (dx, dy) over the candidate
    sy0, sy1 = max(0, -dy), min(h, h - dy)
    sx0, sx1 = max(0, -dx), min(w, w - dx)
    rs[sy0:sy1, sx0:sx1] = r[sy0 + dy:sy1 + dy, sx0 + dx:sx1 + dx]
    pad = s["box_pad"]
    m = pad + max(s["ref_tolerance_px"], parallel_reach(s, y1 - y0), parallel_reach(s, x1 - x0)) + _K + 1
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(w, x1 + m), min(h, y1 + m)
    cc, rr = c[Y0:Y1, X0:X1], rs[Y0:Y1, X0:X1]
    out: list[dict] = []
    for orient, cw, rw, a0, a1, b0, b1, base_b in (
            ("horizontal", cc, rr, x0 - X0, x1 - X0, y0 - Y0, y1 - Y0, Y0),
            ("vertical", cc.transpose(1, 0, 2), rr.transpose(1, 0, 2), y0 - Y0, y1 - Y0, x0 - X0, x1 - X0, X0)):
        base_a = X0 if orient == "horizontal" else Y0
        for e in _horizontal_cuts(cw, rw, a0, a1, b0 - pad - 1, b1 + pad, s, b1 - b0):
            out.append({"orientation": orient, "at": base_b + e["b"],
                        "span": [base_a + e["a0"], base_a + e["a1"]], "length": e["a1"] - e["a0"],
                        "min_length": e["need"], "step": round(e["step"], 1), "ref_ratio": round(e["ratio"], 3),
                        "parallel_share": e["parallel_share"], "ref_shift": [dx, dy]})
    return out


def square_sides_of(a: np.ndarray, bbox, s: dict) -> list[tuple[str, int, int, int]]:
    """Sides of an alpha array placed at bbox [x0, y0, x1, y1] (canvas coordinates) that are square
    cuts: (orientation, at, from, to), `at` as in find_cut_edges (boundary after pixel at)."""
    if a is None or a.ndim != 2 or min(a.shape) < 2:
        return []
    op = a >= s["redraw_opaque_alpha"]
    x0, y0, x1, y1 = bbox
    out = []
    for orient, line, at, lo, hi in (("horizontal", op[0], y0 - 1, x0, x1), ("horizontal", op[-1], y1 - 1, x0, x1),
                                     ("vertical", op[:, 0], x0 - 1, y0, y1), ("vertical", op[:, -1], x1 - 1, y0, y1)):
        if line[0] and line[-1] and float(line.mean()) >= s["redraw_side_cover"]:
            out.append((orient, at, lo, hi))
    return out


def _square_sides(doc, x, s: dict) -> list[tuple[str, int, int, int]]:
    """Sides of raster leaf x that are square cuts."""
    return square_sides_of(doc.alpha(x), x.bbox, s)


def placed_square_sides(alpha: np.ndarray, x: int, y: int, cfg: dict | None = None) -> list[tuple[str, int, int, int]]:
    """Square-cut sides of a sprite drawn at (x, y) (its alpha as drawn, after scaling, 9-slicing and
    its mask), measured on its visible content (the transparent pad around it is not a side)."""
    s = {k: type(v)((cfg or {}).get(k, v)) for k, v in CUT_EDGE_DEFAULTS.items()}
    ys, xs = np.nonzero(alpha > 0)
    if not len(xs):
        return []
    t, b, l, r = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    return square_sides_of(alpha[t:b, l:r], (x + l, y + t, x + r, y + b), s)


def confirm_by_sides(cuts: dict[str, list[dict]], sides: list[tuple], cfg: dict | None = None) -> tuple[dict, dict]:
    """(confirmed, unconfirmed) cut edges: confirmed when one of `sides` ((source, orientation, at,
    from, to)) lies on the edge line within ±redraw_side_px and shares >= redraw_span_share of its
    span. Confirmed edges get `layer` (the source of that side)."""
    s = {k: type(v)((cfg or {}).get(k, v)) for k, v in CUT_EDGE_DEFAULTS.items()}
    tol, share = s["redraw_side_px"], s["redraw_span_share"]
    ok: dict[str, list[dict]] = {}
    unc: dict[str, list[dict]] = {}
    for name, es in cuts.items():
        for e in es:
            f, t = e["span"]
            hit = next((p for p, o, at, lo, hi in sides if o == e["orientation"] and abs(at - e["at"]) <= tol
                        and min(t, hi) - max(f, lo) >= share * max(1, t - f)), None)
            if hit is not None:
                ok.setdefault(name, []).append({**e, "layer": hit})
            else:
                unc.setdefault(name, []).append(e)
    return ok, unc


def structural_split(doc, cuts: dict[str, list[dict]], cfg: dict | None = None) -> tuple[dict, dict]:
    """Redraw mode: (confirmed, unconfirmed) cut edges. An edge is confirmed when
    a visible raster leaf of `doc` (pixel layer or a smart object not built
    natively) has a square-cut side on it (see module doc). Confirmed edges get
    `layer` (path of that raster)."""
    s = {k: type(v)((cfg or {}).get(k, v)) for k, v in CUT_EDGE_DEFAULTS.items()}
    if not cuts:
        return {}, {}
    key = ("square_sides", s["redraw_side_cover"], s["redraw_opaque_alpha"])
    sides = doc.memo.get(key)
    if sides is None:
        sides = []
        for x in doc.leaves():
            if x.kind not in ("pixel", "smartobject") or not x.visible or x.opacity <= 0:
                continue
            if x.kind == "smartobject" and doc.so_native(x):
                continue
            sides += [(x.path,) + sd for sd in _square_sides(doc, x, s)]
        doc.memo[key] = sides
    return confirm_by_sides(cuts, sides, s)


def outside_live_text(cuts: dict[str, list[dict]], text_boxes: list[list[int]], pad: int = 4) -> tuple[dict, dict]:
    """(cuts, dropped): runs lying inside the bbox of a visible type layer are not crops. A live
    text's glyphs have straight stems (E, M, U) and a substitute font draws them where the approved
    image has none (06/12, AS94 Pause PSD vs the approved assembled screen); a type layer cannot be
    an opaque rectangular crop of anything."""
    def inside(e):
        if e["orientation"] == "horizontal":
            x0, x1, y0, y1 = e["span"][0], e["span"][1], e["at"], e["at"]
        else:
            x0, x1, y0, y1 = e["at"], e["at"], e["span"][0], e["span"][1]
        return any(b[0] - pad <= x0 and x1 <= b[2] + pad and b[1] - pad <= y0 and y1 <= b[3] + pad for b in text_boxes)

    keep, dropped = {}, {}
    for name, runs in cuts.items():
        k = [e for e in runs if not inside(e)]
        d = [e for e in runs if inside(e)]
        if k:
            keep[name] = k
        if d:
            dropped[name] = d
    return keep, dropped


def scan(cand: np.ndarray, ref: np.ndarray, boxes: dict, cfg: dict | None = None) -> dict[str, list[dict]]:
    """find_cut_edges on every box; only boxes with an edge are returned."""
    out = {}
    for name, box in boxes.items():
        e = find_cut_edges(cand, ref, box, cfg)
        if e:
            out[name] = e
    return out
