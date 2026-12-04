"""One definition of a valid QA report (review 3, S2/S3).

On every kit used by a regression case of data.export_quality_report,
delivery.quality_gate or delivery.qa_evidence, the three gates must agree:
export_quality_report passes exactly when quality_gate passes (it runs it),
and qa_evidence never passes when quality_gate fails (it runs it too).
Kits with nothing delivered are left out: export_quality_report passes them as
"no export yet" while there is no delivery for quality_gate to judge.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "regression"))

import test_regression as T  # noqa: E402
from gui import gates  # noqa: E402

GATES = ("data.export_quality_report", "delivery.quality_gate", "delivery.qa_evidence")
KIT_CASES = [c for c in T.CASES if c["gate"] in GATES and c["input"].get("kind") == "kit"]


def _thresholds(params: dict) -> tuple[float, float]:
    floor = float(params.get("floor", 0.80))
    review = float(params.get("review_below", params.get("review", 0.95)))
    return floor, review


@pytest.mark.parametrize("case", KIT_CASES, ids=[c["id"] for c in KIT_CASES])
def test_same_verdict(case):
    spec = T.resolve_input(case["input"], case.get("required", False))
    if not Path(spec["path"]).is_dir():
        pytest.skip("not a kit directory")
    floor, review = _thresholds(case.get("params") or {})
    exp = gates.get("data.export_quality_report")(spec, {"floor": floor, "review": review})
    if exp.ok and exp.details.get("note") == "nothing delivered yet":
        pytest.skip("nothing delivered: no delivery for quality_gate to judge")
    qg = gates.get("delivery.quality_gate")(spec, {"floor": floor, "review_below": review})
    qa = gates.get("delivery.qa_evidence")(spec, {"floor": floor, "review_below": review})
    assert exp.ok == qg.ok, f"{case['id']}: export_quality_report {exp.codes} vs quality_gate {qg.codes}"
    assert not (qa.ok and not qg.ok), f"{case['id']}: qa_evidence passes while quality_gate fails {qg.codes}"
    if not qg.ok:
        assert "EXPORT_QA_UNVERIFIED" in exp.codes
        assert "QUALITY_GATE_FAILED" in qa.codes
