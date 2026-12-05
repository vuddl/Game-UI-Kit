"""ask open | wait | cancel, and review open --stage (design 4.1, 4.5).

`ask open <form>` and `review open --stage <stage>` start the localhost page
as a detached process. A review page is built by the script from the kit's
state, plan and reports: there is no option to pass images, a question or a
spec. Answers are written by the page's own process when the user presses
the button; no command here records an answer.
"""

from __future__ import annotations

from ..kit.errors import EXIT_OK, EXIT_ROLE, EXIT_USAGE, EXIT_USER, GuiError
from ..state import stages as S
from ..state import store

FORMS = {"export": "export",        # form name -> the command whose run it belongs to (more forms in later slices)
         "delegate": "export"}      # Q4: the user grants / withdraws a time-limited delegation for the run


def register(groups, common) -> None:
    g = groups.add_parser("ask", help="form nhiều trường: mở, chờ, hủy")
    sub = g.add_subparsers(dest="command", required=True, parser_class=type(g))
    p = sub.add_parser("open", help="mở form trên trình duyệt")
    common(p)
    p.add_argument("form", choices=sorted(FORMS))
    _page_opts(p)
    p.set_defaults(handler=open_form)
    p = sub.add_parser("wait", help="chờ người dùng gửi form / trang duyệt")
    common(p)
    p.add_argument("--timeout", type=float, default=None,
                   help="số giây chờ của MỘT lần gọi (mặc định theo policy, ngắn); còn chờ thì gọi lại; tiến độ in ra stderr")
    p.set_defaults(handler=wait)
    p = sub.add_parser("revoke-delegation", help="thu hồi ngay quyền tự quyết đang có (cần lời người dùng)")
    common(p)
    p.add_argument("--evidence", required=True, help="lời người dùng")
    p.set_defaults(handler=revoke_delegation)
    p = sub.add_parser("cancel", help="hủy form / trang duyệt đang chờ (cần lời người dùng)")
    common(p)
    p.add_argument("--evidence", required=True, help="lời người dùng")
    p.set_defaults(handler=cancel)

    g = groups.add_parser("review", help="trang duyệt có ảnh, dựng từ state")
    sub = g.add_subparsers(dest="command", required=True, parser_class=type(g))
    p = sub.add_parser("open", help="mở trang duyệt của một stage")
    common(p)
    p.add_argument("--stage", required=True, choices=[s for s in S.REVIEW_STAGES if s != "brief"])
    _page_opts(p)
    p.set_defaults(handler=open_review)


def _page_opts(p) -> None:
    p.add_argument("--keep", type=int, default=86400, help="số giây trang còn mở")
    p.add_argument("--no-browser", action="store_true", help="không tự mở trình duyệt (đưa link cho người dùng)")


def _active(kit, command: str) -> dict:
    state = store.load(kit)
    run = state["runs"].get(command)
    if state.get("current") != command or not run or run.get("status") != "active":
        raise GuiError("RUN_NOT_ACTIVE", f"Lệnh {command} chưa chạy; gọi `{command} begin` trước.", EXIT_ROLE,
                       command=command, current=state.get("current"))
    return run


def _opened(kit, code: int, out: dict, what: str) -> tuple[dict, int]:
    from ..export.flow import cmd

    status = out.get("status")
    if status == "OPEN":
        how = ("Đưa đúng `link` cho người dùng (link dùng một lần; bạn không tự mở nó)" if out.get("link") else
               "Trình duyệt của người dùng đã được mở tới trang; nếu không thấy, chạy lại lệnh này để mở tab mới")
        return {"ok": True, **out, "then": cmd(kit, "ask wait"),
                "message": f"Đã mở {what}. {how}, rồi gọi `ask wait`. Khi nó trả `wait_again` thì gọi lại ngay, "
                           "không kết thúc lượt. Không trả lời thay người dùng."}, EXIT_USER
    if status == "WAITING_OTHER":
        return {"ok": False, "code": "QUESTION_ALREADY_WAITING", **out,
                "message": "Đang có câu hỏi/trang khác chờ người dùng; đưa lại đúng câu đó, không mở trang mới."}, EXIT_USER
    return {"ok": False, "code": "PAGE_NOT_OPENED", **out,
            "message": "Không mở được trang: " + str(out.get("message"))}, EXIT_USAGE


def open_form(args):
    from . import open_kit
    from ..ask import server

    kit = open_kit(args)
    _active(kit, FORMS[args.form])
    code, out = server.open_detached(kit.root, "form", args.form, keep=args.keep, browser=not args.no_browser)
    return _opened(kit, code, out, f"form {args.form}")


def open_review(args):
    from . import open_kit
    from ..ask import server

    kit = open_kit(args)
    run = _active(kit, "export")
    if run.get("stage") != args.stage:
        raise GuiError("STAGE_NOT_CURRENT", f"Chưa tới bước duyệt {args.stage}; stage hiện tại là {run.get('stage')}.",
                       EXIT_ROLE, stage=run.get("stage"), fix="Gọi `export next` và làm theo action.")
    code, out = server.open_detached(kit.root, "stage", args.stage, keep=args.keep, browser=not args.no_browser)
    return _opened(kit, code, out, f"trang duyệt {args.stage}")


_WAIT = {"SUBMITTED": "Người dùng đã gửi. Gọi lệnh trong `then` để làm tiếp.",
         "CANCELLED": "Trang đã đóng mà chưa có câu trả lời. Hỏi người dùng muốn làm gì; không tự chọn thay.",
         "WAITING": "Người dùng chưa trả lời. Gọi `ask wait` lại; không tự chọn thay người dùng.",
         "TIMEOUT": "Trang đã đóng vì hết thời gian giữ, chưa có câu trả lời. Mở lại trang; không tự chọn thay.",
         "NO_QUESTION": "Kit này chưa mở form hay trang duyệt nào."}

# The ONE file `ask wait` writes, and nothing else reads: since when this chat has been calling `ask wait`
# on the pending page without a break. It is not kit state (no journal, no gate looks at it); losing it
# only restarts the count. The question record itself is never written here.
WAIT_FILE = ".gui/ask_wait.json"


def _wait_session(kit, rec: dict | None, now: float, idle_s: float) -> dict:
    """The run of back-to-back `ask wait` calls on this question. A new one starts when the question is
    another one, or when the calls stopped for longer than one wait (the turn ended and the user came back)."""
    import json

    key = {"question": (rec or {}).get("id"), "created": (rec or {}).get("created")}
    try:
        old = json.loads(kit.path(WAIT_FILE).read_text(encoding="utf-8"))
        same = (isinstance(old, dict) and all(old.get(k) == v for k, v in key.items())
                and 0 <= now - float(old["last"]) <= idle_s and float(old["started"]) <= now)
    except (OSError, ValueError, KeyError, TypeError):
        same = False
    return old if same else {**key, "started": now, "last": now, "calls": 0}


def _wait_save(kit, session: dict | None) -> None:
    import json

    path = kit.path(WAIT_FILE)
    try:
        if session is None:
            path.unlink()
        else:
            path.write_text(json.dumps(session), encoding="utf-8")
    except OSError:
        pass                                  # the count is a convenience; the wait itself never depends on it


def wait(args):
    from . import open_kit
    from ..ask import server

    import sys
    import time

    from ..export.flow import cmd
    from ..policy import policy as P
    from ..state import pending

    kit = open_kit(args)
    pol = P.load()
    default = float(pol.runner("ask.wait_default_s"))
    give_up = float(pol.runner("ask.wait_give_up_s"))
    timeout = args.timeout if args.timeout is not None else default
    every = float(pol.runner("ask.wait_progress_s"))
    last = [time.monotonic()]
    rec = pending.current(kit)
    began = time.time()
    session = _wait_session(kit, rec, began, default)

    def progress(elapsed: float, rec: dict) -> None:
        # docs note (5): a short line on stderr now and then, so the shell does not look stuck
        if time.monotonic() - last[0] >= every:
            last[0] = time.monotonic()
            print(f"[ask wait] {int(elapsed)}s: vẫn chờ người dùng ({rec.get('url')})", file=sys.stderr, flush=True)

    code, out = server.wait(kit.root, timeout, progress)
    status = out.get("status")
    answer = {"ok": code == 0, **out, "message": _WAIT.get(status, str(status))}
    exit_code = EXIT_OK if code == 0 else (EXIT_USAGE if status == "NO_QUESTION" else EXIT_USER)
    blocks = (rec or {}).get("blocks") or {}
    command = blocks.get("command") or "export"
    if status != "WAITING":
        _wait_save(kit, None)
        if status == "SUBMITTED":
            answer["then"] = cmd(kit, f"{command} next")
        return answer, exit_code

    now = time.time()
    session.update(last=now, calls=int(session["calls"]) + 1)
    waited = max(0.0, now - float(session["started"]))
    answer.update(waited_s=round(waited, 1), wait_calls=session["calls"], give_up_after_s=give_up)
    if waited < give_up:
        _wait_save(kit, session)
        answer.update(action="wait_again", then=cmd(kit, "ask wait"),
                      message="Người dùng chưa trả lời, trang vẫn đang chờ. Gọi lại NGAY lệnh trong `then` "
                              "(mỗi lần chờ một lúc rồi trả lời); KHÔNG kết thúc lượt, không hỏi lại người dùng, "
                              "không tự chọn thay người dùng. Hết thời gian chờ không phải là câu trả lời.")
        return answer, exit_code
    _wait_save(kit, None)                     # the next call (after the user wrote again) counts from zero
    review = (rec or {}).get("form") == "review"
    answer.update(action="tell_user_and_stop", when_user_returns=cmd(kit, f"{command} next"),
                  reopen=cmd(kit, f"review open --stage {blocks.get('stage')}" if review
                             else f"ask open {(rec or {}).get('form')}"),
                  message=f"Đã chờ khoảng {int(round(waited / 60)) or 1} phút mà người dùng chưa trả lời. Nói với "
                          "người dùng bằng tiếng Việt: trang vẫn đang mở ở link đã đưa và chưa có câu trả lời, "
                          "\"nhắn tôi khi đã duyệt xong\" (nếu họ mất tab thì chạy `reopen` để lấy link mới và đưa "
                          "cho họ), rồi KẾT THÚC lượt. Khi người dùng nhắn lại, gọi lệnh trong `when_user_returns`. "
                          "Không tự chọn thay người dùng; hết thời gian chờ không phải là câu trả lời.")
    return answer, exit_code


def revoke_delegation(args):
    from . import open_kit
    from ..state import delegation

    kit = open_kit(args)
    done = delegation.revoke(kit, None, args.evidence)
    return {"ok": True, "revoked": [d["id"] for d in done],
            "message": "Đã thu hồi quyền tự quyết theo lời người dùng; từ giờ mọi câu hỏi vận hành lại hỏi người dùng."}, EXIT_OK


def cancel(args):
    from . import open_kit
    from ..ask import server

    kit = open_kit(args)
    code, out = server.cancel(kit.root, args.evidence)
    if code == 0:
        return {"ok": True, **out, "message": "Đã hủy trang đang chờ theo lời người dùng."}, EXIT_OK
    return {"ok": False, "code": out.get("status"), **out,
            "message": "Không có form/trang duyệt nào đang chờ, hoặc thiếu lời người dùng."}, EXIT_USAGE
