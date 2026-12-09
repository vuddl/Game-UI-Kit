"""Luồng (08/12): fewer, shorter review pages without changing a threshold.

- A screen's approval on the plan page is bound to its own part of the plan: a plan corrected on
  another screen asks only about that screen (with what changed) and the overview.
- The review page accepts an item of another ledger kind (the 9-slice answers on the sprite page)
  and a declared group of small cards with one "Duyệt cả nhóm" button; an undeclared group is refused.
- The plan page proposes the reserve the user approved last in the run.
"""

from __future__ import annotations

import copy

import pytest

from _export_helpers import review_in_process, run, write_draft
from _sprite_helpers import K, home_png, next_, pause_png, start, two_screen_plan

from gui.ask import approvals as AP
from gui.ask.review import ReviewPage
from gui.export import reviews
from gui.kit import paths


def test_a_corrected_plan_asks_only_about_the_screens_it_changed(kit):
    k = K(kit)
    names = []

    def plan_for(layouts):
        names[:] = layouts
        return two_screen_plan(*layouts)

    start(kit, {"Home.png": home_png(), "Pause.png": pause_png()}, plan_for, reserve=2)
    home, pause = names
    first = kit.read_json(paths.PLAN)
    # the model corrects one box on the pause screen only
    draft = copy.deepcopy(two_screen_plan(home, pause))
    draft["components"]["icon_close"]["placements"][0]["box"][0] += 4
    payload, code = run("export", "plan", "--from", write_draft(kit, draft), *k)
    assert code == 0, payload
    plan = kit.read_json(paths.PLAN)
    assert reviews.layout_sha(plan, home) == reviews.layout_sha(first, home)
    assert reviews.layout_sha(plan, pause) != reviews.layout_sha(first, pause)
    assert next_(kit)[0]["action"] == "ask_review"
    spec, _ = review_in_process(kit, "plan_review")
    titles = [i["title"] for i in spec["items"]]
    assert titles == ["Tổng quan", "Màn pause — có thay đổi"], titles
    assert "~ sửa icon_close: placements" in spec["items"][1]["text"]
    assert "không hỏi lại): home" in spec["items"][0]["details"]          # folded: machine-checked, nothing to decide
    # Luồng 09/12: one numbered picture per screen, the table folded; no picture per component any more
    assert [i["role"] for i in spec["items"][1]["images"]] == ["build"]
    assert spec["items"][1]["question"].endswith("đúng và đủ?") and "icon_close" in spec["items"][1]["details"]
    # the reserve the user typed last time is proposed again, not the policy default
    assert spec["items"][0]["inputs"][0]["default"] == 2
    action, code = next_(kit)
    assert action["action"] in ("generate", "run"), action
    d = reviews.plan_decision(kit, __import__("gui.state.store", fromlist=["load"]).load(kit)["runs"]["export"])
    assert d["status"] == "approved" and d["retry_reserve"] == 2


def _page(kit_root, items, groups=None):
    img = kit_root / "a.png"
    from PIL import Image

    Image.new("RGB", (4, 4), (1, 2, 3)).save(img)
    return {"schema": "gui.review_page/2", "kind": "sprite_review", "title": "t", "items": items,
            **({"groups": groups} if groups is not None else {})}


def test_review_page_items_may_carry_their_kind_and_a_declared_group(tmp_path):
    item = {"subject": {"type": "element", "id": "x"}, "images": [{"role": "build", "path": "a.png"}],
            "kind": "nineslice", "group": "look"}
    page = ReviewPage(tmp_path, _page(tmp_path, [item], {"look": {"title": "Nhóm", "all_label": "Duyệt cả nhóm"}}))
    spec = page.public_spec()
    assert spec["items"][0]["group"] == "look" and spec["groups"]["look"]["all_label"] == "Duyệt cả nhóm"
    assert page.items[0]["kind"] == "nineslice"
    item2 = dict(item, details="bảng", details_title="Máy đã kiểm (đạt)")
    page2 = ReviewPage(tmp_path, _page(tmp_path, [item2], {"look": {"title": "Nhóm", "fold": True}}))
    pub = page2.public_spec()
    assert pub["items"][0]["details"] == "bảng" and pub["groups"]["look"]["fold"] is True
    with pytest.raises(ValueError, match="group"):
        ReviewPage(tmp_path, _page(tmp_path, [dict(item, group="other")], {"look": {}}))
    with pytest.raises(ValueError, match="kind"):
        ReviewPage(tmp_path, _page(tmp_path, [dict(item, kind="export_brief")], {"look": {}}))
    assert "nineslice" in AP.KINDS
