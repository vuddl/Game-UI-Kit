"""Review pages of $export, built by the SCRIPT from the kit (design 4.5, Đ1).

`build(kit, stage)` returns the page spec (gui.review_page/2) the review
server shows. Nobody hands it images or a question: what the user sees comes
from the state, the plan and the files on disk. `decision(kit, run, stage)`
reads the answer back from the signed ledger.

Slice 4 has one page, plan_review: per screen, the list of components with a
crop of the approved target for each one, and the number of images that will
be generated (Q3). The approval binds to the sha256 of components/plan.json.
"""

from __future__ import annotations

from pathlib import Path

from ..gates import data_export as G
from ..kit import io, paths
from ..state import stages as S
from ..state import store

STAGES = ("plan_review",)
WORK = "export/work/plan_review"
_COLORS = [(230, 60, 60), (40, 140, 230), (40, 170, 90), (230, 150, 30), (150, 80, 220), (20, 170, 170)]
_MASTER = {"generate": "gen mới", "reuse": "dùng lại", "crop_clean": "cắt từ demo", "derived": "suy ra"}


def _context(kit_root: Path, stage: str) -> tuple[paths.Kit, dict, dict, str]:
    if stage not in STAGES:
        raise ValueError(f"trang duyệt của stage {stage!r} chưa có trong bản này")
    kit = paths.Kit(kit_root)
    state = store.load(kit)
    run = state["runs"].get("export")
    if state.get("current") != "export" or not run or run.get("status") != "active":
        raise ValueError("lệnh export chưa chạy")
    st = (run.get("stages") or {}).get("plan") or {}
    plan_sha = kit.sha(paths.PLAN)
    recorded = next((o.get("sha256") for o in st.get("outputs") or [] if o.get("path") == paths.PLAN), None)
    if st.get("status") != "passed" or plan_sha is None or plan_sha != recorded or S.find_stale(kit.root, "export", run):
        raise ValueError("kế hoạch component chưa đạt hoặc đã đổi; gọi `export next`")
    return kit, run, kit.read_json(paths.PLAN, "gui.plan/2"), plan_sha


def subjects(run: dict, plan: dict, plan_sha: str) -> list[dict]:
    """What the user must approve, and what data.approval_signed then requires."""
    total = plan["image_gen_total"]
    out = [{"kind": "production_plan", "subject": run["run_id"], "type": "plan",
            "binds": {"plan_sha256": plan_sha, "image_gen_max": total}}]
    for layout in plan["targets"]:
        out.append({"kind": "production_plan", "subject": f"{run['run_id']}/{layout}", "type": "plan_layout",
                    "layout": layout, "binds": {"plan_sha256": plan_sha}})
    return out


def _save(path: Path, image) -> None:
    import io as _io

    buf = _io.BytesIO()
    image.save(buf, "PNG")
    data = buf.getvalue()
    if not path.is_file() or path.read_bytes() != data:
        io.write_bytes(path, data)


def _line(cid: str, c: dict, layout: str) -> str:
    boxes = [p for p in c["placements"] if p.get("layout") == layout]
    axes = G.axes_of(c)
    size = "×".join(str(v) for v in c.get("export_size") or [])
    labels = ", ".join(sorted({str(p["label"]) for p in boxes if p.get("label")}))
    return (f"{cid:<28} {c['role']:<16} {'chung' if c['layer'] == 'base' else 'riêng':<6} "
            f"{('giãn ' + axes) if axes else 'cố định':<9} {size:<10} {_MASTER.get((c.get('master') or {}).get('kind'), '?'):<12} "
            f"×{len(boxes)}" + (f"  chữ: {labels}" if labels else "")
            + (f"  state: {', '.join(c['states'])}" if c.get("states") != ["normal"] else ""))


def build(kit_root: Path, stage: str) -> dict:
    from PIL import Image, ImageDraw

    kit, run, plan, plan_sha = _context(Path(kit_root), stage)
    comps = plan["components"]
    work = f"{WORK}/{plan_sha[:12]}"
    subs = subjects(run, plan, plan_sha)
    total = plan["image_gen_total"]
    base = sorted(cid for cid, c in comps.items() if c["layer"] == "base")
    sheets = [f"  {name}: {', '.join(s['components'])}  →  {s['image_gen']} ảnh" for name, s in plan["sheets"].items()]
    reuse = [f"  {r['component']}  ←  {r['from']}" for r in plan.get("reuse") or []]
    overview = "\n".join(
        [f"Số ảnh sẽ gen: {total}", f"Số component: {len(comps)} (dùng chung: {len(base)})", ""]
        + ["Các sheet gen:"] + (sheets or ["  (không gen ảnh nào)"])
        + (["", "Dùng lại, không gen:"] + reuse if reuse else [])
        + ["", "Component dùng chung: " + (", ".join(base) or "không có")])
    items = [{"subject": {"type": subs[0]["type"], "id": subs[0]["subject"]},
              "title": "Tổng quan kế hoạch", "binds": subs[0]["binds"],
              "question": f"Đồng ý gen tối đa {total} ảnh theo kế hoạch này?",
              "text": overview, "reject_label": "Yêu cầu sửa kế hoạch"}]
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
            _save(kit.writable(rel), demo.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1))))
            crops.append({"role": "build", "path": rel, "label": f"{cid} ({c['role']})"})
            rows.append(_line(cid, c, layout))
        rel = f"{work}/{layout}/_overview.png"
        _save(kit.writable(rel), marked)
        demo.close()
        texts = [f"  \"{t.get('text')}\"" for t in plan.get("texts") or [] if isinstance(t, dict) and t.get("layout") == layout]
        items.append({"subject": {"type": sub["type"], "id": sub["subject"], "layout": layout, "screen": target["screen"]},
                      "title": f"Màn {target['screen']} ({layout})", "binds": sub["binds"],
                      "question": f"Danh sách component của màn {target['screen']} đã đúng và đủ chưa?",
                      "text": "\n".join([header] + rows + (["", "Chữ tách riêng (live text):"] + texts if texts else [])),
                      "images": images + [{"role": "build", "path": rel, "label": "Vùng từng component"}] + crops,
                      "reject_label": "Yêu cầu sửa kế hoạch"})
    return {"schema": "gui.review_page/2", "kind": "production_plan", "title": "Duyệt kế hoạch sản xuất sprite",
            "intro": "Đây là danh sách sprite sẽ làm cho từng màn, cắt từ demo bạn đã duyệt, và số ảnh sẽ gen. "
                     "Chưa có ảnh nào được gen. Duyệt để bắt đầu sản xuất, hoặc ghi rõ cần sửa gì.",
            "blocks": {"command": "export", "stage": "plan_review"}, "run_id": run["run_id"], "items": items}


def decision(kit: paths.Kit, run: dict, stage: str = "plan_review") -> dict:
    """{"status": "none" | "approved" | "rejected", "require", "notes", "plan_sha256", "image_gen_max"}
    from the ledger, for the plan as it is on disk NOW (an answer about another plan sha counts as none)."""
    from ..ask import approvals as AP

    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    plan_sha = kit.sha(paths.PLAN)
    subs = subjects(run, plan, plan_sha)
    eff = AP.effective(kit.root)
    out = {"status": "none", "plan_sha256": plan_sha, "image_gen_max": plan["image_gen_total"], "notes": [],
           "require": [{"kind": s["kind"], "subject": s["subject"], "binds": s["binds"]} for s in subs],
           "ledger_ok": eff["ok"], "ledger_codes": eff["codes"]}
    found = []
    for s in subs:
        rec = eff["records"].get((s["kind"], s["type"], s["subject"]))
        if rec is None or (rec.get("binds") or {}).get("plan_sha256") != plan_sha:
            continue
        found.append(rec)
        if rec["answer"]["value"] != "approve":
            out["notes"].append({"subject": s["subject"], "layout": s.get("layout"), "note": rec["answer"].get("note"),
                                 "approval_id": rec["id"], "at": rec["at"]})
    if out["notes"]:
        out["status"] = "rejected"
    elif len(found) == len(subs):
        out["status"] = "approved"
    return out
