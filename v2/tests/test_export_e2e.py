"""Slices 5-6: `export next` from the form to `export done` without Photoshop, on the small
sample kit of _sprite_helpers (two approved screens drawn with PIL, "generated" images drawn
on the key colour). The user fills the form and presses the review buttons over HTTP."""

from __future__ import annotations

import json
from pathlib import Path

from _export_helpers import review_in_process, run
from _sprite_helpers import K, generate_all, hand_in, home_png, next_, pause_png, start, tiny_plan, tiny_png, two_screen_plan

from gui.ask import approvals as AP
from gui.kit import paths
from gui.runner import specs
from gui.runner.run_gate import run_gate
from gui.state import store

HOME, PAUSE = "home__v1", "pause__v1"


def stages_of(kit) -> dict:
    return {n: s["status"] for n, s in store.load(kit)["runs"]["export"]["stages"].items()}


def gate(kit, name, **facts):
    return run_gate(name, {"kind": "kit", "path": kit.root}, facts=facts or None)


def delivered(kit) -> list[str]:
    root = kit.path(paths.DELIVERY_DIR)
    return sorted(f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file())


# ================================================================ the whole run
def test_sprites_png_from_form_to_done(kit, tmp_path, monkeypatch):
    k = K(kit)
    action = start(kit, {"Home.png": home_png(), "Pause.png": pause_png()}, lambda names: two_screen_plan(*names))
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    assert list(plan["targets"]) == [HOME, PAUSE]

    # ---- E6 masters: ONE image request at a time, counted against the approved number (Q3)
    assert (action["action"], action["stage"], action["request"], action["budget"]["left"]) == ("generate", "masters", "s1_1__a1", 2)
    assert action["expect"]["names"] == ["panel_popup", "btn_green", "icon_close", "icon_coin"]
    assert action["expect"]["cells"]["btn_green"]["min_size"] == [260, 56] and "#" in action["key_color"]
    roles = [r["role"] for r in action["references"]]
    # both approved screens + ONE numbered board of the 4 crops (docs note 2: image_gen takes <= 5 images)
    assert roles.count("visual") == 2 and roles.count("function") == 1 and len(roles) <= 5
    assert action["references"][-1]["path"].endswith("/board.png")
    assert "NO text" in action["prompt"] and "pressed or disabled" in action["prompt"]
    assert run("export", "sprites", *k)[1] == 5 and run("export", "assemble", *k)[1] == 5       # no jumping ahead
    demo = kit.path(plan["targets"][PAUSE]["image"])
    payload, code = run("export", "add-image", "--request", "s1_1__a1", "--file", demo, *k)
    assert code == 2 and payload["code"] == "IMAGE_IS_REFERENCE"              # the demo is not a generated image
    payload, code = run("export", "add-image", "--request", "s1_9__a1", "--file", demo, *k)
    assert code == 5 and payload["code"] == "REQUEST_NOT_OPEN"
    payload, code = hand_in(kit, action, tmp_path, variants={"icon_coin": "tint"})
    assert code == 0 and payload["components"] == dict.fromkeys(action["expect"]["names"], "cut")
    # Q3 / B4: read from the signed plan record (2 images + the reserve of 1 per sheet the user approved);
    # the request counted when `generate` handed it out, not again at hand-in
    assert payload["budget"] == {"approved_max": 2, "retry_reserve": 1, "extra_granted": 0, "used": 1, "left": 2}
    payload, code = run("export", "add-image", "--request", "s1_1__a1", "--file", tmp_path / "s1_1__a1.png", *k)
    assert code == 5                                                          # that request is closed
    action = next_(kit)[0]
    assert (action["action"], action["request"]) == ("generate", "s1_2__a1")
    assert action["expect"]["names"] == ["bar_track", "bar_fill", "bar_thumb"]
    assert hand_in(kit, action, tmp_path)[1] == 0
    masters = kit.read_json(paths.MASTERS, "gui.masters/2")["components"]
    assert masters["btn_green"]["size"] == [260, 56] and masters["btn_green"]["request"] == "s1_1__a1"

    # ---- E7 sprites: normalised by the plan, every sprite gate through the runner
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites") and stages_of(kit)["masters"] == "passed"
    payload, code = run("export", "sprites", *k)
    assert code == 0, payload
    assert sorted(payload["passed"]) == sorted(masters) and not payload["blocked"]
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")["elements"]
    assert sorted(manifest) == ["bars/bar_fill", "bars/bar_thumb", "bars/bar_track", "buttons/btn_green",
                                "icons/icon_close", "icons/icon_coin", "panels/panel_popup"]
    btn = manifest["buttons/btn_green"]
    assert btn["height"] == 56 and btn["width"] <= 64 and btn["width"] % 4 == 0            # S2: compact, ends kept
    assert btn["nine_slice"]["status"] == "proposed" and btn["nine_slice"]["approval_id"] is None
    assert btn["nine_slice"]["top"] == 0 and btn["nine_slice"]["left"] >= 14
    assert btn["nine_slice"]["preview_sizes"] == {"min": [160, 56], "max": [260, 56]}
    assert all(kit.path(p).is_file() for p in btn["nine_slice"]["preview"].values())
    assert (manifest["icons/icon_coin"]["width"], manifest["icons/icon_coin"]["height"]) == (40, 40)
    assert manifest["bars/bar_thumb"]["role"] == "slider_thumb" and "nine_slice" not in manifest["icons/icon_coin"]
    qa = kit.read_json(paths.SPRITE_QA, "gui.sprite_qa/2")
    for cid, row in qa["components"].items():
        # the 7 file gates, + sprite.key_spill (A4: every master here was cut from a key background)
        # + sprite.nineslice_roundtrip for a 9-slice (A3)
        extra = {"sprite.key_spill"} | ({"sprite.nineslice_roundtrip"} if row.get("stretch_axes") else set())
        # revision (M9, user 05/12): + sprite.layer_whole for a component the plan draws under another one
        extra |= {"sprite.layer_whole"} & set(row["gates"])
        assert row["verdict"] == "pass" and set(row["gates"]) - set(specs.FILE_GATES) == extra, cid
        assert len(row["gates"]) == 7 + len(extra) and all(g["ok"] for g in row["gates"].values()), cid
    assert all(g["ok"] for g in qa["set"].values()) and len(qa["set"]) == 3
    names = [f.stem for f in kit.root.rglob("*.png")]
    assert not [n for n in names if n.endswith(("_pressed", "_disabled"))]                 # K3 / M4: nothing derived

    # ---- E8 (Luồng 09/12): a 9-slice the plan stretches and the round trip proved is approved by the
    # machine (approval_id "auto"); one it could not prove (here: bar_fill, made so) is answered on the
    # sprite page, after assemble drew the proposal (S1 holds for the delivery either way)
    assert gate(kit, "sprite.nineslice_approved").codes == ["NINESLICE_NOT_APPROVED"]
    from gui.export import reviews as RV

    proved = RV.nine_auto
    monkeypatch.setattr(RV, "nine_auto", lambda *a, **kw: {k: v for k, v in proved(*a, **kw).items()
                                                             if k != "bars/bar_fill"})
    assert sorted(proved(kit, store.load(kit)["runs"]["export"])) == [
        "bars/bar_fill", "bars/bar_track", "buttons/btn_green", "panels/panel_popup"]
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "assemble"), action
    assert len(action["auto_passed"]) == 1 and action["auto_passed"][0].startswith("9-slice: 3 component")
    st = store.load(kit)["runs"]["export"]
    assert st["nine_merged"] and st["stages"]["nineslice_review"]["status"] == "skipped"
    assert st["stages"]["nineslice_review"]["merged_into"] == "sprite_review"
    auto = kit.read_json(paths.MANIFEST)["elements"]["buttons/btn_green"]["nine_slice"]
    assert (auto["status"], auto["approval_id"]) == ("approved", "auto")
    assert kit.read_json(paths.NINESLICE_REVIEW)["elements"]["buttons/btn_green"]["by"] == "auto"

    # ---- E9 assemble: the popup over parent x 0.2, measured per component against the demo
    payload, code = run("export", "assemble", *k)
    assert code == 0, payload
    assert payload["layouts"][PAUSE]["blocked"] == [] and payload["needs_review"] == ["icon_coin"]
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    pause = report["layouts"][PAUSE]
    assert pause["background"]["kind"] == "backdrop" and pause["background"]["dim_opacity"] == 0.8
    assert pause["background"]["parent"]["sha256"] == plan["targets"][HOME]["sha256"]
    assert {g["gate"]: g["ok"] for g in pause["gates"]} == {"composite.popup_backdrop": True, "composite.region_fidelity": True}
    assert report["layouts"][HOME]["background"]["kind"] == "flat"
    assert report["components"]["icon_coin"]["verdict"] == "review" and report["components"]["btn_green"]["verdict"] == "pass"
    assert pause["components"]["btn_green"]["regions"].keys() == {"btn_green#1", "btn_green#2"}
    layout = kit.read_json(f"mockups/{PAUSE}.json", "gui.layout/2")
    modes = {i["name"]: i["mode"] for i in layout["items"]}
    assert modes["btn_green#1"] == "nine" and modes["bar_fill"] == "nine" and modes["icon_close"] == "fit"
    assert [t["text"] for t in layout["texts"]] == ["RESUME", "QUIT", "PAUSED"]
    assert run("export", "package", *k)[1] == 5

    # ---- E10 sprite review, with the 9-slices on the same page
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "sprite_review")
    assert action["needs_review"] == {HOME: ["icon_coin"], PAUSE: ["icon_coin"]}
    assert action["nineslice"] == ["bars/bar_fill"]
    forged = kit.read_json(paths.MANIFEST)
    for e in forged["elements"].values():                                     # "approved" typed into the manifest
        if e.get("nine_slice"):
            e["nine_slice"]["status"] = "approved"
    kit.write_json(paths.MANIFEST, forged)
    assert next_(kit)[0]["action"] in ("run", "ask_review") and run("export", "package", *k)[1] == 5
    if next_(kit)[0]["action"] == "run":                                     # the manifest changed: assemble again
        assert run("export", "assemble", *k)[1] == 0
    spec, _ = review_in_process(kit, "sprite_review", only={"9-slice · bar_fill": ("reject", "thanh này không co giãn")})
    titles = [i["title"] for i in spec["items"]]
    assert titles[0] == "Bảng sprite (7 sprite)" and sum(t.startswith("9-slice · ") for t in titles) == 1
    nine = next(i for i in spec["items"] if i["title"] == "9-slice · bar_fill")
    # demo, compact sprite, min, max + (B14) the corner of the max size enlarged
    assert [i["role"] for i in nine["images"]] == ["demo"] + ["build"] * 4 and nine["reject_label"] == "Không dùng 9-slice"
    looks = [i for i in spec["items"] if i.get("group") == "look"]
    assert [i["title"] for i in looks] == ["icon_coin · màn home", "icon_coin · màn pause"]
    assert [i["role"] for i in looks[0]["images"]] == ["demo", "build"] and "SSIM" in looks[0]["verdict"]
    assert len(spec["items"]) == 1 + 1 + 2 + 2
    action, code = next_(kit)                                                 # the refused one becomes a fixed sprite
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites")
    # what the user typed next to "Không dùng 9-slice" goes with the action, word for word (real run 05/12)
    assert action["user_notes"] == ['bar_fill (9-slice, người dùng chọn "Không dùng 9-slice"): thanh này không co giãn']
    assert action["user_notes_from"][0]["component"] == "bar_fill" and action["message"].startswith("NGƯỜI DÙNG ĐÃ GHI CHÚ")
    assert run("export", "sprites", *k)[1] == 0
    manifest = kit.read_json(paths.MANIFEST)["elements"]
    assert "nine_slice" not in manifest["bars/bar_fill"] and manifest["bars/bar_fill"]["width"] == 120
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "assemble"), action
    assert run("export", "assemble", *k)[1] == 0

    # ---- a self-declared review opens nothing (review 3, S4)
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "sprite_review")
    assert "nineslice" not in action                                          # the 3 kept 9-slices are answered
    fake = {"schema": "gui.sprite_quality/2", "run_id": plan["run_id"], "visual_reviewed": True, "elements": {
        key: {"pixel_sha256": kit.sha(e["file"]), "visual_reviewed": True,
              "visual_review": {"preview": {"path": e["file"], "sha256": kit.sha(e["file"])}, "reviewed_at": "x"}}
        for key, e in manifest.items()}}
    kit.write_json(paths.SPRITE_REPORT, fake)
    assert run("export", "package", *k)[1] == 5 and next_(kit)[0]["action"] == "ask_review"
    # review 4, A1 (c3 B2): the state edited by hand to say "sprite_review passed", with a matching
    # output sha and an approval id of another kind: `next` puts the stage back, package refuses
    from gui.state import stages as S

    state = json.loads(kit.path(".gui/state.json").read_text(encoding="utf-8"))
    r = state["runs"]["export"]
    out = [{"path": paths.SPRITE_REPORT, "sha256": kit.sha(paths.SPRITE_REPORT)}]
    r["stages"]["sprite_review"] = {"status": "passed", "at": "2026-12-04T19:00:00Z", "inputs": [],
                                    "inputs_sha": S.inputs_sha([]), "outputs": out,
                                    "approvals": [next(x["id"] for x in AP.verify_ledger(kit.root)["records"]
                                                       if x["kind"] == "production_plan")]}
    for n in ("psd_build", "psd_qa", "psd_review"):
        r["stages"][n] = {"status": "skipped", "reason": "x", "at": "2026-12-04T19:00:00Z"}
    r["stage"] = "package"
    kit.path(".gui/state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    assert "REVIEW_NOT_SIGNED" in gate(kit, "flow.state_consistent").codes
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "sprite_review"), action
    assert stages_of(kit)["sprite_review"] == "running" and gate(kit, "flow.state_consistent").ok
    spec, _ = review_in_process(kit, "sprite_review")
    # Luồng (08/12): only what changed is asked again: the table (bar_fill is a new sprite); icon_coin on
    # both screens and both screens (bar_fill draws the same as a fixed sprite) keep the answer given for
    # the same pixels
    assert [i["title"] for i in spec["items"]] == ["Bảng sprite (7 sprite)"]
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "package"), action
    st = stages_of(kit)
    assert st["sprite_review"] == "passed" and {st[n] for n in ("psd_build", "psd_qa", "psd_review")} == {"skipped"}
    manifest = kit.read_json(paths.MANIFEST)["elements"]
    assert manifest["buttons/btn_green"]["nine_slice"]["status"] == "approved"
    assert gate(kit, "sprite.nineslice_approved").ok
    quality = kit.read_json(paths.SPRITE_REPORT, "gui.sprite_quality/2")
    review = quality["elements"]["icons/icon_coin"]["visual_review"]
    assert review["approval_id"] == quality["approval_id"] and review["preview"]["path"].startswith("export/work/sprite_review/")

    # ---- E14 package: only what was asked (Đ4: no assembled image), listed file by file
    # an earlier run's delivery is moved to export/archive, not asked about and not deleted
    kit.path(f"{paths.DELIVERY_DIR}/UI/old.png").parent.mkdir(parents=True, exist_ok=True)
    kit.path(f"{paths.DELIVERY_DIR}/UI/old.png").write_bytes(b"old")
    kit.write_json(paths.DELIVERY_REPORT, {"run_id": "exp_old"})
    payload, code = run("export", "package", *k)
    assert code == 0, payload
    assert payload["archived"] == {"run_id": "exp_old", "folder": "export/archive/exp_old", "files": 1}
    assert kit.path("export/archive/exp_old/delivery/UI/old.png").read_bytes() == b"old"
    assert kit.read_json("export/archive/exp_old/delivery_report.json")["run_id"] == "exp_old"
    assert all(g["ok"] for g in payload["gates"]) and {g["gate"] for g in payload["gates"]} >= {
        "delivery.quality_gate", "delivery.qa_evidence", "sprite.visual_review_signed", "data.approval_signed"}
    assert delivered(kit) == ["UI/Base/buttons/btn_green.png", "UI/Base/icons/icon_coin.png", "UI/manifest.json",
                              "UI/pause/bars/bar_fill.png", "UI/pause/bars/bar_thumb.png", "UI/pause/bars/bar_track.png",
                              "UI/pause/icons/icon_close.png", "UI/pause/panels/panel_popup.png"]
    rep = kit.read_json(paths.DELIVERY_REPORT, "gui.delivery_report/2")
    assert sorted(f["path"] for f in rep["files"]) == [f"{paths.DELIVERY_DIR}/{f}" for f in delivered(kit)]
    assert rep["formats"] == ["sprites_png"] and rep["not_delivered"] == [] and rep["image_gen_used"] == 2
    assert rep["resources"]["buttons/btn_green"]["nine_slice"]["left"] >= 14 and rep["resources"]["bars/bar_fill"]["nine_slice"] is None
    assert rep["reviewed_by_user"] == {HOME: ["icon_coin"], PAUSE: ["icon_coin"]}
    ledger = {r["id"]: r["kind"] for r in AP.verify_ledger(kit.root)["records"]}
    # the machine-approved 9-slices stand on no signed record; they are listed as such (Luồng 09/12)
    assert sorted({ledger[a] for a in rep["approvals_used"]}) == ["export_brief", "export_source",
                                                                    "production_plan", "sprite_review"]
    assert rep["auto_approved"] == {"plan": None, "nine_slice": ["bars/bar_track", "buttons/btn_green", "panels/panel_popup"]}
    assert rep["image_gen"]["approved_max"] == 2 and rep["image_gen"]["retry_reserve"] == 1
    assert [d["element"] for d in rep["nine_slice_declined"]] == ["bars/bar_fill"]
    shipped = kit.read_json(f"{paths.DELIVERY_DIR}/UI/manifest.json")["elements"]
    assert shipped["buttons/btn_green"]["file"] == "Base/buttons/btn_green.png" and shipped["bars/bar_thumb"]["role"] == "slider_thumb"

    # ---- E15 report, then done only while the delivery on disk still passes
    action, code = next_(kit)
    assert (code, action["action"]) == (0, "done") and stages_of(kit)["report"] == "passed"
    text = kit.path(paths.REPORT_TEXT).read_text(encoding="utf-8")
    assert "Chỉ sprite PNG" in text and "Không kèm ảnh ghép" in text and "mọi màn trong form đều được giao" in text
    assert all(a in text for a in rep["approvals_used"])
    stray = kit.path(f"{paths.DELIVERY_DIR}/UI/pause/icons/icon_extra.png")
    stray.write_bytes(kit.path("elements/icons/icon_close.png").read_bytes())
    payload, code = run("export", "done", *k)
    assert code == 2 and "UNLISTED_DELIVERY_FILE" in payload["codes"]          # a delivered file nobody listed
    stray.unlink()
    good = kit.path(paths.SPRITE_REPORT).read_bytes()
    kit.write_json(paths.SPRITE_REPORT, fake)                                  # S4: the review typed in by hand
    assert gate(kit, "sprite.visual_review_signed").codes == ["VISUAL_REVIEW_UNSIGNED"]
    assert "SPRITE_QA_FAILED" in gate(kit, "delivery.quality_gate").codes
    for key, e in fake["elements"].items():                                    # ... pointing at an approval of something else
        e["visual_review"].update(approval_id=rep["approvals_used"][0], reviewed_at="2026-12-05T00:00:00Z")
    kit.write_json(paths.SPRITE_REPORT, fake)
    assert gate(kit, "sprite.visual_review_signed").codes == ["VISUAL_REVIEW_NOT_APPROVED"]
    payload, code = run("export", "done", *k)
    assert code == 2 and payload["code"] in ("DELIVERY_NOT_VERIFIED", "STATE_GATE_BLOCKED", "STAGE_NOT_PASSED")
    kit.path(paths.SPRITE_REPORT).write_bytes(good)
    assert gate(kit, "sprite.visual_review_signed").ok
    payload, code = run("export", "done", *k)
    assert code == 0 and payload["status"] == "DONE", payload
    for name in store.FLOW_GATES:
        assert run_gate(name, {"kind": "kit", "path": kit.root}).ok
    # small items: the delivery digest is kept at done, so an edit after it is visible to info and doctor
    assert store.load(kit)["runs"]["export"]["delivered"]["tree_sha256"]
    info, _ = run("info", *k)
    assert info["runs"]["export"]["delivery_changed_after_done"] is None
    shipped_png = kit.path(f"{paths.DELIVERY_DIR}/UI/Base/icons/icon_coin.png")
    shipped_png.write_bytes(shipped_png.read_bytes() + b"x")
    info, _ = run("info", *k)
    assert info["runs"]["export"]["delivery_changed_after_done"]["changed"] == [
        f"{paths.DELIVERY_DIR}/UI/Base/icons/icon_coin.png"]
    doctor, code = run("kit", "doctor", *k)
    assert any("export/delivery" in p for p in doctor["problems"])
