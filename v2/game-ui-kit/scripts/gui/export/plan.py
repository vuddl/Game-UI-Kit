"""E4 plan (design 3.5.7): the component plan.

The model writes a draft (drafts/plan.json) from the approved target images;
`export plan --from` checks it and imports it as components/plan.json. The
fields the script owns (schema, run_id, targets, max_placement, reuse) are
filled here, whatever the draft says. The draft passes only through the gate
data.component_plan.
"""

from __future__ import annotations

from ..gates import data_export as G
from ..kit import boundary, io, paths
from ..kit.errors import EXIT_GATE, GuiError
from ..runner.run_gate import run_gate
from ..state import machine, store

SCHEMA = "gui.plan/2"
CANDIDATE = "drafts/.plan.candidate.json"

# What the author action tells the model (short; the rules themselves are enforced by the gate).
FIELDS = {
    "components.<id>": "id chữ thường a-z0-9_, đặt theo chức năng, KHÔNG gắn tên màn hay số thứ tự, không hậu tố state",
    "role": " | ".join(G.ROLES),
    "layer": "base (dùng chung, ≥ 2 chỗ đặt hoặc ghi layer_reason) | screen (riêng một màn)",
    "family": "nhóm thư mục: buttons, panels, icons, bars, items, titles, backgrounds...",
    "parts": "thứ sprite này chứa, MỘT vai: " + " | ".join(G.PARTS) + " (frame+surface được đi cùng)",
    "master": '{"kind": "generate", "sheet": "<SHEET>"} (bình thường) | {"kind": "reuse", "from": "<KIT_FILE>", '
              '"sha256": "<SHA256>"} | {"kind": "crop_clean", "layout": "<LAYOUT>"} (khối chữ nhật đục, không gì đè lên) '
              '| {"kind": "derived", "of": "<COMPONENT>"} (suy ra từ component khác) '
              '| backdrop của popup: role "backdrop", parts ["background"], {"kind": "derived", "parent_layout": '
              '"<LAYOUT màn cha>"}, một placement phủ cả canvas [0, 0, rộng, cao], export_size bằng canvas',
    "stretchable": '{"axes": "" | "x" | "y" | "xy", "reason": "..."}; chỉ khung/nút dài/thanh/panel mới giãn',
    "nine_slice": '{"status": "proposed"} khi axes khác rỗng; bỏ trống khi không giãn',
    "construction": "shape (button, panel, frame, bar, tab, background_ui, backdrop) | smart_object_by_role "
                    "(icon, item, art, lettering, background_scene)",
    "states": '["normal"]; thêm state khác chỉ khi form yêu cầu hoặc demo có (placement ghi "state")',
    "text": 'none | live (chữ là live text, ghi "label" ở placement) | lettering (chữ trang trí là ảnh, role lettering)',
    "placements": '[{"layout": "<LAYOUT>", "box": [x, y, w, h], "label": "<TEXT>" (chữ live trên nút), '
                  '"label_style": {"color": "#RRGGBB", "size": <px>, "stroke": <px>, "stroke_color": "#RRGGBB", '
                  '"font": "<file trong fonts/>", "align": "center"} (tùy chọn), "label_box": [x, y, w, h] (tùy chọn), '
                  '"state": "<STATE>", "clip": "<MASK>" (box vượt vùng nhìn thấy), "z": <số> (tùy chọn)}] — '
                  'box là hình ĐẦY ĐỦ của asset, không phải phần bị che',
    "export_size": "[w, h] chia hết cho 4. Không giãn: bằng chỗ đặt lớn nhất (làm tròn lên bội 4). "
                   "Trục giãn: bản gọn nhất, giữ hai đầu/góc",
    "texts": '(cấp ngoài) [{"layout": "<LAYOUT>", "box": [x, y, w, h], "text": "<TEXT>", "color": "#RRGGBB", '
             '"size": <px>, "stroke": <px>, "stroke_color": "#RRGGBB", "font": "<file trong fonts/>", "align": "center"}] '
             '— chữ đứng riêng (tiêu đề, mô tả, số); chỉ layout/box/text là bắt buộc',
    "sheets": '{"<tên>": {"components": ["<id>"...], "image_gen": 1}} — mỗi sheet là một lần gen ảnh',
    "image_gen_total": "tổng image_gen của các sheet; đây là số ảnh người dùng sẽ duyệt (Q3)",
}
# B11: the smallest valid draft (one layout called <LAYOUT>, 400x600): the shape of every field.
EXAMPLE = {
    "components": {
        "btn_green": {"role": "button", "layer": "screen", "family": "buttons", "parts": ["frame", "surface"],
                      "master": {"kind": "generate", "sheet": "s1"},
                      "stretchable": {"axes": "x", "reason": "nút dùng ở nhiều độ rộng"},
                      "nine_slice": {"status": "proposed"}, "construction": "shape", "states": ["normal"],
                      "text": "live", "export_size": [140, 72],
                      "placements": [{"layout": "<LAYOUT>", "box": [60, 440, 280, 72], "label": "BUY",
                                      "label_style": {"color": "#FFFFFF"}}]},
        "icon_close": {"role": "icon", "layer": "screen", "family": "icons", "parts": ["icon"],
                       "master": {"kind": "generate", "sheet": "s1"}, "stretchable": {"axes": "", "reason": ""},
                       "construction": "smart_object_by_role", "states": ["normal"], "text": "none",
                       "export_size": [40, 40], "placements": [{"layout": "<LAYOUT>", "box": [330, 110, 40, 40]}]},
    },
    "texts": [{"layout": "<LAYOUT>", "box": [120, 60, 160, 30], "text": "SHOP"}],
    "sheets": {"s1": {"components": ["btn_green", "icon_close"], "image_gen": 1}},
    "image_gen_total": 1,
}
RULES = [
    "Tách theo vai: khung/nền nút, icon, item, badge, chữ, track, fill, thumb là các component riêng.",
    "Cùng một thứ ở nhiều màn (nút đóng, icon tiền...) là MỘT component layer base với nhiều placements.",
    "Chữ thường không nằm trong sprite: text là live, sprite vẽ không chữ.",
    "Item bị mask/viewport che một phần vẫn lập kế hoạch hình đầy đủ, kích thước bằng các item cùng loại.",
    "Vật bị component khác che một phần (đồ trang trí chồng nhau, vật sau bảng tên): khai box NGUYÊN VẬT (ước lượng "
    "phần bị che, box được chồng lên component khác) và ghi z cho vật bị che lẫn component che nó (z lớn nằm trên).",
    "Không thêm state pressed/disabled khi form không yêu cầu; state khóa/xám có trong demo thì giữ.",
    "Mọi phần UI nhìn thấy trên demo phải thuộc một component hoặc một mục texts (cổng đo phần bị bỏ sót).",
    "Không ghi schema, run_id, targets, max_placement, reuse: script tự điền.",
]


def _draft_path(kit: paths.Kit, source: str):
    target = kit.path(source)
    if not boundary.inside(target, kit.path("drafts")) or not target.is_file():
        raise GuiError("PLAN_DRAFT_MISSING", "File plan nháp phải nằm trong thư mục drafts/ của kit.", path=str(source),
                       write=paths.PLAN_DRAFT)
    return target


def normalize(kit: paths.Kit, run: dict, draft) -> dict:
    """The plan document from a draft: the model's components, sheets and texts plus the fields the script owns."""
    if not isinstance(draft, dict) or not isinstance(draft.get("components"), dict):
        raise GuiError("PLAN_DRAFT_INVALID", "Plan nháp phải là object có `components`.", EXIT_GATE,
                       codes=["PLAN_SCHEMA_INVALID"])
    if draft.get("schema") not in (None, SCHEMA):
        raise GuiError("PLAN_DRAFT_INVALID", f"Plan nháp sai schema: cần {SCHEMA}.", EXIT_GATE,
                       codes=["PLAN_SCHEMA_INVALID"])
    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    targets = {name: {"screen": row["screen"], "sha256": row["image"]["sha256"], "size": row["size"],
                      "image": row["image"]["path"], "fidelity_mode": row["fidelity_mode"],
                      "approval_id": row["approval_id"]} for name, row in sources["layouts"].items()}
    comps, reuse, own = {}, [], []
    for cid, raw in draft["components"].items():
        if not isinstance(raw, dict):
            raise GuiError("PLAN_DRAFT_INVALID", f"Component {cid} phải là object.", EXIT_GATE,
                           codes=["PLAN_SCHEMA_INVALID"])
        c = dict(raw)
        if c.get("construction") == "smart_object_fallback":
            own.append(f"{cid}.construction")       # only the runner falls back, after a recipe failed (K9)
        nine = c.get("nine_slice")
        if isinstance(nine, dict) and nine.get("status") not in (None, "proposed"):
            own.append(f"{cid}.nine_slice.status")  # approved/rejected come from the review page (S1)
        if G.axes_of(c) and nine is None:
            c["nine_slice"] = {"status": "proposed"}
        c["max_placement"] = G.max_placement(c)
        master = c.get("master") if isinstance(c.get("master"), dict) else {}
        if master.get("kind") == "reuse":
            reuse.append({"component": cid, "from": master.get("from"), "sha256": master.get("sha256")})
        comps[cid] = c
    if own:
        raise GuiError("PLAN_DRAFT_INVALID", "Plan nháp tự đặt trường chỉ script/trang duyệt được đặt: "
                       + ", ".join(own), EXIT_GATE, codes=["PLAN_FIELD_INVALID"], fields=own)
    sheets = draft.get("sheets") if isinstance(draft.get("sheets"), dict) else {}
    total = draft.get("image_gen_total")
    return {"schema": SCHEMA, "run_id": run["run_id"], "targets": targets, "components": comps,
            "texts": draft.get("texts") if isinstance(draft.get("texts"), list) else [],
            "sheets": sheets, "image_gen_total": total if isinstance(total, int) and not isinstance(total, bool) else -1,
            "reuse": reuse}


def summary(plan: dict) -> dict:
    comps = plan["components"]
    per_layout: dict[str, int] = {}
    for c in comps.values():
        for layout in {p.get("layout") for p in c.get("placements") or [] if isinstance(p, dict)}:
            per_layout[layout] = per_layout.get(layout, 0) + 1
    return {"components": len(comps),
            "base": sum(1 for c in comps.values() if c.get("layer") == "base"),
            "stretchable": sum(1 for c in comps.values() if G.axes_of(c)),
            "generate": sum(1 for c in comps.values() if (c.get("master") or {}).get("kind") == "generate"),
            "reuse": len(plan.get("reuse") or []), "sheets": len(plan.get("sheets") or {}),
            "image_gen_total": plan.get("image_gen_total"), "per_layout": per_layout}


def rejected_by_user(kit: paths.Kit, run: dict, plan_sha: str) -> list[str] | None:
    """B5: the notes of the user when the newest answer about THIS plan (its sha) on the plan review
    page asked for changes, else None. Read from the signed ledger, not from the state."""
    from ..ask import approvals as AP

    v = AP.verify_ledger(kit.root)
    if not v["ok"]:
        return None
    rid = str(run.get("run_id"))
    latest: dict[str, dict] = {}
    for rec in v["records"]:
        sub = rec["subject"]
        if rec["kind"] == "production_plan" and (rec.get("binds") or {}).get("plan_sha256") == plan_sha \
                and (sub["id"] == rid or sub["id"].startswith(rid + "/")):
            latest[sub["id"]] = rec
    notes = [f"{r['subject'].get('layout') or 'tổng quan'}: {r['answer'].get('note') or ''}"
             for r in latest.values() if r["answer"]["value"] != "approve"]
    return notes or None


def submit(kit: paths.Kit, source: str) -> dict:
    """Check a draft and import it. Blocked -> the stage records the codes and GuiError (exit 2)."""
    state = store.load(kit)
    run = machine._active_run(state, "export")
    machine.require_stage(run, "export", "plan")
    from ..runner import approval as A

    A.require_brief(kit, run)                   # A2: targets carry the brief's fidelity_mode and states
    draft = io.read_json(_draft_path(kit, source))
    doc = normalize(kit, run, draft)
    rejected = rejected_by_user(kit, run, io.sha256_bytes(io.json_bytes(doc)))
    if rejected is not None:                    # B5: the very plan the user asked to change
        raise GuiError("PLAN_REJECTED_BY_USER", "Kế hoạch này giống hệt bản người dùng đã yêu cầu sửa; sửa theo lời "
                       "người dùng trước khi nộp lại.", EXIT_GATE, codes=["PLAN_REJECTED_BY_USER"],
                       user_notes=rejected, fix=f"Sửa {source} theo `user_notes` rồi nộp lại bằng `export plan --from {source}`.")
    candidate = kit.writable(CANDIDATE)
    io.write_json(candidate, doc)
    try:
        r = run_gate("data.component_plan", {"kind": "kit", "path": kit.root, "plan": candidate})
    finally:
        candidate.unlink(missing_ok=True)
    if not r.ok:
        problems = r.details.get("problems") or []
        machine.set_stage(kit, "export", "plan", "blocked", reason="plan nháp bị cổng data.component_plan chặn",
                          extra={"codes": r.codes, "problems": problems[:60]},
                          step_text="plan nháp chưa đạt, đang sửa")
        raise GuiError("PLAN_BLOCKED", "Kế hoạch component chưa đạt: " + ", ".join(r.codes), EXIT_GATE,
                       codes=r.codes, problems=problems, gate=r.gate, policy_sha256=r.policy_sha256,
                       fix=f"Sửa {source} theo từng mục trong problems rồi nộp lại bằng `export plan --from {source}`.")

    def mutate(tx: store.Tx) -> None:
        tx.write_json(paths.PLAN, doc)

    store.update(kit, mutate, "export.plan", "export")
    sources = kit.read_json(paths.EXPORT_SOURCES)
    images = [row["image"]["path"] for row in sources["layouts"].values()]
    machine.set_stage(kit, "export", "plan", "passed", inputs=[paths.BRIEF_EXPORT, paths.EXPORT_SOURCES] + images,
                      outputs=[paths.PLAN], extra={"gate": r.summary()},
                      step_text="kế hoạch component đạt; chờ người dùng duyệt")
    return {"plan": paths.PLAN, "sha256": kit.sha(paths.PLAN), "summary": summary(doc), "gate": r.summary()}
