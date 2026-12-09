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


@pytest.mark.parametrize("demo_read, psd_read, typed, status", [
    ("UU JU", "0", "SHOP", "unverified"),          # AS94 Shop 07/12: stylised lettering misread on both sides
    ("OF FL FE", "ER", "OFFERS", "unverified"),
    ("X150", "X15 15", "x150,000", "match"),       # the demo reads the layer's text, the PSD a near misreading
    ("50%", "60%", "+50%", "match"),
    ("PAUSE", "PAWS", "PAWS", "mismatch"),         # read whole on the PSD: the OCR is trusted, the label is wrong
    ("COMPLETED", "OMPLE ETED", "1 / 26 COMPLETED", "match"),
    ("Gold 1 11", "Gold II", "Gold II", "match"),  # roman numerals read as ones
])
def test_a_misread_of_stylised_lettering_proves_no_other_text(monkeypatch, demo_read, psd_read, typed, status):
    import numpy as np

    reads = iter([[demo_read], [psd_read]])
    monkeypatch.setattr(F, "_ocr", lambda arr: next(reads))
    got = F.ocr_check(np.zeros((40, 40, 3)), np.zeros((40, 40, 3)), (5, 5, 30, 30), [typed])
    assert got["status"] == status, got
    if status == "unverified":
        v, reasons, _ = F.judge({"ssim": 0.8, "delta_e": 9.0}, F.thresholds("standard"), {"ocr": got})
        assert v == "review" and not any(r.startswith("OCR_TEXT_MISMATCH") for r in reasons)


def test_nested_components_are_measured_and_a_clean_native_one_goes_to_review():
    """User 08/12 (points 4, 5): components nested in their container are measured one by one (the panel, each
    card in the scroll group, the text in a button), never the `surface` drawing or the scroll wrapper; a
    component drawn natively from a recipe whose structure matches is shown to the user, not blocked, when its
    similarity is low; a wrong colour still blocks."""
    from types import SimpleNamespace as NS

    import numpy as np

    from gui.gates import _fidelity as F
    from gui.gates import _psd_evidence as E

    def L(name, parents, bbox, z, group=False, kind="group"):
        return NS(name=name, parents=parents, bbox=bbox, z=z, is_group=group, kind=kind if group else kind,
                  visible=True, opacity=255, path="/".join(parents + [name]))
    vp = "viewport" + E.WRAPPER_SUFFIX
    layers = [L("panel", [], (10, 10, 170, 110), 1, True),
              L("surface", ["panel"], (10, 10, 170, 110), 2, True), L("face", ["panel", "surface"], (10, 10, 170, 110), 3, kind="shape"),
              L(vp, ["panel"], (20, 20, 160, 100), 4, True),
              L("card#1", ["panel", vp], (30, 25, 70, 95), 5, True),
              L("surface", ["panel", vp, "card#1"], (30, 25, 70, 95), 6, True),
              L("body", ["panel", vp, "card#1", "surface"], (30, 25, 70, 95), 7, kind="shape"),
              L("Claim", ["panel", vp, "card#1"], (37, 77, 63, 85), 8, kind="type")]
    doc = NS(width=200, height=120, canvas=(0, 0, 200, 120), layers=layers)
    boxes = E.component_boxes(doc)
    assert sorted(boxes) == ["panel", f"panel/{vp}/card#1", f"panel/{vp}/card#1/Claim"]
    assert E.native_keys(doc, boxes) == {"panel", f"panel/{vp}/card#1"}

    target = np.zeros((120, 200, 3), np.uint8)
    target[25:95, 30:70] = (253, 202, 1)
    noisy = target.copy()
    noisy[30:90:4, 32:68:4] = (255, 255, 255)                      # AI crumbs the recipe dropped
    clean = target.copy()
    th = F.thresholds("standard")
    key = f"panel/{vp}/card#1"
    nat = E.native_structure(noisy, clean, boxes, {key})
    low = {key: {"ssim": 0.6, "delta_e": 4.0}}
    v = E.component_verdicts(low, th, None, None, native=nat)[key]
    assert v["verdict"] == "review" and any("dựng native" in r for r in v["reasons"]), v
    assert E.component_verdicts(low, th, None, None)[key]["verdict"] == "block"        # not native: blocks
    green = target.copy()
    green[25:95, 30:70] = (46, 186, 28)
    v = E.component_verdicts(low, th, None, None, native=E.native_structure(target, green, boxes, {key}))[key]
    assert v["verdict"] == "block", v


def test_an_approved_framed_assembly_maps_to_its_clean_render_only_when_proven(tmp_path, monkeypatch):
    """Luồng 09/12 shows the assembly with amber frames; PSD QA must measure against the clean render it was
    drawn from (Shop run: the frames were the target), and only when redrawing gives the approved bytes."""
    import hashlib

    from gui.export import reviews as RV
    from gui.psd import qa as PQ

    class Kit:
        def __init__(self, root):
            self.root = root

        def path(self, rel):
            return self.root / rel

        def sha(self, rel):
            return hashlib.sha256(self.path(rel).read_bytes()).hexdigest()

        def read_json_opt(self, rel):
            return report

    from PIL import Image

    (tmp_path / "mockups/render").mkdir(parents=True)
    Image.new("RGB", (40, 30), (90, 60, 200)).save(tmp_path / "mockups/render/L.png")
    kit = Kit(tmp_path)
    report = {"layouts": {"L": {"render": {"path": "mockups/render/L.png", "sha256": kit.sha("mockups/render/L.png")},
                                "needs_review": []}}}
    files = {}
    RV._marked_render(kit, report["layouts"]["L"], "L", "m", files)
    good = {"path": "export/work/sprite_review/x/L/_marked.png", "sha256": hashlib.sha256(files["m"]).hexdigest()}
    assert PQ.clean_of_marked(kit, "L", good) == report["layouts"]["L"]["render"]
    assert PQ.clean_of_marked(kit, "L", {**good, "sha256": "0" * 64}) is None
    assert PQ.clean_of_marked(kit, "L", {"path": "mockups/render/L.png", "sha256": good["sha256"]}) is None


def test_the_clean_render_proof_also_takes_a_gate_kit_handle(tmp_path):
    """Shop run 09/12: delivery.quality_gate passes its own kit handle (no read_json_opt): GATE_ERROR."""
    from gui.psd import qa as PQ

    class GateKit:
        def __init__(self, root):
            self.root = root

    assert PQ.clean_of_marked(GateKit(tmp_path), "L", {"path": "a/L/_marked.png", "sha256": "0" * 64}) is None
