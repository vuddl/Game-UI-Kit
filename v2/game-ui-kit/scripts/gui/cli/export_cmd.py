"""export next | add-source | prepare | plan (design 4.1, 6.2). `begin` / `done` live in run_cmd.

These are the business commands of the first export stages. Each records the
result of its own stage; there is no command that sets a stage.
"""

from __future__ import annotations

from ..kit.errors import EXIT_OK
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
