"""Shared by test_policy_regression.py: run a regression case through
runner.run_gate with params taken from the policy.

A case's params are split by the policy: facts (rule "fact") go through
`facts`, known thresholds through `tighten` (so a value looser than the
policy is dropped), and names the policy does not know are left out and
listed (most are notes: "decision", "threshold_ref", "metric"...).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "regression"))
sys.path.insert(0, str(HERE.parent / "game-ui-kit" / "scripts"))

import test_regression as R  # noqa: E402
from gui.policy import policy as P  # noqa: E402
from gui.runner.run_gate import run_gate  # noqa: E402


def split_params(gate: str, params: dict) -> tuple[dict, dict, list[str]]:
    """(tighten, facts, unknown) for a case's params."""
    pol = P.load()
    entries = pol.entries(gate) if pol.knows(gate) else {}
    prefixes = {p.split(".", 1)[0] for p in entries if "." in p}
    tighten, facts, unknown = {}, {}, []
    for name, value in (params or {}).items():
        e = entries.get(name)
        if e is None and name in prefixes:
            tighten[name] = value
        elif e is None:
            unknown.append(name)
        elif e.get("rule") == "fact":
            facts[name] = value
        else:
            tighten[name] = value
    return tighten, facts, sorted(unknown)


def rerun(case: dict) -> dict:
    """Run one case through run_gate. -> {matches, ok, codes, rejected, unknown, why}."""
    tighten, facts, unknown = split_params(case["gate"], case.get("params") or {})
    spec = R.resolve_input(case["input"], case.get("required", False))
    res = run_gate(case["gate"], spec, tighten, facts)
    if case["expect"] == "pass":
        matches, why = res.ok, (None if res.ok else f"should pass, got {res.codes}")
    else:
        missing = sorted(set(case["expect_codes"]) - set(res.codes))
        matches = (not res.ok) and not missing
        why = None if matches else (f"should fail with {case['expect_codes']}, got ok={res.ok} codes={res.codes}")
    return {"id": case["id"], "gate": case["gate"], "matches": matches, "ok": res.ok, "codes": res.codes,
            "rejected": res.rejected, "unknown": unknown, "why": why}
