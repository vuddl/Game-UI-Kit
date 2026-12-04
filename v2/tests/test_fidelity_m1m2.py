"""M1 / M2 (user, 04/12/2026): the fidelity metric and the "redraw" mode.

expect_codes only checks codes; the verdict table, the mode used and the text
rule are checked here.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "regression"))

import test_regression as T  # noqa: E402
from gui import gates  # noqa: E402
from gui.gates import _fidelity as F  # noqa: E402

BY_ID = {c["id"]: c for c in T.CASES}


def _run(case_id: str, **override):
    case = BY_ID[case_id]
    spec = T.resolve_input(case["input"], case.get("required", False))
    spec.update(override)
    return gates.get(case["gate"])(spec, case.get("params", {}))


def _only(r):
    (name, v), = r.details["component_verdicts"].items()
    return name, v


def test_redraw_declared_gives_review():
    r = _run("PSD-038")
    assert r.ok, r.codes
    name, v = _only(r)
    assert v["verdict"] == "review" and v["mode"] == "redraw", v
    assert r.details["fidelity"]["fidelity_mode"] == "redraw"
    assert r.details["fidelity"]["fidelity_mode_source"].startswith("brief.sources[")
    assert name in r.details["needs_review"]
    assert F.REDRAW["floor"] <= v["similarity"] < F.M1["floor"], v


def test_same_card_without_redraw_blocks():
    r = _run("PSD-039")
    name, v = _only(r)
    assert v["verdict"] == "block" and v["mode"] == "standard", v
    assert r.details["fidelity"]["fidelity_mode"] == "standard"


def test_redraw_does_not_hide_a_swapped_component():
    r = _run("PSD-040")
    name, v = _only(r)
    assert v["verdict"] == "block" and v["mode"] == "redraw", v
    assert any("[redraw]" in x for x in v["reasons"]), v["reasons"]


def test_hue_change_blocked_by_delta_e_only():
    r = _run("PSD-037")
    name, v = _only(r)
    assert v["verdict"] == "block" and v["similarity"] >= F.M1["review_below"], v
    assert v["delta_e"] > F.M1["delta_e_block"]
    assert not r.details["cut_edges"]


def test_text_component_other_font_not_blocked_by_ssim():
    r = _run("PSD-041")
    assert r.ok, r.codes
    name, v = _only(r)
    assert v["verdict"] == "review", v
    assert v["text"]["ocr"]["status"] == "match", v
    assert v["similarity"] < F.M1["floor"], v
    # the same pair without the PSD: no type layers known, the SSIM rule applies
    case = BY_ID["PSD-041"]
    spec = T.resolve_input(case["input"])
    spec["context"] = {}
    r2 = gates.get(case["gate"])(spec, case["params"])
    assert not r2.ok and "COMPONENT_BELOW_FLOOR" in r2.codes


def test_text_component_wrong_content_blocked(tmp_path):
    """The candidate shows another sentence in the text box: OCR mismatch blocks."""
    from PIL import Image, ImageDraw, ImageFont

    case = BY_ID["PSD-041"]
    spec = T.resolve_input(case["input"])
    im = Image.open(spec["path"][1]).convert("RGB")
    x0, y0, x1, y1 = case["params"]["components"]["Availability_message"]
    bg = tuple(int(v) for v in np.median(np.asarray(im)[y0 - 4:y0, x0:x1].reshape(-1, 3), axis=0))
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x1, y1], fill=bg)
    try:
        font = ImageFont.truetype("arial.ttf", 30)
    except OSError:
        pytest.skip("arial.ttf not available")
    d.text((x0 + 20, y0 + 3), "Ads are removed for good.", fill=(30, 60, 90), font=font)
    p = tmp_path / "render_wrong_text.png"
    im.save(p)
    spec["path"] = [spec["path"][0], p]
    r = gates.get(case["gate"])(spec, case["params"])
    assert not r.ok and "OCR_TEXT_MISMATCH" in r.codes, (r.codes, r.details["component_verdicts"])


def test_mode_read_from_brief_only():
    assert F.fidelity_mode({"fidelity_mode": "redraw"}, "guns__v1")[0] == "redraw"
    assert F.fidelity_mode({"fidelity_mode": {"guns": "redraw"}}, "guns__v1")[0] == "redraw"
    assert F.fidelity_mode({"fidelity_mode": {"shop": "redraw"}}, "guns__v1")[0] == "standard"
    assert F.fidelity_mode({"sources": [{"layout": "guns__v1", "fidelity_mode": "redraw"}]}, "guns__v1")[0] == "redraw"
    assert F.fidelity_mode({"sources": [{"layout": "guns__v2", "fidelity_mode": "redraw"}]}, "guns__v1")[0] == "standard"
    assert F.fidelity_mode(None, "guns__v1")[0] == "standard"


def test_delivery_reads_redraw_from_kit_brief(tmp_path):
    """delivery.quality_gate takes the mode from the kit's briefs/export.json."""
    case = BY_ID["DLV-004"]
    kit = tmp_path / "kit"
    shutil.copytree(T.resolve(case["input"]["path"]), kit)
    bp = kit / "briefs" / "export.json"
    brief = json.loads(bp.read_text(encoding="utf-8"))
    brief["fidelity_mode"] = {"guns__v2": "redraw"}
    bp.write_text(json.dumps(brief), encoding="utf-8")
    spec = T.resolve_input({**case["input"], "path": str(kit)}, case.get("required", False))
    r = gates.get(case["gate"])(spec, case["params"])
    lay = r.details["psd"]["guns__v2"]
    assert lay["fidelity_mode"]["mode"] == "redraw", lay["fidelity_mode"]
    assert lay["fidelity"]["fidelity_metric"]["fidelity_mode"] == "redraw"
    assert all(v["mode"] == "redraw" for v in r.details["component_verdicts"]["guns__v2"].values())
