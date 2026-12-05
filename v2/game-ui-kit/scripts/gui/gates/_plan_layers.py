"""Layers that cover each other (M9, user 05/12/2026, real run AS94 Pause).

"Khi một phần tử UI nằm đè lên phần tử khác, mỗi phần tử được dựng lại như một vật trọn vẹn":
the lower layer is whole and continuous under the upper one (its outer outline complete, the
area behind the upper layer filled with ITS OWN material, never transparent, never a notch that
follows the upper layer); the upper layer is a layer of its own, placed on top. What shows
around the upper layer belongs to the lower one unless the demo says otherwise (measured, not
guessed). Evidence: rebuild/reviews/2026-12-05-codex-trial/popup-dung-theo-nguoi-dung.png (the
right shape) and popup-gen-sai.png (the generated popup with the title's shape cut out of it).

This module is the ONE place that says which components of a plan cover each other. Used by:
  data.component_plan    LAYER_ORDER_MISSING, LAYER_NOT_WHOLE (before any image is paid for)
  export/masters.py      the request prompt of a covered component ("draw it whole ...")
  sprite.layer_whole     OCCLUDER_BAKED_IN on the cut master (gates/sprite_layers.py)
  export/reviews.py      the "Các lớp đè nhau" part of the plan review page

Draw order (the same rule as layout/model.py::build, tests keep the two equal): components
without `z` first, by (role rank, bar part, larger area first, plan order); then the placements
with an explicit `z`, by z.

Thresholds are params of data.component_plan (policy, all unconfirmed):
  layer_touch_px (3)            two boxes "touch" when the gap between facing edges is <= this
  layer_min_overlap_ratio (0.05) an overlap smaller than this share of the smaller box is not a pair
  layer_side_share (0.5)        ... and they must face each other on >= this share of the shorter side
  layer_open_edge_step (18)     see open_edge
  layer_open_edge_share (0.6)   see open_edge
"""

from __future__ import annotations

from typing import Any

import numpy as np

RANK = {"background_scene": 0, "backdrop": 0, "background_ui": 1, "panel": 2, "frame": 3, "bar": 4, "tab": 5,
        "button": 6, "item": 7, "icon": 8, "art": 8, "lettering": 9}
BAR = {"track": 0, "fill": 1, "thumb": 2}
GROUND_ROLES = ("background_scene", "backdrop", "background_ui")
FREE_ROLES = ("art", "item")       # decoration and items sit in front of OR behind panels: the role cannot tell
DEFAULTS = {"layer_touch_px": 3, "layer_min_overlap_ratio": 0.05, "layer_side_share": 0.5,
            "layer_open_edge_step": 18.0, "layer_open_edge_share": 0.6}


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _box(v: Any) -> list[float] | None:
    if isinstance(v, list) and len(v) == 4 and all(_num(x) for x in v) and v[2] > 0 and v[3] > 0:
        return [float(x) for x in v]
    return None


def rows(plan: dict, layout: str) -> list[dict]:
    """Every placement of `layout` in draw order (bottom first): {"name", "component", "role", "box",
    "z" (explicit or None), "rank", "order" (index in the draw order)}."""
    out = []
    for order, (cid, comp) in enumerate((plan.get("components") or {}).items()):
        if not isinstance(comp, dict) or comp.get("role") == "backdrop":
            continue
        here = [p for p in comp.get("placements") or [] if isinstance(p, dict) and p.get("layout") == layout
                and _box(p.get("box"))]
        part = next(iter(comp.get("parts") or []), "") if isinstance(comp.get("parts"), list) else ""
        for n, p in enumerate(here):
            b = _box(p["box"])
            z = p.get("z") if _num(p.get("z")) else None
            out.append({"name": cid if len(here) == 1 else f"{cid}#{n + 1}", "component": cid, "role": comp.get("role"),
                        "box": b, "z": z, "rank": (RANK.get(comp.get("role"), 5), BAR.get(part, 0)),
                        "_sort": (RANK.get(comp.get("role"), 5), BAR.get(part, 0), -(b[2] * b[3]), order, n)})
    plain = sorted([r for r in out if r["z"] is None], key=lambda r: r["_sort"])
    explicit = sorted([r for r in out if r["z"] is not None], key=lambda r: (r["z"], r["_sort"]))
    for i, r in enumerate(plain + explicit):
        r["order"] = i
        r.pop("_sort")
    return plain + explicit


def _relation(a: list[float], b: list[float], cfg: dict) -> dict | None:
    """How two boxes meet: {"kind": "overlap" | "touch", "covered": [x, y, w, h], "side": ...} or None."""
    ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
    bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    ix0, iy0, ix1, iy1 = max(ax0, bx0), max(ay0, by0), min(ax1, bx1), min(ay1, by1)
    iw, ih = ix1 - ix0, iy1 - iy0
    touch = float(cfg["layer_touch_px"])
    small = min(a[2] * a[3], b[2] * b[3])
    if iw > touch and ih > touch and iw * ih >= float(cfg["layer_min_overlap_ratio"]) * small:
        return {"kind": "overlap", "covered": [ix0, iy0, iw, ih]}
    share = float(cfg["layer_side_share"])
    # facing edges within `touch` px (a thin overlap counts as touching), side by side on a long enough run
    if -touch <= -ih <= touch and ih <= touch and iw >= share * min(a[2], b[2]):
        return {"kind": "touch", "covered": [ix0, min(iy0, iy1), iw, abs(ih)],
                "side": "bottom" if ay1 <= by0 + touch and ay0 < by0 else "top"}       # side of a that meets b
    if -touch <= -iw <= touch and iw <= touch and ih >= share * min(a[3], b[3]):
        return {"kind": "touch", "covered": [min(ix0, ix1), iy0, abs(iw), ih],
                "side": "right" if ax1 <= bx0 + touch and ax0 < bx0 else "left"}
    return None


def settings(params: dict | None) -> dict:
    return {k: type(v)((params or {}).get(k, v)) for k, v in DEFAULTS.items()}


def pairs(plan: dict, layout: str, params: dict | None = None) -> list[dict]:
    """Every two placements of different components that overlap or touch, lower one first:
    {"below", "above" (placement names), "below_component", "above_component", "kind", "covered",
     "side" (touch: the side of `below` that meets `above`), "order_by": "z" (the upper one carries an
     explicit z) | "role" | "size", "nested": one box holds the other,
     "ambiguous": True when the two overlap PARTLY (neither holds the other; not the track / fill /
     thumb of a bar), the upper one has no explicit `z`, and its place on top is only a guess: the two
     have the same rank (only their sizes decide), or the upper one is an `art` / `item` (decoration
     sits in front of or behind a panel; real run: three cleaning tools planned above the title plaque
     they sit behind). An icon on a button, a button on a panel are ordered by their roles.}.
    Full-canvas grounds (background roles) are under everything and are not listed."""
    cfg = settings(params)
    rs = [r for r in rows(plan, layout) if r["role"] not in GROUND_ROLES]
    out = []
    for i, lo in enumerate(rs):
        for hi in rs[i + 1:]:
            if lo["component"] == hi["component"]:
                continue
            rel = _relation(lo["box"], hi["box"], cfg)
            if rel is None:
                continue
            by = "z" if hi["z"] is not None else "role" if lo["rank"] != hi["rank"] else "size"
            a, b = lo["box"], hi["box"]

            def holds(p: list[float], q: list[float]) -> bool:
                return q[0] >= p[0] and q[1] >= p[1] and q[0] + q[2] <= p[0] + p[2] and q[1] + q[3] <= p[1] + p[3]

            nested = holds(a, b) or holds(b, a)
            bars = lo["role"] == hi["role"] == "bar" and lo["rank"] != hi["rank"]     # track < fill < thumb
            out.append({"below": lo["name"], "above": hi["name"], "below_component": lo["component"],
                        "above_component": hi["component"], "below_box": a, "above_box": b, "order_by": by,
                        "nested": nested,
                        "ambiguous": by != "z" and rel["kind"] == "overlap" and not nested and not bars
                                     and (by == "size" or hi["role"] in FREE_ROLES), **rel})
    return out


def covering(plan: dict, cid: str, params: dict | None = None) -> list[dict]:
    """The overlap pairs in which a placement of `cid` is the LOWER layer, over every layout."""
    out = []
    layouts = dict.fromkeys(p.get("layout") for p in (plan["components"][cid].get("placements") or [])
                            if isinstance(p, dict))
    for layout in layouts:
        out += [{**p, "layout": layout} for p in pairs(plan, layout, params)
                if p["below_component"] == cid and p["kind"] == "overlap"]
    return out


# ---------------------------------------------------------------- measured on the demo

def open_edge(rgb: np.ndarray, box: list[float], side: str, span: tuple[float, float], cfg: dict,
              hidden: list[list[float]] | None = None) -> dict:
    """Does the content of `box` run INTO its `side` without closing? Along the run `span` of that
    side (image coordinates along the edge), the mean colour of the 3 px right inside the edge is
    compared with the 4 px further in (7..10 px from the edge): an object that ends there has its
    own outline, rim or rounded end in between (a step); an object that goes on under what covers
    it does not. -> {"share": share of the run with a step < layer_open_edge_step, "open": bool}.
    `hidden`: boxes of OTHER components that may cover that strip on the demo. Positions where either
    strip falls inside one of them are left out: the demo shows that third component there, not the
    lower layer (real run 05/12: the popup's top edge under the brush is covered by the title plaque,
    whose flat cream read as "the popup goes on"). Fewer than 8 positions left: not measured."""
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = (int(round(v)) for v in (box[0], box[1], box[0] + box[2], box[1] + box[3]))
    a, b = int(round(span[0])), int(round(span[1]))
    near, far = (1, 4), (7, 11)

    def strip(lo: int, hi: int) -> np.ndarray | None:
        if side == "bottom":
            ys, xs = slice(y1 - hi, y1 - lo), slice(a, b)
        elif side == "top":
            ys, xs = slice(y0 + lo, y0 + hi), slice(a, b)
        elif side == "right":
            ys, xs = slice(a, b), slice(x1 - hi, x1 - lo)
        else:
            ys, xs = slice(a, b), slice(x0 + lo, x0 + hi)
        if ys.start < 0 or xs.start < 0 or ys.stop > h or xs.stop > w or ys.stop <= ys.start or xs.stop <= xs.start:
            return None
        part = rgb[ys, xs].astype(np.float32)
        return part.mean(axis=0 if side in ("bottom", "top") else 1)

    n, f = strip(*near), strip(*far)
    if n is None or f is None or len(n) < 4:
        return {"share": 0.0, "open": False, "measured": False}
    keep = np.ones(len(n), bool)
    across = (y0, y0 + far[1]) if side == "top" else (y1 - far[1], y1) if side == "bottom"         else (x0, x0 + far[1]) if side == "left" else (x1 - far[1], x1)
    for hb in hidden or []:
        if side in ("top", "bottom"):
            if hb[1] < across[1] and hb[1] + hb[3] > across[0]:
                lo_, hi_ = int(max(a, hb[0])) - a, int(min(b, hb[0] + hb[2])) - a
                if hi_ > lo_:
                    keep[max(0, lo_):max(0, hi_)] = False
        else:
            if hb[0] < across[1] and hb[0] + hb[2] > across[0]:
                lo_, hi_ = int(max(a, hb[1])) - a, int(min(b, hb[1] + hb[3])) - a
                if hi_ > lo_:
                    keep[max(0, lo_):max(0, hi_)] = False
    if keep.sum() < 8:
        return {"share": 0.0, "open": False, "measured": False, "hidden_by_others": True}
    n, f = n[keep], f[keep]
    step = np.abs(n - f).max(axis=-1)
    share = float((step < float(cfg["layer_open_edge_step"])).mean())
    return {"share": round(share, 3), "open": share >= float(cfg["layer_open_edge_share"]), "measured": True}


def around(rgb: np.ndarray, below: list[float], above: list[float]) -> dict:
    """What shows right around the upper layer, inside the lower one: is it the lower layer's own rim?
    The rim colour of the lower layer is the median of a band 4..14 px inside the parts of its box
    sides the upper box does not reach. The band looked at straddles the border of the upper box
    (14 px outside to 10 px inside, within the lower box). -> {"rim" (hex), "rim_share": share of that
    band with the rim colour (max channel difference <= 40), "rim_distinct": the middle of the lower
    layer has another colour than its rim (a flat plate has no rim to speak of), "belongs_to": "below"
    when the rim is distinct and rim_share >= 0.25, else "unknown"}. A hint for the request and the
    plan page; it blocks nothing."""
    h, w = rgb.shape[:2]
    bx0, by0, bx1, by1 = (int(round(v)) for v in (below[0], below[1], below[0] + below[2], below[1] + below[3]))
    ux0, uy0, ux1, uy1 = (int(round(v)) for v in (above[0], above[1], above[0] + above[2], above[1] + above[3]))
    bx0, by0, bx1, by1 = max(0, bx0), max(0, by0), min(w, bx1), min(h, by1)
    ux0, uy0, ux1, uy1 = max(bx0, ux0), max(by0, uy0), min(bx1, ux1), min(by1, uy1)
    rim_mask = np.zeros((h, w), bool)
    rim_mask[by0 + 4:by1 - 4, bx0 + 4:bx0 + 14] = True
    rim_mask[by0 + 4:by1 - 4, bx1 - 14:bx1 - 4] = True
    rim_mask[by1 - 14:by1 - 4, bx0 + 4:bx1 - 4] = True
    rim_mask[by0 + 4:by0 + 14, bx0 + 4:bx1 - 4] = True
    rim_mask[max(0, uy0 - 24):uy1 + 24, max(0, ux0 - 24):ux1 + 24] = False
    # the band that straddles the border of the upper box (the plan box is rarely exact to the pixel)
    ring_mask = np.zeros((h, w), bool)
    ring_mask[max(by0, uy0 - 14):min(by1, uy1 + 14), max(bx0, ux0 - 14):min(bx1, ux1 + 14)] = True
    ring_mask[uy0 + 10:uy1 - 10, ux0 + 10:ux1 - 10] = False
    if rim_mask.sum() < 32 or ring_mask.sum() < 32:
        return {"belongs_to": "unknown", "measured": False}
    rim = np.median(rgb[rim_mask].astype(np.float32), axis=0)
    share = float((np.abs(rgb[ring_mask].astype(np.float32) - rim).max(axis=-1) <= 40.0).mean())
    # a rim is a rim only when the inside of the lower layer has another colour (a flat plate has none)
    cy0, cy1, cx0, cx1 = by0 + (by1 - by0) // 4, by1 - (by1 - by0) // 4, bx0 + (bx1 - bx0) // 4, bx1 - (bx1 - bx0) // 4
    inner = rgb[cy0:cy1, cx0:cx1].reshape(-1, 3).astype(np.float32)
    distinct = len(inner) >= 16 and float(np.abs(np.median(inner, axis=0) - rim).max()) > 40.0
    return {"rim": "#%02X%02X%02X" % tuple(int(round(v)) for v in rim), "rim_share": round(share, 3),
            "measured": True, "rim_distinct": bool(distinct),
            "belongs_to": "below" if distinct and share >= 0.25 else "unknown"}


def problems(plan: dict, layout: str, rgb: np.ndarray | None, params: dict | None = None) -> list[dict]:
    """What data.component_plan blocks: [{"code", "message", ...}].

    LAYER_ORDER_MISSING  two components overlap partly (neither holds the other) and the one drawn on
                         top has no `z`: which one is on top is a guess from roles or sizes. Write `z`
                         on the placement of the upper one (and of anything that must stay above it).
    LAYER_NOT_WHOLE      the box of the lower component STOPS where the upper one begins (their facing
                         edges touch), and on the demo its content runs into that edge without closing
                         (open_edge): the box is the visible part, not the whole object."""
    cfg = settings(params)
    out = []
    for p in pairs(plan, layout, params):
        if p["ambiguous"]:
            out.append({"code": "LAYER_ORDER_MISSING", "layout": layout,
                        "components": [p["below_component"], p["above_component"]],
                        "guess": {"below": p["below_component"], "above": p["above_component"], "by": p["order_by"]},
                        "message": f"{p['below_component']} và {p['above_component']} đè một phần lên nhau trên {layout} mà "
                                   f"plan không ghi lớp nào nằm trên (máy chỉ đoán theo {'vai' if p['order_by'] == 'role' else 'cỡ'}: "
                                   f"{p['above_component']} nằm trên). Xem demo rồi ghi `z` ở placement của component NẰM TRÊN "
                                   "(z lớn nằm trên; component có `z` luôn nằm trên component không ghi `z`), và khai box "
                                   "NGUYÊN HÌNH cho component nằm dưới."})
        if p["kind"] != "touch" or rgb is None:
            continue
        # either of the two may be the one that goes on under the other: the one whose content is open there
        for low, high, side in ((p["below"], p["above"], p["side"]),
                                (p["above"], p["below"], {"top": "bottom", "bottom": "top", "left": "right",
                                                          "right": "left"}[p["side"]])):
            lb = p["below_box"] if low == p["below"] else p["above_box"]
            c = p["covered"]
            span = (c[0], c[0] + c[2]) if side in ("top", "bottom") else (c[1], c[1] + c[3])
            others = [r["box"] for r in rows(plan, layout) if r["role"] not in GROUND_ROLES
                      and r["component"] not in (low.split("#")[0], high.split("#")[0])]
            m = open_edge(rgb, lb, side, span, cfg, hidden=others)
            if not m["open"]:
                continue
            ub = p["above_box"] if low == p["below"] else p["below_box"]
            grow = {"top": [lb[0], ub[1] + ub[3] / 2, lb[2], lb[1] + lb[3] - (ub[1] + ub[3] / 2)],
                    "bottom": [lb[0], lb[1], lb[2], ub[1] + ub[3] / 2 - lb[1]],
                    "left": [ub[0] + ub[2] / 2, lb[1], lb[0] + lb[2] - (ub[0] + ub[2] / 2), lb[3]],
                    "right": [lb[0], lb[1], ub[0] + ub[2] / 2 - lb[0], lb[3]]}[side]
            cid_low = low.split("#")[0]
            cid_high = high.split("#")[0]
            name = {"top": "trên", "bottom": "dưới", "left": "trái", "right": "phải"}[side]
            out.append({"code": "LAYER_NOT_WHOLE", "layout": layout, "component": cid_low, "covered_by": cid_high,
                        "side": side, "open_share": m["share"], "box": lb,
                        "suggest": {"box_at_least": [int(round(v)) for v in grow], "z": f"{cid_low} < {cid_high}"},
                        "message": f"Box của {cid_low} dừng đúng ở mép {cid_high} (cạnh {name}) và trên demo hình của nó "
                                   f"chạy thẳng vào mép đó, không khép lại ({m['share']:.0%} đoạn chung): box đang là PHẦN "
                                   f"NHÌN THẤY. Khai box NGUYÊN HÌNH của {cid_low} (kéo dài xuống dưới {cid_high}, ước "
                                   f"lượng theo cạnh/bo góc còn thấy; ít nhất tới {[int(round(v)) for v in grow]}), và ghi "
                                   f"`z` cho cả hai ({cid_low} nhỏ hơn {cid_high})."})
            break
    return out
