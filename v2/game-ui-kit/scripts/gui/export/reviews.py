"""Review pages of $export, built by the SCRIPT from the kit (design 4.5, Đ1).

`build(kit, stage)` returns the page spec (gui.review_page/2) the review
server shows. Nobody hands it images or a question: what the user sees comes
from the state, the plan, the manifest and the files on disk. `decision(...)`
reads the answers back from the signed ledger, for the files as they are NOW
(an answer about other bytes counts as no answer).

plan_review       per screen, the components with a crop of the approved target
                  each, and the number of images that will be generated (Q3). The
                  placeholders of the plan (S5: an ad slot drawn on the demo) are
                  shown hatched and named "KHÔNG xuất"; the user signs the plan with them.
nineslice_review  per stretchable sprite: the demo crop, the sprite and its 9-slice
                  at the smallest and the largest real placement (S1). "Không dùng
                  9-slice" makes the component a fixed sprite.
sprite_review     the sprite table on a light and a dark ground, each assembled
                  screen next to its demo, and one demo / assembled pair per component
                  the measurement put in the review band or, M8 (user, 05/12), that was
                  generated again, is clean and differs from the demo in drawing or place
                  ("ĐƯA BẠN XEM", with the reason in plain words). A blocked component
                  (a structural error) is never on this page: it was sent back before
                  (user, 04/12).
Every image written for a page is journalled, so `reset` removes it.
"""

from __future__ import annotations

import io as _io
from pathlib import Path

from ..gates import data_export as G
from ..kit import io, paths
from ..policy import policy as P
from ..runner import specs
from ..state import stages as S
from ..state import store

STAGES = ("plan_review", "nineslice_review", "sprite_review", "psd_review")
WORK = "export/work/plan_review"
WORK_NINE = "export/work/nineslice_review"
WORK_SPRITES = "export/work/sprite_review"
WORK_REVIEW = "export/work/psd_review"
_COLORS = [(230, 60, 60), (40, 140, 230), (40, 170, 90), (230, 150, 30), (150, 80, 220), (20, 170, 170)]
_MASTER = {"generate": "gen mới", "reuse": "dùng lại", "crop_clean": "cắt từ demo", "derived": "suy ra"}


def _png(image) -> bytes:
    buf = _io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


def _commit(kit: paths.Kit, files: dict[str, bytes]) -> None:
    """Write the images of a page through the journal (only the ones that changed)."""
    todo = {rel: data for rel, data in files.items() if kit.sha(rel) != io.sha256_bytes(data)}
    if not todo:
        return

    def mutate(tx: store.Tx) -> None:
        for rel, data in todo.items():
            tx.write_bytes(rel, data)

    store.update(kit, mutate, "review.page", "export")


def _run(kit_root: Path, stage: str) -> tuple[paths.Kit, dict]:
    if stage not in STAGES:
        raise ValueError(f"trang duyệt của stage {stage!r} chưa có trong bản này")
    kit = paths.Kit(kit_root)
    state = store.load(kit)
    run = state["runs"].get("export")
    if state.get("current") != "export" or not run or run.get("status") != "active":
        raise ValueError("lệnh export chưa chạy")
    if S.find_stale(kit.root, "export", run):
        raise ValueError("đầu vào đã đổi; gọi `export next`")
    first = next((n for n in S.order("export", run)
                  if ((run.get("stages") or {}).get(n) or {}).get("status") not in ("passed", "skipped")), None)
    if first != stage:
        raise ValueError(f"chưa tới bước duyệt {stage} (đang ở {first}); gọi `export next`")
    return kit, run


def build(kit_root: Path, stage: str) -> dict:
    kit, run = _run(Path(kit_root), stage)
    files: dict[str, bytes] = {}
    spec = {"plan_review": _plan_page, "nineslice_review": _nine_page, "sprite_review": _sprite_page,
            "psd_review": _psd_page}[stage](kit, run, files)
    _commit(kit, files)
    return spec


def decision(kit: paths.Kit, run: dict, stage: str = "plan_review") -> dict:
    return {"plan_review": plan_decision, "nineslice_review": nine_decision,
            "sprite_review": sprite_decision, "psd_review": psd_decision}[stage](kit, run)


def _answers(kit: paths.Kit, subs: list[dict]) -> dict:
    """The record in force of every subject whose binds still match: {"ledger_ok", "ledger_codes",
    "found": {subject id: record}, "notes": [rejections]}."""
    from ..ask import approvals as AP

    eff = AP.effective(kit.root)
    found, notes = {}, []
    for s in subs:
        rec = eff["records"].get((s["kind"], s["type"], s["subject"]))
        if rec is None or any((rec.get("binds") or {}).get(k) != v for k, v in s["binds"].items()):
            continue
        found[s["subject"]] = rec
        if rec["answer"]["value"] != "approve":
            notes.append({"subject": s["subject"], "type": s["type"], "layout": s.get("layout"),
                          "component": s.get("component"), "note": rec["answer"].get("note"),
                          "approval_id": rec["id"], "at": rec["at"]})
    return {"ledger_ok": eff["ok"], "ledger_codes": eff["codes"], "found": found, "notes": notes}


def _require(subs: list[dict]) -> list[dict]:
    return [{"kind": s["kind"], "subject": s["subject"], "binds": s["binds"]} for s in subs]


# ================================================================ plan_review

def subjects(run: dict, plan: dict, plan_sha: str) -> list[dict]:
    """What the user must approve, and what data.approval_signed then requires."""
    total = plan["image_gen_total"]
    out = [{"kind": "production_plan", "subject": run["run_id"], "type": "plan",
            "binds": {"plan_sha256": plan_sha, "image_gen_max": total}}]
    for layout in plan["targets"]:
        out.append({"kind": "production_plan", "subject": f"{run['run_id']}/{layout}", "type": "plan_layout",
                    "layout": layout, "binds": {"plan_sha256": plan_sha}})
    return out


def _line(cid: str, c: dict, layout: str) -> str:
    boxes = [p for p in c["placements"] if p.get("layout") == layout]
    axes = G.axes_of(c)
    size = "×".join(str(v) for v in c.get("export_size") or [])
    labels = ", ".join(sorted({str(p["label"]) for p in boxes if p.get("label")}))
    return (f"{cid:<28} {c['role']:<16} {'chung' if c['layer'] == 'base' else 'riêng':<6} "
            f"{('giãn ' + axes) if axes else 'cố định':<9} {size:<10} {_MASTER.get((c.get('master') or {}).get('kind'), '?'):<12} "
            f"×{len(boxes)}" + (f"  chữ: {labels}" if labels else "")
            + (f"  state: {', '.join(c['states'])}" if c.get("states") != ["normal"] else ""))


def _plan_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    from PIL import Image, ImageDraw

    plan_sha = kit.sha(paths.PLAN)
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    comps = plan["components"]
    work = f"{WORK}/{plan_sha[:12]}"
    subs = subjects(run, plan, plan_sha)
    total = plan["image_gen_total"]
    reserve = default_reserve(plan)
    base = sorted(cid for cid, c in comps.items() if c["layer"] == "base")
    sheets = [f"  {name}: {', '.join(s['components'])}  →  {s['image_gen']} ảnh" for name, s in plan["sheets"].items()]
    reuse = [f"  {r['component']}  ←  {r['from']}" for r in plan.get("reuse") or []]
    redraw = [f"  Màn {t['screen']} ({layout}): chế độ vẽ lại (ngưỡng so với demo được nới)"
              for layout, t in plan["targets"].items() if t.get("fidelity_mode") == "redraw"]
    made = _already_made(kit, run, plan)
    from . import plan as PL

    held = PL.placeholders(plan)
    hints = PL.placeholder_hints(kit, plan)
    warn_ratio = float(P.load().runner("plan.placeholder_area_warn_ratio"))
    overview = "\n".join(
        [f"Số ảnh sẽ gen: {total}", f"Số component: {len(comps)} (dùng chung: {len(base)})", ""]
        + ([f"Vùng giữ chỗ KHÔNG xuất: {len(held)} ("
            + ", ".join(f"{PL.KIND_LABEL.get(h['kind'], h['kind'])} trên màn {plan['targets'][h['layout']]['screen']}"
                        for h in held) + "). Không gen, không có sprite, không vào gói giao.", ""] if held else [])
        + ([f"KẾ HOẠCH SỬA LẠI TRONG LÚC SẢN XUẤT: đã gen {made['used']} ảnh. {made['kept']} component dùng lại ảnh "
            f"đã có (chỉ cắt lại theo box / kiểu co giãn mới); cần gen thêm: {made['need']} ảnh.",
            "Component phải sửa trong kế hoạch: " + (", ".join(made["changed"]) or "không có"), ""] if made else [])
        + ["Các sheet gen:"] + (sheets or ["  (không gen ảnh nào)"])
        + (["", "Dùng lại, không gen:"] + reuse if reuse else [])
        + ["", "Component dùng chung: " + (", ".join(base) or "không có")]
        + (["", "Màn bạn đánh dấu vẽ lại trong form:"] + redraw if redraw else [])
        + ["", f"Dự phòng cho lần gen lại khi ảnh hỏng: đề xuất {reserve} ảnh (1 lượt cho mỗi sheet). "
               "Sửa số này ở ô bên dưới nếu muốn; gen quá tổng này thì phải hỏi lại bạn."])
    items = [{"subject": {"type": subs[0]["type"], "id": subs[0]["subject"]},
              "title": "Tổng quan kế hoạch", "binds": subs[0]["binds"],
              "question": f"Đồng ý gen tối đa {total} ảnh theo kế hoạch này, cộng phần dự phòng bên dưới?",
              "text": overview, "reject_label": "Yêu cầu sửa kế hoạch",
              "inputs": [{"id": "retry_reserve", "type": "int", "label": "Số ảnh dự phòng cho lần gen lại",
                          "default": reserve, "min": 0, "max": reserve_max(plan)}]}]
    header = f"{'component':<28} {'vai':<16} {'master':<6} {'co giãn':<9} {'xuất (px)':<10} {'nguồn':<12} số chỗ"
    for sub in subs[1:]:
        layout = sub["layout"]
        target = plan["targets"][layout]
        demo = Image.open(kit.path(target["image"])).convert("RGB")
        marked = demo.copy()
        draw = ImageDraw.Draw(marked)
        images = [{"role": "demo", "path": target["image"], "label": "Demo đã duyệt"}]
        rows, crops = [], []
        here = [(cid, c) for cid, c in comps.items() if any(p.get("layout") == layout for p in c["placements"])]
        for n, (cid, c) in enumerate(here):
            color = _COLORS[n % len(_COLORS)]
            boxes = [p["box"] for p in c["placements"] if p.get("layout") == layout]
            for b in boxes:
                draw.rectangle([b[0], b[1], b[0] + b[2] - 1, b[1] + b[3] - 1], outline=color, width=max(2, demo.width // 360))
            b = max(boxes, key=lambda v: v[2] * v[3])
            x0, y0 = max(0, int(b[0])), max(0, int(b[1]))
            x1, y1 = min(demo.width, int(b[0] + b[2])), min(demo.height, int(b[1] + b[3]))
            rel = f"{work}/{layout}/{cid}.png"
            files[rel] = _png(demo.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1))))
            crops.append({"role": "build", "path": rel, "label": f"{cid} ({c['role']})"})
            rows.append(_line(cid, c, layout))
        here_held = [h for h in held if h["layout"] == layout]
        held_rows = []
        for n, h in enumerate(here_held):
            x, y, w, h_ = (int(round(v)) for v in h["box"])
            gray, step = (110, 110, 110), max(16, demo.width // 40)
            for k in range(step, w + h_, step):                        # hatched: plainly not a component
                draw.line([x + min(k, w), y + max(0, k - w), x + max(0, k - h_), y + min(k, h_)], fill=gray, width=2)
            draw.rectangle([x, y, x + w - 1, y + h_ - 1], outline=gray, width=max(3, demo.width // 270))
            rel_ph = f"{work}/{layout}/_placeholder_{n + 1}.png"
            files[rel_ph] = _png(demo.crop((max(0, x), max(0, y), min(demo.width, x + w), min(demo.height, y + h_))))
            label = PL.KIND_LABEL.get(h["kind"], str(h["kind"]))
            crops.append({"role": "demo", "path": rel_ph, "label": f"{label} — KHÔNG xuất"})
            held_rows.append(f"  {label} — không xuất: box [{x}, {y}, {w}, {h_}]"
                             + (f" — {h['note']}" if h["note"] else ""))
        share = sum(h["box"][2] * h["box"][3] for h in here_held) / float(demo.width * demo.height)
        warn = (f"CẢNH BÁO: vùng giữ chỗ chiếm {share:.0%} diện tích màn (trên {warn_ratio:.0%}). Phần này sẽ KHÔNG "
                "được xuất; xem kỹ nó có đúng chỉ là ô quảng cáo không.") if share > warn_ratio else None
        hint_rows = [f"  Máy đọc thấy chữ quảng cáo ({', '.join(x['words'])}) ở box {x['box'] or x['text_box']}"
                     + (f", đang lập thành component {', '.join(x['components'])}" if x.get("components") else "")
                     + ". Nếu đây là ô giữ chỗ quảng cáo và không cần xuất, bấm \"Yêu cầu sửa kế hoạch\" và ghi rõ."
                     for x in hints if x["layout"] == layout]
        rel = f"{work}/{layout}/_overview.png"
        files[rel] = _png(marked)
        layer_rows, layer_png = _layers_view(plan, layout, demo)
        rel_layers = f"{work}/{layout}/_layers.png"
        if layer_png:
            files[rel_layers] = layer_png
        demo.close()
        texts = [f"  \"{t.get('text')}\"" for t in plan.get("texts") or [] if isinstance(t, dict) and t.get("layout") == layout]
        mode = " — chế độ vẽ lại (ngưỡng nới)" if target.get("fidelity_mode") == "redraw" else ""
        items.append({"subject": {"type": sub["type"], "id": sub["subject"], "layout": layout, "screen": target["screen"]},
                      "title": f"Màn {target['screen']} ({layout}){mode}", "binds": sub["binds"],
                      **({"verdict": f"Màn {target['screen']}: chế độ vẽ lại (ngưỡng nới), bạn đã chọn trong form; "
                                     "bản ghép được so với demo bằng ngưỡng nới hơn."} if mode else {}),
                      "question": f"Danh sách component của màn {target['screen']} đã đúng và đủ chưa?",
                      "text": "\n".join([header] + rows + (["", "Chữ tách riêng (live text):"] + texts if texts else [])
                                        + (["", "Vùng giữ chỗ quảng cáo — KHÔNG xuất (gạch chéo trên ảnh; không gen, không "
                                            "sprite, không vào gói giao):"] + held_rows if held_rows else [])
                                        + ([warn] if warn else [])
                                        + (["", "Các lớp đè nhau (mỗi lớp được dựng NGUYÊN HÌNH; lớp dưới liền mạch dưới lớp "
                                            "trên, vùng bị che lấp bằng chất liệu của chính nó — xem ảnh \"Các lớp đè nhau\"):"]
                                           + layer_rows if layer_rows else [])
                                        + (["", "Gợi ý của máy (không tự quyết):"] + hint_rows if hint_rows else [])),
                      **({"placeholders": here_held} if here_held else {}),
                      **({"placeholder_warning": warn} if warn else {}),
                      **({"layers": layer_rows} if layer_rows else {}),
                      "images": images + [{"role": "build", "path": rel, "label": "Vùng từng component"}]
                                + ([{"role": "build", "path": rel_layers,
                                     "label": "Các lớp đè nhau: nét liền = hình nguyên của lớp dưới, nét đứt = lớp trên, "
                                              "gạch chéo = phần bị che sẽ được dựng lại"}] if layer_png else []) + crops,
                      "reject_label": "Yêu cầu sửa kế hoạch"})
    return {"schema": "gui.review_page/2", "kind": "production_plan", "title": "Duyệt kế hoạch sản xuất sprite",
            "intro": ("Kế hoạch được sửa lại trong lúc sản xuất (sprite sạch nhưng box / kiểu co giãn trong kế hoạch "
                      "không khớp). Ảnh đã gen được dùng lại; duyệt để làm tiếp, hoặc ghi rõ cần sửa gì." if made else
                      "Đây là danh sách sprite sẽ làm cho từng màn, cắt từ demo bạn đã duyệt, và số ảnh sẽ gen. "
                      "Chưa có ảnh nào được gen. Duyệt để bắt đầu sản xuất, hoặc ghi rõ cần sửa gì."),
            "blocks": {"command": "export", "stage": "plan_review"}, "run_id": run["run_id"], "items": items}


def _layers_view(plan: dict, layout: str, demo) -> tuple[list[str], bytes | None]:
    """M9: the layers that cover each other on one screen, for the plan page: text rows (lower < upper,
    how the order is known, whose material shows around the upper one) and the demo with the WHOLE
    outline of every lower layer drawn over it. Pairs where one box simply holds the other (an icon
    in a panel) are counted, not listed one by one."""
    import numpy as np
    from PIL import ImageDraw

    from ..gates import _plan_layers as PLY

    params = P.load().effective_params("data.component_plan").params
    pairs = [p for p in PLY.pairs(plan, layout, params) if p["kind"] == "overlap"]
    rgb = np.asarray(demo)
    listed, nested = [], {}
    for p in pairs:
        ar = PLY.around(rgb, p["below_box"], p["above_box"])
        if p["nested"] and ar.get("belongs_to") != "below":
            nested.setdefault(p["below_component"], []).append(p["above_component"])
        else:
            listed.append((p, ar))
    if not listed and not nested:
        return [], None
    rows = []
    for p, ar in listed:
        how = {"z": "theo z của plan", "role": "đoán theo vai", "size": "đoán theo cỡ"}[p["order_by"]]
        c = [int(round(v)) for v in p["covered"]]
        rows.append(f"  DƯỚI {p['below_component']:<20} TRÊN {p['above_component']:<20} ({how}); phần bị che "
                    f"[{c[0]}, {c[1]}, {c[2]}, {c[3]}]"
                    + (f"; quanh {p['above_component']} trên demo là chất liệu của {p['below_component']} (màu {ar['rim']}): "
                       "thuộc lớp dưới, lấp đặc" if ar.get("belongs_to") == "below" else ""))
    for low, ups in nested.items():
        rows.append(f"  {low}: {len(dict.fromkeys(ups))} component nằm gọn bên trong, đặt đè lên ("
                    + ", ".join(list(dict.fromkeys(ups))[:8]) + ("…" if len(dict.fromkeys(ups)) > 8 else "") + ")")
    if not listed:
        return rows, None
    im = demo.copy()
    draw = ImageDraw.Draw(im)
    width = max(3, im.width // 300)
    for n, (p, _) in enumerate(listed):
        color = _COLORS[n % len(_COLORS)]
        bx, by, bw, bh = p["below_box"]
        ux, uy, uw, uh = p["above_box"]
        cx, cy, cw, ch = p["covered"]
        step = max(10, im.width // 90)
        for k in range(0, int(cw + ch), step):                    # hatched: hidden on the demo, drawn again
            draw.line([cx + min(k, cw), cy + max(0, k - cw), cx + max(0, k - ch), cy + min(k, ch)], fill=color, width=1)
        draw.rectangle([bx, by, bx + bw - 1, by + bh - 1], outline=color, width=width)
        dash = max(8, im.width // 120)
        for x in range(int(ux), int(ux + uw), 2 * dash):
            draw.line([x, uy, min(x + dash, ux + uw), uy], fill=color, width=width)
            draw.line([x, uy + uh - 1, min(x + dash, ux + uw), uy + uh - 1], fill=color, width=width)
        for y in range(int(uy), int(uy + uh), 2 * dash):
            draw.line([ux, y, ux, min(y + dash, uy + uh)], fill=color, width=width)
            draw.line([ux + uw - 1, y, ux + uw - 1, min(y + dash, uy + uh)], fill=color, width=width)
    return rows, _png(im)


def _already_made(kit: paths.Kit, run: dict, plan: dict) -> dict | None:
    """For a plan handed in again after images were generated: how many images exist, how many
    components keep the image they have, how many new images the plan still needs, and which
    components the correction was asked for. None for a first plan (nothing generated yet)."""
    from . import masters as M

    used = M.counted(run)
    if not used:
        return None
    units = M.units_of(run)
    comps = specs.sprite_components(plan)
    kept = sum(1 for cid in comps if (units.get(cid) or {}).get("status") in ("cut", "passed"))
    changed = sorted(cid for cid in comps if isinstance((units.get(cid) or {}).get("plan_fix"), dict))
    return {"used": used, "kept": kept, "need": len(M.open_requests(plan, units)), "changed": changed}


def default_reserve(plan: dict) -> int:
    """B4: the retry reserve proposed on the plan page: policy turns per sheet (default +1 per sheet)."""
    per = int(P.load().runner("export.retry_reserve_per_sheet"))
    return per * len(plan.get("sheets") or {})


def reserve_max(plan: dict) -> int:
    """The most the page accepts: the images of the plan once more (a whole second try)."""
    return max(default_reserve(plan), int(plan.get("image_gen_total") or 0))


def plan_decision(kit: paths.Kit, run: dict) -> dict:
    """{"status": "none" | "approved" | "rejected", "require", "notes", "plan_sha256", "image_gen_max",
    "retry_reserve"} from the ledger, for the plan as it is on disk NOW (an answer about another plan
    sha counts as none). The reserve is the number the user approved on the page (binds.retry_reserve)."""
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    plan_sha = kit.sha(paths.PLAN)
    subs = subjects(run, plan, plan_sha)
    got = _answers(kit, subs)
    rec = got["found"].get(subs[0]["subject"])
    reserve = (rec.get("binds") or {}).get("retry_reserve") if rec else None
    out = {"status": "none", "plan_sha256": plan_sha, "image_gen_max": plan["image_gen_total"], "notes": got["notes"],
           "retry_reserve": reserve if isinstance(reserve, int) and not isinstance(reserve, bool) else 0,
           "require": _require(subs), "ledger_ok": got["ledger_ok"], "ledger_codes": got["ledger_codes"]}
    if out["notes"]:
        out["status"] = "rejected"
    elif len(got["found"]) == len(subs):
        out["status"] = "approved"
    return out


# =========================================================== nineslice_review

def nine_subjects(kit: paths.Kit, run: dict) -> list[dict]:
    """One subject per element the manifest holds a 9-slice for; bound to the bytes of its canvas."""
    manifest = kit.read_json_opt(paths.MANIFEST) or {"elements": {}}
    out = []
    for key, e in manifest["elements"].items():
        ns = e.get("nine_slice")
        if ns:
            out.append({"kind": "nineslice", "type": "element", "subject": key, "component": e["component"],
                        "binds": {"run_id": run["run_id"], "canvas_sha256": ns["canvas_sha256"],
                                  "borders": [ns["left"], ns["right"], ns["top"], ns["bottom"]]}})
    return out


def nine_decision(kit: paths.Kit, run: dict) -> dict:
    """{"status": "none" | "approved" | "rejected" (some refused: they become fixed sprites),
    "undecided", "approved", "rejected", "require"}."""
    subs = nine_subjects(kit, run)
    got = _answers(kit, subs)
    approved = [s for s in subs if s["subject"] in got["found"] and got["found"][s["subject"]]["answer"]["value"] == "approve"]
    rejected = [n for n in got["notes"]]
    undecided = [s["subject"] for s in subs if s["subject"] not in got["found"]]
    status = "rejected" if rejected else "none" if undecided else "approved"
    return {"status": status, "subjects": len(subs), "undecided": undecided, "rejected": rejected,
            "approved": {s["subject"]: got["found"][s["subject"]]["id"] for s in approved},
            "require": _require(approved), "ledger_ok": got["ledger_ok"], "ledger_codes": got["ledger_codes"]}


def _nine_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    from PIL import Image

    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    d = nine_decision(kit, run)
    todo = [s for s in nine_subjects(kit, run) if s["subject"] in d["undecided"]]
    if not todo:
        raise ValueError("không còn 9-slice nào chờ duyệt; gọi `export next`")
    items = []
    for s in todo:
        e = manifest["elements"][s["subject"]]
        ns, cid = e["nine_slice"], e["component"]
        comp = plan["components"][cid]
        place = max(comp["placements"], key=lambda p: p["box"][2] * p["box"][3])
        target = plan["targets"][place["layout"]]
        with Image.open(kit.path(target["image"])) as demo:
            x, y, w, h = (int(round(v)) for v in place["box"])
            crop = demo.convert("RGB").crop((max(0, x), max(0, y), min(demo.width, x + w), min(demo.height, y + h)))
        rel = f"{WORK_NINE}/{ns['canvas_sha256'][:12]}/{cid}__demo.png"
        files[rel] = _png(crop)
        sizes = ns.get("preview_sizes") or {}
        lo, hi = sizes.get("min") or ["?", "?"], sizes.get("max") or ["?", "?"]
        synth = [{"x": "ngang", "y": "dọc"}.get(a, a) for a in sizes.get("synthetic") or []]
        kind = "minh họa" if synth else "thật"
        extra = (f"\nTrong các màn component chỉ có một cỡ theo chiều {', '.join(synth)}; hai bản xem thử dưới đây "
                 "co và giãn thêm theo chiều đó (cỡ minh họa) để thấy cách nó co giãn.") if synth else ""
        corner = (ns.get("preview") or {}).get("corner")
        items.append({
            "subject": {"type": "element", "id": s["subject"]}, "title": f"{cid} ({comp['role']})",
            "binds": s["binds"], "question": f"Dùng 9-slice cho {cid}?",
            "text": (f"Sprite gọn: {e['width']}×{e['height']} px. Border giữ nguyên: trái {ns['left']}, phải {ns['right']}, "
                     f"trên {ns['top']}, dưới {ns['bottom']} px.\nTrong các màn, component này co giãn từ "
                     f"{lo[0]}×{lo[1]} đến {hi[0]}×{hi[1]} px." + extra),
            "images": [{"role": "demo", "path": rel, "label": f"Demo ({place['layout']})"},
                       {"role": "build", "path": e["file"], "label": f"Sprite gọn {e['width']}×{e['height']}"},
                       {"role": "build", "path": ns["preview"]["min"], "label": f"Cỡ nhỏ nhất ({kind}) {lo[0]}×{lo[1]}"},
                       {"role": "build", "path": ns["preview"]["max"], "label": f"Cỡ lớn nhất ({kind}) {hi[0]}×{hi[1]}"}]
                      + ([{"role": "build", "path": corner, "label": "Góc trên trái ở cỡ lớn nhất, phóng to"}]
                         if corner else []),
            "reject_label": "Không dùng 9-slice"})
    return {"schema": "gui.review_page/2", "kind": "nineslice", "title": "Duyệt 9-slice",
            "intro": "Mỗi component co giãn được xuất thành một sprite gọn; trong game nó được kéo giãn phần giữa, "
                     "hai đầu và góc giữ nguyên. Xem bản ở cỡ nhỏ nhất và lớn nhất thật trong các màn. "
                     "Chọn \"Không dùng 9-slice\" nếu component này không nên co giãn: nó sẽ được xuất nguyên cỡ.",
            "blocks": {"command": "export", "stage": "nineslice_review"}, "run_id": run["run_id"], "items": items}


# ============================================================== sprite_review

def _sprite_context(kit: paths.Kit, run: dict) -> dict:
    report = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    if report["run_id"] != run["run_id"]:
        raise ValueError("bản ghép thuộc lượt khác; gọi `export next`")
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    used: dict[str, list[str]] = {}
    for layout in report["layouts"]:
        doc = kit.read_json(f"{paths.MOCKUPS_DIR}/{layout}.json", "gui.layout/2")
        for item in doc["items"]:
            used.setdefault(item["element"], [])
            if layout not in used[item["element"]]:
                used[item["element"]].append(layout)
    sprites = {key: kit.sha(manifest["elements"][key]["file"]) for key in sorted(used)}
    return {"report": report, "manifest": manifest, "used": used, "sprites": sprites}


def sprite_subjects(kit: paths.Kit, run: dict, ctx: dict | None = None) -> list[dict]:
    ctx = ctx or _sprite_context(kit, run)
    report, manifest = ctx["report"], ctx["manifest"]
    out = [{"kind": "sprite_review", "type": "sprite_set", "subject": run["run_id"],
            "binds": {"run_id": run["run_id"], "sprites": ctx["sprites"]}}]
    for layout, row in report["layouts"].items():
        out.append({"kind": "sprite_review", "type": "layout_render", "subject": layout, "of_layout": layout,
                    "binds": {"run_id": run["run_id"], "render_sha256": kit.sha(row["render"]["path"]),
                              "target_sha256": row["target"]["sha256"]}})
        for cid in row.get("needs_review") or []:
            src = cid
            plan_key = next((i for i in manifest["elements"] if manifest["elements"][i]["component"] == src), None)
            out.append({"kind": "sprite_review", "type": "component", "subject": f"{layout}/{cid}",
                        "of_layout": layout, "component": cid,
                        "binds": {"run_id": run["run_id"], "render_sha256": kit.sha(row["render"]["path"]),
                                  "sprite_sha256": ctx["sprites"].get(plan_key)}})
    return out


def sprite_decision(kit: paths.Kit, run: dict) -> dict:
    """{"status": "none" | "approved" | "rejected", "notes", "require", "set_record"}."""
    ctx = _sprite_context(kit, run)
    subs = sprite_subjects(kit, run, ctx)
    got = _answers(kit, subs)
    status = "rejected" if got["notes"] else "approved" if len(got["found"]) == len(subs) else "none"
    return {"status": status, "notes": got["notes"], "require": _require(subs), "sprites": ctx["sprites"],
            "set_record": got["found"].get(run["run_id"]), "manifest": ctx["manifest"], "used": ctx["used"],
            "report": ctx["report"], "ledger_ok": got["ledger_ok"], "ledger_codes": got["ledger_codes"]}


def _sheets(kit: paths.Kit, manifest: dict, keys: list[str]) -> list[tuple[str, bytes]]:
    """The sprite table: every sprite on a light and on a dark ground, with its name and size."""
    from PIL import Image, ImageDraw, ImageFont

    cell = int(P.load().runner("review.sheet_cell_px"))
    font = ImageFont.load_default(12)
    cols = max(1, min(6, int(len(keys) ** 0.5 + 0.999)))
    out = []
    per_page = cols * 6
    for page, start in enumerate(range(0, len(keys), per_page), 1):
        chunk = keys[start:start + per_page]
        rows = -(-len(chunk) // cols)
        for tone, ground, ink in (("light", (242, 242, 242), (30, 30, 30)), ("dark", (32, 32, 36), (235, 235, 235))):
            sheet = Image.new("RGBA", (cols * (cell + 16) + 16, rows * (cell + 44) + 16), ground + (255,))
            draw = ImageDraw.Draw(sheet)
            for n, key in enumerate(chunk):
                e = manifest["elements"][key]
                with Image.open(kit.path(e["file"])) as im:
                    sprite = im.convert("RGBA")
                scale = min(1.0, cell / sprite.width, cell / sprite.height)
                if scale < 1.0:
                    sprite = sprite.convert("RGBa").resize((max(1, round(sprite.width * scale)),
                                                            max(1, round(sprite.height * scale))), Image.LANCZOS).convert("RGBA")
                cx, cy = 16 + (n % cols) * (cell + 16), 16 + (n // cols) * (cell + 44)
                sheet.alpha_composite(sprite, (cx + (cell - sprite.width) // 2, cy + (cell - sprite.height) // 2))
                draw.text((cx, cy + cell + 4), e["component"][:24], fill=ink, font=font)
                draw.text((cx, cy + cell + 20), f"{e['width']}x{e['height']}" + (" 9s" if e.get("nine_slice") else "")
                          + ("" if scale == 1.0 else f" (thu {scale:.2f})"), fill=ink, font=font)
            out.append((f"sheet_{tone}_{page}.png", _png(sheet.convert("RGB"))))
    return out


def _sprite_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    from PIL import Image

    ctx = _sprite_context(kit, run)
    report, manifest = ctx["report"], ctx["manifest"]
    blocked = sorted(c for c, v in report["components"].items() if v["verdict"] == "block")
    if blocked:                                   # a block is never shown as "please look" (user, 04/12)
        raise ValueError("còn component bị chặn (" + ", ".join(blocked) + "); gọi `export next` để làm lại")
    subs = sprite_subjects(kit, run, ctx)
    digest = io.sha256_json({"sprites": ctx["sprites"], "renders": [s["binds"].get("render_sha256") for s in subs]})[:12]
    work = f"{WORK_SPRITES}/{digest}"
    keys = list(ctx["sprites"])
    sheet_images = []
    for name, data in _sheets(kit, manifest, keys):
        files[f"{work}/{name}"] = data
        sheet_images.append({"role": "build", "path": f"{work}/{name}",
                             "label": "Nền sáng" if "light" in name else "Nền tối"})
    table = "\n".join(f"{manifest['elements'][k]['component']:<28} {manifest['elements'][k]['plan_role']:<16} "
                      f"{manifest['elements'][k]['width']}×{manifest['elements'][k]['height']:<6} "
                      f"{'9-slice' if manifest['elements'][k].get('nine_slice') else 'cố định':<8} "
                      f"{', '.join(ctx['used'][k])}" for k in keys)
    items = [{"subject": {"type": "sprite_set", "id": run["run_id"]}, "title": f"Bảng sprite ({len(keys)} sprite)",
              "binds": subs[0]["binds"], "question": "Các sprite này đã sạch và đúng chưa?",
              "verdict": "Máy đo: mọi sprite đã qua cổng trim, chia hết 4, alpha, nền trong suốt, tách vai, "
                         "không chữ nướng, kích thước tối ưu.",
              "text": f"{'component':<28} {'vai':<16} {'cỡ (px)':<10} {'loại':<8} màn dùng\n" + table,
              "images": sheet_images, "reject_label": "Yêu cầu sửa sprite"}]
    for s in subs[1:]:
        layout = s["of_layout"]
        row = report["layouts"][layout]
        if s["type"] == "layout_render":
            n_review = len(row.get("needs_review") or [])
            items.append({"subject": {"type": s["type"], "id": s["subject"], "screen": row["screen"]},
                          "title": f"Màn {row['screen']} ({layout}) ghép lại từ sprite", "binds": s["binds"],
                          "question": f"Bản ghép của màn {row['screen']} có đúng với demo không?",
                          "verdict": f"Máy đo: {len(row['components']) - n_review} component đạt, {n_review} cần bạn xem. "
                                     "Chữ là live text, có thể khác font của demo."
                                     + (f" {len(row['placeholders'])} vùng giữ chỗ quảng cáo trên demo không được ghép "
                                        "(không xuất, theo kế hoạch bạn đã duyệt): chỗ đó để trống."
                                        if row.get("placeholders") else ""),
                          "images": [{"role": "demo", "path": row["target"]["path"], "label": "Demo đã duyệt"},
                                     {"role": "build", "path": row["render"]["path"], "label": "Ghép từ sprite"}],
                          "reject_label": "Yêu cầu sửa"})
            continue
        cid = s["component"]
        comp_row = row["components"][cid]
        boxes = [r["box"] for r in comp_row["regions"].values() if r.get("box")]
        doc = kit.read_json(f"{paths.MOCKUPS_DIR}/{layout}.json")
        if not boxes:
            boxes = [[i["x"], i["y"], i["x"] + i["w"], i["y"] + i["h"]] for i in doc["items"] if i["component"] == cid]
        pad = 8
        x0, y0 = min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad
        x1, y1 = max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad
        pair = {}
        for role, src in (("demo", row["target"]["path"]), ("build", row["render"]["path"])):
            with Image.open(kit.path(src)) as im:
                box = (max(0, int(x0)), max(0, int(y0)), min(im.width, int(x1)), min(im.height, int(y1)))
                rel = f"{work}/{layout}/{cid}__{role}.png"
                files[rel] = _png(im.convert("RGB").crop(box))
                pair[role] = rel
        worst = min((r["ssim"] for r in comp_row["regions"].values() if r.get("ssim") is not None), default=None)
        de = max((r["delta_e"] for r in comp_row["regions"].values() if r.get("delta_e") is not None), default=None)
        shown = comp_row.get("shown") or []
        if shown:                                 # M8: clean, regenerated, differs from the demo: the user decides
            items.append({"subject": {"type": "component", "id": s["subject"], "of_layout": layout, "component": cid},
                          "title": f"ĐƯA BẠN XEM — {cid} trên màn {row['screen']}", "binds": s["binds"],
                          "question": f"{cid} vẽ lại như bên phải có chấp nhận được so với demo bên trái không?",
                          "verdict": "Máy đo: sprite cắt sạch và đã qua mọi cổng sprite, nhưng khác demo — "
                                     + "; ".join(shown) + ". Không tự chặn, không tự gen lại: bạn quyết.",
                          "text": "Lý do đưa bạn xem:\n" + "\n".join("  " + x for x in shown)
                                  + "\nNếu chưa đạt, bấm nút từ chối và ghi rõ muốn gì: \"dời / đổi cỡ\" (sửa box trong kế "
                                    "hoạch, không tốn ảnh) hay \"vẽ lại\" (gen lại, tốn một ảnh).",
                          "images": [{"role": "demo", "path": pair["demo"], "label": f"Demo đã duyệt — vùng {cid}"},
                                     {"role": "build", "path": pair["build"],
                                      "label": f"Bản ghép từ sprite gen lại — vùng {cid}"}],
                          "shown": shown, "reject_label": "Chưa đạt (ghi rõ: dời / đổi cỡ, hay vẽ lại)"})
            continue
        items.append({"subject": {"type": "component", "id": s["subject"], "of_layout": layout, "component": cid},
                      "title": f"{cid} trên màn {row['screen']}", "binds": s["binds"],
                      "question": f"{cid} ghép lại có chấp nhận được so với demo không?",
                      "verdict": f"Máy đo: SSIM {worst}, ΔE {de} (cần bạn xem)",
                      "images": [{"role": "demo", "path": pair["demo"], "label": "Demo"},
                                 {"role": "build", "path": pair["build"], "label": "Ghép từ sprite"}],
                      "reject_label": "Làm lại component này"})
    return {"schema": "gui.review_page/2", "kind": "sprite_review", "title": "Duyệt sprite",
            "intro": "Đây là các sprite sẽ giao và các màn ghép lại từ chính các sprite đó. Component mà máy đo "
                     "thấy khác demo được đưa riêng để bạn xem; mục ghi \"ĐƯA BẠN XEM\" là sprite gen lại, cắt sạch, "
                     "chỉ khác demo ở nét vẽ hoặc lệch vị trí (có ghi lý do). Lỗi cấu trúc (cắt vuông, cắt không "
                     "sạch, nền đục, sprite trống) không được đưa lên đây: chúng đã bị trả về làm lại.",
            "blocks": {"command": "export", "stage": "sprite_review"}, "run_id": run["run_id"], "items": items}


# ================================================================= psd_review

def _psd_qa(kit: paths.Kit, run: dict) -> dict | None:
    from . import psd_stages as PSDS

    doc = kit.read_json_opt(PSDS.QA_FILE)
    return doc if isinstance(doc, dict) and doc.get("run_id") == run["run_id"] else None


def psd_subjects(kit: paths.Kit, run: dict) -> list[dict]:
    """Per PSD layout with components to look at: the screen (bound to the PSD and its render) and
    each of those components. Empty when nothing needs a person (the stage is then skipped)."""
    qa = _psd_qa(kit, run)
    out = []
    for layout, row in sorted(((qa or {}).get("layouts") or {}).items()):
        if not row.get("needs_review") or not row.get("render"):
            continue
        binds = {"run_id": run["run_id"], "psd_sha256": row["psd_sha256"], "render_sha256": kit.sha(row["render"])}
        out.append({"kind": "psd_review", "type": "psd_layout", "subject": layout, "of_layout": layout, "binds": binds})
        for cid in row["needs_review"]:
            out.append({"kind": "psd_review", "type": "component", "subject": f"{layout}/{cid}", "of_layout": layout,
                        "component": cid, "binds": binds})
    return out


def psd_decision(kit: paths.Kit, run: dict) -> dict:
    subs = psd_subjects(kit, run)
    got = _answers(kit, subs)
    status = "rejected" if got["notes"] else "approved" if subs and len(got["found"]) == len(subs) else "none"
    return {"status": status, "notes": got["notes"], "require": _require(subs), "ledger_ok": got["ledger_ok"]}


def _psd_boxes(psd: Path) -> dict:
    from psd_tools import PSDImage

    return {layer.name: list(layer.bbox) for layer in PSDImage.open(psd) if layer.bbox != (0, 0, 0, 0)}


def _psd_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    from PIL import Image

    qa = _psd_qa(kit, run) or {}
    subs = psd_subjects(kit, run)
    if not subs:
        raise ValueError("QA PSD không có component nào cần người xem; gọi `export next`")
    blocked = sorted(f"{l}/{c}" for l, r in qa["layouts"].items() for c in r.get("blocked") or [])
    if blocked:
        raise ValueError("còn component PSD bị chặn (" + ", ".join(blocked) + "); gọi `export next` để làm lại")
    digest = io.sha256_json([s["binds"] for s in subs])[:12]
    work = f"{WORK_REVIEW}/{digest}"
    items = []
    for s in subs:
        layout = s["of_layout"]
        row = qa["layouts"][layout]
        if s["type"] == "psd_layout":
            n = len(row["needs_review"])
            items.append({"subject": {"type": s["type"], "id": layout}, "title": f"PSD màn {layout}",
                          "binds": s["binds"], "question": "PSD dựng trong Photoshop có đúng với màn ghép bạn đã duyệt không?",
                          "verdict": f"Máy đo: {len(row['verdicts']) - n} component đạt, {n} cần bạn xem; "
                                     f"thử sửa trong Photoshop: {len(row.get('trials') or [])} lần, đều hợp lệ"
                                     + (f" (miễn: {', '.join(row['waived_trial_kinds'])})" if row.get("waived_trial_kinds") else "")
                                     + ". Chữ là live text bằng font script chọn, có thể khác nét.",
                          "images": [{"role": "demo", "path": row["target"]["path"], "label": "Màn ghép đã duyệt"},
                                     {"role": "build", "path": row["render"], "label": "PSD (Photoshop render)"}],
                          "reject_label": "Yêu cầu sửa PSD"})
            boxes = _psd_boxes(kit.path(f"export/work/{layout}/psd/{layout}.psd"))
            continue
        cid = s["component"]
        b = boxes.get(cid)
        if not b:
            continue
        pad = 12
        pair = {}
        for role, src in (("demo", row["target"]["path"]), ("build", row["render"])):
            with Image.open(kit.path(src)) as im:
                box = (max(0, b[0] - pad), max(0, b[1] - pad), min(im.width, b[2] + pad), min(im.height, b[3] + pad))
                rel = f"{work}/{layout}/{cid.replace('#', '_').replace('/', '_')}__{role}.png"
                files[rel] = _png(im.convert("RGB").crop(box))
                pair[role] = rel
        why = (row["verdicts"].get(cid) or {}).get("reasons") or []
        items.append({"subject": {"type": "component", "id": s["subject"], "of_layout": layout, "component": cid},
                      "title": f"{cid} trong PSD màn {layout}", "binds": s["binds"],
                      "question": f"{cid} trong PSD có chấp nhận được so với màn ghép đã duyệt không?",
                      "verdict": "Máy đo: " + "; ".join(why),
                      "images": [{"role": "demo", "path": pair["demo"], "label": "Màn ghép đã duyệt"},
                                 {"role": "build", "path": pair["build"], "label": "PSD (Photoshop render)"}],
                      "reject_label": "Chưa đạt (ghi rõ muốn sửa gì)"})
    return {"schema": "gui.review_page/2", "kind": "psd_review", "title": "Duyệt PSD",
            "intro": "PSD được dựng trong Photoshop từ shape, layer effect, Smart Object và live text, rồi đo so với màn "
                     "ghép bạn đã duyệt ở trang sprite. Các mục dưới đây là phần máy đo thấy khác một chút, cần bạn xem. "
                     "Lỗi cấu trúc (cắt vuông, ảnh đè shape, chữ ẩn) không được đưa lên đây: chúng đã bị chặn.",
            "blocks": {"command": "export", "stage": "psd_review"}, "run_id": run["run_id"], "items": items}


# ================================================================= user notes

def user_notes(kit: paths.Kit, run: dict) -> list[dict]:
    """What the user TYPED when refusing something on a review page of this run, for as long as the
    model still has to act on it (real run AS94 05/12: "riêng các demo về ads không cần phải xuất",
    typed next to "Không dùng 9-slice", never reached the model). Read from the signed ledger and the
    units, never from a file the model writes:
    - nineslice_review: a refusal with a note, while its component is still in the plan (a plan
      handed in again without the component ends it);
    - sprite_review: the note of a component sent back, until its new image is handed in.
    The plan page's notes travel with the `fix` action of the plan stage (review_notes).
    -> [{"page", "component", "answer", "note", "approval_id", "at", "text"}], `text` being the line
    shown in `user_notes` of the action."""
    from . import masters as M
    from . import sprites as SP

    plan = kit.read_json_opt(paths.PLAN)
    comps = (plan.get("components") if isinstance(plan, dict) else None) or {}
    out = []
    for key, rec in sorted(SP.nineslice_records(kit, run).items()):
        note = str(rec["answer"].get("note") or "").strip()
        cid = key.rsplit("/", 1)[-1]
        if rec["answer"]["value"] == "approve" or not note or cid not in comps:
            continue
        label = rec["answer"].get("label") or "Không dùng 9-slice"
        out.append({"page": "nineslice_review", "component": cid, "answer": label, "note": note,
                    "approval_id": rec["id"], "at": rec["at"],
                    "text": f"{cid} (trang duyệt 9-slice, người dùng chọn \"{label}\"): {note}"})
    for cid, unit in sorted(M.units_of(run).items()):
        last = (unit.get("attempts") or [{}])[-1]
        note = str(last.get("note") or "").strip()
        if unit.get("status") == "retry" and last.get("stage") == "sprite_review" and note and cid in comps:
            out.append({"page": "sprite_review", "component": cid, "answer": "Làm lại component này", "note": note,
                        "approval_id": None, "at": last.get("at"),
                        "text": f"{cid} (trang duyệt sprite, người dùng yêu cầu làm lại): {note}"})
    return out
