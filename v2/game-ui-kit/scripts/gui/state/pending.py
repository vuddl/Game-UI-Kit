"""The ONE pending-question record: .gui/question.json (Q2, G4).

This is the only module that writes it, for both channels, and every write
goes through store.update (one lock, one journal):

channel "form"      a form or a review page (many fields, approvals). Opened and
                    closed by the form / review server process (`open_form`,
                    `close_page`); the CLI cannot answer it.
channel "question"  Codex's Question tool, 2-4 options, only for choices that
                    do not block delivery; answered through the CLI with the
                    user's words as evidence.
A new question while one is waiting is refused and the waiting one is
returned, so a second chat shows the same question instead of asking again.
A server that stops because its keep time ran out leaves the record `waiting`:
running out of time is not an answer and nothing is chosen for the user.
"""

from __future__ import annotations

from ..kit import io, paths
from ..kit.errors import EXIT_ROLE, EXIT_USER, GuiError
from . import stages as S
from . import store

CHANNELS = ("form", "question")
STATUSES = ("waiting", "answered", "cancelled", "superseded")
_PUBLIC = ("id", "channel", "form", "page_id", "url", "text", "options", "blocks", "status", "created", "answer")


def public(q: dict | None) -> dict | None:
    return {k: q.get(k) for k in _PUBLIC} if q else None


def _kit(kit) -> paths.Kit:
    """The form server passes a folder; the CLI passes an opened kit."""
    return kit if isinstance(kit, paths.Kit) else paths.Kit(kit)


def current(kit) -> dict | None:
    return store.load_question(_kit(kit))


def waiting(kit) -> dict | None:
    q = current(kit)
    return q if q and q.get("status") == "waiting" else None


read, pending = current, waiting          # names the form server uses


def _options(options) -> list[dict]:
    out = []
    for o in options or []:
        if isinstance(o, dict) and isinstance(o.get("value"), str):
            out.append({"value": o["value"], "label": str(o.get("label") or o["value"])})
        elif isinstance(o, str) and o.strip():
            value, _, label = o.partition("=")
            out.append({"value": value.strip(), "label": (label or value).strip()})
        else:
            raise GuiError("OPTIONS_INVALID", "Mỗi lựa chọn là 'giá_trị=nhãn' hoặc {value, label}.")
    if len({o["value"] for o in out}) != len(out):
        raise GuiError("OPTIONS_INVALID", "Giá trị các lựa chọn phải khác nhau.")
    return out


def ask(kit: paths.Kit, channel: str, text: str, options=None, command: str | None = None,
        stage: str | None = None, qid: str | None = None, form: str | None = None, page_id: str | None = None,
        url: str | None = None, pid: int | None = None) -> dict:
    if channel not in CHANNELS:
        raise GuiError("CHANNEL_INVALID", f"Kênh hỏi không hợp lệ: {channel}")
    if not str(text or "").strip():
        raise GuiError("QUESTION_EMPTY", "Câu hỏi không được để trống.")
    opts = _options(options)
    if channel == "question":
        if not 2 <= len(opts) <= 4:
            raise GuiError("OPTIONS_INVALID", "Câu hỏi qua Question cần 2–4 lựa chọn; nhiều trường hơn thì dùng form.")
        if stage in S.REVIEW_STAGES:
            raise GuiError("QUESTION_CHANNEL_FORBIDDEN",
                           "Lần duyệt chặn giao hàng phải đi qua form/trang duyệt, không hỏi bằng Question.",
                           EXIT_ROLE, stage=stage)

    def mutate(tx: store.Tx) -> dict:
        old = tx.question
        if old and old.get("status") == "waiting":
            raise GuiError("QUESTION_ALREADY_WAITING",
                           "Đang có một câu hỏi chờ người dùng trả lời; đưa lại đúng câu đó, không hỏi câu mới.",
                           EXIT_USER, question=public(old))
        cmd = command or tx.state.get("current")
        n = tx.state["counters"].get("question", 0) + 1
        tx.state["counters"]["question"] = n
        new_id = qid or f"q_{n:04d}"
        if old and old.get("id") == new_id:
            raise GuiError("QUESTION_ID_REUSED", f"Mã câu hỏi đã dùng: {new_id}")
        tx.question = {"schema": "gui.question/2", "id": new_id, "channel": channel, "form": form,
                       "page_id": page_id, "url": url, "text": str(text), "options": opts,
                       "blocks": {"command": cmd, "stage": stage}, "status": "waiting", "created": io.now(),
                       "answer": None, "evidence": None, "pid": pid}
        return public(tx.question)

    return store.update(kit, mutate, "question.ask", command).result


def _close(kit, op: str, qid: str | None, fn) -> dict:
    kit = _kit(kit)
    def mutate(tx: store.Tx) -> dict:
        q = tx.question
        if not q or (qid and q.get("id") != qid):
            raise GuiError("QUESTION_NOT_FOUND", "Không có câu hỏi với mã này.", EXIT_ROLE, id=qid,
                           current=public(q))
        if q.get("status") != "waiting":
            # already closed (e.g. answered from another chat): report it, change nothing
            tx.data["noop"] = True
            return {**public(q), "already": q.get("status")}
        fn(q, tx)
        q["closed"] = io.now()
        return public(q)

    q = current(kit)
    return store.update(kit, mutate, op, ((q or {}).get("blocks") or {}).get("command")).result


def _remember(tx: store.Tx, q: dict) -> None:
    """Every answer given through the Question tool is self-declared (the agent types the user's words):
    the run keeps it with its quote and time, and the final report prints them all (review 4, B4)."""
    run = tx.state["runs"].get((q.get("blocks") or {}).get("command") or "")
    if isinstance(run, dict):
        run.setdefault("answers", []).append({"question_id": q["id"], "text": q.get("text"),
                                              "stage": (q.get("blocks") or {}).get("stage"),
                                              "value": q["answer"]["value"], "label": q["answer"]["label"],
                                              "quote": q["evidence"], "at": io.now()})


def answer(kit: paths.Kit, qid: str, value: str, evidence: str) -> dict:
    """Answer a `question`-channel question with the user's own words as evidence."""
    if not str(evidence or "").strip():
        raise GuiError("EVIDENCE_MISSING", "Cần --evidence là lời người dùng đã trả lời.")

    def fn(q: dict, tx: store.Tx) -> None:
        if q.get("channel") != "question":
            raise GuiError("QUESTION_CHANNEL_FORBIDDEN",
                           "Câu hỏi này chờ người dùng gửi form/trang duyệt; CLI không trả lời thay được.",
                           EXIT_ROLE, channel=q.get("channel"), url=q.get("url"))
        opt = next((o for o in q.get("options") or [] if o["value"] == value), None)
        if opt is None:
            raise GuiError("ANSWER_NOT_AN_OPTION", "Câu trả lời không nằm trong các lựa chọn.",
                           options=[o["value"] for o in q.get("options") or []])
        q["status"] = "answered"
        q["answer"] = {"value": opt["value"], "label": opt["label"]}
        q["evidence"] = str(evidence)
        _remember(tx, q)

    return _close(kit, "question.answer", qid, fn)


def open_form(kit, *, form: str, page_id: str, url: str, text: str, blocks: dict, pid: int) -> dict:
    """FOR THE FORM / REVIEW SERVER: write the waiting record of its page.

    A waiting record of the same form whose server died is taken over: the
    question keeps its id and creation time. Any other waiting question refuses
    the page (QUESTION_ALREADY_WAITING)."""
    kit = _kit(kit)

    def mutate(tx: store.Tx) -> dict:
        old = tx.question
        reuse = None
        if old and old.get("status") == "waiting":
            if (old.get("channel") != "form" or old.get("form") != form
                    or (old.get("blocks") or {}).get("stage") != (blocks or {}).get("stage")):
                raise GuiError("QUESTION_ALREADY_WAITING",
                               "Đang có một câu hỏi khác chờ người dùng trả lời; không mở trang mới.",
                               EXIT_USER, question=public(old))
            reuse = old
        if reuse is None:
            n = tx.state["counters"].get("question", 0) + 1
            tx.state["counters"]["question"] = n
        tx.question = {"schema": "gui.question/2", "id": reuse["id"] if reuse else f"q_{n:04d}", "channel": "form",
                       "form": form, "page_id": page_id, "url": url, "text": str(text), "options": [],
                       "blocks": dict(blocks or {}), "status": "waiting",
                       "created": reuse["created"] if reuse else io.now(),
                       "answer": None, "evidence": None, "pid": pid}
        return dict(tx.question)

    return store.update(kit, mutate, "question.open_form", (blocks or {}).get("command")).result


def close_page(kit, page_id: str, status: str, *, answer=None, evidence=None,
               files: dict[str, bytes] | None = None, created: list[str] | None = None) -> dict | None:
    """FOR THE FORM / REVIEW SERVER: the user submitted (`answered`) or closed
    (`cancelled`) the page. Only when the record still belongs to `page_id` and
    waits; otherwise nothing changes and None is returned. `files` (kit path ->
    bytes, e.g. the brief of a form) are written in the same journalled write.
    `created` are kit files the page itself stored while it was open (the images
    attached to a form): they are entered in the journal of this write as created
    by it, so `reset` removes them with the run."""
    kit = _kit(kit)
    if status not in ("answered", "cancelled"):
        raise GuiError("QUESTION_STATUS_INVALID", f"Trạng thái không hợp lệ: {status}")
    q = current(kit)
    if not q or q.get("page_id") != page_id or q.get("status") != "waiting":
        return None

    def mutate(tx: store.Tx):
        q = tx.question
        if not q or q.get("page_id") != page_id or q.get("status") != "waiting":
            tx.data["noop"] = True
            return None
        for rel, data in (files or {}).items():
            tx.write_bytes(rel, data)
        for rel in dict.fromkeys(created or []):
            sha = kit.sha(rel)
            if sha is not None and not rel.startswith((".gui/", "approvals/")):
                tx.files.append({"path": rel, "before": None, "after": sha})
        q.update(status=status, answer=answer, evidence=evidence, closed=io.now())
        return dict(q)

    op = "question.answered_by_form" if status == "answered" else "question.closed_by_page"
    return store.update(kit, mutate, op, (q.get("blocks") or {}).get("command")).result


def withdraw(kit: paths.Kit, qid: str, reason: str) -> dict:
    """The SCRIPT takes back a question of its own (`question` channel) that no longer needs an
    answer: what it asked for is not needed any more. Never an approval, never a form or review
    page (those close only by the user). The reason is kept as the evidence, marked as the script's."""
    def fn(q: dict, tx: store.Tx) -> None:
        if q.get("channel") != "question":
            raise GuiError("QUESTION_CHANNEL_FORBIDDEN", "Script chỉ rút được câu hỏi kênh Question do chính nó đặt.",
                           EXIT_ROLE, channel=q.get("channel"))
        q["status"] = "cancelled"
        q["evidence"] = {"channel": "script", "reason": str(reason)}

    return _close(kit, "question.withdrawn", qid, fn)


def cancel(kit: paths.Kit, evidence: str, qid: str | None = None) -> dict:
    """Cancel the waiting question (either channel); needs the user's words (QT-047)."""
    if not str(evidence or "").strip():
        raise GuiError("EVIDENCE_MISSING", "Hủy câu hỏi cần --evidence là lời người dùng.")

    def fn(q: dict, tx: store.Tx) -> None:
        q["status"] = "cancelled"
        q["evidence"] = ({"channel": "chat", "quote": str(evidence).strip()} if q.get("channel") == "form"
                         else str(evidence))

    return _close(kit, "question.cancel", qid, fn)
