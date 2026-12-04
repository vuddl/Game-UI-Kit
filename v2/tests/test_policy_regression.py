"""Slice 1: run every regression case again THROUGH runner.run_gate, with
params taken from the policy (design section 8, slice 1; risk 7 in section 10).

The plain regression test calls the gate with the case's own params, so a case
could be passing only because its params are looser than what the runner will
ever use. Here the case's params are split by the policy (policy_rerun.py):
thresholds can only tighten, facts pass, unknown names are left out.

DEPENDS_ON_LOOSENED lists the cases whose result changes under the policy.
It is a record, not a waiver: the cases and the gates are not edited to make
this list shorter. Today it is empty.
REJECTED lists the cases that ask for a value the policy refuses (the result
is still the expected one with the policy value).
"""

from __future__ import annotations

import pytest

import policy_rerun as PR

DEPENDS_ON_LOOSENED: dict[str, str] = {}

REJECTED = {
    # case id: [(param, reason)]
    "DAT-020": [("artifacts", "loosen")],            # lists 3 of the 5 default artifacts
    "PSD-018": [("forbid_name_regex", "locked")],    # "_partial$": the gate default (policy) is no name check
    "PSD-019": [("forbid_name_regex", "locked")],
    "PSD-020": [("forbid_name_regex", "locked")],
    "PSD-021": [("forbid_name_regex", "locked")],
    "PSD-026": [("forbid_name_regex", "locked")],
    "SPR-001": [("forbidden_states", "loosen")],     # legacy state_suffixes without the policy's own spelling
    "SPR-002": [("forbidden_states", "loosen")],
}

_seen: dict[str, dict] = {}


@pytest.mark.parametrize("case", PR.R.CASES, ids=[c["id"] for c in PR.R.CASES])
def test_case_through_run_gate(case):
    result = PR.rerun(case)          # skips / fails on a missing external input like the plain test
    _seen[case["id"]] = result
    if case["id"] in DEPENDS_ON_LOOSENED:
        assert not result["matches"], f"{case['id']} no longer depends on loosened params: remove it from the list"
        return
    assert result["matches"], (f"{case['id']} gives another result with policy params: {result['why']}; "
                               f"rejected={result['rejected']}")


def test_rejected_requests_are_the_recorded_ones():
    if not _seen:
        pytest.skip("the case tests did not run in this session")
    got = {cid: [(r["param"], r["reason"]) for r in res["rejected"]] for cid, res in _seen.items() if res["rejected"]}
    expected = {cid: v for cid, v in REJECTED.items() if cid in _seen}
    assert got == expected


def test_case_notes_would_be_refused_as_params():
    """Cases carry notes among their params ("decision", "threshold_ref"...). The runner
    refuses any name the policy does not know, so they can never reach a gate as params."""
    case = next(c for c in PR.R.CASES if "threshold_ref" in (c.get("params") or {}))
    tighten, facts, unknown = PR.split_params(case["gate"], case["params"])
    assert "threshold_ref" in unknown
    eff = PR.P.load().effective_params(case["gate"], {**tighten, "threshold_ref": case["params"]["threshold_ref"]},
                                       facts)
    assert not eff.ok and "threshold_ref" in eff.not_allowed
