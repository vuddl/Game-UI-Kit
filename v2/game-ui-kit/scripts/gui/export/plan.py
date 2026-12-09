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
              '| {"kind": "variant", "of": "<COMPONENT gốc>", "colors": [["#màu_gốc", "#màu_mới"], ...]} '
              '(cùng hình với gốc, chỉ khác màu: không gen ảnh, master là master gốc đổi màu) '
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
                  '"state": "<STATE>", "clip": "<MASK>" (tên một mục của `masks` cùng layout: chỉ phần trong box '
                  'của mask hiện ra; box vượt mép màn mà không có mask thì mép màn là mask), "z": <số> (tùy chọn), '
                  '"front": {"over": "<COMPONENT>", "polygon": [[x, y], ...]} (tùy chọn: nằm dưới `over` nhưng phần '
                  'trong polygon hiện ra trước nó, như sprite mask), "built_in": [{"box": [x, y, w, h], "note": '
                  '"<phần>"}] (tùy chọn, chỉ panel/frame/tab/background_ui: vùng bên trong được vẽ CHUNG một sprite, '
                  'ví dụ dải tiêu đề người dùng muốn gộp vào panel)}] — '
                  'box là hình ĐẦY ĐỦ của asset, không phải phần bị che',
    "shape_note": '(tùy chọn) một câu tiếng Anh tả HÌNH NGUYÊN của component bị component khác đè, đưa thẳng vào '
                  'prompt gen: ví dụ "a complete blue rounded rectangle frame; the area behind the title plaque is '
                  'solid blue; only the inner cream surface dips there"',
    "export_size": "[w, h] chia hết cho 4. Không giãn: bằng chỗ đặt lớn nhất (làm tròn lên bội 4). "
                   "Trục giãn: bản gọn nhất, giữ hai đầu/góc",
    "texts": '(cấp ngoài) [{"layout": "<LAYOUT>", "box": [x, y, w, h], "text": "<TEXT>", "color": "#RRGGBB", '
             '"size": <px>, "stroke": <px>, "stroke_color": "#RRGGBB", "font": "<file trong fonts/>", "align": "center"}] '
             '— chữ đứng riêng (tiêu đề, mô tả, số); chỉ layout/box/text là bắt buộc',
    "placeholders": '(cấp ngoài, tùy chọn) [{"layout": "<LAYOUT>", "box": [x, y, w, h], "kind": "ad", "note": "<mô tả>"}] '
                    '— vùng GIỮ CHỖ vẽ trên demo mà KHÔNG xuất (S5): ô giữ chỗ quảng cáo (MREC, banner...). Không '
                    'component, không sprite, không gen; chữ bên trong không khai `texts`. kind chỉ có "ad"',
    "masks": '(cấp ngoài, tùy chọn) [{"layout": "<LAYOUT>", "name": "<MASK>", "box": [x, y, w, h]}] — vùng nhìn '
             'thấy của một khung cuộn/viewport đo trên demo (chỗ thẻ cuối bị cắt). Placement có "clip": "<MASK>" giữ box '
             'ĐẦY ĐỦ của asset; ảnh ghép, PSD và việc so với demo chỉ lấy phần trong box của mask',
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
    "Lớp đè nhau (M9): mỗi component được dựng lại như MỘT VẬT TRỌN VẸN. Lớp dưới (popup, khung, thẻ) LIỀN MẠCH dưới "
    "lớp trên: đường bao ngoài trọn vẹn, vùng sau lớp trên được lấp bằng chính chất liệu của lớp dưới, không trong "
    "suốt, không khấc/lõm theo hình lớp trên; phần lộ ra quanh lớp trên mặc định thuộc lớp dưới (script đo trên demo). "
    "Lớp trên (tấm tiêu đề, nút, icon) là component riêng đặt đè lên. Hai component đè MỘT PHẦN lên nhau: ghi `z` cho "
    "component nằm trên; box lớp dưới là hình nguyên (không dừng ở mép lớp trên); thêm `shape_note` tả hình nguyên. "
    "Cổng báo LAYER_ORDER_MISSING / LAYER_NOT_WHOLE; ảnh gen bị khoét theo lớp trên bị chặn OCCLUDER_BAKED_IN.",
    "Hai component là CÙNG một hình ở hai cỡ khác nhau (núm thanh trượt và núm nút gạt): component có chỗ đặt lớn "
    "nhất giữ master (generate); component nhỏ hơn ghi master {\"kind\": \"derived\", \"of\": \"<id lớn hơn>\"} — một "
    "master, một sprite, mỗi component giữ một cỡ của nó; không liệt kê component derived trong sheet.",
    "Họ component (người dùng 08/12): component CÙNG cấu trúc, CÙNG cỡ, chỉ KHÁC MÀU (nút Claim vàng và nút mua xanh, "
    "thẻ cam và thẻ tím, tab vàng và tab tím) là một họ: component đẹp và rõ nhất trên demo giữ master (generate); "
    "mỗi component khác màu ghi master {\"kind\": \"variant\", \"of\": \"<gốc>\", \"colors\": [[\"#màu_gốc\", "
    "\"#màu_mới\"], ...]}: 1-6 cặp, mỗi mảng màu chính của gốc (mặt, dải sáng trên, dải dày dưới, viền màu) và màu tương "
    "ứng đo trên demo của biến thể; màu đen/trắng/xám không cần cặp. Không liệt kê variant trong sheet, không tính ảnh. "
    "Cùng màu và cùng hình là instance (một component, nhiều placement), không phải variant.",
    "Không thêm state pressed/disabled khi form không yêu cầu; state khóa/xám có trong demo thì giữ.",
    "Mọi phần UI nhìn thấy trên demo phải thuộc một component, một mục texts hoặc một vùng giữ chỗ "
    "(cổng đo phần bị bỏ sót).",
    "Ô giữ chỗ quảng cáo vẽ trên demo (ô phẳng ghi \"MREC AD\", \"BANNER\", \"300 x 250 dp\"...) KHÔNG phải component: "
    "khai nó ở `placeholders` (kind \"ad\", box cả ô), không lập component nền và không khai chữ bên trong. Vùng giữ "
    "chỗ không được đè component thật; `placeholder_hints` của action (nếu có) là chỗ máy đọc thấy chữ quảng cáo.",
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
            "reuse": reuse,
            # S5: regions drawn on the demo that are not exported; absent when the draft has none (the gate checks them)
            **({"placeholders": draft["placeholders"]} if draft.get("placeholders") not in (None, []) else {}),
            # the visible area of a scroll view: a placement's `clip` names one; absent when the draft has none
            **({"masks": draft["masks"]} if draft.get("masks") not in (None, []) else {})}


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
            "image_gen_total": plan.get("image_gen_total"), "per_layout": per_layout,
            "placeholders": len(placeholders(plan))}


def masks(plan: dict, layout: str) -> dict[str, list[float]]:
    """{mask name: [x, y, w, h]} declared for one layout: the visible area a placement's `clip` names.
    Read from a plan the gate has passed."""
    return {m["name"]: [float(v) for v in m["box"]] for m in plan.get("masks") or []
            if isinstance(m, dict) and m.get("layout") == layout and isinstance(m.get("name"), str)
            and isinstance(m.get("box"), list) and len(m["box"]) == 4}


def placeholders(plan: dict, layout: str | None = None) -> list[dict]:
    """S5: the regions the plan declares as drawn on the demo and NOT exported (an ad slot), of one
    layout or of all: [{"layout", "box", "kind", "note"}]. Read from a plan the gate has passed."""
    return [{"layout": ph["layout"], "box": [float(v) for v in ph["box"]], "kind": ph.get("kind"),
             "note": str(ph.get("note") or "")}
            for ph in plan.get("placeholders") or []
            if isinstance(ph, dict) and isinstance(ph.get("box"), list) and len(ph["box"]) == 4
            and (layout is None or ph.get("layout") == layout)]


KIND_LABEL = {"ad": "vùng giữ chỗ quảng cáo"}


def placeholder_hints(kit: paths.Kit, plan: dict | None = None) -> list[dict]:
    """S5, a hint for the model and the user: where OCR reads the caption of an ad slot on a target
    and the plan (when given) declares no placeholder there. Never decides anything."""
    from ..gates import _plan_coverage as PC
    from ..policy import policy as P

    patterns = P.load().runner("plan.placeholder_hint_patterns")
    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    out = []
    for name, row in sources["layouts"].items():
        declared = PC.placeholder_boxes(plan, name) if plan else []
        try:
            found = PC.ad_hints(kit.path(row["image"]["path"]), patterns, declared)
        except Exception:                                   # a hint must never stop the run (OCR missing, odd image)
            continue
        for h in found:
            inside = sorted(cid for cid, c in ((plan or {}).get("components") or {}).items()
                            if isinstance(c, dict) and c.get("role") not in ("backdrop", "background_scene")
                            for p in c.get("placements") or []
                            if isinstance(p, dict) and p.get("layout") == name and _same_plate(p.get("box"), h["box"]))
            out.append({"layout": name, "words": h["words"], "text_box": h["text_box"], "box": h["box"], "kind": "ad",
                        **({"components": inside} if inside else {}),
                        "hint": "Máy đọc thấy chữ của một ô giữ chỗ quảng cáo (" + ", ".join(f'"{w}"' for w in h["words"])
                                + f") trên màn {name}. Nếu đúng là ô giữ chỗ quảng cáo vẽ trên demo thì khai ở "
                                "`placeholders` (kind \"ad\", box cả ô"
                                + (f", gợi ý {h['box']}" if h["box"] else "") + "), không lập component và không khai "
                                "chữ bên trong" + (f"; bỏ khỏi plan: {', '.join(inside)}" if inside else "") + "."})
    return out


def _same_plate(box, plate) -> bool:
    """A component planned for the plate of the ad slot itself (not the popup the slot sits in)."""
    if not plate or not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
        return False
    return G._iou([float(v) for v in box], [float(v) for v in plate]) > 0.5


def rejected_by_user(kit: paths.Kit, run: dict, plan_sha: str, doc: dict | None = None) -> list[str] | None:
    """B5: the notes of the user when the newest answer about THIS plan (its sha; a screen: its own part
    of `doc`, reviews.layout_sha) on the plan review page asked for changes, else None. Read from the
    signed ledger, not from the state."""
    from ..ask import approvals as AP
    from . import reviews

    v = AP.verify_ledger(kit.root)
    if not v["ok"]:
        return None
    rid = str(run.get("run_id"))
    parts: dict[str, str] = {}
    for layout in (doc or {}).get("targets") or {}:
        try:
            parts[f"{rid}/{layout}"] = reviews.layout_sha(doc, layout)
        except (KeyError, TypeError, AttributeError):
            continue
    latest: dict[str, dict] = {}
    for rec in v["records"]:
        sub, binds = rec["subject"], rec.get("binds") or {}
        if rec["kind"] == "production_plan" and (sub["id"] == rid or sub["id"].startswith(rid + "/")) and (
                binds.get("plan_sha256") == plan_sha
                or (binds.get("layout_sha256") and binds.get("layout_sha256") == parts.get(sub["id"]))):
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
    rejected = rejected_by_user(kit, run, io.sha256_bytes(io.json_bytes(doc)), doc)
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
        in_force = (run.get("stages") or {}).get("plan", {}).get("status") == "passed" and kit.sha(paths.PLAN) is not None
        if not in_force:      # a plan in force stays in force: a rejected DRAFT changes no stage (real run 05/12:
            machine.set_stage(kit, "export", "plan", "blocked",   # blocking `plan` under passed later stages broke
                              reason="plan nháp bị cổng data.component_plan chặn",   # the stage order and the write
                              extra={"codes": r.codes, "problems": problems[:60]},   # was undone, hiding the problems)
                              step_text="plan nháp chưa đạt, đang sửa")
        raise GuiError("PLAN_BLOCKED", "Kế hoạch component chưa đạt: " + ", ".join(r.codes), EXIT_GATE,
                       codes=r.codes, problems=problems, gate=r.gate, policy_sha256=r.policy_sha256,
                       fix=f"Sửa {source} theo từng mục trong problems rồi nộp lại bằng `export plan --from {source}`.")

    changed = kit.sha(paths.PLAN) != io.sha256_bytes(io.json_bytes(doc))

    def mutate(tx: store.Tx) -> None:
        tx.write_json(paths.PLAN, doc)
        q = tx.question
        # A plan page still waiting shows the plan that was just replaced (real run 05/12: the page of
        # the box-fix plan was open when the user's note asked for another plan). An answer given there
        # is bound to the old plan and would count for nothing: the page is closed as superseded, no
        # answer is written, and `export next` opens the page of the plan in force.
        if changed and q and q.get("status") == "waiting" and q.get("channel") == "form" and q.get("form") == "review" \
                and (q.get("blocks") or {}).get("stage") == "plan_review":
            q.update(status="superseded", closed=io.now(),
                     evidence={"channel": "script", "reason": "kế hoạch đã được nộp lại; trang này hiện kế hoạch cũ"})
            tx.data["superseded_page"] = q.get("id")

    tx_done = store.update(kit, mutate, "export.plan", "export")
    sources = kit.read_json(paths.EXPORT_SOURCES)
    images = [row["image"]["path"] for row in sources["layouts"].values()]
    machine.set_stage(kit, "export", "plan", "passed", inputs=[paths.BRIEF_EXPORT, paths.EXPORT_SOURCES] + images,
                      outputs=[paths.PLAN], extra={"gate": r.summary()},
                      step_text="kế hoạch component đạt; chờ người dùng duyệt")
    out = {"plan": paths.PLAN, "sha256": kit.sha(paths.PLAN), "summary": summary(doc), "gate": r.summary()}
    if tx_done.data.get("superseded_page"):
        out["superseded_page"] = tx_done.data["superseded_page"]
    hints = placeholder_hints(kit, doc)
    if hints:                                               # S5: said once more before the user reads the plan page
        out["placeholder_hints"] = hints
    return out
