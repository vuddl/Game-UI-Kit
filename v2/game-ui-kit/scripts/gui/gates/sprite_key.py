"""sprite.key_spill (review 05/12, A4): no colour of the removed key background is
left on a sprite.

A sprite generated on a flat key colour (gen_sheet / gen_single) loses that
colour when the background is removed. When a soft shadow, a glow or an
anti-aliased edge is cut with a binary alpha, the key stays mixed into the edge
pixels: a band of green under a button, a magenta fringe around an icon. This
gate measures it on the file.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._sprite_util import as_paths, kit_entry_of, kit_master_of, load_rgba


def _rgb(value) -> np.ndarray | None:
    if isinstance(value, str) and value.startswith("#") and len(value) == 7:
        return np.array([int(value[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
    if isinstance(value, (list, tuple)) and len(value) == 3:
        return np.array([float(v) for v in value])
    return None


def _key_from_kit(spec: dict, png: Path) -> tuple[np.ndarray | None, str]:
    """(key colour, source) of the sprite's master: components/masters.json records the key
    removed when the master was cut. (None, "none") when the master had no key background."""
    kit, entry = kit_entry_of(spec, png)
    if kit is None or entry is None:
        return None, "none"
    rec = kit_master_of(kit, entry)
    generated = (entry.get("source") or {}).get("kind") == "generated"
    if rec is None:
        return None, "unverified" if generated else "none"
    key = _rgb(rec.get("key_color"))
    return (key, "masters.json") if key is not None else (None, "none")


@gate("sprite.key_spill")
def key_spill(spec, params):
    """A4: visible pixels at the edge of the sprite must not carry the key colour.

    Key: `params.key_color` ("#RRGGBB" or [r, g, b]), else the `key_color` that
    components/masters.json records for the sprite's master (the sprite found in its kit
    by pixels, also a delivered copy). A sprite whose master had no key background
    (real transparency, imported art) passes: nothing to spill.
    Edge: visible pixels (alpha >= `min_alpha`) within `edge_band_px` of a pixel that is
    not (alpha < `min_alpha`, or the canvas border). Key share: the pixel's chroma
    projected on the key's chroma (sprite.slice.key_share; 1 = the key itself, 0 = grey or
    another hue).
    - KEY_SPILL: more than `max_spill_px` edge pixels carry a key share above `spill_share`.
    - KEY_SPILL_UNVERIFIED: a generated sprite whose key cannot be found (fail closed).
    The interior is not judged: art may use the key's hue away from the edge.
    """
    from scipy import ndimage

    from ..sprite import slice as SL

    paths = as_paths(spec["path"])
    level = float(params.get("spill_share", 0.2))
    min_alpha = int(params.get("min_alpha", 32))
    band = int(params.get("edge_band_px", 4))
    max_px = int(params.get("max_spill_px", 12))
    key = _rgb(params.get("key_color"))
    source = "params"
    if params.get("key_color") is not None and key is None:
        return GateResult.failed("PARAMS_INVALID", reason="key_color must be #RRGGBB or [r, g, b]")
    if key is None:
        key, source = _key_from_kit(spec, paths[0])
        if source == "unverified":
            return GateResult.failed("KEY_SPILL_UNVERIFIED", reason="generated sprite without a recorded key colour")
        if key is None:
            return GateResult.passed(key=None)
    rgba = load_rgba(paths[0]).astype(float)
    visible = rgba[..., 3] >= min_alpha
    clear = np.pad(~visible, 1, constant_values=True)
    near = ndimage.binary_dilation(clear, structure=np.ones((3, 3), bool), iterations=max(1, band))[1:-1, 1:-1]
    edge = visible & near
    share = SL.key_share(rgba[..., :3], key)
    spill = edge & (share > level)
    ys, xs = np.nonzero(spill)
    details = {"key": [int(v) for v in key], "key_source": source, "edge_px": int(edge.sum()),
               "spill_px": int(spill.sum()), "max_share": round(float(share[edge].max()) if edge.any() else 0.0, 3)}
    if len(ys):
        details["spill_bbox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    if details["spill_px"] > max_px:
        return GateResult.failed("KEY_SPILL", **details)
    return GateResult.passed(**details)
