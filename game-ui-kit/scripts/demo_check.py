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
    demo_check.py looks <kit> [--kind <k> --state <s> --draft <image> --box x,y,w,h --quote "<their words>"]
        Show the one look of every state (active, locked, max...), or set it again when the user changes it.
    demo_check.py layers <kit> --screen <s> --draft <image> --ui <png> --scene <png>
        Check and save the two layers the user edits by hand: the UI alone on a transparent
        canvas, and the background with its characters, both at the draft's size and position.

elements.json:
    {"elements": [{"id": "play", "box": [x, y, w, h], "value": "12/30", "bleed": false,
                   "locked": "<component id>",          # shared part taken from an approved screen
                   "repeat": "<group>", "subject": [x, y, w, h],   # sibling cards and their portrait
                   "art": true,                         # character or icon art, zoomed for detail
                   "drawn_as": "radio",                 # how an interactive element is drawn, matching its role
                   "icon": [x, y, w, h],                # an icon, checked for a halo and a cut-out background
                   "layout_like": "<component id>",     # same part on the layout_from screen: same size
                   "halo_ok": "why the outline or glow is meant",
                   "text": [x, y, w, h],                # its lettering, measured for contrast and halo (any element with
                                                        # a value is measured on its box without this)
                   "like": "<component id>",            # or {"file": <sample>, "box": [...]}: copy it
                   "centered": {"axis": "x", "in": [x, y, w, h] or "<element id>"},  # content centred there
                   "fills": [x, y, w, h] or "<element id>",  # a highlight that covers that cell edge to edge
                   "state": {"kind": "tier_node", "is": "active"}}],  # one look per state, kit-wide
     "plates": {"<plate id>": ["<element id>", ...]},   # every plate surface and where it is used
     "changed": [{"box": [x, y, w, h], "request": "the user's words this region answers",
                  "result": "what is different now, measured", "restores": "<older draft stem>"}],
     "asked": ["each thing the user asked this round, in their words"],
     "provided": [{"file": "<file the user gave>", "box": [x, y, w, h], "use": "whole" | "part",
                   "part": [x, y, w, h], "covered": [[x, y, w, h]], "quote": "their words"}],
     "background_edges": [{"axis": "y", "at": 136, "why": "floor line in the background art"}],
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
PASSIVE = {"display", "progress", "currency", "counter", "timer", "badge", "image"}
# How each role may be drawn. A choice made before playing is never drawn as a tab, a tab never as a badge.
DRAWN = {"tab": {"tab"},
         "select-one": {"radio", "segmented", "list-select", "card-select", "dropdown"},
         "select-many": {"checkbox", "chips", "card-select"},
         "toggle": {"toggle", "switch", "checkbox"},
         "slider": {"slider"}, "input": {"input"}, "list": {"list"},
         "button": {"button", "icon-button"}, "nav": {"button", "icon-button", "back"}}
PASSIVE_DRAWN = {"label", "info", "image", "progress", "counter", "badge"}
LISTED = {"list", "select-one", "select-many"}
SCROLL_HINTS = {"cut", "scrollbar", "arrows", "fade", "page-dots"}
VISUAL = {"corners": "góc giữ đúng kiểu màn đã chốt (vuông/bo), không tự đổi",
          "borders": "viền đều 4 cạnh, không bị cắt mất",
          "seams": "không có vệt cắt dán quanh vùng ghép",
          "font": "một họ font như màn đã chốt, chỉ khác độ đậm",
          "clean": "không dán ảnh chụp màn hình còn nền, không mép cắt nham nhở, không ô nền sau chữ",
          "roles": "mỗi điều khiển nhìn đúng vai trò: tab có trạng thái chọn và gắn vùng nó đổi, lựa chọn trước khi "
                   "chơi có dấu chọn rõ và gắn nút dùng nó, thông tin không trông như bấm được"}
DETAIL = "nhân vật và icon nét, mượt, không chi tiết vụn hay vỡ (xem ở 100% và 200%)"
LOCKS = "kế thừa đủ các điều đã chốt ở màn trước"
LOCKED_DIFF = 12        # mean channel difference allowed for a locked shared part
LOCKED_EDGES = 0.85     # or this edge-map correlation (the background behind it may differ)
REPEAT_TOLERANCE = 0.06 # portrait framing in sibling cards: ratio difference allowed
MARGIN_TOLERANCE = 2
DRIFT_LEVEL = 24        # a channel difference above this counts as a changed pixel
DRIFT_SHARE = 0.005     # more than this share of untouched pixels changed fails the draft
GROW = 6                # changed regions are widened by this much for blending
EDGE_STEP = 5           # brightness step that counts along a straight edge
EDGE_SHARE = 0.25       # a straight step along this share of the canvas, outside every element, is a seam
PROVIDED_SHARE = 0.03   # share of a user's file allowed to differ where nothing covers it
EVIDENCE_SHARE = 0.005  # a changed region must differ from the base on at least this share of its pixels
LIKE_MATCH = (0.6, 0.4) # mean and weakest corner match with the sample an element copies
LIKE_RIM = 45           # mean colour difference allowed between the rims of an element and its sample
CONTRAST_FAIL, CONTRAST_NOTE = 2.0, 3.0  # WCAG contrast ratio of lettering against what is behind it
HALO = (0.035, 6)       # a fringe around lettering: share of the ink-to-ground step, and grey levels
CENTER_TOLERANCE = (4, 0.03)  # px, or this share of the frame, whichever is larger
FILL_EDGE = 0.7         # share of each inner edge a highlight must reach
PLATE_MAX = 6           # one plate surface on more elements than this makes the screen monotonous
OPTION_GAP = 0.08       # options of one round must differ on more than this share of pixels
LOOK_GAP = 40           # mean colour difference between two elements that show the same state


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
        elif e["control"] not in PASSIVE:
            errors += role_errors(e)
    for e in elements:
        if isinstance(e, dict) and e.get("control") == "tab" and e.get("changes") not in seen:
            errors.append(f"{e.get('id')}: tab cần changes = id vùng nội dung nó đổi (có trong danh sách)")
        if isinstance(e, dict) and e.get("control") in ("select-one", "select-many"):
            used = e.get("used_by")
            if used != "immediate" and used not in seen:
                errors.append(f"{e.get('id')}: lựa chọn cần used_by = id nút dùng lựa chọn này (vd. play), "
                              "hoặc \"immediate\" nếu chọn là áp dụng ngay")
    if not isinstance(data.get("sources"), list) or not data["sources"]:
        errors.append("sources: ghi các file code/ảnh màn đã đọc")
    flow = data.get("flow")
    if not (isinstance(flow, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", flow)):
        errors.append("flow: tên luồng màn này thuộc (vd. operator), các màn cùng luồng dùng chung một bảng vai trò")
    logic = data.get("flow_logic")
    if not (isinstance(logic, list) and len(logic) >= 2 and all(isinstance(x, str) and x.strip() for x in logic)):
        errors.append("flow_logic: các bước của cả luồng đọc từ code: vào/thoát màn, đổi tab, chọn, trang bị, mua, "
                      "nâng cấp, preview…, mỗi bước một dòng")
    for e in elements:
        if isinstance(e, dict) and e.get("control") in LISTED and not (isinstance(e.get("count"), int) and e["count"] >= 1):
            errors.append(f"{e.get('id')}: thiếu count = số phần tử thật trong dữ liệu game (để biết có phải cuộn)")
    cases = data.get("cases")
    if not (isinstance(cases, list) and cases):
        errors.append("cases: các trường hợp hiển thị của màn (khóa, đã có, đang trang bị, nâng cấp, MAX, thiếu tiền…), "
                      "mỗi case ghi shows/hides là id phần tử; màn chỉ một dạng thì một case \"default\"")
    else:
        names = set()
        for c in cases:
            name = c.get("case") if isinstance(c, dict) else None
            if not (isinstance(name, str) and name.strip()) or name in names:
                errors.append(f"case {name!r}: cần tên và không trùng")
                continue
            names.add(name)
            for key in ("shows", "hides"):
                unknown = [i for i in c.get(key) or [] if i not in seen]
                if unknown:
                    errors.append(f"case {name}: {key} có id không trong danh sách: {unknown}")
    layout_from = data.get("layout_from")
    if layout_from is None:
        if not (isinstance(data.get("layout_reason"), str) and data["layout_reason"].strip()):
            errors.append("layout_from: màn đã chốt có cấu trúc giống (danh sách, vùng xem, chỉ số, nút hành động) để lấy "
                          "bố cục, cỡ chữ, plate và kiểu cuộn làm mặc định; không có màn nào giống thì null kèm layout_reason")
    elif not approved_screen(kit, layout_from):
        errors.append(f"layout_from: '{layout_from}' không phải màn đã chốt")
    if isinstance(cases, list) and len(cases) > 1 and data.get("representative_case") not in {
            c.get("case") for c in cases if isinstance(c, dict)}:
        errors.append("representative_case: case đại diện để chốt bố cục trước; các case khác vẽ sau khi người dùng chọn")
    review = data.get("ux_review")
    if not (isinstance(review, list) and 2 <= len(review) <= 4 and all(isinstance(r, str) and 0 < len(r.strip()) <= 220
                                                                       for r in review)):
        errors.append("ux_review: 2–4 dòng ngắn: màn này logic là gì, UI cũ gây hiểu sai ở đâu, bản mới đổi gì")
    if errors:
        raise ValueError("Danh sách chức năng sai: " + "; ".join(errors))
    roles = {e["id"]: e["control"] for e in elements if e["control"] not in PASSIVE}
    flow_path = kit / "briefs/mockup/flows" / f"{flow}.json"
    shared = read(flow_path, {}) or {}
    clash = {i: (shared["roles"][i], r) for i, r in roles.items() if i in (shared.get("roles") or {}) and shared["roles"][i] != r}
    if clash and not data.get("flow_roles_changed"):
        raise ValueError("Vai trò khác bảng chung của luồng " + flow + ": " + "; ".join(
            f"{i} là {a} ở các màn khác, ở đây {b}" for i, (a, b) in clash.items()) + ". Nếu đọc lại code thấy bảng chung sai, "
            "ghi \"flow_roles_changed\": \"<lý do>\" để đổi cho cả luồng; các màn đã chốt sẽ được liệt kê để làm lại.")
    shares = data.get("shares_frame_with")
    if shares is not None and not approved_screen(kit, shares):
        raise ValueError(f"shares_frame_with: '{shares}' không phải màn đã chốt.")
    record = {"screen": screen, "flow": flow, "sources": data["sources"], "flow_logic": logic, "elements": elements,
              "shares_frame_with": shares,
              "cases": cases, "representative_case": data.get("representative_case"), "layout_from": layout_from,
              "layout_reason": data.get("layout_reason"), "ux_review": data["ux_review"], "saved": now()}
    path = kit / "briefs/mockup/functions" / f"{screen}.json"
    write(path, record)
    merged = {**(shared.get("roles") or {}), **roles}
    screens = sorted(set(shared.get("screens") or []) | {screen})
    write(flow_path, {"flow": flow, "logic": logic, "screens": screens, "roles": merged, "updated": now()})
    return {"status": "SAVED", "file": rel(kit, path), "flow": rel(kit, flow_path), "elements": len(elements),
            "required": sum(e.get("required", True) is not False for e in elements),
            "redo": approved_to_redo(kit, flow, merged),
            "same_frame": (f"Màn này dùng chung khung với {shares} đã chốt, chỉ khác chữ hoặc trạng thái: báo người dùng một "
                           "dòng và đề nghị bỏ qua hoặc làm một ảnh, không làm nhiều phương án") if shares else None}


def sibling_options(kit, draft_path):
    """The other options of the same round: <screen>__concept_<n>.png next to this one."""
    found = re.fullmatch(r"(.+__concept)_\d+", draft_path.stem)
    if not found:
        return []
    return [p for p in sorted(draft_path.parent.glob(f"{found.group(1)}_*.png"))
            if p != draft_path and re.fullmatch(re.escape(found.group(1)) + r"_\d+", p.stem)]


def approved_screen(kit, screen):
    demos = read(kit / "briefs/mockup/demos.json", {}) or {}
    return any(r.get("screen") == screen and r.get("approved_sha256") for r in demos.get("screens") or [])


def approved_to_redo(kit, flow, roles):
    """Approved screens of this flow whose approved image was drawn against the flow's roles, or never
    checked against them. Tell the user once and redo them, instead of letting them find each one."""
    demos = read(kit / "briefs/mockup/demos.json", {}) or {}
    redo = []
    for row in demos.get("screens") or []:
        screen, sha = row.get("screen"), row.get("approved_sha256")
        spec = read(kit / "briefs/mockup/functions" / f"{screen}.json", {}) or {}
        if not sha or spec.get("flow") != flow:
            continue
        drawn = None
        for path in (kit / "briefs/mockup/checks").glob(f"{screen}__*.json"):
            record = read(path, {}) or {}
            if record.get("sha256") == sha and record.get("status") == "PASS" and "drawn" in record:
                drawn = record["drawn"]
        if drawn is None:
            redo.append({"screen": screen, "why": "bản đã chốt chưa được kiểm theo vai trò của luồng"})
            continue
        wrong = [f"{i} vẽ thành {drawn.get(i)} nhưng là {r}" for i, r in roles.items()
                 if i in drawn and r in DRAWN and drawn[i] not in DRAWN[r]]
        if wrong:
            redo.append({"screen": screen, "why": "; ".join(wrong)})
    return redo


def role_errors(e):
    """An interactive element says what it really does, from the code, and how the old UI shows it."""
    eid, errors = e.get("id"), []
    if not (isinstance(e.get("evidence"), str) and e["evidence"].strip()):
        errors.append(f"{eid}: thiếu evidence (file và hàm/dòng trong code cho thấy nó làm gì khi bấm)")
    if not (isinstance(e.get("current_ui"), str) and e["current_ui"].strip()):
        errors.append(f"{eid}: thiếu current_ui (UI Unity hiện vẽ nó thế nào)")
    if not isinstance(e.get("misleading"), bool):
        errors.append(f"{eid}: thiếu misleading true/false (UI hiện tại có làm hiểu sai vai trò không)")
    elif e["misleading"] and not (isinstance(e.get("fix"), str) and e["fix"].strip()):
        errors.append(f"{eid}: misleading thì cần fix (bản mới thể hiện thế nào)")
    return errors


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


def box_gap(a, b):
    """Distance in px between two boxes; 0 when they touch or overlap."""
    dx = max(0, max(a[0], b[0]) - min(a[0] + a[2], b[0] + b[2]))
    dy = max(0, max(a[1], b[1]) - min(a[1] + a[3], b[1] + b[3]))
    return int(max(dx, dy))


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


def straight_edges(gray, boxes):
    """Long straight brightness steps outside every element: where two pictures were butted together.

    A row (or column) counts when, along at least EDGE_SHARE of the canvas, the pixel just across
    it differs sharply and the picture a few px further on both sides still differs the same way.
    That is a step between two surfaces; a thin drawn line has the same picture on both sides.
    """
    height, width = gray.shape
    free = np.ones((height, width), dtype=bool)
    for x, y, w, h in boxes:
        free[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = False
    band, gap, found = 4, 3, []
    for axis, name in ((0, "y"), (1, "x")):
        g, f = (gray, free) if axis == 0 else (gray.T, free.T)
        n, m = g.shape
        total = np.cumsum(np.vstack([np.zeros((1, m), dtype=np.float64), g]), axis=0)
        rows = np.arange(band + gap, n - band - gap)
        far = (total[rows + gap + band] - total[rows + gap] - total[rows - gap] + total[rows - gap - band]) / band
        sharp = g[rows] - g[rows - 1]
        hit = (np.abs(far) > EDGE_STEP) & (np.abs(sharp) > EDGE_STEP) & (np.sign(far) == np.sign(sharp)) \
            & f[rows] & f[rows - 1]
        share = hit.sum(axis=1) / m
        for i in np.nonzero(share >= EDGE_SHARE)[0]:
            at = int(rows[i])
            if found and found[-1]["axis"] == name and at - found[-1]["at"] <= 3:
                if share[i] > found[-1]["share"]:
                    found[-1].update(at=at, share=float(share[i]))
                continue
            found.append({"axis": name, "at": at, "share": float(share[i])})
    return found


def placed(kit, item, size):
    """A file the user gave, laid on a canvas of the draft's size where the draft says it sits.

    Returns the canvas as an RGB array and the mask of pixels the file really covers.
    """
    path = kit_path(kit, item.get("file"))
    box, use = item.get("box"), item.get("use")
    if not box_ok(box) or use not in ("whole", "part"):
        raise ValueError(f"provided {item.get('file')}: cần box [x, y, w, h] (có thể tràn ra ngoài canvas) và use whole/part.")
    with Image.open(path) as img:
        source = img.convert("RGBA")
    if use == "part":
        part = item.get("part")
        if not box_ok(part) or part[0] < 0 or part[1] < 0 or part[0] + part[2] > source.width or part[1] + part[3] > source.height:
            raise ValueError(f"provided {item['file']}: use part cần part [x, y, w, h] nằm trong file.")
        source = source.crop((part[0], part[1], part[0] + part[2], part[1] + part[3]))
    x, y, w, h = box
    source = source.resize((w, h), Image.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(source, (x, y))
    data = np.asarray(canvas, dtype=np.int16)
    return data[..., :3], data[..., 3] >= 250


def check_provided(kit, draft, item, elements):
    """Is the user's file in the draft as it was given: every pixel nothing else covers?"""
    pixels, mask = placed(kit, item, draft.size)
    x, y, w, h = item["box"]
    name = Path(item["file"]).name
    a = np.asarray(draft, dtype=np.int16)
    if item["use"] == "part":
        # Only the named part of a screenshot is taken. Its own background must not come along:
        # the rim of the pasted box may not still be the screenshot's rim while standing out from the screen.
        x0, y0, x1, y1 = max(0, x), max(0, y), min(draft.width, x + w), min(draft.height, y + h)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return None
        rim = np.zeros(mask.shape, dtype=bool)
        rim[y0:y1, x0:x1] = True
        rim[y0 + 3:y1 - 3, x0 + 3:x1 - 3] = False
        rim &= mask
        if not rim.any():
            return None
        carried = float(np.abs(a[rim] - pixels[rim]).mean())
        around = np.zeros(mask.shape, dtype=bool)
        around[max(0, y0 - 4):y1 + 4, max(0, x0 - 4):x1 + 4] = True
        around[y0:y1, x0:x1] = False
        stands_out = float(np.abs(a[rim].mean(axis=0) - a[around].mean(axis=0)).max()) if around.any() else 0.0
        if carried < 10 and stands_out > 18:
            return {"check": "provided", "detail": f"{name}: dán cả nền của ảnh chụp vào {item['box']}; chỉ tách lấy đúng "
                    "phần người dùng nhắc tới (icon, hoạ tiết), bỏ nền của ảnh chụp"}
        return None
    for e in elements:
        if not e.get("bleed") or e.get("art"):  # UI and characters sit on top of the file
            ex, ey, ew, eh = e["box"]
            mask[max(0, ey - 4):ey + eh + 4, max(0, ex - 4):ex + ew + 4] = False
    for cx, cy, cw, ch in item.get("covered") or []:
        mask[max(0, cy):cy + ch, max(0, cx):cx + cw] = False
    if mask.sum() < max(400, 0.02 * w * h):
        return {"check": "provided", "detail": f"{name}: không còn đủ vùng trống để so với file gốc; kiểm lại box và covered"}
    share = float((np.abs(a - pixels).max(axis=2) > DRIFT_LEVEL)[mask].mean())
    if share > PROVIDED_SHARE:
        return {"check": "provided", "detail": f"{name}: {share:.0%} vùng nhìn thấy khác file người dùng đưa; ghép đúng file "
                "gốc vào, không để AI vẽ lại, chỉ đặt UI và nhân vật lên trên (vùng bị che ghi vào covered)"}
    return None


def corner_match(a_img, a_box, b_img, b_box):
    """How alike two frames are at their four corners, as edge maps that ignore colour, and how far
    the colours of their rims are apart. None when a box is too small or a corner is flat."""
    def edge_map(img):
        gray = np.asarray(img.convert("L"), dtype=np.float32)
        gy, gx = np.zeros_like(gray), np.zeros_like(gray)
        gy[1:-1], gx[:, 1:-1] = gray[2:] - gray[:-2], gray[:, 2:] - gray[:, :-2]
        return np.hypot(gx, gy)

    def ncc(p, q):
        p, q = p - p.mean(), q - q.mean()
        norm = float(np.linalg.norm(p) * np.linalg.norm(q))
        return float((p * q).sum() / norm) if norm > 1e-3 else 0.0

    c = min(28, a_box[2] // 3, a_box[3] // 3, b_box[2] // 3, b_box[3] // 3)
    if c < 10:
        return None
    ea, eb, scores = edge_map(a_img), edge_map(b_img), []
    for k in range(4):
        ax, ay = a_box[0] + (a_box[2] - c) * (k % 2), a_box[1] + (a_box[3] - c) * (k // 2)
        bx, by = b_box[0] + (b_box[2] - c) * (k % 2), b_box[1] + (b_box[3] - c) * (k // 2)
        patch, best = eb[by:by + c, bx:bx + c], -1.0
        if patch.shape != (c, c) or float(patch.std()) < 2:
            return None
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                other = ea[max(0, ay + dy):ay + dy + c, max(0, ax + dx):ax + dx + c]
                if other.shape == patch.shape:
                    best = max(best, ncc(patch, other))
        scores.append(best)

    def rim(img, box):
        x, y, w, h = box
        data = np.asarray(img.convert("RGB").crop((x, y, x + w, y + h)), dtype=np.float32)
        ring = np.zeros(data.shape[:2], dtype=bool)
        ring[1:7], ring[-7:-1], ring[:, 1:7], ring[:, -7:-1] = True, True, True, True
        return data[ring].mean(axis=0)

    return float(np.mean(scores)), min(scores), float(np.abs(rim(a_img, a_box) - rim(b_img, b_box)).max())


def luminance(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def text_contrast(draft, box):
    """WCAG contrast between lettering and what is right behind it.

    The box is cut into narrow tiles, so a gradient behind the text does not count as contrast;
    each tile's pixels are split in two by brightness, and the middle tile decides.
    """
    x, y, w, h = box
    lum = luminance(np.asarray(draft.crop((x, y, x + w, y + h)), dtype=np.float32))
    ratios, tile = [], max(12, min(32, h))
    for start in range(0, max(1, w - tile // 2), tile):
        values = np.sort(lum[:, start:start + tile].ravel())
        if values.size < 16:
            continue
        sums = np.cumsum(values)
        k = np.arange(1, values.size)
        low, high = sums[k - 1] / k, (sums[-1] - sums[k - 1]) / (values.size - k)
        split = int(np.argmax(k * (values.size - k) * (high - low) ** 2))
        ratio = float((high[split] + 0.05) / (low[split] + 0.05))
        if min(split + 1, values.size - split - 1) >= 0.08 * values.size and ratio >= 1.05:  # a flat tile has no lettering
            ratios.append(ratio)
    return float(np.median(ratios)) if ratios else None


def changes_sheet(draft, base_img, items, out):
    """Each changed region before and after, side by side at the same zoom, with the request it answers."""
    pad, label_h, face, tiles = 10, 22, font(16), []
    for request, box in items:
        x0, y0, x1, y1 = grown(box, draft.size, 24)
        scale = min(3.0, 620 / max(1, x1 - x0), 420 / max(1, y1 - y0))
        size = (max(1, round((x1 - x0) * scale)), max(1, round((y1 - y0) * scale)))
        tiles.append((request, [img.crop((x0, y0, x1, y1)).resize(size, Image.LANCZOS) for img in (base_img, draft)]))
    width = max([2 * t[1][0].width + 3 * pad for t in tiles] + [400])
    canvas = Image.new("RGB", (width, sum(t[1][0].height + label_h + pad for t in tiles) + pad), "white")
    draw, oy = ImageDraw.Draw(canvas), pad
    for request, (before, after) in tiles:
        draw.text((pad, oy), ("trước | sau: " + " ".join(str(request).split()))[:110], fill="black", font=face)
        canvas.paste(before, (pad, oy + label_h))
        canvas.paste(after, (2 * pad + before.width, oy + label_h))
        oy += before.height + label_h + pad
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)


def older_drafts(kit, base_path, limit=6):
    """The drafts this screen went through before the base, newest first, from the saved checks."""
    found, path = [], base_path
    for _ in range(limit):
        record = read(kit / "briefs/mockup/checks" / f"{path.stem}.json") or {}
        if not record.get("base") or not (kit / record["base"]).is_file():
            break
        path = kit / record["base"]
        found.append(path)
    return found


def grow_mask(mask, radius):
    from PIL import ImageFilter
    img = Image.fromarray(mask.astype(np.uint8) * 255)
    return np.asarray(img.filter(ImageFilter.MaxFilter(2 * radius + 1))) > 0


def halo(draft, box):
    """A fringe around lettering or an icon: the ring just outside the ink differs from the ground a
    little further out, as when UI cut from one background is laid on another. Returns the share of
    the ink-to-ground step the ring keeps, and that step in grey levels; None when there is no ink."""
    x, y, w, h = box
    pad = 12
    crop = np.asarray(draft.convert("L").crop((x - pad, y - pad, x + w + pad, y + h + pad)), dtype=np.float32)
    inner = np.zeros(crop.shape, dtype=bool)
    inner[pad:pad + h, pad:pad + w] = True
    values = np.sort(crop[inner].ravel())
    if values.size < 32:
        return None
    sums = np.cumsum(values)
    k = np.arange(1, values.size)
    low, high = sums[k - 1] / k, (sums[-1] - sums[k - 1]) / (values.size - k)
    cut = values[int(np.argmax(k * (values.size - k) * (high - low) ** 2))]
    bright = (crop > cut) & inner
    ink = bright if bright.sum() <= (inner & ~bright).sum() else (crop <= cut) & inner
    if ink.sum() < 20:
        return None
    near = grow_mask(ink, 4) & ~grow_mask(ink, 1)
    far = grow_mask(ink, 10) & ~grow_mask(ink, 6)
    if not near.any() or not far.any():
        return None
    ink_v, near_v, far_v = float(crop[ink].mean()), float(np.median(crop[near])), float(np.median(crop[far]))
    if abs(ink_v - far_v) < 60:
        return None  # lettering on a ground of its own brightness says nothing about a fringe
    return abs(near_v - far_v) / abs(ink_v - far_v), abs(near_v - far_v)


def icon_ground(draft, box):
    """An icon cut out with the background it was cut from: its box's own rim is a flat band that differs
    from what lies just outside it on at least three sides. The box is tried a few px smaller too, since the
    pasted square rarely lands on the declared edge exactly. Returns that difference, or None."""
    found = [g for inset in range(0, 5) for g in [ground_band(draft, [box[0] + inset, box[1] + inset,
                                                                       box[2] - 2 * inset, box[3] - 2 * inset])] if g]
    return max(found) if found else None


def ground_band(draft, box):
    x, y, w, h = box
    if w < 12 or h < 12 or x < 4 or y < 4 or x + w + 4 > draft.width or y + h + 4 > draft.height:
        return None
    a = np.asarray(draft, dtype=np.float32)
    sides = [(a[y + 1:y + h - 1, x + 1:x + 3], a[y + 1:y + h - 1, x - 4:x - 1]),
             (a[y + 1:y + 3, x + 1:x + w - 1], a[y - 4:y - 1, x + 1:x + w - 1]),
             (a[y + 1:y + h - 1, x + w - 3:x + w - 1], a[y + 1:y + h - 1, x + w + 1:x + w + 4]),
             (a[y + h - 3:y + h - 1, x + 1:x + w - 1], a[y + h + 1:y + h + 4, x + 1:x + w - 1])]
    gaps, flat = [], []
    for inner, outer in sides:
        inner, outer = inner.reshape(-1, 3), outer.reshape(-1, 3)
        gaps.append(float(np.abs(inner.mean(axis=0) - outer.mean(axis=0)).max()))
        flat.append(float(inner.std(axis=0).max()))
    differing = sorted(gaps)[1]  # the second smallest: three sides at least
    if differing > 18 and float(np.median(flat)) < 28:
        return differing
    return None


def ink_box(draft, box, frame=None):
    """Bounding box of what stands out from the frame's face inside box."""
    face_box = frame or box
    fx, fy, fw, fh = face_box
    inset = max(3, min(fw, fh) // 12)
    face = np.asarray(draft.crop((fx + inset, fy + inset, fx + fw - inset, fy + fh - inset)), dtype=np.int16)
    ground = np.median(face.reshape(-1, 3), axis=0)
    x, y, w, h = box
    x0, y0 = max(x, fx + inset), max(y, fy + inset)
    x1, y1 = min(x + w, fx + fw - inset), min(y + h, fy + fh - inset)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    area = np.asarray(draft.crop((x0, y0, x1, y1)), dtype=np.int16)
    marks = np.abs(area - ground).max(axis=2) > 48
    if marks.sum() < 12:
        return None
    ys, xs = np.nonzero(marks)
    return [x0 + int(xs.min()), y0 + int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]


def edge_cover(draft, box, cell, inset=6):
    """Share of each inner edge of the cell the highlight's colour reaches, as (left, top, right, bottom)."""
    x, y, w, h = box
    core = np.asarray(draft.crop((x + w // 4, y + h // 4, x + w - w // 4, y + h - h // 4)), dtype=np.int16)
    colour = np.median(core.reshape(-1, 3), axis=0)
    cx, cy, cw, ch = cell
    area = np.asarray(draft.crop((cx, cy, cx + cw, cy + ch)), dtype=np.int16)
    same = np.abs(area - colour).max(axis=2) < 40
    band = 4
    strips = (same[inset:ch - inset, inset:inset + band], same[inset:inset + band, inset:cw - inset],
              same[inset:ch - inset, cw - inset - band:cw - inset], same[ch - inset - band:ch - inset, inset:cw - inset])
    return tuple(float(s.mean()) if s.size else 1.0 for s in strips)


def look(draft, box):
    """The colour a state shows: the middle half of the element."""
    x, y, w, h = box
    core = np.asarray(draft.crop((x + w // 4, y + h // 4, x + w - w // 4, y + h - h // 4)), dtype=np.float32)
    return [round(float(v), 1) for v in core.reshape(-1, 3).mean(axis=0)]


def layout_checks(kit, draft, elements, by_id, data, failures, notes, record_looks):
    """Halo, centring, highlight cover, plate repetition and one look per state."""
    def target(value, what):
        if isinstance(value, str):
            if value not in by_id:
                raise ValueError(f"{what}: không có phần tử '{value}'.")
            return by_id[value]["box"]
        if not box_ok(value):
            raise ValueError(f"{what}: cần id phần tử hoặc [x, y, w, h] số nguyên.")
        return value

    for e in elements:
        boxes_ = e.get("text")
        boxes_ = [] if boxes_ is None else (boxes_ if boxes_ and isinstance(boxes_[0], list) else [boxes_])
        if e.get("icon"):
            boxes_ = boxes_ + [e["icon"] if box_ok(e["icon"]) else e["box"]]
        if e.get("icon") and not str(e.get("ground_ok", "")).strip():
            ground = icon_ground(draft, e["icon"] if box_ok(e["icon"]) else e["box"])
            if ground:
                failures.append({"check": "icon", "detail": f"{e['id']}: icon mang theo nền chữ nhật riêng (mép trong lệch nền quanh "
                                 f"{ground:.0f}); tách lấy đúng nét icon, nền trong suốt. Nếu nút cần ô nền thì khai ô đó là một "
                                 "phần tử riêng và để icon trong nó, hoặc ghi ground_ok kèm lý do"})
        if str(e.get("halo_ok", "")).strip():
            continue
        for tbox in boxes_:
            found = halo(draft, tbox)
            if found and found[0] >= HALO[0] and found[1] >= HALO[1]:
                failures.append({"check": "halo", "detail": f"{e['id']}: viền bẩn quanh chữ/icon {tbox} (vành ngoài lệch nền "
                                 f"{found[1]:.0f} mức xám); UI bị cắt khỏi nền cũ. Dựng lại chữ và shape sạch trên nền mới, "
                                 "không cắt ghép. Nếu là viền/bóng cố ý thì ghi halo_ok kèm lý do"})
                break

    for e in elements:
        spec = e.get("centered")
        if not spec:
            continue
        if not isinstance(spec, dict) or spec.get("axis", "xy") not in ("x", "y", "xy"):
            raise ValueError(f"{e['id']}: centered là {{\"axis\": \"x\"|\"y\"|\"xy\", \"in\": ...}}.")
        frame = target(spec.get("in", e["box"]), f"{e['id']}.centered.in")
        found = ink_box(draft, e["box"], frame if spec.get("in") is None else None)
        if not found:
            notes.append({"check": "centered", "detail": f"{e['id']}: không thấy nội dung để đo; tự xem bằng mắt"})
            continue
        for axis in spec.get("axis", "xy"):
            i = 0 if axis == "x" else 1
            want = frame[i] + frame[i + 2] / 2
            got = found[i] + found[i + 2] / 2
            limit = max(CENTER_TOLERANCE[0], CENTER_TOLERANCE[1] * frame[i + 2])
            if abs(got - want) > limit:
                failures.append({"check": "centered", "detail": f"{e['id']}: nội dung lệch {got - want:+.0f} px theo {axis} so với "
                                 f"tâm khung {frame}; căn giữa lại"})

    for e in elements:
        if not e.get("fills"):
            continue
        cell = target(e["fills"], f"{e['id']}.fills")
        cover = edge_cover(draft, e["box"], cell)
        short = [side for side, share in zip(("trái", "trên", "phải", "dưới"), cover) if share < FILL_EDGE]
        if short:
            failures.append({"check": "fills", "detail": f"{e['id']}: vùng tô chưa phủ kín ô {cell} ở cạnh {', '.join(short)}; "
                             "kéo nền tô ra sát mép trong của ô"})

    plates = data.get("plates")
    if not isinstance(plates, dict):
        failures.append({"check": "plates", "detail": "thiếu plates: liệt kê từng loại tấm nền (plate, khung, chất liệu) trên màn "
                         "và các phần tử dùng nó, ví dụ {\"scratched_graphite\": [\"tier_1\", \"detail\"]}; không có thì ghi {}"})
        plates = {}
    for plate, users in plates.items():
        users = [u for u in users or [] if isinstance(u, str)]
        unknown = [u for u in users if u not in by_id]
        if unknown:
            raise ValueError(f"plates.{plate}: không có phần tử {unknown}.")
        if len(users) > PLATE_MAX:
            failures.append({"check": "plates", "detail": f"plate '{plate}' lặp trên {len(users)} phần tử (tối đa {PLATE_MAX}): màn bị "
                             "một màu, nhàm. Bỏ khung riêng cho từng dòng, để các dòng nằm thẳng trên panel hoặc khoảng trống, "
                             "và dùng chất liệu khác như các màn đã chốt"})
        for a in users:
            for b in users:
                ax, ay, aw, ah = by_id[a]["box"]
                bx, by_, bw, bh = by_id[b]["box"]
                if a != b and ax <= bx and ay <= by_ and bx + bw <= ax + aw and by_ + bh <= ay + ah:
                    failures.append({"check": "plates", "detail": f"plate '{plate}' lồng trong chính nó ({b} nằm trong {a}); "
                                     "phần bên trong dùng mặt khác hoặc không có khung"})
                    break
            else:
                continue
            break

    path = kit / "briefs/mockup/state_looks.json"
    registry = read(path, {"looks": {}}) or {"looks": {}}
    seen, fresh = {}, []
    for e in elements:
        spec = e.get("state")
        if not spec:
            continue
        if not isinstance(spec, dict) or not all(isinstance(spec.get(k), str) and spec[k].strip() for k in ("kind", "is")):
            raise ValueError(f"{e['id']}: state là {{\"kind\": \"tier_node\", \"is\": \"active\"}}.")
        colour = look(draft, e["box"])
        key = (spec["kind"], spec["is"])
        first = seen.setdefault(key, (e["id"], colour))
        if first[0] != e["id"] and max(abs(a - b) for a, b in zip(colour, first[1])) > LOOK_GAP:
            failures.append({"check": "state", "detail": f"{e['id']} và {first[0]} cùng là {spec['kind']} '{spec['is']}' nhưng hiển thị khác "
                             "màu; mỗi trạng thái chỉ một cách hiển thị"})
        saved = (registry["looks"].get(spec["kind"]) or {}).get(spec["is"])
        if saved:
            if max(abs(a - b) for a, b in zip(colour, saved["rgb"])) > LOOK_GAP:
                failures.append({"check": "state", "detail": f"{e['id']}: {spec['kind']} '{spec['is']}' khác cách hiển thị đã dùng ở "
                                 f"{saved['from']} (màu {saved['rgb']}, bây giờ {colour}). Dùng đúng cách cũ; nếu người dùng đổi "
                                 "cách hiển thị thì ghi lại bằng demo_check.py looks kèm lời họ"})
        elif key not in [f[0] for f in fresh]:
            fresh.append((key, colour))
    if fresh and record_looks is not None:
        record_looks.extend(fresh)


def remember_looks(kit, draft_rel, fresh):
    path = kit / "briefs/mockup/state_looks.json"
    registry = read(path, {"looks": {}}) or {"looks": {}}
    for (kind, state), colour in fresh:
        registry["looks"].setdefault(kind, {}).setdefault(state, {"rgb": colour, "from": draft_rel, "set": now()})
    write(path, registry)


def looks(kit, kind=None, state=None, draft_value=None, element_box=None, quote=None):
    """Show the one look of every state, or set one from a draft the user approved of, with their words."""
    path = kit / "briefs/mockup/state_looks.json"
    registry = read(path, {"looks": {}}) or {"looks": {}}
    if kind is None:
        return {"looks": registry["looks"]}
    if not (state and draft_value and element_box and quote and quote.strip()):
        raise ValueError("Đặt lại cách hiển thị cần --kind, --state, --draft, --box và --quote (lời người dùng).")
    box = [int(v) for v in element_box.split(",")]
    if not box_ok(box):
        raise ValueError("--box là x,y,w,h.")
    draft_path = kit_path(kit, draft_value)
    with Image.open(draft_path) as img:
        colour = look(img.convert("RGB"), box)
    registry["looks"].setdefault(kind, {})[state] = {"rgb": colour, "from": rel(kit, draft_path), "quote": quote, "set": now()}
    write(path, registry)
    return {"status": "SAVED", "kind": kind, "state": state, "look": registry["looks"][kind][state]}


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


def evidence(kit, draft, base_img, base_path, data):
    """After a revision: every ask has a region, every region really changed, and none slid back
    to an older draft unasked. Nothing is reported as done without this."""
    failures = []
    items = [i for i in data.get("changed") or [] if isinstance(i, dict)]
    asked = data.get("asked")
    if not isinstance(asked, list) or not asked or not all(isinstance(a, str) and a.strip() for a in asked):
        failures.append({"check": "evidence", "detail": "thiếu asked: liệt kê từng ý người dùng yêu cầu ở lượt này, đúng lời họ"})
        asked = []
    answered = {i.get("request") for i in items}
    for ask in asked:
        if ask not in answered:
            failures.append({"check": "evidence", "detail": f"ý '{ask[:80]}' chưa có vùng sửa nào trong changed (request phải "
                             "đúng bằng câu trong asked); chưa sửa thì sửa, không báo là xong"})
    a = np.asarray(draft, dtype=np.int16)
    b = np.asarray(base_img, dtype=np.int16)
    older = []
    for path in older_drafts(kit, base_path):
        with Image.open(path) as img:
            if img.size == draft.size:
                older.append((path.stem, np.asarray(img.convert("RGB"), dtype=np.int16)))
    for item in items:
        x, y, w, h = item["box"]
        now_px, before = a[y:y + h, x:x + w], b[y:y + h, x:x + w]
        moved = float((np.abs(now_px - before).max(axis=2) > DRIFT_LEVEL).mean())
        label = f"vùng {item['box']} ('{str(item.get('request', ''))[:60]}')"
        if moved < EVIDENCE_SHARE:
            failures.append({"check": "evidence", "detail": f"{label} gần như giống hệt bản trước ({moved:.1%} điểm ảnh đổi): "
                             "chưa sửa thật, sửa rồi mới báo"})
            continue
        if not (isinstance(item.get("result"), str) and item["result"].strip()):
            failures.append({"check": "evidence", "detail": f"{label} thiếu result: xem bảng trước/sau rồi ghi cái gì đã khác, "
                             "kèm số đo"})
        for stem, old in older:
            if stem == item.get("restores"):
                break
            back = float((np.abs(now_px - old[y:y + h, x:x + w]).max(axis=2) > DRIFT_LEVEL).mean())
            if back < EVIDENCE_SHARE:
                failures.append({"check": "evidence", "detail": f"{label} quay về giống bản cũ {stem}; người dùng đã bỏ bản "
                                 "đó. Nếu họ bảo quay lại thì ghi \"restores\": \"" + stem + "\", không thì sửa theo ý mới"})
                break
    return failures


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
            # A rule holds for the whole kit unless it was locked for one screen only.
            rules += [{**r, "from": record.get("screen")} for r in record.get("rules", []) if r.get("scope", "kit") == "kit"]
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
    failures, notes, changes_path = [], [], None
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
    stale = [msg for e in spec["elements"] if e.get("control") not in PASSIVE for msg in role_errors(e)]
    if spec["elements"] and (stale or not spec.get("ux_review")):
        failures.append({"check": "functions", "detail": "danh sách chức năng chưa có vai trò thật của điều khiển (" +
                         "; ".join(stale[:3] or ["thiếu ux_review"]) + "); đọc code, ghi lại bằng demo_check.py functions"})
    for e in spec["elements"]:
        role = e.get("control")
        shown = by_id.get(e["id"])
        if shown is None:
            pass
        elif role in DRAWN:
            drawn = shown.get("drawn_as")
            if drawn not in DRAWN[role]:
                failures.append({"check": "role", "detail": f"{e['id']} là {role} nhưng vẽ thành '{drawn}'; vẽ như "
                                 f"{' / '.join(sorted(DRAWN[role]))} (khai báo drawn_as)"})
            if role == "tab" and e.get("changes") in by_id:
                gap = box_gap(shown["box"], by_id[e["changes"]]["box"])
                if gap > 32:
                    failures.append({"check": "role", "detail": f"tab {e['id']} cách vùng nội dung {e['changes']} {gap} px; "
                                     "tab phải gắn liền vùng nó đổi"})
            if role in ("select-one", "select-many") and e.get("used_by") not in (None, "immediate") \
                    and e["used_by"] not in by_id:
                failures.append({"check": "role", "detail": f"{e['id']} chọn để dùng cho {e['used_by']} nhưng bản nháp không có "
                                 f"{e['used_by']}"})
        elif shown.get("drawn_as") and shown["drawn_as"] not in PASSIVE_DRAWN:
            failures.append({"check": "role", "detail": f"{e['id']} chỉ là thông tin nhưng vẽ thành '{shown['drawn_as']}'; "
                             "thông tin không được trông như bấm được"})
    cases = {c["case"]: c for c in spec.get("cases") or [] if isinstance(c, dict) and c.get("case")}
    hidden, case_shows = set(), set()
    if cases:
        shown_case = data.get("case")
        if shown_case not in cases:
            # Without a case, what depends on the case is not judged here.
            hidden = {i for c in cases.values() for key in ("shows", "hides") for i in c.get(key) or []}
            failures.append({"check": "case", "detail": f"bản nháp cần \"case\": một trong {sorted(cases)} (trường hợp hiển thị "
                             "nó thể hiện)"})
        else:
            hidden = set(cases[shown_case].get("hides") or [])
            case_shows = set(cases[shown_case].get("shows") or [])
            for i in cases[shown_case].get("shows") or []:
                if i not in by_id:
                    failures.append({"check": "case", "detail": f"case {shown_case} phải hiện {i}"})
            for i in hidden & set(by_id):
                failures.append({"check": "case", "detail": f"case {shown_case} phải ẩn {i}"})
    elif spec["elements"]:
        failures.append({"check": "functions", "detail": "danh sách chức năng thiếu cases; ghi lại bằng demo_check.py functions"})
    if spec.get("shares_frame_with") and not str(data.get("same_frame_ok", "")).strip():
        failures.append({"check": "same_frame", "detail": f"màn này dùng chung khung với {spec['shares_frame_with']} đã chốt; "
                         "hỏi người dùng có cần ảnh riêng không, rồi ghi same_frame_ok kèm lời họ"})
    for other in sibling_options(kit, draft_path):
        with Image.open(other) as img:
            if img.size != draft.size:
                continue
            moved = float((np.abs(np.asarray(img.convert("RGB"), dtype=np.int16) - np.asarray(draft, dtype=np.int16))
                           .max(axis=2) > DRIFT_LEVEL).mean())
        if moved < OPTION_GAP:
            failures.append({"check": "options", "detail": f"phương án này gần giống {other.name} (chỉ {moved:.1%} điểm ảnh khác): "
                             "các phương án phải khác nhau về bố cục hoặc đồ họa, không chỉ câu chữ"})
    representative = spec.get("representative_case")
    if representative and data.get("case") not in (None, representative) \
            and not (kit / "briefs/mockup/bases" / f"{screen}.json").is_file():
        failures.append({"check": "case", "detail": f"chưa chốt bố cục: làm các phương án trên case đại diện '{representative}', "
                         "cho người dùng chọn (demo_check.py base), rồi mới vẽ các case khác, mỗi case một ảnh"})
    if spec.get("layout_from"):
        source = spec["layout_from"]
        table = read(kit / "briefs/mockup/components.json", {}) or {}
        boxes = {cid: p["box"] for cid, comp in (table.get("components") or {}).items()
                 for p in comp.get("placements", []) if p.get("screen") == source}
        matched = [e for e in elements if e.get("layout_like")]
        if not matched:
            failures.append({"check": "layout", "detail": f"bố cục lấy từ {source}: gắn layout_like = id component của {source} "
                             "cho các phần cùng vai trò (danh sách, plate chỉ số, nút hành động, tên, thanh cuộn)"})
        for e in matched:
            want = boxes.get(e["layout_like"])
            if not want:
                failures.append({"check": "layout", "detail": f"{e['id']}: '{e['layout_like']}' không có trên {source}"})
                continue
            if str(e.get("layout_change", "")).strip():
                continue  # the user asked for another size, in these words
            gaps = [abs(e["box"][i] - want[i]) / max(1, want[i]) for i in (2, 3)]
            if e.get("stretch") in ("x", "y"):
                gaps[0 if e["stretch"] == "x" else 1] = 0
            if max(gaps) > 0.06:
                failures.append({"check": "layout", "detail": f"{e['id']}: cỡ {e['box'][2:]} khác {e['layout_like']} của {source} "
                                 f"{want[2:]}; dùng đúng cỡ của màn mẫu (stretch x/y nếu chỉ kéo dài), hoặc ghi layout_change "
                                 "kèm lời người dùng"})
    for e in spec["elements"]:
        shown = by_id.get(e["id"])
        if shown is None or e.get("control") not in LISTED or not isinstance(e.get("count"), int):
            continue
        visible = shown.get("visible")
        if not isinstance(visible, int) or visible < 1:
            failures.append({"check": "scroll", "detail": f"{e['id']}: khai visible = số phần tử thấy được trên bản nháp "
                             f"(dữ liệu game có {e['count']})"})
        elif e["count"] > visible and shown.get("scroll_hint") not in SCROLL_HINTS:
            failures.append({"check": "scroll", "detail": f"{e['id']}: game có {e['count']} phần tử, bản nháp hiện {visible}; cần "
                             "dấu hiệu cuộn (scroll_hint: cut = phần tử cuối bị cắt, scrollbar, arrows, fade, page-dots)"})
    for e in spec["elements"]:
        if e["id"] in hidden or e["id"] in case_shows - set(by_id):
            continue  # hidden in this case, or already reported under case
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
        if base_img.size == draft.size:
            failures += evidence(kit, draft, base_img, base_path, data)
            pairs = [(i.get("request", ""), i["box"]) for i in data.get("changed") or [] if isinstance(i, dict)]
            if pairs:
                changes_path = kit / "preview/checks" / f"{draft_path.stem}__changes.png"
                changes_sheet(draft, base_img, pairs, changes_path)

    # Files the user gave are used as they are; a screenshot gives only the part they named.
    provided = data.get("provided")
    if not isinstance(provided, list):
        failures.append({"check": "provided", "detail": "thiếu provided: ghi từng file người dùng đưa để dùng nguyên (nền, "
                         "icon, ảnh họ tự sửa) kèm box đặt trên demo; không có file nào thì ghi []"})
        provided = []
    own_edges = []
    for item in provided:
        if not isinstance(item, dict):
            raise ValueError("provided là danh sách {\"file\", \"box\", \"use\"}.")
        problem = check_provided(kit, draft, item, elements)
        if problem:
            failures.append(problem)
        if item["use"] == "whole":
            pixels, _ = placed(kit, item, draft.size)
            own_edges += straight_edges(pixels.astype(np.float32).mean(axis=2), [])

    # A straight step across the background that no element explains is where two pictures meet.
    plain = [e["box"] for e in elements if not e.get("bleed")]
    sides = [(axis, at) for e in elements for axis, at in
             (("x", e["box"][0]), ("x", e["box"][0] + e["box"][2]), ("y", e["box"][1]), ("y", e["box"][1] + e["box"][3]))]
    known = [(k.get("axis"), k.get("at")) for k in data.get("background_edges") or []
             if isinstance(k, dict) and str(k.get("why", "")).strip() and isinstance(k.get("at"), int)]
    known += [(k["axis"], k["at"]) for k in own_edges] + sides
    seam_lines = []
    for line in straight_edges(np.asarray(draft.convert("L"), dtype=np.float32), plain):
        if any(axis == line["axis"] and abs(at - line["at"]) <= 3 for axis, at in known):
            continue
        seam_lines.append(line)
        failures.append({"check": "seam", "detail": f"có vệt thẳng trên nền tại {line['axis']}={line['at']} (dài "
                         f"{line['share']:.0%} màn), không thuộc phần tử nào: mép nền ghép lộ ra. Làm lại nền liền một tấm. "
                         "Nếu là tấm UI thật thì khai báo nó là phần tử; nếu là đường có sẵn trong ảnh nền thì ghi vào "
                         "background_edges kèm why"})

    # Lettering must read against what is behind it.
    for e in elements:
        boxes_ = e.get("text")
        if boxes_ is None:
            if not str(e.get("value", "")).strip():
                continue
            boxes_ = e["box"]  # a shown value is lettering: measured on its own box unless text says where
        for tbox in (boxes_ if boxes_ and isinstance(boxes_[0], list) else [boxes_]):
            if not box_ok(tbox):
                raise ValueError(f"{e['id']}: text là [x, y, w, h] số nguyên.")
            ratio = text_contrast(draft, tbox)
            if ratio is None:
                continue
            if ratio < CONTRAST_FAIL:
                failures.append({"check": "contrast", "detail": f"{e['id']}: chữ tương phản {ratio:.1f}:1 với nền phía sau, "
                                 f"khó đọc (cần từ {CONTRAST_FAIL}:1); đổi màu chữ đậm/nhạt hơn hẳn nền"})
            elif ratio < CONTRAST_NOTE:
                notes.append({"check": "contrast", "detail": f"{e['id']}: chữ tương phản {ratio:.1f}:1, sát ngưỡng; xem ở cỡ thật"})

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
    # A part made "like" a sample or an approved component copies it: same corners, same rim, nothing added.
    for e in elements:
        like = e.get("like")
        if not like:
            continue
        if isinstance(like, str):
            sources = [p for p in parts.get(like, []) if p[0] != screen] or parts.get(like, [])
            if not sources:
                failures.append({"check": "like", "detail": f"{e['id']}: '{like}' không có trên màn đã chốt nào"})
                continue
            sample_path, sample_box, sample_name = sources[0][1], sources[0][2], like
        else:
            if not isinstance(like, dict) or not box_ok(like.get("box")):
                raise ValueError(f"{e['id']}: like là id component đã chốt hoặc {{\"file\", \"box\"}}.")
            sample_path, sample_box, sample_name = kit_path(kit, like.get("file")), like["box"], Path(like["file"]).name
        with Image.open(sample_path) as img:
            score = corner_match(draft, e["box"], img.convert("RGB"), sample_box)
        if score is None:
            notes.append({"check": "like", "detail": f"{e['id']}: quá nhỏ hoặc góc phẳng, không so được với {sample_name}; tự so bằng mắt"})
        elif score[0] < LIKE_MATCH[0] or score[1] < LIKE_MATCH[1] or score[2] > LIKE_RIM:
            failures.append({"check": "like", "detail": f"{e['id']}: khác mẫu {sample_name} (khớp góc {score[0]:.2f}, góc yếu nhất "
                             f"{score[1]:.2f}, viền lệch màu {score[2]:.0f}); chép đúng mẫu: cùng góc, cùng viền, không thêm "
                             "viền, bóng hay hoạ tiết mẫu không có"})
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
          + [(f"vùng sửa {i + 1}", b) for i, b in enumerate(changed)]
          + [(f"vệt {k['axis']}={k['at']}", [0, max(0, k["at"] - 72), draft.width, 144] if k["axis"] == "y"
              else [max(0, k["at"] - 72), 0, 144, draft.height]) for k in seam_lines], sheet_path,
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
    if inherited:
        answers = (visual.get("locks") or {}).get("rules") if isinstance(visual.get("locks"), dict) else None
        answers = answers if isinstance(answers, dict) else {}
        for rule in inherited:
            said = answers.get(rule["topic"])
            if not (isinstance(said, str) and said.strip()):
                failures.append({"check": "locks", "detail": f"quy tắc '{rule['topic']}' (từ {rule.get('from')}): {rule['rule']} — "
                                 "ghi trong visual.locks.rules cách bản nháp áp dụng nó, hoặc vì sao không có trên màn này"})

    fresh = []
    layout_checks(kit, draft, elements, by_id, data, failures, notes, fresh)

    status = "FAIL" if failures else "PASS"
    if status == "PASS" and fresh:
        remember_looks(kit, rel(kit, draft_path), fresh)
    record = {"screen": screen, "draft": rel(kit, draft_path), "sha256": digest(draft_path),
              "base": rel(kit, kit_path(kit, base_value)) if base_value else None, "status": status,
              "failures": failures, "notes": notes, "margins": measured, "sheet": rel(kit, sheet_path),
              "inherits": inherited,
              "changes": rel(kit, changes_path) if changes_path else None,
              "case": data.get("case"),
              "drawn": {e["id"]: e.get("drawn_as") for e in elements},
              "checked": now()}
    out = kit / "briefs/mockup/checks" / f"{draft_path.stem}.json"
    write(out, record)
    return {**record, "record": rel(kit, out)}


def layers(kit, screen, draft_value, ui_value, scene_value):
    """Check and save the two layers the user edits by hand, both on the draft's canvas and position:
    the UI alone on transparent, and the background with its characters, without any dim layer."""
    draft_path, ui_path, scene_path = (kit_path(kit, v) for v in (draft_value, ui_value, scene_value))
    with Image.open(draft_path) as img:
        draft = np.asarray(img.convert("RGB"), dtype=np.int16)
    with Image.open(ui_path) as img:
        ui_ok = img.format == "PNG"
        ui = np.asarray(img.convert("RGBA"), dtype=np.int16)
    with Image.open(scene_path) as img:
        scene_ok = img.format == "PNG"
        scene = np.asarray(img.convert("RGBA"), dtype=np.int16)
    failures = []
    if not (ui_ok and scene_ok):
        failures.append("hai lớp phải là PNG")
    for name, layer in (("UI", ui), ("nền + nhân vật", scene)):
        if layer.shape[:2] != draft.shape[:2]:
            failures.append(f"lớp {name} cỡ {layer.shape[1]}×{layer.shape[0]}, demo {draft.shape[1]}×{draft.shape[0]}: "
                            "hai lớp phải cùng khung với demo, không cắt sát")
    if failures:
        return {"status": "FAIL", "failures": failures}
    alpha = ui[..., 3]
    solid = alpha >= 250
    if float((alpha < 8).mean()) < 0.1 or float(solid.mean()) < 0.01:
        failures.append("lớp UI phải có nền trong suốt và chỉ chứa UI (không nền, không nhân vật, không lớp dim)")
    if float((scene[..., 3] < 250).mean()) > 0.001:
        failures.append("lớp nền + nhân vật phải kín toàn khung, không có vùng trong suốt")
    if solid.any():
        off = float((np.abs(ui[..., :3] - draft).max(axis=2) > DRIFT_LEVEL)[solid].mean())
        if off > 0.1:
            failures.append(f"{off:.0%} phần UI không nằm đúng chỗ như trên demo; giữ nguyên vị trí và cỡ từng phần")
    if failures:
        return {"status": "FAIL", "failures": failures}
    weight = (alpha[..., None] / 255.0)
    merged = ui[..., :3] * weight + scene[..., :3] * (1 - weight)
    differs = np.abs(merged - draft).max(axis=2) > DRIFT_LEVEL
    where = None
    if differs.any():
        ys, xs = np.nonzero(differs)
        where = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    folder = kit / "style/edit_layers" / screen
    folder.mkdir(parents=True, exist_ok=True)
    out_ui, out_scene = folder / f"{draft_path.stem}__ui.png", folder / f"{draft_path.stem}__scene.png"
    out_ui.write_bytes(ui_path.read_bytes())
    out_scene.write_bytes(scene_path.read_bytes())
    record = {"screen": screen, "draft": rel(kit, draft_path), "draft_sha256": digest(draft_path),
              "ui": rel(kit, out_ui), "scene": rel(kit, out_scene),
              "differs_from_draft": {"share": round(float(differs.mean()), 4), "box": where}, "saved": now()}
    write(kit / "briefs/mockup/layers" / f"{draft_path.stem}.json", record)
    return {"status": "SAVED", **record}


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
    parser.add_argument("command", choices=["functions", "base", "check", "status", "revert", "locks", "layers", "looks"])
    parser.add_argument("kit")
    parser.add_argument("--screen")
    parser.add_argument("--file")
    parser.add_argument("--draft")
    parser.add_argument("--base")
    parser.add_argument("--set")
    parser.add_argument("--reason")
    parser.add_argument("--ui")
    parser.add_argument("--scene")
    parser.add_argument("--kind")
    parser.add_argument("--state")
    parser.add_argument("--box")
    parser.add_argument("--quote")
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
        elif args.command == "looks":
            result = looks(kit, args.kind, args.state, args.draft, args.box, args.quote)
        elif args.command == "layers":
            result = layers(kit, screen_id(args.screen), args.draft, args.ui, args.scene)
        else:
            result = status(kit, args.draft)
    except (ValueError, TypeError) as error:
        print(json.dumps({"status": "ERROR", "message": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("status") not in ("FAIL", "STALE", "UNCHECKED") else 3


if __name__ == "__main__":
    sys.exit(main())
