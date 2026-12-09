"""Localhost server for one form or one review page (design 01, 4.5).

It runs as its own process, so it outlives the command that opened it and the
chat turn. It listens on 127.0.0.1 only, on a free port. This process is the
only writer of the approval ledger: lines are written while it handles the
browser's POST /submit, and only for images it served itself during that
browser session (`shown`).

    GET  /                 the page (forms/form.html or forms/review.html)
    POST /session          {"token"} -> {"sid", "nonce"}. ALWAYS needs a one-time
                           token: the one in the URL the server opened in the
                           browser, or a link handed out by `open_detached`
                           (--no-browser) or by POST /reopen. A token opens one
                           session; a reload of the page keeps its session
                           (sessionStorage), it does not need a new token.
    POST /reopen           {"secret"} -> a fresh token: opens a new browser tab
                           with it (browser mode, nothing returned) or returns the
                           link (--no-browser). `secret` is known only to the
                           command that started this server (kept beside the kit
                           key, outside the kit: GUI_KIT_HOME/pages/<page_id>).
    GET  /spec?sid=        what to render
    GET  /img/<key>?sid=   an image of the page; serving it records sha256 + time
                           and keeps the bytes in approvals/shown/
    GET  /file/<key>?sid=  a file of the page (the PSD) as a download
    POST /open-file        {"sid", "key"}: opens that file in the app the system
                           gives its type (Photoshop for a PSD), on this machine
    POST /upload?sid=&q=&name=   (form) attach an image / ZIP / RAR; (review) q = item id: an
                           image for that item's note
    POST /submit           {"sid", "nonce", "answers" | "decisions"}
    POST /close            {"sid"}: the user closes the page without answering
    GET  /wait?timeout=    long poll: {"finished"}
    GET  /ping             {"page_id", "finished"}

POSTs need an Origin header equal to this server's origin; every request needs
a Host header naming it. When the keep time runs out the server just stops:
the question stays `waiting`, no ledger line, no default answer.
"""

from __future__ import annotations

import hmac
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

from ..runner import sign as S
from ..kit.errors import GuiError
from ..kit.io import json_bytes
from ..state import pending as question     # the ONE question record (Q2)
from . import approvals, normalize
from ._util import IMAGE_TYPES, inside, now_iso
from .forms import FORMS, MAX_UPLOAD, FormError, Uploads, load_form, paths_in, validate
from .review import FILE_TYPES, ReviewPage

HOST = "127.0.0.1"
SCRIPTS = Path(__file__).resolve().parents[2]


class FormPage:
    mode = "form"

    def __init__(self, kit: Path, name: str):
        self.kit = Path(kit)
        self.form = load_form(name, self.kit, _origin(self.kit, name))
        self.form_id = str(self.form.get("id") or name)
        self.normalizer = normalize.get(self.form_id)
        if self.normalizer is None:
            raise ValueError(f"form {self.form_id!r} has no normalizer yet")
        self.submission_id = "sub_" + secrets.token_hex(4)
        self.uploads = Uploads(self.kit, self.form_id, self.submission_id)
        self.title = str(self.form.get("title") or self.form_id)
        self.blocks = self.form.get("blocks") or {"command": self.form_id, "stage": "brief"}
        self.kind = self.form_id
        self.earlier: dict = {}             # answers of the form already sent in this run (sent again mid-run)
        self.earlier_keys: list[str] = []
        old = _earlier_brief(self.kit, self.form_id)
        if old and hasattr(self.normalizer, "prefill"):
            self.earlier, files = self.normalizer.prefill(old, self.form)
            for f in files:
                try:
                    self.earlier_keys.append(self.uploads.register_earlier(f["path"], f["fields"]))
                except (FormError, OSError, ValueError):
                    continue

    @property
    def images(self) -> dict[str, str]:
        return {k: f["path"] for k, f in self.uploads.files.items()}

    def public_spec(self) -> dict:
        prefill = {}
        first_files = next((q["id"] for q in self.form["questions"] if q["type"] == "files"), None)
        keys = self.earlier_keys + self.uploads.draft_keys
        if first_files and keys:
            prefill[first_files] = [self.uploads.public(k) for k in keys]
        form = {k: self.form.get(k) for k in ("id", "title", "intro", "questions", "fixed")}
        return {"mode": "form", "form": form, "prefill": prefill, "prefill_answers": self.earlier}


def _run(kit: Path, form: str) -> dict:
    """The active run this form belongs to ({} when there is none)."""
    from ..kit import paths
    from ..state import store

    try:
        state = store.load(paths.Kit(kit))
    except GuiError:
        return {}
    run = state["runs"].get(form) or {}
    return run if run.get("status") == "active" and state.get("current") == form else {}


def _earlier_brief(kit: Path, form: str) -> dict | None:
    """The brief this form already wrote DURING the active run, or None (a brief of another run is never offered)."""
    from ._util import read_json

    run = _run(kit, form)
    out = normalize.output_path(form) if normalize.get(form) else None
    brief = read_json(Path(kit) / out) if out and run else None
    return brief if isinstance(brief, dict) and brief.get("run_id") == run.get("run_id") else None


def _origin(kit: Path, form: str) -> dict | None:
    """origin of the active run this form belongs to (export --from-mockup), or None."""
    from ..kit import paths
    from ..state import store

    try:
        run = store.load(paths.Kit(kit))["runs"].get(form) or {}
    except GuiError:
        return None
    return run.get("origin") if run.get("status") == "active" else None


class Session:
    def __init__(self):
        self.sid = secrets.token_urlsafe(18)
        self.nonce = secrets.token_hex(16)
        self.shown: dict[str, dict] = {}       # sha256 -> {"path", "sha256", "served_at"}


class AskServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, kit: Path, page):
        super().__init__((HOST, 0), Handler)
        self.kit, self.page = Path(kit).resolve(), page
        self.kit_id = S.read_kit_id(self.kit)            # no kit.json -> cannot sign -> do not start
        self.page_id = ("rv_" if page.mode == "review" else "fm_") + secrets.token_hex(4)
        self.token = secrets.token_urlsafe(18)     # the one in the URL the browser is opened with
        self.tokens = {self.token}                 # one-time tokens not used yet (POST /session needs one)
        self.secret: str | None = None             # lets the command that started this server ask for a new link
        self.browser = False                       # this server opens browser tabs itself
        self.sessions: dict[str, Session] = {}
        self.lock = threading.RLock()
        self.done = threading.Event()        # an answer or a close arrived
        self.finished = threading.Event()    # everything is on disk
        self.status = "WAITING"              # SUBMITTED | CANCELLED
        self.result: dict | None = None

    @property
    def origin(self) -> str:
        return f"http://{HOST}:{self.server_address[1]}"

    @property
    def url(self) -> str:
        return self.origin + "/"

    def new_token(self) -> str:
        tok = secrets.token_urlsafe(18)
        with self.lock:
            self.tokens.add(tok)
        return tok

    def use_token(self, token) -> bool:
        with self.lock:
            if isinstance(token, str) and token in self.tokens:
                self.tokens.discard(token)
                return True
        return False

    def stop(self) -> None:
        self.finished.set()
        self.shutdown()
        self.server_close()


class Handler(BaseHTTPRequestHandler):
    server: AskServer

    def log_message(self, *args):
        pass

    # -- plumbing
    def reply(self, code: int, body: bytes, kind: str = "application/json; charset=utf-8") -> bool:
        try:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
            return True
        except OSError:
            return False

    def reply_json(self, code: int, data) -> bool:
        return self.reply(code, json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def host_ok(self) -> bool:
        port = self.server.server_address[1]
        if self.headers.get("Host") in (f"{HOST}:{port}", f"localhost:{port}"):
            return True
        self.reply_json(403, {"error": "Sai địa chỉ."})
        return False

    def session(self, sid) -> Session | None:
        s = self.server.sessions.get(sid) if isinstance(sid, str) else None
        if s is None:
            self.reply_json(403, {"error": "Phiên không hợp lệ. Tải lại trang."})
        return s

    # -- GET
    def do_GET(self):
        try:
            self._get()
        except Exception as exc:        # never an empty reply: the page shows the error and can ask again
            self.reply_json(500, {"error": f"Lỗi khi xử lý ({type(exc).__name__}). Tải lại trang."})

    def _get(self):
        if not self.host_ok():
            return
        url = urlparse(self.path)
        query = parse_qs(url.query)
        srv = self.server
        if url.path in ("/", "/index.html"):
            name = "review.html" if srv.page.mode == "review" else "form.html"
            self.reply(200, (FORMS / name).read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/ping":
            self.reply_json(200, {"page_id": srv.page_id, "finished": srv.done.is_set()})
        elif url.path == "/wait":
            try:
                timeout = min(30.0, max(0.0, float((query.get("timeout") or ["30"])[0])))
            except ValueError:
                timeout = 0.0
            self.reply_json(200, {"finished": srv.finished.wait(timeout)})
        elif url.path == "/spec":
            s = self.session((query.get("sid") or [None])[0])
            if s:
                self.reply_json(200, srv.page.public_spec() | {"page_id": srv.page_id})
        elif url.path.startswith("/img/"):
            s = self.session((query.get("sid") or [None])[0])
            if s:
                self.serve_image(s, url.path[len("/img/"):])
        elif url.path.startswith("/file/"):
            s = self.session((query.get("sid") or [None])[0])
            if s:
                self.serve_file(url.path[len("/file/"):])
        else:
            self.reply_json(404, {"error": "not found"})

    def serve_image(self, s: Session, key: str) -> None:
        srv = self.server
        f = inside(srv.kit, srv.page.images.get(key))
        if f is None or not f.is_file() or f.suffix.lower() not in IMAGE_TYPES:
            self.reply_json(404, {"error": "not found"})
            return
        data = f.read_bytes()
        kept = approvals.shown_copy(srv.kit, data, f.suffix)      # the exact bytes about to be sent
        if self.reply(200, data, IMAGE_TYPES[f.suffix.lower()]):
            with srv.lock:
                s.shown.setdefault(kept["sha256"], {**kept, "served_at": now_iso()})

    def page_file(self, key) -> Path | None:
        srv = self.server
        f = inside(srv.kit, (getattr(srv.page, "files", None) or {}).get(key)) if isinstance(key, str) else None
        return f if f is not None and f.is_file() and f.suffix.lower() in FILE_TYPES else None

    def serve_file(self, key: str) -> None:
        f = self.page_file(key)
        if f is None:
            self.reply_json(404, {"error": "not found"})
            return
        data = f.read_bytes()
        try:
            self.send_response(200)
            self.send_header("Content-Type", FILE_TYPES[f.suffix.lower()])
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", f'attachment; filename="{f.name}"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
            self.wfile.flush()
        except OSError:
            pass

    def open_file(self, body: dict) -> None:
        if self.session(body.get("sid")) is None:
            return
        f = self.page_file(body.get("key"))
        if f is None:
            self.reply_json(404, {"error": "Không có file này."})
            return
        try:
            if sys.platform == "win32":
                os.startfile(str(f))                                  # noqa: S606 - the page's own PSD
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(f)])
        except OSError as exc:
            self.reply_json(500, {"error": f"Không mở được file ({type(exc).__name__}). Mở bằng đường dẫn: {f}"})
            return
        self.reply_json(200, {"opened": str(f)})

    # -- POST
    def do_POST(self):
        srv = self.server
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_UPLOAD:
            self.close_connection = True
            self.reply_json(413, {"error": "File quá lớn (tối đa 300 MB)."})
            return
        data = self.rfile.read(length)      # read the body before any refusal, so the client gets the reply
        if not self.host_ok():
            return
        if self.headers.get("Origin") != srv.origin:
            self.reply_json(403, {"error": "Chỉ nhận thao tác từ trang đang mở."})
            return
        url = urlparse(self.path)
        query = parse_qs(url.query)
        try:
            if url.path == "/upload":
                self.upload(query, data)
                return
            try:
                body = json.loads(data.decode("utf-8")) if data else {}
            except ValueError:
                body = None
            if not isinstance(body, dict):
                self.reply_json(400, {"error": "Dữ liệu gửi lên không hợp lệ."})
            elif url.path == "/session":
                self.new_session(body)
            elif url.path == "/reopen":
                self.reopen(body)
            elif url.path == "/open-file":
                self.open_file(body)
            elif url.path == "/submit":
                with srv.lock:
                    self.submit(body)
            elif url.path == "/close":
                with srv.lock:
                    self.close(body)
            else:
                self.reply_json(404, {"error": "not found"})
        except FormError as exc:
            self.reply_json(400, {"error": str(exc), "fields": exc.fields})
        except (approvals.LedgerError, S.SignError) as exc:
            self.reply_json(500, {"error": f"Không ghi được sổ duyệt ({exc.code}). Chưa có gì được ghi nhận."})
        except Exception as exc:      # report it; the page stays open and the question stays waiting
            self.reply_json(500, {"error": f"Lỗi khi xử lý ({type(exc).__name__}). Chưa có gì được ghi nhận."})

    def new_session(self, body: dict) -> None:
        srv = self.server
        with srv.lock:
            if srv.done.is_set():
                self.reply_json(409, {"error": "Trang này đã kết thúc."})
                return
            if not srv.use_token(body.get("token")):     # review slices 1-6: no session without a token
                self.reply_json(403, {"code": "TOKEN_REQUIRED",
                                      "error": "Liên kết này thiếu mã hoặc mã đã dùng. Quay lại Codex để lấy link mới "
                                               "(chạy lại lệnh mở trang); trang đang chờ sẽ được dùng lại."})
                return
            s = Session()
            srv.sessions[s.sid] = s
        self.reply_json(200, {"sid": s.sid, "nonce": s.nonce})

    def reopen(self, body: dict) -> None:
        """A new one-time link for the page, for the command that started this server only."""
        srv = self.server
        given = body.get("secret")
        if not (srv.secret and isinstance(given, str) and hmac.compare_digest(given, srv.secret)):
            self.reply_json(403, {"error": "Không có quyền mở lại trang này."})
            return
        if srv.done.is_set():
            self.reply_json(409, {"error": "Trang này đã kết thúc."})
            return
        link = srv.url + "?t=" + srv.new_token()
        if srv.browser:
            try:
                webbrowser.open_new_tab(link)        # the token goes to the browser only, never to stdout
            except Exception:
                pass
            self.reply_json(200, {"opened": True})
        else:
            self.reply_json(200, {"link": link})

    def upload(self, query: dict, data: bytes) -> None:
        srv = self.server
        s = self.session((query.get("sid") or [None])[0])
        if not s:
            return
        if srv.done.is_set():
            self.reply_json(409, {"error": "Trang này không nhận tệp."})
            return
        qid = (query.get("q") or [""])[0]
        if srv.page.mode == "review":            # an image the user attaches to the note of one item
            with srv.lock:
                files = srv.page.add_upload(qid, (query.get("name") or ["file"])[0], data)
            self.reply_json(200, {"files": files})
            return
        q = next((q for q in srv.page.form["questions"] if q["id"] == qid and q["type"] == "files"), None)
        if q is None:
            self.reply_json(400, {"error": "Mục này không nhận tệp."})
            return
        with srv.lock:
            files = srv.page.uploads.add(q, (query.get("name") or ["file"])[0], data)
        self.reply_json(200, {"files": files})

    def submit(self, body: dict) -> None:
        srv = self.server
        if srv.done.is_set():
            self.reply_json(409, {"error": "Trang này đã được gửi."})
            return
        s = self.session(body.get("sid"))
        if not s:
            return
        if body.get("nonce") != s.nonce:
            self.reply_json(403, {"error": "Phiên không hợp lệ. Tải lại trang."})
            return
        page = srv.page
        channel = "review_page" if page.mode == "review" else "form"
        if page.mode == "review":
            entries, brief, out = page.entries(body.get("decisions"), s.shown), None, None
        else:
            answers = validate(page.form, body.get("answers"))
            ctx = SimpleNamespace(kit=srv.kit, answers=answers, uploads=page.uploads, shown=s.shown,
                                  submission_id=page.submission_id,
                                  run_id=_run(srv.kit, (page.blocks or {}).get("command") or page.form_id).get("run_id"))
            brief, entries = page.normalizer.build(ctx)
            out = normalize.output_path(page.form_id)
        lines = [{k: v for k, v in e.items() if k != "slot"} | {"channel": channel, "page_id": srv.page_id,
                                                                 "nonce": s.nonce} for e in entries]
        records = approvals.append(srv.kit, lines)
        answer = {"approval_ids": [r["id"] for r in records],
                  "values": {r["subject"]["id"]: r["answer"]["value"] for r in records}}
        files = None
        if brief is not None:
            for entry, record in zip(entries, records):
                page.normalizer.bind(brief, entry, record, srv.kit_id)
            files = {out: json_bytes(brief)}             # written with the answer, in one journalled write
            answer.update(out=out, submission_id=page.submission_id)
        question.close_page(srv.kit, srv.page_id, "answered", answer=answer,
                            evidence={"channel": channel, "page_id": srv.page_id}, files=files,
                            created=sorted(p for p in paths_in(brief) if p.startswith("inputs/"))
                            if brief is not None else None)
        if brief is not None:
            page.uploads.cleanup(paths_in(brief))        # attachments removed on the page are not kept
            page.uploads.clear_draft()
        elif page.mode == "review":
            page.uploads.cleanup({i["path"] for e in entries for i in e["answer"].get("images") or []})
        srv.status, srv.result = "SUBMITTED", answer
        self.reply_json(200, {"ok": True, "approval_ids": answer["approval_ids"]})
        srv.done.set()

    def close(self, body: dict) -> None:
        srv = self.server
        if srv.done.is_set():
            self.reply_json(409, {"error": "Trang này đã kết thúc."})
            return
        if not self.session(body.get("sid")):
            return
        question.close_page(srv.kit, srv.page_id, "cancelled",
                            evidence={"channel": "page", "action": "Người dùng bấm \"Đóng, chưa trả lời\" trên trang",
                                      "page_id": srv.page_id})
        if srv.page.mode == "review":
            srv.page.uploads.cleanup(set())      # note images of a page closed without an answer are not kept
        srv.status = "CANCELLED"
        self.reply_json(200, {"ok": True})
        srv.done.set()


# --------------------------------------------------------------------- run

INTERNAL_TEST_ENV = "GUI_ASK_INTERNAL_TEST"


def make_page(kit: Path, mode: str, arg: str):
    """mode "form": arg is the form name.
    mode "stage": arg is a review stage; the page is built HERE from the kit's
    state, plan and reports (design 4.5: nobody hands the page its images or
    its question).
    mode "review": arg is a spec file. Internal tests only (GUI_ASK_INTERNAL_TEST=1);
    the main CLI has no command for it."""
    if mode == "form":
        return FormPage(kit, arg)
    if mode == "stage":
        from ..export import reviews
        return ReviewPage(kit, reviews.build(Path(kit), arg))
    if mode == "review":
        if os.environ.get(INTERNAL_TEST_ENV) != "1":
            raise ValueError("a review page from a free spec file is for internal tests only; "
                             "use `review open --stage <stage>`")
        from ._util import read_json
        return ReviewPage(kit, read_json(Path(arg)))
    raise ValueError(f"unknown mode {mode!r}")


def start(kit: Path, page, *, page_id: str | None = None, token: str | None = None,
          secret: str | None = None, browser: bool = False) -> AskServer:
    """Start serving in a background thread of THIS process and write the waiting
    question record. Used by `serve` and by tests."""
    srv = AskServer(kit, page)
    if page_id:
        srv.page_id = page_id
    if token:
        srv.token, srv.tokens = token, {token}
    srv.secret, srv.browser = secret, browser
    try:
        question.open_form(srv.kit, form=_form_name(page), page_id=srv.page_id, url=srv.url, text=page.title,
                           blocks=page.blocks, pid=os.getpid())
    except BaseException:
        srv.server_close()
        raise
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _form_name(page) -> str:
    return "review" if page.mode == "review" else page.form_id


def serve(kit: Path, page, *, keep: float = 86400, browser: bool = True, page_id: str | None = None,
          token: str | None = None, secret: str | None = None) -> dict:
    """Serve until the user answers or closes, or `keep` seconds pass. Blocking."""
    srv = start(kit, page, page_id=page_id, token=token, secret=secret, browser=browser)
    if browser:
        try:
            webbrowser.open_new_tab(srv.url + "?t=" + srv.token)
        except Exception:
            pass
    deadline = time.monotonic() + keep
    try:
        while not srv.done.wait(min(2.0, max(0.0, deadline - time.monotonic()))):
            if time.monotonic() >= deadline:
                break
            rec = question.read(srv.kit)
            if not rec or rec.get("page_id") != srv.page_id or rec.get("status") != "waiting":
                # the page's own submit / close writes the record first, checks the write, then replies
                # (seconds on a large kit): wait for it under the lock it holds, or the process ends
                # under it and the page shows "cannot connect" (real run Shop 07/12)
                with srv.lock:
                    pass
                break                       # answered here, or cancelled / replaced from outside
    except KeyboardInterrupt:
        pass
    if srv.done.is_set():
        time.sleep(0.3)                     # let the page read its response
    status = srv.status if srv.done.is_set() else "TIMEOUT"
    if status != "SUBMITTED" and page.mode == "form":
        page.uploads.cleanup(set())                      # nothing was sent: this page's uploads go with it
    srv.stop()
    _forget_secret(srv.page_id)
    return {"status": status, "url": srv.url, "page_id": srv.page_id, "result": srv.result}


PING_TRIES, PING_TIMEOUT = 5, 3.0         # a waiting page gets up to 15 s to answer before it counts as stuck


def alive(rec: dict | None) -> bool:
    """The server of a question record still answers and is the same page."""
    if not rec or not isinstance(rec.get("url"), str):
        return False
    u = urlparse(rec["url"])
    if u.scheme != "http" or u.hostname != HOST:
        return False
    from ..state.tasklock import pid_alive

    # a page that is slow to answer (a busy machine: full test run 08/12) is not a dead page: taking it
    # for one opened a SECOND page and left the first one, still in the user's browser, unbound
    for _ in range(PING_TRIES):
        try:
            with urllib.request.urlopen(rec["url"].rstrip("/") + "/ping", timeout=PING_TIMEOUT) as r:
                return json.load(r).get("page_id") == rec.get("page_id")
        except ValueError:
            return False
        except OSError as exc:
            slow = isinstance(exc, TimeoutError) or isinstance(getattr(exc, "reason", None), TimeoutError)
            if not slow or not pid_alive(rec.get("pid")):
                return False                   # refused, or the server's process is gone: the page is dead
    return True                                # its process lives and holds the page: never open a second one


def open_detached(kit: Path, mode: str, arg: str, *, keep: int = 86400, browser: bool = True) -> tuple[int, dict]:
    """Start the server as a separate process and return once its URL is known.
    (exit code, one-line result). Never opens a second page while one waits."""
    kit = Path(kit).resolve()
    try:
        page = make_page(kit, mode, arg)        # fail here, in the caller, on a bad form / spec
        S.read_kit_id(kit)
    except GuiError:
        raise
    except (ValueError, OSError, S.SignError) as exc:
        return 1, {"status": "ERROR", "message": str(exc)}
    name = _form_name(page)
    old = question.pending(kit)
    if old:
        same = (old.get("channel") == "form" and old.get("form") == name
                and (old.get("blocks") or {}).get("stage") == (page.blocks or {}).get("stage"))
        if alive(old):
            if same:
                out = {"status": "OPEN", "url": old["url"], "question": old["id"], "reused": True}
                got = _reopen(old)                # a fresh one-time link: a new tab, or `link` with --no-browser
                if got.get("link"):
                    out["link"] = got["link"]
                elif not browser:
                    out["message"] = ("Trang đang chờ người dùng nhưng chưa cấp được link mới (máy đang bận). "
                                      "Gọi lại đúng lệnh này để lấy link; không mở trang khác.")
                return 3, out
            return 3, {"status": "WAITING_OTHER", "url": old.get("url"), "question": old["id"],
                       "message": "Một trang khác đang chờ người dùng; không mở trang mới."}
        if not same:
            return 3, {"status": "WAITING_OTHER", "question": old["id"],
                       "message": "Một câu hỏi khác đang chờ người dùng trả lời."}
    page_id = ("fm_" if mode == "form" else "rv_") + secrets.token_hex(4)
    token, secret = secrets.token_urlsafe(18), secrets.token_urlsafe(24)
    _keep_secret(page_id, secret, keep)
    cmd = [sys.executable, "-m", "gui.ask", "serve", mode, str(arg), "--kit", str(kit),
           "--keep", str(int(keep)), "--page-id", page_id] + ([] if browser else ["--no-browser"])
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SCRIPTS) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONUTF8"] = "1"
    env[TOKEN_ENV], env[SECRET_ENV] = token, secret          # never on the command line
    opts = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                cwd=str(SCRIPTS), env=env)
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(cmd, creationflags=flags | 0x01000000, **opts)   # CREATE_BREAKAWAY_FROM_JOB
        except OSError:
            subprocess.Popen(cmd, creationflags=flags, **opts)
    else:
        subprocess.Popen(cmd, start_new_session=True, **opts)
    for _ in range(600):                    # up to 60 s: the child imports the gates before it can answer
        rec = question.read(kit)
        if rec and rec.get("page_id") == page_id:
            out = {"status": "OPEN", "url": rec["url"], "question": rec["id"], "reused": False}
            if not browser:                 # nobody opens a tab: the one-time link goes to the user through the chat
                out["link"] = rec["url"] + "?t=" + token
            return 3, out
        time.sleep(0.1)
    _forget_secret(page_id)
    return 1, {"status": "ERROR", "message": "The form server did not start."}


# ---------------------------------------------------------- reopen secret
# The command that starts a server keeps a secret beside the kit keys (outside the kit). A later
# `ask open` / `review open` for the same waiting page uses it to get a fresh one-time link
# (POST /reopen); nothing else can, so POST /session always needs a token.

TOKEN_ENV, SECRET_ENV = "GUI_ASK_TOKEN", "GUI_ASK_SECRET"


def _secret_path(page_id: str) -> Path:
    import re

    if not re.fullmatch(r"[a-z]{2}_[0-9a-f]{1,32}", str(page_id)):
        raise ValueError(f"bad page id {page_id!r}")
    return S.home() / "pages" / f"{page_id}.json"


def _keep_secret(page_id: str, secret: str, keep: float) -> None:
    folder = S.home() / "pages"
    folder.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for old in folder.glob("*.json"):              # pages of servers that were killed
        try:
            if now - old.stat().st_mtime > max(float(keep), 86400.0) + 3600:
                old.unlink()
        except OSError:
            pass
    _secret_path(page_id).write_text(json.dumps({"page_id": page_id, "secret": secret}), encoding="utf-8")


def _forget_secret(page_id: str | None) -> None:
    try:
        _secret_path(str(page_id)).unlink()
    except (OSError, ValueError):
        pass


def read_secret(page_id: str) -> str | None:
    try:
        data = json.loads(_secret_path(page_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data.get("secret") if isinstance(data, dict) else None


def _reopen(rec: dict) -> dict:
    """Ask the running server of a waiting page for a fresh one-time link. {} when it cannot."""
    secret = read_secret(str(rec.get("page_id")))
    if not secret or not isinstance(rec.get("url"), str):
        return {}
    origin = rec["url"].rstrip("/")
    req = urllib.request.Request(origin + "/reopen", data=json.dumps({"secret": secret}).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Origin": origin}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:     # a busy machine answers late, not never
            out = json.load(r)
    except (OSError, ValueError):
        return {}
    return out if isinstance(out, dict) else {}


def wait(kit: Path, timeout: float = 30, progress=None) -> tuple[int, dict]:
    """Wait for the answer of the pending form. Writes nothing.
    SUBMITTED (0) | CANCELLED (3) | WAITING (3: still open) | TIMEOUT (3: the page
    is gone and nobody answered) | NO_QUESTION (1)."""
    kit = Path(kit).resolve()
    rec = question.read(kit)
    if not rec or rec.get("channel") != "form":
        return 1, {"status": "NO_QUESTION", "message": "No form or review page was opened for this kit."}
    start = time.monotonic()
    deadline = start + timeout
    while rec.get("status") == "waiting":
        left = deadline - time.monotonic()
        if progress is not None:
            progress(time.monotonic() - start, rec)
        if not alive(rec):
            rec = question.read(kit) or rec          # it may have answered and closed just now
            if rec.get("status") == "waiting":
                return 3, {"status": "TIMEOUT", "question": rec["id"],
                           "message": "Trang đã đóng vì hết thời gian giữ, chưa có câu trả lời. Mở lại trang; không tự chọn thay người dùng."}
            break
        if left <= 0:
            return 3, {"status": "WAITING", "url": rec["url"], "question": rec["id"],
                       "message": "Người dùng chưa trả lời. Gọi wait lại; không tự chọn thay người dùng."}
        try:
            with urllib.request.urlopen(rec["url"].rstrip("/") + f"/wait?timeout={min(30.0, left):.1f}",
                                        timeout=min(30.0, left) + 3) as r:
                json.load(r)
        except (OSError, ValueError):
            time.sleep(0.2)
        rec = question.read(kit) or rec
    if rec.get("status") == "answered":
        return 0, {"status": "SUBMITTED", "question": rec["id"], "answer": rec.get("answer")}
    return 3, {"status": str(rec.get("status", "")).upper(), "question": rec["id"], "evidence": rec.get("evidence")}


def cancel(kit: Path, evidence: str) -> tuple[int, dict]:
    """Cancel the pending form because the user said so; `evidence` is their words (QT-047)."""
    kit = Path(kit).resolve()
    if not isinstance(evidence, str) or not evidence.strip():
        return 1, {"status": "ERROR", "message": "cancel needs --evidence: the user's own words."}
    rec = question.pending(kit)
    if not rec or rec.get("channel") != "form":
        return 1, {"status": "NO_QUESTION"}
    question.close_page(kit, rec["page_id"], "cancelled", evidence={"channel": "chat", "quote": evidence.strip()})
    return 0, {"status": "CANCELLED", "question": rec["id"]}
