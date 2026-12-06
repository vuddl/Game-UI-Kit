"""PSD gates that check a built PSD against what its builder meant (plan P3 part 2, 06/12).

Each reads a FACT the PSD builder supplies (psd/build.py) and fails closed without it:

psd.art_source         every art / icon Smart Object holds exactly the approved, whole source of
                       ONE component (pixel hash of the embedded image). Art merged into one
                       object, cut along another layer, or swapped after the build no longer
                       matches. (The cut itself is stopped earlier, on the sprite: OCCLUDER_BAKED_IN,
                       sprite.layer_whole; a PSD alone cannot tell a cut from an outline that goes on
                       under another layer: tried 06/12 on the colleague's Pause-screen.psd.)
psd.font_fallback      every live text layer uses the font chosen for it; never an ArialMT nobody
                       chose (SX-121).
psd.window_not_clipped every image meant to sit in a window is clipped to the shape below it (SX-120).
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import numpy as np

from . import GateResult, gate
from ._params import typed


def _path(spec) -> Path:
    p = (spec or {}).get("path") if isinstance(spec, dict) else None
    if isinstance(p, list):
        p = p[0] if p else None
    if p is None:
        raise KeyError("input.path")
    return Path(p)


def pixel_sha(rgba: np.ndarray) -> str:
    """Hash of an RGBA image's pixels and size (not of its file: PNG bytes differ between encoders)."""
    a = np.ascontiguousarray(rgba, dtype=np.uint8)
    return hashlib.sha256(f"{a.shape[1]}x{a.shape[0]}:".encode() + a.tobytes()).hexdigest()


def _layers(path: Path):
    from psd_tools import PSDImage

    return [l for l in PSDImage.open(path).descendants() if not l.is_group()]


def _embedded(layer) -> np.ndarray | None:
    from PIL import Image

    try:
        data = layer.smart_object.data
        with Image.open(io.BytesIO(data)) as im:
            return np.asarray(im.convert("RGBA"))
    except Exception:                                    # a PSB, a linked file, or unreadable data
        return None


@gate("psd.art_source")
@typed(art_sources="dict")
def art_source(spec, params):
    """ART_SOURCES_MISSING   the fact art_sources ({layer name: pixel sha256}) is absent (fail-closed).
    ART_SOURCE_MISSING    no Smart Object layer of that name.
    ART_SOURCE_CHANGED    the embedded image is not the approved source (other pixels, merged objects,
                          a cut, a PSB instead of the image)."""
    want = (params or {}).get("art_sources")
    if not isinstance(want, dict) or not want:
        return GateResult.failed("ART_SOURCES_MISSING", note="fact art_sources is required")
    sos: dict[str, list] = {}
    for layer in _layers(_path(spec)):
        if layer.kind == "smartobject":
            sos.setdefault(layer.name, []).append(layer)
    missing, changed, checked = [], [], 0
    for name, sha in want.items():
        found = sos.get(name) or []
        if not found:
            missing.append(name)
            continue
        for layer in found:
            arr = _embedded(layer)
            checked += 1
            if arr is None or pixel_sha(arr) != sha:
                changed.append({"layer": name, "size": None if arr is None else [arr.shape[1], arr.shape[0]]})
    codes = (["ART_SOURCE_MISSING"] if missing else []) + (["ART_SOURCE_CHANGED"] if changed else [])
    details = {"expected": len(want), "checked": checked, "missing": missing[:20], "changed": changed[:20]}
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


def _run_fonts(layer) -> list[str]:
    """The fonts the text's characters really use (style runs), not the document's font table."""
    try:
        fontset = [str(f.get("Name")).strip("'") for f in layer.resource_dict["FontSet"]]
        runs = layer.engine_dict["StyleRun"]["RunArray"]
        idx = {int(r["StyleSheet"]["StyleSheetData"]["Font"]) for r in runs}
        return sorted({fontset[i] for i in idx if 0 <= i < len(fontset)})
    except (KeyError, TypeError, ValueError, IndexError):
        return []


@gate("psd.font_fallback")
@typed(expected_fonts="dict")
def font_fallback(spec, params):
    """FONTS_EXPECTED_MISSING  the fact expected_fonts ({text layer name: PostScript name}) is absent.
    TEXT_LAYER_MISSING      a text the builder made is not a type layer in the file.
    FONT_NOT_EXPECTED       a text layer uses another font than the one chosen for it
                            (ArialMT included: the silent fallback of SX-121)."""
    want = (params or {}).get("expected_fonts")
    if not isinstance(want, dict):
        return GateResult.failed("FONTS_EXPECTED_MISSING", note="fact expected_fonts is required")
    types = {l.name: l for l in _layers(_path(spec)) if l.kind == "type"}
    missing = [n for n in want if n not in types]
    wrong = []
    for name, font in want.items():
        if name in types:
            used = _run_fonts(types[name])
            if used != [font]:
                wrong.append({"layer": name, "expected": font, "used": used})
    codes = (["TEXT_LAYER_MISSING"] if missing else []) + (["FONT_NOT_EXPECTED"] if wrong else [])
    details = {"texts": len(want), "missing": missing[:20], "wrong": wrong[:20]}
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)


@gate("psd.window_not_clipped")
@typed(clipped_layers="str_list")
def window_not_clipped(spec, params):
    """CLIPPED_LAYERS_MISSING  the fact clipped_layers (names) is absent; an empty list is fine.
    CLIP_LAYER_MISSING      a layer meant to be clipped is not in the file.
    NOT_CLIPPED             it is there but not clipped to the layer below it."""
    want = (params or {}).get("clipped_layers")
    if not isinstance(want, list):
        return GateResult.failed("CLIPPED_LAYERS_MISSING", note="fact clipped_layers is required")
    by_name: dict[str, list] = {}
    for layer in _layers(_path(spec)):
        by_name.setdefault(layer.name, []).append(layer)
    missing = [n for n in want if n not in by_name]
    loose = [n for n in want if n in by_name and not all(bool(l.clipping) for l in by_name[n])]
    codes = (["CLIP_LAYER_MISSING"] if missing else []) + (["NOT_CLIPPED"] if loose else [])
    details = {"expected": len(want), "missing": missing[:20], "not_clipped": loose[:20]}
    return GateResult.failed(*codes, **details) if codes else GateResult.passed(**details)
