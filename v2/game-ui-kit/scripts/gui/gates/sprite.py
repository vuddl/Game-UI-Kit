"""Sprite gates: one rule per gate, measured on the PNG files themselves.

Inputs follow tests/regression/README.md: `spec['path']` is a Path or a list
of Paths; extra `{path, sha256}` keys and `context` arrive resolved. Facts a
pixel cannot tell (role, placement, requested states, screen names) come from
`params` or from kit data (manifest, mockup layouts, briefs), never from file
names of a particular sample. Self-declared flags are never trusted.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._sprite_util import (
    alpha_bbox,
    as_paths,
    components,
    fraction_in_bins,
    hue_clusters,
    load_rgba,
    longest_run,
    margins,
    ocr_text,
    phash,
    read_json,
    sha256_file,
)

# ------------------------------------------------------------------ helpers


def _kit_dir(spec: dict) -> Path:
    p = spec["path"]
    return Path(p[0] if isinstance(p, list) else p)


def _layout_items(kit: Path):
    """Yield (layout file, item) for every item of every mockup layout."""
    for f in sorted((kit / "mockups").glob("*.json")):
        try:
            data = read_json(f)
        except (ValueError, OSError):
            continue
        for item in data.get("items", []) if isinstance(data, dict) else []:
            if isinstance(item, dict) and "element" in item:
                yield f, item


def _first_word(s: str) -> str:
    s = str(s).strip().lower()
    return s.split()[0] if s else s


# ------------------------------------------------------- unrequested_states


@gate("sprite.unrequested_states")
def unrequested_states(spec, params):
    """SX-059/SX-060, K3: no state sprite (`_disabled`, `_pressed`...) unless requested.

    Scans manifest element keys, their `file` names and PNGs under the kit for
    a name ending in one of `params.state_suffixes`. The state is requested only
    if it is in `params.requested_states` or in a `states`/`requested_states`
    list of any kit brief (states shown in the demo count, per K3).
    Threshold: zero unrequested state sprites.
    """
    kit = _kit_dir(spec)
    suffixes = [s.lower() for s in params.get("state_suffixes", ["_disabled", "_pressed"])]
    requested = {_first_word(s) for s in params.get("requested_states", [])}
    for f in sorted((kit / "briefs").rglob("*.json")) if (kit / "briefs").is_dir() else []:
        try:
            data = read_json(f)
        except (ValueError, OSError):
            continue
        if isinstance(data, dict):
            for key in ("states", "requested_states"):
                if isinstance(data.get(key), list):
                    requested |= {_first_word(s) for s in data[key]}

    names: set[str] = set()
    manifest = kit / "manifest.json"
    if manifest.is_file():
        for key, el in read_json(manifest).get("elements", {}).items():
            names.add(key.rsplit("/", 1)[-1])
            if isinstance(el, dict) and el.get("file"):
                names.add(Path(el["file"]).stem)
    for png in kit.rglob("*.png"):
        names.add(png.stem)

    offenders = []
    for name in sorted(names):
        low = name.lower()
        for suf in suffixes:
            if re.search(re.escape(suf) + r"(_\d+)?$", low):
                state = suf.lstrip("_")
                if state not in requested:
                    offenders.append({"name": name, "state": state})
                break
    if offenders:
        return GateResult.failed("STATE_NOT_REQUESTED", offenders=offenders, requested=sorted(requested))
    return GateResult.passed(scanned=len(names), requested=sorted(requested))


# ---------------------------------------------------- canvas_multiple_of_4


@gate("sprite.canvas_multiple_of_4")
def canvas_multiple_of_4(spec, params):
    """SX-038, S2: canvas width and height divisible by `multiple` (4)."""
    m = int(params.get("multiple", 4))
    bad = []
    for p in as_paths(spec["path"]):
        h, w = load_rgba(p).shape[:2]
        if w % m or h % m:
            bad.append({"file": p.name, "size": [w, h], "w_mod": w % m, "h_mod": h % m})
    if bad:
        return GateResult.failed("CANVAS_NOT_MULTIPLE_OF_4", sprites=bad)
    return GateResult.passed()


# --------------------------------------------------------------- trim_margin


@gate("sprite.trim_margin")
def trim_margin(spec, params):
    """SX-038, N1: transparent margin is only padding up to a multiple of 4.

    Margin = distance from bbox(alpha > alpha_threshold) to the canvas edge;
    shadow/glow (alpha > 0) is content. Fail if left+right or top+bottom
    exceeds `max_margin_per_axis_px` (3), or any single edge exceeds
    `max_margin_per_edge_px` (3). An empty sprite fails too.
    """
    thr = int(params.get("alpha_threshold", 0))
    axis_max = int(params.get("max_margin_per_axis_px", 3))
    edge_max = int(params.get("max_margin_per_edge_px", axis_max))
    bad, empty = [], []
    for p in as_paths(spec["path"]):
        m = margins(load_rgba(p), thr)
        if m is None:
            empty.append(p.name)
            continue
        ax, ay = m["left"] + m["right"], m["top"] + m["bottom"]
        if ax > axis_max or ay > axis_max or max(m.values()) > edge_max:
            bad.append({"file": p.name, "margins": m, "axis_x": ax, "axis_y": ay})
    codes = (["UNTRIMMED_MARGIN"] if bad else []) + (["EMPTY_SPRITE"] if empty else [])
    if codes:
        return GateResult.failed(*codes, sprites=bad, empty=empty)
    return GateResult.passed()


# -------------------------------------------------------------- alpha_specks


@gate("sprite.alpha_specks")
def alpha_specks(spec, params):
    """SX-040, N2: no stray faint alpha specks.

    Connected components of alpha > alpha_threshold (8-connected). A speck is a
    component, other than the largest, with area < `min_component_area_px` (64)
    and max alpha <= `speck_max_alpha` (32). Any speck fails. Lettering/label
    roles (`exempt_roles`, matched against `declared_role`) are skipped.
    """
    role = params.get("declared_role")
    if role and role in params.get("exempt_roles", ["lettering", "label", "logo", "title_art", "text"]):
        return GateResult.passed(skipped=f"role {role} exempt (N2)")
    thr = int(params.get("alpha_threshold", 0))
    min_area = int(params.get("min_component_area_px", 64))
    max_alpha = int(params.get("speck_max_alpha", 32))
    conn = int(params.get("connectivity", 8))
    bad = []
    for p in as_paths(spec["path"]):
        rgba = load_rgba(p)
        alpha = rgba[..., 3]
        labels, n = components(alpha > thr, conn)
        if n <= 1:
            continue
        from scipy import ndimage

        idx = np.arange(1, n + 1)
        areas = ndimage.sum_labels(np.ones_like(alpha), labels, idx)
        peaks = ndimage.maximum(alpha, labels, idx)
        body = int(np.argmax(areas))
        specks = [
            {"area": int(a), "max_alpha": int(m)}
            for i, (a, m) in enumerate(zip(areas, peaks))
            if i != body and a < min_area and m <= max_alpha
        ]
        if specks:
            bad.append({"file": p.name, "components": n, "specks": len(specks),
                        "speck_area_total": sum(s["area"] for s in specks), "samples": specks[:12]})
    if bad:
        return GateResult.failed("ALPHA_SPECKS", sprites=bad)
    return GateResult.passed()


# --------------------------------------------------------- opaque_background


@gate("sprite.opaque_background")
def opaque_background(spec, params):
    """SX-038: roles that must be cut out (icon, item, thumb...) have transparency.

    Applies when `declared_role` is in `roles_require_transparency`. Fail if
    the fraction of alpha==0 pixels < `min_transparent_fraction` (0.01) or all
    four corner pixels have alpha > `corner_alpha_max` (0): a rectangle of
    screen background was cropped with the part.
    """
    role = params.get("declared_role")
    needs = params.get("roles_require_transparency", [])
    if role not in needs:
        return GateResult.passed(skipped=f"role {role!r} does not require transparency")
    min_frac = float(params.get("min_transparent_fraction", 0.01))
    corner_max = int(params.get("corner_alpha_max", 0))
    bad = []
    for p in as_paths(spec["path"]):
        a = load_rgba(p)[..., 3]
        frac = float((a == 0).mean())
        corners = [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])]
        if frac < min_frac or all(c > corner_max for c in corners):
            bad.append({"file": p.name, "transparent_fraction": round(frac, 4), "corner_alpha": corners})
    if bad:
        return GateResult.failed("OPAQUE_BACKGROUND", sprites=bad)
    return GateResult.passed()


# ----------------------------------------------------------- composite_parts

_SURFACE_ROLES = ["button_body", "toggle_track", "track", "fill", "slider_fill", "slider_track",
                  "frame", "panel", "popup", "bar_frame", "ribbon", "card_frame"]


@gate("sprite.composite_parts")
def composite_parts(spec, params):
    """SX-051: one resource, one role (track, fill, thumb, icon, text... are separate).

    Hue families: saturated pixels (S>=90, V>=80) binned by 15 degrees; touching
    bins >= 2% merge, a family counts if it holds >= `min_part_fraction` (10%)
    of visible pixels.
    - COMPOSITE_SPRITE: role is a multi-part widget (`expected_parts` longer
      than `max_roles_per_sprite`) exported as one sprite; or a surface role
      (`surface_roles`) whose pixels split into >= 2 hue families.
    - FOREIGN_PART_IN_SPRITE (pair input: sprite, sibling part): pixels in the
      sibling's dominant hue family exceed `foreign_part_max_fraction` (0.01)
      of the sprite, and that family is not the sprite's own main family.
    """
    paths = as_paths(spec["path"])
    rgba = load_rgba(paths[0])
    role = params.get("declared_role")
    max_roles = int(params.get("max_roles_per_sprite", 1))
    min_part = float(params.get("min_part_fraction", 0.10))
    clusters = hue_clusters(rgba, min_mass=min_part)
    codes, details = [], {"role": role, "hue_families": clusters}

    parts = params.get("expected_parts") or []
    surfaces = params.get("surface_roles", _SURFACE_ROLES)
    if len(parts) > max_roles:
        codes.append("COMPOSITE_SPRITE")
        details["reason"] = f"role {role!r} has {len(parts)} parts {parts} in one sprite; measured {len(clusters)} hue families"
    elif role in surfaces and len(clusters) >= 2:
        codes.append("COMPOSITE_SPRITE")
        details["reason"] = f"surface role {role!r} holds {len(clusters)} hue families"

    if len(paths) > 1:
        max_foreign = float(params.get("foreign_part_max_fraction", 0.01))
        foreign = []
        own_main = clusters[0]["bins"] if clusters else []
        for sib in paths[1:]:
            sc = hue_clusters(load_rgba(sib), min_mass=0.0)
            if not sc:
                continue
            fam = sc[0]
            if set(fam["bins"]) & set(own_main):
                continue  # sibling shares the sprite's own main colour: not separable by colour
            frac = fraction_in_bins(rgba, fam["bins"])
            if frac > max_foreign:
                foreign.append({"sibling": sib.name, "sibling_hue_deg": fam["hue_deg"], "fraction": round(frac, 4)})
        details["foreign"] = foreign
        if foreign:
            codes.append("FOREIGN_PART_IN_SPRITE")
    if codes:
        return GateResult.failed(*codes, **details)
    return GateResult.passed(**details)


# ---------------------------------------------------------- truncated_by_mask


def _edge_fill(alpha: np.ndarray, rows: int) -> dict[str, list[float]]:
    """Per edge of the alpha bbox, the filled fraction of the outermost rows/cols."""
    box = alpha_bbox(np.dstack([alpha] * 4))
    x0, y0, x1, y1 = box
    a = alpha[y0:y1, x0:x1] > 0
    h, w = a.shape
    k = min(rows, h, w)
    return {
        "top": [float(a[i].mean()) for i in range(k)],
        "bottom": [float(a[h - 1 - i].mean()) for i in range(k)],
        "left": [float(a[:, i].mean()) for i in range(k)],
        "right": [float(a[:, w - 1 - i].mean()) for i in range(k)],
    }


@gate("sprite.truncated_by_mask")
def truncated_by_mask(spec, params):
    """SX-055/SX-057: no sprite cut by a scroll mask or viewport.

    For every sprite in the set:
    - PARTIAL_NAME: stem matches `forbidden_name_regex` (`_partial`).
    - TRUNCATED_BY_MASK: the outermost `straight_cut_rows` (3) rows/cols of an
      edge are all >= `straight_cut_min_width_fraction` (0.95) filled while the
      opposite edge is not (a straight cut against a shaped edge); or, when the
      set holds other instances of the same component, the sprite's content is
      smaller than the largest instance on one axis by more than 2 px.
    """
    paths = as_paths(spec["path"])
    rx = re.compile(params.get("forbidden_name_regex", r"_partial(_|$)"))
    frac = float(params.get("straight_cut_min_width_fraction", 0.95))
    rows = int(params.get("straight_cut_rows", 3))
    same_size = bool(params.get("instances_same_component_same_size", True))
    data = []
    for p in paths:
        a = load_rgba(p)[..., 3]
        box = alpha_bbox(np.dstack([a] * 4))
        data.append((p, a, box))
    max_w = max((b[2] - b[0] for _, _, b in data if b), default=0)
    max_h = max((b[3] - b[1] for _, _, b in data if b), default=0)
    opposite = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}
    partial, truncated = [], []
    for p, a, box in data:
        if rx.search(p.stem):
            partial.append(p.name)
        if box is None:
            continue
        fill = _edge_fill(a, rows)
        cut = [e for e in fill if min(fill[e]) >= frac and min(fill[opposite[e]]) < frac]
        w, h = box[2] - box[0], box[3] - box[1]
        short = []
        if same_size and len(data) > 1:
            if max_w - w > 2:
                short.append(f"width {w} < {max_w}")
            if max_h - h > 2:
                short.append(f"height {h} < {max_h}")
        if cut or short:
            truncated.append({"file": p.name, "straight_edges": cut, "shorter_than_instances": short,
                              "edge_fill": {e: [round(v, 3) for v in fill[e]] for e in fill}})
    codes = (["TRUNCATED_BY_MASK"] if truncated else []) + (["PARTIAL_NAME"] if partial else [])
    if codes:
        return GateResult.failed(*codes, truncated=truncated, partial_names=partial)
    return GateResult.passed()


# ------------------------------------------------------ near_duplicate_masters


@gate("sprite.near_duplicate_masters")
def near_duplicate_masters(spec, params):
    """SX-023/SX-141, S3, N3: near-identical sprites share one master.

    - NEAR_DUPLICATE_NO_MASTER: two files with pHash distance <=
      `phash_max_distance` (6/64). pHash: crop bbox(alpha>=128), resize
      128x128 LANCZOS, over grey 128, grayscale, imagehash.phash 64-bit.
    - PER_SCREEN_COPY: after stripping a trailing `_<screen>` (screens from
      `params.screens`, longest first), two or more files share the same
      function name, i.e. the same function was cropped per screen.
    """
    paths = as_paths(spec["path"])
    max_d = int(params.get("phash_max_distance", 6))
    hashes = [(p, phash(load_rgba(p))) for p in paths]
    pairs = []
    for i in range(len(hashes)):
        for j in range(i + 1, len(hashes)):
            d = int(hashes[i][1] - hashes[j][1])
            if d <= max_d:
                pairs.append({"a": hashes[i][0].name, "b": hashes[j][0].name, "phash_distance": d})

    screens = sorted((s.lower() for s in params.get("screens", [])), key=len, reverse=True)
    groups: dict[str, list[tuple[str, str]]] = {}
    for p in paths:
        stem = p.stem.lower()
        base, screen = stem, ""
        for s in screens:
            if stem.endswith("_" + s) and len(stem) > len(s) + 1:
                base, screen = stem[: -(len(s) + 1)], s
                break
        groups.setdefault(base, []).append((p.name, screen))
    copies = {b: [n for n, _ in members] for b, members in groups.items()
              if len(members) >= 2 and any(s for _, s in members)}
    codes = (["NEAR_DUPLICATE_NO_MASTER"] if pairs else []) + (["PER_SCREEN_COPY"] if copies else [])
    if codes:
        return GateResult.failed(*codes, near_pairs=pairs, per_screen=copies)
    return GateResult.passed(files=len(paths))


# ---------------------------------------------------------------- baked_text


@gate("sprite.baked_text")
def baked_text(spec, params):
    """SX-052, N10: no text baked into UI sprites; plain text is never a sprite.

    OCR (rapidocr_onnxruntime) on the sprite over grey, then black; a hit is a
    detection with confidence >= `min_ocr_confidence` (0.6) holding a letter or
    digit. Roles in `allowed_roles` (lettering, logo, title art) may hold text
    but must carry an English `label` (else LETTERING_WITHOUT_LABEL).
    - BAKED_TEXT: any hit on another role.
    - TEXT_EXPORTED_AS_SPRITE: role in `text_roles`, or text boxes cover >=
      `text_coverage_max` (0.8) of the visible pixels.
    """
    role = params.get("declared_role")
    allowed = params.get("allowed_roles", ["art", "lettering", "logo", "title_art"])
    text_roles = params.get("text_roles", ["label", "text", "caption", "description"])
    min_conf = float(params.get("min_ocr_confidence", 0.6))
    cover_max = float(params.get("text_coverage_max", 0.8))
    codes, report = [], []
    for p in as_paths(spec["path"]):
        rgba = load_rgba(p)
        hits = ocr_text(rgba, min_conf=min_conf)
        if not hits:
            continue
        if role in allowed:
            if not params.get("label"):
                codes.append("LETTERING_WITHOUT_LABEL")
            report.append({"file": p.name, "text": [h["text"] for h in hits], "allowed": True})
            continue
        vis = rgba[..., 3] >= 128
        boxed = np.zeros_like(vis)
        for h in hits:
            x0, y0, x1, y1 = h["box"]
            boxed[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = True
        coverage = float((vis & boxed).sum()) / max(int(vis.sum()), 1)
        codes.append("BAKED_TEXT")
        if role in text_roles or coverage >= cover_max:
            codes.append("TEXT_EXPORTED_AS_SPRITE")
        report.append({"file": p.name, "hits": hits, "text_coverage": round(coverage, 3)})
    codes = list(dict.fromkeys(codes))
    if codes:
        return GateResult.failed(*codes, role=role, sprites=report)
    return GateResult.passed(role=role, sprites=report)


# ---------------------------------------------------------- nineslice_approved


@gate("sprite.nineslice_approved")
def nineslice_approved(spec, params):
    """SX-067/SX-068/SX-143, S1: only approved 9-slice borders may be used.

    For every manifest element with `nine_slice`: status == `required_status`
    ("approved"); with `require_canvas_sha256_match`, `nine_slice.canvas_sha256`
    must equal the sha256 of the element file on disk (the approval is stale
    once the canvas changes); with `require_preview_min_max`, min and max
    previews must exist (paths in `nine_slice.preview` or
    `preview/nineslice/<name>*min*.png` / `*max*.png`). Layout items with
    mode "nine" must point at an element whose 9-slice passes.
    """
    kit = _kit_dir(spec)
    need = params.get("required_status", "approved")
    need_sha = bool(params.get("require_canvas_sha256_match", True))
    need_prev = bool(params.get("require_preview_min_max", True))
    elements = read_json(kit / "manifest.json").get("elements", {})
    problems: dict[str, list[str]] = {}

    def add(key, msg):
        problems.setdefault(key, []).append(msg)

    for key, el in elements.items():
        ns = el.get("nine_slice") if isinstance(el, dict) else None
        if not ns:
            continue
        if ns.get("status") != need:
            add(key, f"status {ns.get('status')!r}")
        if need_sha:
            f = kit / el.get("file", "")
            if not el.get("file") or not f.is_file():
                add(key, "canvas file missing")
            elif not ns.get("canvas_sha256"):
                add(key, "no canvas_sha256")
            elif ns["canvas_sha256"] != sha256_file(f):
                add(key, "canvas_sha256 stale")
        if need_prev:
            leaf = key.rsplit("/", 1)[-1]
            prev = ns.get("preview") if isinstance(ns.get("preview"), dict) else {}
            found = {}
            for kind in ("min", "max"):
                if prev.get(kind) and (kit / prev[kind]).is_file():
                    found[kind] = True
                else:
                    d = kit / "preview" / "nineslice"
                    found[kind] = d.is_dir() and any(d.glob(f"{leaf}*{kind}*.png"))
            for kind, ok in found.items():
                if not ok:
                    add(key, f"no {kind} preview")

    used = []
    for f, item in _layout_items(kit):
        if item.get("mode") != "nine":
            continue
        el = elements.get(item["element"])
        if not el or not el.get("nine_slice"):
            used.append({"layout": f.name, "element": item["element"], "issue": "no nine_slice data"})
        elif item["element"] in problems:
            used.append({"layout": f.name, "element": item["element"], "issue": "not approved"})

    codes = []
    if problems:
        codes.append("NINESLICE_NOT_APPROVED")
    if used:
        codes.append("NINESLICE_USED_UNAPPROVED")
    if codes:
        return GateResult.failed(*codes, elements=problems, used_in_layouts=used)
    return GateResult.passed(checked=sum(1 for e in elements.values() if isinstance(e, dict) and e.get("nine_slice")))


# --------------------------------------------------------------- optimal_size


def _max_placement(spec, params):
    """`params.max_placement` [w, h], or the largest w/h of `params.element`
    across kit layouts (`context.kit`)."""
    if params.get("max_placement"):
        w, h = params["max_placement"]
        return int(w), int(h), "params"
    kit = (spec.get("context") or {}).get("kit")
    element = params.get("element")
    if kit and element:
        ws = [(int(i.get("w", 0)), int(i.get("h", 0))) for _, i in _layout_items(Path(kit)) if i["element"] == element]
        if ws:
            return max(w for w, _ in ws), max(h for _, h in ws), "layouts"
    return None


def _nearest_upscale_factor(rgba: np.ndarray) -> int:
    """Largest k in 4..2 such that the sprite is an exact k x k block upscale."""
    h, w = rgba.shape[:2]
    for k in (4, 3, 2):
        if h % k or w % k:
            continue
        small = rgba[::k, ::k]
        if min(small.shape[:2]) < 8 or len(np.unique(small.reshape(-1, 4), axis=0)) < 16:
            continue  # flat or tiny art is trivially "blocky"
        if np.array_equal(np.repeat(np.repeat(small, k, 0), k, 1), rgba):
            return k
    return 1


@gate("sprite.optimal_size")
def optimal_size(spec, params):
    """SX-039, S2, N4: sprite size matches its largest placement.

    Non-stretchable axes (all axes minus `stretchable_axes`):
    - OVERSIZED: sprite / max placement > `oversize_max_ratio` (1.5) — blocking.
    - UPSCALED_IN_PLACEMENT: placement > sprite x `upscale_max_ratio` (1.0).
    Stretchable axes: NOT_COMPACT_STRETCH if a run of identical rows/cols
    (max neighbour diff <= 8) exceeds `max_uniform_stretch_run_px` (16): the
    9-slice centre should be minimal, not baked at display width.
    UPSCALED: with a source image (pair input), sprite content bbox / source
    content bbox > `upscale_max_ratio` (2 px tolerance per axis); without one,
    the sprite is an exact nearest-neighbour 2-4x block upscale.
    """
    paths = as_paths(spec["path"])
    rgba = load_rgba(paths[0])
    h, w = rgba.shape[:2]
    up_max = float(params.get("upscale_max_ratio", 1.0))
    over_max = float(params.get("oversize_max_ratio", 1.5))
    stretch = str(params.get("stretchable_axes", "") or "").lower()
    codes, details = [], {"size": [w, h]}

    place = _max_placement(spec, params)
    if place:
        pw, ph, src = place
        details["max_placement"] = [pw, ph]
        details["placement_source"] = src
        ratios = {}
        if "x" not in stretch and pw:
            ratios["x"] = w / pw
        if "y" not in stretch and ph:
            ratios["y"] = h / ph
        details["sprite_over_placement"] = {k: round(v, 3) for k, v in ratios.items()}
        if ratios:
            if max(ratios.values()) > over_max:
                codes.append("OVERSIZED")
            if max(ratios.values()) * up_max < 1.0:
                codes.append("UPSCALED_IN_PLACEMENT")

    run_max = int(params.get("max_uniform_stretch_run_px", 16))
    a = rgba.astype(np.int16)
    for axis in ("x", "y"):
        if axis not in stretch:
            continue
        diff = np.abs(np.diff(a, axis=1 if axis == "x" else 0)).max(axis=(0, 2) if axis == "x" else (1, 2))
        run = longest_run(diff <= 8)
        details[f"uniform_run_{axis}"] = int(run)
        if run > run_max:
            codes.append("NOT_COMPACT_STRETCH")

    if len(paths) > 1:
        src = load_rgba(paths[1])
        b1, b2 = alpha_bbox(rgba), alpha_bbox(src)
        if b1 and b2:
            sw, sh = b1[2] - b1[0], b1[3] - b1[1]
            ow, oh = b2[2] - b2[0], b2[3] - b2[1]
            rx, ry = sw / ow, sh / oh
            details["scale_vs_source"] = [round(rx, 3), round(ry, 3)]
            if sw > ow * up_max + 2 and sh > oh * up_max + 2:
                codes.append("UPSCALED")
    else:
        k = _nearest_upscale_factor(rgba)
        if k > 1:
            details["nearest_block_factor"] = k
            codes.append("UPSCALED")

    if codes:
        return GateResult.failed(*dict.fromkeys(codes), **details)
    return GateResult.passed(**details)
