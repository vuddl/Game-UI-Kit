"""reset: undo the current run by the journal (G14). Nothing outside the kit is deleted (Q1)."""

from __future__ import annotations

from ..kit.errors import EXIT_OK
from ..state import reset as R


def register(groups, common) -> None:
    p = groups.add_parser("reset", help="hoàn tác lệnh đang chạy theo nhật ký")
    common(p)
    p.add_argument("--command", dest="run_command", choices=("setup", "wireframe", "mockup", "export"))
    p.add_argument("--dry-run", action="store_true", help="chỉ liệt kê, không đổi gì")
    p.set_defaults(handler=reset)


def reset(args):
    from . import open_kit

    out = R.reset(open_kit(args), args.run_command, args.dry_run)
    n = len(out["removed"]) + len(out["restored"])
    message = (f"Sẽ hoàn tác {n} file." if args.dry_run else f"Đã hoàn tác {n} file của lệnh ${out['command']}.")
    if out["kept"]:
        message += f" Giữ nguyên {len(out['kept'])} file đã đổi sau đó hoặc được bảo vệ."
    if out["external_stale"]:
        message += (f" {len(out['external_stale'])} bản ngoài kit (folder/Figma) KHÔNG bị xóa, "
                    "chỉ đánh dấu đã cũ.")
    return {"ok": True, **out, "message": message}, EXIT_OK
