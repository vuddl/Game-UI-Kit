"""Review 3, C2 against the real delivery gate: on a v2 kit the delivery only
passes with a demo the user approved on the review page. The old self-written
records (demos.json, style/approvals/) and anything dropped later count for
nothing. Needs the corpus PSD of case DLV-004 (skipped without it)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

from _ask_helpers import approve_demo, keyhome  # noqa: F401

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "regression"))

import test_regression as T  # noqa: E402
from gui import gates  # noqa: E402
from gui.ask._util import sha256_file  # noqa: E402

CASE = next(c for c in T.CASES if c["id"] == "DLV-004")


def run(kit, spec):
    params = {k: v for k, v in CASE["params"].items() if k != "decision"}
    return gates.get("delivery.quality_gate")({**spec, "path": kit}, params)


def set_target(kit, rel):
    path = kit / "export/psd_report.json"
    rep = json.loads(path.read_text(encoding="utf-8"))
    rep["guns__v2"]["fidelity"]["target"] = {"path": rel, "sha256": sha256_file(kit / rel)}
    rep["guns__v2"]["fidelity"].pop("components", None)
    path.write_text(json.dumps(rep), encoding="utf-8")


def test_c2_on_a_v2_kit(tmp_path, keyhome):
    spec = T.resolve_input(CASE["input"], required=False)       # skips when the corpus is absent
    kit = tmp_path / "kit"
    shutil.copytree(spec["path"], kit)
    assert run(kit, spec).ok                                     # the old kit, as recorded in DLV-004

    (kit / "kit.json").write_text(json.dumps({"schema": "gui.kit/2", "kit_id": "k_c2attack", "project": {},
                                               "created": "2026-12-04T00:00:00Z"}), encoding="utf-8")
    r = run(kit, spec)                                           # same files, now a v2 kit: nothing is signed
    assert not r.ok and "TARGET_NOT_APPROVED" in r.codes

    approve_demo(kit, "guns", "style/concepts/guns__approved.png", layout="guns__v2")
    r = run(kit, spec)
    assert r.ok, (r.codes, r.details)                            # the user approved this demo on the page

    # A1b: a softened render dropped in style/approvals/guns/ and named as the target
    from PIL import Image, ImageFilter
    with Image.open(kit / "export/qa/guns__v2/render.png") as im:
        im.convert("RGB").filter(ImageFilter.GaussianBlur(0.6)).save(kit / "style/approvals/guns/zz_self.png")
    good_report = (kit / "export/psd_report.json").read_text(encoding="utf-8")
    set_target(kit, "style/approvals/guns/zz_self.png")
    r = run(kit, spec)
    assert not r.ok and "TARGET_NOT_APPROVED" in r.codes

    # the same file dropped beside the ledger's own kept copies
    shutil.copy(kit / "style/approvals/guns/zz_self.png",
                kit / "approvals/shown" / (sha256_file(kit / "style/approvals/guns/zz_self.png") + ".png"))
    r = run(kit, spec)
    assert not r.ok and "TARGET_NOT_APPROVED" in r.codes

    # the approved demo itself replaced after the approval
    (kit / "export/psd_report.json").write_text(good_report, encoding="utf-8")
    assert run(kit, spec).ok
    shutil.copy(kit / "style/approvals/guns/zz_self.png", kit / "style/concepts/guns__approved.png")
    set_target(kit, "style/concepts/guns__approved.png")
    r = run(kit, spec)
    assert not r.ok and "TARGET_NOT_APPROVED" in r.codes

    # a rejection on the page withdraws the approval
    approve_demo(kit, "guns", "style/concepts/guns__approved.png", layout="guns__v2", value="reject", note="sai bản")
    r = run(kit, spec)
    assert not r.ok and "TARGET_NOT_APPROVED" in r.codes
