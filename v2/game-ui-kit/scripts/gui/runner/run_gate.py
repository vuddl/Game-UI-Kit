"""run_gate: the ONLY way the runner calls a gate (design 4.3).

Params come from policy/thresholds.json. A caller may only tighten them; a
loosening request is dropped (listed in `rejected`) and the gate still runs
with the policy value. A param the policy does not know, or a fact passed as
a threshold, fails closed with PARAMS_NOT_ALLOWED and the gate is not run.

Before any gate: an input inside a kit that `kit init` registered as v2 but
that lost its kit.json / approval ledger fails closed with KIT_DOWNGRADED
(otherwise the gates would read it with the old-kit rules).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .. import gates
from ..policy import policy as P


@dataclass
class RunResult:
    gate: str
    ok: bool
    codes: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)
    rejected: list[dict] = field(default_factory=list)
    policy_sha256: str = ""

    def summary(self) -> dict:
        """What is stored next to a result (delivery_report.gates[], design 3.5.10)."""
        return {"gate": self.gate, "ok": self.ok, "codes": list(self.codes), "policy_sha256": self.policy_sha256}


def run_gate(name: str, spec: dict, tighten: dict | None = None, facts: dict | None = None) -> RunResult:
    policy = P.load()
    fn = gates.get(name)
    if fn is None:
        return RunResult(name, False, ["GATE_UNKNOWN"], {"gate": name}, policy_sha256=policy.sha256)
    for label, value in (("tighten", tighten), ("facts", facts)):
        if value is not None and not isinstance(value, dict):
            return RunResult(name, False, ["PARAMS_INVALID"], {"reason": f"{label} must be a dict"},
                             policy_sha256=policy.sha256)
    why = _downgraded(spec)
    if why:
        return RunResult(name, False, ["KIT_DOWNGRADED"], why, policy_sha256=policy.sha256)
    eff = policy.effective_params(name, tighten, facts)
    if not eff.ok:
        return RunResult(name, False, ["PARAMS_NOT_ALLOWED"], {"not_allowed": eff.not_allowed},
                         rejected=eff.rejected, policy_sha256=policy.sha256)
    result = fn(spec, eff.params)
    return RunResult(name, result.ok, list(result.codes), result.details, eff.params, eff.rejected, policy.sha256)


def _downgraded(spec: Any) -> dict | None:
    from ..kit import registry

    if not isinstance(spec, dict):
        return None
    raw = spec.get("path")
    for item in raw if isinstance(raw, (list, tuple)) else [raw]:
        if item is None:
            continue
        try:
            why = registry.downgraded(item)
        except Exception as exc:               # an unreadable registry is not a reason to trust the kit
            return {"reason": "registry_unreadable", "error": f"{type(exc).__name__}: {exc}"}
        if why:
            return why
    return None
