"""sprite.layer_whole: a layer that another layer covers is drawn WHOLE (M9, user 05/12/2026).

Real run AS94 Pause: image_gen drew the popup with the shape of the title plaque CUT OUT of it (a
transparent notch in its top edge, popup-gen-sai.png). The right popup
(popup-dung-theo-nguoi-dung.png) has a complete outer outline, the area behind the plaque filled
with the popup's own blue; only its inner surface dips there. "Không dựng lại đối tượng" is a hard
block (user, 04/12), never "please look".

Measured on the MASTER of the lower component (the whole cut-out, before any 9-slice compaction),
mapped onto its box in the plan:
  hull     the filled convex hull of the opaque shape (alpha >= alpha_min);
  deficit  hull minus shape: what a convex outline would have and the shape lacks (a notch, a bite,
           a hole);
  zone     for every component the plan draws ABOVE it and whose box overlaps its box: the shape of
           that component (the alpha of its master placed at its box; its box when it has no master
           yet), grown by ring_ratio x its short side (the lower layer's material shows around the
           upper layer), inside the hull.
OCCLUDER_BAKED_IN when, for one upper component,
  - the deficit fills >= min_zone_share of the zone (the part hidden by the upper layer is missing), and
  - >= min_inside_share of the connected deficit regions that reach the zone lie inside it (the hole
    follows the upper layer; a concave object such as a spray bottle has its hollows elsewhere), and
  - the deficit in the zone is >= min_hull_share of the hull (not a sliver).
A full shape (the right popup: a complete rounded rectangle whose inside dips) has no deficit there.
Limits, stated: a lower layer whose own outline is concave exactly where the upper layer sits and by
the upper layer's shape cannot be told from a cut; a notch much smaller than the zone is not caught.

Input: png (the master of the lower component). Facts (params, from the plan, never from the agent):
  box        [x, y, w, h] of the component's placement
  occluders  [{"component", "box": [x, y, w, h], "mask": "<png path or null>"}]
Thresholds (policy, unconfirmed; calibrated 05/12 on the masters of the real run and of the
as94_pause_trial fixture): alpha_min 128, ring_ratio 0.15, min_zone_share 0.35,
min_inside_share 0.6, min_hull_share 0.01, work_side_px 512.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._params import typed


def _alpha(path, size: tuple[int, int], alpha_min: int) -> np.ndarray:
    from PIL import Image

    with Image.open(path) as im:
        a = im.convert("RGBA").getchannel("A").resize((max(1, size[0]), max(1, size[1])), Image.BILINEAR)
    return np.asarray(a) >= alpha_min


def measure(shape: np.ndarray, box, occluders: list[dict], scale: float, params: dict) -> list[dict]:
    """Per upper component: {"component", "zone_px", "deficit_px", "zone_share", "inside_share",
    "hull_share", "baked"}. `shape`: bool mask of the lower layer at box size x scale; occluder
    entries carry "box" (plan coordinates) and "shape" (bool mask at ITS box size x scale, or None)."""
    import cv2

    ring_ratio = float(params.get("ring_ratio", 0.15))
    min_zone, min_inside = float(params.get("min_zone_share", 0.35)), float(params.get("min_inside_share", 0.6))
    min_hull = float(params.get("min_hull_share", 0.01))
    h, w = shape.shape
    pts = cv2.findNonZero(shape.astype(np.uint8))
    if pts is None:
        return []
    hull = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(hull, cv2.convexHull(pts), 1)
    hull = hull.astype(bool)
    deficit = hull & ~shape
    n, labels = cv2.connectedComponents(deficit.astype(np.uint8), connectivity=8)
    out = []
    for o in occluders:
        ox, oy = (o["box"][0] - box[0]) * scale, (o["box"][1] - box[1]) * scale
        ow, oh = max(1, int(round(o["box"][2] * scale))), max(1, int(round(o["box"][3] * scale)))
        x0, y0 = int(round(ox)), int(round(oy))
        zone = np.zeros((h, w), np.uint8)
        sub = o.get("shape")
        if sub is None or sub.shape != (oh, ow):
            sub = np.ones((oh, ow), bool)
        sx0, sy0, sx1, sy1 = max(0, x0), max(0, y0), min(w, x0 + ow), min(h, y0 + oh)
        if sx1 <= sx0 or sy1 <= sy0:
            continue
        zone[sy0:sy1, sx0:sx1] = sub[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
        r = max(1, int(round(ring_ratio * min(ow, oh))))
        zone = cv2.dilate(zone, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool) & hull
        zone_px = int(zone.sum())
        if zone_px == 0:
            continue
        inside = deficit & zone
        d_px = int(inside.sum())
        touched = np.unique(labels[inside])
        touched = touched[touched > 0]
        total = int(np.isin(labels, touched).sum()) if len(touched) else 0
        rec = {"component": o["component"], "zone_px": zone_px, "deficit_px": d_px,
               "zone_share": round(d_px / zone_px, 4), "inside_share": round(d_px / total, 4) if total else 0.0,
               "hull_share": round(d_px / max(1, int(hull.sum())), 4)}
        rec["baked"] = rec["zone_share"] >= min_zone and rec["inside_share"] >= min_inside and rec["hull_share"] >= min_hull
        out.append(rec)
    return out


@gate("sprite.layer_whole")
@typed(box="list", occluders="list")
def layer_whole(spec, params):
    """A component that the plan draws under another one is whole: its outline has no notch that
    follows the upper component (M9). OCCLUDER_BAKED_IN, details.occluders: the measures per upper
    component, details.baked_by: the upper components whose shape was cut out. See the module doc."""
    path = Path(spec["path"] if not isinstance(spec["path"], (list, tuple)) else spec["path"][0])
    box, occluders = params.get("box"), params.get("occluders") or []
    if not (isinstance(box, (list, tuple)) and len(box) == 4) or not occluders:
        return GateResult.passed(occluders=[], note="nothing is drawn above this component")
    alpha_min = int(params.get("alpha_min", 128))
    side = int(params.get("work_side_px", 512))
    scale = min(1.0, side / max(float(box[2]), float(box[3])))
    w, h = max(8, int(round(box[2] * scale))), max(8, int(round(box[3] * scale)))
    shape = _alpha(path, (w, h), alpha_min)
    rows = []
    for o in occluders:
        if not (isinstance(o, dict) and isinstance(o.get("box"), (list, tuple)) and len(o["box"]) == 4):
            return GateResult.failed("PARAMS_INVALID", note="occluders: [{component, box, mask}]")
        sub = None
        if o.get("mask") and Path(o["mask"]).is_file():
            sub = _alpha(o["mask"], (max(1, int(round(o["box"][2] * scale))), max(1, int(round(o["box"][3] * scale)))),
                         alpha_min)
        rows.append({"component": str(o.get("component")), "box": [float(v) for v in o["box"]], "shape": sub})
    found = measure(shape, [float(v) for v in box], rows, scale, params)
    baked = [r["component"] for r in found if r["baked"]]
    if baked:
        return GateResult.failed("OCCLUDER_BAKED_IN", occluders=found, baked_by=baked)
    return GateResult.passed(occluders=found)
