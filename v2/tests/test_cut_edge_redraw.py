"""CUT_EDGE in redraw mode (M2) needs structural evidence in the PSD.

Checked by eye 04/12 on every AS98 screen (redrawn pixel art): all straight
edges the image test caught were edges of native shapes / type / cleanly
cut-out sprites, none a crop. In redraw mode with the PSD an edge blocks only
on a square-cut opaque raster side (_cut_edges.structural_split); thresholds
chưa được người dùng chốt. Standard mode and image-only gates are unchanged.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "regression"))

import test_regression as T  # noqa: E402
from gui import gates  # noqa: E402
from gui.gates import _cut_edges as CE  # noqa: E402

BY_ID = {c["id"]: c for c in T.CASES}


def _run(case_id: str):
    case = BY_ID[case_id]
    spec = T.resolve_input(case["input"], case.get("required", False))
    return gates.get(case["gate"])(spec, case.get("params", {}))


class _Doc:
    """Minimal stand-in for _psd_doc.Doc: leaves with bbox and alpha."""

    def __init__(self, layers):
        self.layers = layers
        self.memo = {}

    def leaves(self):
        return self.layers

    def alpha(self, x):
        return x.a

    def so_native(self, x):
        return getattr(x, "native", False)


def _leaf(path, kind, bbox, a, **kw):
    return SimpleNamespace(path=path, kind=kind, bbox=bbox, a=a, visible=True, opacity=255, **kw)


def _edge(orient, at, span):
    return {"orientation": orient, "at": at, "span": list(span), "length": span[1] - span[0]}


def test_square_crop_confirmed_bevelled_sprite_and_shape_not():
    crop = _leaf("crop", "pixel", (100, 100, 160, 140), np.full((40, 60), 255, np.uint8))
    sprite_a = np.full((40, 60), 255, np.uint8)
    for k in range(3):                       # pixel-bevelled corners
        sprite_a[k, :3 - k] = sprite_a[k, 57 + k:] = 0
        sprite_a[39 - k, :3 - k] = sprite_a[39 - k, 57 + k:] = 0
    sprite = _leaf("sprite", "pixel", (300, 100, 360, 140), sprite_a)
    shape = _leaf("frame", "shape", (500, 100, 560, 140), np.full((40, 60), 255, np.uint8))
    native = _leaf("native_so", "smartobject", (700, 100, 760, 140), np.full((40, 60), 255, np.uint8), native=True)
    doc = _Doc([crop, sprite, shape, native])
    cuts = {"A": [_edge("horizontal", 139, (102, 158)), _edge("vertical", 99, (101, 139))],
            "B": [_edge("horizontal", 139, (302, 358))],
            "C": [_edge("horizontal", 139, (502, 558))],
            "D": [_edge("vertical", 759, (101, 139))]}
    ok, unc = CE.structural_split(doc, cuts, CE.settings({}))
    assert set(ok) == {"A"} and len(ok["A"]) == 2 and all(e["layer"] == "crop" for e in ok["A"])
    assert set(unc) == {"B", "C", "D"}


def test_redraw_shop_as98_no_cut_edge_all_review():
    r = _run("PSD-042")
    assert r.ok, r.codes
    d = r.details
    assert d["cut_edges"] == {}
    assert sum(len(v) for v in d["cut_edges_unconfirmed"].values()) > 0
    assert {v["verdict"] for v in d["component_verdicts"].values()} == {"review"}


def test_standard_shop_as98_still_cut_edge():
    r = _run("PSD-043")
    assert "CUT_EDGE" in r.codes
    assert "cut_edges_unconfirmed" in r.details and r.details["cut_edges_unconfirmed"] == {}


def test_redraw_opaque_crops_still_block():
    r = _run("PSD-044")
    assert "CUT_EDGE" in r.codes
    v = r.details["component_verdicts"]["Currency"]
    assert v["verdict"] == "block"
    layers = {e.get("layer") for e in r.details["cut_edges"]["Currency"]}
    assert any("Coin_original" in (x or "") for x in layers) and any("Add_currency" in (x or "") for x in layers)
