"""psd recipe draft | check | add — shape recipes for the screen PSD (plan P2, design 6.4).

    draft  --component C   a first guess (rounded rectangle / ellipse, fill, border) in drafts/recipes/C.json
    check  --component C   draw drafts/recipes/C.json at the sprite's size and measure it against the
                           sprite (M1 scores, light and dark ground); writes drafts/recipes/C.check.png
                           (sprite | recipe | difference) for the model to look at. Writes no state.
    add    --component C   check again; a recipe that is not "block" becomes recipes/C.json, bound to
                           the sha256 of the sprite it was checked against (a new sprite voids it)

Only structural UI (button, panel, frame, bar, tab, background_ui) has recipes; icons and art stay
Smart Objects. No Photoshop is needed: Photoshop's own render is the final judge at psd_qa.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..kit.errors import EXIT_GATE, EXIT_OK, EXIT_USAGE, GuiError

DRAFTS = "drafts/recipes"


def register(groups, common) -> None:
    g = groups.add_parser("psd", help="PSD: recipe shape cho UI khung")
    sub = g.add_subparsers(dest="command", required=True, parser_class=type(g))
    r = sub.add_parser("recipe", help="recipe shape: draft | check | add")
    rs = r.add_subparsers(dest="action", required=True, parser_class=type(g))
    for name, fn, text in (("draft", draft, "viết bản nháp tự động vào drafts/recipes/"),
                           ("check", check, "đo bản nháp so với sprite, không ghi state"),
                           ("add", add, "nhận recipe đạt vào recipes/")):
        p = rs.add_parser(name, help=text)
        common(p)
        p.add_argument("--component", required=True)
        p.set_defaults(handler=fn)


def _target(kit, component: str) -> tuple[dict, dict, np.ndarray]:
    from PIL import Image

    from ..kit import paths
    from ..psd import ops as O
    from ..runner import specs

    plan = kit.read_json(paths.PLAN)
    comp = plan["components"].get(component)
    if comp is None:
        raise GuiError("COMPONENT_UNKNOWN", f"Không có component {component} trong plan.", EXIT_USAGE)
    if comp["role"] not in O.SHAPE_ROLES:
        raise GuiError("RECIPE_NOT_FOR_ROLE", f"{component} (role {comp['role']}) là Smart Object theo vai, không "
                       "dựng bằng shape.", EXIT_USAGE, roles=list(O.SHAPE_ROLES))
    if specs.source_of(plan, component) != component:
        raise GuiError("RECIPE_ON_SOURCE", f"{component} dùng ảnh của {specs.source_of(plan, component)}: viết "
                       "recipe cho component đó.", EXIT_USAGE, source=specs.source_of(plan, component))
    manifest = kit.read_json(paths.MANIFEST)
    entry = manifest["elements"].get(specs.element_key(component, comp))
    if not entry or not kit.path(entry["file"]).is_file():
        raise GuiError("SPRITE_MISSING", f"{component} chưa có sprite: recipe được đo so với sprite.", EXIT_USAGE)
    with Image.open(kit.path(entry["file"])) as im:
        sprite = np.asarray(im.convert("RGBA")).copy()
    return comp, entry, sprite


def _read_draft(kit, component: str) -> dict:
    p = kit.path(f"{DRAFTS}/{component}.json")
    if not p.is_file():
        raise GuiError("RECIPE_DRAFT_MISSING", f"Chưa có {DRAFTS}/{component}.json: chạy `psd recipe draft` hoặc tự "
                       "viết file đó.", EXIT_USAGE, write=f"{DRAFTS}/{component}.json")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise GuiError("RECIPE_DRAFT_INVALID", f"{DRAFTS}/{component}.json không phải JSON: {exc}", EXIT_GATE)


def draft(args):
    from . import open_kit
    from ..psd import recipe as R
    from ..state import store

    kit = open_kit(args)
    _, entry, _ = _target(kit, args.component)
    rec = R.auto_recipe(kit.path(entry["file"]), args.component)
    rel = f"{DRAFTS}/{args.component}.json"
    store.update(kit, lambda tx: tx.write_json(rel, rec), "psd.recipe.draft", "export")
    return {"ok": True, "status": rec.get("status"), "draft": rel, "fit": rec.get("fit"),
            "then": f"psd recipe check --component {args.component}",
            "message": "Bản nháp tự động chỉ là điểm bắt đầu (một hình bo góc / elip, fill, viền). Sửa file theo "
                       "sprite (bevel, bóng, highlight, lớp riêng cho phần có vật liệu khác) rồi chạy `check`."
                       if rec.get("status") == "AUTO" else
                       "Hình này không khớp một hình đơn giản: tự viết recipe nhiều lớp vào file nháp rồi chạy `check`."}, EXIT_OK


def _board(sprite: np.ndarray, drawn: np.ndarray):
    from PIL import Image

    h, w = sprite.shape[:2]
    ground = np.full((h, w, 3), 128, np.float32)

    def flat(a):
        al = a[..., 3:4].astype(np.float32) / 255
        return a[..., :3].astype(np.float32) * al + ground * (1 - al)

    s, d = flat(sprite), flat(drawn)
    diff = np.clip(np.abs(s - d) * 3, 0, 255)
    return Image.fromarray(np.concatenate([s, np.full((h, 6, 3), 255, np.float32), d,
                                           np.full((h, 6, 3), 255, np.float32), diff], axis=1).astype(np.uint8))


def check(args):
    from . import open_kit
    from ..psd import recipe as R
    from ..state import store

    kit = open_kit(args)
    _, _, sprite = _target(kit, args.component)
    rec = _read_draft(kit, args.component)
    res = R.check(rec, sprite)
    board = None
    if not res.get("problems"):
        import io

        drawn = np.asarray(R.render_recipe(rec).convert("RGBA"))
        buf = io.BytesIO()
        _board(sprite, drawn).save(buf, "PNG")
        board = f"{DRAFTS}/{args.component}.check.png"
        store.update(kit, lambda tx: tx.write_bytes(board, buf.getvalue()), "psd.recipe.check", "export")
    ok = res["verdict"] != "block"
    return {"ok": ok, **res, "board": board,
            "then": f"psd recipe add --component {args.component}" if ok else None,
            "message": ("Recipe đạt về cấu trúc (hình bao, màu chính); `add` để dùng nó (Photoshop render vẫn được đo "
                        "lại ở psd_qa). Nhiễu của ảnh AI (vệt sáng vụn, hạt lả tả) không cần chép." if ok else
                        "Recipe chưa đạt về cấu trúc (hình bao hoặc màu chính khác sprite, xem `reasons`): xem ảnh "
                        "`board` (sprite | recipe | chỗ khác), sửa file nháp rồi `check` lại. "
                        "Sau vài lần vẫn không đạt thì để component là Smart Object \"chưa native\" (K9): không add.")}, \
        EXIT_OK if ok else EXIT_GATE


def add(args):
    from . import open_kit
    from ..psd import recipe as R
    from ..state import store

    kit = open_kit(args)
    _, entry, sprite = _target(kit, args.component)
    rec = _read_draft(kit, args.component)
    res = R.check(rec, sprite)
    if res["verdict"] == "block":
        raise GuiError("RECIPE_BLOCKED", "Recipe chưa đạt nên không được thêm.", EXIT_GATE,
                       codes=["RECIPE_BLOCKED"], reasons=res["reasons"])
    rec = {**{k: v for k, v in rec.items() if k not in ("status", "fit", "check")},
           "component": args.component,
           "check": {"verdict": res["verdict"], "measure": res.get("measure"), "iou": res.get("iou"),
                     "de_p90": res.get("de_p90"), "ssim": res["ssim"],
                     "sprite": entry["file"], "sprite_sha256": kit.sha(entry["file"])}}
    rel = R.recipe_path(kit, args.component)
    store.update(kit, lambda tx: tx.write_json(rel, rec), "psd.recipe.add", "export")
    return {"ok": True, "recipe": rel, "verdict": res["verdict"], "iou": res.get("iou"), "de_p90": res.get("de_p90"),
            "ssim": res["ssim"],
            "message": f"Đã thêm recipe {args.component}: PSD sẽ dựng nó bằng shape + layer effect."}, EXIT_OK
