"""export next | add-source | prepare | plan | add-image | sprites | assemble | redo | regen | psd-build | psd-qa | package | report
(design 4.1, 6.2). `begin` / `done` live in run_cmd.

These are the business commands of the first export stages. Each records the
result of its own stage; there is no command that sets a stage.
"""

from __future__ import annotations

from ..kit.errors import EXIT_GATE, EXIT_OK
from ..kit import paths


def extend(sub, common) -> None:
    p = sub.add_parser("next", help="việc tiếp theo: trả đúng MỘT action")
    common(p)
    p.set_defaults(handler=next_)
    p = sub.add_parser("add-source", help="chép ảnh trong chat vào form export (chưa phải bản chốt)")
    common(p)
    p.add_argument("--file", required=True, action="append", help="đường dẫn ảnh (lặp lại được)")
    p.set_defaults(handler=add_source)
    p = sub.add_parser("prepare", help="đo ảnh nguồn, cấp layout cho từng màn")
    common(p)
    p.set_defaults(handler=prepare)
    p = sub.add_parser("plan", help="nộp kế hoạch component nháp")
    common(p)
    p.add_argument("--from", dest="source", default=paths.PLAN_DRAFT, help="file nháp trong drafts/")
    p.set_defaults(handler=plan)
    p = sub.add_parser("add-image", help="nộp ảnh vừa gen cho một yêu cầu ảnh đang mở")
    common(p)
    p.add_argument("--request", required=True, help="mã yêu cầu trong action generate")
    p.add_argument("--file", required=True, help="ảnh image_gen vừa tạo")
    p.add_argument("--names", help="tên component theo thứ tự đọc trên ảnh, cách nhau dấu phẩy (khi khác thứ tự yêu cầu)")
    p.set_defaults(handler=add_image)
    p = sub.add_parser("sprites", help="cắt, chuẩn hóa sprite, đề xuất 9-slice, chạy cổng sprite")
    common(p)
    p.set_defaults(handler=sprites)
    p = sub.add_parser("assemble", help="ghép lại từng màn từ sprite và đo so với demo")
    common(p)
    p.set_defaults(handler=assemble)
    p = sub.add_parser("redo", help="làm lại component người dùng từ chối trên trang duyệt sprite")
    common(p)
    p.add_argument("--component", required=True, action="append", help="id component (lặp lại được)")
    p.add_argument("--note", required=True, help="lời người dùng")
    p.set_defaults(handler=redo)
    p = sub.add_parser("regen", help="gen lại component đang chờ sửa plan khi chính ảnh gen sai hình (tốn một lượt, một ảnh)")
    common(p)
    p.add_argument("--component", required=True, action="append", help="id component (lặp lại được)")
    p.add_argument("--note", required=True, help="ảnh gen sai ở đâu so với demo")
    p.add_argument("--evidence", help="nguyên văn lời người dùng cho mở lại component K8 đã dừng vì lỗi skill đã sửa")
    p.set_defaults(handler=regen)
    p = sub.add_parser("psd-build", help="dựng PSD từng màn trong bản Photoshop đã chọn (form có PSD màn hình)")
    common(p)
    p.set_defaults(handler=psd_build)
    p = sub.add_parser("psd-qa", help="Photoshop render, thử sửa, đo PSD so với màn ghép đã duyệt")
    common(p)
    p.set_defaults(handler=psd_qa)
    p = sub.add_parser("package", help="dựng gói giao và chạy cổng delivery")
    common(p)
    p.add_argument("--force", action="store_true", help="thay bản giao cũ (chỉ khi người dùng yêu cầu)")
    p.set_defaults(handler=package)
    p = sub.add_parser("report", help="in báo cáo tiếng Việt của bản giao")
    common(p)
    p.set_defaults(handler=report)


def next_(args):
    from . import open_kit
    from ..export import flow

    return flow.next_action(open_kit(args))


def add_source(args):
    from . import open_kit
    from ..export import flow, intake

    kit = open_kit(args)
    added = [intake.add_source(kit, f) for f in args.file]
    return {"ok": True, "added": added, "draft_images": intake.drafts(kit), "then": flow.cmd(kit, "export next"),
            "message": f"Đã chép {len(added)} ảnh vào form export. Ảnh chỉ thành bản chốt khi người dùng gửi form."}, EXIT_OK


def prepare(args):
    from . import open_kit
    from ..export import flow, prepare as P

    kit = open_kit(args)
    doc = P.prepare(kit)
    rows = [{"layout": name, "screen": r["screen"], "size": r["size"], "fidelity_mode": r["fidelity_mode"],
             "differs_from_setup": r["differs_from_setup"]} for name, r in doc["layouts"].items()]
    return {"ok": True, "stage": "prepare", "sources": rows, "out": paths.EXPORT_SOURCES,
            "then": flow.cmd(kit, "export next"),
            "message": f"Đã chuẩn bị {len(rows)} ảnh nguồn; canvas lấy theo kích thước từng ảnh."}, EXIT_OK


def plan(args):
    from . import open_kit
    from ..export import flow, plan as PL

    kit = open_kit(args)
    out = PL.submit(kit, args.source)
    return {"ok": True, "stage": "plan", **out, "then": flow.cmd(kit, "export next"),
            "message": f"Kế hoạch đạt: {out['summary']['components']} component, "
                       f"{out['summary']['image_gen_total']} ảnh sẽ gen. Gọi `export next` để mở trang duyệt."}, EXIT_OK


def add_image(args):
    from . import open_kit
    from ..export import flow, masters

    kit = open_kit(args)
    names = [n.strip() for n in args.names.split(",") if n.strip()] if args.names else None
    out = masters.add_image(kit, args.request, args.file, names)
    ok = not out["codes"]
    message = (f"Đã nhận ảnh cho {args.request} và cắt được {len(out['components'])} master. " if ok else
               f"Đã nhận ảnh cho {args.request} nhưng không cắt được ({', '.join(out['codes'])}); lần thử này đã tính. ")
    return {"ok": ok, "stage": "masters", **out, "then": flow.cmd(kit, "export next"),
            "message": message + f"Ảnh đã dùng: {out['budget']['used']}/{out['budget']['used'] + out['budget']['left']}. "
                       "Gọi `export next`."}, EXIT_OK if ok else EXIT_GATE


def sprites(args):
    from . import open_kit
    from ..export import flow, sprites as SP

    from ..state import tasklock

    kit = open_kit(args)
    with tasklock.hold(kit, "export.sprites"):      # a second copy at the same time stops with TASK_BUSY
        out = SP.run(kit)
    return {"ok": True, "stage": "sprites", **out, "then": flow.cmd(kit, "export next"),
            "message": f"{len(out['passed'])} sprite đã qua mọi cổng sprite. Gọi `export next`."}, EXIT_OK


def assemble(args):
    from . import open_kit
    from ..export import assemble as A, flow

    kit = open_kit(args)
    out = A.run(kit)
    return {"ok": True, "stage": "assemble", **out, "then": flow.cmd(kit, "export next"),
            "message": f"Đã ghép {len(out['layouts'])} màn; {len(out['needs_review'])} component cần người dùng xem. "
                       "Gọi `export next`."}, EXIT_OK


def psd_build(args):
    from . import open_kit
    from ..export import flow
    from ..export import psd_stages as PSDS

    kit = open_kit(args)
    out = PSDS.build_all(kit)
    return {"ok": out["ok"], "stage": "psd_build", **out, "then": flow.cmd(kit, "export next"),
            "message": ("Đã dựng PSD. " if out["ok"] else "PSD chưa dựng được (xem `problems`). ") + "Gọi `export next`."},         EXIT_OK if out["ok"] else EXIT_GATE


def psd_qa(args):
    from . import open_kit
    from ..export import flow
    from ..export import psd_stages as PSDS

    kit = open_kit(args)
    out = PSDS.qa_all(kit)
    return {"ok": out["ok"], "stage": "psd_qa", **out, "then": flow.cmd(kit, "export next"),
            "message": ("QA PSD đạt. " if out["ok"] else "QA PSD chưa đạt (xem `problems`). ") + "Gọi `export next`."},         EXIT_OK if out["ok"] else EXIT_GATE


def redo(args):
    from . import open_kit
    from ..export import flow

    kit = open_kit(args)
    out = flow.redo(kit, args.component, args.note)
    return {"ok": True, "stage": "sprite_review", **out, "then": flow.cmd(kit, "export next"),
            "message": "Đã đưa " + ", ".join(out["components"]) + " về làm lại theo lời người dùng. Gọi `export next`."}, EXIT_OK


def regen(args):
    from . import open_kit
    from ..export import flow

    kit = open_kit(args)
    out = flow.regen(kit, args.component, args.note, getattr(args, "evidence", None))
    if "excused_by" in out:                 # reopened with the user's words: the excused attempts do not count
        kept, fresh = out.get("reassembled_from_master") or [], out.get("images_needed") or []
        text = "Người dùng cho mở lại " + ", ".join(out["components"]) + "; các lượt hỏng cũ được miễn. " + (
            ("Dùng lại ảnh hoặc master sẵn có, không gen ảnh mới: " + ", ".join(kept) + ". ") if kept else "") + (
            ("Gen lại (mỗi component một ảnh): " + ", ".join(fresh) + ". ") if fresh else "") + "Gọi `export next`."
    else:
        text = ("Đã đưa " + ", ".join(out["components"]) + " về gen lại (mỗi component tốn một lượt thử và một "
                "ảnh). Gọi `export next`.")
    return {"ok": True, "stage": "masters", **out, "then": flow.cmd(kit, "export next"), "message": text}, EXIT_OK


def package(args):
    from . import open_kit
    from ..export import flow, package as PK

    from ..state import tasklock

    kit = open_kit(args)
    with tasklock.hold(kit, "export.package"):
        out = PK.package(kit, args.force)
    message = f"Đã đóng gói {out['sprites']} sprite ({out['files']} file) vào {out['delivery']}; mọi cổng delivery đạt."
    if out["not_delivered"]:
        message += f" {len(out['not_delivered'])} màn KHÔNG được giao (xem not_delivered)."
    return {"ok": True, "stage": "package", **out, "then": flow.cmd(kit, "export next"),
            "message": message + " Gọi `export next`."}, EXIT_OK


def report(args):
    from . import open_kit
    from ..export import report as R

    kit = open_kit(args)
    return {"ok": True, "report": paths.REPORT_TEXT, "text": R.text(kit),
            "message": "Đọc nguyên văn `text` cho người dùng."}, EXIT_OK
