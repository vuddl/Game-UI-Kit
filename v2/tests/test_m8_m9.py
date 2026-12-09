"""The user's decisions of 05/12/2026 after the real `$export2` run on the AS94 Pause screen.

M8 "đủ giống, đưa tôi xem": a GENERATED sprite that is cut cleanly and only differs from the demo in
its drawing or its place is shown to the user on the sprite review page, not blocked and not generated
again; structural errors (a cut edge, an empty sprite) still block.
M9 "lớp đè nhau phải dựng lại nguyên hình": the lower layer is whole under the upper one. Three tiers:
the plan gate, the sprite gate on the cut master, the plan review page.
Also here: where a proposed box is anchored (measured on the demo), the same drawing at two sizes
(N3 with N8), the false CUT_EDGE of a live text stroke and of a displaced clean sprite.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from _export_helpers import good_plan, review_in_process, run, to_plan_stage, write_draft
from _sprite_helpers import K, hand_in, next_, start, tiny_plan, tiny_png

from gui.export import assemble as A
from gui.export import masters as M
from gui.export import triage as T
from gui.gates import _cut_edges as CE
from gui.gates import _plan_layers as PLY
from gui.kit import paths
from gui.runner.run_gate import run_gate
from gui.state import store

HERE = Path(__file__).resolve().parent / "regression" / "fixtures"
REAL = HERE / "data" / "region" / "as94_pause_real_0512"
TRIAL, TARGETS = HERE / "e2e" / "as94_pause_trial", HERE / "e2e" / "as94_pause"


def run_action(kit, action):
    assert action["action"] == "run", action
    return run(*action["run"].split('gui.py" ', 1)[1].split(" --kit")[0].split(), *K(kit))


def units_of(kit) -> dict:
    return store.load(kit)["runs"]["export"]["units"]


# ============================================================ M8: the gate

def _pair(tmp_path: Path, cand_draw, ref_draw, items: list[dict], texts: list[dict] | None = None) -> dict:
    size = (240, 200)
    for name, draw in (("cand", cand_draw), ("ref", ref_draw)):
        im = Image.new("RGB", size, (46, 52, 70))
        draw(ImageDraw.Draw(im))
        im.save(tmp_path / f"{name}.png")
    (tmp_path / "layout.json").write_text(json.dumps({"items": items, "texts": texts or []}), encoding="utf-8")
    return {"kind": "pair", "path": [tmp_path / "cand.png", tmp_path / "ref.png"],
            "context": {"layout": tmp_path / "layout.json"}}


def _coin(d, redrawn=False):
    d.ellipse([60, 40, 179, 159], fill=(245, 200, 40), outline=(150, 100, 10), width=5)
    if redrawn:
        d.ellipse([90, 70, 149, 129], fill=(150, 100, 10))
        d.ellipse([108, 88, 131, 111], fill=(245, 200, 40))
    else:
        d.pieslice([70, 50, 169, 149], 20, 200, fill=(150, 100, 10))


def test_m8_a_clean_generated_component_is_shown_and_a_cut_edge_still_blocks(tmp_path):
    item = {"name": "icon_coin", "component": "icon_coin", "element": "icons/icon_coin", "x": 60, "y": 40, "w": 120, "h": 120}
    # the same coin drawn again by another hand: far below the floor
    spec = _pair(tmp_path, lambda d: _coin(d, True), _coin, [{**item, "master_kind": "generate"}])
    r = run_gate("composite.region_fidelity", spec)
    v = r.details["region_verdicts"]["icon_coin"]
    assert r.ok and r.codes == [] and v["verdict"] == "review" and v["reasons"][0] == "REGION_SHOWN_TO_USER", r.details
    assert r.details["shown_to_user"]["icon_coin"] and "REGION_SHOWN_TO_USER" in r.details["review_codes"]
    assert r.details["regions"]["icon_coin"]["ssim"] < 0.8 and "icon_coin" in r.details["needs_review"]
    assert r.details["blocked"] == [] and r.details["missing"] == r.details["added"] == []
    # a master that was not generated (cut from the demo, reused; every caller without the field): blocked as before
    for kind in ({}, {"master_kind": "crop_clean"}, {"master_kind": "reuse"}):
        spec = _pair(tmp_path, lambda d: _coin(d, True), _coin, [{**item, **kind}])
        r = run_gate("composite.region_fidelity", spec)
        assert not r.ok and r.details["region_verdicts"]["icon_coin"]["verdict"] == "block", (kind, r.details)
        assert set(r.codes) & {"REGION_CONTENT_MISSING", "REGION_CONTENT_ADDED", "REGION_MISALIGNED"}
    # generated, but pasted with a square of "screen" behind it: a cut edge blocks whatever the master is

    def plate(d):
        d.rectangle([60, 40, 179, 159], fill=(250, 250, 250))
        _coin(d)

    spec = _pair(tmp_path, plate, _coin, [{**item, "master_kind": "generate"}])
    r = run_gate("composite.region_fidelity", spec)
    v = r.details["region_verdicts"]["icon_coin"]
    assert not r.ok and "CUT_EDGE" in r.codes and v["verdict"] == "block" and r.details["shown_to_user"] == {}
    assert "REGION_SHOWN_TO_USER" not in v["reasons"] and "icon_coin" not in r.details["needs_review"]
    # the agent cannot widen the list of kinds that are shown (policy: decided M8, a subset rule)
    wide = run_gate("composite.region_fidelity", spec, tighten={"shown_master_kinds": ["generate", "crop_clean"]})
    assert wide.params["shown_master_kinds"] == ["generate"] and wide.rejected[0]["reason"] == "loosen"


def test_real_run_cut_edge_reports_were_false_and_real_cuts_still_block():
    """The two CUT_EDGE blocks of the real run, on crops of the real assembled screen (sources.json)."""
    def gate(name, layout):
        return run_gate("composite.region_fidelity", {
            "kind": "pair", "path": [REAL / f"{name}__render.png", REAL / f"{name}__demo.png"],
            "context": {"layout": REAL / f"{name}__{layout}.json"}})

    # the popup: clean, 17 px above its place on the demo; its own bottom edges are not cuts
    r = gate("popup_strip", "layout")
    assert r.ok and r.details["cut_edges"] == {} and r.details["shown_to_user"] == {"panel_popup": ["REGION_CONTENT_MISSING"]}
    from gui import gates
    old = gates.get("composite.region_fidelity")(
        {"kind": "pair", "path": [REAL / "popup_strip__render.png", REAL / "popup_strip__demo.png"],
         "context": {"layout": REAL / "popup_strip__layout.json"}}, {"cut_edge_side_ratio": 0.0})
    edges = old.details["cut_edges"]["panel_popup"]                 # what the run reported: two horizontal edges
    assert [e["orientation"] for e in edges] == ["horizontal", "horizontal"] and "CUT_EDGE" in old.codes
    assert [e["at"] - (1825 - 1030) for e in edges] == [0, 28]      # y 1826 and 1854 of the screen
    # the toggle: the edge is the stem of the "N" of the live label "ON", drawn by the script
    r = gate("toggle", "layout")
    assert r.ok and r.details["cut_edges"] == {} and list(r.details["cut_edges_in_live_text"]) == ["toggle_track"]
    e = r.details["cut_edges_in_live_text"]["toggle_track"][0]
    assert (e["orientation"], e["length"]) == ("vertical", 31)
    # the same picture without the live text in the layout: the straight edge is a cut edge again
    r = gate("toggle", "layout_plain")
    assert not r.ok and "CUT_EDGE" in r.codes


def test_a_displaced_edge_is_searched_within_the_alignment_range_of_the_side():
    """A flat-bottomed panel 800 px high drawn 24 px higher: the same edge, not a cut. A square crop pasted
    where the reference has nothing is still found with the same setting."""
    def panel(top):
        im = Image.new("RGB", (400, 1000), (20, 16, 12))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([40, top, 359, top + 799], radius=60, fill=(40, 150, 248))
        d.rounded_rectangle([64, top + 24, 335, top + 775], radius=40, fill=(247, 230, 211))
        return im

    ref, cand = np.asarray(panel(124)), np.asarray(panel(100))
    box = [40, 100, 360, 900]
    assert CE.parallel_reach({"parallel_px": 16, "_side_ratio": 0.04}, 800) == 32
    old = CE.find_cut_edges(cand, ref, box)                           # the flat top and bottom edges, 24 px off
    assert len(old) >= 2 and {e["orientation"] for e in old} == {"horizontal"}
    assert CE.find_cut_edges(cand, ref, box, None, 0.04) == []
    pasted = panel(124)
    ImageDraw.Draw(pasted).rectangle([120, 300, 279, 559], fill=(250, 250, 250))
    found = CE.find_cut_edges(np.asarray(pasted), ref, [40, 124, 360, 924], None, 0.04)
    assert len(found) == 4 and {e["orientation"] for e in found} == {"horizontal", "vertical"}


def test_shown_reasons_are_plain_vietnamese():
    regs = {"a": {"verdict": "review", "ssim": 0.6033, "delta_e": 9.4,
                  "reasons": ["REGION_SHOWN_TO_USER", "REGION_MISALIGNED: SSIM 0.6033 < floor 0.8"]},
            "b": {"verdict": "review", "ssim": 0.63, "delta_e": 7.8,
                  "reasons": ["REGION_SHOWN_TO_USER", "REGION_CONTENT_MISSING: SSIM 0.6300 < floor 0.8"]},
            "c": {"verdict": "review", "ssim": 0.9, "delta_e": 2.0, "reasons": ["REGION_NEEDS_REVIEW", "SSIM 0.9 < 0.95"]}}
    out = A.shown_reasons(regs, {"a": {"align": [-2.0, -4.0, 1.05, 0.7]}, "b": {"align": [0.0, 0.0, 1.0, None]}})
    assert out == ["a: lệch vị trí khoảng 4 px so với demo (ngang -2, dọc -4 px, cỡ lệch 5.0%); vẽ lại khác nét "
                   "(độ giống 0.60, lệch màu ΔE 9.4)",
                   "b: vẽ lại khác nét: ít chi tiết / đường nét hơn demo (độ giống 0.63, lệch màu ΔE 7.8)"]


# ============================================================ M8: the flow

def test_m8_flow_shown_on_the_sprite_page_refusal_follows_the_note(kit, tmp_path):
    """A coin generated with another inner drawing: `export assemble` does not block it and asks for no
    image; the sprite page shows it as "ĐƯA BẠN XEM"; a refusal with a note comes back as a `fix` the
    model answers by the note: a plan edit (no image) or `export redo` (one image)."""
    k = K(kit)
    L = "delta__v1"
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=1)
    assert hand_in(kit, action, tmp_path, variants={"icon_coin": "redrawn"})[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0                                   # sprites: clean, every gate passed
    action = next_(kit)[0]
    assert (action["action"], action["stage"]) == ("run", "assemble")
    budget = M.budget(kit, store.load(kit)["runs"]["export"])
    payload, code = run_action(kit, action)
    assert code == 0, payload                                                       # not ASSEMBLE_BLOCKED
    row = payload["layouts"][L]
    assert row["blocked"] == [] and row["needs_review"] == ["icon_coin"] and list(row["shown"]) == ["icon_coin"]
    assert row["shown"]["icon_coin"][0].startswith("icon_coin: ") and "vẽ lại khác nét" in row["shown"]["icon_coin"][0]
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    comp = report["layouts"][L]["components"]["icon_coin"]
    assert comp["verdict"] == "review" and comp["codes"] == [] and comp["regions"]["icon_coin"]["ssim"] < 0.8
    assert report["components"]["icon_coin"]["verdict"] == "review"
    unit = units_of(kit)["icon_coin"]
    assert unit["status"] == "passed" and len(unit["attempts"]) == 1                # no K8 attempt, no request, no image
    run_ = store.load(kit)["runs"]["export"]
    assert M.budget(kit, run_) == budget and M.open_requests(kit.read_json(paths.PLAN), run_["units"]) == []
    assert kit.read_json(f"{paths.MOCKUPS_DIR}/{L}.json")["items"][0]["master_kind"] == "generate"

    # the page: one item per shown component, the demo crop next to the assembled crop, the reason in plain words
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (3, "ask_review", "sprite_review")
    assert action["needs_review"] == {L: ["icon_coin"]}
    spec, _ = review_in_process(kit, "sprite_review", only={"icon_coin": ("reject", "dời sang phải 4 px")})
    item = next(i for i in spec["items"] if i["title"].startswith("ĐƯA BẠN XEM · icon_coin"))
    assert [im["role"] for im in item["images"]] == ["demo", "build"]
    assert item["images"][0]["label"] == "Demo đã duyệt — vùng icon_coin"
    assert item["images"][1]["label"] == "Ghép từ sprite gen lại — vùng icon_coin"
    # Luồng 09/12: the shown ones sit in one open group of small cards; what to answer is said once, for all
    assert item["group"] == "shown" and "vẽ lại khác nét" in item["verdict"] and comp["shown"][0] in item["verdict"]
    shown_group = spec["groups"]["shown"]
    assert "cắt sạch" in shown_group["title"] and "Bạn quyết" in shown_group["text"] and not shown_group.get("fold")
    assert "dời / đổi cỡ" in shown_group["text"] and "vẽ lại" in item["reject_label"]
    assert "Lỗi cắt" in spec["intro"]

    # refused with a note about its place: a `fix`, nothing is generated on the script's own initiative
    action, code = next_(kit)
    assert (code, action["action"], action["stage"], action["codes"]) == (
        2, "fix", "sprite_review", ["SHOWN_COMPONENT_REFUSED_BY_USER"]), action
    assert action["user_notes"] == ["icon_coin: dời sang phải 4 px"] and action["components"] == ["icon_coin"]
    assert action["shown"]["icon_coin"] == comp["shown"] and action["read"][0] == "references/sprite.md#dua-ban-xem"
    assert "export plan --from" in action["plan_then"] and "export redo --component" in action["then"]
    assert units_of(kit)["icon_coin"]["status"] == "passed" and M.budget(kit, store.load(kit)["runs"]["export"]) == budget
    # ... the model moves the box in the plan: approved again, the image is reused, nothing is counted
    draft = tiny_plan({L: ["icon_coin", "icon_close"]})
    draft["components"]["icon_coin"]["placements"][0]["box"][0] += 4
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    action = next_(kit)[0]                         # Luồng 09/12: only a box moved, no image: the approval carries
    assert action["auto_passed"] and (action["action"], action["stage"]) == ("run", "sprites"), action
    assert run_action(kit, action)[1] == 0 and run_action(kit, next_(kit)[0])[1] == 0     # sprites, assemble
    assert M.budget(kit, store.load(kit)["runs"]["export"]) == budget

    # shown again (the drawing is still another one); this time the user wants it drawn again: `redo`, one image
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review", only={"icon_coin": ("reject", "vẽ lại cho giống demo")})
    action, code = next_(kit)
    assert action["codes"] == ["SHOWN_COMPONENT_REFUSED_BY_USER"] and action["user_notes"] == ["icon_coin: vẽ lại cho giống demo"]
    payload, code = run("export", "redo", "--component", "icon_coin", "--note", "vẽ lại cho giống demo", *k)
    assert code == 0 and payload["status"] == {"icon_coin": "retry"}
    action = next_(kit)[0]
    assert (action["action"], action["expect"]["names"]) == ("generate", ["icon_coin"]) and "vẽ lại cho giống demo" in action["prompt"]
    assert action["budget"]["used"] == budget["used"] + 1
    assert hand_in(kit, action, tmp_path)[1] == 0                                   # drawn as on the demo this time
    assert run_action(kit, next_(kit)[0])[1] == 0 and run_action(kit, next_(kit)[0])[1] == 0
    assert kit.read_json(paths.ASSEMBLE_REPORT)["components"]["icon_coin"]["verdict"] != "block"
    tries = units_of(kit)["icon_coin"]["attempts"]
    assert len(tries) == 2 and tries[0]["codes"] == ["REJECTED_BY_USER"] and tries[0]["note"] == "vẽ lại cho giống demo"


def test_an_empty_sprite_is_absent_and_blocks(kit, tmp_path):
    """A component that shows nothing on the assembled screen is never "please look" (M8)."""
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=1)
    assert hand_in(kit, action, tmp_path)[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0
    manifest = kit.read_json(paths.MANIFEST)
    assert A.empty_sprites(kit, manifest, sorted(manifest["elements"])) == {}
    ghost = tmp_path / "ghost.png"
    Image.new("RGBA", (40, 40), (245, 200, 40, 3)).save(ghost)
    faint = {"elements": {"icons/ghost": {"file": "elements/icons/ghost.png"}}}
    kit.path("elements/icons/ghost.png").write_bytes(ghost.read_bytes())
    try:
        assert A.empty_sprites(kit, faint, ["icons/ghost"]) == {"icons/ghost": 0.0}
    finally:
        kit.path("elements/icons/ghost.png").unlink()
    assert A._codes_of(["SPRITE_EMPTY: sprite gần như trong suốt (phần nhìn thấy 0.00%)"]) == ["SPRITE_EMPTY"]


# ============================================================ M9, tier 1: the plan

def _layered(layout: str, z: bool = False, popup_box=None, title_box=None) -> dict:
    """good_plan plus a title plaque that sticks out over the top edge of the popup."""
    from _export_helpers import _comp

    plan = good_plan(layout)
    comps = plan["components"]
    if popup_box:
        comps["panel_popup"]["placements"][0]["box"] = popup_box
    comps["panel_title"] = _comp("panel", "panels", ["frame", "surface"], [title_box or [110, 84, 180, 40]], [64, 40],
                                 layout, axes="x")
    if z:
        comps["panel_title"]["placements"][0]["z"] = 1
    plan["sheets"]["s1"]["components"].append("panel_title")
    plan["texts"] = []
    return plan


def test_m9_plan_gate_wants_the_order_of_layers_that_overlap_partly(kit):
    to_plan_stage(kit)
    L = "shop__v1"
    payload, code = run("export", "plan", "--from", write_draft(kit, _layered(L)), "--kit", kit.root)
    assert code == 2 and "LAYER_ORDER_MISSING" in payload["codes"], payload
    p = next(x for x in payload["problems"] if x["code"] == "LAYER_ORDER_MISSING")
    assert p["components"] == ["panel_popup", "panel_title"] and p["guess"]["by"] == "size" and "`z`" in p["message"]
    # an icon that sticks out of a button, a thumb over its track: ordered by their roles, nothing to declare
    pairs = PLY.pairs(_layered(L), L)
    assert not [q for q in pairs if q["ambiguous"] and "panel_title" not in (q["below_component"], q["above_component"])]
    assert {(q["below"], q["above"]) for q in pairs if not q["nested"]} >= {("bar_track", "bar_thumb"), ("bar_fill", "bar_thumb")}
    # with z on the upper layer the plan passes, and the gate counts the pairs
    payload, code = run("export", "plan", "--from", write_draft(kit, _layered(L, z=True)), "--kit", kit.root)
    assert code == 0, payload
    gate = run_gate("data.component_plan", {"kind": "kit", "path": kit.root})
    assert gate.ok and gate.details["layer_pairs"][L] >= 7


def test_m9_draw_order_is_the_one_the_layout_uses():
    """_plan_layers.rows and layout/model.build must never disagree on who is on top."""
    from gui.layout import model as LM

    plan = json.loads((TRIAL / "plan.json").read_text(encoding="utf-8"))
    plan["targets"] = {"pause__v1": {"screen": "pause", "size": [1080, 1920], "image": "x", "sha256": "0"}}
    for cid, z in (("art_spray", 0), ("art_sponge", 1), ("panel_title", 2), ("art_cloth", 3)):
        plan["components"][cid]["placements"][0]["z"] = z
    manifest = {"elements": {}}
    for layout in ("pause__v1",):
        built = [i["name"] for i in LM.build(plan, layout, manifest, {"kind": "flat"}, "r")["items"]]
        assert [r["name"] for r in PLY.rows(plan, layout)] == built
    assert PLY.RANK == LM._RANK and PLY.BAR == LM._BAR


def test_m9_real_plans_layers_are_recognised_on_the_demo():
    """The plan of the real run and the demo: the popup is the layer under the title plaque, and the blue
    that shows around the plaque is the popup's own rim (measured). The first plan of that run, which
    planned the cleaning tools above the plaque they sit behind, is refused."""
    demo = np.asarray(Image.open(TARGETS / "pause.png").convert("RGB"))
    first = json.loads((TRIAL / "plan.json").read_text(encoding="utf-8"))
    found = PLY.problems(first, "pause__v1", demo)
    assert {p["code"] for p in found} == {"LAYER_ORDER_MISSING"}
    assert {tuple(p["components"]) for p in found} >= {
        ("panel_popup", "panel_title"), ("panel_title", "art_spray"), ("panel_title", "art_sponge"),
        ("panel_title", "art_cloth"), ("art_spray", "art_sponge"), ("art_brush", "art_cloth")}
    real = json.loads(json.dumps(first))                                # the plan in force when the run reached assemble
    for cid, box, z in (("panel_popup", [84, 1053, 912, 802], None), ("panel_title", [270, 1018, 548, 140], 2),
                        ("art_spray", [296, 831, 196, 283], 0), ("art_brush", [530, 842, 176, 200], 0),
                        ("art_sponge", [409, 916, 180, 154], 1), ("art_cloth", [579, 933, 228, 140], 3)):
        place = real["components"][cid]["placements"][0]
        place["box"] = box
        if z is not None:
            place["z"] = z
    assert PLY.problems(real, "pause__v1", demo) == []
    pair = next(p for p in PLY.pairs(real, "pause__v1") if (p["below"], p["above"]) == ("panel_popup", "panel_title"))
    assert pair["kind"] == "overlap" and pair["order_by"] == "z" and not pair["nested"]
    around = PLY.around(demo, pair["below_box"], pair["above_box"])
    assert around["belongs_to"] == "below" and around["rim_share"] >= 0.3
    r, g, b = (int(around["rim"][i:i + 2], 16) for i in (1, 3, 5))
    assert b > 220 and r < 80                                            # the popup's blue
    # an icon inside the popup: what is around it is the popup's cream surface, not its rim
    icon = next(p for p in PLY.pairs(real, "pause__v1") if (p["below"], p["above"]) == ("panel_popup", "icon_music"))
    assert icon["nested"] and PLY.around(demo, icon["below_box"], icon["above_box"])["belongs_to"] == "unknown"
    assert [p["above_component"] for p in PLY.covering(real, "art_spray")] == ["art_sponge", "panel_title"]


def test_m9_a_box_that_stops_at_the_upper_layer_is_not_whole():
    """A card whose box ends exactly where a badge begins while the card visibly goes on under it."""
    im = Image.new("RGB", (300, 300), (30, 30, 40))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 40, 259, 259], radius=30, fill=(240, 228, 205), outline=(20, 20, 30), width=4)   # the card
    d.rounded_rectangle([90, 200, 209, 279], radius=16, fill=(220, 60, 60), outline=(20, 20, 30), width=4)    # a badge over its foot
    rgb = np.asarray(im)

    def plan(card_box):
        return {"components": {
            "card": {"role": "panel", "parts": ["frame"], "placements": [{"layout": "a", "box": card_box}]},
            "badge": {"role": "panel", "parts": ["frame"], "placements": [{"layout": "a", "box": [90, 200, 120, 80], "z": 1}]}}}

    found = PLY.problems(plan([40, 40, 220, 160]), "a", rgb)            # the visible part: stops at the badge's top edge
    assert [p["code"] for p in found] == ["LAYER_NOT_WHOLE"]
    p = found[0]
    assert (p["component"], p["covered_by"], p["side"]) == ("card", "badge", "bottom") and p["open_share"] >= 0.9
    assert p["suggest"]["box_at_least"] == [40, 40, 220, 200] and "NGUYÊN HÌNH" in p["message"]
    assert PLY.problems(plan([40, 40, 220, 220]), "a", rgb) == []       # the whole card, under the badge
    # two things that really end where they meet (each closes with its own outline) are not flagged
    im2 = Image.new("RGB", (300, 300), (30, 30, 40))
    d = ImageDraw.Draw(im2)
    d.rounded_rectangle([40, 40, 259, 199], radius=30, fill=(240, 228, 205), outline=(20, 20, 30), width=4)
    d.rounded_rectangle([90, 200, 209, 279], radius=16, fill=(220, 60, 60), outline=(20, 20, 30), width=4)
    assert PLY.problems(plan([40, 40, 220, 160]), "a", np.asarray(im2)) == []


# ============================================================ M9, tier 2: the cut master

def _whole_popup() -> Image.Image:
    """The popup as the user drew it (popup-dung-theo-nguoi-dung.png): a complete rounded rectangle, the
    area behind the title solid blue, only the cream surface dips there. Built from the generated one
    by filling its convex outline with its own rim colour."""
    from _sprite_helpers import made_whole

    return made_whole(Image.open(TRIAL / "masters" / "panel_popup.png"))


def _real_plan() -> dict:
    plan = json.loads((TRIAL / "plan.json").read_text(encoding="utf-8"))
    for cid, z in (("art_spray", 0), ("art_brush", 0), ("art_sponge", 1), ("panel_title", 2), ("art_cloth", 3)):
        plan["components"][cid]["placements"][0]["z"] = z
    return plan


def _layer_gate(plan: dict, cid: str, master: Path):
    cov = PLY.covering(plan, cid)
    occ = [{"component": p["above_component"], "box": p["above_box"],
            "mask": str(TRIAL / "masters" / f"{p['above_component']}.png")} for p in cov]
    return run_gate("sprite.layer_whole", {"kind": "png", "path": master}, facts={"box": cov[0]["below_box"], "occluders": occ})


def test_m9_sprite_gate_catches_the_real_popup_and_no_clean_sprite(tmp_path):
    plan = _real_plan()
    # the generated popup of the real run: the title's shape is cut out of its top edge
    r = _layer_gate(plan, "panel_popup", TRIAL / "masters" / "panel_popup.png")
    assert not r.ok and r.codes == ["OCCLUDER_BAKED_IN"] and r.details["baked_by"] == ["panel_title"], r.details
    title = next(o for o in r.details["occluders"] if o["component"] == "panel_title")
    assert title["zone_share"] >= 0.5 and title["inside_share"] >= 0.8
    # the right popup (the user's picture): complete outline, the area behind the title filled
    whole = tmp_path / "popup_whole.png"
    _whole_popup().save(whole)
    r = _layer_gate(plan, "panel_popup", whole)
    assert r.ok and all(o["deficit_px"] == 0 or o["zone_share"] < 0.02 for o in r.details["occluders"]), r.details
    # every other master of the run that lies under something: clean, not caught (the spray bottle and the
    # brush are concave objects under the sponge, the cloth and the plaque)
    checked = []
    for cid in plan["components"]:
        if cid == "panel_popup" or not (TRIAL / "masters" / f"{cid}.png").is_file() or not PLY.covering(plan, cid):
            continue
        r = _layer_gate(plan, cid, TRIAL / "masters" / f"{cid}.png")
        assert r.ok, (cid, r.details)
        checked.append(cid)
        assert max((o["zone_share"] for o in r.details["occluders"]), default=0) < 0.3, (cid, r.details)
    assert {"panel_title", "art_spray", "art_brush", "art_sponge", "slider_track", "slider_fill", "toggle_track",
            "btn_home", "btn_close"} <= set(checked)
    # nothing above it: nothing to measure
    r = run_gate("sprite.layer_whole", {"kind": "png", "path": whole}, facts={"box": [0, 0, 10, 10], "occluders": []})
    assert r.ok
    # the thresholds are the policy's; the agent cannot loosen them
    loose = run_gate("sprite.layer_whole", {"kind": "png", "path": TRIAL / "masters" / "panel_popup.png"},
                     tighten={"min_zone_share": 0.99},
                     facts={"box": [84, 1036, 912, 836], "occluders": [{"component": "panel_title", "box": [270, 1018, 548, 140],
                                                                        "mask": None}]})
    assert not loose.ok and loose.rejected[0]["reason"] == "loosen"


def test_m9_the_request_of_a_covered_component_says_draw_it_whole(kit, tmp_path):
    """The request for a component the plan draws under another one tells image_gen to draw it whole,
    lists what covers it, and carries the plan's shape_note. A regenerated one carries the hint too."""
    L = "shop__v1"
    plan = _layered(L, z=True)
    plan["components"]["panel_popup"]["shape_note"] = "a complete rounded rectangle; the area behind the title is solid"
    to_plan_stage(kit)
    payload, code = run("export", "plan", "--from", write_draft(kit, plan), "--kit", kit.root)
    assert code == 0, payload
    assert next_(kit)[0]["action"] == "ask_review"
    page, _ = review_in_process(kit, "plan_review")
    # tier 3: the layers that cover each other are listed, folded under what the machine checked (Luồng 09/12:
    # the user does not read coordinates; the sprite gates prove each lower layer whole), no picture of them
    item = next(i for i in page["items"] if i["title"].startswith("Màn"))
    rows = item["details"].split("\n")
    assert "Lớp đè nhau" in item["details"] and any("DƯỚI panel_popup" in r and "TRÊN panel_title" in r
                                                     and "theo z của plan" in r for r in rows)
    assert any("nằm gọn bên trong" in r for r in rows) and "DƯỚI" not in item["text"]
    assert not list(kit.path("export/work/plan_review").rglob("_layers.png"))
    action = next_(kit)[0]
    assert action["action"] == "generate", action
    run_ = store.load(kit)["runs"]["export"]
    stored = kit.read_json(paths.PLAN)
    req = next(r for r in M.open_requests(stored, M.units_of(run_)) if "panel_popup" in r["names"])
    request, _ = M.request_doc(kit, run_, stored, req, M.units_of(run_))
    line = next(x for x in request["prompt"].split("\n") if "panel_popup:" in x)
    assert "lies UNDER panel_title" in line and "draw it WHOLE, as if nothing covered it" in line
    assert "no notch, no cut-out, no transparent hole" in line and "Do not draw panel_title" in line
    assert "Its whole shape: a complete rounded rectangle; the area behind the title is solid." in line
    cell = request["expect"]["cells"]["panel_popup"]["covered_by"]
    assert [c["component"] for c in cell] == ["panel_title"] and cell[0]["box_in_crop"] == [90, -16, 180, 40]
    assert "UNDER" not in next(x for x in request["prompt"].split("\n") if "icon_close:" in x)
    text, rows = M.covered_note(kit.read_json(paths.PLAN), "icon_close")
    assert (text, rows) == ("", [])
    assert "OCCLUDER_BAKED_IN" in M._HINTS and "as if nothing covered it" in M._HINTS["OCCLUDER_BAKED_IN"]


# ============================================================ the box proposal is anchored on the demo

def test_box_proposal_is_anchored_where_the_demo_matches():
    """PLAN_BOX_ASPECT on the real popup: the sprite has other proportions than the box measured on the
    demo ([84, 1036, 912, 836]); "same centre" put it 17 px below the demo's top edge. Measured on the demo
    (the components above it left out), keeping the top edge matches best; the proposal says so and says
    that the other edge then moves 34 px."""
    demo = Image.open(TARGETS / "pause.png").convert("RGB")
    plan = json.loads((TRIAL / "plan.json").read_text(encoding="utf-8"))

    def look(cid):
        master = Image.open(TRIAL / "masters" / f"{cid}.png").convert("RGBA")
        above = [p["above_box"] for p in PLY.pairs(plan, "pause__v1") if p["below_component"] == cid and p["kind"] == "overlap"]
        return master, (lambda layout: (master, demo, above))

    master, fn = look("panel_popup")
    opt = T.box_options(list(master.size), plan["components"]["panel_popup"], fn)
    fit = opt["fit"]["boxes"][0]
    # on the demo the top edge matches best, then the bottom edge, the centre last ...
    assert fit["anchor_scores"]["top"] > fit["anchor_scores"]["bottom"] > fit["anchor_scores"]["center"]
    assert fit["box_now"] == [84, 1036, 912, 836] and fit["anchor_best_on_demo"] == "top"
    # ... but keeping the top would leave the bottom 34 px short (4.1% of the side, beyond the alignment range:
    # on the assembled screen the buttons hang over the popup's rim and the bottom edge is reported as a cut).
    # The sprite has other proportions than the demo: no box fits both edges. The centre is proposed, the row
    # says what the demo matched and that only a new image with the right proportions fits both edges.
    assert fit["box"] == [84, 1053, 912, 802] and fit["anchor"] == "center"
    assert fit["off_px"] == {"left": 0, "top": 17, "right": 0, "bottom": -17}
    text = T._boxes_text(opt["fit"]["boxes"])
    assert "trên demo neo mép trên khớp hơn" in text and "SAI TỶ LỆ" in text and "`regen`" in text and "top +17 px" in text
    # a small difference (inside the range): the side the demo matches is kept
    disc = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse([0, 0, 199, 199], fill=(40, 130, 240, 255), outline=(10, 30, 80, 255), width=8)
    screen = Image.new("RGB", (400, 300), (240, 228, 205))
    screen.paste(disc.resize((100, 100), Image.LANCZOS), (50, 50), disc.resize((100, 100), Image.LANCZOS))
    loose = {"placements": [{"layout": "a", "box": [50, 50, 104, 100]}]}           # measured 4 px too wide on the right
    row = T.box_options([200, 200], loose, lambda layout: (disc, screen, []))["fit"]["boxes"][0]
    assert row["anchor"] == "left" and row["box"] == [50, 50, 100, 100] and "anchor_best_on_demo" not in row
    assert "neo mép trái, đo trên demo" in T._boxes_text([row]) and row["off_px"]["right"] == -4
    # the cloth lies over the title plaque: its whole box keeps the visible top edge, it does not sink onto the plaque
    master, fn = look("art_cloth")
    cover = T.box_options(list(master.size), plan["components"]["art_cloth"], fn)["cover"]["boxes"][0]
    assert cover["anchor"] == "top" and cover["box"][:2] == [579, 933] and cover["off_px"]["top"] == 0
    # two identical round knobs match anywhere: the centre is kept (no move on noise)
    master, fn = look("slider_thumb")
    fit = T.box_options(list(master.size), plan["components"]["slider_thumb"], fn)["fit"]["boxes"][0]
    assert fit["anchor"] == "center" and fit["box"] == [664, 1193, 108, 108]
    assert T._anchors([0, 0, 100, 50], [100, 40]) == {"top": [0, 0, 100, 40], "center": [0, 5, 100, 40], "bottom": [0, 10, 100, 40]}


# ============================================================ N3 with N8: one drawing at two sizes

def _two_knobs(layout: str, derive: str | None) -> dict:
    """good_plan with a second, larger blue knob (a toggle) next to the slider's knob."""
    from _export_helpers import SHAPES, _comp

    plan = good_plan(layout)
    comps = plan["components"]
    small = SHAPES["bar_thumb"][0]
    big = [300, 480, 48, 48]
    if derive == "merge":
        comps["bar_thumb"]["placements"].append({"layout": layout, "box": big})
        comps["bar_thumb"]["export_size"] = [48, 48]
    else:
        comps["toggle_thumb"] = _comp("bar", "bars", ["thumb"], [big], [48, 48], layout)
        plan["sheets"]["s1"]["components"].append("toggle_thumb")
        if derive == "small_of_big":
            comps["bar_thumb"]["master"] = {"kind": "derived", "of": "toggle_thumb"}
            plan["sheets"]["s1"]["components"].remove("bar_thumb")
        elif derive == "big_of_small":
            comps["toggle_thumb"]["master"] = {"kind": "derived", "of": "bar_thumb"}
            plan["sheets"]["s1"]["components"].remove("toggle_thumb")
    assert small[2:] == [40, 40]
    return plan


def test_one_drawing_at_two_sizes_is_two_components_with_one_master(kit):
    """N3 (one master for near-identical drawings) and N8 (the placements of one component share one
    size) together: the larger component owns the master, the smaller one is derived of it."""
    from PIL import Image as I

    to_plan_stage(kit)
    L = "shop__v1"
    # the target must show the same knob at both places for the crops to be near duplicates
    src = next(kit.path("inputs/export").rglob("*.png"))
    with I.open(src) as im:
        im = im.convert("RGB")
        knob = im.crop((214, 134, 254, 174)).resize((48, 48), I.LANCZOS)
        assert knob.size == (48, 48)
    k = ("--kit", kit.root)
    payload, code = run("export", "plan", "--from", write_draft(kit, _two_knobs(L, "big_of_small")), *k)
    assert code == 2 and "DERIVED_LARGER_THAN_SOURCE" in payload["codes"], payload
    assert "không được phóng to" in next(p["message"] for p in payload["problems"] if p["code"] == "DERIVED_LARGER_THAN_SOURCE")
    payload, code = run("export", "plan", "--from", write_draft(kit, _two_knobs(L, "small_of_big")), *k)
    assert code == 0 or "DERIVED_LARGER_THAN_SOURCE" not in payload["codes"], payload
    assert "SHARED_MASTER_SPLIT" not in (payload.get("codes") or [])
    from gui.gates import data_export as G

    comps = _two_knobs(L, "small_of_big")["components"]
    assert G._source(comps, "bar_thumb") == "toggle_thumb" and G._source(comps, "toggle_thumb") == "toggle_thumb"
    from gui.layout import model as LM
    from gui.runner import specs

    plan = {"components": comps, "targets": {L: {"screen": "shop", "size": [400, 600], "image": "x", "sha256": "0"}}}
    assert "bar_thumb" not in specs.sprite_components(plan) and specs.source_of(plan, "bar_thumb") == "toggle_thumb"
    items = {i["name"]: i for i in LM.build(plan, L, {"elements": {}}, {"kind": "flat"}, "r")["items"]}
    assert items["bar_thumb"]["element"] == items["toggle_thumb"]["element"] == "bars/toggle_thumb"
    assert (items["bar_thumb"]["w"], items["toggle_thumb"]["w"]) == (40.0, 48.0)       # each component keeps ITS size
    # N8 is checked per component: neither has two sizes; merged into one component it still has
    boxes = {"bar_thumb#1": [214, 134, 40, 40], "bar_thumb#2": [300, 480, 48, 48]}
    f = Path(kit.root) / "drafts" / "boxes.json"
    f.write_text(json.dumps({"boxes": boxes}), encoding="utf-8")
    r = run_gate("layout.same_component_same_size", {"kind": "json", "path": f}, facts={"boxes_key": "boxes"})
    assert not r.ok and r.codes == ["COMPONENT_SIZE_MISMATCH"]


# ============================================================ a block of the older version is measured once more

def test_a_component_the_old_version_blocked_at_assemble_is_measured_again_not_generated(kit, tmp_path):
    """The real kit stands where the old version left it: clean generated components in `retry` after
    `export assemble`, the budget used up. Under M8 they are measured once more with the master they
    have, before any image is asked for. A block under the present rules is not measured again."""
    from gui.runner import retry
    from gui.state import machine

    L = "delta__v1"
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=0)
    assert hand_in(kit, action, tmp_path, variants={"icon_coin": "redrawn"})[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0                                   # sprites

    def old_block(judged: bool):
        def mutate(tx: store.Tx) -> None:
            r = tx.state["runs"]["export"]
            unit = M.units_of(r)["icon_coin"]
            retry.fail(unit, ["REGION_MISALIGNED"], "assemble")
            if judged:
                unit["attempts"][-1]["judged"] = M.JUDGED
            machine.reopen(r, "export", "masters", "component bị chặn khi ghép: icon_coin")
        store.update(kit, mutate, "test.old_assemble_block", "export")

    old_block(judged=False)                                                         # what the old version wrote
    assert M.budget(kit, store.load(kit)["runs"]["export"])["left"] == 0
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites"), action      # not a question, not `generate`
    unit = units_of(kit)["icon_coin"]
    assert unit["status"] == "cut" and len(unit["attempts"]) == 1
    assert unit["attempts"][0]["recheck"]["codes"] == ["REGION_MISALIGNED"] and unit["attempts"][0]["codes"] == []
    assert run_gate("flow.retry_budget", {"kind": "kit", "path": kit.root}).ok
    assert run_action(kit, action)[1] == 0
    payload, code = run_action(kit, next_(kit)[0])                                  # assemble: shown, not blocked
    assert code == 0 and list(payload["layouts"][L]["shown"]) == ["icon_coin"], payload
    assert M.counted(store.load(kit)["runs"]["export"]) == 1

    old_block(judged=True)                                                          # blocked under the present rules
    action, code = next_(kit)
    assert (code, action["action"]) == (3, "ask_question"), action                  # K8: a new image needs the user's word
    assert units_of(kit)["icon_coin"]["status"] == "retry"
    # an attempt that was rechecked once is not rechecked again either
    assert M.recheck_assemble(kit) == []


def test_m9_an_edge_hidden_by_a_third_layer_is_not_read_as_open():
    """Real run 05/12, third plan fix: the whole popup box [84, 1040, 912, 832] touches the brush above
    it, but the demo shows the title plaque there, not the popup. Its flat cream was read as "the popup
    goes on under the brush" and the plan was refused with LAYER_NOT_WHOLE."""
    demo = np.asarray(Image.open(TARGETS / "pause.png").convert("RGB"))
    plan = json.loads((TRIAL / "plan_fix3.json").read_text(encoding="utf-8"))
    assert PLY.problems(plan, "pause__v1", demo) == []


def test_a_refused_draft_leaves_the_plan_in_force_and_the_stage_order_alone(kit):
    """Real run 05/12: a draft refused by the plan gate while later stages had passed set `plan` to
    blocked under them; the state gate undid the write and the model saw STAGE_ORDER_BROKEN instead of
    the plan's problems."""
    from gui.export import plan as PL
    from gui.kit.errors import GuiError

    to_plan_stage(kit)
    assert run("export", "plan", "--from", write_draft(kit, good_plan()), *K(kit))[1] == 0

    def later(tx):
        tx.state["runs"]["export"]["stages"]["plan_review"] = {"status": "passed", "at": "x"}

    store.update(kit, later, "test.later", "export", check=False)
    bad = good_plan()
    bad["components"] = {}
    with pytest.raises(GuiError) as exc:
        PL.submit(kit, write_draft(kit, bad))
    assert exc.value.code == "PLAN_BLOCKED" and exc.value.extra.get("problems") is not None
    stages = store.load(kit)["runs"]["export"]["stages"]
    assert stages["plan"]["status"] == "passed" and stages["plan_review"]["status"] == "passed"


FIX4 = TRIAL / "fix4"


def test_a_fragment_touching_the_cut_border_is_not_part_of_the_sprite():
    """Real run 05/12: one pixel of alpha 45 in a corner of the whole popup master widened its box by
    46 px; every size and aspect measured from it was wrong and the plan fix looped."""
    from gui.sprite import normalize as N

    m = np.asarray(Image.open(FIX4 / "panel_popup_whole.png").convert("RGBA"))
    assert m.shape[1::-1] == (1292, 1116) and m[1115, 0, 3] > 32          # the stray pixel is still in the file
    src = N.trim(N.clean(m))
    assert src.shape[1::-1] == (1246, 1058)
    lone = np.zeros((40, 40, 4), np.uint8)                                 # a real small part inside is kept
    lone[10:30, 10:30] = (200, 50, 50, 255)
    lone[2:4, 2:4] = (200, 50, 50, 200)                                    # not touching the border: N2 decides
    assert N.clean(lone)[3, 3, 3] == 200


def test_a_body_off_in_proportions_is_proposed_to_stretch_before_its_box_shrinks():
    """Real run 05/12: the whole popup (1.178) against the demo's box 912x832 (1.096) was proposed a
    box 44 px shorter. It 9-slices along y with a clean round trip: keep the demo's box, stretch y."""
    m = np.asarray(Image.open(FIX4 / "panel_popup_whole.png").convert("RGBA"))
    comp = {"role": "panel", "stretchable": {"axes": "", "reason": ""},
            "placements": [{"layout": "pause__v1", "box": [84, 1040, 912, 832]}]}
    p = T.plan_problem("panel_popup", comp, "", ["UPSCALED_IN_PLACEMENT"],
                       {"mode": "fixed", "master_size": [1246, 1058], "upscale_needed": False}, {}, master_img=m)
    assert p and p["codes"] == ["PLAN_BOX_ASPECT"]
    st = p["suggest"]["stretch"]
    assert st["axes"] == "y" and st["boxes"] == [{"layout": "pause__v1", "box": [84, 1040, 912, 832]}]
    assert p["fix"].index("(0) ƯU TIÊN") < p["fix"].index("(a)")
    icon = dict(comp, role="icon")                                         # not a body: no stretch offered
    q = T.plan_problem("x", icon, "", ["UPSCALED_IN_PLACEMENT"],
                       {"mode": "fixed", "master_size": [1246, 1058], "upscale_needed": False}, {}, master_img=m)
    assert "stretch" not in q["suggest"]


# ============================================================ real run 05/12: screen notes, `front` (a sprite mask)

def test_a_screen_note_with_a_no_regenerate_note_is_a_plan_fix_and_front_draws_part_in_front(kit, tmp_path):
    """The user refused the whole pause screen and two components with words ("ghép lệch - ghép lại thôi
    không gen lại hình", "cho lòi 1 phần khăn lên trước"). The script used to offer only `redo`. Now every
    worded refusal is a `fix` that offers the plan route, nothing goes back on its own, and a placement may
    carry `front`: drawn below `over`, its polygon part drawn again above it."""
    k = K(kit)
    L = "delta__v1"
    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=1)
    assert hand_in(kit, action, tmp_path, variants={"icon_coin": "redrawn"})[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0 and run_action(kit, next_(kit)[0])[1] == 0     # sprites, assemble
    budget = M.budget(kit, store.load(kit)["runs"]["export"])
    assert next_(kit)[0]["action"] == "ask_review"
    review_in_process(kit, "sprite_review", only={"Màn delta": ("reject", "nút đóng ghép lệch"),
                                                   "icon_coin": ("reject", "ghép lại thôi không gen lại hình")})
    action, code = next_(kit)
    assert (code, action["action"], action["stage"], action["codes"]) == (
        2, "fix", "sprite_review", ["SPRITES_REJECTED_BY_USER"]), action
    assert "icon_coin: ghép lại thôi không gen lại hình" in action["user_notes"]
    assert any(n.endswith("nút đóng ghép lệch") for n in action["user_notes"])
    assert "export plan --from" in action["plan_then"] and "references/sprite.md#lop-truoc-sau" in action["read"]
    assert units_of(kit)["icon_coin"]["status"] == "passed" and M.budget(kit, store.load(kit)["runs"]["export"]) == budget

    plan = tiny_plan({L: ["icon_coin", "icon_close"]})
    coin = plan["components"]["icon_coin"]["placements"][0]
    close = plan["components"]["icon_close"]["placements"][0]
    # a polygon far from the box, or `over` itself: refused before anything is drawn
    coin["front"] = {"over": "icon_coin", "polygon": [[0, 0], [4, 0], [4, 4]]}
    payload, code = run("export", "plan", "--from", write_draft(kit, plan), *k)
    assert code != 0 and "PLACEMENT_FRONT_INVALID" in json.dumps(payload), payload
    x, y, w, h = coin["box"]
    coin["z"], close["z"] = 2, 1                       # drawn ABOVE `over`: there is nothing to mask
    coin["front"] = {"over": "icon_close", "polygon": [[x, y], [x + w / 2, y], [x + w / 2, y + h], [x, y + h]]}
    payload, code = run("export", "plan", "--from", write_draft(kit, plan), *k)
    assert code != 0 and "PLACEMENT_FRONT_INVALID" in json.dumps(payload), payload
    coin["z"], close["z"] = 0, 1
    coin["front"] = {"over": "icon_close", "polygon": [[x, y], [x + w / 2, y], [x + w / 2, y + h], [x, y + h]]}
    payload, code = run("export", "plan", "--from", write_draft(kit, plan), *k)
    assert code == 0, payload
    item = next(i for i in kit.read_json(paths.PLAN)["components"]["icon_coin"]["placements"] if i.get("front"))
    assert item["front"]["over"] == "icon_close"


def test_front_piece_keeps_only_the_polygon():
    from gui.layout import render as R

    sprite = Image.new("RGBA", (10, 10), (255, 0, 0, 255))
    piece = R.front_piece(sprite, 100, 200, [[100, 200], [105, 200], [105, 210], [100, 210]])
    a = np.asarray(piece.getchannel("A"))
    assert a[:, :5].min() == 255 and a[:, 6:].max() == 0


def test_front_is_delivered_as_a_mask_of_the_sprites_size():
    from gui.export import package as PK
    from gui.gates._psd_delivery import _is_sprite_file

    comp = {"placements": [{"layout": "pause__v1", "box": [100, 200, 50, 40],
                            "front": {"over": "panel_title", "polygon": [[125, 190], [160, 190], [160, 250], [125, 250]]}}]}
    masks = PK._front_masks({}, "art_cloth", comp, (100, 80), {"layouts": {"pause__v1": {"screen": "pause"}}})
    assert [m["file"] for m in masks] == ["pause/masks/art_cloth__front_panel_title.png"]
    import io
    a = np.asarray(Image.open(io.BytesIO(masks[0]["png"])).getchannel("A"))
    assert a.shape == (80, 100) and a[:, :48].max() == 0 and a[:, 52:].min() == 255    # box scaled x2 to the sprite
    assert "Sprite Mask" in masks[0]["note"]
    assert not _is_sprite_file("export/delivery/UI/pause/masks/art_cloth__front_panel_title.png")


def test_the_users_words_reopen_a_component_blocked_at_assemble_with_the_master_it_has(kit, tmp_path):
    """User 07/12 ("Cho mở lại", real run Shop): components blocked at assemble by skill faults fixed
    since (no masks, Arial labels, pixel-art strokes read as cuts) are opened again with the user's own
    words, the failed attempts excused, and assembled again from the master they have: no image."""
    from gui.runner import retry
    from gui.state import machine

    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=0)
    assert hand_in(kit, action, tmp_path, variants={"icon_coin": "redrawn"})[1] == 0
    assert run_action(kit, next_(kit)[0])[1] == 0                                   # sprites

    def judged_block(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        unit = M.units_of(r)["icon_coin"]
        retry.fail(unit, ["CUT_EDGE"], "assemble")
        unit["attempts"][-1]["judged"] = M.JUDGED
        machine.reopen(r, "export", "masters", "component bị chặn khi ghép: icon_coin")

    store.update(kit, judged_block, "test.assemble_block", "export")
    payload, code = run("export", "regen", "--component", "icon_close", "--note", "x", "--evidence", "Cho mở lại", *K(kit))
    assert code != 0 and payload["code"] == "COMPONENT_NOT_STOPPED", payload        # passed: nothing to reopen
    payload, code = run("export", "regen", "--component", "icon_coin", "--note", "lỗi skill khi ghép đã sửa",
                        "--evidence", "Cho mở lại", *K(kit))
    assert code == 0 and payload["reassembled_from_master"] == ["icon_coin"] and payload["images_needed"] == [], payload
    unit = units_of(kit)["icon_coin"]
    assert unit["status"] == "cut" and len(unit["attempts"]) == 1
    att = unit["attempts"][0]                    # the attempt in use is measured again: it still counts
    assert att["recheck"]["quote"] == "Cho mở lại" and att["recheck"]["codes"] == ["CUT_EDGE"] and att["codes"] == []
    assert "excused" not in att and retry.left(unit) == retry.limits()[0] - 1
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites"), action       # no image asked for
    assert run_gate("flow.retry_budget", {"kind": "kit", "path": kit.root}).ok
    assert run_action(kit, action)[1] == 0                                          # the real run 07/12 stopped here
    assert run_action(kit, next_(kit)[0])[1] == 0                                   # assembled again: shown, not blocked


def test_the_users_words_reopen_a_component_the_cutter_blocked_from_the_image_it_has(kit, tmp_path):
    """User 07/12 (real run Shop, panel_catalog): the cutter blocked a clean image as KEY_CONFLICT (a
    navy line read as cyan), a fault fixed since; K8 had stopped it with the budget spent. The user's
    words reopen it and the same image is cut again: no new image."""
    from gui.runner import retry

    action = start(kit, {"Delta.png": tiny_png(("icon_coin", "icon_close"))},
                   lambda names: tiny_plan({names[0]: ["icon_coin", "icon_close"]}), reserve=0)
    assert hand_in(kit, action, tmp_path)[1] == 0
    used = store.load(kit)["runs"]["export"]["image_gen"]["used"]

    def cutter_block(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        unit = M.units_of(r)["icon_coin"]
        unit["attempts"][-1].update(codes=["KEY_CONFLICT"], stage="masters")
        unit["status"], unit["stopped_because"], unit["reported"] = "stopped", ["KEY_CONFLICT"], True

    store.update(kit, cutter_block, "test.cutter_block", "export")
    (kit.root / "components" / "masters" / "icon_coin.png").unlink()
    payload, code = run("export", "regen", "--component", "icon_coin", "--note", "lỗi đo màu khóa đã sửa",
                        "--evidence", "Cho mở lại", *K(kit))
    assert code == 0 and payload["reassembled_from_master"] == ["icon_coin"] and payload["images_needed"] == [], payload
    unit = units_of(kit)["icon_coin"]
    assert unit["status"] == "cut" and len(unit["attempts"]) == 1 and "stopped_because" not in unit
    att = unit["attempts"][0]
    assert att["recheck"]["codes"] == ["KEY_CONFLICT"] and att["codes"] == [] and "excused" not in att
    assert retry.left(unit) == retry.limits()[0] - 1
    index = json.loads((kit.root / paths.MASTERS).read_text(encoding="utf-8"))["components"]["icon_coin"]
    assert (kit.root / index["path"]).is_file() and index["attempt"] == 1
    action, code = next_(kit)
    assert (code, action["action"], action["stage"]) == (0, "run", "sprites"), action          # no image asked for
    assert store.load(kit)["runs"]["export"]["image_gen"]["used"] == used
