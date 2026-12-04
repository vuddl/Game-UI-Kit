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
