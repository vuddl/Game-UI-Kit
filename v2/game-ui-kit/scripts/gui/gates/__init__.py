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


def gate(name: str) -> Callable[[GateFn], GateFn]:
    """Register a gate function under `<group>.<name>`."""

    def register(fn: GateFn) -> GateFn:
        if name in _REGISTRY:
            raise ValueError(f"gate already registered: {name}")
        _REGISTRY[name] = fn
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
