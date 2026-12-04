"""One final verdict per component (user, 04/12).

The Reception currency bar of AS94 had its coin and its green "+" button pasted
as opaque rectangular crops over the shape. The similarity score put it in the
review band; the user: "sai hoàn toàn như thế mà vẫn chấm là đưa tôi review làm
gì? cái đó phải chấm không đạt luôn". A cut or a structural error of a layer in
or over a component is a blocker: the component's final verdict is block, and
needs_review never names it.

expect_codes only checks codes, so the verdict table in details is checked here.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "regression"))

import test_regression as T  # noqa: E402
from gui import gates  # noqa: E402

BY_ID = {c["id"]: c for c in T.CASES}
LAYOUT = "reception__production_v1"
COMPONENT = "Currency"


def _run(case_id: str):
    case = BY_ID[case_id]
    spec = T.resolve_input(case["input"], case.get("required", False))
    return gates.get(case["gate"])(spec, case.get("params", {})), case


def _no_blocked_in_review(details: dict) -> None:
    blocked = details.get("blocked_components") or {}
    for lay, names in (details.get("needs_review") or {}).items():
        assert not set(names) & set(blocked.get(lay, [])), f"{lay}: needs_review lists blocked {blocked.get(lay)}"


@pytest.mark.parametrize("case_id", ["DLV-001", "DLV-057"])
def test_delivery_currency_blocked(case_id):
    """Kit AS94 (corpus): Currency's final verdict is block, never review."""
    r, case = _run(case_id)
    assert not r.ok
    verdicts = r.details["component_verdicts"][LAYOUT]
    v = verdicts[COMPONENT]
    assert v["verdict"] == "block", v
    assert any(x.startswith("SO_OPAQUE_RECT_CROP") for x in v["reasons"]), v["reasons"]
    assert COMPONENT in r.details["blocked_components"][LAYOUT]
    assert COMPONENT not in (r.details.get("needs_review") or {}).get(LAYOUT, {})
    _no_blocked_in_review(r.details)
    if case_id == "DLV-057":
        # measured against the approved demo: the score alone would say "review"
        floor, review = case["params"]["floor"], case["params"]["review_below"]
        assert floor <= v["similarity"] < review, v
        assert any(x.startswith("CUT_EDGE") for x in v["reasons"]), v["reasons"]
        assert "CUT_EDGE" in r.codes and "COMPONENT_BLOCKED" in r.codes


def test_pair_currency_blocked_not_review():
    """psd.fidelity_component on the real crop pair: block, and not in needs_review."""
    r, case = _run("PSD-031")
    v = r.details["component_verdicts"][COMPONENT]
    assert v["verdict"] == "block" and any(x.startswith("CUT_EDGE") for x in v["reasons"])
    assert case["params"]["floor"] <= v["similarity"] < case["params"]["review_below"]
    assert COMPONENT not in r.details["needs_review"]
    assert r.details["blocked"] == [COMPONENT]


def test_region_currency_blocked_not_review():
    r, _ = _run("CMP-011")
    assert r.details["region_verdicts"][COMPONENT]["verdict"] == "block"
    assert COMPONENT not in r.details["needs_review"]


@pytest.mark.parametrize("case_id", ["PSD-032", "PSD-033", "CMP-012"])
def test_correct_round_components_not_blocked(case_id):
    """Coins / round buttons built right on other screens: no cut edge, no block."""
    r, _ = _run(case_id)
    assert r.ok, r.codes
    table = r.details.get("component_verdicts") or r.details.get("region_verdicts")
    assert table and all(v["verdict"] != "block" for v in table.values()), table
    assert not r.details["cut_edges"]
