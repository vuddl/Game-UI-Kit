"""Measurements on a parsed PSD (see _psd_doc). Pure functions, memoised per Doc.

Every function takes the Doc and a params dict and returns plain data; the
gates in psd.py / delivery.py turn that into codes. Nothing here knows about
particular files or layer names: roles come from params (regexes) or from
the layer structure (kind, clipping, z-order, pixels).
"""

from __future__ import annotations

import json
import statistics
from typing import Any

import numpy as np

from ._psd_doc import RASTER_KINDS, Doc, L, area, compile_re, inter, iou

MATERIAL_DEFAULTS = {
    "min_coverage": 0.5,             # N7
    "raster_alpha": 200,
    "occluder_alpha": 200,
    "shape_alpha": 128,
    "min_layer_opacity": 128,
    "blend_modes": ["NORMAL", "PASS_THROUGH"],
    "min_shape_visible_px": 200,
    "skip_shape_canvas_ratio": 0.9,
    "window_name_regex": "window|viewport|mask",
    # N7: a window exemption needs a plain frame (no effects on it or a parent
    # group); a name alone never exempts a shape. Same default as
    # psd.smart_object_crop_only.
    "window_requires_no_fx": True,
    "include_embedded_psd": True,
    # A raster counts as the shape's *material* (a texture pasted over it) when
    # its bbox matches the shape (IoU >= material_min_bbox_iou) or it covers
    # >= material_min_rim_coverage of the shape's outer rim (a band
    # rim_width_ratio * min(w, h) px wide, at least 2 px). Content placed
    # inside a frame (an illustration in a card window) does neither.
    # Not decided by the user: 0.2 sits between content in a frame (rim
    # coverage <= 0.085, D:/HONGLANH/AS94 Album-screen) and materials seen in
    # AS94/AS39 (0.26 .. 1.0).
    "material_min_bbox_iou": 0.9,
    "material_min_rim_coverage": 0.2,
    "rim_width_ratio": 0.04,
    # An embedded PSB built natively (see Doc.so_native) occludes like a shape;
    # it is not a raster material.
    "native_so_raster_ratio": 0.5,
}


def merged(defaults: dict, params: dict | None) -> dict:
    out = dict(defaults)
    for k, v in (params or {}).items():
        if k in defaults:
            # S6 (review 3): a list default (blend_modes...) given as a string or a
            # mapping would be iterated as characters/keys; refuse it (PARAMS_INVALID).
            if isinstance(defaults[k], list) and v is not None and not (
                    isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v)):
                raise TypeError(f"param {k} must be a list of strings, got {type(v).__name__}")
            out[k] = v
    return out


def _key(name: str, p: dict) -> tuple:
    return (name, json.dumps(p, sort_keys=True, default=str))


def _is_window(doc: Doc, s: L, p: dict) -> bool:
    rx = compile_re(p.get("window_name_regex"))
    if rx is None or not rx.search(s.name):
        return False
    return not (p.get("window_requires_no_fx", True) and s.fx_inherited)


def _rim(mask: np.ndarray, ratio: float) -> np.ndarray:
    """Outer band of a mask: pixels within k px of its edge (k = ratio * short side, >= 2)."""
    from scipy import ndimage

    h, w = mask.shape
    k = max(2, int(round(ratio * min(h, w))))
    dist = ndimage.distance_transform_cdt(np.pad(mask, 1), metric="chessboard")[1:-1, 1:-1]
    return mask & (dist <= k)


# ---------------------------------------------------------------------------
# raster over shape (N7)
# ---------------------------------------------------------------------------
def raster_over_shape(doc: Doc, params: dict | None = None) -> dict:
    """For every visible shape: which raster layers above it (global z-order)
    are its material, and how much of its still-visible area they cover
    together (union). A raster clipped to another base is limited to that
    base's mask. Shapes and native embedded PSBs above it occlude it first."""
    p = merged(MATERIAL_DEFAULTS, params)
    key = _key("ros", p)
    if key in doc.memo:
        return doc.memo[key]
    blends = {b.upper() for b in p["blend_modes"]}
    canvas_area = doc.width * doc.height
    leaves = doc.leaves()
    native = {x.z for x in leaves if x.kind == "smartobject" and doc.so_native(x, p["native_so_raster_ratio"])}
    shapes_out = []
    for i, s in enumerate(leaves):
        if s.kind != "shape" or not s.visible or s.opacity == 0:
            continue
        sb = s.bbox
        if area(inter(sb, doc.canvas)) <= 0:
            continue
        if area(inter(sb, doc.canvas)) >= p["skip_shape_canvas_ratio"] * canvas_area:
            continue
        full = doc.mask_in(s, sb, p["shape_alpha"])
        if not full.any():
            continue
        own = full.copy()
        above = [l for l in leaves[i + 1:] if l.visible and l.opacity >= p["min_layer_opacity"]
                 and area(inter(sb, l.bbox)) > 0]
        for l in above:
            if l.kind == "shape" or l.z in native:
                own &= ~doc.mask_in(l, sb, p["occluder_alpha"])
        vis = int(own.sum())
        if vis < p["min_shape_visible_px"]:
            continue
        rim = rim_px = None
        pairs = []
        union = np.zeros_like(own)
        union_all = np.zeros_like(own)
        for l in above:
            if l.kind not in RASTER_KINDS or l.z in native or l.blend not in blends:
                continue
            m = doc.mask_in(l, sb, p["raster_alpha"])
            base = l.clip_base
            if base is not None and base is not s:
                m &= doc.mask_in(base, sb, p["shape_alpha"])
            hit = m & own
            n = int(hit.sum())
            if n <= 0:
                continue
            cov = n / vis
            b_iou = iou(sb, l.bbox)
            if rim is None:
                rim = _rim(full, p["rim_width_ratio"]) & own
                rim_px = int(rim.sum())
            rim_cov = float((hit & rim).sum() / rim_px) if rim_px else 0.0
            material = b_iou >= p["material_min_bbox_iou"] or rim_cov >= p["material_min_rim_coverage"]
            union_all |= hit
            if material:
                union |= hit
            pairs.append({"raster": l.path, "coverage": round(cov, 3), "rim_coverage": round(rim_cov, 3),
                          "bbox_iou": round(b_iou, 3), "material": material, "clipped_to_shape": base is s})
        pairs.sort(key=lambda r: (not r["material"], -r["coverage"]))
        shapes_out.append({
            "shape": s.path, "z": s.z, "fx": s.fx_inherited, "visible_px": vis,
            "canvas_ratio": round(area(inter(sb, doc.canvas)) / canvas_area, 5),
            "window_exempt": _is_window(doc, s, p),
            "coverage": round(float(union.sum() / vis), 3),          # material union (N7 measure)
            "max_coverage": max((r["coverage"] for r in pairs if r["material"]), default=0.0),
            "any_raster_coverage": round(float(union_all.sum() / vis), 3),
            "pairs": pairs[:5],
        })
    res = {"where": doc.where, "shapes": shapes_out}
    doc.memo[key] = res
    return res


def docs_for(doc: Doc, include_embedded: bool) -> list[Doc]:
    out = [doc]
    if include_embedded:
        out += [d for _, d in doc.embedded()]
    return out


def covered_shapes(doc: Doc, params: dict | None = None, threshold: float | None = None) -> list[dict]:
    p = merged(MATERIAL_DEFAULTS, params)
    thr = p["min_coverage"] if threshold is None else threshold
    hits = []
    for d in docs_for(doc, p["include_embedded_psd"]):
        for s in raster_over_shape(d, p)["shapes"]:
            if s["coverage"] >= thr and not s["window_exempt"]:
                hits.append({"doc": d.where, **s})
    return hits


# ---------------------------------------------------------------------------
# effects on shapes
# ---------------------------------------------------------------------------
def _outer_ratio(doc: Doc, root: Doc, placed: dict) -> float:
    """Share of the outer canvas that one pixel of `doc` represents (embedded
    docs are scaled by their placed bbox)."""
    if doc is root:
        return 1.0 / (root.width * root.height)
    pb = placed.get(doc.where)
    pa = area(inter(pb, root.canvas)) if pb else 0
    return (pa / (doc.width * doc.height)) / (root.width * root.height) if pa else 0.0


def shape_effects(doc: Doc, hidden_coverage: float, material_params: dict | None = None,
                  include_embedded: bool = True, surface_min_canvas_ratio: float = 0.0,
                  surface_name_regex: str | None = None) -> dict:
    """Count *surface* shapes and how many carry live effects.

    A surface is a visible shape whose bbox covers >= surface_min_canvas_ratio
    of the outer canvas (embedded PSB shapes scaled by their placement), or
    whose path matches surface_name_regex. Small flat shapes (pixel-art icon
    parts, dividers) are not surfaces and are not counted either way."""
    p = merged(MATERIAL_DEFAULTS, material_params)
    rx = compile_re(surface_name_regex)
    placed = {d.where: l.bbox for l, d in doc.embedded()} if include_embedded else {}
    total = fx_shapes = hidden = all_shapes = 0
    hidden_names = []
    per_doc = []
    for d in docs_for(doc, include_embedded):
        cov = {s["z"]: s for s in raster_over_shape(d, p)["shapes"]}
        unit = _outer_ratio(d, doc, placed)
        shapes = [x for x in d.leaves() if x.kind == "shape" and x.visible and x.opacity > 0]
        vis = [x for x in shapes
               if area(inter(x.bbox, d.canvas)) * unit >= surface_min_canvas_ratio or (rx and rx.search(x.path))]
        fx = [x for x in vis if x.fx_inherited]
        hid = [x for x in fx if x.z in cov and cov[x.z]["coverage"] >= hidden_coverage
               and not cov[x.z]["window_exempt"]]
        all_shapes += len(shapes)
        total += len(vis)
        fx_shapes += len(fx)
        hidden += len(hid)
        label = "" if d is doc else d.where.split(">>")[-1] + ">>"
        hidden_names += [label + x.path for x in hid]
        per_doc.append({"doc": d.where, "shapes": len(shapes), "surface_shapes": len(vis), "fx_shapes": len(fx),
                        "fx_hidden": len(hid)})
    return {"all_visible_shapes": all_shapes, "visible_shapes": total, "fx_shapes": fx_shapes, "fx_hidden": hidden,
            "effective": fx_shapes - hidden, "hidden_names": hidden_names[:20], "per_doc": per_doc}


# ---------------------------------------------------------------------------
# type layers
# ---------------------------------------------------------------------------
def type_layers(doc: Doc, min_iou: float) -> dict:
    leaves = doc.leaves()
    types = [x for x in leaves if x.kind == "type"]
    rasters = [x for x in leaves if x.kind in RASTER_KINDS and x.visible and x.opacity > 0]
    hidden = []
    for t in types:
        if t.visible:
            continue
        best = None
        for r in rasters:
            v = iou(t.bbox, r.bbox)
            if v >= min_iou and (best is None or v > best[1]):
                best = (r.path, round(v, 3))
        hidden.append({"name": t.path, "bbox": list(t.bbox),
                       "raster_in_place": {"layer": best[0], "iou": best[1]} if best else None})
    return {"total": len(types), "visible": sum(t.visible for t in types), "hidden": hidden}


# ---------------------------------------------------------------------------
# smart objects that only wrap an opaque rectangular crop
# ---------------------------------------------------------------------------
def so_rasters(doc: Doc, opaque_alpha: int) -> list[dict]:
    key = ("so", opaque_alpha)
    if key in doc.memo:
        return doc.memo[key]
    out = []
    for x in doc.leaves():
        if x.kind != "smartobject":
            continue
        rec = {"layer": x.path, "z": x.z, "visible": x.visible, "bbox": list(x.bbox),
               "placed": [x.bbox[2] - x.bbox[0], x.bbox[3] - x.bbox[1]]}
        if doc.so_is_psd(x):
            rec["content"] = "psd"
        else:
            im = doc.so_image(x)
            if im is None:
                rec["content"] = "unreadable"
            else:
                a = np.asarray(im)[:, :, 3]
                border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
                rec.update(content="raster", source=list(im.size),
                           opaque_frac=round(float((a >= opaque_alpha).mean()), 4),
                           border_opaque=round(float((border >= opaque_alpha).mean()), 4))
        base = x.clip_base
        rec["clip_base"] = None if base is None else {"layer": base.path, "kind": base.kind, "fx": base.fx_inherited,
                                                      "name": base.name}
        out.append(rec)
    doc.memo[key] = out
    return out


# ---------------------------------------------------------------------------
# instance families (same component, same size)
# ---------------------------------------------------------------------------
def instance_family(doc: Doc, spec: dict) -> list[dict]:
    rx = compile_re(spec["regex"])
    measure = spec.get("measure", "group_bbox")
    want_group = measure == "group_bbox"
    out = []
    for x in doc.layers:
        if x.is_group != want_group or not rx.search(x.name):
            continue
        if spec.get("visible_only") and not x.visible:
            continue
        w, h = x.bbox[2] - x.bbox[0], x.bbox[3] - x.bbox[1]
        if w <= 0 or h <= 0:
            continue
        out.append({"layer": x.path, "z": x.z, "w": w, "h": h, "bbox": list(x.bbox),
                    "n_layers": sum(1 for y in doc.layers if y.parents[:len(x.parents) + 1] == x.parents + [x.name])
                    if x.is_group else 1})
    return out


def size_spread(members: list[dict]) -> dict:
    ws = [m["w"] for m in members]
    hs = [m["h"] for m in members]
    sw = (max(ws) - min(ws)) / max(ws)
    sh = (max(hs) - min(hs)) / max(hs)
    mw, mh = statistics.median(ws), statistics.median(hs)
    return {"spread_w": round(sw, 4), "spread_h": round(sh, 4), "median": [mw, mh]}


def edge_cut(doc: Doc, x: L, edge_px: int) -> list[str]:
    """Sides where a raster layer touches the canvas edge with opaque content,
    i.e. its pixels stop exactly at the canvas boundary."""
    W, H = doc.width, doc.height
    b = x.bbox
    a = doc.alpha(x)
    sides = []
    checks = [("left", b[0] <= edge_px, lambda a: a[:, 0]), ("top", b[1] <= edge_px, lambda a: a[0]),
              ("right", b[2] >= W - edge_px, lambda a: a[:, -1]), ("bottom", b[3] >= H - edge_px, lambda a: a[-1])]
    for name, touches, line in checks:
        if not touches:
            continue
        if a is None or (line(a) > 0).any():
            sides.append(name)
    return sides


def descendants_of(doc: Doc, g: L) -> list[L]:
    pref = g.parents + [g.name]
    return [y for y in doc.layers if y.z > g.z and y.parents[:len(pref)] == pref]


# ---------------------------------------------------------------------------
# full-canvas rasters (scene background kept as image)
# ---------------------------------------------------------------------------
def canvas_rasters(doc: Doc, min_ratio: float) -> list[dict]:
    canvas_area = doc.width * doc.height
    out = []
    for x in doc.leaves():
        if x.kind not in RASTER_KINDS or not x.visible or x.opacity == 0:
            continue
        cov = area(inter(x.bbox, doc.canvas)) / canvas_area
        if cov < min_ratio:
            continue
        rec = {"layer": x.path, "kind": x.kind, "canvas_coverage": round(cov, 3)}
        if x.kind == "smartobject" and doc.so_is_psd(x):
            inner = next((d for l, d in doc.embedded() if l.z == x.z), None)
            if inner is not None and not canvas_rasters(inner, min_ratio):
                continue  # embedded PSB without a full-size raster: native content
            rec["content"] = "psd"
        out.append(rec)
    return out


def summary(doc: Doc) -> dict[str, Any]:
    leaves = doc.leaves()
    kinds: dict[str, int] = {}
    for x in leaves:
        kinds[x.kind] = kinds.get(x.kind, 0) + 1
    return {"canvas": [doc.width, doc.height], "layers": len(doc.layers), "kinds": kinds}
