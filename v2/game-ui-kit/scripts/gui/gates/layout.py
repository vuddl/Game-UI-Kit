"""Layout gates: same component same size, ad space reserved first.

Boxes come from layout JSON (`items` with x, y, w, h) or from measurement
JSON (named box maps / box lists, `ui_boxes`, `actual_render`). The field
names are those of the OLD skill's measurement files (F-scripts.md 6.2/6.3);
the rebuilt skill will write its own measurement schema and these readers
will move to it. All tolerances follow N8: max(4 px, 2% of the reference size).
"""

from __future__ import annotations

import statistics
from pathlib import Path

from . import GateResult, gate
from ._params import typed
from ._data_common import first_path, is_box, item_box, item_name, layout_items, load_json, sha256_file


def _tol(ref: float, params: dict) -> float:
    return max(float(params.get("tolerance_px", 4)), float(params.get("tolerance_ratio", 0.02)) * ref)


# ------------------------------------------------------ boxes and viewports

def _instances(data: dict, params: dict) -> dict[str, list[float]]:
    """name -> [x, y, w, h] of the instances of one component."""
    if isinstance(data.get("items"), list):
        families = tuple(params.get("families") or [])
        out = {}
        for i, item in enumerate(layout_items(data)):
            element = str(item.get("element", ""))
            if families and not element.startswith(families):
                continue
            box = item_box(item)
            if box is not None and element:
                out[item_name(item, i)] = list(box)
        return out
    key = params.get("boxes_key")
    keys = [key] if key else [k for k in data if "boxes" in k and k != "ui_boxes"]
    out = {}
    for k in keys:
        value = data.get(k)
        if isinstance(value, dict):
            out.update({str(n): list(b) for n, b in value.items() if is_box(b)})
        elif isinstance(value, list):
            out.update({f"{k}[{i}]": list(b) for i, b in enumerate(value) if is_box(b)})
    return out


def _viewports(data: dict) -> list[dict]:
    """Declared viewport masks: edges ({"bottom": y}) or rects ({"rect": [x,y,w,h]})."""
    out = []
    for k, v in data.items():
        lk = k.lower()
        if "mask" not in lk and "viewport" not in lk:
            continue
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            for edge in ("bottom", "top", "left", "right"):
                if edge in lk:
                    out.append({edge: float(v), "from": k})
        elif is_box(v):
            out.append({"rect": [float(c) for c in v], "from": k})
        elif isinstance(v, dict) and is_box(v.get("box") or v.get("rect")):
            out.append({"rect": [float(c) for c in (v.get("box") or v.get("rect"))], "from": k})
    for i, item in enumerate(layout_items(data)):
        element = str(item.get("element", ""))
        if item.get("mask") or item.get("viewport") or item.get("role") == "mask" or element.startswith("masks/"):
            box = item_box(item)
            if box is not None:
                out.append({"rect": list(box), "from": item_name(item, i)})
    return out


def _crosses(box: list[float], viewports: list[dict]) -> bool:
    x, y, w, h = box
    for vp in viewports:
        if "rect" in vp:
            vx, vy, vw, vh = vp["rect"]
            if x < vx or y < vy or x + w > vx + vw or y + h > vy + vh:
                return True
        if "bottom" in vp and y + h > vp["bottom"]:
            return True
        if "top" in vp and y < vp["top"]:
            return True
        if "right" in vp and x + w > vp["right"]:
            return True
        if "left" in vp and x < vp["left"]:
            return True
    return False


@gate("layout.same_component_same_size")
@typed(families="str_list", reference_instances="str_list", boxes_key="str")
def same_component_same_size(spec, params):
    """Instances of one component share one size (SX-057, N8).

    Instances: layout items whose element starts with one of params.families,
    or a measurement box map/list (params.boxes_key, else keys containing
    "boxes" other than ui_boxes). Reference size: median of
    params.reference_instances, else the most common size. |Δw| or |Δh| >
    max(4 px, 2% of the reference) -> COMPONENT_SIZE_MISMATCH, unless the
    instance is cut by a declared viewport mask (mask/viewport key or mask
    item) that the full-size box at its origin crosses. If the measurement
    names a source image sha256 that differs from the given source image ->
    MEASUREMENT_SOURCE_MISMATCH.
    """
    data = load_json(first_path(spec["path"]))
    codes: list[str] = []
    details: dict = {}

    src = spec.get("source_image")
    if src is not None and data.get("source_sha256"):
        actual = sha256_file(Path(src))
        details["source_sha256"] = actual
        if actual != data["source_sha256"]:
            codes.append("MEASUREMENT_SOURCE_MISMATCH")

    inst = _instances(data, params)
    if len(inst) < 2:
        return GateResult.failed("COMPONENT_INSTANCES_MISSING", found=list(inst), **details)

    refs = [inst[n] for n in params.get("reference_instances") or [] if n in inst]
    if refs:
        ref_w = statistics.median(b[2] for b in refs)
        ref_h = statistics.median(b[3] for b in refs)
    else:
        sizes = [(round(b[2]), round(b[3])) for b in inst.values()]
        ref_w, ref_h = max(set(sizes), key=lambda s: (sizes.count(s), s))
    tol_w, tol_h = _tol(ref_w, params), _tol(ref_h, params)
    viewports = _viewports(data)

    off, clipped_ok = {}, []
    for name, (x, y, w, h) in inst.items():
        dw, dh = w - ref_w, h - ref_h
        if abs(dw) <= tol_w and abs(dh) <= tol_h:
            continue
        if viewports and _crosses([x, y, ref_w, ref_h], viewports):
            clipped_ok.append(name)
            continue
        off[name] = {"size": [w, h], "delta": [dw, dh]}
    details.update(
        reference_size=[ref_w, ref_h],
        tolerance=[round(tol_w, 2), round(tol_h, 2)],
        instances=len(inst),
        mismatched=off,
        clipped_by_declared_mask=clipped_ok,
        viewports=viewports,
    )
    if off:
        codes.append("COMPONENT_SIZE_MISMATCH")
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)


# ------------------------------------------------------------ ads reserved

def _overlap(a: list[float], b: list[float]) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _ad_box(data: dict, ad: str, canvas_w: float) -> list[float] | None:
    ads = data.get("ads") or {}
    for key in (f"{ad}_box", f"{ad}_rect"):
        if is_box(ads.get(key)):
            return list(ads[key])
    size = ads.get(f"{ad}_size")
    render = data.get("actual_render") or {}
    bottom = render.get(f"{ad}_bottom")
    if isinstance(size, list) and len(size) == 2 and isinstance(bottom, (int, float)):
        w, h = size
        return [(canvas_w - w) / 2.0, bottom - h, w, h]
    return None


@gate("layout.ads_reserved")
@typed(required_body_side_margins="number_pair", ad="str")
def ads_reserved(spec, params):
    """Ad space is reserved first; the UI is not shrunk to fit what is left (SX-071, TK-061).

    Measurement JSON: size, ads.placement, ui_boxes (popup_body, else
    popup_foreground), actual_render. With params.required_body_side_margins
    [l, r]: body width must equal canvas_w - l - r and left edge equal l within
    max(4 px, 2%) -> narrower = UI_DOWNSCALED_FOR_AD, else UI_MARGIN_MISMATCH.
    Without required margins: actual_render.uniform_scale < 0.98 ->
    UI_DOWNSCALED_FOR_AD; no uniform_scale recorded -> UI_SCALE_UNVERIFIED.
    An ad box (ads.<ad>_box, or <ad>_size centred with actual_render.<ad>_bottom)
    overlapping any ui_box -> AD_UI_OVERLAP; no ad box to check (and overlap
    not allowed) -> AD_BOX_UNVERIFIED. No ads.placement -> ADS_PLACEMENT_UNVERIFIED;
    a placement without this ad passes (no ad on the screen).
    """
    data = load_json(first_path(spec["path"]))
    ad = params.get("ad", "mrec")
    ads = data.get("ads")
    if not isinstance(ads, dict) or not isinstance(ads.get("placement"), str):
        return GateResult.failed("ADS_PLACEMENT_UNVERIFIED", note="measurement has no ads.placement")
    placement = ads["placement"].lower()
    details: dict = {"placement": placement}
    if ad not in placement:
        return GateResult.passed(note=f"no {ad} on this screen", **details)

    size = data.get("size") or [None, None]
    canvas_w = float(size[0]) if size[0] else None
    ui_boxes = {k: list(v) for k, v in (data.get("ui_boxes") or {}).items() if is_box(v)}
    body_name = "popup_body" if "popup_body" in ui_boxes else ("popup_foreground" if "popup_foreground" in ui_boxes else None)
    if body_name is None or canvas_w is None:
        return GateResult.failed("UI_BOXES_MISSING", **details)
    bx, by, bw, bh = ui_boxes[body_name]
    details.update(body=body_name, body_box=[bx, by, bw, bh], side_margins=[bx, canvas_w - bx - bw])

    codes: list[str] = []
    required = params.get("required_body_side_margins")
    if required:
        left, right = (float(v) for v in required)
        want_w = canvas_w - left - right
        tol = _tol(want_w, params)
        details.update(required_margins=[left, right], expected_body_width=want_w, tolerance=round(tol, 2))
        if bw < want_w - tol:
            codes.append("UI_DOWNSCALED_FOR_AD")
        elif abs(bw - want_w) > tol or abs(bx - left) > _tol(left, params):
            codes.append("UI_MARGIN_MISMATCH")
    elif params.get("forbid_fit_to_remaining_space_downscale", True):
        scale = (data.get("actual_render") or {}).get("uniform_scale")
        details["uniform_scale"] = scale
        if not isinstance(scale, (int, float)) or isinstance(scale, bool):
            codes.append("UI_SCALE_UNVERIFIED")
        elif scale < float(params.get("min_uniform_scale", 0.98)):
            codes.append("UI_DOWNSCALED_FOR_AD")

    box = _ad_box(data, ad, canvas_w)
    details["ad_box"] = box
    if box is None and not params.get("ad_ui_overlap_allowed", False):
        codes.append("AD_BOX_UNVERIFIED")
    elif box is not None and not params.get("ad_ui_overlap_allowed", False):
        hit = [k for k, v in ui_boxes.items() if _overlap(box, v)]
        if hit:
            codes.append("AD_UI_OVERLAP")
            details["overlapping"] = hit

    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)
