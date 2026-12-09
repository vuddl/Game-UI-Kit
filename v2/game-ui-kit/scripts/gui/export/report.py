"""E15 report (design 3.3): the Vietnamese report of an export, generated from
export/delivery_report.json and the ledger. Nothing in it is typed by the model.

It says what was delivered, what was NOT delivered and why (Đ6), which answers of
the user the delivery stands on, with their time (the last check against an
approval the user never gave, design 4.5), and the limits.
"""

from __future__ import annotations

from ..kit import paths
from ..state import machine

_KIND = {"export_source": "ảnh nguồn (demo đã duyệt)", "export_brief": "form export (định dạng, chế độ từng màn)",
         "demo": "demo", "production_plan": "kế hoạch sản xuất",
         "nineslice": "9-slice", "sprite_review": "sprite và bản ghép", "psd_review": "PSD",
         "photoshop_script_consent": "đồng ý script Photoshop", "delegation": "quyền tự quyết có thời hạn"}
_PLACEHOLDER = {"ad": "vùng giữ chỗ quảng cáo"}
_FORMAT = {"sprites_png": "Chỉ sprite PNG", "ui_kit": "Bộ UI kit (sprite + ảnh ghép từng màn)"}


def text(kit: paths.Kit) -> str:
    from ..ask import approvals as AP

    rep = kit.read_json(paths.DELIVERY_REPORT, "gui.delivery_report/2")
    res = rep["resources"]
    base = [k for k, r in res.items() if r.get("layer") == "base"]
    nine = [k for k, r in res.items() if r.get("nine_slice")]
    demos = [f for f in rep["files"] if f.get("kind") == "demo"]
    lines = [f"# Báo cáo export {rep['run_id']}", "",
             "Định dạng: " + ", ".join(_FORMAT.get(f, f) for f in rep["formats"]) + ".", "",
             "## Đã giao", "",
             f"- Thư mục: `{paths.DELIVERY_DIR}/UI` ({len(rep['files'])} file).",
             f"- {len(res)} sprite PNG: {len(base)} dùng chung (UI/Base), {len(res) - len(base)} riêng từng màn; "
             f"{len(nine)} sprite 9-slice (border ghi trong UI/manifest.json).",
             "- Màn: " + (", ".join(rep.get("layouts") or []) or "không có") + "."]
    if demos:
        lines.append(f"- {len(demos)} ảnh ghép lại từ chính các sprite đã giao (UI/<màn>/demo).")
    else:
        lines.append("- Không kèm ảnh ghép (chọn \"Bộ UI kit\" nếu cần).")
    lines += ["", "## Chưa giao", ""]
    if rep["not_delivered"]:
        for d in rep["not_delivered"]:
            lines.append(f"- Màn {d['screen']} ({d['layout']}): {d['reason']}")
            for c in d.get("components") or []:
                tries = "; ".join(f"lần {a['n']} ({a['method']}): {', '.join(a['codes']) or 'đạt'}" for a in c.get("attempts") or [])
                lines.append(f"  - {c['component']}: {tries or c.get('status')}")
        lines.append("- Không có bản chưa đạt nào được giao kèm.")
    else:
        lines.append("- Không có: mọi màn trong form đều được giao.")
    lines += ["", "## Bạn đã duyệt", ""]
    eff = AP.effective(kit.root)
    by_id = {r["id"]: r for r in eff["records"].values()}
    for aid in rep["approvals_used"]:
        r = by_id.get(aid)
        if r:
            lines.append(f"- {aid}: {_KIND.get(r['kind'], r['kind'])} — {r['subject']['id']} — {r['at']}")
        else:
            lines.append(f"- {aid}: không còn trong sổ duyệt")
    lines.append("- Nếu có dòng nào bạn không bấm duyệt, hãy báo lại: bản giao dựa trên các lần duyệt này.")
    if rep.get("reviewed_by_user"):
        lines += ["", "## Component bạn đã xem riêng (máy đo thấy lệch nhẹ so với demo)", ""]
        lines += [f"- {layout}: {', '.join(names)}" for layout, names in rep["reviewed_by_user"].items()]
    if rep.get("nine_slice_declined"):
        lines += ["", "## Component bạn chọn không dùng 9-slice (giao nguyên cỡ)", ""]
        lines += [f"- {d['element']}: \"{d['note']}\" ({d['at']})" if d.get("note") else f"- {d['element']} ({d['at']})"
                  for d in rep["nine_slice_declined"]]
    auto = rep.get("auto_approved") or {}
    if auto.get("plan") or auto.get("nine_slice"):
        lines += ["", "## Máy tự duyệt (không có gì để bạn quyết)", ""]
        if auto.get("plan"):
            lines.append(f"- Kế hoạch sửa giữa chừng: {len(auto['plan'].get('changed') or {})} component chỉ đổi box / cỡ / "
                         "co giãn, không gen thêm ảnh; giữ lần duyệt kế hoạch của bạn.")
        if auto.get("nine_slice"):
            lines.append(f"- 9-slice ({len(auto['nine_slice'])}): {', '.join(auto['nine_slice'])}. Co giãn đúng như kế hoạch "
                         "bạn duyệt; máy dựng lại ở mọi cỡ dùng và khớp ảnh gốc.")
    if rep.get("placeholders"):
        lines += ["", "## Vùng giữ chỗ trên demo KHÔNG xuất (theo kế hoạch bạn đã duyệt)", ""]
        lines += [f"- Màn {p.get('screen')} ({p['layout']}): {_PLACEHOLDER.get(p.get('kind'), p.get('kind'))}, box "
                  f"{[int(round(v)) for v in p['box']]}" + (f" — {p['note']}" if p.get("note") else "")
                  + ". Không có sprite; trên ảnh ghép chỗ này để trống." for p in rep["placeholders"]]
    ig = rep.get("image_gen") or {}
    lines += ["", "## Ảnh đã gen", "",
              f"- Đã dùng {ig.get('used', 0)} ảnh; bạn duyệt {ig.get('approved_max', 0)} ảnh ở kế hoạch"
              + (f" cộng {ig['retry_reserve']} ảnh dự phòng" if ig.get("retry_reserve") else "")
              + (f", cho thêm {ig['extra_granted']} ảnh" if ig.get("extra_granted") else "") + "."]
    for g in ig.get("grants") or []:
        if g.get("delegation"):
            lines.append(f"- Thêm {g.get('extra')} ảnh theo ủy quyền {g['delegation']} ({g.get('at')}).")
    delegations = rep.get("delegations") or []
    if delegations:
        lines += ["", "## Quyền tự quyết bạn đã cấp", ""]
        for d in delegations:
            lines.append(f"- {d['id']} ({d['approval_id']}, cấp lúc {d['granted_at']}, hết hạn {d['expires_at']}): "
                         f"\"{d['quote']}\"")
            for u in d.get("uses") or []:
                lines.append(f"  - Đã dùng lúc {u.get('at')}: {u.get('detail')}.")
            if not d.get("uses"):
                lines.append("  - Chưa dùng lần nào.")
    answers = rep.get("user_answers") or []
    if answers:
        lines += ["", "## Câu trả lời ghi qua chat (agent ghi lại lời bạn, không có chữ ký)", ""]
        for a in answers:
            lines.append(f"- {a.get('at')}: \"{a.get('text')}\" → {a.get('label')} — lời bạn: \"{a.get('quote')}\"")
        lines.append("- Nếu có câu nào bạn không nói, hãy báo lại.")
    if rep.get("limits"):
        lines += ["", "## Giới hạn", ""] + [f"- {x}" for x in rep["limits"]]
    lines += ["", "## Cổng kiểm tra lúc đóng gói", ""]
    lines += [f"- {g['gate']}" + (f" ({g['scope']})" if g.get("scope") else "") + ": "
              + ("đạt" if g["ok"] else "chặn: " + ", ".join(g["codes"])) for g in rep["gates"]]
    return "\n".join(lines) + "\n"


def write(kit: paths.Kit) -> str:
    from ..state import store

    body = text(kit).encode("utf-8")

    def mutate(tx: store.Tx) -> None:
        tx.write_bytes(paths.REPORT_TEXT, body)

    store.update(kit, mutate, "export.report", "export")
    machine.set_stage(kit, "export", "report", "passed", inputs=[paths.DELIVERY_REPORT], outputs=[paths.REPORT_TEXT],
                      step_text="đã có báo cáo; chờ `export done`")
    return paths.REPORT_TEXT
