"""sprite.nineslice_roundtrip (review 05/12, A3): a compact 9-slice must give back
the master it was made from.

A compact 9-slice keeps the end caps / corners of the master and collapses the
middle to a few lines. When the collapsed band was not really ONE line (a slow
round corner, a pill end, a gradient), the sprite drawn 9-sliced no longer
looks like the master: lemon-shaped buttons, notches in the inner corners of a
popup. This gate re-measures that on the files, never on reported numbers.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._params import typed
from ._sprite_util import as_paths, kit_entry_of, kit_master_of, load_rgba

_SIDES = ("left", "right", "top", "bottom")


def _from_kit(spec: dict, png: Path) -> dict:
    """{border, scale, sizes, master} of the sprite from its kit (manifest entry whose
    pixels are this file, its master in components/masters.json). {} when the sprite
    is not a 9-slice of a kit; {"unverified": why} when it is one but data is missing."""
    kit, entry = kit_entry_of(spec, png)
    if kit is None or entry is None or not entry.get("nine_slice"):
        return {}
    ns, norm = entry["nine_slice"], entry.get("normalize") or {}
    master = (kit_master_of(kit, entry) or {}).get("path")
    scale = norm.get("scale_exact", norm.get("scale"))
    if not master or not (kit / master).is_file() or scale is None:
        return {"unverified": "master or scale of the 9-slice not found in the kit"}
    sizes = ns.get("check_sizes") or [v for v in ((ns.get("preview_sizes") or {}).get(k) for k in ("min", "max")) if v]
    return {"border": {k: int(ns.get(k) or 0) for k in _SIDES}, "scale": float(scale), "sizes": sizes,
            "master": kit / master, "content": norm.get("content")}


def _seam(inner: np.ndarray, border: dict) -> float:
    """Largest step (99th percentile along the line, premultiplied) between the end of a
    cap and the first / last line of the collapsed middle, on the compact sprite itself."""
    from ..sprite import nineslice as NS

    pm = NS.premultiplied(inner)
    worst = 0.0
    for axis, a, b in ((1, "left", "right"), (0, "top", "bottom")):
        n = inner.shape[axis]
        lo, hi = int(border[a]), n - int(border[b])
        if not (border[a] or border[b]) or hi - lo < 1:
            continue
        lines = np.moveaxis(pm, axis, 0)
        for i, j in ((lo - 1, lo), (hi - 1, hi)):
            if 0 <= i and j < n:
                worst = max(worst, float(np.percentile(np.abs(lines[j] - lines[i]).max(axis=-1), 99)))
    return worst


@gate("sprite.nineslice_roundtrip")
@typed(border="dict", sizes="list", content="number_pair")
def nineslice_roundtrip(spec, params):
    """A3: the compact 9-slice drawn back at the size of its master gives the master.

    Input: `spec.path` = [compact sprite, master] with facts `border` (the 9-slice
    borders of the sprite canvas, padding included), `scale` (the master was resized
    by it before the middle was collapsed) and `sizes` ([[w, h], ...]: the smallest and
    largest placement) and `content` ([w, h] of the content the canvas was padded from;
    else its alpha bbox); or the sprite alone inside a kit (also a delivered copy):
    border, scale, sizes and master are read from the kit's manifest entry whose
    pixels are this file and from components/masters.json.

    The master is cleaned, trimmed and resized by `scale` exactly as the sprite was
    made (sprite.normalize.scaled_source). The sprite (padding removed) is drawn
    9-sliced at that size and compared with it pixel by pixel (premultiplied colour
    and alpha, largest channel difference); at each extra size it is compared with
    the master itself 9-sliced with the same end caps.
    - NINESLICE_ROUNDTRIP_FAILED: pixels off by more than `diff_level` exceed
      `max_bad_share` of the image, or form a straight run longer than
      `max_bad_run_px` (a cut arc is a line or a notch; noise is scattered dots).
    details.seam (information only): the step between a cap and the collapsed middle on the
    sprite itself (99th percentile along the line); the round trip is the verdict, the same
    check normalize.compact makes before it keeps a band.
    - NINESLICE_ROUNDTRIP_UNVERIFIED: a 9-slice whose master, scale or borders
      cannot be found (fail closed).
    A sprite that is not a 9-slice (no borders) passes: nothing to rebuild.
    """
    from ..sprite import nineslice as NS
    from ..sprite import normalize as N

    paths = as_paths(spec["path"])
    level = float(params.get("diff_level", 32))
    max_share = float(params.get("max_bad_share", 0.002))
    max_run = int(params.get("max_bad_run_px", 6))
    sprite_path = paths[0]
    if params.get("border") is not None:
        found = {"border": params["border"], "scale": params.get("scale"), "sizes": params.get("sizes") or [],
                 "master": paths[1] if len(paths) > 1 else None, "content": params.get("content")}
        if found["scale"] is None or found["master"] is None:
            return GateResult.failed("NINESLICE_ROUNDTRIP_UNVERIFIED", reason="border given without master or scale")
    else:
        found = _from_kit(spec, sprite_path)
        if found.get("unverified"):
            return GateResult.failed("NINESLICE_ROUNDTRIP_UNVERIFIED", reason=found["unverified"])
    border = {k: int((found.get("border") or {}).get(k) or 0) for k in _SIDES}
    if not found or not any(border.values()):
        return GateResult.passed(nine=False)
    sprite = np.ascontiguousarray(load_rgba(sprite_path))
    source = N.scaled_source(np.ascontiguousarray(load_rgba(Path(found["master"]))), float(found["scale"]))
    if source is None:
        return GateResult.failed("NINESLICE_ROUNDTRIP_UNVERIFIED", reason="master is empty")
    content = found.get("content")
    content = content if isinstance(content, (list, tuple)) and len(content) == 2 else None
    inner, inner_border = NS.unpad(sprite, border, content)
    sizes = [[int(s[0]), int(s[1])] for s in found.get("sizes") or [] if isinstance(s, (list, tuple)) and len(s) == 2]
    check = NS.roundtrip(source, np.ascontiguousarray(inner), inner_border, level, sizes)
    seam = round(_seam(inner, inner_border), 1)
    details = {"border": border, "content_border": inner_border, "scale": float(found["scale"]),
               "source_size": [int(source.shape[1]), int(source.shape[0])], "roundtrip": check, "seam": seam}
    codes = []
    if check["bad_share"] > max_share or check["worst_run"] > max_run:
        codes.append("NINESLICE_ROUNDTRIP_FAILED")
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)
