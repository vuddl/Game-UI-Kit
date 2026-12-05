"""Why was a sprite blocked: by the IMAGE, or by the PLAN? (AS94 Pause trial, 05/12)

A new image costs the user one of the images they approved (Q3) and one of the
three attempts of the component (K8). It only helps when the image is what is
wrong. Some sprite codes are raised on a perfectly clean cut-out because the
plan does not describe it:

- ASPECT_MISMATCH / UPSCALED_IN_PLACEMENT on a fixed sprite whose master is at
  least as large as its placement on both axes: the sprite is scaled DOWN to
  fit inside the box and one axis falls short only because the box has other
  proportions (the box was measured around the visible part of an object that
  another component covers, or simply a few pixels off). -> PLAN_BOX_ASPECT.
- NOT_COMPACT_STRETCH / NINESLICE_NO_UNIFORM_BAND with no other code: the shape
  cannot be made compact along a stretch axis the plan asks for (a notch, an
  ear, two plain zones). -> PLAN_STRETCH_NOT_COMPACT.

Such a component is NOT sent back to `generate`: its master is kept, no attempt
and no image is spent, and `export next` returns a `fix` action on the plan
with a box / axes proposal computed from the sprite itself (precedent:
PLAN_BOX_MISALIGNED of `export assemble`). Any other code next to these (a cut
edge, an opaque plate, text, a master smaller than its placement...) is a
defect of the image: the component follows K8 as before. When the model sees
that the image really drew another shape than the demo, `export regen` sends
the component back to `generate` on purpose (that does cost an attempt).

Nothing here changes a threshold: the gates decide what blocks; this module only
reads their codes, the facts of the build and the policy values they used.
"""

from __future__ import annotations

from ..gates import data_export as G
from ..policy import policy as P
from ..runner import specs

SIZE_CODES = ("ASPECT_MISMATCH", "UPSCALED_IN_PLACEMENT")
STRETCH_CODES = ("NOT_COMPACT_STRETCH", "NINESLICE_NO_UNIFORM_BAND")
PLAN_CLASS = SIZE_CODES + STRETCH_CODES
BOX_CODE = "PLAN_BOX_ASPECT"
STRETCH_CODE = "PLAN_STRETCH_NOT_COMPACT"
PLAN_FIX_CODES = (BOX_CODE, STRETCH_CODE)
STOP_CODE = "PLAN_FIX_NOT_CONVERGED"
SIZE_GATE = "sprite.optimal_size"
STRETCH_ROLES = ("button", "panel", "frame", "bar", "tab", "background_ui")      # references/sprite.md: only bodies stretch


def stretch_option(master_img, comp: dict, master_size: list) -> dict | None:
    """A body whose sprite has other proportions than its box can often keep the demo's box and
    stretch along the axis that falls short (real run AS94 05/12: the whole popup, 1.178 against a
    box of 1.096, was proposed a box 44 px shorter than the demo while it 9-slices along y with a
    clean round trip). -> {"axes", "boxes"} when normalize.compact builds that axis without error
    at the plan's sizes, else None. Tried before any box change."""
    if master_img is None or comp.get("role") not in STRETCH_ROLES:
        return None
    mp = G.max_placement(comp)
    if not mp or not master_size or min(master_size) < 1:
        return None
    from ..sprite import normalize as N

    short = "y" if master_size[0] / master_size[1] > mp[0] / mp[1] else "x"
    have = G.axes_of(comp)
    for axes in dict.fromkeys(["".join(a for a in "xy" if a in have + short), short]):
        try:
            canvas, border, info = N.compact(master_img, axes, mp, mp)
        except Exception:
            continue
        if canvas is None or (info or {}).get("error") or (info or {}).get("skipped_axes"):
            continue
        boxes = [{"layout": pl.get("layout"), "box": [int(round(v)) for v in pl["box"]]}
                 for pl in comp.get("placements") or [] if isinstance(pl, dict) and isinstance(pl.get("box"), list)]
        return {"axes": axes, "boxes": boxes, "border": border, "sprite": [int(canvas.shape[1]), int(canvas.shape[0])]}
    return None


def ceil4(v: float) -> int:
    v = int(round(v))
    return v + (-v) % 4


def max_rounds() -> int:
    return int(P.load().runner("plan_fix.max_rounds"))


def _up(v: float) -> float:
    """Rounded UP to 4 decimals: a value this large is enough."""
    import math

    return math.ceil(float(v) * 10000 - 1e-9) / 10000


def _centred(box: list, size: list[int]) -> list[int]:
    x, y, w, h = (float(v) for v in box[:4])
    return [int(round(x + (w - size[0]) / 2)), int(round(y + (h - size[1]) / 2)), int(size[0]), int(size[1])]


_ANCHOR_VI = {"center": "giữ tâm", "top": "neo mép trên", "bottom": "neo mép dưới", "left": "neo mép trái",
              "right": "neo mép phải"}


def _anchors(box: list, size: list[int]) -> dict[str, list[int]]:
    """Every way to put a box of `size` on the box of the plan: the centre, and each side kept on the
    axes whose length changes. {"center" | "top" | "bottom" | "left" | "right" | "top-left"...: box}."""
    x, y, w, h = (float(v) for v in box[:4])
    xs = {"": x + (w - size[0]) / 2} if abs(size[0] - w) < 0.5 else {"left": x, "": x + (w - size[0]) / 2,
                                                                        "right": x + w - size[0]}
    ys = {"": y + (h - size[1]) / 2} if abs(size[1] - h) < 0.5 else {"top": y, "": y + (h - size[1]) / 2,
                                                                        "bottom": y + h - size[1]}
    return {("-".join(k for k in (ky, kx) if k) or "center"): [int(round(vx)), int(round(vy)), int(size[0]), int(size[1])]
            for ky, vy in ys.items() for kx, vx in xs.items()}


def _edge_map(gray, sigma: float):
    from scipy import ndimage

    g = ndimage.gaussian_filter(gray.astype("float32"), 1.0)
    e = (ndimage.sobel(g, axis=0) ** 2 + ndimage.sobel(g, axis=1) ** 2) ** 0.5
    return ndimage.gaussian_filter(e, sigma)


def anchor_scores(sprite, demo, boxes: dict[str, list[int]], ignore: list | None = None) -> dict[str, float]:
    """How well the sprite (PIL RGBA), drawn at each candidate box, matches the demo (PIL RGB) there:
    normalised correlation of the blurred edge maps (the outline of the sprite's alpha and its inner
    edges against the edges of the demo crop). `ignore`: boxes [x, y, w, h] of the components drawn
    ABOVE this one (their edges on the demo are not this sprite's): left out of both maps.
    Measured on the demo itself, nothing is assumed."""
    import numpy as np
    from PIL import Image

    sigma = float(P.load().runner("triage.anchor_blur_sigma"))
    out = {}
    first = next(iter(boxes.values()))
    im = sprite.convert("RGBA").resize((max(2, first[2]), max(2, first[3])), Image.LANCZOS)
    arr = np.asarray(im).astype("float32")
    alpha = arr[..., 3] / 255.0
    luma = (arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114) * alpha
    es = _edge_map(luma, sigma) + _edge_map(alpha * 255.0, sigma)
    es = es - es.mean()
    d = np.asarray(demo.convert("L")).astype("float32")
    H, W = d.shape
    keep = np.ones((H, W), bool)
    for bx, by, bw, bh in ignore or []:
        keep[max(0, int(by) - 4):max(0, int(by + bh) + 4), max(0, int(bx) - 4):max(0, int(bx + bw) + 4)] = False
    for name, (x, y, w, h) in boxes.items():
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 - x0 < 8 or y1 - y0 < 8:
            out[name] = -1.0
            continue
        k = keep[y0:y1, x0:x1]
        if k.mean() < 0.1:
            out[name] = -1.0
            continue
        ed = _edge_map(d[y0:y1, x0:x1], sigma)
        part = es[y0 - y:y1 - y, x0 - x:x1 - x] * k
        ed = (ed - ed[k].mean()) * k
        den = float((part * part).sum() ** 0.5 * (ed * ed).sum() ** 0.5)
        out[name] = round(float((part * ed).sum()) / den, 4) if den > 1e-6 else -1.0
    return out


def box_options(master_size: list, comp: dict, look=None) -> dict:
    """Boxes with the proportions of the sprite, for every placement of a fixed component.

    `fit`: the sprite inside the box of the plan (the side that already touches the box is kept,
    the other one shrinks): right when the whole object is visible on the demo.
    `cover`: the box of the plan inside the sprite (the side that falls short is kept, the other
    one grows): right when the box of the plan is only the visible part of an object another
    component covers; the model moves it so the visible part matches.
    Where the new box sits on the old one is MEASURED on the demo when `look(layout)` gives
    (sprite RGBA, demo RGB): the centre and each kept side are tried (anchor_scores) and the best
    one is proposed, with `anchor`, `anchor_scores` and `off_px` (how far each side of the new box
    is from the box of the plan: a sprite of other proportions cannot keep both sides). Real run
    05/12: "same centre" put a popup 17 px below its top edge on the demo. For `fit`, a side is kept
    only while the opposite side stays inside the alignment range of the fidelity gate; else the
    centre is proposed and `anchor_best_on_demo` names the side the demo matched. Without `look`:
    the centre."""
    w, h = (float(v) for v in master_size[:2])
    aspect = w / h
    out = {"sprite": [int(w), int(h)], "sprite_aspect": round(aspect, 4), "fit": {"boxes": []}, "cover": {"boxes": []}}
    for n, p in enumerate(comp.get("placements") or []):
        pw, ph = float(p["box"][2]), float(p["box"][3])
        narrow = aspect < pw / ph                           # the sprite is narrower than the box
        fit = [int(round(ph * aspect)), int(round(ph))] if narrow else [int(round(pw)), int(round(pw / aspect))]
        cover = [int(round(pw)), int(round(pw / aspect))] if narrow else [int(round(ph * aspect)), int(round(ph))]
        seen = None
        if look is not None:
            try:
                seen = look(p.get("layout"))
            except Exception:                               # a proposal must never stop the run
                seen = None
        for name, size in (("fit", fit), ("cover", cover)):
            row = {"placement": n, "layout": p.get("layout"), "box_now": list(p["box"][:4]),
                   "box": _centred(p["box"], size), "anchor": "center"}
            if seen is not None:
                cands = _anchors(p["box"], size)
                scores = anchor_scores(seen[0], seen[1], cands, seen[2] if len(seen) > 2 else None)
                best = max(scores, key=lambda k: (scores[k], k == "center"))
                # the centre stays unless a side is clearly better (two round knobs score the same anywhere)
                if scores[best] - scores.get("center", -1.0) >= float(P.load().runner("triage.anchor_min_gain")):
                    # `fit`: the whole object is visible, so the box of the plan is its true extent. Keeping one
                    # side pushes the opposite side away by the whole difference; beyond the alignment range of
                    # the fidelity gate (a share of the side) the assembled screen is visibly wrong there (real
                    # run: a popup 34 px short at the bottom, its buttons hanging over its rim). Then the
                    # centre, which keeps both sides inside the range, is proposed, and the row says so.
                    reach = float(P.load().value("composite.region_fidelity", "cut_edge_side_ratio"))
                    far = max(abs(size[0] - pw) / pw, abs(size[1] - ph) / ph)
                    if name == "fit" and far > reach >= far / 2:
                        row["anchor_best_on_demo"] = best
                    else:
                        row["box"], row["anchor"] = cands[best], best
                row["anchor_scores"] = scores
            b, o = row["box"], p["box"]
            row["off_px"] = {"left": int(round(b[0] - o[0])), "top": int(round(b[1] - o[1])),
                             "right": int(round((b[0] + b[2]) - (o[0] + o[2]))),
                             "bottom": int(round((b[1] + b[3]) - (o[1] + o[3])))}
            out[name]["boxes"].append(row)
    for name in ("fit", "cover"):
        sizes = [b["box"][2:] for b in out[name]["boxes"]]
        big = [max(s[0] for s in sizes), max(s[1] for s in sizes)]
        out[name]["size"], out[name]["export_size"] = big, [ceil4(big[0]), ceil4(big[1])]
    pw, ph = G.max_placement(comp)
    out["placement"] = [int(pw), int(ph)]
    out["placement_aspect"] = round(pw / ph, 4)
    return out


def fixed_fit(master_size: list, placement: list) -> dict:
    """What normalize.fixed + sprite.optimal_size would say for a fixed sprite of this master in
    this placement, from the policy values they use: {"content", "canvas", "short": {axis: ratio},
    "aspect_off", "blocks", "snapped", "needed_snap", "needed_tolerance"}.
    `needed_snap`: the smallest normalize.aspect_snap_ratio that would fit the sprite exactly;
    `needed_tolerance`: the smallest sprite.optimal_size.placement_tolerance that would let the
    sprite pass as it is (no snap). Both are reported to the user, never applied here."""
    pol = P.load()
    snap = float(pol.runner("normalize.aspect_snap_ratio"))
    tol = float(pol.value(SIZE_GATE, "placement_tolerance"))
    pad = int(pol.value(SIZE_GATE, "placement_pad_px"))
    up = float(pol.value(SIZE_GATE, "upscale_max_ratio"))
    w, h = (int(v) for v in master_size[:2])
    mw, mh = (int(v) for v in placement[:2])
    s = min(mw / w, mh / h, 1.0)
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    needed_snap = max(abs(tw - mw) / mw, abs(th - mh) / mh) if (w >= mw and h >= mh) else None
    snapped = needed_snap is not None and needed_snap <= snap
    if snapped:
        tw, th = mw, mh
    cw, ch = ceil4(tw), ceil4(th)
    ratios = {"x": cw / mw, "y": ch / mh}
    slack = {"x": max(tol, pad / mw), "y": max(tol, pad / mh)}
    short = {k: round(v, 4) for k, v in ratios.items() if v * up * (1 + slack[k]) < 1.0}
    aspect_off = abs(ratios["x"] / ratios["y"] - 1)
    need_tol = max([1 / (v * up) - 1 for v in ratios.values() if v * up < 1.0] + [aspect_off / 2, 0.0])
    return {"content": [tw, th], "canvas": [cw, ch], "short": short, "aspect_off": round(aspect_off, 4),
            "aspect_mismatch": aspect_off > slack["x"] + slack["y"], "snapped": snapped,
            "blocks": bool(short) or aspect_off > slack["x"] + slack["y"],
            "needed_snap": None if needed_snap is None else _up(needed_snap),
            "needed_tolerance": _up(need_tol),
            "policy": {"aspect_snap_ratio": snap, "placement_tolerance": tol, "placement_pad_px": pad}}


def _must_stretch(comp: dict) -> str:
    """The axes on which the placements really differ in size (the same rule as normalize.compact)."""
    slack = float(P.load().runner("nineslice.same_size_ratio"))
    (lw, lh), (mw, mh) = specs.placement_sizes(comp)
    return ("x" if mw - lw > max(2, slack * mw) else "") + ("y" if mh - lh > max(2, slack * mh) else "")


def _anchor_text(name: str) -> str:
    return " + ".join(_ANCHOR_VI.get(k, k) for k in name.split("-")) if name != "center" else _ANCHOR_VI["center"]


def _boxes_text(boxes: list[dict]) -> str:
    def one(b: dict) -> str:
        text = f"{b['layout']}: {b['box_now']} → {b['box']}"
        if b.get("anchor_scores"):
            off = {k: v for k, v in (b.get("off_px") or {}).items() if v}
            if b.get("anchor_best_on_demo"):
                text += (f" ({_anchor_text(b['anchor'])}: trên demo {_anchor_text(b['anchor_best_on_demo'])} khớp hơn, nhưng "
                         "sẽ đẩy mép đối diện lệch quá tầm căn chỉnh nên chia đều hai phía; sprite SAI TỶ LỆ so với demo, "
                         "muốn khớp cả hai mép thì phải `regen` đúng tỷ lệ")
            else:
                text += f" ({_anchor_text(b['anchor'])}, đo trên demo: khớp nhất trong {len(b['anchor_scores'])} cách neo"
            text += ("; so với box cũ lệch " + ", ".join(f"{k} {v:+d} px" for k, v in off.items()) if off else "") + ")"
        return text

    return "; ".join(one(b) for b in boxes)


def demo_look(kit, plan: dict, cid: str):
    """look(layout) for box_options: (the master of `cid` as RGBA, the approved screen as RGB, the boxes
    of the components the plan draws above `cid` there), or None."""
    from PIL import Image

    from ..gates import _plan_layers as PLY
    from ..kit import paths

    def look(layout):
        index = (kit.read_json_opt(paths.MASTERS) or {}).get("components") or {}
        row, target = index.get(cid), (plan.get("targets") or {}).get(layout)
        if not row or not target or not kit.path(row["path"]).is_file() or not kit.path(target["image"]).is_file():
            return None
        above = [p["above_box"] for p in PLY.pairs(plan, layout) if p["below_component"] == cid and p["kind"] == "overlap"]
        with Image.open(kit.path(row["path"])) as a, Image.open(kit.path(target["image"])) as b:
            return a.convert("RGBA"), b.convert("RGB"), above

    return look


def _box_problem(cid: str, comp: dict, master: list, codes: list[str], declined: bool = False, look=None,
                 master_img=None) -> dict:
    opt = box_options(master, comp, look)
    st = None if declined else stretch_option(master_img, comp, master)
    fit = fixed_fit(master, opt["placement"])
    w, h = opt["sprite"]
    pw, ph = opt["placement"]
    # The plan asked for a 9-slice and the USER answered "Không dùng 9-slice" on the review page: the
    # component is now one fixed sprite built from the same master at its largest placement, and
    # only then do the proportions of the box matter (real run AS94 05/12, an ad plate off by 2.46%).
    why = (f"Người dùng đã chọn \"Không dùng 9-slice\" cho {cid} trên trang duyệt, nên nó được xuất CỐ ĐỊNH từ cùng "
           f"master ở cỡ chỗ đặt lớn nhất ({pw}×{ph} px); khi còn là 9-slice thì tỷ lệ của box không ảnh hưởng. "
           "Nếu người dùng có ghi chú kèm (xem `user_notes`) thì làm theo ghi chú trước. ") if declined else ""
    first = ""
    if st:
        first = (f"(0) ƯU TIÊN — {cid} là thân giãn được: GIỮ NGUYÊN box như demo ("
                 + "; ".join(f"{b['layout']}: {b['box']}" for b in st["boxes"])
                 + f") và đặt stretchable.axes = \"{st['axes']}\" (kèm nine_slice: {{\"status\": \"proposed\"}}, reason "
                 "theo thiết kế). Script đã dựng thử 9-slice trên chính sprite này ở cỡ box: đạt. Chỉ dùng (a)/(b) "
                 "khi thiết kế không cho phần này co giãn. ")
    return {
        "component": cid, "codes": [BOX_CODE], "gate_codes": list(codes), "cause": "plan",
        **({"because": "nineslice_declined"} if declined else {}),
        "sprite": {"master_size": [w, h], "aspect": opt["sprite_aspect"]},
        "placement": {"size": [pw, ph], "aspect": opt["placement_aspect"]},
        "suggest": {**({"stretch": st} if st else {}), "fit": opt["fit"], "cover": opt["cover"]},
        "measured": {k: fit[k] for k in ("short", "aspect_off", "needed_snap", "needed_tolerance", "policy")},
        "fix": (why + first + f"Sprite của {cid} cắt sạch và đủ lớn ({w}×{h} px, tỷ lệ rộng:cao {opt['sprite_aspect']:g}), nhưng box "
                f"trong plan là {pw}×{ph} px (tỷ lệ {opt['placement_aspect']:g}). Lệch là do tỷ lệ của box, gen lại ảnh "
                "không sửa được: sửa box trong drafts/plan.json rồi nộp lại bằng `export plan`. "
                f"(a) Vật nhìn thấy TRỌN trên demo: lấy box theo tỷ lệ sprite, giữ chiều đang chạm chỗ đặt "
                f"({_boxes_text(opt['fit']['boxes'])}), export_size {opt['fit']['export_size']}. Sprite có tỷ lệ khác "
                "box nên KHÔNG thể vừa giữ tỷ lệ vừa khớp cả hai mép của box cũ: box đề xuất neo theo cách khớp demo nhất. "
                f"(b) Vật bị component khác CHE một phần (box đang là phần nhìn thấy): khai box NGUYÊN VẬT cỡ "
                f"{opt['cover']['size'][0]}×{opt['cover']['size'][1]} px, export_size {opt['cover']['export_size']}, đặt "
                "sao cho phần nhìn thấy khớp demo và phần dư nằm dưới component che nó; ghi `z` nhỏ hơn `z` của "
                "component che. Chỉ khi ảnh gen vẽ SAI hình so với demo mới dùng lệnh `regen` (tốn một lượt và một ảnh)."),
    }


def _stretch_problem(cid: str, comp: dict, axes: str, master: list | None, codes: list[str], info: dict,
                     measured: dict, look=None) -> dict:
    limit = int(P.load().value(SIZE_GATE, "max_uniform_stretch_run_px"))
    bad: dict[str, dict] = {}
    for axis in "xy":
        run = measured.get(f"uniform_run_{axis}")
        if axis in axes and isinstance(run, (int, float)) and run > limit:
            bad[axis] = {"uniform_run_px": int(run), "limit_px": limit}
    for axis, why in (info.get("skipped_axes") or {}).items():
        if axis in axes:
            bad.setdefault(axis, {}).update(reason=str((why or {}).get("reason") or "không có dải đều"))
    for axis in str(info.get("axis") or "") if info.get("error") == "NINESLICE_NO_UNIFORM_BAND" else "":
        if axis in axes:
            bad.setdefault(axis, {}).setdefault("reason", "9-slice dựng lại không ra đúng ảnh")
    if not bad:                                             # the gate did not say which axis: every stretch axis
        bad = {axis: {} for axis in axes}
    must = _must_stretch(comp)
    stuck = sorted(a for a in bad if a in must)
    keep = "".join(a for a in axes if a not in bad)
    out = {"component": cid, "codes": [STRETCH_CODE], "gate_codes": list(codes), "cause": "plan",
           "axes_now": axes, "not_compact": bad, "must_stretch": must,
           "suggest": {"axes": None if stuck else keep}}
    names = ", ".join(f"{a}" + (f" (còn {v['uniform_run_px']} px đều, giới hạn {v['limit_px']} px)"
                                if "uniform_run_px" in v else f" ({v.get('reason', 'không gọn được')})")
                      for a, v in sorted(bad.items()))
    head = (f"Sprite của {cid} sạch, nhưng hình này không thu gọn được trên trục giãn plan khai "
            f"(stretchable.axes \"{axes}\"): {names}. Đây là lỗi của plan (hình có tai/khía hoặc hai đoạn phẳng), gen lại "
            "ảnh không sửa được: sửa drafts/plan.json rồi nộp lại bằng `export plan`. ")
    if stuck:
        out["fix"] = (head + f"Trục {', '.join(stuck)} BẮT BUỘC giãn vì các chỗ đặt khác cỡ nhau: tách thành các component "
                      "cố định theo từng cỡ, hoặc tách phần đầu/thân thành component riêng. Chỉ khi ảnh gen tự thêm hoa "
                      "văn mà demo không có mới dùng lệnh `regen` (tốn một lượt và một ảnh).")
        return out
    if keep:
        out["fix"] = head + (f"Bỏ trục không gọn được: đặt stretchable.axes thành \"{keep}\" (trục còn lại vẫn 9-slice); "
                             "export_size trên trục bỏ giãn bằng chỗ đặt lớn nhất, làm tròn lên bội 4.")
        return out
    out["fix"] = head + ("Đổi sang sprite cố định: stretchable.axes \"\", bỏ trường nine_slice, export_size bằng chỗ đặt "
                         "lớn nhất (làm tròn lên bội 4).")
    if master:
        fit = fixed_fit(master, G.max_placement(comp))
        if fit["blocks"]:
            opt = box_options(master, comp, look)
            out["suggest"].update(fit=opt["fit"], cover=opt["cover"])
            out["sprite"] = {"master_size": opt["sprite"], "aspect": opt["sprite_aspect"]}
            out["placement"] = {"size": opt["placement"], "aspect": opt["placement_aspect"]}
            out["measured"] = {k: fit[k] for k in ("short", "aspect_off", "needed_snap", "needed_tolerance", "policy")}
            out["fix"] += (f" Khi cố định, sprite (tỷ lệ {opt['sprite_aspect']:g}) không khít box {opt['placement'][0]}×"
                           f"{opt['placement'][1]} (tỷ lệ {opt['placement_aspect']:g}): sửa luôn box theo tỷ lệ sprite "
                           f"({_boxes_text(opt['fit']['boxes'])}), export_size {opt['fit']['export_size']}.")
    return out


def plan_problem(cid: str, comp: dict, axes: str, codes: list[str], info: dict | None,
                 measured: dict | None = None, look=None, master_img=None) -> dict | None:
    """The plan problem behind `codes`, or None when the image is to blame (K8 as before).

    `axes`: the stretch axes in force for the component (the plan's, or "" once the user refused
    its 9-slice); `info`: what normalize said about the build (master_size, upscale_needed,
    skipped_axes, error...); `measured`: the details of sprite.optimal_size for the sprite."""
    codes = list(dict.fromkeys(codes or []))
    info, measured = info or {}, measured or {}
    if not codes or any(c not in PLAN_CLASS for c in codes):
        return None                                         # another defect: the image is not clean
    if info.get("upscale_needed"):
        return None                                         # the master is smaller than its placement: a larger image
    master = info.get("master_size") or info.get("scaled")
    if any(c in STRETCH_CODES for c in codes):
        if not axes:
            return None
        return _stretch_problem(cid, comp, axes, master, codes, info, measured, look)
    if axes and info.get("mode") != "fixed":
        return None                                         # a size code on the fixed axis of a 9-slice: not a box matter
    if not master or min(master) < 1:
        return None
    pw, ph = G.max_placement(comp)
    if master[0] < pw or master[1] < ph:
        return None
    return _box_problem(cid, comp, master, codes, declined=bool(G.axes_of(comp)) and not axes, look=look,
                        master_img=master_img)


def fix_action_text(problems: list[dict]) -> str:
    names = ", ".join(f"{p['component']} ({', '.join(p['codes'])})" for p in problems)
    return ("Sprite của các component sau SẠCH nhưng plan không khớp: " + names + ". Không gen lại ảnh và không tốn "
            "lượt thử nào: sửa drafts/plan.json theo `fix` và `suggest` của từng mục trong `problems` (chỉ đổi box / "
            "export_size / stretchable / z của các component đó), nộp lại bằng lệnh `then`; người dùng duyệt lại kế hoạch "
            "rồi script dùng lại các ảnh đã có. Chỉ khi ảnh gen vẽ sai hình so với demo mới dùng lệnh `regen`.")
