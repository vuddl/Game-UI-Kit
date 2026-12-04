"""Every registered gate fails closed on missing or malformed input."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"))

from gui import gates  # noqa: E402

BAD_INPUTS = [
    ({}, {}),
    ({"path": None}, {}),
    ({"path": []}, {}),
    ({"path": "does/not/exist.png"}, {}),
    ("not a dict", {}),
    ({"path": "does/not/exist"}, "not a dict"),
]


@pytest.mark.parametrize("name", gates.names())
@pytest.mark.parametrize("spec,params", BAD_INPUTS)
def test_gate_fails_closed(name, spec, params):
    result = gates.get(name)(spec, params)
    assert not result.ok, f"{name} passed bad input {spec!r} / {params!r}"
    assert result.codes, f"{name} failed without a code"


# ---------------------------------------------------------------------------
# S6 (review 3): typed params. A list/set/dict param given as a string (or any
# wrong type) is PARAMS_INVALID, never iterated character by character.
_LISTY = ("str_list", "list", "list_of_lists", "dict", "number_pair")


def _typed_params():
    out = []
    for name in gates.names():
        kinds = getattr(getattr(gates.get(name), "__wrapped__", None), "param_kinds", {}) or {}
        out += [(name, p) for p, k in kinds.items() if k in _LISTY]
    return out


TYPED = _typed_params()
EXISTING = str(Path(__file__).resolve())   # any existing path: params are checked first


def test_every_list_param_gate_is_typed():
    """Gates known to take list/set params declare their types."""
    names = {n for n, _ in TYPED}
    for g in ("data.reference_roles_per_source", "data.export_key_consistent", "composite.region_fidelity",
              "flow.single_question_record", "layout.same_component_same_size", "layout.ads_reserved",
              "sprite.unrequested_states", "sprite.alpha_specks", "sprite.opaque_background",
              "sprite.composite_parts", "sprite.truncated_by_mask", "sprite.near_duplicate_masters",
              "sprite.baked_text", "delivery.qa_evidence", "delivery.quality_gate", "delivery.background_scope"):
        assert g in names, f"{g} declares no typed list params"


@pytest.mark.parametrize("name,param", TYPED, ids=[f"{n}:{p}" for n, p in TYPED])
def test_string_for_list_param_is_invalid(name, param):
    r = gates.get(name)({"path": EXISTING}, {param: "garbage"})
    assert not r.ok and r.codes == ["PARAMS_INVALID"], (name, param, r.codes)
    r = gates.get(name)({"path": EXISTING}, {param: 7})
    assert not r.ok and r.codes == ["PARAMS_INVALID"], (name, param, r.codes)


def _case(cid):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "regression"))
    import test_regression as T
    c = next(c for c in T.CASES if c["id"] == cid)
    return T, c


def test_requested_states_string_is_invalid():
    """fz2 (review 3): requested_states="garbage" made SPR-001 pass."""
    T, c = _case("SPR-001")
    spec = T.resolve_input(c["input"])
    assert not gates.get(c["gate"])(spec, c["params"]).ok
    r = gates.get(c["gate"])(spec, {**c["params"], "requested_states": "garbage"})
    assert r.codes == ["PARAMS_INVALID"]


def test_approval_record_unknown_screen():
    """S6: a screen the kit knows nothing about is SCREEN_NOT_FOUND, not a pass."""
    T, c = _case("DAT-015")
    spec = T.resolve_input(c["input"], c.get("required", False))
    assert gates.get("data.approval_record")(spec, c.get("params", {})).ok
    r = gates.get("data.approval_record")(spec, {"screen": "no_such_screen_xyz"})
    assert not r.ok and r.codes == ["SCREEN_NOT_FOUND"], r.codes
    r = gates.get("data.approval_record")(spec, {"screen": ""})
    assert not r.ok and r.codes == ["PARAMS_INVALID"], r.codes
    r = gates.get("data.approval_record")(spec, {"screen": ["a"]})
    assert not r.ok and r.codes == ["PARAMS_INVALID"], r.codes
