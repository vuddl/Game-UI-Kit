"""Review page and the server itself (slice 3): localhost only, session and
Origin checks, one pending-question record, and "no answer" never becomes an
answer (timeout, closed page, wait running out)."""

from __future__ import annotations

import http.client
import json
import socket
import subprocess
import sys
import time

import pytest

from _ask_helpers import SCRIPTS, Browser, gate, keyhome, make_kit, png, review_spec, vkit  # noqa: F401
from gui.ask import approvals as AP
from gui.ask import server
from gui.state import pending as question          # the ONE question record (Q2)
from gui.ask._util import sha256_file
from gui.ask.review import ReviewPage


def pair_spec(kit):
    png(kit / "demos/shop/a.png", (200, 60, 60))
    png(kit / "mockups/render/shop__v1.png", (198, 62, 60))
    png(kit / "components/nineslice/panel/min.png", (5, 5, 5))
    png(kit / "components/nineslice/panel/max.png", (6, 6, 6))
    return review_spec(kind="psd_review", run_id="exp_1", items=[
        {"subject": {"type": "component", "id": "shop__v1/btn_buy"}, "title": "Nút BUY",
         "question": "Bản dựng nút BUY đạt chưa?", "verdict": "SSIM 0.91, ΔE 6.2: cần bạn xem",
         "images": [{"role": "demo", "path": "demos/shop/a.png"}, {"role": "build", "path": "mockups/render/shop__v1.png"}],
         "binds": {"psd_sha256": "ab" * 32}},
        {"subject": {"type": "element", "id": "panels/panel"}, "reject_label": "Không dùng 9-slice",
         "images": [{"role": "min", "path": "components/nineslice/panel/min.png"},
                    {"role": "max", "path": "components/nineslice/panel/max.png"}]}])


@pytest.fixture
def review(vkit):
    srv = server.start(vkit, ReviewPage(vkit, pair_spec(vkit)))
    yield srv
    srv.stop()


def nothing_recorded(kit):
    assert not AP.ledger_path(kit).exists()
    assert question.read(kit)["status"] == "waiting"


# ------------------------------------------------------------- review page

def test_review_page_records_each_item(review, vkit):
    b = Browser(review).open()
    code, html = b.request("GET", "/")
    assert code == 200 and "Gửi quyết định".encode("utf-8") in html
    spec = b.spec()
    assert [it["title"] for it in spec["items"]] == ["Nút BUY", "panels/panel"]
    assert spec["items"][0]["verdict"].startswith("SSIM 0.91")
    assert [i["role"] for i in spec["items"][0]["images"]] == ["demo", "build"]
    assert (spec["items"][0]["reject_label"], spec["items"][1]["reject_label"]) == ("Yêu cầu sửa", "Không dùng 9-slice")
    assert "path" not in json.dumps(spec)                       # the page gets keys, not kit paths
    b.view_all(spec)
    code, data = b.submit(decisions={"item_0": {"value": "approve", "note": "ổn"},
                                     "item_1": {"value": "reject", "note": "góc bị méo khi kéo dài"}})
    assert code == 200, data
    v = AP.verify_ledger(vkit)
    assert v["ok"], v
    r0, r1 = v["records"]
    assert r0["kind"] == "psd_review" and r0["subject"] == {"type": "component", "id": "shop__v1/btn_buy", "run_id": "exp_1"}
    assert [a["path"] for a in r0["approved"]] == ["mockups/render/shop__v1.png"]      # the demo is only compared
    assert len(r0["shown"]) == 2 and r0["binds"] == {"psd_sha256": "ab" * 32}
    assert r0["answer"] == {"question": "Bản dựng nút BUY đạt chưa?", "value": "approve", "label": "Duyệt", "note": "ổn"}
    assert r1["answer"]["value"] == "reject" and r1["answer"]["label"] == "Không dùng 9-slice"
    assert r0["page_id"] == r1["page_id"] == review.page_id and r0["nonce"] == b.nonce
    q = question.read(vkit)
    assert q["status"] == "answered" and q["form"] == "review" and q["page_id"] == review.page_id
    assert q["answer"]["values"] == {"shop__v1/btn_buy": "approve", "panels/panel": "reject"}
    ok = gate("data.approval_signed", vkit, {"require": [
        {"kind": "psd_review", "subject": "shop__v1/btn_buy", "binds": {"psd_sha256": "ab" * 32},
         "sha256": sha256_file(vkit / "mockups/render/shop__v1.png")}]})
    assert ok.ok, ok
    bad = gate("data.approval_signed", vkit, {"require": [
        {"kind": "psd_review", "subject": "shop__v1/btn_buy", "binds": {"psd_sha256": "cd" * 32}},
        {"kind": "psd_review", "subject": "panels/panel"},
        {"kind": "nineslice", "subject": "panels/panel"}]})
    assert set(bad.codes) == {"APPROVAL_BINDS_MISMATCH", "APPROVAL_REJECTED", "APPROVAL_NOT_FOUND"}


def test_every_item_needs_a_decision_and_a_reject_needs_a_note(review, vkit):
    b = Browser(review).open()
    spec = b.spec()
    b.view_all(spec)
    code, data = b.submit(decisions={"item_0": {"value": "approve"}})
    assert code == 400 and set(data["fields"]) == {"item_1"}
    code, data = b.submit(decisions={"item_0": {"value": "approve"}, "item_1": {"value": "reject", "note": "  "}})
    assert code == 400 and set(data["fields"]) == {"item_1"}
    code, data = b.submit(decisions={"item_0": {"value": "yes"}, "item_1": {"value": "approve"}})
    assert code == 400 and set(data["fields"]) == {"item_0"}
    assert b.submit(decisions=None)[0] == 400
    nothing_recorded(vkit)


def test_images_not_served_in_this_session_block_the_answer(review, vkit):
    b = Browser(review).open()
    spec = b.spec()
    code, data = b.decide_all(spec)                                    # straight to submit, nothing viewed
    assert code == 400 and set(data["fields"]) == {"item_0", "item_1"}
    assert b.img(spec["items"][0]["images"][1]["key"])[0] == 200       # only the build, not the demo beside it
    assert b.decide_all(spec)[0] == 400
    other = Browser(review).open()
    other.view_all(spec)                                               # another tab saw them
    assert b.decide_all(spec)[0] == 400
    nothing_recorded(vkit)
    b.view_all(spec)
    png(vkit / "mockups/render/shop__v1.png", (0, 0, 0))               # swapped after the user saw it
    code, data = b.decide_all(spec)
    assert code == 400 and set(data["fields"]) == {"item_0"}
    nothing_recorded(vkit)


def test_review_spec_is_checked(vkit, tmp_path):
    png(vkit / "a.png")
    png(tmp_path / "outside.png")
    item = {"subject": {"type": "screen", "id": "s"}, "images": [{"path": "a.png"}]}
    ReviewPage(vkit, review_spec([item]))
    for bad in (review_spec([]), review_spec([item], kind="export_source"), review_spec([item, item]),
                {**review_spec([item]), "schema": "x"},
                review_spec([{**item, "images": [{"path": "../outside.png"}]}]),
                review_spec([{**item, "images": [{"path": str(tmp_path / "outside.png")}]}]),
                review_spec([{**item, "images": [{"path": "kit.json"}]}]),
                review_spec([{"subject": {"type": "screen"}}])):
        with pytest.raises(ValueError):
            ReviewPage(vkit, bad)


# ------------------------------------------------------------------ server

def test_listens_on_loopback_only(review):
    assert review.server_address[0] == "127.0.0.1"
    lan = None
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))                 # no packet is sent; just picks the outgoing address
            lan = s.getsockname()[0]
    except OSError:
        pass
    if not lan or lan.startswith("127."):
        pytest.skip("no non-loopback address on this machine")
    with pytest.raises(OSError):
        socket.create_connection((lan, review.server_address[1]), timeout=1.5).close()


def test_origin_host_session_and_nonce(review, vkit):
    port = review.server_address[1]
    assert Browser(review, origin=None).request("POST", "/session", json_body={})[0] == 403
    assert Browser(review, origin="http://evil.example").request("POST", "/session", json_body={})[0] == 403
    assert Browser(review, origin=f"http://localhost:{port}").request("POST", "/session", json_body={})[0] == 403
    assert Browser(review, host=f"evil.example:{port}").request("GET", "/ping")[0] == 403
    assert Browser(review, host=f"evil.example:{port}").request("POST", "/session", json_body={})[0] == 403
    b = Browser(review)
    assert b.request("GET", "/spec?sid=nope")[0] == 403
    assert b.request("GET", "/img/i0_0?sid=nope")[0] == 403
    assert b.request("GET", "/img/i0_0")[0] == 403
    b.open()
    assert b.img("i9_9")[0] == 404 and b.img("../kit.json")[0] == 404
    spec = b.spec()
    b.view_all(spec)
    good = b.nonce
    b.nonce = "0" * 32
    assert b.decide_all(spec)[0] == 403
    b.nonce = good
    saved, b.origin = b.origin, None
    assert b.decide_all(spec)[0] == 403                                # a POST without Origin is not the page
    b.origin = saved
    nothing_recorded(vkit)
    assert b.decide_all(spec)[0] == 200
    assert b.decide_all(spec)[0] == 409                                # answered once
    assert AP.verify_ledger(vkit)["count"] == 2


def test_token_opens_one_session_only(review):
    assert Browser(review).request("POST", "/session", json_body={"token": "guess"})[0] == 403
    assert Browser(review).request("POST", "/session", json_body={"token": review.token})[0] == 200
    assert Browser(review).request("POST", "/session", json_body={"token": review.token})[0] == 403
    assert question.read(review.kit)["url"] == f"http://127.0.0.1:{review.server_address[1]}/"   # no token in the record


def test_session_always_needs_a_token(vkit):
    """Review slices 1-6 (NHỎ): POST /session without a token used to open a session. Now every
    session needs a one-time token; only the command that started the server can get a new one."""
    srv = server.start(vkit, ReviewPage(vkit, pair_spec(vkit)), token="first", secret="s3cret")
    try:
        b = Browser(srv)
        for body in ({}, {"token": None}, {"token": ""}, {"token": 5}, {"token": "guess"}):
            code, data = b.request("POST", "/session", json_body=body)
            assert code == 403 and data["code"] == "TOKEN_REQUIRED", body
        assert b.request("POST", "/reopen", json_body={})[0] == 403
        assert b.request("POST", "/reopen", json_body={"secret": "nope"})[0] == 403
        assert Browser(srv, origin=None).request("POST", "/reopen", json_body={"secret": "s3cret"})[0] == 403
        code, data = b.request("POST", "/reopen", json_body={"secret": "s3cret"})   # --no-browser: the link comes back
        assert code == 200 and data["link"].startswith(srv.url + "?t=")
        fresh = data["link"].split("?t=", 1)[1]
        assert b.request("POST", "/session", json_body={"token": "first"})[0] == 200
        assert b.request("POST", "/session", json_body={"token": "first"})[0] == 403        # one session per token
        assert b.request("POST", "/session", json_body={"token": fresh})[0] == 200
        nothing_recorded(vkit)
    finally:
        srv.stop()
    html = (server.FORMS / "review.html").read_text(encoding="utf-8") + (server.FORMS / "form.html").read_text(encoding="utf-8")
    assert 'post("/session", token ? {token} : {})' not in html and "open(null)" not in html


def test_closing_the_page_is_not_an_answer(review, vkit):
    b = Browser(review).open()
    code, _ = b.request("POST", "/close", json_body={"sid": b.sid})
    assert code == 200
    assert not AP.ledger_path(vkit).exists()
    q = question.read(vkit)
    assert q["status"] == "cancelled" and q["answer"] is None and q["evidence"]["channel"] == "page"
    assert b.decide_all({"items": []})[0] == 409
    code, out = server.wait(vkit, 1)
    assert code == 3 and out["status"] == "CANCELLED"


def test_keep_timeout_writes_nothing(vkit):
    """The page's keep time runs out: no ledger line, no default, the question still waits."""
    page = ReviewPage(vkit, pair_spec(vkit))
    out = server.serve(vkit, page, keep=0.4, browser=False)
    assert out["status"] == "TIMEOUT" and out["result"] is None
    assert not AP.ledger_path(vkit).exists() and not (vkit / "approvals/ledger.jsonl").exists()
    q = question.read(vkit)
    assert q["status"] == "waiting" and q["answer"] is None
    code, res = server.wait(vkit, 0.5)
    assert code == 3 and res["status"] == "TIMEOUT"
    assert question.read(vkit) == q                                    # wait changes nothing
    assert AP.approved_shas(vkit, "shop__v1/btn_buy", kinds=("psd_review",)) == []
    # reopening keeps the same question (one record), with a new page
    srv = server.start(vkit, ReviewPage(vkit, pair_spec(vkit)))
    try:
        q2 = question.read(vkit)
        assert q2["id"] == q["id"] and q2["created"] == q["created"] and q2["page_id"] != q["page_id"]
    finally:
        srv.stop()


def test_wait_running_out_is_not_an_answer(review, vkit):
    t0 = time.monotonic()
    code, out = server.wait(vkit, 0.6)
    assert code == 3 and out["status"] == "WAITING" and out["url"] == review.url
    assert 0.4 < time.monotonic() - t0 < 5
    nothing_recorded(vkit)
    assert server.wait(make_kit(vkit.parent / "empty"), 0.1)[1]["status"] == "NO_QUESTION"


def test_cancel_needs_the_users_words(review, vkit):
    assert server.cancel(vkit, "  ")[0] == 1
    assert question.read(vkit)["status"] == "waiting"
    code, out = server.cancel(vkit, "thôi dừng export, để mai làm")
    assert code == 0 and out["status"] == "CANCELLED"
    q = question.read(vkit)
    assert q["status"] == "cancelled" and q["evidence"]["quote"] == "thôi dừng export, để mai làm"
    assert not AP.ledger_path(vkit).exists()


def test_server_needs_a_kit_id(tmp_path, keyhome):
    kit = tmp_path / "plain"
    png(kit / "a.png")
    with pytest.raises(Exception):
        server.start(kit, ReviewPage(kit, review_spec([{"subject": {"type": "screen", "id": "s"},
                                                        "images": [{"path": "a.png"}]}])))
    assert not (kit / ".gui").exists() and not (kit / "approvals").exists()


# ------------------------------------------------------- separate process

def _ping(url):
    try:
        conn = http.client.HTTPConnection("127.0.0.1", int(url.rsplit(":", 1)[1].strip("/")), timeout=2)
        conn.request("GET", "/ping")
        return conn.getresponse().status == 200
    except OSError:
        return False


def test_detached_process_end_to_end(vkit, tmp_path, monkeypatch):
    # a page from a free spec file exists only for this kind of internal test; the main CLI builds
    # review pages from the state (`review open --stage`, test_export.py)
    assert server.open_detached(vkit, "review", str(tmp_path / "x.json"), browser=False)[1]["status"] == "ERROR"
    monkeypatch.setenv(server.INTERNAL_TEST_ENV, "1")
    spec_file = tmp_path / "page.json"
    spec_file.write_text(json.dumps(pair_spec(vkit)), encoding="utf-8")
    code, out = server.open_detached(vkit, "review", str(spec_file), keep=120, browser=False)
    assert code == 3 and out["status"] == "OPEN" and out["url"].startswith("http://127.0.0.1:"), out
    url = out["url"]
    try:
        q = question.read(vkit)
        assert q["status"] == "waiting" and q["url"] == url and q["pid"] != __import__("os").getpid()
        # asking again does not open a second page; another form is refused while this one waits
        # (review slices 1-6) the plain URL opens nothing without a token; the first open handed out a
        # one-time link, and asking again hands out a fresh one for the same page
        assert out["link"].startswith(url + "?t=")
        again = server.open_detached(vkit, "review", str(spec_file), keep=120, browser=False)
        assert again[0] == 3 and again[1]["link"].startswith(url + "?t=") and again[1]["link"] != out["link"]
        assert {k: v for k, v in again[1].items() if k != "link"} == {"status": "OPEN", "url": url,
                                                                       "question": q["id"], "reused": True}
        other = server.open_detached(vkit, "form", "export", keep=120, browser=False)
        assert other[0] == 3 and other[1]["status"] == "WAITING_OTHER"
        assert question.read(vkit) == q
        # the stand-alone CLI reports WAITING and exits 3
        cli = subprocess.run([sys.executable, str(SCRIPTS / "gui.py"), "ask", "wait", "--kit", str(vkit),
                              "--timeout", "0.5"], capture_output=True, text=True, encoding="utf-8")
        assert cli.returncode == 3 and json.loads(cli.stdout)["status"] == "WAITING"
        old = subprocess.run([sys.executable, "-m", "gui.ask", "review", "--spec", str(spec_file), "--kit", str(vkit)],
                             cwd=str(SCRIPTS), capture_output=True, text=True, encoding="utf-8")
        assert old.returncode == 2                     # the stand-alone review/open/wait commands are gone
        assert not AP.ledger_path(vkit).exists()

        class Remote:                      # the Browser helper only needs these three
            server_address = ("127.0.0.1", int(url.rsplit(":", 1)[1].strip("/")))
            origin = url.rstrip("/")
        b = Browser(Remote).open()
        spec = b.spec()
        b.view_all(spec)
        assert b.decide_all(spec, "approve")[0] == 200
        code, res = server.wait(vkit, 10)
        assert code == 0 and res["status"] == "SUBMITTED" and res["answer"]["approval_ids"] == ["ap_0001", "ap_0002"]
        assert AP.verify_ledger(vkit)["ok"]
        for _ in range(50):                # the server process ends by itself after the answer
            if not _ping(url):
                break
            time.sleep(0.2)
        assert not _ping(url)
        info = subprocess.run([sys.executable, str(SCRIPTS / "gui.py"), "info", "--kit", str(vkit)],
                              capture_output=True, text=True, encoding="utf-8")
        assert info.returncode == 0 and json.loads(info.stdout)["ledger"] == {
            "status": "ok", "lines": 2, "codes": [], "in_force": 2}
    finally:
        if question.pending(vkit):
            server.cancel(vkit, "test cleanup")     # the child stops within 2 s when its record is no longer waiting


def test_a_slow_answer_write_is_replied_before_the_server_stops(vkit, monkeypatch):
    """Real run Shop 07/12: the answer is written to the question record, then the write is checked
    (seconds on a large kit). The serve loop read "answered" meanwhile, stopped the server under the
    submit, and the page said it could not connect although the answer was kept."""
    import threading

    started, real_start, real_close = {}, server.start, question.close_page

    def capture(*a, **kw):
        started["srv"] = srv = real_start(*a, **kw)
        return srv

    def slow_close(*a, **kw):
        out = real_close(*a, **kw)
        time.sleep(3)                       # the record says "answered" while the write is still checked
        return out

    monkeypatch.setattr(server, "start", capture)
    monkeypatch.setattr(server.question, "close_page", slow_close)
    result = {}
    t = threading.Thread(target=lambda: result.update(server.serve(vkit, ReviewPage(vkit, pair_spec(vkit)),
                                                                   keep=30, browser=False)))
    t.start()
    while "srv" not in started:
        time.sleep(0.05)
    b = Browser(started["srv"]).open()
    b.view_all(b.spec())
    code, data = b.submit(decisions={"item_0": {"value": "approve", "note": ""},
                                     "item_1": {"value": "approve", "note": ""}})
    t.join(10)
    assert code == 200, data
    assert result["status"] == "SUBMITTED" and question.read(vkit)["status"] == "answered"


def test_the_psd_page_hands_over_the_psd_itself_with_its_layer_tree(vkit, monkeypatch):
    """AS94 Shop 08/12: the PSD review only showed images, so the user could not check the layers.
    The screen item now carries the PSD: a download, a button that opens it on this machine, and
    the layer tree as text. Only the page's own PSD is served or opened."""
    from PIL import Image
    from psd_tools import PSDImage

    from gui.export.reviews import psd_layer_tree

    doc = PSDImage.new("RGBA", (64, 48))
    doc.append(doc.create_pixel_layer(Image.new("RGBA", (64, 48), (40, 120, 60, 255)), name="background_world",
                                      top=0, left=0))
    doc.append(doc.create_pixel_layer(Image.new("RGBA", (20, 20), (230, 190, 30, 255)), name="icon_coin",
                                      top=8, left=30))
    rel = "export/work/shop__v1/psd/shop__v1.psd"
    (vkit / rel).parent.mkdir(parents=True)
    doc.save(str(vkit / rel))
    tree = psd_layer_tree(vkit / rel)
    assert tree.splitlines() == ['Ảnh "icon_coin" · 20×20 tại (30,8)',
                                 'Ảnh "background_world" · 64×48 tại (0,0)']     # top layer first, as in Photoshop

    spec = pair_spec(vkit)
    spec["items"][0]["files"] = [{"path": rel, "label": "File PSD shop__v1"}]
    spec["items"][0]["text"] = tree
    srv = server.start(vkit, ReviewPage(vkit, spec))
    opened = []
    monkeypatch.setattr(server.os, "startfile", lambda p: opened.append(p), raising=False)
    monkeypatch.setattr(server.sys, "platform", "win32")
    try:
        b = Browser(srv).open()
        page = b.spec()
        f = page["items"][0]["files"][0]
        assert (f["label"], f["name"]) == ("File PSD shop__v1", "shop__v1.psd") and f["abs"].endswith("shop__v1.psd")
        assert page["items"][0]["text"] == tree and page["items"][1]["files"] == []
        code, data = b.request("GET", f"/file/{f['key']}?sid={b.sid}")
        assert code == 200 and data == (vkit / rel).read_bytes()
        assert b.request("GET", f"/file/{f['key']}")[0] == 403                    # no session, no file
        assert b.request("GET", f"/file/i0_0?sid={b.sid}")[0] == 404              # an image key is not a file
        code, data = b.request("POST", "/open-file", json_body={"sid": b.sid, "key": f["key"]})
        assert code == 200 and opened == [str((vkit / rel).resolve())], (code, data)
        assert b.request("POST", "/open-file", json_body={"sid": b.sid, "key": "f9_9"})[0] == 404
        assert b.request("POST", "/open-file", json_body={"sid": "x", "key": f["key"]})[0] == 403
        assert len(opened) == 1
    finally:
        srv.stop()
    bad = pair_spec(vkit)
    bad["items"][0]["files"] = [{"path": "demos/shop/a.png"}]
    with pytest.raises(ValueError, match="not a PSD"):
        ReviewPage(vkit, bad)


def test_a_note_carries_images_the_user_pasted(vkit):
    """User 08/12: the note box of a review page takes images (paste, drop or pick), as the forms do.
    The images are kept in the kit, recorded with the answer, and named in the note, which is what
    reaches the model; an image removed on the page, or a page closed, keeps nothing."""
    import io as _io

    from PIL import Image

    def img_bytes(color):
        buf = _io.BytesIO()
        Image.new("RGB", (40, 30), color).save(buf, "PNG")
        return buf.getvalue()

    srv = server.start(vkit, ReviewPage(vkit, pair_spec(vkit)))
    try:
        b = Browser(srv).open()
        spec = b.spec()
        b.view_all(spec)
        code, data = b.upload("item_0", "image.png", img_bytes((255, 0, 0)))
        assert code == 200, data
        kept = data["files"][0]["key"]
        code, data = b.upload("item_0", "khac.png", img_bytes((0, 0, 255)))
        dropped = data["files"][0]["key"]
        assert b.img(kept)[0] == 200                                         # the page can show it
        assert b.upload("item_9", "x.png", img_bytes((0, 0, 0)))[0] == 400   # no such item
        code, data = b.submit(decisions={"item_0": {"value": "reject", "note": "", "images": []},
                                         "item_1": {"value": "approve", "note": ""}})
        assert code == 400 and "item_0" in data["fields"]                    # a refusal needs words or an image
        code, data = b.submit(decisions={"item_0": {"value": "reject", "note": "", "images": [kept]},
                                         "item_1": {"value": "approve", "note": ""}})
        assert code == 200, data
    finally:
        srv.stop()
    r0 = AP.verify_ledger(vkit)["records"][0]
    pics = r0["answer"]["images"]
    assert len(pics) == 1 and pics[0]["name"] == "image.png" and pics[0]["path"].startswith("inputs/review_psd_review/")
    f = vkit / pics[0]["path"]
    assert f.is_file() and sha256_file(f) == pics[0]["sha256"]
    assert r0["answer"]["note"].startswith("(xem ảnh kèm)\nẢnh kèm ghi chú (mở để xem): ")
    assert f.resolve().as_posix() in r0["answer"]["note"]
    assert len(list(f.parent.iterdir())) == 1                                # the removed image is not kept
    assert dropped not in r0["answer"]["note"]

    srv = server.start(vkit, ReviewPage(vkit, pair_spec(vkit)))
    try:
        b = Browser(srv).open()
        code, data = b.upload("item_1", "a.png", img_bytes((0, 255, 0)))
        folder = (vkit / srv.page.uploads.files[data["files"][0]["key"]]["path"]).parent
        assert folder.is_dir()
        assert b.request("POST", "/close", json_body={"sid": b.sid})[0] == 200
        assert not folder.exists()                                           # closed without an answer: nothing kept
    finally:
        srv.stop()


def test_a_slow_page_is_not_taken_for_a_dead_one(monkeypatch):
    """Full test run 08/12: under load the waiting page answered its ping late, was taken for dead,
    and `open` started a second page while the first was still open. A page whose server process
    lives is never replaced; a refused connection or a gone process still means dead."""
    import os

    monkeypatch.setattr(server, "PING_TRIES", 2)
    monkeypatch.setattr(server, "PING_TIMEOUT", 0.3)
    mute = socket.socket()
    mute.bind(("127.0.0.1", 0))
    mute.listen(5)                                       # accepts connections, never answers: a busy server
    port = mute.getsockname()[1]
    try:
        rec = {"url": f"http://127.0.0.1:{port}/", "page_id": "rv_x"}
        assert server.alive(rec | {"pid": os.getpid()}) is True
        assert server.alive(rec | {"pid": 2 ** 31 - 7}) is False
    finally:
        mute.close()
    free = socket.socket()
    free.bind(("127.0.0.1", 0))
    port = free.getsockname()[1]
    free.close()                                         # nothing listens: refused (Windows takes ~2 s to say so)
    monkeypatch.setattr(server, "PING_TIMEOUT", 3.0)
    assert server.alive({"url": f"http://127.0.0.1:{port}/", "page_id": "rv_x", "pid": os.getpid()}) is False
