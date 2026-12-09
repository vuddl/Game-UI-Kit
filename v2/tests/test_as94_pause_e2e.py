"""`$export` (sprite PNG) from the form to `export done` on the real AS94 Pause screen (05/12).

Targets: the approved demo `pause.png` (D:/HONGLANH/AS94/Ai_Demo, byte for byte) and its parent scene
`kitchen.png` (the PSD's kitchen plate), sent in the form like a user would. The component plan is the
full plan of references/sprite.md (backdrop derived from the parent, bar track / fill / thumb apart,
toggle and RESUME without baked text, labels and texts live, header art behind and over the plaque).

The generated images are a SYNTHETIC fixture (Claude cannot call image_gen): every element of a
request is taken from regression/fixtures/e2e/as94_pause/elements (see fixture.json for how they were
made) and drawn on the key colour of the request, in its order, at its size; a retry draws them a
little larger, as a new image would differ. The "user" fills the form and presses every review page
over HTTP. Everything else is the real script, gates included.
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path

import pytest

from _export_helpers import review_in_process, run
from _sprite_helpers import before_families, K, made_whole, next_, start

from gui.kit import paths
from gui.runner.run_gate import run_gate
from gui.state import store

FIX = Path(__file__).resolve().parent / "regression" / "fixtures" / "e2e" / "as94_pause"
P, KIT = "pause__v1", "kitchen__v1"


@pytest.fixture(autouse=True)
def _before_families(monkeypatch):
    before_families(monkeypatch)


def fake_image_gen(request: dict, out: Path) -> None:
    """What image_gen would hand back for a request, from the fixture elements (see the module doc)."""
    from PIL import Image

    lib = json.loads((FIX / "elements" / "elements.json").read_text(encoding="utf-8"))
    key = tuple(int(request["key_color"][i:i + 2], 16) for i in (1, 3, 5))
    scale = 1.0 + 0.03 * (int(request.get("attempt") or 1) - 1)
    gap, ims = 96, []
    for name in request["expect"]["names"]:
        src = Image.open(FIX / "elements" / lib[name]).convert("RGBA")
        if name == "art_props":
            # revision (M9, user 05/12: a layer under another one is rebuilt WHOLE). This fixture element was cut
            # from the demo, so it ends along the title plaque and the cloth that cover it: sprite.layer_whole
            # blocks it now (OCCLUDER_BAKED_IN, correctly). image_gen is asked for the whole pile: its stand-in
            # is the same picture with the hidden part filled in.
            src = made_whole(src, fill_color=(72, 72, 72))      # (a plain grey: it carries the hue of no key colour)
        mw, mh = request["expect"]["cells"][name]["min_size"]
        k = max(mw / src.width, mh / src.height) * scale
        ims.append(src.resize((max(1, round(src.width * k)), max(1, round(src.height * k))), Image.LANCZOS))
    width = max(1600, max(i.width for i in ims) + 2 * gap)
    rows, row, x = [], [], gap
    for im in ims:
        if row and x + im.width + gap > width:
            rows.append(row)
            row, x = [], gap
        row.append(im)
        x += im.width + gap
    rows.append(row)
    sheet = Image.new("RGBA", (width, gap + sum(max(i.height for i in r) + gap for r in rows)), key + (255,))
    y = gap
    for r in rows:
        x, rh = gap, max(i.height for i in r)
        for im in r:
            sheet.alpha_composite(im, (x, y + (rh - im.height) // 2))
            x += im.width + gap
        y += rh + gap
    sheet.convert("RGB").save(out)


def _argv(line: str) -> list[str]:
    toks = [t.strip('"') for t in shlex.split(line, posix=False)]
    rest = toks[next(n for n, t in enumerate(toks) if t.endswith("gui.py")) + 1:]
    if "--kit" in rest:
        j = rest.index("--kit")
        rest = rest[:j] + rest[j + 2:]
    return rest


@pytest.mark.skipif(not (FIX / "pause.png").is_file(), reason="fixture missing")
def test_as94_pause_sprites_png_end_to_end(kit, tmp_path):
    k = K(kit)
    plan = json.loads((FIX / "plan.json").read_text(encoding="utf-8"))
    images = {"pause.png": (FIX / "pause.png").read_bytes(), "kitchen.png": (FIX / "kitchen.png").read_bytes()}

    def plan_for(layouts):
        assert sorted(layouts) == [KIT, P]
        return plan

    # form -> prepare -> plan (coverage: the kitchen is the popup's parent scene) -> plan page approved
    action = start(kit, images, plan_for)
    gate = store.load(kit)["runs"]["export"]["stages"]["plan"]
    stored = kit.read_json(paths.PLAN, "gui.plan/2")
    assert len(stored["components"]) == 20 and stored["image_gen_total"] == 5
    r = run_gate("data.component_plan", {"kind": "kit", "path": kit.root})
    assert r.ok, r.details
    assert r.details["coverage"][KIT]["scene_only_parent"] and r.details["coverage"][P]["coverage"] >= 0.92
    assert gate["status"] == "passed"

    cuts, seen = {}, []
    for _ in range(60):
        act = action["action"]
        seen.append((act, action.get("stage"), action.get("request")))
        if act == "generate":
            req = json.loads(Path(action["request_file"]).read_text(encoding="utf-8"))
            out = tmp_path / f"{action['request']}.png"
            fake_image_gen(req, out)
            payload, code = run("export", "add-image", "--request", action["request"], "--file", out, *k)
            cuts[action["request"]] = payload.get("cut") or {}
        elif act == "run":
            run(*_argv(action["run"]), *k)
        elif act == "ask_review":
            review_in_process(kit, action["stage"])
        elif act == "done":
            payload, code = run(*_argv(action["run"]), *k)
            assert code == 0 and payload["status"] == "DONE", payload
            break
        else:
            pytest.fail(f"unexpected action {act}: {json.dumps(action, ensure_ascii=False)[:1500]}")
        action = next_(kit)[0]
    else:
        pytest.fail(f"no done after {seen}")

    # the speaker and the vibration icon are drawn in pieces (joined when the pieces are further apart
    # than the cutting grid: test_as94_pause.py); the sheet gives exactly its 5 elements
    icons = cuts["s_icons_1__a1"]
    assert icons["found"] == icons["expected"] == 5

    # assemble: every component passes or goes to the user's review; the backdrop is the parent x 0.2
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    pause = report["layouts"][P]
    assert pause["blocked"] == [] and report["layouts"][KIT]["blocked"] == []
    assert pause["background"]["kind"] == "backdrop" and pause["background"]["dim_opacity"] == 0.8
    assert {g["gate"]: g["ok"] for g in pause["gates"]}["composite.popup_backdrop"]
    regions = pause["regions"]
    assert all(v["verdict"] in ("pass", "review") for v in regions.values()), regions
    assert {n for n, v in regions.items() if v["verdict"] == "pass"} >= {"icon_close", "icon_home", "icon_sound"}
    layout = kit.read_json(f"mockups/{P}.json", "gui.layout/2")
    assert sorted(t["text"] for t in layout["texts"]) == ["HAPTICS", "ON", "PAUSE", "RESUME"]
    z = {i["name"]: i["z"] for i in layout["items"]}
    assert z["art_props"] < z["plaque_title"] < z["art_cloth"] and z["toggle_thumb"] > z["toggle_track"]

    # the delivery: one sprite per component, no baked text, the 5 px divider padded to 8
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")["elements"]
    assert (manifest["frames/divider"]["width"], manifest["frames/divider"]["height"]) == (756, 8)
    assert {e: v["nine_slice"]["status"] for e, v in manifest.items() if v.get("nine_slice")} == {
        "bars/bar_track": "approved", "bars/bar_fill": "approved", "buttons/btn_resume": "approved"}
    rep = kit.read_json(paths.DELIVERY_REPORT, "gui.delivery_report/2")
    files = sorted(Path(f["path"]).name for f in rep["files"])
    assert len(files) == 20 and "bg_kitchen.png" in files and "manifest.json" in files
    assert rep["not_delivered"] == [] and rep["image_gen_used"] <= 10
    for name in store.FLOW_GATES:
        assert run_gate(name, {"kind": "kit", "path": kit.root}).ok, name
