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
_MASTER = {"generate": "gen mới", "reuse": "dùng lại", "crop_clean": "cắt từ demo", "derived": "suy ra",
           "variant": "biến thể màu"}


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

def layout_part(plan: dict, layout: str) -> dict:
    """The part of the plan one screen stands on: its target, every component placed on it (whole,
    shared ones too), its live texts and its placeholders. Luồng (08/12): a screen's approval is bound
    to this part, so a plan corrected elsewhere does not ask the user about this screen again."""
    comps = {cid: c for cid, c in sorted(plan["components"].items())
             if any(p.get("layout") == layout for p in c.get("placements") or [])}
    return {"target": plan["targets"][layout], "components": comps,
            "texts": [t for t in plan.get("texts") or [] if isinstance(t, dict) and t.get("layout") == layout],
            "placeholders": [h for h in plan.get("placeholders") or [] if isinstance(h, dict) and h.get("layout") == layout]}


def layout_sha(plan: dict, layout: str) -> str:
    return io.sha256_json(layout_part(plan, layout))


def subjects(run: dict, plan: dict, plan_sha: str) -> list[dict]:
    """What the user must approve, and what data.approval_signed then requires: the whole plan (its
    sha and the number of images) once, and each screen bound to its own part of the plan."""
    total = plan["image_gen_total"]
    out = [{"kind": "production_plan", "subject": run["run_id"], "type": "plan",
            "binds": {"plan_sha256": plan_sha, "image_gen_max": total}}]
    for layout in plan["targets"]:
        out.append({"kind": "production_plan", "subject": f"{run['run_id']}/{layout}", "type": "plan_layout",
                    "layout": layout, "binds": {"layout_sha256": layout_sha(plan, layout)}})
    return out


def _approved_before(kit: paths.Kit, run: dict) -> dict | None:
    """The plan the user approved last in this run (read back from the journal's copy by its sha), or None."""
    from ..ask import approvals as AP

    rec = AP.effective(kit.root)["records"].get(("production_plan", "plan", run["run_id"]))
    sha = (rec or {}).get("binds", {}).get("plan_sha256") if rec and rec["answer"]["value"] == "approve" else None
    if not sha or sha == kit.sha(paths.PLAN):
        return None
    for rel in (f"{paths.BACKUP_DIR}/{sha}",):
        doc = kit.read_json_opt(rel)
        if isinstance(doc, dict) and isinstance(doc.get("components"), dict):
            return doc
    return None


def _diff_rows(old: dict | None, plan: dict, layout: str) -> list[str]:
    """What changed on one screen since the plan the user approved last: components added, removed, changed."""
    if old is None or layout not in (old.get("targets") or {}):
        return []
    a, b = layout_part(old, layout)["components"], layout_part(plan, layout)["components"]
    rows = [f"  + thêm {cid}" for cid in b if cid not in a] + [f"  − bỏ {cid}" for cid in a if cid not in b]
    for cid in b:
        if cid in a and a[cid] != b[cid]:
            keys = sorted(k for k in set(a[cid]) | set(b[cid]) if a[cid].get(k) != b[cid].get(k))
            rows.append(f"  ~ sửa {cid}: " + ", ".join(keys))
    return rows


def _line(cid: str, c: dict, layout: str) -> str:
    boxes = [p for p in c["placements"] if p.get("layout") == layout]
    axes = G.axes_of(c)
    size = "×".join(str(v) for v in c.get("export_size") or [])
    labels = ", ".join(sorted({str(p["label"]) for p in boxes if p.get("label")}))
    return (f"{cid:<28} {c['role']:<16} {'chung' if c['layer'] == 'base' else 'riêng':<6} "
            f"{('giãn ' + axes) if axes else 'cố định':<9} {size:<10} {_MASTER.get((c.get('master') or {}).get('kind'), '?'):<12} "
            f"×{len(boxes)}" + (f"  chữ: {labels}" if labels else "")
            + (f"  state: {', '.join(c['states'])}" if c.get("states") != ["normal"] else ""))


def _number(draw, xy: tuple[float, float], n: int, color, size: int) -> None:
    """A numbered tag at the top-left of a box on the plan picture (the folded table uses the same numbers)."""
    from PIL import ImageFont

    try:
        font = ImageFont.load_default(size=size)
    except TypeError:                                       # Pillow < 10.1
        font = ImageFont.load_default()
    x, y = max(0, int(xy[0])), max(0, int(xy[1]))
    text = str(n)
    l, t, r, b = draw.textbbox((x, y), text, font=font)
    draw.rectangle([l - 3, t - 2, r + 3, b + 2], fill=color)
    draw.text((x, y), text, fill=(255, 255, 255), font=font)


def _new_families(old: dict | None, plan: dict, layout: str) -> list[tuple[str, list[str]]]:
    """Families (one shape, other colours: master {"kind": "variant", "of": base}) on one screen that the user
    has not approved yet: [(base, [variants])]. Export 09/12: the first time they are declared the user sees one
    picture per family, since those sprites will be the base recoloured, not drawn."""
    comps, before = plan["components"], (old or {}).get("components") or {}
    fams: dict[str, list[str]] = {}
    for cid, c in comps.items():
        m = c.get("master") or {}
        if m.get("kind") != "variant" or not any(p.get("layout") == layout for p in c.get("placements") or []):
            continue
        if old is not None and (before.get(cid) or {}).get("master") == m:
            continue                                        # approved as such before
        fams.setdefault(str(m.get("of")), []).append(cid)
    return sorted(fams.items())


def _plan_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    """Luồng (09/12, user: "bạn phải tự kiểm tra ... tìm cách làm sao để tôi bớt phải đọc nhiều"): the page
    shows what the user decides and nothing else. Per screen: ONE picture with numbered boxes, then only
    the lines that need them (what changed since their approval, a new colour family, an ad slot not
    exported, a hint of the machine). Everything the gates already checked (component table, live texts,
    layers covering each other, sheets) is folded under "Máy đã kiểm (đạt)"."""
    from PIL import Image, ImageDraw

    plan_sha = kit.sha(paths.PLAN)
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    comps = plan["components"]
    work = f"{WORK}/{plan_sha[:12]}"
    subs = subjects(run, plan, plan_sha)
    done = _answers(kit, subs)["found"]
    old = _approved_before(kit, run)
    total = plan["image_gen_total"]
    reserve = min(reserve_max(plan), max(default_reserve(plan), _last_reserve(kit, run)))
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
    kept = [plan["targets"][s_["layout"]]["screen"] for s_ in subs[1:]
            if (done.get(s_["subject"]) or {}).get("answer", {}).get("value") == "approve"]
    question = (f"Kế hoạch sửa lại giữa chừng: cần gen thêm {made['need']} ảnh (đã gen {made['used']}). Duyệt?" if made
                else f"Gen {total} ảnh, dự phòng ở ô bên dưới. Duyệt?")
    overview = ([f"Vùng giữ chỗ KHÔNG xuất: {len(held)} ("
                 + ", ".join(f"{PL.KIND_LABEL.get(h['kind'], h['kind'])} trên màn {plan['targets'][h['layout']]['screen']}"
                             for h in held) + "): không gen, không sprite, không vào gói giao."] if held else []) \
        + ([f"Component cần sửa theo yêu cầu: {', '.join(made['changed'])}"] if made and made["changed"] else [])
    details = "\n".join(
        [f"Số ảnh sẽ gen: {total}" + (f" (đã gen {made['used']}, {made['kept']} component dùng lại ảnh đã có)" if made else ""),
         f"Số component: {len(comps)} (dùng chung: {len(base)})", "", "Các sheet gen:"] + (sheets or ["  (không gen ảnh nào)"])
        + (["", "Dùng lại, không gen:"] + reuse if reuse else [])
        + ["", "Component dùng chung: " + (", ".join(base) or "không có")]
        + (["", "Màn bạn đánh dấu vẽ lại trong form:"] + redraw if redraw else [])
        + (["", "Màn không đổi so với lần bạn đã duyệt (không hỏi lại): " + ", ".join(kept)] if kept else [])
        + ["", "Dự phòng: số ảnh script được gen lại khi ảnh hỏng mà không hỏi giữa chừng; dùng hết mới hỏi bạn."])
    items = [{"subject": {"type": subs[0]["type"], "id": subs[0]["subject"]},
              "title": "Tổng quan", "binds": subs[0]["binds"], "question": question,
              "text": "\n".join(overview), "details": details, "approve_label": "Duyệt", "reject_label": "Sửa kế hoạch",
              "inputs": [{"id": "retry_reserve", "type": "int", "label": "Số ảnh dự phòng cho lần gen lại",
                          "default": reserve, "min": 0, "max": reserve_max(plan)}]}]
    header = f"{'#':>3} {'component':<28} {'vai':<16} {'master':<6} {'co giãn':<9} {'xuất (px)':<10} {'nguồn':<12} số chỗ"
    for sub in subs[1:]:
        layout = sub["layout"]
        if (done.get(sub["subject"]) or {}).get("answer", {}).get("value") == "approve":
            continue                                   # this screen's part of the plan is the one approved
        changes = _diff_rows(old, plan, layout)
        target = plan["targets"][layout]
        demo = Image.open(kit.path(target["image"])).convert("RGB")
        marked = demo.copy()
        draw = ImageDraw.Draw(marked)
        tag = max(14, demo.width // 70)
        images: list[dict] = []          # the numbered picture IS the demo, with the boxes on it
        rows, crops = [], []
        here = [(cid, c) for cid, c in comps.items() if any(p.get("layout") == layout for p in c["placements"])]
        crop_of: dict[str, bytes] = {}
        for n, (cid, c) in enumerate(here):
            color = _COLORS[n % len(_COLORS)]
            boxes = [p["box"] for p in c["placements"] if p.get("layout") == layout]
            for b in boxes:
                draw.rectangle([b[0], b[1], b[0] + b[2] - 1, b[1] + b[3] - 1], outline=color, width=max(2, demo.width // 360))
            for b in boxes:
                _number(draw, (b[0] + 2, b[1] + 2), n + 1, color, tag)
            b = max(boxes, key=lambda v: v[2] * v[3])
            x0, y0 = max(0, int(b[0])), max(0, int(b[1]))
            x1, y1 = min(demo.width, int(b[0] + b[2])), min(demo.height, int(b[1] + b[3]))
            crop_of[cid] = _png(demo.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1))))
            rows.append(f"{n + 1:>3} " + _line(cid, c, layout))
        fams = _new_families(old, plan, layout)
        fam_rows = []
        for fam_base, members in fams:
            for cid in [fam_base] + members:
                if cid in crop_of:
                    rel = f"{work}/{layout}/{cid}.png"
                    files[rel] = crop_of[cid]
                    crops.append({"role": "build", "path": rel,
                                  "label": f"Họ {fam_base}: " + ("hình gốc (gen)" if cid == fam_base else f"{cid} (đổi màu, không gen)")})
            fam_rows.append(f"Họ màu mới: {fam_base} → {', '.join(members)}. Biến thể là sprite gốc đổi màu, không gen. "
                            "Xem các ảnh \"Họ ...\" bên dưới: đúng là cùng hình, chỉ khác màu?")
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
            held_rows.append(f"{label[:1].upper()}{label[1:]} (gạch chéo trên ảnh): KHÔNG xuất"
                             + (f" ({h['note']})" if h["note"] else ""))
        share = sum(h["box"][2] * h["box"][3] for h in here_held) / float(demo.width * demo.height)
        warn = (f"CẢNH BÁO: vùng giữ chỗ chiếm {share:.0%} diện tích màn (trên {warn_ratio:.0%}). Phần này sẽ KHÔNG "
                "được xuất; xem kỹ nó có đúng chỉ là ô quảng cáo không.") if share > warn_ratio else None
        hint_rows = [f"Máy đọc thấy chữ quảng cáo ({', '.join(x['words'])})"
                     + (f" trong {', '.join(x['components'])}" if x.get("components") else "")
                     + ". Nếu là ô giữ chỗ quảng cáo không cần xuất: bấm \"Sửa kế hoạch\" và ghi rõ."
                     for x in hints if x["layout"] == layout]
        rel = f"{work}/{layout}/_overview.png"
        files[rel] = _png(marked)
        layer_rows, _ = _layers_view(plan, layout, demo, picture=False)
        demo.close()
        texts = [f"  \"{t.get('text')}\"" for t in plan.get("texts") or [] if isinstance(t, dict) and t.get("layout") == layout]
        mode = " — chế độ vẽ lại (ngưỡng nới)" if target.get("fidelity_mode") == "redraw" else ""
        decide = ((["Thay đổi so với lần bạn đã duyệt:"] + changes + [""] if changes else [])
                  + fam_rows + held_rows + ([warn] if warn else []) + hint_rows)
        items.append({"subject": {"type": sub["type"], "id": sub["subject"], "layout": layout, "screen": target["screen"]},
                      "title": f"Màn {target['screen']}{mode}" + (" — có thay đổi" if changes else ""), "binds": sub["binds"],
                      **({"verdict": f"Màn {target['screen']}: chế độ vẽ lại (ngưỡng nới), bạn đã chọn trong form; "
                                     "bản ghép được so với demo bằng ngưỡng nới hơn."} if mode else {}),
                      "question": f"{len(here)} component đánh số trên ảnh: đúng và đủ?",
                      "text": "\n".join(decide).strip(),
                      "details": "\n".join([header] + rows + (["", "Chữ tách riêng (live text):"] + texts if texts else [])
                                           + (["", "Lớp đè nhau (mỗi lớp dựng nguyên hình, phần bị che lấp bằng chất liệu "
                                               "của chính nó):"] + layer_rows if layer_rows else [])),
                      **({"placeholders": here_held} if here_held else {}),
                      **({"placeholder_warning": warn} if warn else {}),
                      **({"layers": layer_rows} if layer_rows else {}),
                      **({"families": [{"base": b_, "variants": m_} for b_, m_ in fams]} if fams else {}),
                      "images": images + [{"role": "build", "path": rel, "wide": True,
                                           "label": "Demo đã duyệt, component đánh số (bảng ở mục Máy đã kiểm)"}] + crops,
                      "approve_label": "Đúng và đủ", "reject_label": "Sửa kế hoạch"})
    return {"schema": "gui.review_page/2", "kind": "production_plan", "title": "Duyệt kế hoạch sản xuất sprite",
            "intro": ("Kế hoạch được sửa lại trong lúc sản xuất. Ảnh đã gen được dùng lại. Chỉ xem các dòng bên dưới; "
                      "phần máy đã kiểm được gấp lại." if made else
                      "Sprite sẽ làm cho từng màn, cắt từ demo bạn đã duyệt. Chưa gen ảnh nào. Chỉ xem ảnh đánh số và "
                      "các dòng bên dưới; phần máy đã kiểm được gấp lại."),
            "blocks": {"command": "export", "stage": "plan_review"}, "run_id": run["run_id"], "items": items}


def _layers_view(plan: dict, layout: str, demo, picture: bool = True) -> tuple[list[str], bytes | None]:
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
    if not listed or not picture:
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


def _last_reserve(kit: paths.Kit, run: dict) -> int:
    """The retry reserve the user approved last in this run (a corrected plan keeps it as its default)."""
    from ..ask import approvals as AP

    rec = AP.effective(kit.root)["records"].get(("production_plan", "plan", run["run_id"]))
    v = ((rec or {}).get("binds") or {}).get("retry_reserve") if rec and rec["answer"]["value"] == "approve" else None
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0


def default_reserve(plan: dict) -> int:
    """B4: the retry reserve proposed on the plan page: policy turns per sheet (default +1 per sheet)."""
    per = int(P.load().runner("export.retry_reserve_per_sheet"))
    return per * len(plan.get("sheets") or {})


def reserve_max(plan: dict) -> int:
    """The most the page accepts: the images of the plan once more (a whole second try)."""
    return max(default_reserve(plan), int(plan.get("image_gen_total") or 0))


CARRY_KEYS = ("placements", "export_size", "max_placement", "nine_slice", "stretchable", "shape_note")
CARRY_TOP = ("components", "texts", "masks")       # the sheets (what is generated) stay exactly the same


def plan_carry(kit: paths.Kit, run: dict, plan: dict | None = None, plan_sha: str | None = None) -> dict | None:
    """Luồng (09/12, user: "bạn phải tự kiểm tra, tôi mong muốn kết quả cuối cùng"): a plan the machine
    corrected in the middle of production keeps the approval the user SIGNED for the plan before it, when
    nothing in the correction is the user's to decide: images were made already and none is needed now,
    the sheets to generate are the same and the number of images within what was signed (so the
    correction asks no new image), the same components on the same screens, and each
    component changed only where it was cut (box, size, stretch, 9-slice, shape note). A family declared
    (master changed), a component added or removed, a new screen: the user is asked. Nothing is written to
    the ledger; this is derived from the files every time it is read, so it lapses the moment the plan
    changes in any other way. Only facts of the plan count (and that images were made: a count that never
    goes down), never the state of production, so a sprite redone later does not take the approval away.
    Returns the evidence and the records (with the binds they were signed with) the stage then stands on,
    or None."""
    from ..ask import approvals as AP

    plan = plan if plan is not None else kit.read_json(paths.PLAN, "gui.plan/2")
    plan_sha = plan_sha or kit.sha(paths.PLAN)
    eff = AP.effective(kit.root)
    if not eff["ok"]:
        return None
    rec = eff["records"].get(("production_plan", "plan", run["run_id"]))
    if not rec or rec["answer"]["value"] != "approve":
        return None
    b = rec.get("binds") or {}
    old_sha, mx = b.get("plan_sha256"), b.get("image_gen_max")
    if not isinstance(old_sha, str) or old_sha == plan_sha or not isinstance(mx, int):
        return None
    old = kit.read_json_opt(f"{paths.BACKUP_DIR}/{old_sha}")
    if not isinstance(old, dict) or not isinstance(old.get("components"), dict):
        return None
    total = plan.get("image_gen_total")
    made = _already_made(kit, run, plan)
    if not made or not isinstance(total, int) or total > mx:
        return None
    if any(n["page"] == "nineslice_review" for n in user_notes(kit, run)):
        return None                    # the user typed a refusal the plan must answer: they see the plan again
    if any(k not in CARRY_TOP for k in set(old) | set(plan) if old.get(k) != plan.get(k)):
        return None
    ca, cb = old["components"], plan["components"]
    if set(ca) != set(cb):
        return None
    changed = {}
    for cid in sorted(cb):
        keys = sorted(k for k in set(ca[cid]) | set(cb[cid]) if ca[cid].get(k) != cb[cid].get(k))
        if any(k not in CARRY_KEYS for k in keys):
            return None
        if keys:
            changed[cid] = keys
    subs = subjects(run, plan, plan_sha)
    require = [{"kind": subs[0]["kind"], "subject": subs[0]["subject"],
                "binds": {"plan_sha256": old_sha, "image_gen_max": mx}}]
    for s in subs[1:]:
        lr = eff["records"].get((s["kind"], s["type"], s["subject"]))
        signed = {"layout_sha256": layout_sha(old, s["layout"])}
        if not lr or lr["answer"]["value"] != "approve" or (lr.get("binds") or {}).get("layout_sha256") != signed["layout_sha256"]:
            return None
        require.append({"kind": s["kind"], "subject": s["subject"], "binds": signed})
    reserve = b.get("retry_reserve")
    return {"from_plan_sha256": old_sha, "approval_id": rec["id"], "image_gen_max": mx,
            "retry_reserve": reserve if isinstance(reserve, int) and not isinstance(reserve, bool) else 0,
            "images_made": made["used"], "images_needed": 0, "changed": changed, "require": require}


def plan_decision(kit: paths.Kit, run: dict) -> dict:
    """{"status": "none" | "approved" | "rejected", "require", "notes", "plan_sha256", "image_gen_max",
    "retry_reserve"} from the ledger, for the plan as it is on disk NOW (an answer about another plan
    sha counts as none). The reserve is the number the user approved on the page (binds.retry_reserve).
    A plan corrected mid-production with nothing for the user to decide is "approved" with `auto`
    (plan_carry): `require` is then the records signed for the plan before it."""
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
    elif not got["found"]:
        carry = plan_carry(kit, run, plan, plan_sha)
        if carry:
            out.update(status="approved", auto=carry, require=carry["require"],
                       image_gen_max=carry["image_gen_max"], retry_reserve=carry["retry_reserve"])
    return out


# =========================================================== nineslice_review

NINE_GATE = "sprite.nineslice_roundtrip"


def nine_auto(kit: paths.Kit, run: dict, manifest: dict | None = None) -> dict[str, dict]:
    """Luồng (09/12, approved by the user): {element key: evidence} of the 9-slices nobody needs to look at.
    The user already chose that the component stretches (the plan they approved says so), and the machine
    proved this canvas: the round trip (sprite.nineslice_roundtrip) drew it back at the sizes it is used at
    and got the master, on the very bytes the manifest holds, min / max previews made. A 9-slice the user
    already answered in this run stays theirs. Derived from the files each time (the canvas bytes are in
    the evidence): a sprite made again is proved again."""
    from . import sprites as SP

    manifest = manifest if manifest is not None else (kit.read_json_opt(paths.MANIFEST) or {"elements": {}})
    plan = kit.read_json_opt(paths.PLAN) or {}
    qa = (kit.read_json_opt(paths.SPRITE_QA) or {}).get("components") or {}
    answered = SP.nineslice_records(kit, run)
    out = {}
    for key, e in (manifest.get("elements") or {}).items():
        ns, cid = e.get("nine_slice"), e.get("component")
        comp = (plan.get("components") or {}).get(cid)
        q = qa.get(cid) or {}
        rt = (q.get("gates") or {}).get(NINE_GATE) or {}
        if not ns or not comp or key in answered or not G.axes_of(comp):
            continue
        if q.get("verdict") != "pass" or not rt.get("ok") or not ns.get("canvas_sha256") \
                or q.get("sha256") != ns["canvas_sha256"] or kit.sha(e["file"]) != ns["canvas_sha256"]:
            continue
        prev = ns.get("preview") if isinstance(ns.get("preview"), dict) else {}
        if not all(prev.get(k) and kit.path(prev[k]).is_file() for k in ("min", "max")):
            continue
        out[key] = {"by": "auto", "component": cid, "canvas_sha256": ns["canvas_sha256"], "plan_axes": G.axes_of(comp),
                    "roundtrip": NINE_GATE}
    return out


def nine_subjects(kit: paths.Kit, run: dict) -> list[dict]:
    """One subject per element the manifest holds a 9-slice for that the user must answer (not nine_auto);
    bound to the bytes of its canvas."""
    manifest = kit.read_json_opt(paths.MANIFEST) or {"elements": {}}
    auto = nine_auto(kit, run, manifest)
    out = []
    for key, e in manifest["elements"].items():
        ns = e.get("nine_slice")
        if ns and key not in auto:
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
            "auto": nine_auto(kit, run),
            "approved": {s["subject"]: got["found"][s["subject"]]["id"] for s in approved},
            "require": _require(approved), "ledger_ok": got["ledger_ok"], "ledger_codes": got["ledger_codes"]}


def _nine_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    d = nine_decision(kit, run)
    todo = [s for s in nine_subjects(kit, run) if s["subject"] in d["undecided"]]
    if not todo:
        raise ValueError("không còn 9-slice nào chờ duyệt; gọi `export next`")
    items = [_nine_item(kit, plan, manifest, s, files, False) for s in todo]
    return {"schema": "gui.review_page/2", "kind": "nineslice", "title": "Duyệt 9-slice",
            "intro": "Component co giãn được xuất thành một sprite gọn; trong game phần giữa được kéo giãn, góc giữ "
                     "nguyên. Chọn \"Không dùng 9-slice\" nếu nó không nên co giãn: nó được xuất nguyên cỡ.",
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


def _region(kit: paths.Kit, row: dict, layout: str, cid: str) -> tuple[int, int, int, int]:
    """The box (x0, y0, x1, y1) around one component on its assembled screen, as the page crops it."""
    boxes = [r["box"] for r in row["components"][cid]["regions"].values() if r.get("box")]
    if not boxes:
        doc = kit.read_json(f"{paths.MOCKUPS_DIR}/{layout}.json")
        boxes = [[i["x"], i["y"], i["x"] + i["w"], i["y"] + i["h"]] for i in doc["items"] if i["component"] == cid]
    pad = 8
    return (int(min(b[0] for b in boxes) - pad), int(min(b[1] for b in boxes) - pad),
            int(max(b[2] for b in boxes) + pad), int(max(b[3] for b in boxes) + pad))


def _crop(im, box):
    x0, y0, x1, y1 = box
    return im.convert("RGB").crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))


def _region_sha(kit: paths.Kit, row: dict, layout: str, cid: str, cache: dict) -> str:
    """sha256 of what the user sees for one component: where it is on the screen and the assembled pixels
    there (its crop of the render). Moving it changes the place even when the crop looks the same."""
    from PIL import Image

    path = row["render"]["path"]
    if path not in cache:
        with Image.open(kit.path(path)) as im:
            cache[path] = im.convert("RGB").copy()
    box = _region(kit, row, layout, cid)
    crop = _crop(cache[path], box)
    return io.sha256_bytes(f"{box}|{crop.width}x{crop.height}|".encode() + crop.tobytes())


def sprite_subjects(kit: paths.Kit, run: dict, ctx: dict | None = None) -> list[dict]:
    """The sprite set, each assembled screen, and each component to look at. Luồng (08/12): a component
    is bound to its own sprite and to the pixels of its own region on the screen (not to the whole
    render), so redoing one component does not ask again about the others."""
    ctx = ctx or _sprite_context(kit, run)
    report, manifest = ctx["report"], ctx["manifest"]
    cache: dict = {}
    out = [{"kind": "sprite_review", "type": "sprite_set", "subject": run["run_id"],
            "binds": {"run_id": run["run_id"], "sprites": ctx["sprites"]}}]
    for layout, row in report["layouts"].items():
        out.append({"kind": "sprite_review", "type": "layout_render", "subject": layout, "of_layout": layout,
                    "binds": {"run_id": run["run_id"], "render_sha256": kit.sha(row["render"]["path"]),
                              "target_sha256": row["target"]["sha256"]}})
        for cid in row.get("needs_review") or []:
            plan_key = next((i for i in manifest["elements"] if manifest["elements"][i]["component"] == cid), None)
            out.append({"kind": "sprite_review", "type": "component", "subject": f"{layout}/{cid}",
                        "of_layout": layout, "component": cid,
                        "binds": {"run_id": run["run_id"], "sprite_sha256": ctx["sprites"].get(plan_key),
                                  "region_sha256": _region_sha(kit, row, layout, cid, cache)}})
    return out


def nine_merged(run: dict) -> bool:
    """Luồng (08/12): the 9-slice answers are asked on the sprite page (the run decided it at its
    nineslice_review stage, which it then skipped). A run that passed nineslice_review keeps it."""
    return bool(run.get("nine_merged"))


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


def _nine_item(kit: paths.Kit, plan: dict, manifest: dict, s: dict, files: dict[str, bytes], merged: bool) -> dict:
    """One 9-slice answer: the demo crop, the sprite and its 9-slice at the smallest and largest place."""
    from PIL import Image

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
    extra = (f"\nChỉ có một cỡ theo chiều {', '.join(synth)}; hai bản xem thử co giãn thêm theo chiều đó (cỡ minh họa).") if synth else ""
    corner = (ns.get("preview") or {}).get("corner")
    return {
        "subject": {"type": "element", "id": s["subject"]}, "title": f"9-slice · {cid}",
        **({"kind": "nineslice"} if merged else {}),
        "binds": s["binds"], "question": "",
        "text": (f"Sprite gọn {e['width']}×{e['height']} px; border trái {ns['left']}, phải {ns['right']}, "
                 f"trên {ns['top']}, dưới {ns['bottom']} px. Trong các màn: từ {lo[0]}×{lo[1]} đến {hi[0]}×{hi[1]} px." + extra),
        "images": [{"role": "demo", "path": rel, "label": f"Demo ({place['layout']})"},
                   {"role": "build", "path": e["file"], "label": f"Sprite gọn {e['width']}×{e['height']}"},
                   {"role": "build", "path": ns["preview"]["min"], "label": f"Nhỏ nhất ({kind}) {lo[0]}×{lo[1]}"},
                   {"role": "build", "path": ns["preview"]["max"], "label": f"Lớn nhất ({kind}) {hi[0]}×{hi[1]}"}]
                  + ([{"role": "build", "path": corner, "label": "Góc trên trái, phóng to"}] if corner else []),
        "approve_label": "Dùng 9-slice", "reject_label": "Không dùng 9-slice"}


def _marked_render(kit: paths.Kit, row: dict, layout: str, rel: str, files: dict[str, bytes]) -> str:
    """Luồng (09/12, approved by the user): the assembled screen with every component the machine found a
    little off the demo outlined and named, so one picture per screen replaces a pair per component."""
    from PIL import Image, ImageDraw, ImageFont

    with Image.open(kit.path(row["render"]["path"])) as im:
        out = im.convert("RGB").copy()
    draw = ImageDraw.Draw(out)
    amber, width = (245, 166, 35), max(3, out.width // 300)
    try:
        font = ImageFont.load_default(size=max(14, out.width // 80))
    except TypeError:
        font = ImageFont.load_default()
    for cid in row.get("needs_review") or []:
        x0, y0, x1, y1 = _region(kit, row, layout, cid)
        draw.rectangle([x0, y0, x1, y1], outline=amber, width=width)
        l, t, r, b = draw.textbbox((x0, y0), cid, font=font)
        ty = y0 - (b - t) - 6 if y0 - (b - t) - 6 >= 0 else y1 + 2
        draw.rectangle([x0, ty, x0 + (r - l) + 8, ty + (b - t) + 6], fill=amber)
        draw.text((x0 + 4, ty + 1), cid, fill=(30, 30, 30), font=font)
    files[rel] = _png(out)
    return rel


def _sprite_page(kit: paths.Kit, run: dict, files: dict[str, bytes]) -> dict:
    from PIL import Image

    ctx = _sprite_context(kit, run)
    report, manifest = ctx["report"], ctx["manifest"]
    blocked = sorted(c for c, v in report["components"].items() if v["verdict"] == "block")
    if blocked:                                   # a block is never shown as "please look" (user, 04/12)
        raise ValueError("còn component bị chặn (" + ", ".join(blocked) + "); gọi `export next` để làm lại")
    subs = sprite_subjects(kit, run, ctx)
    done = _answers(kit, subs)["found"]
    ok = {sid for sid, rec in done.items() if rec["answer"]["value"] == "approve"}
    digest = io.sha256_json({"sprites": ctx["sprites"], "binds": [s["binds"] for s in subs]})[:12]
    work = f"{WORK_SPRITES}/{digest}"
    keys = list(ctx["sprites"])
    plan = kit.read_json_opt(paths.PLAN) or {}
    plan_comps = plan.get("components") or {}
    items: list[dict] = []
    if subs[0]["subject"] not in ok:
        sheet_images = []
        for name, data in _sheets(kit, manifest, keys):
            files[f"{work}/{name}"] = data
            sheet_images.append({"role": "build", "path": f"{work}/{name}",
                                 "label": "Nền sáng" if "light" in name else "Nền tối"})
        variant_of = {c: (v.get("master") or {}).get("of") for c, v in plan_comps.items()
                      if (v.get("master") or {}).get("kind") == "variant"}
        table = "\n".join(f"{manifest['elements'][k]['component']:<28} {manifest['elements'][k]['plan_role']:<16} "
                          f"{manifest['elements'][k]['width']}×{manifest['elements'][k]['height']:<6} "
                          f"{'9-slice' if manifest['elements'][k].get('nine_slice') else 'cố định':<8} "
                          f"{', '.join(ctx['used'][k])}"
                          + (f"  (biến thể màu của {variant_of[manifest['elements'][k]['component']]}, không gen ảnh)"
                             if manifest['elements'][k]['component'] in variant_of else "") for k in keys)
        items.append({"subject": {"type": "sprite_set", "id": run["run_id"]}, "title": f"Bảng sprite ({len(keys)} sprite)",
                      "binds": subs[0]["binds"], "question": "Bộ sprite trên nền sáng / tối đạt?",
                      "details_title": "Máy đã kiểm (đạt): trim, chia hết 4, alpha, nền trong suốt, tách vai, không chữ "
                                       "nướng, kích thước tối ưu",
                      "details": f"{'component':<28} {'vai':<16} {'cỡ (px)':<10} {'loại':<8} màn dùng\n" + table,
                      "images": sheet_images, "approve_label": "Đạt", "reject_label": "Sửa sprite"})
    if nine_merged(run):                          # the 9-slice answers not given yet (they used to be a page of their own)
        nine = nine_decision(kit, run)
        for s in nine_subjects(kit, run):
            if s["subject"] in nine["undecided"]:
                items.append(_nine_item(kit, plan, manifest, s, files, True))
    many = len(report["layouts"]) > 1
    renders: dict = {}
    for s in subs[1:]:
        if s["subject"] in ok:
            continue                              # answered for these very pixels already: not asked again
        layout = s["of_layout"]
        row = report["layouts"][layout]
        where = f" · màn {row['screen']}" if many else ""
        if s["type"] == "layout_render":
            n_review = len(row.get("needs_review") or [])
            marked = _marked_render(kit, row, layout, f"{work}/{layout}/_marked.png", files) if n_review else None
            items.append({"subject": {"type": s["type"], "id": s["subject"], "screen": row["screen"]},
                          "title": f"Màn {row['screen']} ghép từ sprite", "binds": s["binds"],
                          "question": "Màn ghép giống demo?",
                          "verdict": f"{len(row['components']) - n_review} component đạt"
                                     + (f", {n_review} khoanh vàng là chỗ máy đo thấy hơi khác demo" if n_review else "")
                                     + ". Chữ là live text, có thể khác font của demo."
                                     + (f" {len(row['placeholders'])} vùng giữ chỗ quảng cáo để trống (không xuất)."
                                        if row.get("placeholders") else ""),
                          "images": [{"role": "demo", "path": row["target"]["path"], "label": "Demo đã duyệt"},
                                     {"role": "build", "path": marked or row["render"]["path"],
                                      "label": "Ghép từ sprite" + (" (khoanh vàng: hơi khác demo)" if marked else "")}],
                          "approve_label": "Đạt", "reject_label": "Sửa"})
            continue
        cid = s["component"]
        comp_row = row["components"][cid]
        box = _region(kit, row, layout, cid)
        pair = {}
        for role, src in (("demo", row["target"]["path"]), ("build", row["render"]["path"])):
            if src not in renders:
                with Image.open(kit.path(src)) as im:
                    renders[src] = im.convert("RGB").copy()
            rel = f"{work}/{layout}/{cid}__{role}.png"
            files[rel] = _png(_crop(renders[src], box))
            pair[role] = rel
        worst = min((r["ssim"] for r in comp_row["regions"].values() if r.get("ssim") is not None), default=None)
        de = max((r["delta_e"] for r in comp_row["regions"].values() if r.get("delta_e") is not None), default=None)
        shown = comp_row.get("shown") or []
        if shown:                                 # M8: clean, regenerated, differs from the demo: the user decides
            master = (plan_comps.get(cid) or {}).get("master") or {}
            if master.get("kind") == "variant":   # user 09/12: a recolour is fixed by its colours, never by an image
                made, verdict = f"sprite {master.get('of')} đổi màu", [f"biến thể của {master.get('of')}"] + shown
                fix = "Sửa (dời / đổi cỡ, hay sửa màu: không tốn ảnh)"
            else:
                made, verdict, fix = "sprite gen lại", shown, "Sửa (dời / đổi cỡ, hay vẽ lại)"
            items.append({"subject": {"type": "component", "id": s["subject"], "of_layout": layout, "component": cid},
                          "title": f"ĐƯA BẠN XEM · {cid}{where}", "binds": s["binds"], "group": "shown",
                          "question": "", "verdict": "; ".join(verdict),
                          "images": [{"role": "demo", "path": pair["demo"], "label": f"Demo đã duyệt — vùng {cid}"},
                                     {"role": "build", "path": pair["build"], "label": f"Ghép từ {made} — vùng {cid}"}],
                          "shown": shown, "approve_label": "Đạt", "reject_label": fix})
            continue
        items.append({"subject": {"type": "component", "id": s["subject"], "of_layout": layout, "component": cid},
                      "title": f"{cid}{where}", "binds": s["binds"], "question": "", "group": "look",
                      "verdict": f"SSIM {worst}, ΔE {de}",
                      "images": [{"role": "demo", "path": pair["demo"], "label": "Demo"},
                                 {"role": "build", "path": pair["build"], "label": "Ghép"}],
                      "approve_label": "Đạt", "reject_label": "Làm lại"})
    if not items:
        raise ValueError("không còn mục nào chờ duyệt trên trang sprite; gọi `export next`")
    looks = sum(1 for it in items if it.get("group") == "look")
    n_shown = sum(1 for it in items if it.get("group") == "shown")
    return {"schema": "gui.review_page/2", "kind": "sprite_review", "title": "Duyệt sprite",
            "intro": "Xem bộ sprite và mỗi màn ghép lại từ chính chúng, cạnh demo. Lỗi cắt, nền, sprite trống đã bị máy "
                     "trả về làm lại; mục đã duyệt mà không đổi thì không hỏi lại.",
            "groups": {"shown": {"title": "ĐƯA BẠN XEM: sprite gen lại / đổi màu, cắt sạch, khác demo",
                                 "text": f"{n_shown} sprite qua mọi cổng nhưng nét vẽ hoặc vị trí khác demo. Bạn quyết từng "
                                         "cái (trái: demo, phải: ghép). Chưa đạt thì bấm Sửa và ghi \"dời / đổi cỡ\" (sửa "
                                         "kế hoạch, không tốn ảnh) hay \"vẽ lại\" (gen lại, tốn một ảnh). Biến thể đổi màu thì ghi \"sửa màu\" "
                                         "(đổi màu lại, không tốn ảnh).",
                                 "all_label": "Duyệt cả nhóm"},
                       "look": {"title": "Khoanh vàng: hơi khác demo",
                                "text": f"{looks} component lệch nhẹ (ngưỡng không đổi), đã khoanh trên ảnh màn ghép. "
                                        "Ổn thì bấm \"Duyệt cả nhóm\"; cần làm lại cái nào thì mở cặp ảnh của nó.",
                                "all_label": "Duyệt cả nhóm", "fold": True}},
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
    """The boxes of the PSD's components under the names the QA gives them (nested ones by their path)."""
    from ..gates import _psd_doc as D
    from ..gates import _psd_evidence as E

    return E.component_boxes(D.load(psd))


_KIND = {"group": "Nhóm", "shape": "Shape", "smartobject": "Smart Object", "type": "Chữ", "pixel": "Ảnh"}


def psd_layer_tree(psd: Path) -> str:
    """The PSD's layers as indented text, top to bottom as Photoshop's Layers panel lists them: kind, name,
    size and place, layer effects, mask, clipping, hidden; a text layer shows its words."""
    from psd_tools import PSDImage

    out = []

    def walk(group, depth):
        for layer in reversed(list(group)):          # the Layers panel lists the top layer first
            l, t, r, b = layer.bbox
            bits = [f"{_KIND.get(layer.kind, layer.kind)} \"{layer.name}\""]
            if layer.kind == "type":
                bits.append("“" + " ".join(str(layer.text or "").split())[:60] + "”")
            if r > l and b > t:
                bits.append(f"{r - l}×{b - t} tại ({l},{t})")
            if layer.has_effects():
                bits.append("hiệu ứng: " + ", ".join(type(e).__name__ for e in layer.effects if e.enabled))
            if getattr(layer, "mask", None) is not None:
                bits.append("có mask")
            if layer.clipping:
                bits.append("clipping")
            if not layer.visible:
                bits.append("ẩn")
            out.append("  " * depth + " · ".join(bits))
            if layer.is_group():
                walk(layer, depth + 1)

    walk(PSDImage.open(psd), 0)
    return "\n".join(out)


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
            psd_rel = f"export/work/{layout}/psd/{layout}.psd"
            items.append({"subject": {"type": s["type"], "id": layout}, "title": f"PSD màn {layout}",
                          "binds": s["binds"], "question": "PSD giống màn ghép bạn đã duyệt?",
                          "verdict": f"{len(row['verdicts']) - n} component đạt" + (f", {n} hơi khác (bên dưới)" if n else "")
                                     + ". Chữ là live text, có thể khác nét.",
                          "details_title": f"Cây layer của PSD · máy đã thử sửa trong Photoshop {len(row.get('trials') or [])} "
                                           "lần, đều hợp lệ" + (f" (miễn: {', '.join(row['waived_trial_kinds'])})"
                                                                if row.get("waived_trial_kinds") else ""),
                          "images": [{"role": "demo", "path": row["target"]["path"], "label": "Màn ghép đã duyệt"},
                                     {"role": "build", "path": row["render"], "label": "PSD (Photoshop render)"}],
                          "files": [{"path": psd_rel, "label": f"File PSD {layout}"}],
                          "details": psd_layer_tree(kit.path(psd_rel)),
                          "reject_label": "Yêu cầu sửa PSD"})
            boxes = _psd_boxes(kit.path(psd_rel))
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
                safe = __import__("re").sub(r"[^A-Za-z0-9_.-]+", "_", cid.rsplit("/", 1)[-1] if "/" in cid else cid)
                rel = f"{work}/{layout}/{safe}__{role}.png"
                files[rel] = _png(im.convert("RGB").crop(box))
                pair[role] = rel
        why = (row["verdicts"].get(cid) or {}).get("reasons") or []
        items.append({"subject": {"type": "component", "id": s["subject"], "of_layout": layout, "component": cid},
                      "title": f"{cid.rsplit('/', 1)[-1]} · màn {layout}", "binds": s["binds"], "question": "",
                      "group": "psd_look", "verdict": "; ".join(why),
                      "images": [{"role": "demo", "path": pair["demo"], "label": "Màn ghép đã duyệt"},
                                 {"role": "build", "path": pair["build"], "label": "PSD (Photoshop render)"}],
                      "reject_label": "Chưa đạt (ghi rõ muốn sửa gì)"})
    looks = sum(1 for it in items if it.get("group") == "psd_look")
    return {"schema": "gui.review_page/2", "kind": "psd_review", "title": "Duyệt PSD",
            "intro": "So PSD dựng trong Photoshop với màn ghép bạn đã duyệt. Nút mở / tải file PSD và cây layer ở mục màn "
                     "hình. Lỗi cấu trúc (cắt vuông, ảnh đè shape, chữ ẩn) đã bị máy chặn, không có ở đây.",
            **({"groups": {"psd_look": {"title": "Máy đo thấy hơi khác màn ghép",
                                        "text": f"{looks} component. Ổn thì bấm \"Duyệt cả nhóm\"; cần sửa cái nào thì "
                                                "mở cặp ảnh của nó.", "all_label": "Duyệt cả nhóm", "fold": True}}}
               if looks else {}),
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
                    "text": f"{cid} (9-slice, người dùng chọn \"{label}\"): {note}"})
    for cid, unit in sorted(M.units_of(run).items()):
        last = (unit.get("attempts") or [{}])[-1]
        note = str(last.get("note") or "").strip()
        if unit.get("status") == "retry" and last.get("stage") == "sprite_review" and note and cid in comps:
            out.append({"page": "sprite_review", "component": cid, "answer": "Làm lại component này", "note": note,
                        "approval_id": None, "at": last.get("at"),
                        "text": f"{cid} (trang duyệt sprite, người dùng yêu cầu làm lại): {note}"})
    return out
