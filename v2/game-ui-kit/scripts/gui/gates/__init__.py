"""Gate registry for the rebuilt game-ui-kit skill.

A gate checks one rule and returns a GateResult. Gates never fix anything
and never trust self-reported flags: they measure the files they are given.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

GateFn = Callable[[Any, dict], "GateResult"]

_REGISTRY: dict[str, GateFn] = {}


@dataclass
class GateResult:
    ok: bool
    codes: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def passed(cls, **details: Any) -> "GateResult":
        return cls(True, [], details)

    @classmethod
    def failed(cls, *codes: str, **details: Any) -> "GateResult":
        return cls(False, list(codes), details)


def _missing_paths(path: Any) -> list[str]:
    from pathlib import Path

    items = path if isinstance(path, (list, tuple)) else [path]
    if not items:
        return ["<empty list>"]
    missing = []
    for p in items:
        if p is None or not Path(p).exists():
            missing.append(str(p))
    return missing


def _guarded(name: str, fn: GateFn) -> GateFn:
    """Fail closed: bad input or a crash is a failed gate, never a pass."""

    def run(spec: Any, params: Any = None) -> GateResult:
        if params is None:
            params = {}
        if not isinstance(spec, dict) or not isinstance(params, dict):
            return GateResult.failed("PARAMS_INVALID", gate=name,
                                     reason="spec and params must be dicts")
        if "path" in spec or not spec.get("context"):
            missing = _missing_paths(spec.get("path"))
            if missing:
                return GateResult.failed("INPUT_MISSING", gate=name, missing=missing)
        try:
            result = fn(spec, params)
        except Exception as exc:  # a crashing gate must never read as a pass
            return GateResult.failed("GATE_ERROR", gate=name,
                                     error=f"{type(exc).__name__}: {exc}")
        if not isinstance(result, GateResult):
            return GateResult.failed("GATE_ERROR", gate=name,
                                     error=f"gate returned {type(result).__name__}")
        return result

    run.__wrapped__ = fn  # type: ignore[attr-defined]
    run.__doc__ = fn.__doc__
    run.__name__ = getattr(fn, "__name__", name)
    return run


def gate(name: str) -> Callable[[GateFn], GateFn]:
    """Register a gate function under `<group>.<name>`.

    The registry stores a guarded wrapper: a missing input, invalid params or
    an exception inside the gate returns a failed result instead of passing
    or crashing. The undecorated function stays importable for unit tests.
    """

    def register(fn: GateFn) -> GateFn:
        if name in _REGISTRY:
            raise ValueError(f"gate already registered: {name}")
        _REGISTRY[name] = _guarded(name, fn)
        return fn

    return register


def get(name: str) -> GateFn | None:
    _load_all()
    return _REGISTRY.get(name)


def names() -> list[str]:
    _load_all()
    return sorted(_REGISTRY)


_loaded = False


def _load_all() -> None:
    global _loaded
    if _loaded:
        return
    import importlib
    import pkgutil

    for info in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{info.name}")
    _loaded = True
