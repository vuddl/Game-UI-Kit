"""Type checks for gate params (review 3, S6).

A list param given as a string is iterated character by character
("garbage" -> {"g", "a", "r", ...}) and a gate can then pass on nonsense.
`typed(...)` checks the declared params before the gate runs; a wrong type is
PARAMS_INVALID (fail closed). An absent param or None means "use the
default" and is not checked.

Kinds:
  str_list     list/tuple/set of strings (a bare string is NOT accepted)
  list         list/tuple of anything
  list_of_lists  list/tuple whose items are lists/tuples of strings
  dict         mapping
  str          string
  number_pair  two numbers [a, b]
  axes         "", "x", "y", "xy" (any order) or a list of "x"/"y"
"""

from __future__ import annotations

import functools
from typing import Any

from . import GateResult

_NUM = (int, float)


def _is_num(v: Any) -> bool:
    return isinstance(v, _NUM) and not isinstance(v, bool)


def _ok(kind: str, v: Any) -> bool:
    if kind == "str_list":
        return isinstance(v, (list, tuple, set, frozenset)) and all(isinstance(x, str) for x in v)
    if kind == "list":
        return isinstance(v, (list, tuple))
    if kind == "list_of_lists":
        return isinstance(v, (list, tuple)) and all(
            isinstance(g, (list, tuple)) and all(isinstance(x, str) for x in g) for g in v)
    if kind == "dict":
        return isinstance(v, dict)
    if kind == "str":
        return isinstance(v, str)
    if kind == "number_pair":
        return isinstance(v, (list, tuple)) and len(v) == 2 and all(_is_num(x) for x in v)
    if kind == "axes":
        if isinstance(v, str):
            return set(v.lower()) <= {"x", "y"}
        return isinstance(v, (list, tuple)) and all(isinstance(x, str) and x.lower() in ("x", "y") for x in v)
    raise ValueError(f"unknown param kind {kind!r}")


def invalid(params: dict, kinds: dict[str, str]) -> dict[str, str]:
    """{name: "expected <kind>, got <type>"} for every param of the wrong type."""
    out = {}
    for name, kind in kinds.items():
        if name in params and params[name] is not None and not _ok(kind, params[name]):
            out[name] = f"expected {kind}, got {type(params[name]).__name__}: {params[name]!r}"[:200]
    return out


def typed(**kinds: str):
    """Decorator (under @gate): PARAMS_INVALID when a declared param has the wrong type."""
    def deco(fn):
        @functools.wraps(fn)
        def run(spec, params):
            bad = invalid(params if isinstance(params, dict) else {}, kinds)
            if bad:
                return GateResult.failed("PARAMS_INVALID", invalid_params=bad)
            return fn(spec, params)
        run.param_kinds = dict(kinds)  # type: ignore[attr-defined]
        return run
    return deco
