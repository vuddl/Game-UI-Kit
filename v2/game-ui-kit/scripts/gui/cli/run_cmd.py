"""<setup|wireframe|mockup|export> begin | done (export also: next, add-source, prepare, plan — export_cmd)."""

from __future__ import annotations

from ..kit.errors import EXIT_OK, EXIT_USAGE, GuiError
from ..state import machine

_MESSAGES = {"START": "Bắt đầu lệnh mới.", "RESUME": "Tiếp tục lệnh đang tạm dừng.",
             "CONTINUE": "Lệnh này đang chạy, làm tiếp."}


def register(groups, common, commands) -> None:
    for name in commands:
        g = groups.add_parser(name, help=f"lệnh ${name}")
        sub = g.add_subparsers(dest="command", required=True, parser_class=type(g))
        p = sub.add_parser("begin", help="bắt đầu / tiếp tục lệnh")
        common(p)
        if name == "export":
            p.add_argument("--from-mockup", action="store_true",
                           help="chuyển từ $mockup sang $export cho các màn đã chốt")
            p.add_argument("--screen", action="append", default=[], help="màn đã chốt (lặp lại được)")
        p.set_defaults(handler=begin, run_command=name)
        p = sub.add_parser("done", help="kết thúc lệnh")
        common(p)
        p.set_defaults(handler=done, run_command=name)
        if name == "export":
            from . import export_cmd
            export_cmd.extend(sub, common)


def begin(args):
    from . import open_kit

    if args.run_command != "export":
        raise GuiError("NOT_IMPLEMENTED", f"Bản thử nghiệm này chưa có luồng ${args.run_command}; chỉ $export chạy được.",
                       EXIT_USAGE, command=args.run_command,
                       fix="Báo người dùng; dùng $export2 với ảnh mockup đã có.")
    kit = open_kit(args)
    origin = None
    if getattr(args, "from_mockup", False):
        from ..export import intake
        origin = {"command": "mockup", "screens": intake.check_from_mockup(kit, args.screen)}
    out = machine.begin(kit, args.run_command, origin)
    if args.run_command == "export":
        from ..export import flow
        out["then"] = flow.cmd(kit, "export next")
    return {"ok": True, **out, "message": _MESSAGES[out["status"]]
            + (" Gọi `export next` và làm đúng action được trả." if args.run_command == "export" else "")}, EXIT_OK


def done(args):
    from . import open_kit

    kit = open_kit(args)
    delivered = None
    if args.run_command == "export":
        from ..export import package
        package.verify(kit)                      # the delivery on disk must still pass the delivery gates
        delivered = package.delivery_digest(kit)
    out = machine.done(kit, args.run_command, delivered)
    from ..state import reset as R

    out["backup_pruned"] = R.prune_backups(kit)
    return {"ok": True, **out, "message": "Đã kết thúc lệnh."}, EXIT_OK
