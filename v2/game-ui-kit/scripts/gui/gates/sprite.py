"""Sprite gates: one rule per gate, measured on the PNG files themselves.

Inputs follow tests/regression/README.md: `spec['path']` is a Path or a list
of Paths; extra `{path, sha256}` keys and `context` arrive resolved. Facts a
pixel cannot tell (role, placement, requested states, screen names) come from
`params` or from kit data (manifest, mockup layouts, briefs), never from file
names of a particular sample. Self-declared flags are never trusted.

Role: `params.declared_role`, else inferred from the kit the PNG belongs to
(`context.kit` or the nearest ancestor with manifest.json; manifest key
category or the `elements/<category>/` folder). When a fact that decides the
verdict is still unknown, the gate fails with a `*_UNVERIFIED` code instead of
passing (fail-closed).
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._params import typed
from ._sprite_util import (
    N_HUE_BINS,
    alpha_bbox,
    as_paths,
    components,
    element_for,
    find_kit,
    fraction_in_bins,
    hue_clusters,
    infer_role,
    load_rgba,
    manifest_elements,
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
@typed(forbidden_states="str_list", state_suffixes="str_list", skip_dirs="str_list", requested_states="str_list")
def unrequested_states(spec, params):
    """SX-059/SX-060, K3: no state sprite in `forbidden_states` unless requested.

    `forbidden_states` defaults to ["disabled", "pressed"]. K3 only forbids
    `disabled`; `pressed` stays in the default until the user decides
    (legacy `state_suffixes`, e.g. "_disabled", is read as the same list).
    Scans manifest element keys, their `file` names and PNGs under the kit
    (skipping `skip_dirs`, default inputs/ and captures/: source material, not
    output) for a name ending in `_<state>` (optionally `_<n>`). The state is
    requested if it is in `params.requested_states` or in a
    `states`/`requested_states` list of any kit brief (states shown in the
    demo count, per K3). Threshold: zero unrequested state sprites.
    """
    kit = _kit_dir(spec)
    if params.get("forbidden_states") is not None:
        states = [str(s).lower().lstrip("_") for s in params["forbidden_states"]]
    elif params.get("state_suffixes") is not None:
        states = [str(s).lower().lstrip("_") for s in params["state_suffixes"]]
    else:
        states = ["disabled", "pressed"]
    skip = {d.lower() for d in params.get("skip_dirs", ["inputs", "captures"])}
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
    for key, el in manifest_elements(kit).items():
        names.add(key.rsplit("/", 1)[-1])
        if isinstance(el, dict) and el.get("file"):
            names.add(Path(el["file"]).stem)
    for png in kit.rglob("*.png"):
        rel = png.relative_to(kit).parts[:-1]
        if any(part.lower() in skip for part in rel):
            continue
        names.add(png.stem)

    offenders = []
    for name in sorted(names):
        low = name.lower()
        for state in states:
            if re.search("_" + re.escape(state) + r"(_\d+)?$", low):
                if state not in requested:
                    offenders.append({"name": name, "state": state})
                break
    if offenders:
        return GateResult.failed("STATE_NOT_REQUESTED", offenders=offenders, requested=sorted(requested),
                                 forbidden_states=states)
    return GateResult.passed(scanned=len(names), requested=sorted(requested), forbidden_states=states)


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


_TEXT_LIKE_ROLES = ["lettering", "label", "logo", "title_art", "text", "caption"]


@gate("sprite.alpha_specks")
@typed(exempt_roles="str_list", declared_role="str")
def alpha_specks(spec, params):
    """SX-040, N2: no stray faint alpha specks.

    Connected components of alpha > alpha_threshold (8-connected). A speck is a
    component, other than the largest, with area < `min_component_area_px` (64)
    and max alpha <= `speck_max_alpha` (32). Any speck fails. Lettering/label
    roles (`exempt_roles`) are skipped (N2); the role comes from
    `declared_role` or the kit (labels/, titles/, lettering/ are text roles).
    An unknown role is not exempt.
    """
    exempt = params.get("exempt_roles", _TEXT_LIKE_ROLES)
    thr = int(params.get("alpha_threshold", 0))
    min_area = int(params.get("min_component_area_px", 64))
    max_alpha = int(params.get("speck_max_alpha", 32))
    conn = int(params.get("connectivity", 8))
    bad, skipped = [], []
    for p in as_paths(spec["path"]):
        role, src = infer_role(p, params, find_kit(spec, p))
        if role and role in exempt:
            skipped.append({"file": p.name, "role": role, "role_source": src})
            continue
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
            bad.append({"file": p.name, "role": role, "components": n, "specks": len(specks),
                        "speck_area_total": sum(s["area"] for s in specks), "samples": specks[:12]})
    if bad:
        return GateResult.failed("ALPHA_SPECKS", sprites=bad, exempt=skipped)
    return GateResult.passed(exempt=skipped)


# --------------------------------------------------------- opaque_background


_NEEDS_TRANSPARENCY = ["icon", "currency_icon", "symbol", "slider_thumb", "item"]


@gate("sprite.opaque_background")
@typed(roles_require_transparency="str_list", declared_role="str")
def opaque_background(spec, params):
    """SX-038: roles that must be cut out (icon, item, thumb...) have transparency.

    Opaque = fraction of alpha==0 pixels < `min_transparent_fraction` (0.01)
    or all four corner pixels have alpha > `corner_alpha_max` (0): a rectangle
    of screen background was cropped with the part.
    - OPAQUE_BACKGROUND: opaque and the role is in `roles_require_transparency`.
    - OPAQUE_BACKGROUND_UNVERIFIED: opaque and the role is unknown (neither
      declared nor found in the kit); a transparent sprite passes either way.
    """
    needs = params.get("roles_require_transparency", _NEEDS_TRANSPARENCY)
    min_frac = float(params.get("min_transparent_fraction", 0.01))
    corner_max = int(params.get("corner_alpha_max", 0))
    bad, unknown, info = [], [], []
    for p in as_paths(spec["path"]):
        role, src = infer_role(p, params, find_kit(spec, p))
        a = load_rgba(p)[..., 3]
        frac = float((a == 0).mean())
        corners = [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])]
        row = {"file": p.name, "role": role, "role_source": src,
               "transparent_fraction": round(frac, 4), "corner_alpha": corners}
        info.append(row)
        if not (frac < min_frac or all(c > corner_max for c in corners)):
            continue
        if role is None:
            unknown.append(row)
        elif role in needs:
            bad.append(row)
    codes = (["OPAQUE_BACKGROUND"] if bad else []) + (["OPAQUE_BACKGROUND_UNVERIFIED"] if unknown else [])
    if codes:
        return GateResult.failed(*codes, sprites=bad, role_unknown=unknown)
    return GateResult.passed(sprites=info)


# ----------------------------------------------------------- composite_parts

# Roles whose single drawing may hold several colours and separate strokes
# (a multicolour icon, a speaker with sound waves, letters of a word). For
# them hue families and blobs are not parts; baked text still is.
_FREE_FORM_ROLES = ["icon", "item", "symbol", "currency_icon", "art", "illustration", "portrait",
                    "avatar", "logo", "lettering", "title_art", "label", "text", "caption",
                    "background", "badge", "decor", "material"]


def _large_components(rgba: np.ndarray, min_fraction: float) -> list[float]:
    from scipy import ndimage

    vis = rgba[..., 3] >= 128
    n_vis = int(vis.sum())
    labels, n = components(vis, 8)
    if n_vis == 0 or n == 0:
        return []
    areas = ndimage.sum_labels(np.ones(vis.shape), labels, np.arange(1, n + 1)) / n_vis
    return sorted((round(float(a), 3) for a in areas if a >= min_fraction), reverse=True)


@gate("sprite.composite_parts")
@typed(free_form_roles="str_list", text_roles="str_list", expected_parts="list", single_char_skip_roles="str_list", declared_role="str",
       reference_hue_bins="list")
def composite_parts(spec, params):
    """SX-051: one resource, one role (track, fill, thumb, icon, text... are separate).

    The verdict comes from pixels; `expected_parts` is only a hint of what to
    look for and is reported next to what was measured. Separate parts:
    - hue families: saturated pixels (S>=90, V>=80) in 15-degree bins; touching
      bins >= 2% merge; a family counts if it holds >= `min_part_fraction`
      (10%) of visible pixels;
    - large blobs: 8-connected components of alpha>=128, each >= 10%;
    - text: OCR text (same rules and options as baked_text: read on both grey
      and black, repeated-character runs need 0.95, no single characters on
      background/decor/pattern; the OCR result is shared through the
      per-process cache) on a role outside `text_roles`, covering < `text_coverage_max`
      (0.8) of the sprite, so text plus a body.
    For roles in `free_form_roles` (icons, art, lettering...) colours and blobs
    belong to one drawing and only text counts. Every role is measured.
    `reference_hue_bins` (user 07/12, AS94 Shop bar_category: a yellow end dissolving into a
    purple bar): the hue families the approved screen shows for this very component, with the
    components drawn above it cleared (export/sprites.own_hues). A family of the sprite whose bins
    are, or touch, those of a reference family is the component's own colour, not a separate
    part: "2 hue families" counts only when at least one family is not on the demo. Not given:
    every family counts, as before. A part above in the SAME colour as the component is then not
    seen by colour; the sprite review shows it to the user.
    - COMPOSITE_SPRITE: >= 2 separate parts measured on a known role.
    - COMPOSITE_UNVERIFIED: >= 2 parts measured but the role is unknown (not
      declared, not in the kit), so colour/blobs may be one drawing.
    - FOREIGN_PART_IN_SPRITE (pair input: sprite, sibling part): pixels in the
      sibling's dominant hue family exceed `foreign_part_max_fraction` (0.01)
      of the sprite, and that family is not the sprite's own main family.
    """
    paths = as_paths(spec["path"])
    rgba = load_rgba(paths[0])
    role, role_src = infer_role(paths[0], params, find_kit(spec, paths[0]))
    min_part = float(params.get("min_part_fraction", 0.10))
    free_form = params.get("free_form_roles", _FREE_FORM_ROLES)
    text_roles = params.get("text_roles", ["label", "text", "caption", "lettering", "title_art", "logo"])
    cover_max = float(params.get("text_coverage_max", 0.8))
    use_ocr = bool(params.get("ocr", True))
    clusters = hue_clusters(rgba, min_mass=min_part)
    blobs = _large_components(rgba, min_part)
    shape_parts = role not in free_form  # None (unknown) is measured strictly
    evidence = []
    ref = params.get("reference_hue_bins")
    own = []
    if isinstance(ref, list):
        near = {(int(b) + d) % N_HUE_BINS for fam in ref for b in fam for d in (-1, 0, 1)}
        own = [c for c in clusters if set(c["bins"]) & near]
    if shape_parts and len(clusters) >= 2 and len(own) < len(clusters):
        evidence.append(f"{len(clusters)} hue families" + (f" ({len(clusters) - len(own)} not on the demo)" if own else ""))
    if shape_parts and len(blobs) >= 2:
        evidence.append(f"{len(blobs)} large blobs")
    text = []
    if use_ocr and not evidence and role not in text_roles:
        vis = rgba[..., 3] >= 128
        hits = ocr_text(rgba, **_ocr_kwargs(params, role))
        if hits:
            boxed = np.zeros_like(vis)
            for h in hits:
                x0, y0, x1, y1 = h["box"]
                boxed[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = True
            coverage = float((vis & boxed).sum()) / max(int(vis.sum()), 1)
            text = [h["text"] for h in hits]
            if coverage < cover_max:
                evidence.append(f"text {text} on a {role or 'unknown'} body (coverage {coverage:.2f})")
    details = {"role": role, "role_source": role_src, "hue_families": clusters, "large_blobs": blobs,
               **({"reference_hue_bins": ref, "own_hue_families": len(own)} if isinstance(ref, list) else {}),
               "text": text, "evidence": evidence, "expected_parts_hint": params.get("expected_parts") or []}
    codes = []
    if evidence:
        codes.append("COMPOSITE_SPRITE" if role is not None else "COMPOSITE_UNVERIFIED")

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


_EDGE_LINE = {"top": (slice(0, 1), slice(None)), "bottom": (slice(-1, None), slice(None)),
              "left": (slice(None), slice(0, 1)), "right": (slice(None), slice(-1, None))}


def _edge_outlined(rgba: np.ndarray, edge: str, band: int, tol: float) -> float:
    """Fraction of the edge's outermost line whose colour matches the sprite's
    own outline (median colour of silhouette border pixels off that edge).

    A designed flat side (the back of a speaker icon) carries the same stroke
    as the rest of the silhouette; a mask cut slices through interior colours.
    """
    from scipy import ndimage

    box = alpha_bbox(rgba)
    x0, y0, x1, y1 = box
    c = rgba[y0:y1, x0:x1].astype(float)
    vis = c[..., 3] >= 128
    border = vis & ~ndimage.binary_erosion(vis, border_value=0)
    off = np.ones_like(vis)
    k = band
    off[{"top": (slice(0, k), slice(None)), "bottom": (slice(-k, None), slice(None)),
         "left": (slice(None), slice(0, k)), "right": (slice(None), slice(-k, None))}[edge]] = False
    ref = border & off
    line = np.zeros_like(vis)
    line[_EDGE_LINE[edge]] = True
    line &= vis
    if not ref.any() or not line.any():
        return 0.0
    outline = np.median(c[ref][:, :3], axis=0)
    d = np.linalg.norm(c[line][:, :3] - outline, axis=1)
    return float((d <= tol).mean())


_INSTANCE_KEYS = ("component", "instance_of", "master", "derived_from")


def _component_key(p: Path, params: dict, kit: Path | None, strip: re.Pattern) -> str | None:
    """Which component a sprite is an instance of: `params.instance_groups`
    (list of lists of file names/stems), else a manifest field
    (component/instance_of/master/derived_from), else the stem without a
    trailing `_partial` or state suffix (`instance_suffix_regex`). A numeric
    suffix is NOT stripped: sliced layers (leaf_001, leaf_002) are different
    things; numbered instances need instance_groups or the manifest."""
    for i, group in enumerate(params.get("instance_groups") or []):
        if p.name in group or p.stem in group:
            return f"group{i}"
    _, el = element_for(p, kit)
    for k in _INSTANCE_KEYS:
        if el.get(k):
            return f"manifest:{el[k]}"
    base = p.stem.lower()
    while True:
        new = strip.sub("", base)
        if new == base or not new:
            break
        base = new
    return f"name:{base}"


@gate("sprite.truncated_by_mask")
@typed(instance_groups="list_of_lists", forbidden_name_regex="str", instance_suffix_regex="str")
def truncated_by_mask(spec, params):
    """SX-055/SX-057: no sprite cut by a scroll mask or viewport.

    For every sprite in the set:
    - PARTIAL_NAME: stem matches `forbidden_name_regex` (`_partial`).
    - TRUNCATED_BY_MASK, straight cut: the outermost `straight_cut_rows` (3)
      rows/cols of an edge are all >= `straight_cut_min_width_fraction` (0.95)
      filled while the opposite edge is not, and fewer than
      `outlined_edge_min_fraction` (0.8) of the edge line matches the
      sprite's outline colour (within `outline_color_tolerance`, 48 RGB): a
      flat side drawn with the outline is design, not a cut. The 0.8 / 48
      values are not user-approved thresholds.
    - TRUNCATED_BY_MASK, short instance: among sprites of the SAME component
      (see `_component_key`), content smaller than the largest instance on one
      axis by more than 2 px. Different components are never compared.
    """
    paths = as_paths(spec["path"])
    rx = re.compile(params.get("forbidden_name_regex", r"_partial(_|$)"))
    strip = re.compile(params.get("instance_suffix_regex", r"(_partial|_disabled|_pressed|_normal|_hover|_selected)$"))
    frac = float(params.get("straight_cut_min_width_fraction", 0.95))
    rows = int(params.get("straight_cut_rows", 3))
    outl_min = float(params.get("outlined_edge_min_fraction", 0.8))
    tol = float(params.get("outline_color_tolerance", 48))
    same_size = bool(params.get("instances_same_component_same_size", True))
    data = []
    for p in paths:
        rgba = load_rgba(p)
        box = alpha_bbox(rgba)
        key = _component_key(p, params, find_kit(spec, p), strip)
        data.append((p, rgba, box, key))
    groups: dict[str, list] = {}
    for p, _, box, key in data:
        if box:
            groups.setdefault(key, []).append(box)
    opposite = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}
    partial, truncated = [], []
    for p, rgba, box, key in data:
        if rx.search(p.stem):
            partial.append(p.name)
        if box is None:
            continue
        a = rgba[..., 3]
        fill = _edge_fill(a, rows)
        flat = [e for e in fill if min(fill[e]) >= frac and min(fill[opposite[e]]) < frac]
        outlined = {e: round(_edge_outlined(rgba, e, rows, tol), 3) for e in flat}
        cut = [e for e in flat if outlined[e] < outl_min]
        w, h = box[2] - box[0], box[3] - box[1]
        short = []
        peers = groups.get(key, [])
        if same_size and len(peers) > 1:
            max_w = max(b[2] - b[0] for b in peers)
            max_h = max(b[3] - b[1] for b in peers)
            if max_w - w > 2:
                short.append(f"width {w} < {max_w}")
            if max_h - h > 2:
                short.append(f"height {h} < {max_h}")
        if cut or short:
            truncated.append({"file": p.name, "component": key, "straight_edges": cut,
                              "flat_edges_outlined": outlined, "shorter_than_instances": short,
                              "edge_fill": {e: [round(v, 3) for v in fill[e]] for e in fill}})
    codes = (["TRUNCATED_BY_MASK"] if truncated else []) + (["PARTIAL_NAME"] if partial else [])
    details = {"components": {k: len(v) for k, v in groups.items()}}
    if codes:
        return GateResult.failed(*codes, truncated=truncated, partial_names=partial, **details)
    return GateResult.passed(**details)


# ------------------------------------------------------ near_duplicate_masters


@gate("sprite.near_duplicate_masters")
@typed(screens="str_list")
def near_duplicate_masters(spec, params):
    """SX-023/SX-141, S3, N3: near-identical sprites share one master.

    - NEAR_DUPLICATE_NO_MASTER: two files are the same drawing. pHash distance <=
      `phash_max_distance` (6/64, S3) is necessary; pHash: crop bbox(alpha>=128), resize
      128x128 LANCZOS, over grey 128, grayscale, imagehash.phash 64-bit. Review B6 added:
      the two bboxes have the same aspect (within `aspect_tolerance`), and the mean
      CIEDE2000 over the pixels opaque in both (64x64) is <= `max_mean_delta_e`.
      A flat shape (detail <= `flat_detail_max`: no drawing inside, see
      _sprite_util.dup_features) has a pHash of its silhouette only: two flat shapes are
      compared by silhouette IoU >= `flat_iou_min` instead; a flat shape and a drawn one
      are never the same drawing.
    - Same drawing, other colours (mean ΔE00 above the limit): not blocked, listed in
      details.recolor_candidates for the user to look at.
    - PER_SCREEN_COPY: after stripping a trailing `_<screen>` (screens from
      `params.screens`, else the kit's mockup names `<screen>__*.json`,
      longest first), two or more files share the same function name, i.e.
      the same function was cropped per screen.
    - PER_SCREEN_UNVERIFIED: no screen list from params or kit, so the name
      rule could not run.
    """
    from ._sprite_util import dup_features, mask_iou, mean_delta_e

    paths = as_paths(spec["path"])
    max_d = int(params.get("phash_max_distance", 6))
    aspect_tol = float(params.get("aspect_tolerance", 0.05))
    max_de = float(params.get("max_mean_delta_e", 10.0))
    flat_max = float(params.get("flat_detail_max", 0.03))
    flat_iou = float(params.get("flat_iou_min", 0.98))
    feats = [(p, dup_features(load_rgba(p))) for p in paths]
    pairs, recolor = [], []
    for i in range(len(feats)):
        for j in range(i + 1, len(feats)):
            (pa, fa), (pb, fb) = feats[i], feats[j]
            d = int(fa["phash"] - fb["phash"])
            if abs(fa["aspect"] / fb["aspect"] - 1) > aspect_tol:
                continue
            flat = (fa["detail"] <= flat_max, fb["detail"] <= flat_max)
            if any(flat):
                if not all(flat) or mask_iou(fa, fb) < flat_iou:
                    continue
                how = "silhouette"
            elif d <= max_d:
                how = "phash"
            else:
                continue
            de = mean_delta_e(fa, fb)
            row = {"a": pa.name, "b": pb.name, "phash_distance": d, "by": how,
                   "mean_delta_e": None if de is None else round(de, 1)}
            (pairs if de is not None and de <= max_de else recolor).append(row)

    screens = [s.lower() for s in params.get("screens", [])]
    if not screens:
        kit = find_kit(spec, paths[0] if paths else None)
        if kit is not None and (kit / "mockups").is_dir():
            screens = sorted({f.stem.split("__")[0].lower() for f in (kit / "mockups").glob("*.json")})
    screens_known = bool(screens)
    screens = sorted(screens, key=len, reverse=True)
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
    if not screens_known:
        codes.append("PER_SCREEN_UNVERIFIED")
    if codes:
        return GateResult.failed(*codes, near_pairs=pairs, per_screen=copies, recolor_candidates=recolor)
    return GateResult.passed(files=len(paths), recolor_candidates=recolor)


# ---------------------------------------------------------------- baked_text


# Roles drawn as texture or scenery: a lone digit there is a shape of the
# pattern (a curled worm read as '9'), not a number.
_NO_SINGLE_CHAR_ROLES = ["background", "decor", "pattern"]
_LABEL_KEYS = ("label", "text", "copy")


def _sprite_label(p: Path, params: dict, kit: Path | None, n_sprites: int) -> tuple[str | None, str]:
    """(label, source) for one sprite: the manifest element's `label`, `text`
    or `copy`; else `params.labels[<file name or stem>]`; else `params.label`
    only when the input is a single sprite (one label cannot name a set)."""
    _, el = element_for(p, kit)
    for k in _LABEL_KEYS:
        v = el.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip(), f"manifest.{k}"
    labels = params.get("labels")
    if isinstance(labels, dict):
        v = labels.get(p.name) or labels.get(p.stem)
        if isinstance(v, str) and v.strip():
            return v.strip(), "params.labels"
    v = params.get("label")
    if n_sprites == 1 and isinstance(v, str) and v.strip():
        return v.strip(), "params.label"
    return None, "none"


def _ocr_kwargs(params: dict, role: str | None) -> dict:
    """ocr_text options shared by baked_text and composite_parts (same
    options, so the per-process OCR cache serves both gates)."""
    skip = params.get("single_char_skip_roles", _NO_SINGLE_CHAR_ROLES)
    return {
        "min_conf": float(params.get("min_ocr_confidence", 0.6)),
        "single_char_min_conf": float(params.get("single_char_min_conf", 0.85)),
        "single_char_classes": str(params.get("single_char_classes", "digit")),
        "repeat_char_min_conf": float(params.get("repeat_char_min_conf", 0.95)),
        "shape_char_min_conf": float(params.get("shape_char_min_conf", 0.9)),
        "confirm_min_conf": float(params.get("confirm_min_ocr_confidence", 0.5)),
        "require_all_backgrounds": True,
        "allow_single_char": role not in skip,
    }


@gate("sprite.baked_text")
@typed(allowed_roles="str_list", text_roles="str_list", single_char_skip_roles="str_list", labels="dict", label="str", declared_role="str")
def baked_text(spec, params):
    """SX-052, N10: no text baked into UI sprites; plain text is never a sprite.

    OCR (rapidocr_onnxruntime) on the sprite over grey and black. A hit
    (`_sprite_util.ocr_text`) must be read on BOTH backgrounds at the same
    place: >= 2 letters/digits with confidence >= `min_ocr_confidence` (0.6)
    on one background, confirmed on the other by >= 2 letters/digits with
    confidence >= `confirm_min_ocr_confidence` (0.5); a run of one repeated
    character ('111', '77') only with confidence >= `repeat_char_min_conf`
    (0.95); a string of circle/bar glyphs only (0 O o 1 I l: bubbles and
    stripes read as '00011') only with confidence >= `shape_char_min_conf`
    (0.9); or one digit with confidence >= `single_char_min_conf` (0.85).
    Roles in `single_char_skip_roles` (background, decor, pattern) take no
    single-character hits. Not user-approved ("chưa được người dùng chốt"):
    the both-backgrounds rule for multi-character hits, 0.5, 0.95, and the
    single-character skip roles.
    Role from `declared_role` or the kit; an unknown role is held to the
    strictest rule.
    Roles in `allowed_roles` (lettering, logo, title art) may hold text but
    each sprite must carry an English label (else LETTERING_WITHOUT_LABEL):
    its manifest element's `label`/`text`/`copy`, else
    `params.labels[<file>]`, else `params.label` for a single-sprite input.
    - BAKED_TEXT: any hit on another role.
    - TEXT_EXPORTED_AS_SPRITE: role in `text_roles`, or text boxes cover >=
      `text_coverage_max` (0.8) of the visible pixels.
    """
    allowed = params.get("allowed_roles", ["art", "lettering", "logo", "title_art"])
    text_roles = params.get("text_roles", ["label", "text", "caption", "description"])
    cover_max = float(params.get("text_coverage_max", 0.8))
    codes, report = [], []
    roles = {}
    paths = as_paths(spec["path"])
    for p in paths:
        kit = find_kit(spec, p)
        role, src = infer_role(p, params, kit)
        roles[p.name] = {"role": role, "source": src}
        rgba = load_rgba(p)
        hits = ocr_text(rgba, **_ocr_kwargs(params, role))
        if not hits:
            continue
        if role in allowed:
            label, label_src = _sprite_label(p, params, kit, len(paths))
            if not label:
                codes.append("LETTERING_WITHOUT_LABEL")
            report.append({"file": p.name, "text": [h["text"] for h in hits], "allowed": True,
                           "label": label, "label_source": label_src})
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
        report.append({"file": p.name, "role": role, "hits": hits, "text_coverage": round(coverage, 3)})
    codes = list(dict.fromkeys(codes))
    if codes:
        return GateResult.failed(*codes, roles=roles, sprites=report)
    return GateResult.passed(roles=roles, sprites=report)


# ---------------------------------------------------------- nineslice_approved


@gate("sprite.nineslice_approved")
@typed(layouts="str_list")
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
    only = params.get("layouts")
    for f, item in _layout_items(kit):
        if item.get("mode") != "nine" or (only is not None and f.stem not in only):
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


def _placement_from_kit(spec, params, png: Path):
    """(w, h, element, kit, layouts) of the largest placement of this sprite's
    element across kit mockup layouts, or None. Element: `params.element`,
    else the manifest entry whose file is the PNG."""
    kit = find_kit(spec, png)
    if kit is None:
        return None
    element = params.get("element") or element_for(png, kit)[0]
    if not element:
        return None
    # Elements derived from this one (manifest `derived_from`) are drawn from
    # the same pixels, so their placements count too.
    family = {element} | {k for k, el in manifest_elements(kit).items()
                          if isinstance(el, dict) and el.get("derived_from") == element}
    items = [i for _, i in _layout_items(kit) if i["element"] in family]
    sizes = [(int(i.get("w", 0)), int(i.get("h", 0))) for i in items]
    if not sizes:
        return None
    return max(w for w, _ in sizes), max(h for _, h in sizes), element, kit, items


def _stretch_from_kit(element: str, kit: Path, items: list[dict]) -> str:
    """Axes a 9-slice placement stretches: layouts use mode 'nine' and the
    manifest nine_slice has left/right (x) or top/bottom (y) borders."""
    if not any(i.get("mode") == "nine" for i in items):
        return ""
    ns = (manifest_elements(kit).get(element) or {}).get("nine_slice") or {}
    axes = ""
    if ns.get("left") or ns.get("right"):
        axes += "x"
    if ns.get("top") or ns.get("bottom"):
        axes += "y"
    return axes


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
@typed(stretchable_axes="axes", max_placement="number_pair", element="str")
def optimal_size(spec, params):
    """SX-039, S2, N4: sprite size matches its largest placement.

    Largest placement: `params.max_placement` [w, h], else the largest w/h of
    the sprite's element (and elements `derived_from` it) across the kit's
    mockup layouts (element from `params.element` or the manifest). Without one the size cannot be judged:
    PLACEMENT_UNVERIFIED. Stretchable axes: `params.stretchable_axes`, else
    from the kit (9-slice placements), else none.
    Non-stretchable axes:
    - OVERSIZED: sprite / max placement > `oversize_max_ratio` (1.5) on any
      axis — blocking; not when the extra is only the pad to a multiple of 4
      (fewer than `placement_pad_px` px, N1: a 5 px divider is an 8 px file).
    - UPSCALED_IN_PLACEMENT: on any axis, placement > sprite x `upscale_max_ratio` (1.0)
      x (1 + slack); slack = max(`placement_tolerance` 2 %, `placement_pad_px` / placement):
      resampling and the <= 3 px padding to a multiple of 4 are not an upscale.
    - ASPECT_MISMATCH (review B7): both axes fixed and the proportions of the sprite and
      of the placement box differ by more than the two slacks (fix the box in the plan, or
      generate again with the box's proportions). It comes with UPSCALED_IN_PLACEMENT when
      an axis also falls short.
    Stretchable axes: NOT_COMPACT_STRETCH if a run of identical rows/cols
    (max neighbour diff <= 8) exceeds `max_uniform_stretch_run_px` (32): the
    9-slice centre should be minimal, not baked at display width. 32 px was
    decided by the user (M5, 04/12).
    UPSCALED: with a source image (pair input), sprite content bbox / source
    content bbox > `upscale_max_ratio` (2 px tolerance per axis); without one,
    the sprite is an exact nearest-neighbour 2-4x block upscale.
    """
    paths = as_paths(spec["path"])
    rgba = load_rgba(paths[0])
    h, w = rgba.shape[:2]
    up_max = float(params.get("upscale_max_ratio", 1.0))
    over_max = float(params.get("oversize_max_ratio", 1.5))
    codes, details = [], {"size": [w, h]}

    stretch = params.get("stretchable_axes")
    place = None
    if params.get("max_placement"):
        pw, ph = params["max_placement"]
        place = (int(pw), int(ph))
        details["placement_source"] = "params"
    else:
        found = _placement_from_kit(spec, params, paths[0])
        if found:
            pw, ph, element, kit, items = found
            place = (pw, ph)
            details["placement_source"] = f"kit layouts ({element})"
            if stretch is None:
                stretch = _stretch_from_kit(element, kit, items)
                details["stretch_source"] = "kit"
    stretch = str(stretch or "").lower()
    details["stretchable_axes"] = stretch

    if place:
        pw, ph = place
        details["max_placement"] = [pw, ph]
        # Review B7: a few % (and the <= 3 px the canvas is padded by to a multiple of 4, N1)
        # is resampling, not an upscale. The canvas is compared: a layout box drawn around a
        # sprite holds its margin too (SPR-040); the content bbox is reported.
        tol = float(params.get("placement_tolerance", 0.02))
        pad = int(params.get("placement_pad_px", 4))
        box = alpha_bbox(rgba, 0)
        details["content_size"] = [int(box[2] - box[0]), int(box[3] - box[1])] if box else [w, h]
        ratios, slack = {}, {}
        if "x" not in stretch and pw:
            ratios["x"], slack["x"] = w / pw, max(tol, pad / pw)
        if "y" not in stretch and ph:
            ratios["y"], slack["y"] = h / ph, max(tol, pad / ph)
        details["sprite_over_placement"] = {k: round(v, 3) for k, v in ratios.items()}
        if ratios:
            # N1: the <= 3 px pad to a multiple of 4 is not oversize (a 5 px divider is an 8 px file)
            if any(v > over_max and v * (pw if k == "x" else ph) - (pw if k == "x" else ph) >= pad
                   for k, v in ratios.items()):
                codes.append("OVERSIZED")
            short = {k: v for k, v in ratios.items() if v * up_max * (1 + slack[k]) < 1.0}
            if len(ratios) == 2 and abs(ratios["x"] / ratios["y"] - 1) > slack["x"] + slack["y"]:
                # the proportions of the sprite and of the box differ: fix the box or generate again
                codes.append("ASPECT_MISMATCH")
                details["aspect"] = {"sprite": round(w / h, 3), "placement": round(pw / ph, 3)}
            if short:
                codes.append("UPSCALED_IN_PLACEMENT")
    else:
        codes.append("PLACEMENT_UNVERIFIED")

    run_max = int(params.get("max_uniform_stretch_run_px", 32))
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
