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
    demo_check.py layers <kit> --screen <s> --draft <image> --ui <png> --scene <png>
        Check and save the two layers the user edits by hand: the UI alone on a transparent
        canvas, and the background with its characters, both at the draft's size and position.

elements.json:
    {"elements": [{"id": "play", "box": [x, y, w, h], "value": "12/30", "bleed": false,
                   "locked": "<component id>",          # shared part taken from an approved screen
                   "repeat": "<group>", "subject": [x, y, w, h],   # sibling cards and their portrait
                   "art": true,                         # character or icon art, zoomed for detail
                   "text": [x, y, w, h],                # its lettering, measured for contrast (any element with
                                                        # a value is measured on its box without this)
                   "like": "<component id>"}],          # or {"file": <sample>, "box": [...]}: copy it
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
EDGE_STEP = 5           # brightness step that counts along a straight edge
EDGE_SHARE = 0.25       # a straight step along this share of the canvas, outside every element, is a seam
PROVIDED_SHARE = 0.03   # share of a user's file allowed to differ where nothing covers it
EVIDENCE_SHARE = 0.005  # a changed region must differ from the base on at least this share of its pixels
LIKE_MATCH = (0.6, 0.4) # mean and weakest corner match with the sample an element copies
LIKE_RIM = 45           # mean colour difference allowed between the rims of an element and its sample
CONTRAST_FAIL, CONTRAST_NOTE = 2.0, 3.0  # WCAG contrast ratio of lettering against what is behind it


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

    status = "FAIL" if failures else "PASS"
    record = {"screen": screen, "draft": rel(kit, draft_path), "sha256": digest(draft_path),
              "base": rel(kit, kit_path(kit, base_value)) if base_value else None, "status": status,
              "failures": failures, "notes": notes, "margins": measured, "sheet": rel(kit, sheet_path),
              "inherits": inherited,
              "changes": rel(kit, changes_path) if changes_path else None,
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
    parser.add_argument("command", choices=["functions", "base", "check", "status", "revert", "locks", "layers"])
    parser.add_argument("kit")
    parser.add_argument("--screen")
    parser.add_argument("--file")
    parser.add_argument("--draft")
    parser.add_argument("--base")
    parser.add_argument("--set")
    parser.add_argument("--reason")
    parser.add_argument("--ui")
    parser.add_argument("--scene")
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
