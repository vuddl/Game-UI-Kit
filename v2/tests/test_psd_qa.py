"""Slice P4 (PSD plan 06/12): evidence book, edit trials, QA against the approved assembled screen."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from gui.gates import _cut_edges as CE
from gui.gates import _fidelity as F
from gui.runner import evidence as EV
from gui.state import store

FX = Path("C:/Users/lanhl/.codex/game-ui-kit/tests/fixtures-v2/as94_pause_v2_build/pause__v1.psd")


def _write(kit, rel, data=b"x"):
    store.update(kit, lambda tx: tx.write_bytes(rel, data), "test", "export")


def test_the_evidence_book_signs_chains_and_notices_edits_and_cuts(kit):
    _write(kit, "export/work/a.psd", b"psd")
    _write(kit, "export/work/a.png", b"png")
    recs = []
    for kind in ("ps_build", "ps_render"):
        store.update(kit, lambda tx, k=kind: recs.append(EV.append(kit, tx, k, "l1", {"photoshop": "x"},
                                                                     ["export/work/a.psd"], ["export/work/a.png"],
                                                                     {}, "t0")), "test", "export")
    v = EV.verify(kit)
    assert v["ok"] and list(v["records"]) == ["ev_0001", "ev_0002"]
    assert EV.produced(v["records"], "export/work/a.png", kit.sha("export/work/a.png")) == "ev_0001"
    assert EV.produced(v["records"], "export/work/a.png", "0" * 64) is None
    p = kit.path(EV.PATH)
    lines = p.read_text(encoding="utf-8").splitlines()
    forged = json.loads(lines[1])
    forged["outputs"][0]["sha256"] = "f" * 64
    p.write_text(lines[0] + "\n" + json.dumps(forged) + "\n", encoding="utf-8")
    assert "EVIDENCE_SIGNATURE_INVALID" in EV.verify(kit)["codes"]
    p.write_text(lines[0] + "\n", encoding="utf-8")                          # the last line cut off
    assert EV.verify(kit)["codes"] == ["EVIDENCE_TRUNCATED"]


def test_cut_runs_inside_live_text_are_not_crops():
    cuts = {"btn": [{"orientation": "vertical", "at": 50, "span": [10, 30]},
                    {"orientation": "horizontal", "at": 80, "span": [0, 90]}]}
    keep, dropped = CE.outside_live_text(cuts, [[40, 5, 70, 35]])
    assert keep == {"btn": [cuts["btn"][1]]} and dropped == {"btn": [cuts["btn"][0]]}


def test_a_component_of_live_text_is_judged_by_its_words_not_its_font():
    th = F.thresholds("standard")
    bad_pixels = {"ssim": 0.40, "delta_e": 16.0}
    v, reasons, _ = F.judge(bad_pixels, th, {"ocr": {"status": "match"}})
    assert v == "review" and "does not block" in reasons[0]                  # user 06/12: the font is the script's
    v, reasons, _ = F.judge(bad_pixels, th, {"ocr": {"status": "mismatch", "demo_read": "PAUSE", "typed": "PAWS"}})
    assert v == "block" and reasons[0].startswith("OCR_TEXT_MISMATCH")
    assert F.judge(bad_pixels, th, None)[0] == "block"                         # not text: M1 as decided


@pytest.mark.skipif(not FX.is_file(), reason="fixture PSD of the real AS94 Pause build not on this machine")
def test_trial_kinds_are_waived_only_when_the_psd_has_nothing_to_try():
    from gui.gates import _psd_delivery as P
    from gui.gates import _psd_doc as D
    from gui.psd import qa as Q

    assert P.trial_objects(D.load(FX)) == {"text"}           # this build has no recipe shapes: fill is waived (Đ3)
    trials = Q.choose_trials(FX)
    assert [t["kind"] for t in trials] == ["text"] and trials[0]["text"] == Q.TRIAL_TEXT


@pytest.mark.photoshop
def test_a_real_photoshop_qa_is_measured_against_the_approved_assembled_screen(kit, tmp_path, photoshop_exe):
    from _export_helpers import review_in_process
    from _sprite_helpers import next_
    from test_psd_build import assembled

    from gui.psd import build as B
    from gui.psd import photoshop as PS
    from gui.psd import qa as Q

    layout = assembled(kit, tmp_path)
    selected = PS.inspect_photoshop(str(photoshop_exe))
    assert Q.qa_layout(kit, layout, selected)["code"] == "PSD_NOT_BUILT"
    assert B.build_layout(kit, layout, selected, timeout=600)["photoshop"]["ok"]
    assert Q.qa_layout(kit, layout, selected)["code"] == "PSD_TARGET_NOT_APPROVED"   # no approved screen yet
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review")                                   # the user approves the screen
    out = Q.qa_layout(kit, layout, selected, timeout=600)
    # the target is the approved assembled screen, and the gate accepts it as approved. (The verdicts of
    # this tiny kit are not asserted: its noise sprites scaled by odd factors re-render a little
    # differently from the stored composite; the real AS94 Pause build is the fidelity check, 06/12.)
    assert out["target"]["path"].startswith("mockups/render/")
    assert out["gate_details_fidelity"]["target_approved"] is True
    assert [t["kind"] for t in out["trials"]] == ["fill", "text"] or out["trials"] == []
    assert out["evidence_ids"] and EV.verify(kit)["ok"]
    kinds = [EV.verify(kit)["records"][i]["kind"] for i in out["evidence_ids"]]
    assert kinds[0] == "ps_render" and all(k.startswith("ps_trial_") for k in kinds[1:])
    report = kit.read_json(Q.REPORT)[layout]
    assert report["fidelity"]["target"] == out["target"] and report["psd_sha256"] == kit.sha(f"{B.work_dir(layout)}/{layout}.psd")
