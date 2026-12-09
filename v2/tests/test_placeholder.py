"""S5 (user, 05/12): an ad slot drawn on the demo ("MREC AD / 300 x 250 dp") is NOT exported.

The plan declares it in `placeholders` (kind "ad"). It is never generated, has no master and no
sprite; coverage counts its box as claimed; the assembled screen leaves it empty and the fidelity
gate leaves its box out; the plan page, the sprite page and the final report name it. It cannot be
used to get round a real component (PLACEHOLDER_OVERLAPS_COMPONENT, coverage, the signed plan page).
The other half of the same real run: what the user types when refusing on a review page reaches
the model with the next action, word for word.
"""

from __future__ import annotations

import copy
import io
import json

import pytest

from _export_helpers import review_in_process, run, write_draft
from _sprite_helpers import K, _comp, _text, generate_all, next_, shape, start

from gui.export import plan as PL
from gui.export import reviews
from gui.gates import _sprite_util as U
from gui.kit import paths
from gui.policy import policy as P
from gui.runner.run_gate import run_gate

W, H = 400, 600
GROUND = (46, 52, 70)
PANEL = [20, 10, 360, 332]
AD = [60, 90, 280, 200]                 # the white plate of the ad slot, inside the panel
COIN = [60, 400, 40, 40]
BUTTON = [140, 480, 120, 56]
CAPTIONS = [{"box": [110, 150, 180, 40], "text": "MREC AD", "color": "#666666"},
            {"box": [130, 205, 140, 26], "text": "300 x 250 dp", "color": "#888888"}]
NOTE = "riêng các demo về ads không cần phải xuất"


def ad_png(with_ad: bool = True) -> bytes:
    """A 400x600 screen: a panel that holds an ad slot (white plate, two captions), a coin, a button."""
    from PIL import Image, ImageDraw

    im = Image.new("RGBA", (W, H), GROUND + (255,))
    im.alpha_composite(shape("panel_popup", PANEL[2], PANEL[3]), (PANEL[0], PANEL[1]))
    if with_ad:
        ImageDraw.Draw(im).rectangle([AD[0], AD[1], AD[0] + AD[2] - 1, AD[1] + AD[3] - 1], fill=(255, 255, 255, 255))
        for c in CAPTIONS:
            _text(im, c["text"], c["box"], c["color"])
    im.alpha_composite(shape("icon_coin", COIN[2], COIN[3]), (COIN[0], COIN[1]))
    im.alpha_composite(shape("btn_green", BUTTON[2], BUTTON[3]), (BUTTON[0], BUTTON[1]))
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def ad_plan(layout: str, placeholder: bool = True) -> dict:
    comps = {
        "panel_popup": _comp("panel", "panels", ["frame", "surface"], [{"layout": layout, "box": PANEL}], PANEL[2:]),
        "icon_coin": _comp("icon", "icons", ["icon"], [{"layout": layout, "box": COIN}], COIN[2:]),
        "btn_green": _comp("button", "buttons", ["frame", "surface"], [{"layout": layout, "box": BUTTON}], BUTTON[2:]),
    }
    plan = {"components": comps, "texts": [], "sheets": {"s1": {"components": list(comps), "image_gen": 1}},
            "image_gen_total": 1}
    if placeholder:
        plan["placeholders"] = [{"layout": layout, "box": AD, "kind": "ad", "note": "MREC 300 x 250 dp"}]
    return plan


def _to_plan(kit) -> dict:
    """begin -> form -> prepare. -> the `author` action."""
    from _export_helpers import send_form_in_process

    k = K(kit)
    assert run("export", "begin", *k)[1] == 0
    send_form_in_process(kit, {"Ad.png": ad_png()}, formats=("ui_kit",))
    assert next_(kit)[0]["action"] == "run"
    assert run("export", "prepare", *k)[1] == 0
    action, code = next_(kit)
    assert (code, action["action"]) == (4, "author"), action
    return action


def _submit(kit, plan: dict):
    return run("export", "plan", "--from", write_draft(kit, plan), *K(kit))


# ------------------------------------------------------------------ the plan

def test_the_author_action_suggests_the_slot_and_the_gate_accepts_it_only_as_declared(kit):
    action = _to_plan(kit)
    layout = action["targets"][0]["layout"]
    # a hint, not a decision: where OCR reads the caption of an ad slot, with the flat plate around it
    hint = action["placeholder_hints"][0]
    assert (hint["layout"], hint["kind"]) == (layout, "ad") and hint["box"] == AD, hint
    assert any("MREC" in w.upper() for w in hint["words"]) and "placeholders" in hint["hint"]
    assert "placeholders" in action["fields"] and any("placeholders" in r for r in action["rules"])

    # left out of the plan altogether: the plate and its captions are visible UI nobody claims
    payload, code = _submit(kit, ad_plan(layout, placeholder=False))
    assert code == 2 and "PLAN_COVERAGE_LOW" in payload["codes"], payload

    # a closed list of kinds, a box on the canvas, a list
    for bad in ([{"layout": layout, "box": AD, "kind": "decor"}], [{"layout": layout, "box": AD}],
                [{"layout": "nope", "box": AD, "kind": "ad"}], [{"layout": layout, "box": [300, 90, 280, 200], "kind": "ad"}],
                [{"layout": layout, "box": AD, "kind": "ad", "note": 5}], {"layout": layout, "box": AD, "kind": "ad"}):
        plan = ad_plan(layout)
        plan["placeholders"] = bad
        payload, code = _submit(kit, plan)
        assert code == 2 and "PLACEHOLDER_INVALID" in payload["codes"], (bad, payload)

    # not a way round a real component: it may not cover the coin, nor hold a planned text
    plan = ad_plan(layout)
    plan["placeholders"][0]["box"] = [40, 380, 100, 80]
    payload, code = _submit(kit, plan)
    over = next(p for p in payload["problems"] if p["code"] == "PLACEHOLDER_OVERLAPS_COMPONENT")
    assert code == 2 and over["overlaps"] == ["icon_coin"] and "icon_coin" in over["message"], payload
    plan = ad_plan(layout)
    plan["texts"] = [{"layout": layout, **CAPTIONS[0]}]
    payload, code = _submit(kit, plan)
    over = next(p for p in payload["problems"] if p["code"] == "PLACEHOLDER_OVERLAPS_COMPONENT")
    assert code == 2 and over["overlaps"] == ['texts[0] "MREC AD"'], payload
    plan = ad_plan(layout)
    plan["placeholders"].append({"layout": layout, "box": [80, 100, 200, 150], "kind": "ad"})
    assert "PLACEHOLDER_OVERLAPS_COMPONENT" in _submit(kit, plan)[0]["codes"]

    # declared: the panel that HOLDS the slot is not "covered" by it; coverage counts the slot as claimed
    payload, code = _submit(kit, ad_plan(layout))
    assert code == 0, payload
    assert payload["summary"]["placeholders"] == 1 and "placeholder_hints" not in payload
    doc = kit.read_json(paths.PLAN, "gui.plan/2")
    assert doc["placeholders"] == [{"layout": layout, "box": AD, "kind": "ad", "note": "MREC 300 x 250 dp"}]
    gate = run_gate("data.component_plan", {"kind": "kit", "path": kit.root})
    assert gate.ok and gate.details["placeholders"] == [{"layout": layout, "box": [float(v) for v in AD], "kind": "ad"}]

    # the plan page shows it, hatched, as NOT exported; the user signs the plan with it
    spec = reviews.build(kit.root, "plan_review")
    screen = spec["items"][1]
    assert "Vùng giữ chỗ KHÔNG xuất: 1 (vùng giữ chỗ quảng cáo trên màn ad)" in spec["items"][0]["text"]
    # Luồng 09/12: no coordinates for the user, the hatched picture shows where it is
    assert "Vùng giữ chỗ quảng cáo (gạch chéo trên ảnh): KHÔNG xuất" in screen["text"] and str(AD) not in screen["text"]
    assert "MREC 300 x 250 dp" in screen["text"] and "CẢNH BÁO" not in screen["text"] and "Gợi ý" not in screen["text"]
    assert [i["label"] for i in screen["images"] if i["role"] == "demo"][-1] == "vùng giữ chỗ quảng cáo — KHÔNG xuất"
    assert screen["placeholders"][0]["kind"] == "ad" and "placeholder_warning" not in screen


def test_policy_holds_the_kinds_and_the_new_numbers_are_unconfirmed():
    pol = P.load()
    kinds = pol.entries("data.component_plan")["placeholder_kinds"]
    assert (kinds["value"], kinds["rule"], kinds["status"], kinds["decision"]) == (["ad"], "subset", "decided", "S5")
    eff = pol.effective_params("data.component_plan", {"placeholder_kinds": ["ad", "decor"]})
    assert eff.params["placeholder_kinds"] == ["ad"] and eff.rejected[0]["reason"] == "loosen"   # never widened by a request
    assert pol.entries("data.component_plan")["placeholder_overlap_max_ratio"]["status"] == "unconfirmed"
    for name in ("plan.placeholder_area_warn_ratio", "plan.placeholder_hint_patterns"):
        assert pol.data["runner"][name]["status"] == "unconfirmed"
    for gate in ("sprite.baked_text", "sprite.composite_parts"):
        e = pol.entries(gate)["shape_char_min_conf"]
        assert (e["rule"], e["status"]) == ("detect_down", "unconfirmed")
    # the thresholds the user has not settled yet were not touched (item 3 of the 05/12 round)
    assert pol.runner("normalize.aspect_snap_ratio") == 0.02
    assert pol.value("sprite.optimal_size", "placement_tolerance") == 0.02


def test_a_large_placeholder_is_flagged_on_the_plan_page_and_a_planned_ad_plate_is_pointed_out(kit):
    action = _to_plan(kit)
    layout = action["targets"][0]["layout"]
    # the model planned the ad plate as a component (what the real run did): the page tells the user
    plan = ad_plan(layout, placeholder=False)
    plan["components"]["panel_ad"] = {**_comp("background_ui", "backgrounds", ["background"],
                                              [{"layout": layout, "box": AD}], AD[2:]), "construction": "shape"}
    plan["components"]["panel_ad"]["master"] = {"kind": "crop_clean", "layout": layout}
    plan["texts"] = [{"layout": layout, **c} for c in CAPTIONS]
    payload, code = _submit(kit, plan)
    assert code == 0, payload
    hint = payload["placeholder_hints"][0]
    assert hint["components"] == ["panel_ad"] and "bỏ khỏi plan: panel_ad" in hint["hint"]
    screen = reviews.build(kit.root, "plan_review")["items"][1]
    assert "Máy đọc thấy chữ quảng cáo" in screen["text"] and "panel_ad" in screen["text"]

    # a placeholder over most of the screen passes the gate only when nothing real is under it; the page warns
    wide = {"components": {"icon_coin": _comp("icon", "icons", ["icon"], [{"layout": layout, "box": COIN}], COIN[2:]),
                           "btn_green": _comp("button", "buttons", ["frame", "surface"],
                                              [{"layout": layout, "box": BUTTON}], BUTTON[2:])},
            "texts": [], "sheets": {"s1": {"components": ["icon_coin", "btn_green"], "image_gen": 1}}, "image_gen_total": 1,
            "placeholders": [{"layout": layout, "box": [0, 0, 400, 380], "kind": "ad"}]}
    payload, code = _submit(kit, wide)
    assert code == 0, payload
    screen = reviews.build(kit.root, "plan_review")["items"][1]
    assert screen["placeholder_warning"].startswith("CẢNH BÁO: vùng giữ chỗ chiếm 63% diện tích màn")
    assert screen["placeholder_warning"] in screen["text"]


# -------------------------------------------------------- production and delivery

def test_the_slot_is_never_generated_assembled_or_delivered_and_the_report_lists_it(kit, tmp_path):
    k = K(kit)
    action = start(kit, {"Ad.png": ad_png()}, lambda names: ad_plan(names[0]), formats=("ui_kit",))
    layout = "ad__v1"
    assert action["action"] == "generate" and action["expect"]["names"] == ["panel_popup", "icon_coin", "btn_green"]
    assert "MREC" not in action["prompt"]
    action = generate_all(kit, action, tmp_path)
    assert (action["action"], action["stage"]) == ("run", "sprites"), action
    assert run("export", "sprites", *k)[1] == 0
    assert sorted(kit.read_json(paths.MANIFEST)["elements"]) == ["buttons/btn_green", "icons/icon_coin", "panels/panel_popup"]
    assert kit.read_json(paths.MASTERS)["components"].keys() == {"panel_popup", "icon_coin", "btn_green"}
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "assemble"), action
    payload, code = run("export", "assemble", *k)
    assert code == 0, payload
    assert payload["layouts"][layout]["blocked"] == []

    # the layout lists the slot, no item and no text stand for it, and nothing is drawn there
    doc = kit.read_json(f"{paths.MOCKUPS_DIR}/{layout}.json", "gui.layout/2")
    slot = {"name": "placeholder_1", "kind": "ad", "box": [float(v) for v in AD], "note": "MREC 300 x 250 dp"}
    assert doc["placeholders"] == [slot] and doc["texts"] == []
    assert sorted(i["component"] for i in doc["items"]) == ["btn_green", "icon_coin", "panel_popup"]
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    row = report["layouts"][layout]
    assert row["placeholders"] == [slot] and sorted(row["regions"]) == ["btn_green", "icon_coin", "panel_popup"]
    from PIL import Image

    with Image.open(kit.path(row["render"]["path"])) as im:
        assert im.convert("RGB").getpixel((AD[0] + 20, AD[1] + 20)) == (240, 228, 205)     # the panel, not a white plate

    # the panel that holds the slot is judged WITHOUT it: the same render with the slot not declared is blocked
    spec = {"kind": "pair", "path": [kit.path(row["render"]["path"]), kit.path(row["target"]["path"])], "layout": layout,
            "context": {"layout": kit.path(f"{paths.MOCKUPS_DIR}/{layout}.json"), "brief": kit.path(paths.BRIEF_EXPORT)}}
    held = run_gate("composite.region_fidelity", spec)
    assert held.ok and held.details["region_verdicts"]["panel_popup"]["verdict"] in ("pass", "review"), held.details
    assert held.details["regions"]["panel_popup"]["visible_share"] < 0.6
    bare = tmp_path / "no_placeholder.json"
    bare.write_text(json.dumps({k_: v for k_, v in doc.items() if k_ != "placeholders"}), encoding="utf-8")
    undeclared = run_gate("composite.region_fidelity", {**spec, "context": {**spec["context"], "layout": bare}})
    # revision (M8, user 05/12 "đủ giống, đưa tôi xem"): the panel was GENERATED, so the difference is shown to
    # the user (review, REGION_SHOWN_TO_USER) instead of blocked; a master that was not generated is blocked as before
    assert undeclared.details["region_verdicts"]["panel_popup"]["verdict"] == "review"
    assert undeclared.details["shown_to_user"]["panel_popup"] and undeclared.ok
    cut = tmp_path / "no_placeholder_not_generated.json"
    cut.write_text(json.dumps({**{k_: v for k_, v in doc.items() if k_ not in ("placeholders", "items")},
                               "items": [{k_: v for k_, v in i.items() if k_ != "master_kind"} for i in doc["items"]]}),
                   encoding="utf-8")
    undeclared = run_gate("composite.region_fidelity", {**spec, "context": {**spec["context"], "layout": cut}})
    assert undeclared.details["region_verdicts"]["panel_popup"]["verdict"] == "block"

    # the sprite page says the slot is left empty on purpose; the delivery has no sprite for it
    assert next_(kit)[0]["action"] == "ask_review"
    page, _ = review_in_process(kit, "sprite_review")
    screen = next(i for i in page["items"] if "ghép từ sprite" in i["title"])
    assert "1 vùng giữ chỗ quảng cáo để trống (không xuất)" in screen["verdict"]
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "package"), action
    payload, code = run("export", "package", *k)
    assert code == 0, payload
    root = kit.path(paths.DELIVERY_DIR)
    files = sorted(f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file())
    assert files == ["UI/ad/buttons/btn_green.png", "UI/ad/demo/ad__v1.png", "UI/ad/icons/icon_coin.png",
                     "UI/ad/panels/panel_popup.png", "UI/manifest.json"], files
    assert "placeholder" not in (root / "UI" / "manifest.json").read_text(encoding="utf-8")
    rep = kit.read_json(paths.DELIVERY_REPORT, "gui.delivery_report/2")
    assert rep["placeholders"] == [{"layout": layout, "box": [float(v) for v in AD], "kind": "ad",
                                    "note": "MREC 300 x 250 dp", "screen": "ad"}]
    assert next_(kit)[0]["action"] == "done"
    text = kit.path(paths.REPORT_TEXT).read_text(encoding="utf-8")
    assert "## Vùng giữ chỗ trên demo KHÔNG xuất (theo kế hoạch bạn đã duyệt)" in text
    assert f"- Màn ad ({layout}): vùng giữ chỗ quảng cáo, box {AD} — MREC 300 x 250 dp. Không có sprite" in text
    assert run("export", "done", *k)[1] == 0


# ------------------------------------------------- the user's notes reach the model

def test_a_note_typed_on_the_nineslice_page_travels_with_the_next_actions(kit, tmp_path, monkeypatch):
    from gui.export import reviews as RV

    monkeypatch.setattr(RV, "nine_auto", lambda *a, **kw: {})     # shown to the user (Luồng 09/12: else proved, no page)
    """The real run: "Không dùng 9-slice" + "riêng các demo về ads không cần phải xuất" on the ad plate.
    The model got `run export sprites` and built a fixed ad sprite; the words never reached it."""
    k = K(kit)

    def plan_for(names):
        plan = ad_plan(names[0], placeholder=False)
        plan["components"]["panel_ad"] = {**_comp("background_ui", "backgrounds", ["background"],
                                                  [{"layout": names[0], "box": AD}], [64, 64], axes="xy"),
                                          "construction": "shape", "nine_slice": {"status": "proposed"}}
        plan["sheets"]["s1"]["components"].append("panel_ad")
        plan["texts"] = [{"layout": names[0], **c} for c in CAPTIONS]
        return plan

    action = start(kit, {"Ad.png": ad_png()}, plan_for)
    request = json.loads(open(action["request_file"], encoding="utf-8").read())
    from PIL import Image

    key = tuple(int(request["key_color"][i:i + 2], 16) for i in (1, 3, 5))
    sheet = Image.new("RGBA", (1400, 520), key + (255,))
    x = 64
    for name in request["expect"]["names"]:
        w, h = request["expect"]["cells"][name]["min_size"]
        if name == "panel_ad":
            art = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        else:
            art = shape(name, w, h)
        sheet.alpha_composite(art, (x, 64))
        x += w + 64
    out = tmp_path / "sheet.png"
    sheet.convert("RGB").save(out)
    assert run("export", "add-image", "--request", action["request"], "--file", out, *k)[1] == 0
    assert next_(kit)[0]["stage"] == "sprites"
    payload, code = run("export", "sprites", *k)
    assert code == 0, payload
    action, code = next_(kit)                                     # Luồng (08/12): the 9-slice is asked on the sprite page
    assert (code, action["action"], action["stage"]) == (0, "run", "assemble"), action
    assert run("export", "assemble", *k)[1] == 0
    action, code = next_(kit)
    assert (code, action["action"], action["stage"], action["nineslice"]) == (3, "ask_review", "sprite_review",
                                                                             ["backgrounds/panel_ad"])
    assert "user_notes" not in action
    review_in_process(kit, "sprite_review", only={"9-slice · panel_ad": ("reject", NOTE)})

    # the very next action carries the words, the component and the page, and says: the note first
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites"), action
    assert action["user_notes"] == [f"panel_ad (9-slice, người dùng chọn \"Không dùng 9-slice\"): {NOTE}"]
    src = action["user_notes_from"][0]
    assert {x: src[x] for x in ("page", "component", "answer", "note")} == {
        "page": "nineslice_review", "component": "panel_ad", "answer": "Không dùng 9-slice", "note": NOTE}
    assert src["approval_id"] == [r for r in _ledger(kit) if r["kind"] == "nineslice"][-1]["id"]
    assert action["message"].startswith("NGƯỜI DÙNG ĐÃ GHI CHÚ") and "`placeholders`" in action["message"]
    assert action["plan_write"] == paths.PLAN_DRAFT and "export plan --from drafts/plan.json" in action["plan_then"]
    assert next_(kit)[0]["user_notes"] == action["user_notes"]              # asked again: still there
    before_page = len(_ledger(kit))

    # what the real run did next: it handed in a plan that still had the ad plate (a box fix) and the
    # plan page waited. The note is still in force, and the action says to deal with it before the page
    kept = plan_for(["ad__v1"])
    kept["components"]["panel_ad"]["stretchable"]["reason"] = "ô quảng cáo"
    payload, code = _submit(kit, kept)
    assert code == 0 and payload["placeholder_hints"][0]["components"] == ["panel_ad"], payload
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "plan_review"), action
    assert NOTE in action["user_notes"][0] and action["message"].startswith("NGƯỜI DÙNG ĐÃ GHI CHÚ")
    assert "TRƯỚC khi đưa trang duyệt" in action["message"] and "plan_then" in action
    from gui.ask import server

    srv = server.start(kit.root, server.make_page(kit.root, "stage", "plan_review"))     # the page is open, unanswered
    try:
        waiting = kit.read_json(paths.QUESTION)
        assert waiting["status"] == "waiting" and next_(kit)[0]["question"] == waiting["id"]

        # the model follows the note: the plate and its captions leave the plan, the slot is declared.
        # The open page showed the plan that is now replaced: the script closes it, no answer is written
        plan = ad_plan("ad__v1")
        payload, code = _submit(kit, plan)
        assert code == 0 and payload["superseded_page"] == waiting["id"], payload
        closed = kit.read_json(paths.QUESTION)
        assert closed["status"] == "superseded" and closed["answer"] is None and closed["evidence"]["channel"] == "script"
        assert len(_ledger(kit)) == before_page
    finally:
        srv.stop()
    action, code = next_(kit)
    assert "question" not in action and "review open --stage plan_review" in action["open"]
    assert (action["action"], action["stage"]) == ("ask_review", "plan_review") and "user_notes" not in action
    review_in_process(kit, "plan_review")
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "sprites") and "user_notes" not in action
    payload, code = run("export", "sprites", *k)
    assert code == 0 and payload["built"] == [], payload                    # every other sprite keeps its image
    assert "backgrounds/panel_ad" not in kit.read_json(paths.MANIFEST)["elements"]
    assert not kit.path("elements/backgrounds/panel_ad.png").exists()
    run_ = kit.read_json(paths.STATE)["runs"]["export"]
    assert len(run_["image_gen"]["images"]) == 1 and len(run_["image_gen"]["requests"]) == 1
    action, code = next_(kit)
    assert (action["action"], action["stage"]) == ("run", "assemble"), action


def _ledger(kit) -> list[dict]:
    return [json.loads(line) for line in kit.path("approvals/ledger.jsonl").read_text(encoding="utf-8").splitlines() if line]


def test_a_refusal_without_words_adds_nothing(kit):
    assert reviews.user_notes(kit, {"run_id": "none", "units": {}}) == []


# ------------------------------------------------- item 5: bubbles read as "00011"

def _fake_ocr(monkeypatch, per_background: dict):
    monkeypatch.setattr(U, "_ocr_on_background", lambda rgba, bg: copy.deepcopy(per_background[tuple(bg)]))


@pytest.mark.parametrize("grey, black, hit", [
    # the real AS94 spray bottle, attempt 2 (05/12): bubbles read as digits, low confidence on both grounds
    (("00011", 0.667), ("000111", 0.531), False),
    (("000100", 0.57), ("000100", 0.664), False),
    (("OO", 0.8), ("00", 0.7), False),
    # drawn digits and words are read with high confidence: still text
    (("100", 0.97), ("100", 0.95), True),
    (("1001", 0.92), ("1001", 0.9), True),
    # anything with another glyph keeps the old floor
    (("102", 0.667), ("102", 0.6), True),
    (("OK", 0.7), ("OK", 0.62), True),
])
def test_circles_and_bars_are_text_only_when_read_with_confidence(monkeypatch, grey, black, hit):
    import numpy as np

    def det(text, conf, bg):
        return [{"text": text, "chars": len(text), "confidence": conf, "box": [40, 77, 119, 114], "background": list(bg)}]

    _fake_ocr(monkeypatch, {(128, 128, 128): det(*grey, (128, 128, 128)), (0, 0, 0): det(*black, (0, 0, 0))})
    rgba = np.zeros((240, 184, 4), np.uint8)
    from gui.gates import sprite as SG

    kwargs = SG._ocr_kwargs(P.load().effective_params("sprite.baked_text").params, "art")
    assert kwargs["shape_char_min_conf"] == 0.9
    assert bool(U.ocr_text(rgba, **kwargs)) is hit
    # other callers (PSD delivery OCR) keep the old rule
    assert bool(U.ocr_text(rgba, require_all_backgrounds=True)) is True
