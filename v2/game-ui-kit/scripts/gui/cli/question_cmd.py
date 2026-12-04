"""question ask | answer | cancel | show — for Codex's Question tool (Q2).

Only for choices that do not block delivery (2-4 options). Approvals go
through the form / review page, which has no CLI to answer it.
"""

from __future__ import annotations

from ..kit.errors import EXIT_OK, EXIT_USER
from ..state import pending


def register(groups, common) -> None:
    g = groups.add_parser("question", help="câu hỏi 2–4 lựa chọn (Question tool)")
    sub = g.add_subparsers(dest="command", required=True, parser_class=type(g))
    p = sub.add_parser("ask", help="ghi câu hỏi chờ")
    common(p)
    p.add_argument("--id")
    p.add_argument("--text", required=True)
    p.add_argument("--options", nargs="+", required=True, metavar="GIÁ_TRỊ=NHÃN")
    p.add_argument("--stage", help="stage mà câu hỏi đang chặn")
    p.set_defaults(handler=ask)
    p = sub.add_parser("answer", help="ghi câu trả lời của người dùng")
    common(p)
    p.add_argument("--id", required=True)
    p.add_argument("--value", required=True)
    p.add_argument("--evidence", required=True, help="lời người dùng")
    p.set_defaults(handler=answer)
    p = sub.add_parser("cancel", help="hủy câu hỏi chờ (cần lời người dùng)")
    common(p)
    p.add_argument("--id")
    p.add_argument("--evidence", required=True, help="lời người dùng")
    p.set_defaults(handler=cancel)
    p = sub.add_parser("show", help="xem câu hỏi hiện có")
    common(p)
    p.set_defaults(handler=show)


def ask(args):
    from . import open_kit

    q = pending.ask(open_kit(args), "question", args.text, args.options, stage=args.stage, qid=args.id)
    return {"ok": True, "status": "WAITING", "question": q,
            "message": "Đã ghi câu hỏi; hỏi người dùng bằng Question rồi gọi `question answer`."}, EXIT_USER


def answer(args):
    from . import open_kit

    q = pending.answer(open_kit(args), args.id, args.value, args.evidence)
    return {"ok": True, "status": "ANSWERED" if not q.get("already") else "ALREADY_" + q["already"].upper(),
            "question": q, "message": "Đã ghi câu trả lời."}, EXIT_OK


def cancel(args):
    from . import open_kit

    q = pending.cancel(open_kit(args), args.evidence, args.id)
    return {"ok": True, "status": "CANCELLED" if not q.get("already") else "ALREADY_" + q["already"].upper(),
            "question": q, "message": "Đã hủy câu hỏi."}, EXIT_OK


def show(args):
    from . import open_kit

    q = pending.current(open_kit(args))
    waiting = bool(q and q.get("status") == "waiting")
    return {"ok": True, "status": "WAITING" if waiting else "NONE", "question": pending.public(q),
            "message": "Đang chờ người dùng trả lời." if waiting else "Không có câu hỏi chờ."}, \
        EXIT_USER if waiting else EXIT_OK
