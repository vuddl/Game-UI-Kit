"""Helpers for the ask / ledger tests: a v2 kit in tmp, a key home in tmp, and
an HTTP client that behaves like the browser page (session -> images -> submit)."""

from __future__ import annotations

import http.client
import json
import sys
from pathlib import Path
from urllib.parse import quote

SCRIPTS = Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def make_kit(root: Path, kit_id: str = "k_test0001") -> Path:
    kit = root / "kit"
    kit.mkdir(parents=True)
    (kit / "kit.json").write_text(json.dumps({"schema": "gui.kit/2", "kit_id": kit_id, "project": {},
                                              "created": "2026-12-04T00:00:00Z"}), encoding="utf-8")
    return kit


def png(path: Path, color=(200, 60, 60), size=(64, 48)) -> Path:
    from PIL import Image

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path)
    return path


def png_bytes(color=(10, 120, 200), size=(40, 30)) -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


class Browser:
    """What forms/form.html and forms/review.html do, over plain HTTP."""

    def __init__(self, srv, origin: str | None = "", host: str | None = None):
        self.srv = srv
        self.port = srv.server_address[1]
        self.origin = srv.origin if origin == "" else origin
        self.host = host
        self.sid = self.nonce = None

    def request(self, method: str, path: str, body: bytes | None = None, json_body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        headers = {}
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if method == "POST" and self.origin is not None:
            headers["Origin"] = self.origin
        if self.host:
            headers["Host"] = self.host
        conn.request(method, path, body=body, headers=headers)
        r = conn.getresponse()
        data = r.read()
        conn.close()
        ctype = r.getheader("Content-Type") or ""
        return r.status, (json.loads(data) if ctype.startswith("application/json") else data)

    def token(self) -> str:
        """A one-time token as the user's browser gets it: from the server object in this process, or,
        for a server in another process, a fresh link asked for with the secret of the command that
        started it (what `ask open` does for a page that is already waiting)."""
        if hasattr(self.srv, "new_token"):
            return self.srv.new_token()
        from gui.ask import server

        code, ping = self.request("GET", "/ping")
        assert code == 200, ping
        secret = server.read_secret(ping["page_id"])
        assert secret, "no reopen secret for this page"
        code, data = self.request("POST", "/reopen", json_body={"secret": secret})
        assert code == 200 and "link" in data, data
        return data["link"].split("?t=", 1)[1]

    def open(self, token: str | None = None):
        token = token or self.token()
        code, data = self.request("POST", "/session", json_body={"token": token})
        assert code == 200, data
        self.sid, self.nonce = data["sid"], data["nonce"]
        return self

    def spec(self) -> dict:
        code, data = self.request("GET", f"/spec?sid={quote(self.sid)}")
        assert code == 200, data
        return data

    def img(self, key: str):
        return self.request("GET", f"/img/{key}?sid={quote(self.sid)}")

    def upload(self, q: str, name: str, data: bytes):
        return self.request("POST", f"/upload?sid={quote(self.sid)}&q={quote(q)}&name={quote(name)}", body=data)

    def submit(self, **payload):
        return self.request("POST", "/submit", json_body={"sid": self.sid, "nonce": self.nonce, **payload})

    def view_all(self, spec: dict) -> None:
        for it in spec["items"]:
            for im in it["images"]:
                code, _ = self.img(im["key"])
                assert code == 200

    def decide_all(self, spec: dict, value: str = "approve", note: str = ""):
        return self.submit(decisions={it["id"]: {"value": value, "note": note} for it in spec["items"]})


def review_spec(items: list[dict], kind: str = "demo", **more) -> dict:
    return {"schema": "gui.review_page/2", "kind": kind, "title": "Duyệt demo",
            "blocks": {"command": "mockup", "stage": "demo_review"}, "items": items, **more}


def approve_demo(kit: Path, screen: str = "shop", rel: str = "demos/shop/a.png", layout: str | None = None,
                 value: str = "approve", note: str = "") -> dict:
    """Run a whole review page for one demo image; returns the submit response."""
    from gui.ask import server
    from gui.ask.review import ReviewPage

    subject = {"type": "screen", "id": screen}
    if layout:
        subject["layout"] = layout
    page = ReviewPage(kit, review_spec([{"subject": subject, "title": screen, "images": [{"role": "build", "path": rel}]}]))
    srv = server.start(kit, page)
    try:
        b = Browser(srv).open()
        spec = b.spec()
        b.view_all(spec)
        code, data = b.decide_all(spec, value, note)
        assert code == 200, data
        return data
    finally:
        srv.stop()


import pytest  # noqa: E402


@pytest.fixture
def keyhome(tmp_path, monkeypatch):
    """Key home in tmp: no test touches the real ~/.game-ui-kit."""
    h = tmp_path / "keyhome"
    monkeypatch.setenv("GUI_KIT_HOME", str(h))
    return h


@pytest.fixture
def vkit(tmp_path, keyhome):
    """An empty v2 kit (kit.json only)."""
    return make_kit(tmp_path)


def gate(name: str, kit: Path, params: dict | None = None, **spec):
    from gui import gates

    return gates.get(name)({"kind": "kit", "path": kit, **spec}, params or {})
