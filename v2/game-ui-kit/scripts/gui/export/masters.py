"""E6 masters (design 3.3, 6.3): every component gets the image it is cut from.

The script cannot call image_gen. It writes a request file (what to draw, the
approved demo and the crops as references, the key colour, the names in
reading order); the model generates ONE image for it and hands it in with
`export add-image`. From there on everything is script: background removal,
cutting, the master of each component. Script methods (`reuse`, `crop_clean`)
need no image and run inside `next`.

Budget (Q3): the number of images approved on the plan review page. One more
needs the user's answer (a Question) or a delegation `exceed_image_budget`.
Retries (K8) are per component: runner/retry.py.
"""

from __future__ import annotations

from pathlib import Path

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_ROLE, EXIT_USER, GuiError
from ..policy import policy as P
from ..runner import retry, specs
from ..state import machine, pending, store
from ..sprite import slice as SL

SCRIPT_METHODS = ("reuse", "crop_clean")
GEN_METHODS = ("gen_sheet", "gen_single")
KEY_COLORS = ("#00FF00", "#FF00FF", "#0000FF")
_DESCRIBE = {
    "button": "button body only, with NO text and NO icon on it",
    "panel": "panel only, empty inside: no text, no buttons, no icons",
    "frame": "frame only, empty inside",
    "tab": "tab body only, with NO text",
    "icon": "icon only, no plate or background behind it",
    "item": "item only, no frame or background behind it",
    "art": "illustration only, cut out, no background",
    "background_ui": "UI background surface, flat on, no content",
    "background_scene": "scene background, full image",
}
_HINTS = {
    "OPAQUE_BACKGROUND": "the element must be cut out: nothing but the flat key colour around it",
    "UNTRIMMED_MARGIN": "draw the element with the same proportions as its reference crop",
    "UPSCALED_IN_PLACEMENT": "draw the element larger and with the same proportions as its reference crop",
    "OVERSIZED": "keep the proportions of the reference crop",
    "COMPOSITE_SPRITE": "draw only this one part; other parts and colours belong to other elements",
    "BAKED_TEXT": "no text, letters or numbers on the element",
    "TEXT_EXPORTED_AS_SPRITE": "no text, letters or numbers on the element",
    "ALPHA_SPECKS": "no glow, dust or sparkles detached from the element",
    "SHEET_COUNT_MISMATCH": "draw exactly the listed elements, clearly separated, nothing else",
    "BACKGROUND_NOT_FLAT": "the background must be one flat key colour up to the image border",
    "NINESLICE_NO_UNIFORM_BAND": "keep the middle of the element plain (no pattern, no gradient along its length)",
    "NOT_COMPACT_STRETCH": "keep the middle of the element plain",
    "CUT_EDGE": "the whole shape must be drawn, with its own outline on every side",
    "REGION_CONTENT_MISSING": "match the reference crop: same shape, colours and details",
    "REGION_CONTENT_ADDED": "match the reference crop: nothing extra on the element",
    "TRUNCATED_BY_MASK": "draw the complete element, not a part cut by a screen edge",
}


# ------------------------------------------------------------------ plan views

def base_method(comp: dict) -> str:
    kind = (comp.get("master") or {}).get("kind")
    return {"generate": "gen_sheet", "reuse": "reuse", "crop_clean": "crop_clean"}.get(kind, "gen_sheet")


def sheet_parts(plan: dict) -> dict[str, list[str]]:
    """{"<sheet>_<n>": [component ids]}: a sheet with image_gen = k is k images, its components in k runs."""
    out: dict[str, list[str]] = {}
    for name, sheet in plan["sheets"].items():
        members = list(sheet["components"])
        k = max(1, min(int(sheet["image_gen"]), len(members)))
        size = -(-len(members) // k)
        for i in range(k):
            chunk = members[i * size:(i + 1) * size]
            if chunk:
                out[f"{name}_{i + 1}"] = chunk
    return out


def units_of(run: dict) -> dict:
    return run.setdefault("units", {})


def open_requests(plan: dict, units: dict) -> list[dict]:
    """Image requests that are needed NOW, in a fixed order. One per sheet part and attempt
    (gen_sheet), one per component (gen_single). The id of a retry names what it is for."""
    parts = sheet_parts(plan)
    part_of = {cid: part for part, members in parts.items() for cid in members}
    grouped: dict[tuple, dict] = {}
    for cid, comp in specs.sprite_components(plan).items():
        unit = units.get(cid) or retry.new_unit()
        if unit["status"] not in retry.OPEN:
            continue
        nxt = retry.next_attempt(unit, base_method(comp))
        if nxt is None or nxt["method"] not in GEN_METHODS:
            continue
        key = (part_of.get(cid, cid), nxt["n"]) if nxt["method"] == "gen_sheet" else (cid, nxt["n"], "single")
        req = grouped.setdefault(key, {"method": nxt["method"], "attempt": nxt["n"], "names": []})
        req["names"].append(cid)
    out = []
    for key in sorted(grouped):
        req = grouped[key]
        if req["method"] == "gen_sheet" and key[0] in parts:       # the order on the sheet is the order of the plan's sheet
            req["names"] = [c for c in parts[key[0]] if c in req["names"]]
        rid = f"{key[0]}__a{key[1]}"
        if req["method"] == "gen_sheet" and req["names"] != parts.get(key[0]):
            rid += "__" + (req["names"][0] if len(req["names"]) == 1 else io.sha256_json(req["names"])[:6])
        out.append({"id": rid, **req})
    return out


def script_work(plan: dict, units: dict) -> list[tuple[str, dict]]:
    """(component, next attempt) for units whose next method needs no image."""
    out = []
    for cid, comp in specs.sprite_components(plan).items():
        unit = units.get(cid) or retry.new_unit()
        if unit["status"] in retry.OPEN:
            nxt = retry.next_attempt(unit, base_method(comp))
            if nxt and nxt["method"] in SCRIPT_METHODS:
                out.append((cid, nxt))
    return out


# ---------------------------------------------------------------------- budget

def allowed(run: dict) -> int:
    ig = run["image_gen"]
    return int(ig.get("approved_max", 0)) + sum(int(g.get("extra", 0)) for g in ig.get("grants") or [])


def budget(run: dict) -> dict:
    ig = run["image_gen"]
    return {"approved_max": ig.get("approved_max", 0), "extra_granted": allowed(run) - ig.get("approved_max", 0),
            "used": ig.get("used", 0), "left": max(0, allowed(run) - ig.get("used", 0))}


def check_budget(kit: paths.Kit, need: int) -> dict | None:
    """None when `need` more images fit. Otherwise the Question to ask (already recorded), or the
    answer is applied: more images granted, or the waiting components stopped. Q3."""
    from ..state import delegation

    state = store.load(kit)
    run = state["runs"]["export"]
    if run["image_gen"].get("used", 0) + need <= allowed(run):
        return None
    ig = run["image_gen"]
    short = ig.get("used", 0) + need - allowed(run)
    q = pending.current(kit)
    asked = ig.get("question") or {}

    if q and q.get("id") == asked.get("id") and q.get("status") == "answered":
        value = (q.get("answer") or {}).get("value")

        def apply(tx: store.Tx) -> str:
            r = tx.state["runs"]["export"]
            g = r["image_gen"]
            if value == "allow":
                g.setdefault("grants", []).append({"extra": int(asked.get("extra", short)), "question_id": q["id"],
                                                   "evidence": q.get("evidence"), "at": io.now()})
            else:
                plan = kit.read_json(paths.PLAN, "gui.plan/2")
                units = units_of(r)
                for req in open_requests(plan, units):
                    for cid in req["names"]:
                        unit = units.setdefault(cid, retry.new_unit())
                        last = (unit["attempts"][-1].get("codes") if unit["attempts"] else None) or []
                        retry.stop(unit, ["IMAGE_BUDGET_DENIED"] + list(last))    # why it needed another image
            g.pop("question", None)
            return value

        store.update(kit, apply, "export.image_budget", "export")
        return check_budget(kit, need) if value == "allow" else None

    d = delegation.allows(state, "exceed_image_budget")
    used_by = {g.get("delegation") for g in ig.get("grants") or []}
    if d and d["id"] not in used_by and int((d.get("limits") or {}).get("image_gen_extra", 0)) >= short:
        def grant(tx: store.Tx) -> None:
            tx.state["runs"]["export"]["image_gen"].setdefault("grants", []).append(
                {"extra": int(d["limits"]["image_gen_extra"]), "delegation": d["id"], "at": io.now()})

        store.update(kit, grant, "export.image_budget", "export")
        return None

    if not (q and q.get("status") == "waiting"):
        text = (f"Đã dùng {ig.get('used', 0)}/{allowed(run)} ảnh đã duyệt ở kế hoạch. Cần thêm {short} ảnh để làm tiếp. "
                "Cho gen thêm hay dừng các component còn thiếu?")
        q = pending.ask(kit, "question", text, [f"allow=Cho gen thêm {short} ảnh", "stop=Dừng, không gen thêm"],
                        command="export", stage="masters")

        def remember(tx: store.Tx) -> None:
            tx.state["runs"]["export"]["image_gen"]["question"] = {"id": q["id"], "extra": short}

        store.update(kit, remember, "export.image_budget", "export")
    return {"question": q, "short": short}


# -------------------------------------------------------------------- requests

def _key_color(crops: list) -> str:
    """The key colour furthest from what must be drawn."""
    import numpy as np

    if not crops:
        return KEY_COLORS[0]
    pixels = np.concatenate([np.asarray(c.convert("RGB").resize((32, 32))).reshape(-1, 3) for c in crops]).astype(int)
    best, best_share = KEY_COLORS[0], 2.0
    for key in KEY_COLORS:
        rgb = np.array([int(key[i:i + 2], 16) for i in (1, 3, 5)])
        share = float((np.abs(pixels - rgb).max(axis=1) <= 96).mean())
        if share < best_share:
            best, best_share = key, share
    return best


def _describe(cid: str, comp: dict) -> str:
    role, parts = comp["role"], set(comp.get("parts") or [])
    if role == "lettering":
        return f'decorative lettering reading exactly "{specs.label_of(comp) or cid}"'
    if role == "bar":
        part = next(iter(parts), "bar")
        return {"track": "the empty track of a bar/slider only (no fill, no thumb, no text)",
                "fill": "the fill of a bar only (no track behind it, no thumb, no text)",
                "thumb": "the thumb/knob of a slider only, cut out"}.get(part, "bar part only")
    return _DESCRIBE.get(role, role)


def request_doc(kit: paths.Kit, run: dict, plan: dict, req: dict, units: dict) -> tuple[dict, dict[str, bytes]]:
    """(the request document, {kit path: PNG bytes of a reference crop})."""
    import io as _io

    from PIL import Image

    gap = int(P.load().runner("request.cell_gap_px"))
    comps = plan["components"]
    crops: dict[str, bytes] = {}
    refs, images, cells, lines, opened = [], [], {}, [], {}
    try:
        for n, cid in enumerate(req["names"], 1):
            comp = comps[cid]
            place = max(comp["placements"], key=lambda p: p["box"][2] * p["box"][3])
            layout = place["layout"]
            target = plan["targets"][layout]
            if layout not in opened:
                opened[layout] = Image.open(kit.path(target["image"])).convert("RGB")
                refs.append({"path": target["image"], "sha256": target["sha256"], "role": "visual",
                             "note": f"approved screen {target['screen']}: the style to match"})
            demo = opened[layout]
            x, y, w, h = (int(round(v)) for v in place["box"])
            crop = demo.crop((max(0, x), max(0, y), min(demo.width, x + w), min(demo.height, y + h)))
            images.append(crop)
            buf = _io.BytesIO()
            crop.save(buf, "PNG")
            rel = f"{paths.REQUESTS_DIR}/{req['id']}/{cid}.png"
            crops[rel] = buf.getvalue()
            refs.append({"path": rel, "sha256": io.sha256_bytes(buf.getvalue()), "role": "function",
                         "note": f"{cid}: what this element is (crop of the approved screen)"})
            _, largest = specs.placement_sizes(comp)
            cells[cid] = {"min_size": largest, "role": comp["role"], "parts": comp.get("parts"),
                          "stretchable": (comp.get("stretchable") or {}).get("axes", ""), "text": comp.get("text")}
            last = (units.get(cid) or {}).get("attempts") or []
            hint = "; ".join(dict.fromkeys(_HINTS[c] for c in (last[-1].get("codes") if last else []) or [] if c in _HINTS))
            note = (last[-1].get("note") if last else "") or ""
            lines.append(f"{n}. {cid}: {_describe(cid, comp)}; at least {largest[0]}x{largest[1]} px, same shape and "
                         f"proportions as its reference crop." + (f" Fix from the last attempt: {hint}." if hint else "")
                         + (f" The user asked: {note}" if note else ""))
    finally:
        for im in opened.values():
            im.close()
    key = _key_color(images)
    single = req["method"] == "gen_single"
    head = ("One game UI element for production, centred" if single else
            f"A game UI sprite sheet for production with exactly {len(req['names'])} separate elements")
    prompt = "\n".join([
        f"{head}, on a flat solid {key} background: exactly this one colour up to the image border, no gradient, "
        "no texture, no shadow or glow on the background.",
        ("The element:" if single else
         "The elements, in this reading order (left to right, then top to bottom), each fully visible, not touching, "
         f"with at least {gap} px of background between them and to the image border:"),
        *lines,
        "Match the style, colours, outline and lighting of the approved screen (first reference). The crops show what "
        "each element is; do not copy the screen behind them.",
        "No text, letters or numbers unless an element says so. No pressed or disabled variants. Nothing else in the image.",
    ])
    doc = {"schema": "gui.gen_request/2", "id": req["id"], "run_id": run["run_id"], "method": req["method"],
           "attempt": req["attempt"], "prompt": prompt, "references": refs, "transparent_background": False,
           "key_color": key, "plan_sha256": kit.sha(paths.PLAN),
           "expect": {"kind": "single" if single else "sheet", "names": list(req["names"]), "cells": cells,
                      "order": "reading order: left to right, then top to bottom"}}
    return doc, crops


def write_request(kit: paths.Kit, run: dict, plan: dict, req: dict) -> tuple[str, dict]:
    """Write the request and its reference crops (journalled; unchanged files are not rewritten)."""
    doc, crops = request_doc(kit, run, plan, req, units_of(run))
    rel = f"{paths.REQUESTS_DIR}/{req['id']}.json"
    files = {**crops, rel: io.json_bytes(doc)}
    todo = {p: data for p, data in files.items() if kit.sha(p) != io.sha256_bytes(data)}
    if todo:
        def mutate(tx: store.Tx) -> None:
            for p, data in todo.items():
                tx.write_bytes(p, data)

        store.update(kit, mutate, "export.request", "export")
    return rel, doc


# --------------------------------------------------------------------- masters

def _png(arr) -> bytes:
    import io as _io

    from PIL import Image

    buf = _io.BytesIO()
    Image.fromarray(arr, "RGBA").save(buf, "PNG")
    return buf.getvalue()


def _cut_sheet(path: Path, names: list[str], single: bool) -> tuple[dict[str, bytes], list[str], dict]:
    """({component: master PNG}, codes, info). Codes block every name of the request."""
    pol = P.load()
    got = SL.extract_alpha(SL.load(path), int(pol.runner("slice.key_tolerance")), 0,
                           float(pol.runner("slice.min_flat_share")))
    info = {"background": got["source"], "flat_share": got["flat_share"]}
    rgba = got["rgba"]
    if single:
        arr = SL.whole(rgba)
        if arr is None:
            return {}, ["EMPTY_SHEET"], info
        return {names[0]: _png(arr)}, [], info
    if got["source"] == "opaque":
        return {}, ["BACKGROUND_NOT_FLAT"], info
    boxes, labels, dropped = SL.regions(rgba, int(pol.runner("slice.gap_px")), int(pol.runner("slice.min_area_px")))
    info.update(found=len(boxes), expected=len(names), dropped_specks=dropped,
                regions=[[b["x0"], b["y0"], b["x1"] - b["x0"] + 1, b["y1"] - b["y0"] + 1] for b in boxes])
    if not boxes:
        return {}, ["EMPTY_SHEET"], info
    if len(boxes) != len(names):
        return {}, ["SHEET_COUNT_MISMATCH"], info
    return {name: _png(SL.cut(rgba, labels, box)) for name, box in zip(names, boxes)}, [], info


def _write_masters(tx: store.Tx, kit: paths.Kit, run: dict, masters: dict[str, bytes], meta: dict) -> None:
    index = kit.read_json_opt(paths.MASTERS)
    if not isinstance(index, dict) or index.get("run_id") != run["run_id"]:
        index = {"schema": "gui.masters/2", "run_id": run["run_id"], "components": {}}
    from PIL import Image
    import io as _io

    for cid, data in masters.items():
        rel = f"{paths.MASTERS_DIR}/{cid}.png"
        tx.write_bytes(rel, data)
        with Image.open(_io.BytesIO(data)) as im:
            size = [im.width, im.height]
        index["components"][cid] = {"path": rel, "sha256": io.sha256_bytes(data), "size": size, **meta}
    tx.write_json(paths.MASTERS, index)


def _active(kit: paths.Kit) -> dict:
    state = store.load(kit)
    run = machine._active_run(state, "export")
    machine.require_stage(run, "export", "masters")
    if (run["stages"].get("masters") or {}).get("status") == "passed":
        raise GuiError("STAGE_NOT_CURRENT", "Bước tạo master đã xong; không có yêu cầu ảnh nào đang mở.", EXIT_ROLE,
                       stage=run.get("stage"), fix="Gọi `export next` và làm theo action.")
    return run


def add_image(kit: paths.Kit, request_id: str, file: str | Path, names: list[str] | None = None) -> dict:
    """Take in the image generated for an open request: count it (Q3), cut it, write the masters."""
    from PIL import Image

    run = _active(kit)
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    req = next((r for r in open_requests(plan, units_of(run)) if r["id"] == request_id), None)
    if req is None:
        raise GuiError("REQUEST_NOT_OPEN", f"Không có yêu cầu ảnh đang mở với mã {request_id}.", EXIT_ROLE,
                       open=[r["id"] for r in open_requests(plan, units_of(run))],
                       fix="Gọi `export next`; chỉ nộp ảnh cho yêu cầu mà action generate nêu.")
    if run["image_gen"].get("used", 0) + 1 > allowed(run):
        raise GuiError("IMAGE_BUDGET_EXCEEDED", "Đã hết số ảnh người dùng duyệt; phải hỏi người dùng trước khi gen thêm.",
                       EXIT_USER, budget=budget(run), fix="Gọi `export next` để hỏi người dùng.")
    src = Path(file)
    try:
        with Image.open(src) as im:
            size = [im.width, im.height]
            im.verify()
    except Exception:
        raise GuiError("IMAGE_INVALID", "Không đọc được ảnh.", path=str(file))
    sha = io.sha256_file(src)
    doc = kit.read_json_opt(f"{paths.REQUESTS_DIR}/{request_id}.json") or {}
    if sha in {r.get("sha256") for r in doc.get("references") or []} | {t["sha256"] for t in plan["targets"].values()}:
        raise GuiError("IMAGE_IS_REFERENCE", "Ảnh nộp chính là ảnh tham chiếu (demo hoặc crop), không phải ảnh mới gen.",
                       EXIT_GATE, codes=["IMAGE_IS_REFERENCE"])
    if sha in {i.get("sha256") for i in run["image_gen"].get("images") or []}:
        raise GuiError("IMAGE_ALREADY_USED", "Ảnh này đã được nộp cho một yêu cầu khác.", EXIT_GATE,
                       codes=["IMAGE_ALREADY_USED"])
    order = list(req["names"])
    if names:
        if sorted(names) != sorted(order):
            raise GuiError("NAMES_MISMATCH", "--names phải là đúng các component của yêu cầu, theo thứ tự đọc trên ảnh.",
                           expected=order)
        order = list(names)
    masters, codes, info = _cut_sheet(src, order, req["method"] == "gen_single")
    rel = f"{paths.GEN_DIR}/{request_id}.png"

    def mutate(tx: store.Tx) -> dict:
        r = tx.state["runs"]["export"]
        ig = r["image_gen"]
        if ig.get("used", 0) + 1 > allowed(r):
            raise GuiError("IMAGE_BUDGET_EXCEEDED", "Đã hết số ảnh người dùng duyệt.", EXIT_USER, budget=budget(r))
        tx.copy_in(src, rel)
        ig["used"] = ig.get("used", 0) + 1
        ig.setdefault("images", []).append({"request": request_id, "path": rel, "sha256": sha, "size": size,
                                            "at": io.now()})
        units = units_of(r)
        status = {}
        for cid in req["names"]:
            unit = units.setdefault(cid, retry.new_unit())
            retry.start(unit, req["method"], request=request_id, image=sha)
            if codes:
                status[cid] = retry.fail(unit, codes, "masters")
            else:
                status[cid] = "cut"
        if masters:
            _write_masters(tx, kit, r, masters, {"method": req["method"], "attempt": req["attempt"],
                                                 "request": request_id, "image_sha256": sha})
        machine.reopen(r, "export", "masters", f"ảnh mới cho {request_id}")
        r["step"] = f"đã nhận ảnh cho {request_id}"
        return status

    status = store.update(kit, mutate, "export.add_image", "export").result
    run = store.load(kit)["runs"]["export"]
    return {"request": request_id, "image": {"path": rel, "sha256": sha, "size": size}, "codes": codes, "cut": info,
            "components": status, "budget": budget(run)}


def run_script_methods(kit: paths.Kit) -> list[dict]:
    """Masters that need no image: `reuse` (a file already in the kit) and `crop_clean`
    (the component's largest placement cut from the approved target)."""
    from PIL import Image

    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    work = script_work(plan, units_of(run))
    if not work:
        return []
    done = []
    built: dict[str, tuple[dict, bytes | None, list[str]]] = {}
    for cid, nxt in work:
        comp = plan["components"][cid]
        master = comp.get("master") or {}
        data, codes = None, []
        if nxt["method"] == "reuse" and master.get("kind") == "reuse":
            f = kit.path(str(master.get("from")))
            if io.sha256_file(f) != master.get("sha256"):
                codes = ["REUSE_FILE_CHANGED"]
            else:
                got = SL.extract_alpha(SL.load(f), int(P.load().runner("slice.key_tolerance")), 0,
                                       float(P.load().runner("slice.min_flat_share")))
                arr = SL.whole(got["rgba"])
                data, codes = (_png(arr), []) if arr is not None else (None, ["EMPTY_SHEET"])
        else:
            place = max(comp["placements"], key=lambda p: p["box"][2] * p["box"][3])
            layout = master.get("layout") if master.get("layout") in plan["targets"] else place["layout"]
            place = max((p for p in comp["placements"] if p["layout"] == layout),
                        key=lambda p: p["box"][2] * p["box"][3], default=place)
            with Image.open(kit.path(plan["targets"][place["layout"]]["image"])) as im:
                x, y, w, h = (int(round(v)) for v in place["box"])
                crop = im.convert("RGBA").crop((max(0, x), max(0, y), min(im.width, x + w), min(im.height, y + h)))
            import numpy as np
            data = _png(np.asarray(crop))
        built[cid] = (nxt, data, codes)

    def mutate(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        units = units_of(r)
        for cid, (nxt, data, codes) in built.items():
            unit = units.setdefault(cid, retry.new_unit())
            retry.start(unit, nxt["method"])
            if data is None:
                status = retry.fail(unit, codes, "masters")
            else:
                _write_masters(tx, kit, r, {cid: data}, {"method": nxt["method"], "attempt": nxt["n"]})
                status = "cut"
            done.append({"component": cid, "method": nxt["method"], "attempt": nxt["n"], "status": status,
                         "codes": codes})
        machine.reopen(r, "export", "masters", "master không cần ảnh gen")

    store.update(kit, mutate, "export.script_masters", "export")
    return done


def finish(kit: paths.Kit) -> bool:
    """Record masters as passed when no component waits for an image any more."""
    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    units = units_of(run)
    comps = specs.sprite_components(plan)
    if any((units.get(cid) or retry.new_unit())["status"] in retry.OPEN for cid in comps):
        return False
    index = kit.read_json_opt(paths.MASTERS)
    if not isinstance(index, dict) or index.get("run_id") != run["run_id"]:
        index = {"schema": "gui.masters/2", "run_id": run["run_id"], "components": {}}
    live = {cid: m for cid, m in index["components"].items()
            if cid in comps and (units.get(cid) or {}).get("status") != "stopped"}
    if kit.sha(paths.MASTERS) is None:
        def mutate(tx: store.Tx) -> None:
            tx.write_json(paths.MASTERS, index)

        store.update(kit, mutate, "export.masters", "export")
    stopped = sorted(cid for cid in comps if (units.get(cid) or {}).get("status") == "stopped")
    machine.set_stage(kit, "export", "masters", "passed", inputs=[paths.PLAN],
                      outputs=[paths.MASTERS] + [m["path"] for m in live.values()],
                      extra={"masters": len(live), "stopped": stopped},
                      step_text=f"đã có master cho {len(live)} component; chờ cắt và chuẩn hóa sprite")
    return True
