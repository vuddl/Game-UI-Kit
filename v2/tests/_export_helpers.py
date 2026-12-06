"""Helpers for the slice-4 tests: a registered v2 kit, small synthetic target
images, a correct component plan for them, and a "user" who fills the export
form / presses the buttons of a review page over HTTP (never through the CLI).

Everything is built in tmp; no corpus file is needed.
"""

from __future__ import annotations

import copy
import io
import json
from pathlib import Path

from _ask_helpers import Browser

from gui import cli

# name -> (box [x, y, w, h], colour) painted on a 400x600 target; shapes differ so crops are not near duplicates
SHAPES = {
    "panel_popup": ([20, 100, 360, 440], (240, 228, 205)),
    "icon_close": ([330, 110, 40, 40], (220, 50, 50)),
    "icon_coin": ([40, 130, 48, 48], (245, 200, 40)),
    "bar_track": ([110, 140, 200, 28], (190, 170, 140)),
    "bar_fill": ([110, 140, 120, 28], (250, 210, 30)),
    "bar_thumb": ([214, 134, 40, 40], (40, 130, 240)),
    "btn_green": ([60, 440, 280, 72], (30, 190, 140)),
}


def target_png(variant: int = 0, size=(400, 600)) -> bytes:
    """A flat mock screen: every shape of SHAPES with a pattern of its own inside its box.
    `variant` only changes the background (the same UI on another screen)."""
    from PIL import Image, ImageDraw

    im = Image.new("RGB", size, (40 + 30 * variant, 44, 60))
    d = ImageDraw.Draw(im)
    for n, (name, (box, color)) in enumerate(SHAPES.items()):
        x, y, w, h = box
        d.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=min(w, h) // 4, fill=color, outline=(20, 20, 30), width=2)
        step = 6 + 3 * n                                  # a different stripe rhythm per component
        for k in range(x + 4, x + w - 4, step):
            d.line([k, y + 4, k + (n % 3) * 4, y + h - 5], fill=tuple(max(0, c - 60) for c in color), width=1 + n % 2)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _comp(role, family, parts, boxes, export, layout, layer="screen", axes="", sheet="s1", text="none", **more):
    c = {"role": role, "layer": layer, "family": family, "parts": parts,
         "master": {"kind": "generate", "sheet": sheet}, "stretchable": {"axes": axes, "reason": "co theo nội dung" if axes else ""},
         "construction": "smart_object_by_role" if role in ("icon", "item", "art", "lettering") else "shape",
         "states": ["normal"], "text": text,
         "placements": [dict({"layout": layout, "box": list(b[:4])}, **(b[4] if len(b) > 4 else {})) for b in boxes],
         "export_size": export}
    c.update(more)
    return c


def good_plan(layout: str = "shop__v1") -> dict:
    """A plan the gate accepts for target_png(): one sprite per role, live text, compact stretchables."""
    S = {k: v[0] for k, v in SHAPES.items()}
    comps = {
        "panel_popup": _comp("panel", "panels", ["frame", "surface"], [S["panel_popup"]], [160, 160], layout, axes="xy"),
        "icon_close": _comp("icon", "icons", ["icon"], [S["icon_close"]], [40, 40], layout),
        "icon_coin": _comp("icon", "icons", ["icon"], [S["icon_coin"]], [48, 48], layout),
        "bar_track": _comp("bar", "bars", ["track"], [S["bar_track"]], [64, 28], layout, axes="x"),
        "bar_fill": _comp("bar", "bars", ["fill"], [S["bar_fill"]], [64, 28], layout, axes="x"),
        "bar_thumb": _comp("bar", "bars", ["thumb"], [S["bar_thumb"]], [40, 40], layout),
        "btn_green": _comp("button", "buttons", ["frame", "surface"], [S["btn_green"] + [{"label": "BUY"}]], [140, 72],
                           layout, axes="x", text="live"),
    }
    return {"schema": "gui.plan/2", "components": comps,
            "texts": [{"layout": layout, "box": [120, 60, 160, 30], "text": "SHOP"}],
            "sheets": {"s1": {"components": sorted(comps), "image_gen": 2}}, "image_gen_total": 2}


def edit(plan: dict, fn) -> dict:
    out = copy.deepcopy(plan)
    fn(out)
    return out


def run(*argv):
    payload, code = cli.run([str(a) for a in argv])
    json.dumps(payload, ensure_ascii=False, default=str)
    return payload, code


class Remote:
    """What the Browser helper needs of a server that runs in another process."""

    def __init__(self, url: str):
        self.server_address = ("127.0.0.1", int(url.rsplit(":", 1)[1].strip("/")))
        self.origin = url.rstrip("/")


def user_sends_export_form(srv, images: dict[str, bytes], formats=("sprites_png",), states=(), fields: dict | None = None,
                           extra: dict | None = None):
    """The user: attaches the images, looks at them, picks the formats, presses Gửi."""
    b = Browser(srv).open()
    spec = b.spec()
    files = list(spec["prefill"].get("screens") or [])
    for name, data in images.items():
        code, out = b.upload("screens", name, data)
        assert code == 200, out
        files += out["files"]
    for f in files:
        assert b.img(f["key"])[0] == 200
    answers = {"source": "provided", "format": list(formats), "requested_states": list(states),
               "screens": [{"key": f["key"], "fields": (fields or {}).get(f["name"], {})} for f in files],
               **(extra or {})}
    code, out = b.submit(answers=answers)
    assert code == 200, out
    return out


def user_reviews(srv, value: str = "approve", note: str = "", only: dict | None = None, inputs: dict | None = None):
    """The user on a review page: looks at every image, then decides every item.
    `inputs`: {title part: {input id: value}}, numbers typed on the page (the retry reserve of the plan)."""
    b = Browser(srv).open()
    spec = b.spec()
    b.view_all(spec)
    decisions = {it["id"]: {"value": value, "note": note} for it in spec["items"]}
    for title, (v, n) in (only or {}).items():
        item = next(it for it in spec["items"] if title in it["title"])
        decisions[item["id"]] = {"value": v, "note": n}
    for title, values in (inputs or {}).items():
        item = next(it for it in spec["items"] if title in it["title"])
        decisions[item["id"]]["inputs"] = dict(values)
    code, out = b.submit(decisions=decisions)
    assert code == 200, out
    return spec, out


def send_form_in_process(kit, images: dict[str, bytes], **kw):
    """Open the export form with the server in THIS process (fast) and let the user send it."""
    from gui.ask import server

    srv = server.start(kit.root, server.FormPage(kit.root, "export"))
    try:
        return user_sends_export_form(srv, images, **kw)
    finally:
        srv.stop()


def review_in_process(kit, stage: str = "plan_review", **kw):
    from gui.ask import server

    srv = server.start(kit.root, server.make_page(kit.root, "stage", stage))
    try:
        return user_reviews(srv, **kw)
    finally:
        srv.stop()


def write_draft(kit, plan: dict, rel: str = "drafts/plan.json") -> str:
    path = Path(kit.root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return rel


def to_plan_stage(kit, images: dict[str, bytes] | None = None, **form) -> None:
    """begin -> form sent -> brief passed -> prepare: the run now waits for a plan."""
    k = ("--kit", kit.root)
    assert run("export", "begin", *k)[1] == 0
    send_form_in_process(kit, images or {"Shop.png": target_png()}, **form)
    assert run("export", "next", *k)[0]["action"] == "run"
    assert run("export", "prepare", *k)[1] == 0


def to_review_stage(kit, plan: dict | None = None, **kw) -> None:
    to_plan_stage(kit, **kw)
    payload, code = run("export", "plan", "--from", write_draft(kit, plan or good_plan()), "--kit", kit.root)
    assert code == 0, payload
