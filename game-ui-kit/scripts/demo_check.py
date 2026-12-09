"""Self-check a mockup demo draft before the user sees it.

    demo_check.py functions <kit> --screen <s> --file <functions.json>
        Save what every element of the screen does, read from the project code and screens
        before drawing: briefs/mockup/functions/<s>.json.
    demo_check.py base <kit> --screen <s> [--set <image> --reason <why>]
        Show or set the screen's best base: the image revisions are patched onto.
    demo_check.py check <kit> --screen <s> --draft <image> --file <elements.json> [--base <image>]
        Measure the draft and write briefs/mockup/checks/<draft stem>.json plus a zoom sheet
        preview/checks/<draft stem>__zoom.png for corners, borders, paste seams and art detail.
    demo_check.py status <kit> --draft <image>
        PASS only when the latest check passed on these exact bytes.
    demo_check.py revert <kit> --draft <image> --base <image> --file <elements.json>
        Put the base back everywhere outside the changed regions: undoes edits nobody asked for.
    demo_check.py locks <kit> --screen <s> [--file <locks.json>]
        Save what the user locked on an approved screen (shadows, card material, fonts, margins),
        or, without --file, print every locked rule a new screen or state inherits.

elements.json:
    {"elements": [{"id": "play", "box": [x, y, w, h], "value": "12/30", "bleed": false,
                   "locked": "<component id>",          # shared part taken from an approved screen
                   "repeat": "<group>", "subject": [x, y, w, h],   # sibling cards and their portrait
                   "art": true}],                       # character or icon art, zoomed for detail
     "changed": [{"box": [x, y, w, h], "request": "the user's words this region answers"}],
     "not_on_screen": ["<shared component id>"],
     "visual": {"corners": {"pass": true, "note": "..."}, "borders": {...}, "seams": {...},
                "font": {...}, "clean": {...}, "detail": {...}, "locks": {...}}}

Every failure is fixed before the draft is shown. Nothing here generates art or calls a service.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workflow import digest, now, read, write  # noqa: E402

CONTROLS = {"button", "select-one", "select-many", "tab", "toggle", "slider", "input", "list", "nav",
            "display", "progress", "currency", "counter", "timer", "badge", "image"}
VALUED = {"progress", "currency", "counter", "timer"}
VISUAL = {"corners": "góc giữ đúng kiểu màn đã chốt (vuông/bo), không tự đổi",
          "borders": "viền đều 4 cạnh, không bị cắt mất",
          "seams": "không có vệt cắt dán quanh vùng ghép",
          "font": "một họ font như màn đã chốt, chỉ khác độ đậm",
          "clean": "không dán ảnh chụp màn hình còn nền, không mép cắt nham nhở, không ô nền sau chữ"}
DETAIL = "nhân vật và icon nét, mượt, không chi tiết vụn hay vỡ (xem ở 100% và 200%)"
LOCKS = "kế thừa đủ các điều đã chốt ở màn trước"
LOCKED_DIFF = 12        # mean channel difference allowed for a locked shared part
LOCKED_EDGES = 0.85     # or this edge-map correlation (the background behind it may differ)
REPEAT_TOLERANCE = 0.06 # portrait framing in sibling cards: ratio difference allowed
MARGIN_TOLERANCE = 2
DRIFT_LEVEL = 24        # a channel difference above this counts as a changed pixel
DRIFT_SHARE = 0.005     # more than this share of untouched pixels changed fails the draft
GROW = 6                # changed regions are widened by this much for blending


def kit_path(kit, value):
    path = Path(value)
    path = path if path.is_absolute() else kit / path
    if not path.is_file():
        raise ValueError(f"Không thấy ảnh {value}.")
    return path


def rel(kit, path):
    try:
        return path.resolve().relative_to(kit.resolve()).as_posix()
    except ValueError:
        return str(path)


def screen_id(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value or ""):
        raise ValueError("Tên màn chỉ gồm a-z, 0-9, _ và -.")
    return value


def box_ok(box):
    return (isinstance(box, list) and len(box) == 4 and all(isinstance(v, int) for v in box)
            and box[2] > 0 and box[3] > 0)


def functions(kit, screen, file):
    data = read(Path(file))
    elements = (data or {}).get("elements")
    if not isinstance(elements, list) or not elements:
        raise ValueError("File cần {\"elements\": [...]}, mỗi phần tử một chức năng.")
    errors, seen = [], set()
    for e in elements:
        eid = e.get("id") if isinstance(e, dict) else None
        if not isinstance(eid, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_]*", eid) or eid in seen:
            errors.append(f"{eid}: id a-z, 0-9, _ và không trùng")
            continue
        seen.add(eid)
        if not isinstance(e.get("function"), str) or not e["function"].strip():
            errors.append(f"{eid}: thiếu function (phần tử này làm gì trong game)")
        if e.get("control") not in CONTROLS:
            errors.append(f"{eid}: control là một trong {', '.join(sorted(CONTROLS))}")
    if not isinstance(data.get("sources"), list) or not data["sources"]:
        errors.append("sources: ghi các file code/ảnh màn đã đọc")
    if errors:
        raise ValueError("Danh sách chức năng sai: " + "; ".join(errors))
    record = {"screen": screen, "sources": data["sources"], "elements": elements, "saved": now()}
    path = kit / "briefs/mockup/functions" / f"{screen}.json"
    write(path, record)
    return {"status": "SAVED", "file": rel(kit, path), "elements": len(elements),
            "required": sum(e.get("required", True) is not False for e in elements)}


def base(kit, screen, image=None, reason=None):
    path = kit / "briefs/mockup/bases" / f"{screen}.json"
    if image is None:
        return {"screen": screen, "base": read(path)}
    source = kit_path(kit, image)
    record = {"image": rel(kit, source), "sha256": digest(source), "reason": reason or "", "set": now()}
    write(path, record)
    return {"status": "SAVED", "screen": screen, "base": record}


def setup_facts(kit):
    setup = read(kit / "briefs/setup.json", {}) or {}
    margins = (setup.get("layout_guides") or {}).get("margins") or dict.fromkeys(
        ("left", "top", "right", "bottom"), 40)
    return setup.get("size"), margins


def outer_margins(boxes, size):
    if not boxes:
        return None
    width, height = size
    return {"left": min(b[0] for b in boxes), "top": min(b[1] for b in boxes),
            "right": width - max(b[0] + b[2] for b in boxes), "bottom": height - max(b[1] + b[3] for b in boxes)}


def anchor_margins(kit, screen):
    demos = read(kit / "briefs/mockup/demos.json", {}) or {}
    anchor = next((s.get("screen") for s in demos.get("screens", []) if s.get("approved_sha256")), None)
    if not anchor or anchor == screen:
        return anchor, None
    table = read(kit / "briefs/mockup/components.json", {}) or {}
    measured = (table.get("measured_on") or {}).get(anchor)
    if not measured:
        return anchor, None
    image = kit / measured["image"]
    if not image.is_file():
        return anchor, None
    with Image.open(image) as img:
        size = img.size
    boxes = [p["box"] for c in table.get("components", {}).values() for p in c.get("placements", [])
             if p.get("screen") == anchor]
    return anchor, outer_margins(boxes, size)


def grown(box, size, by):
    x, y, w, h = box
    return max(0, x - by), max(0, y - by), min(size[0], x + w + by), min(size[1], y + h + by)


def drift(draft, base_img, changed):
    a = np.asarray(draft.convert("RGB"), dtype=np.int16)
    b = np.asarray(base_img.convert("RGB"), dtype=np.int16)
    moved = np.abs(a - b).max(axis=2) > DRIFT_LEVEL
    keep = np.ones(moved.shape, dtype=bool)
    for box in changed:
        x0, y0, x1, y1 = grown(box, draft.size, GROW)
        keep[y0:y1, x0:x1] = False
    outside = moved & keep
    share = float(outside.sum()) / max(1, int(keep.sum()))
    where = None
    if outside.any():
        ys, xs = np.nonzero(outside)
        where = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    return share, where


def seam_scores(draft, changed):
    """How much sharper each changed region's outline is than the picture around it."""
    gray = np.asarray(draft.convert("L"), dtype=np.float32)
    height, width = gray.shape
    found = []
    for box in changed:
        x, y, w, h = box
        steps = []
        if x >= 2:
            steps.append(np.abs(gray[y:y + h, x] - gray[y:y + h, x - 1]))
        if x + w + 1 < width:
            steps.append(np.abs(gray[y:y + h, x + w] - gray[y:y + h, x + w - 1]))
        if y >= 2:
            steps.append(np.abs(gray[y, x:x + w] - gray[y - 1, x:x + w]))
        if y + h + 1 < height:
            steps.append(np.abs(gray[y + h, x:x + w] - gray[y + h - 1, x:x + w]))
        if not steps:
            continue
        edge = float(np.mean(np.concatenate(steps)))
        x0, y0, x1, y1 = grown(box, draft.size, 12)
        area = gray[y0:y1, x0:x1]
        usual = float(np.mean(np.abs(np.diff(area, axis=1)))) + 1.0
        if edge / usual > 4 and edge > 12:
            found.append({"box": box, "edge": round(edge, 1), "usual": round(usual, 1)})
    return found


def font(size):
    for name in ("arial.ttf", "Arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def sheet(draft, items, out, art=()):
    """Corners of every element at 3x, so square/rounded corners, borders and seams can be judged;
    character and icon art whole at 2x, so mushy or broken detail shows."""
    zoom, cell, label_h = 3, 48, 22
    tiles = []
    for name, box in items:
        x, y, w, h = box
        c = max(12, min(cell, w // 3, h // 3))
        pad_out = c // 3  # show a little outside each corner, so a clipped border is visible
        crops = [(x - pad_out, y - pad_out), (x + w - c + pad_out, y - pad_out), (x - pad_out, y + h - c + pad_out),
                 (x + w - c + pad_out, y + h - c + pad_out)]
        tiles.append((name, [draft.crop((cx, cy, cx + c, cy + c)).resize((cell * zoom, cell * zoom), Image.NEAREST)
                             for cx, cy in crops]))
    per_row, pad = 2, 10
    tile_w = 4 * cell * zoom + 3 * 4
    rows = (len(tiles) + per_row - 1) // per_row or 1
    canvas = Image.new("RGB", (per_row * (tile_w + pad) + pad, rows * (cell * zoom + label_h + pad) + pad), "white")
    draw, face = ImageDraw.Draw(canvas), font(16)
    for i, (name, crops) in enumerate(tiles):
        ox = pad + (i % per_row) * (tile_w + pad)
        oy = pad + (i // per_row) * (cell * zoom + label_h + pad)
        draw.text((ox, oy), name, fill="black", font=face)
        for j, crop in enumerate(crops):
            canvas.paste(crop, (ox + j * (cell * zoom + 4), oy + label_h))
    zoomed = []
    for name, (x, y, w, h) in art:
        scale = min(2.0, 900 / max(w, h))
        zoomed.append((name, draft.crop((x, y, x + w, y + h)).resize((round(w * scale), round(h * scale)), Image.LANCZOS)))
    if zoomed:
        width = max(canvas.width, max(z.width for _, z in zoomed) + 2 * pad)
        height = canvas.height + sum(z.height + label_h + pad for _, z in zoomed) + pad
        full = Image.new("RGB", (width, height), "white")
        full.paste(canvas, (0, 0))
        draw, oy = ImageDraw.Draw(full), canvas.height
        for name, z in zoomed:
            draw.text((pad, oy), f"{name} (2×)", fill="black", font=face)
            full.paste(z, (pad, oy + label_h))
            oy += z.height + label_h + pad
        canvas = full
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)


def changed_regions(data, need_request):
    regions, errors = [], []
    for item in data.get("changed") or []:
        box, request = (item.get("box"), item.get("request")) if isinstance(item, dict) else (item, None)
        if not box_ok(box):
            raise ValueError("changed là [x, y, w, h] hoặc {\"box\": [x, y, w, h], \"request\": ...} số nguyên.")
        if need_request and not (isinstance(request, str) and request.strip()):
            errors.append({"check": "scope", "detail": f"vùng sửa {box} không gắn với lời yêu cầu nào; chỉ sửa đúng chỗ "
                           "người dùng nói, ghi lời họ vào request, còn lại trả về như bản trước"})
        regions.append(box)
    return regions, errors


def approved_parts(kit):
    """Every component placement on an approved screen, with the image it was measured on."""
    table = read(kit / "briefs/mockup/components.json", {}) or {}
    measured = table.get("measured_on") or {}
    parts = {}
    for cid, comp in (table.get("components") or {}).items():
        for p in comp.get("placements", []):
            source = measured.get(p.get("screen"))
            if source and (kit / source["image"]).is_file():
                parts.setdefault(cid, []).append((p["screen"], kit / source["image"], p["box"]))
    return parts


def edges(a):
    gray = a.mean(axis=2)
    e = np.hypot(np.diff(gray, axis=0)[:, :-1], np.diff(gray, axis=1)[:-1, :]).ravel()
    e = e - e.mean()
    norm = float(np.linalg.norm(e))
    return e / norm if norm > 1e-3 else e


def compare_locked(draft, box, source, master_box):
    """Best match of the approved part inside the draft box, allowing 2 px of offset."""
    x, y, w, h = box
    mw, mh = master_box[2], master_box[3]
    if abs(w - mw) > 2 or abs(h - mh) > 2:
        return None, f"cỡ {w}×{h} khác bản đã chốt {mw}×{mh}"
    with Image.open(source) as img:
        master = np.asarray(img.convert("RGB").crop(tuple(master_box[:2]) + (master_box[0] + mw, master_box[1] + mh)),
                            dtype=np.float32)
    cw, ch = min(w, mw) - 4, min(h, mh) - 4
    if cw < 4 or ch < 4:
        return None, "quá nhỏ để so"
    m = master[2:2 + ch, 2:2 + cw]
    best = (1e9, -1.0)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            d = np.asarray(draft.crop((x + 2 + dx, y + 2 + dy, x + 2 + dx + cw, y + 2 + dy + ch)), dtype=np.float32)
            best = (min(best[0], float(np.abs(d - m).mean())), max(best[1], float(edges(d) @ edges(m))))
    return best, None


def inherited_locks(kit, screen):
    rules = []
    for path in sorted((kit / "briefs/mockup/locks").glob("*.json")):
        record = read(path) or {}
        if record.get("screen") != screen:
            rules += [{**r, "from": record.get("screen")} for r in record.get("rules", [])]
    return rules


def locks(kit, screen, file=None):
    if file is None:
        return {"screen": screen, "inherits": inherited_locks(kit, screen)}
    rules = (read(Path(file)) or {}).get("rules")
    if not isinstance(rules, list) or not rules or not all(
            isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k].strip() for k in ("topic", "rule"))
            for r in rules):
        raise ValueError("File cần {\"rules\": [{\"topic\": \"shadow\", \"rule\": \"...\", \"quote\": \"lời người dùng\"}]}.")
    path = kit / "briefs/mockup/locks" / f"{screen}.json"
    write(path, {"screen": screen, "rules": rules, "saved": now()})
    return {"status": "SAVED", "file": rel(kit, path), "rules": len(rules)}


def revert(kit, draft_value, base_value, file):
    draft_path, base_path = kit_path(kit, draft_value), kit_path(kit, base_value)
    if draft_path.parent.resolve() != (kit / "style/concepts").resolve() or "__approved" in draft_path.name:
        raise ValueError("Chỉ trả về trên bản nháp trong style/concepts, không trên ảnh đã chốt.")
    regions, _ = changed_regions(read(Path(file)) or {}, False)
    with Image.open(base_path) as img:
        result = img.convert("RGB")
    with Image.open(draft_path) as img:
        draft = img.convert("RGB")
    if draft.size != result.size:
        raise ValueError("Bản nháp và bản gốc khác cỡ; không trả về được, sửa lại từ bản gốc.")
    for box in regions:
        x0, y0, x1, y1 = grown(box, draft.size, GROW)
        result.paste(draft.crop((x0, y0, x1, y1)), (x0, y0))
    result.save(draft_path)
    return {"status": "REVERTED", "draft": rel(kit, draft_path), "kept_regions": regions}


def check(kit, screen, draft_value, file, base_value=None):
    draft_path = kit_path(kit, draft_value)
    data = read(Path(file)) or {}
    elements = data.get("elements")
    if not isinstance(elements, list) or not elements:
        raise ValueError("File cần {\"elements\": [{\"id\", \"box\": [x, y, w, h]}...]}.")
    failures, notes = [], []
    with Image.open(draft_path) as img:
        draft = img.convert("RGB")
    size, margins = setup_facts(kit)

    if size and list(draft.size) != list(size):
        failures.append({"check": "size", "detail": f"ảnh {list(draft.size)} khác kích thước setup {list(size)}; "
                         "đưa về đúng canvas bằng phóng đều toàn ảnh hoặc dời cụm UI, không thu nhỏ cả màn"})
    boxes, by_id = [], {}
    for e in elements:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not box_ok(e.get("box")):
            raise ValueError(f"Phần tử sai: {e!r}; cần id và box [x, y, w, h] số nguyên.")
        x, y, w, h = e["box"]
        if x < 0 or y < 0 or x + w > draft.width or y + h > draft.height:
            failures.append({"check": "box", "detail": f"{e['id']}: box {e['box']} vượt ảnh"})
        by_id[e["id"]] = e
        if not e.get("bleed"):
            boxes.append(e["box"])

    measured = outer_margins(boxes, draft.size)
    if measured:
        for side, value in measured.items():
            want = int(margins.get(side, 40))
            if abs(value - want) > MARGIN_TOLERANCE:
                failures.append({"check": "margin", "detail": f"lề {side} {value} px, setup {want} px"})
    anchor, anchor_m = anchor_margins(kit, screen)
    if anchor_m and any(abs(v - int(margins.get(k, 40))) > MARGIN_TOLERANCE for k, v in anchor_m.items()):
        notes.append({"check": "anchor_margin", "detail": f"màn đã chốt {anchor} có lề {anchor_m}, khác setup "
                      f"{margins}; hỏi người dùng theo lề nào một lần rồi ghi vào setup"})

    spec = read(kit / "briefs/mockup/functions" / f"{screen}.json")
    if not spec:
        failures.append({"check": "functions", "detail": f"chưa có briefs/mockup/functions/{screen}.json: đọc code và "
                         "màn hiện có, ghi chức năng từng phần tử trước khi vẽ"})
        spec = {"elements": []}
    for e in spec["elements"]:
        if e.get("required", True) is not False and e["id"] not in by_id:
            failures.append({"check": "missing", "detail": f"thiếu {e['id']} ({e.get('label') or e['function']})"})
        shown = by_id.get(e["id"])
        if shown and e.get("control") in VALUED:
            value = str(shown.get("value", "")).strip()
            if not value or re.fullmatch(r"0+(\s*[/%].*)?|0+\.0*", value):
                failures.append({"check": "value", "detail": f"{e['id']}: giá trị demo '{value}' trống hoặc 0; "
                                 "dùng số hợp lý như 12/30"})

    changed, scope = changed_regions(data, bool(base_value))
    failures += scope
    if base_value:
        base_path = kit_path(kit, base_value)
        with Image.open(base_path) as img:
            base_img = img.convert("RGB")
        if base_img.size != draft.size:
            failures.append({"check": "drift", "detail": f"bản gốc {list(base_img.size)} khác cỡ bản nháp; "
                             "sửa cục bộ trên bản gốc, không gen lại hay co cả ảnh"})
        else:
            share, where = drift(draft, base_img, changed)
            if share > DRIFT_SHARE:
                failures.append({"check": "drift", "detail": f"{share:.1%} điểm ảnh ngoài vùng sửa bị đổi (vùng {where}); "
                                 "chạy demo_check.py revert để trả phần không được yêu cầu về bản trước"})
        for seam in seam_scores(draft, changed):
            notes.append({"check": "seam", "detail": f"mép vùng ghép {seam['box']} sắc hơn xung quanh "
                          f"({seam['edge']} so với {seam['usual']}); xem trên bảng zoom"})

    parts = approved_parts(kit)
    for e in elements:
        cid = e.get("locked")
        if not cid:
            continue
        sources = [p for p in parts.get(cid, []) if p[0] != screen]
        if not sources:
            failures.append({"check": "locked", "detail": f"{e['id']}: '{cid}' không có trên màn đã chốt nào"})
            continue
        _, source, master_box = sources[0]
        score, problem = compare_locked(draft, e["box"], source, master_box)
        if problem:
            failures.append({"check": "locked", "detail": f"{e['id']}: {problem} ({cid})"})
        elif score[0] > LOCKED_DIFF and score[1] < LOCKED_EDGES:
            failures.append({"check": "locked", "detail": f"{e['id']}: khác '{cid}' của màn đã chốt (chênh {score[0]:.0f}, "
                             f"khớp nét {score[1]:.2f}); lấy đúng từ bản đã chốt, không vẽ lại"})
    shared = sorted(cid for cid, ps in parts.items() if len({p[0] for p in ps if p[0] != screen}) >= 2)
    covered = {e.get("locked") for e in elements} | set(data.get("not_on_screen") or [])
    for cid in shared:
        if cid not in covered:
            failures.append({"check": "shared", "detail": f"'{cid}' dùng chung trên các màn đã chốt: đặt nó vào phần tử với "
                             "\"locked\" nếu màn này có, hoặc ghi vào not_on_screen"})
    groups = {}
    for e in elements:
        if e.get("repeat"):
            groups.setdefault(e["repeat"], []).append(e)
    for name, items in groups.items():
        first = items[0]
        for e in items[1:]:
            if abs(e["box"][2] - first["box"][2]) > 2 or abs(e["box"][3] - first["box"][3]) > 2:
                failures.append({"check": "repeat", "detail": f"{name}: {e['id']} cỡ {e['box'][2:]} khác {first['id']} "
                                 f"{first['box'][2:]}"})
        framed = [e for e in items if box_ok(e.get("subject"))]
        if len(framed) >= 2:
            def frame(e):
                (x, y, w, h), (sx, sy, sw, sh) = e["box"], e["subject"]
                return sh / h, (sy - y) / h, (sx + sw / 2 - x) / w
            ref = frame(framed[0])
            for e in framed[1:]:
                gap = max(abs(a - b) for a, b in zip(frame(e), ref))
                if gap > REPEAT_TOLERANCE:
                    failures.append({"check": "repeat", "detail": f"{name}: chân dung trong {e['id']} đóng khung khác "
                                     f"{framed[0]['id']} (tỉ lệ/vị trí lệch {gap:.0%}); cùng cỡ đầu, cùng phần thân"})

    # "__zoom" keeps the name from ending in a state word such as _pressed, which export treats as a state sprite.
    sheet_path = kit / "preview/checks" / f"{draft_path.stem}__zoom.png"
    sheet(draft, [(e["id"], e["box"]) for e in elements if not e.get("bleed")]
          + [(f"vùng sửa {i + 1}", b) for i, b in enumerate(changed)], sheet_path,
          [(e["id"], e["box"]) for e in elements if e.get("art")])
    visual = data.get("visual") or {}
    wanted = dict(VISUAL)
    if any(e.get("art") for e in elements):
        wanted["detail"] = DETAIL
    inherited = inherited_locks(kit, screen)
    if inherited:
        wanted["locks"] = LOCKS + ": " + "; ".join(f"{r['topic']}: {r['rule']}" for r in inherited)
    for key, meaning in wanted.items():
        item = visual.get(key)
        if not isinstance(item, dict) or item.get("pass") is not True or not str(item.get("note", "")).strip():
            failures.append({"check": key, "detail": f"chưa đạt hoặc chưa xem: {meaning} "
                             f"(xem {rel(kit, sheet_path)} và ảnh ở cỡ thật, ghi pass/note)"})

    status = "FAIL" if failures else "PASS"
    record = {"screen": screen, "draft": rel(kit, draft_path), "sha256": digest(draft_path),
              "base": rel(kit, kit_path(kit, base_value)) if base_value else None, "status": status,
              "failures": failures, "notes": notes, "margins": measured, "sheet": rel(kit, sheet_path),
              "inherits": inherited,
              "checked": now()}
    out = kit / "briefs/mockup/checks" / f"{draft_path.stem}.json"
    write(out, record)
    return {**record, "record": rel(kit, out)}


def status(kit, draft_value):
    draft_path = kit_path(kit, draft_value)
    record = read(kit / "briefs/mockup/checks" / f"{draft_path.stem}.json")
    if not record:
        return {"status": "UNCHECKED", "draft": rel(kit, draft_path)}
    if record.get("sha256") != digest(draft_path):
        return {"status": "STALE", "draft": rel(kit, draft_path), "message": "ảnh đã đổi sau lần kiểm tra"}
    return {"status": record["status"], "draft": rel(kit, draft_path), "failures": record["failures"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["functions", "base", "check", "status", "revert", "locks"])
    parser.add_argument("kit")
    parser.add_argument("--screen")
    parser.add_argument("--file")
    parser.add_argument("--draft")
    parser.add_argument("--base")
    parser.add_argument("--set")
    parser.add_argument("--reason")
    args = parser.parse_args()
    kit = Path(args.kit)
    try:
        if args.command == "functions":
            result = functions(kit, screen_id(args.screen), args.file)
        elif args.command == "base":
            result = base(kit, screen_id(args.screen), args.set, args.reason)
        elif args.command == "check":
            result = check(kit, screen_id(args.screen), args.draft, args.file, args.base)
        elif args.command == "revert":
            result = revert(kit, args.draft, args.base, args.file)
        elif args.command == "locks":
            result = locks(kit, screen_id(args.screen), args.file)
        else:
            result = status(kit, args.draft)
    except (ValueError, TypeError) as error:
        print(json.dumps({"status": "ERROR", "message": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("status") not in ("FAIL", "STALE", "UNCHECKED") else 3


if __name__ == "__main__":
    sys.exit(main())
