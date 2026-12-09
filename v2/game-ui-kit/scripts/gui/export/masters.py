"""E6 masters (design 3.3, 6.3): every component gets the image it is cut from.

The script cannot call image_gen. It writes a request file (what to draw, the
approved demo and the crops as references, the key colour, the names in
reading order); the model generates ONE image for it and hands it in with
`export add-image`. From there on everything is script: background removal,
cutting, the master of each component. Script methods (`reuse`, `crop_clean`)
need no image and run inside `next`.

Budget (Q3): the number of images approved on the plan review page plus the
retry reserve approved there (read from the signed record, never from the
state). An image counts when its request is handed out. More need ONE answer
of the user (a Question) for the whole shortfall, or a delegation
`exceed_image_budget`.
Retries (K8) are per component: runner/retry.py.

A clean sprite that the plan does not describe (triage.py) is not retried: the
unit keeps its master and waits for the plan (`plan_fix` on the unit), no
request is opened and nothing is counted. `recover` does the same for a unit an
older run already sent back to `generate` for such a reason, cutting its master
again from an image handed in earlier when needed: an image the user paid for
is used before a new one is asked for.
"""

from __future__ import annotations

from pathlib import Path

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_ROLE, EXIT_USER, GuiError
from ..policy import policy as P
from ..runner import retry, specs
from ..state import machine, pending, store
from ..sprite import slice as SL

SCRIPT_METHODS = ("reuse", "crop_clean", "variant")
GEN_METHODS = ("gen_sheet", "gen_single")
KEY_COLORS = ("#00FF00", "#FF00FF", "#0000FF", "#00FFFF", "#FF8000")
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
    "ASPECT_MISMATCH": "draw the element with exactly the width:height proportions given for it",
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
    "KEY_CONFLICT": "the background colour must not appear in the elements: use exactly the background colour given above",
    "KEY_SPILL": "no shadow or glow of the element may fall on the background colour",
    "OCCLUDER_BAKED_IN": "draw the WHOLE element as if nothing covered it: a complete, continuous outer outline, and "
                         "the area that was hidden filled with the element's own material; no notch, no cut-out, no "
                         "transparent hole and no dent in the shape of what covered it",
}


# ------------------------------------------------------------------ plan views

def base_method(comp: dict) -> str:
    kind = (comp.get("master") or {}).get("kind")
    return {"generate": "gen_sheet", "reuse": "reuse", "crop_clean": "crop_clean", "variant": "variant"}.get(kind, "gen_sheet")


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
# Q3. The number of images comes from the SIGNED answer on the plan review page (the
# `production_plan` record of this run for the plan on disk: binds.image_gen_max, plus the
# retry reserve the user approved there, binds.retry_reserve), never from the state. More
# images come only from an answer of the user (a Question, kept with the quote) or a
# delegation. An image is counted when its request is ISSUED (`generate`), not when the image
# is handed in: a request that was issued and never answered still counts, unless the script
# itself cancels it (its components stopped or the plan changed).

COUNTED = ("issued", "submitted")


def plan_budget(kit: paths.Kit, run: dict) -> dict:
    """{"plan", "reserve", "approval_id"} read from the ledger; zeros when no approval is in force."""
    from ..ask import approvals as AP

    out = {"plan": 0, "reserve": 0, "approval_id": None}
    eff = AP.effective(kit.root)
    rec = eff["records"].get(("production_plan", "plan", str(run.get("run_id")))) if eff["ok"] else None
    if rec is None or rec["answer"]["value"] != "approve":
        return out
    binds = rec.get("binds") or {}
    if binds.get("plan_sha256") != kit.sha(paths.PLAN):
        from . import reviews                      # a plan corrected mid-production keeps the signed budget
        carry = reviews.plan_carry(kit, run)
        if not carry or carry["from_plan_sha256"] != binds.get("plan_sha256"):
            return out

    def num(v) -> int:
        return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0

    return {"plan": num(binds.get("image_gen_max")), "reserve": num(binds.get("retry_reserve")), "approval_id": rec["id"]}


def _granted(run: dict, kit: paths.Kit | None = None) -> int:
    """Extra images granted: answers of the user, and delegation grants checked against the signed
    ledger (Q4: a grant typed into the state counts for nothing)."""
    from ..state import delegation

    return sum(int(g.get("extra", 0)) for g in delegation.counted_grants(kit, run))


def allowed(kit: paths.Kit, run: dict) -> int:
    b = plan_budget(kit, run)
    return b["plan"] + b["reserve"] + _granted(run, kit)


def counted(run: dict) -> int:
    """Images that count against the budget: every request that was issued and not cancelled by the script."""
    return sum(1 for r in (run["image_gen"].get("requests") or {}).values() if r.get("status") in COUNTED)


def budget(kit: paths.Kit, run: dict) -> dict:
    b = plan_budget(kit, run)
    extra = _granted(run, kit)
    total, used = b["plan"] + b["reserve"] + extra, counted(run)
    return {"approved_max": b["plan"], "retry_reserve": b["reserve"], "extra_granted": extra, "used": used,
            "left": max(0, total - used)}


def shortfall(kit: paths.Kit, run: dict) -> int:
    """How many images the open requests need beyond what the user allowed (0: everything fits)."""
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    need = len(_unissued(run, open_requests(plan, units_of(run))))
    return max(0, counted(run) + need - allowed(kit, run))


def _unissued(run: dict, reqs: list[dict]) -> list[dict]:
    known = run["image_gen"].get("requests") or {}
    return [r for r in reqs if (known.get(r["id"]) or {}).get("status") not in COUNTED]


def sync_requests(kit: paths.Kit) -> list[str]:
    """Cancel requests that were issued, never answered, and are no longer needed (the script stopped
    their components, or the plan changed). They stop counting. -> the ids cancelled."""
    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    open_ids = {r["id"] for r in open_requests(plan, units_of(run))}
    gone = [rid for rid, r in (run["image_gen"].get("requests") or {}).items()
            if r.get("status") == "issued" and rid not in open_ids]
    if gone:
        def mutate(tx: store.Tx) -> None:
            ig = tx.state["runs"]["export"]["image_gen"]
            for rid in gone:
                ig["requests"][rid].update(status="cancelled", cancelled_at=io.now())
            ig["used"] = counted(tx.state["runs"]["export"])

        store.update(kit, mutate, "export.request_cancelled", "export")
    return gone


def _issue(kit: paths.Kit, run: dict, rid: str) -> None:
    """Inside a state write: count the request `rid` (once). Refuses when the budget is used up."""
    ig = run["image_gen"]
    reqs = ig.setdefault("requests", {})
    if (reqs.get(rid) or {}).get("status") not in COUNTED:
        if counted(run) + 1 > allowed(kit, run):
            raise GuiError("IMAGE_BUDGET_EXCEEDED", "Đã hết số ảnh người dùng duyệt; phải hỏi người dùng trước khi gen thêm.",
                           EXIT_USER, budget=budget(kit, run), fix="Gọi `export next` để hỏi người dùng.")
        reqs[rid] = {"status": "issued", "issued_at": io.now()}
    ig["used"] = counted(run)


def issue(kit: paths.Kit, rid: str) -> dict:
    """Count the request the `generate` action is about to hand to the model. -> the budget after it."""
    def mutate(tx: store.Tx) -> None:
        _issue(kit, tx.state["runs"]["export"], rid)

    run = store.load(kit)["runs"]["export"]
    if (run["image_gen"].get("requests") or {}).get(rid, {}).get("status") not in COUNTED:
        store.update(kit, mutate, "export.request_issued", "export")
        run = store.load(kit)["runs"]["export"]
    return budget(kit, run)


def check_budget(kit: paths.Kit, need: int | None = None) -> dict | None:
    """None when every image still to be requested fits. Otherwise ONE Question for the whole
    shortfall (already recorded), or its answer is applied: that many images granted, or the
    waiting components stopped. `need` defaults to the open requests not issued yet. Q3."""
    from ..state import delegation

    state = store.load(kit)
    run = state["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    waiting = _unissued(run, open_requests(plan, units_of(run)))
    need = len(waiting) if need is None else need
    total, used = allowed(kit, run), counted(run)
    if used + need <= total:
        return None
    ig = run["image_gen"]
    short = used + need - total
    q = pending.current(kit)
    asked = ig.get("question") or {}

    # the answer, kept by the run when it was given (pending._remember): another question (the plan review
    # page of a corrected plan) may have taken the record's place before it was applied (real run Shop 07/12)
    kept = next((a for a in reversed(run.get("answers") or []) if asked.get("id") and a.get("question_id") == asked["id"]),
                None)
    if q and q.get("id") == asked.get("id") and q.get("status") == "answered" or kept is not None:
        if not (q and q.get("id") == asked.get("id")):
            q = {"id": asked["id"], "answer": {"value": kept.get("value")}, "evidence": kept.get("quote")}
        value = (q.get("answer") or {}).get("value")

        def apply(tx: store.Tx) -> str:
            r = tx.state["runs"]["export"]
            g = r["image_gen"]
            if value == "allow":
                g.setdefault("grants", []).append({"extra": int(asked.get("extra", short)), "question_id": q["id"],
                                                   "evidence": q.get("evidence"), "at": io.now()})
            else:
                units = units_of(r)
                for req in _unissued(r, open_requests(plan, units)):
                    for cid in req["names"]:
                        unit = units.setdefault(cid, retry.new_unit())
                        last = (unit["attempts"][-1].get("codes") if unit["attempts"] else None) or []
                        retry.stop(unit, ["IMAGE_BUDGET_DENIED"] + list(last))    # why it needed another image
            g.pop("question", None)
            return value

        store.update(kit, apply, "export.image_budget", "export")
        return check_budget(kit) if value == "allow" else None

    d = delegation.allows(state, "exceed_image_budget", kit=kit)       # Q4: read from the signed ledger
    used_by = {g.get("delegation") for g in ig.get("grants") or []}
    if d and d["id"] not in used_by and int((d.get("limits") or {}).get("image_gen_extra", 0)) >= short:
        def grant(tx: store.Tx) -> None:
            tx.state["runs"]["export"]["image_gen"].setdefault("grants", []).append(
                {"extra": int(d["limits"]["image_gen_extra"]), "delegation": d["id"], "at": io.now()})

        store.update(kit, grant, "export.image_budget", "export")
        return None

    if not (q and q.get("status") == "waiting"):
        b = budget(kit, run)
        text = (f"Đã dùng {used}/{total} ảnh được duyệt (kế hoạch {b['approved_max']}, dự phòng {b['retry_reserve']}, "
                f"cho thêm {b['extra_granted']}). Còn {need} yêu cầu ảnh phải làm, thiếu {short} ảnh. "
                f"Cho gen thêm {short} ảnh hay dừng các component còn thiếu?")
        q = pending.ask(kit, "question", text, [f"allow=Cho gen thêm {short} ảnh", "stop=Dừng, không gen thêm"],
                        command="export", stage="masters")

        def remember(tx: store.Tx) -> None:
            tx.state["runs"]["export"]["image_gen"]["question"] = {"id": q["id"], "extra": short}

        store.update(kit, remember, "export.image_budget", "export")
    return {"question": q, "short": short, "need": need}


# -------------------------------------------------------------------- requests

def _avoid_keys(kit: paths.Kit, req: dict, units: dict) -> tuple[set[str], set[str]]:
    """(conflict, spilled): key colours of earlier attempts of these components that were blocked
    because the key was in the art (KEY_CONFLICT: never used again) or stayed on its edge
    (KEY_SPILL: left only when another key is as far from the art, see _key_color)."""
    conflict, spilled = set(), set()
    for cid in req["names"]:
        for att in (units.get(cid) or {}).get("attempts") or []:
            codes = set(att.get("codes") or [])
            if {"KEY_CONFLICT", "KEY_SPILL"} & codes and att.get("request"):
                doc = kit.read_json_opt(f"{paths.REQUESTS_DIR}/{att['request']}.json") or {}
                if isinstance(doc, dict) and doc.get("key_color"):
                    (conflict if "KEY_CONFLICT" in codes else spilled).add(str(doc["key_color"]).upper())
    return conflict, spilled - conflict


def _key_color(crops: list, avoid: set[str] | None = None, spilled: set[str] | None = None) -> str:
    """The key colour furthest in hue from what must be drawn (review A4).

    A pixel of the art that carries part of a key's colour (SL.key_share above the
    policy level) would be read as a mix with the background and lose opacity when the
    key is removed: green on a mint button, magenta on a purple gem. The key whose hue
    the fewest pixels of the reference crops carry is chosen; ties keep the list order.
    `avoid` (KEY_CONFLICT) is never chosen. A `spilled` key (KEY_SPILL: a glow stayed on the
    edge, which another key does not cure) is left only for a key at least as far from the
    art: AS94 Shop bar_category (06/12) lost cyan, the one key its purple and yellow do not
    carry, and magenta on the purple bar was blocked as KEY_CONFLICT."""
    import numpy as np

    avoid = {k.upper() for k in avoid or ()}
    spilled = {k.upper() for k in spilled or ()} - avoid
    if not crops:
        return next((k for k in KEY_COLORS if k.upper() not in avoid | spilled), KEY_COLORS[0])
    level = float(P.load().runner("slice.key_choice_share"))
    pixels = np.concatenate([np.asarray(c.convert("RGB").resize((48, 48))).reshape(-1, 3) for c in crops]).astype(float)
    shares = {}
    for key in KEY_COLORS:
        rgb = np.array([int(key[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
        shares[key] = float((SL.key_share(pixels, rgb) > level).mean())
    keys = [k for k in KEY_COLORS if k.upper() not in avoid] or list(KEY_COLORS)
    fresh = [k for k in keys if k.upper() not in spilled]
    best_spilled = min((shares[k] for k in keys if k.upper() in spilled), default=None)
    if fresh and (best_spilled is None or min(shares[k] for k in fresh) <= best_spilled + 1e-9):
        keys = fresh
    best, best_share = keys[0], 2.0
    for key in keys:
        if shares[key] < best_share - 1e-9:
            best, best_share = key, shares[key]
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


def covered_note(plan: dict, cid: str, demo=None, place: dict | None = None) -> tuple[str, list[dict]]:
    """M9 (user 05/12): what the prompt says for a component the plan draws UNDER other components, and
    the list [{"component", "box_in_crop", "around"}] kept in the request. ("", []) when nothing covers
    it. `demo` (PIL image of the placement's screen) lets the script say whether the band around the
    covering component is this element's own rim (measured, gates/_plan_layers.around)."""
    import numpy as np

    from ..gates import _plan_layers as PLY

    cov = PLY.covering(plan, cid, P.load().effective_params("data.component_plan").params)
    if place is not None:
        cov = [p for p in cov if p["layout"] == place["layout"] and p["below_box"] == [float(v) for v in place["box"]]]
    rgb = np.asarray(demo) if demo is not None else None
    rows, rims = [], []
    for p in cov:
        b, a = p["below_box"], p["above_box"]
        ar = PLY.around(rgb, b, a) if rgb is not None else {"belongs_to": "unknown"}
        if p["nested"] and ar.get("belongs_to") != "below":
            continue                # an icon or a button simply inside a panel: the panel is drawn "empty inside" anyway
        rows.append({"component": p["above_component"],
                     "box_in_crop": [int(round(a[0] - b[0])), int(round(a[1] - b[1])), int(round(a[2])), int(round(a[3]))],
                     "around": ar.get("belongs_to"), **({"rim": ar["rim"]} if ar.get("rim") else {})})
        if ar.get("belongs_to") == "below":
            rims.append(f"{p['above_component']} (colour {ar['rim']})")
    if not rows:
        return "", []
    names = ", ".join(dict.fromkeys(r["component"] for r in rows))
    text = (f" On the screen this element lies UNDER {names}: draw it WHOLE, as if nothing covered it. Its outer "
            "outline is complete and continuous, and the area hidden behind what covers it is filled with the "
            "element's own material; no notch, no cut-out, no transparent hole and no dent that follows the shape of "
            f"what covers it. Do not draw {names}.")
    if rims:
        text += (" The band that shows around " + ", ".join(dict.fromkeys(rims)) + " on the screen is this element's own "
                 "rim material: keep that area solid, in that colour; only the inner surface may dip there.")
    return text, rows


def _reference_board(crops: list, names: list[str]) -> bytes:
    """ONE image with every crop in a grid, each labelled "<n>. <component>" (docs note 2)."""
    import io as _io
    import math

    from PIL import Image, ImageDraw, ImageFont

    cell = int(min(384, max(128, max(max(c.size) for c in crops))))
    label = max(16, cell // 12)
    try:
        font = ImageFont.truetype("arial.ttf", label)
    except OSError:
        font = ImageFont.load_default()
    cols = int(math.ceil(math.sqrt(len(crops))))
    rows = int(math.ceil(len(crops) / cols))
    pad = 16
    board = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + label + 2 * pad) + pad), (255, 255, 255))
    draw = ImageDraw.Draw(board)
    for i, (crop, name) in enumerate(zip(crops, names)):
        x = pad + (i % cols) * (cell + pad)
        y = pad + (i // cols) * (cell + label + 2 * pad)
        draw.text((x, y), f"{i + 1}. {name}", fill=(0, 0, 0), font=font)
        im = crop.copy()
        im.thumbnail((cell, cell), Image.LANCZOS)
        board.paste(im, (x + (cell - im.width) // 2, y + label + pad // 2 + (cell - im.height) // 2))
    buf = _io.BytesIO()
    board.save(buf, "PNG")
    return buf.getvalue()


def request_doc(kit: paths.Kit, run: dict, plan: dict, req: dict, units: dict) -> tuple[dict, dict[str, bytes]]:
    """(the request document, {kit path: PNG bytes of a reference crop})."""
    import io as _io

    from PIL import Image

    gap = int(P.load().runner("request.cell_gap_px"))
    comps = plan["components"]
    crops: dict[str, bytes] = {}
    refs, images, cells, lines, opened, crop_refs, used = [], [], {}, [], {}, [], {}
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
            used[target["image"]] = used.get(target["image"], 0) + 1
            demo = opened[layout]
            x, y, w, h = (int(round(v)) for v in place["box"])
            crop = demo.crop((max(0, x), max(0, y), min(demo.width, x + w), min(demo.height, y + h)))
            images.append(crop)
            buf = _io.BytesIO()
            crop.save(buf, "PNG")
            rel = f"{paths.REQUESTS_DIR}/{req['id']}/{cid}.png"
            crops[rel] = buf.getvalue()
            crop_refs.append({"path": rel, "sha256": io.sha256_bytes(buf.getvalue()), "role": "function",
                              "note": f"{cid}: what this element is (crop of the approved screen)"})
            _, largest = specs.placement_sizes(comp)
            cells[cid] = {"min_size": largest, "role": comp["role"], "parts": comp.get("parts"),
                          "stretchable": (comp.get("stretchable") or {}).get("axes", ""), "text": comp.get("text")}
            whole, under = covered_note(plan, cid, demo, place)
            if under:
                cells[cid]["covered_by"] = under
                crop_refs[-1]["note"] += ("; on the screen " + ", ".join(dict.fromkeys(u["component"] for u in under))
                                          + " covers part of it: that part must be completed, not left out")
            shape = comp.get("shape_note") if isinstance(comp.get("shape_note"), str) and comp["shape_note"].strip() else ""
            last = (units.get(cid) or {}).get("attempts") or []
            hint = "; ".join(dict.fromkeys(_HINTS[c] for c in (last[-1].get("codes") if last else []) or [] if c in _HINTS))
            note = (last[-1].get("note") if last else "") or ""
            who = "Why it is drawn again" if last and last[-1].get("stage") == "regen" else "The user asked"
            lines.append(f"{n}. {cid}: {_describe(cid, comp)}; at least {largest[0]}x{largest[1]} px, same shape and "
                         f"proportions as its reference crop." + whole + (f" Its whole shape: {shape.strip()}." if shape else "")
                         + (f" Fix from the last attempt: {hint}." if hint else "")
                         + (f" {who}: {note}" if note else ""))
    finally:
        for im in opened.values():
            im.close()
    # Docs note (2): image_gen takes at most `request.max_references` images. The screens come
    # first (the style), the one most used first; the crops go on ONE numbered board.
    limit = int(P.load().runner("request.max_references"))
    screens = sorted(refs, key=lambda r: -used.get(r["path"], 0))[:max(1, limit - 1)]
    dropped = [r["path"] for r in refs if r not in screens]
    if len(crop_refs) > 1:
        board = _reference_board(images, list(req["names"]))
        rel = f"{paths.REQUESTS_DIR}/{req['id']}/board.png"
        crops[rel] = board
        refs = screens + [{"path": rel, "sha256": io.sha256_bytes(board), "role": "function",
                           "note": "the elements to draw, numbered as in the prompt (crops of the approved screens)"}]
    else:
        refs = screens + crop_refs
    single = req["method"] == "gen_single"
    # one background scene alone, whatever the method (a sheet of one, or single): the whole image, no key
    scene = len(req["names"]) == 1 and (plan["components"].get(req["names"][0]) or {}).get("role") == "background_scene"
    key = None if scene else _key_color(images, *_avoid_keys(kit, req, units))
    head = ("One game UI element for production, centred" if single else
            f"A game UI sprite sheet for production with exactly {len(req['names'])} separate elements")
    if scene:                               # user 06/12: a full-screen scene is the whole image, never cut from a key
        from ..gates import data_export as G

        w0, h0 = G.max_placement(plan["components"][req["names"][0]]) or [16, 9]
        prompt = "\n".join([
            f"A game background scene for production that fills the WHOLE image edge to edge, in a {w0}:{h0} "
            "frame: no border, no frame, no flat background colour around it, no vignette.",
            "The scene:", *lines,
            "Match the place, colours, lighting and style of the approved screen (first reference); the crop shows "
            "the scene. Draw ONLY the scenery: no UI, panels, buttons, icons, text or characters of the screen.",
        ])
    else:
        prompt = ""
    prompt = prompt or "\n".join([
        f"{head}, on a flat solid {key} background: exactly this one colour up to the image border, no gradient, "
        "no texture, no shadow or glow on the background.",
        ("The element:" if single else
         "The elements, in this reading order (left to right, then top to bottom), each fully visible, not touching, "
         f"with at least {gap} px of background between them and to the image border:"),
        *lines,
        "Match the style, colours, outline and lighting of the approved screen (first reference). "
        + ("The last reference is a board with each element numbered as above: it shows what each element is; "
           if len(crop_refs) > 1 else "The crop shows what the element is; ")
        + "do not copy the screen behind them.",
        "No text, letters or numbers unless an element says so. No pressed or disabled variants. Nothing else in the image.",
    ])
    doc = {"schema": "gui.gen_request/2", "id": req["id"], "run_id": run["run_id"], "method": req["method"],
           "attempt": req["attempt"], "prompt": prompt, "references": refs, "crops": crop_refs,
           "screens_left_out": dropped, "transparent_background": False,
           "key_color": key, "plan_sha256": kit.sha(paths.PLAN),
           "expect": {"kind": "scene" if scene else "single" if single else "sheet", "names": list(req["names"]),
                      "cells": cells,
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


def _hex(key) -> str | None:
    """The key colour removed from an image as #RRGGBB (None: the image had no key background)."""
    if key is None:
        return None
    return "#" + "".join(f"{int(round(min(255, max(0, float(v))))):02X}" for v in key)


def _extract(path: Path) -> dict:
    """SL.extract_alpha with the policy values (A4: soft shadows / glows unmixed into alpha)."""
    pol = P.load()
    return SL.extract_alpha(SL.load(path), int(pol.runner("slice.key_tolerance")), 0,
                            float(pol.runner("slice.min_flat_share")), float(pol.runner("slice.soft_min_share")),
                            int(pol.runner("slice.soft_max_px")), float(pol.runner("slice.absorb_tolerance")),
                            float(pol.runner("slice.key_conflict_min_cos")))


def _cut_sheet(path: Path, names: list[str], single: bool, cells: dict | None = None,
               named: bool = False, scene: bool = False) -> tuple[dict[str, bytes], list[str], dict]:
    """({component: master PNG}, codes, info). Codes block every name of the request.
    KEY_CONFLICT (A4): the art itself is drawn in the key's hue (more than the policy share of
    the visible pixels deep inside the art carry the key): its shadows cannot be told from
    the art, so the image is not used; the next request picks another key colour.
    SHEET_ORDER_UNCERTAIN (B8): the regions in reading order do not have the proportions of
    the elements in request order (`cells` = expect.cells of the request) while another
    pairing does; the names must be given (`named`: --names was given, then it is trusted).
    info["preview_png"]: the sheet with numbered regions and the names they get."""
    pol = P.load()
    if scene:                                # a full-screen scene: the whole image, no key to remove (user 06/12)
        import numpy as np
        from PIL import Image

        with Image.open(path) as im:
            arr = np.asarray(im.convert("RGBA")).copy()
        arr[..., 3] = 255
        return {names[0]: _png(arr)}, [], {"background": "scene", "key_color": None}
    got = _extract(path)
    info = {"background": got["source"], "flat_share": got["flat_share"], "soft_px": got.get("soft_px", 0),
            "key_color": _hex(got["key"]), "key_conflict_share": got.get("key_conflict_share", 0.0)}
    if got.get("key_conflict_share", 0.0) > float(pol.runner("slice.key_conflict_max_share")):
        return {}, ["KEY_CONFLICT"], info
    rgba = got["rgba"]
    if single:
        arr = SL.whole(rgba)
        if arr is None:
            return {}, ["EMPTY_SHEET"], info
        return {names[0]: _png(arr)}, [], info
    if got["source"] == "opaque":
        return {}, ["BACKGROUND_NOT_FLAT"], info
    boxes, labels, dropped = SL.regions(rgba, int(pol.runner("slice.gap_px")), int(pol.runner("slice.min_area_px")))
    if len(boxes) > len(names):                       # one element drawn in pieces (speaker + waves)
        boxes, labels, joined = SL.merge_parts(boxes, labels, len(names), int(pol.runner("slice.part_join_px")))
        if joined:
            info["joined_parts"] = joined
    info.update(found=len(boxes), expected=len(names), dropped_specks=dropped,
                regions=[[b["x0"], b["y0"], b["x1"] - b["x0"] + 1, b["y1"] - b["y0"] + 1] for b in boxes])
    if not boxes:
        return {}, ["EMPTY_SHEET"], info
    info["preview_png"] = _rgb_png(SL.numbered_preview(rgba, boxes, names))
    if len(boxes) != len(names):
        return {}, ["SHEET_COUNT_MISMATCH"], info
    if cells and not named:
        expected = [tuple((cells.get(n) or {}).get("min_size") or (1, 1)) for n in names]
        match = SL.match_cells(boxes, expected, float(pol.runner("slice.order_margin")))
        info["order_check"] = {**match, "best_names": [names[match["best"].index(i)] for i in range(len(names))]
                               if len(match["best"]) == len(names) else []}
        if not match["ok"]:
            return {}, ["SHEET_ORDER_UNCERTAIN"], info
    return {name: _png(SL.cut(rgba, labels, box)) for name, box in zip(names, boxes)}, [], info


def _rgb_png(im) -> bytes:
    import io as _io

    buf = _io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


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
    if _unissued(run, [req]) and counted(run) + 1 > allowed(kit, run):
        raise GuiError("IMAGE_BUDGET_EXCEEDED", "Đã hết số ảnh người dùng duyệt; phải hỏi người dùng trước khi gen thêm.",
                       EXIT_USER, budget=budget(kit, run), fix="Gọi `export next` để hỏi người dùng.")
    src = Path(file)
    try:
        with Image.open(src) as im:
            size = [im.width, im.height]
            im.verify()
    except Exception:
        raise GuiError("IMAGE_INVALID", "Không đọc được ảnh.", path=str(file))
    sha = io.sha256_file(src)
    doc = kit.read_json_opt(f"{paths.REQUESTS_DIR}/{request_id}.json") or {}
    if sha in {r.get("sha256") for r in (doc.get("references") or []) + (doc.get("crops") or [])}             | {t["sha256"] for t in plan["targets"].values()}:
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
    cells = (doc.get("expect") or {}).get("cells") if isinstance(doc, dict) else None
    masters, codes, info = _cut_sheet(src, order, req["method"] == "gen_single", cells, bool(names),
                                      scene=isinstance(doc, dict) and (doc.get("expect") or {}).get("kind") == "scene")
    rel = f"{paths.GEN_DIR}/{request_id}.png"
    preview = info.pop("preview_png", None)
    preview_rel = f"{paths.GEN_DIR}/{request_id}__regions.png" if preview else None
    if codes == ["SHEET_ORDER_UNCERTAIN"]:
        # B8: not taken in (no attempt is used): the model looks at the preview and hands the
        # same image in again with --names in the order the regions are numbered.
        def keep_preview(tx: store.Tx) -> None:
            tx.write_bytes(preview_rel, preview)

        store.update(kit, keep_preview, "export.sheet_preview", "export")
        raise GuiError("SHEET_ORDER_UNCERTAIN",
                       "Không chắc vùng nào trên ảnh là component nào: tỷ lệ các vùng theo thứ tự đọc không khớp "
                       "các component theo thứ tự yêu cầu.", EXIT_GATE, codes=["SHEET_ORDER_UNCERTAIN"],
                       preview=preview_rel, regions=info.get("regions"), expected=order,
                       suggested=info.get("order_check", {}).get("best_names"),
                       fix="Mở ảnh xem thử (vùng được đánh số theo thứ tự đọc), rồi nộp lại CÙNG ảnh bằng `export "
                           "add-image` kèm --names liệt kê tên component theo đúng thứ tự số 1, 2, 3...")

    def mutate(tx: store.Tx) -> dict:
        r = tx.state["runs"]["export"]
        ig = r["image_gen"]
        _issue(kit, r, request_id)                 # counted when issued; here only if `generate` never issued it
        ig["requests"][request_id].update(status="submitted", submitted_at=io.now(), image=sha)
        tx.copy_in(src, rel)
        if preview:
            tx.write_bytes(preview_rel, preview)
        ig.setdefault("images", []).append({"request": request_id, "path": rel, "sha256": sha, "size": size,
                                            "names": list(order), "named": bool(names), "method": req["method"],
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
                                                 "request": request_id, "image_sha256": sha,
                                                 "key_color": info.get("key_color")})
        machine.reopen(r, "export", "masters", f"ảnh mới cho {request_id}")
        r["step"] = f"đã nhận ảnh cho {request_id}"
        return status

    status = store.update(kit, mutate, "export.add_image", "export").result
    run = store.load(kit)["runs"]["export"]
    return {"request": request_id, "image": {"path": rel, "sha256": sha, "size": size}, "codes": codes,
            "cut": {**info, "preview": preview_rel},
            "components": status, "budget": budget(kit, run)}


# ------------------------------------------------------- the plan was handed in again

def sync_units(kit: paths.Kit) -> list[str]:
    """After a plan was handed in again during production (a `fix` on the plan, the user's notes):
    every component keeps the image it already has. Its master is only cut and sized again by
    `export sprites` when its box or stretch changed; no request is opened for it and nothing is
    counted. The one exception: the plan now names another KIND of master for a component
    (generate <-> reuse <-> crop_clean). That is a new decision about where its image comes from,
    so the unit starts again with that method. -> the components started again."""
    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    units = units_of(run)
    again = [cid for cid, comp in specs.sprite_components(plan).items()
             if (units.get(cid) or {}).get("attempts") and units[cid]["attempts"][0]["method"] != base_method(comp)
             and units[cid].get("status") != "stopped"]
    if again:
        def mutate(tx: store.Tx) -> None:
            r = tx.state["runs"]["export"]
            us = units_of(r)
            for cid in again:
                us[cid] = {**retry.new_unit(), "restarted": {"because": "plan đổi kiểu master", "at": io.now()}}
            r["step"] = "plan đổi kiểu master: làm lại master cho " + ", ".join(again)

        store.update(kit, mutate, "export.units_restarted", "export")
    return again


# ------------------------------------------------- the plan is wrong, not the image

def wait_for_plan(unit: dict, problem: dict, plan_sha: str | None, rounds_max: int) -> str:
    """Inside a state write: the sprite of this unit is clean but the plan does not describe it
    (triage.plan_problem). The unit keeps its master (`cut`), no attempt is used. A plan handed in
    again that still does not fit is a new round; after `rounds_max` rounds the unit stops.
    -> "plan_fix" or "stopped"."""
    from . import triage as T

    old = unit.get("plan_fix") or {}
    rounds = int(old.get("rounds", 0)) + (0 if old and old.get("plan_sha256") == plan_sha else 1)
    used = attempt_in_use(unit)
    if used is not None:
        used["plan_codes"] = list(dict.fromkeys(list(used.get("plan_codes") or []) + list(problem["gate_codes"])))
    if rounds > rounds_max:
        unit.pop("plan_fix", None)
        return retry.stop(unit, [T.STOP_CODE] + list(problem["gate_codes"]))
    unit["status"] = "cut"
    unit["plan_fix"] = {"codes": list(problem["codes"]), "gate_codes": list(problem["gate_codes"]),
                        "plan_sha256": plan_sha, "rounds": rounds, "problem": problem, "at": io.now()}
    return "plan_fix"


def forget_plan_fix(unit: dict) -> None:
    unit.pop("plan_fix", None)


def attempt_in_use(unit: dict) -> dict | None:
    """The attempt whose image the master of the unit comes from: the latest one, or the earlier
    one `recover` went back to (`use`)."""
    attempts = unit.get("attempts") or []
    n = unit.get("use")
    if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= len(attempts):
        return attempts[n - 1]
    return attempts[-1] if attempts else None


def plan_fixes(kit: paths.Kit, run: dict) -> list[dict]:
    """The plan problems that wait for the model NOW: units that keep a clean master the plan on
    disk does not describe. A plan handed in again (another sha) is judged by the next `export sprites`."""
    sha = kit.sha(paths.PLAN)
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    comps = specs.sprite_components(plan)
    return [u["plan_fix"]["problem"] for cid, u in units_of(run).items()
            if cid in comps and u.get("status") == "cut" and isinstance(u.get("plan_fix"), dict)
            and u["plan_fix"].get("plan_sha256") == sha and isinstance(u["plan_fix"].get("problem"), dict)]


def _recut(kit: paths.Kit, run: dict, cid: str, attempt: dict) -> tuple[bytes, dict] | None:
    """(master PNG of `cid`, index meta) cut again from the image handed in for `attempt`, or None
    when that image is gone, changed, or cannot be cut the way it was."""
    rid = attempt.get("request")
    image = next((i for i in run["image_gen"].get("images") or [] if i.get("request") == rid), None)
    if not rid or image is None or kit.sha(image["path"]) != image.get("sha256") or attempt.get("image") != image["sha256"]:
        return None
    doc = kit.read_json_opt(f"{paths.REQUESTS_DIR}/{rid}.json")
    expect = (doc.get("expect") or {}) if isinstance(doc, dict) else {}
    names = image.get("names") or expect.get("names")
    if not isinstance(names, list) or cid not in names:
        return None
    method = image.get("method") or attempt.get("method")
    masters, codes, info = _cut_sheet(kit.path(image["path"]), list(names), method == "gen_single", expect.get("cells"),
                                      bool(image.get("named")), scene=expect.get("kind") == "scene")
    if codes or cid not in masters:
        return None
    return masters[cid], {"method": method, "attempt": attempt["n"], "request": rid, "image_sha256": image["sha256"],
                          "key_color": info.get("key_color")}


def recover(kit: paths.Kit) -> list[dict]:
    """Units that wait for a NEW image although an image already handed in is clean (the AS94 trial:
    five components were sent back to `generate` twice for a box of the plan).

    For every unit in `retry`: the newest attempt blocked at `sprites` ONLY by codes a plan can cause
    (triage.PLAN_CLASS) is built again, outside the kit, from the master it gave (cut again from its
    image when a later attempt replaced the master). When that sprite passes now, or its only
    problem is the plan, the unit goes back to `cut` with that master: no request, no image. An
    attempt the model itself sent back with `export regen` is never taken again. -> what was recovered."""
    from tempfile import TemporaryDirectory

    from . import sprites as SP
    from . import triage as T

    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    comps = specs.sprite_components(plan)
    index = (kit.read_json_opt(paths.MASTERS) or {}).get("components") or {}
    records = SP.nineslice_records(kit, run)
    plan_sha = kit.sha(paths.PLAN)
    found: dict[str, dict] = {}
    looked: dict[str, list[int]] = {}
    with TemporaryDirectory(prefix="gui_recover_") as tmp:
        for cid, comp in comps.items():
            unit = units_of(run).get(cid)
            if not unit or unit.get("status") != "retry":
                continue
            for att in reversed(unit.get("attempts") or []):
                codes = list(att.get("codes") or [])
                if att.get("stage") != "sprites" or not codes or any(c not in T.PLAN_CLASS for c in codes)                         or att.get("triage") == "image":
                    continue
                master, file, data = index.get(cid), None, None
                if not master or master.get("attempt") != att["n"] or kit.sha(master["path"]) != master.get("sha256"):
                    cut = _recut(kit, run, cid, att)
                    if cut is None:
                        continue
                    data, meta = cut
                    file = Path(tmp) / f"{cid}__a{att['n']}.png"
                    file.write_bytes(data)
                    master = {"path": f"{paths.MASTERS_DIR}/{cid}.png", **meta}
                got = SP.probe(kit, cid, comp, SP.effective_axes(cid, comp, records), master, file)
                img = None
                try:
                    import numpy as np
                    from PIL import Image

                    with Image.open(file if file is not None else kit.path(master["path"])) as im:
                        img = np.asarray(im.convert("RGBA")).copy()
                except Exception:
                    img = None
                problem = T.plan_problem(cid, comp, SP.effective_axes(cid, comp, records), got["codes"], got["info"],
                                         got["measured"], T.demo_look(kit, plan, cid), master_img=img) if got["codes"] else None
                if got["codes"] and problem is None:
                    looked.setdefault(cid, []).append(att["n"])        # the image is to blame after all
                    continue
                found[cid] = {"attempt": att["n"], "master": data, "meta": master, "problem": problem,
                              "codes": codes}
                break
    if not found and not looked:
        return []

    def mutate(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        units = units_of(r)
        for cid, ns in looked.items():
            for n in ns:
                units[cid]["attempts"][n - 1]["triage"] = "image"
        for cid, f in found.items():
            unit = units[cid]
            att = unit["attempts"][f["attempt"] - 1]
            att["plan_codes"] = list(dict.fromkeys(list(att.get("plan_codes") or []) + list(att.get("codes") or [])))
            att["codes"], att["triage"] = [], "plan"
            if f["master"] is not None:
                _write_masters(tx, kit, r, {cid: f["master"]},
                               {k: v for k, v in f["meta"].items() if k not in ("path", "sha256", "size")})
            if f["attempt"] != len(unit["attempts"]):
                unit["use"] = f["attempt"]
            else:
                unit.pop("use", None)
            unit["status"] = "cut"
            unit.pop("stopped_because", None)
            unit["recovered"] = {"attempt": f["attempt"], "codes": f["codes"], "at": io.now(),
                                 "recut": f["master"] is not None}
            if f["problem"]:
                wait_for_plan(unit, f["problem"], plan_sha, 10 ** 6)
        r["step"] = "dùng lại ảnh đã nộp cho " + ", ".join(sorted(found)) if found else r.get("step")

    if found:
        store.update(kit, mutate, "export.recover", "export")
    elif looked:
        store.update(kit, mutate, "export.recover.checked", "export")
    return [{"component": cid, "attempt": f["attempt"], "codes": f["codes"], "recut": f["master"] is not None,
             "plan_fix": (f["problem"] or {}).get("codes") or []} for cid, f in found.items()]


JUDGED = "M8"          # written on an attempt that `export assemble` blocked under the present rules


def recheck_assemble(kit: paths.Kit) -> list[str]:
    """Units an OLDER version of the skill sent back to `generate` from `export assemble` (real run AS94
    05/12: ten clean generated components were blocked for differing from the demo, two of them for a
    cut edge that was the stroke of a live label / the sprite's own displaced edge; the budget was used
    up). The user's decision M8 and the corrected measure may judge them differently, so such a unit is
    measured ONCE more before a new image is asked for: it goes back to `cut` with the master it has,
    no attempt and no image is spent. An attempt `export assemble` blocks under the present rules
    carries `judged` and is never taken again; neither is one that was rechecked. -> the components."""
    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    index = (kit.read_json_opt(paths.MASTERS) or {}).get("components") or {}
    todo = []
    for cid, comp in specs.sprite_components(plan).items():
        unit = units_of(run).get(cid)
        if not unit or unit.get("status") != "retry" or not unit.get("attempts"):
            continue
        att, master = unit["attempts"][-1], index.get(cid)
        if att.get("stage") != "assemble" or att.get("judged") or att.get("recheck") \
                or (comp.get("master") or {}).get("kind") != "generate":
            continue
        if not master or kit.sha(master["path"]) != master.get("sha256"):
            continue
        todo.append(cid)
    if not todo:
        return []

    def mutate(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        for cid in todo:
            unit = units_of(r)[cid]
            att = unit["attempts"][-1]
            att["recheck"] = {"rule": JUDGED, "codes": list(att.get("codes") or []), "at": io.now()}
            att["codes"], att["stage"] = [], None
            n = index[cid].get("attempt")
            if isinstance(n, int) and n != len(unit["attempts"]):
                unit["use"] = n
            unit["status"] = "cut"
            unit.pop("stopped_because", None)
        r["step"] = "đo lại ở bước ghép theo quyết định M8 (không gen lại): " + ", ".join(sorted(todo))

    store.update(kit, mutate, "export.recheck_assemble", "export")
    return todo


def run_script_methods(kit: paths.Kit) -> list[dict]:
    """Masters that need no image: `reuse` (a file already in the kit), `crop_clean`
    (the component's largest placement cut from the approved target) and `variant` (the base component's
    master recoloured, user 08/12; it waits until the base has its master, and falls back to a generated
    image when the base was stopped or the recolour fails the sprite gates)."""
    from PIL import Image

    run = store.load(kit)["runs"]["export"]
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    work = script_work(plan, units_of(run))
    if not work:
        return []
    done = []
    built: dict[str, tuple[dict, bytes | None, list[str], str | None]] = {}
    index = kit.read_json_opt(paths.MASTERS) or {}
    have = index.get("components") or {} if index.get("run_id") == run["run_id"] else {}
    units = units_of(run)
    for cid, nxt in work:
        comp = plan["components"][cid]
        master = comp.get("master") or {}
        data, codes, key = None, [], None
        if nxt["method"] == "variant":
            from ..sprite import recolor as RC

            base = master.get("of")
            if (units.get(base) or {}).get("status") == "stopped":
                codes = ["VARIANT_BASE_STOPPED"]
            elif base not in have:
                continue                                  # the base has no master yet: next round
            else:
                import numpy as np
                with Image.open(kit.path(have[base]["path"])) as im:
                    arr = np.asarray(im.convert("RGBA"))
                data = _png(RC.recolor(arr, master.get("colors") or []))
                key = have[base].get("key_color")
        elif nxt["method"] == "reuse" and master.get("kind") == "reuse":
            f = kit.path(str(master.get("from")))
            if io.sha256_file(f) != master.get("sha256"):
                codes = ["REUSE_FILE_CHANGED"]
            else:
                got = _extract(f)
                arr = SL.whole(got["rgba"])
                data, codes = (_png(arr), []) if arr is not None else (None, ["EMPTY_SHEET"])
                key = _hex(got["key"])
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
        built[cid] = (nxt, data, codes, key)
    if not built:
        return []

    def mutate(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        units = units_of(r)
        for cid, (nxt, data, codes, key) in built.items():
            unit = units.setdefault(cid, retry.new_unit())
            retry.start(unit, nxt["method"])
            if data is None:
                status = retry.fail(unit, codes, "masters")
            else:
                _write_masters(tx, kit, r, {cid: data}, {"method": nxt["method"], "attempt": nxt["n"], "key_color": key})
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
