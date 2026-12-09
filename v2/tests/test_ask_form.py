"""Export form over HTTP (slice 3): required fields are enforced by the server,
the brief follows gui.brief.export/2, and every mockup image sent becomes a
signed `export_source` approval at submit (Đ9) -- only if the server showed it."""

from __future__ import annotations

import io
import json
import zipfile

import pytest

from _ask_helpers import Browser, approve_demo, gate, keyhome, make_kit, png, png_bytes, vkit  # noqa: F401
from gui.ask import approvals as AP
from gui.ask import hosts, server
from gui.state import pending as question          # the ONE question record (Q2)
from gui.ask._util import read_json, sha256_file
from gui.kit.io import read_lines as io_read_lines


@pytest.fixture
def no_photoshop(monkeypatch):
    monkeypatch.setattr(hosts, "photoshop_installs", lambda: [])


@pytest.fixture
def photoshop(tmp_path, monkeypatch):
    exe = tmp_path / "Adobe" / "Adobe Photoshop 2027" / "Photoshop.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ")
    path = str(exe).replace("\\", "/")
    monkeypatch.setattr(hosts, "photoshop_installs",
                        lambda: [{"path": path, "label": "Adobe Photoshop 2027", "version": "2027"}])
    return path


@pytest.fixture
def all_choices(monkeypatch):
    """The PSD / zip / state choices are hidden until their slices are done (review 4, B3). The form code
    behind them is kept, and these tests exercise it with the choices turned back on."""
    from gui.ask import forms

    monkeypatch.setattr(forms, "NOT_YET", {})


@pytest.fixture
def form(vkit, no_photoshop):
    srv = server.start(vkit, server.FormPage(vkit, "export"))
    yield srv
    srv.stop()


def attach(b: Browser, name="Shop Main.png", color=(10, 120, 200), view=True) -> dict:
    code, data = b.upload("screens", name, png_bytes(color))
    assert code == 200, data
    f = data["files"][0]
    if view:
        assert b.img(f["key"])[0] == 200
    return f


def nothing_recorded(kit):
    assert not AP.ledger_path(kit).exists()
    assert not (kit / "briefs/export.json").exists()
    assert question.read(kit)["status"] == "waiting"


def test_submit_writes_brief_and_signed_ledger(form, vkit):
    b = Browser(form).open()
    spec = b.spec()
    ids = [q["id"] for q in spec["form"]["questions"]]
    assert "source" not in ids                      # nothing approved in the kit yet: not asked
    values = [o["value"] for q in spec["form"]["questions"] if q["id"] == "format" for o in q["options"]]
    # Đ7: no unity. B3 (review 4): what is not delivered yet is not offered (component PSD, zip, the
    # pressed / disabled states: the whole question is gone); the screen PSD is, since P5 (06/12)
    assert values == ["sprites_png", "ui_kit", "screen_psd"] and "requested_states" not in ids
    f1 = attach(b, "Shop Main.png", (10, 120, 200))
    f2 = attach(b, "shop_alt.png", (200, 120, 10))
    answers = {"screens": [{"key": f1["key"], "fields": {"screen": "Shop", "note": "bản chính", "fidelity_redraw": True}},
                           {"key": f2["key"], "fields": {"screen": "Shop"}}],
               "format": ["sprites_png", "zip"], "extra_request": "font Baloo 2"}
    assert b.submit(answers=answers)[0] == 400                   # a hidden choice posted anyway is refused
    code, data = b.submit(answers={**answers, "format": ["sprites_png"]})
    assert code == 200, data
    # A2: the third line signs the brief itself (formats, states, fidelity_mode of every screen)
    assert data["approval_ids"] == ["ap_0001", "ap_0002", "ap_0003"]

    brief = read_json(vkit / "briefs/export.json")
    assert brief["schema"] == "gui.brief.export/2" and brief["formats"] == ["sprites_png"]
    assert brief["source"] == "provided" and brief["layouts"] == ["shop__v1", "shop__v2"]
    assert brief["requested_states"] == [] and brief["photoshop"] is None and brief["psd"] is None
    assert brief["extra_request"] == "font Baloo 2"
    s1, s2 = brief["sources"]
    assert (s1["screen"], s1["layout"], s1["fidelity_mode"], s1["approval_id"]) == ("shop", "shop__v1", "redraw", "ap_0001")
    assert (s2["layout"], s2["fidelity_mode"], s2["approval_id"], s2["size"]) == ("shop__v2", "standard", "ap_0002", [40, 30])
    assert s1["image"]["path"].startswith(f"inputs/export/{brief['submission_id']}/")
    assert sha256_file(vkit / s1["image"]["path"]) == s1["image"]["sha256"]

    v = AP.verify_ledger(vkit)
    assert v["ok"], v
    r = v["records"][0]
    assert r["kind"] == "export_source" and r["channel"] == "form" and r["answer"]["value"] == "approve"
    assert r["subject"]["id"] == "shop__v1" and r["subject"]["screen"] == "shop"
    assert r["approved"] == [s1["image"]] and r["shown"][0]["sha256"] == s1["image"]["sha256"]
    assert AP.approved_shas(vkit, "shop__v1") == [s1["image"]["sha256"]]
    assert sorted(AP.approved_shas(vkit, "shop")) == sorted([s1["image"]["sha256"], s2["image"]["sha256"]])

    q = question.read(vkit)
    assert q["schema"] == "gui.question/2" and q["status"] == "answered" and q["channel"] == "form"
    assert q["form"] == "export" and q["blocks"] == {"command": "export", "stage": "brief"}
    assert q["answer"]["approval_ids"] == ["ap_0001", "ap_0002", "ap_0003"] and q["answer"]["out"] == "briefs/export.json"
    from gui.ask.normalize import export as NE

    signed = v["records"][2]
    assert signed["kind"] == "export_brief" and brief["brief_approval_id"] == "ap_0003"
    assert signed["binds"]["brief_sha256"] == NE.digest(brief) and "shop" in signed["answer"]["note"]
    names = sorted(p.name for p in (vkit / ".gui").iterdir())
    assert "question.json" in names and "ask.json" not in names                       # one record, one file (Q2)
    lines = [ln for ln in io_read_lines(vkit / ".gui/journal.jsonl") if ln.get("question")]
    assert [ln["question"]["status"] for ln in lines] == ["waiting", "answered"]      # ... and one journal
    assert lines[-1]["files"][0]["path"] == "briefs/export.json"                      # the brief is journalled with the answer

    assert gate("data.approval_signed", vkit).ok
    assert gate("data.approval_record", vkit, {"screen": "shop"}).ok
    assert b.submit(answers={})[0] == 409                                              # a form is sent once


def test_only_attachments_of_the_answer_are_kept(form, vkit):
    b = Browser(form).open()
    kept, dropped = attach(b, "shop.png", (1, 1, 1)), attach(b, "old.png", (2, 2, 2))
    folder = vkit / "inputs/export" / form.page.submission_id
    assert len(list(folder.iterdir())) == 2
    assert b.submit(answers={"screens": [{"key": kept["key"]}], "format": ["sprites_png"]})[0] == 200
    brief = read_json(vkit / "briefs/export.json")
    assert [p.relative_to(vkit).as_posix() for p in folder.iterdir()] == [brief["sources"][0]["image"]["path"]]


def test_timeout_leaves_no_brief_no_ledger_no_uploads(vkit, no_photoshop):
    import threading

    page = server.FormPage(vkit, "export")
    result = {}
    t = threading.Thread(target=lambda: result.update(server.serve(vkit, page, keep=1.5, browser=False,
                                                                   token="tok-from-the-browser-url")))
    t.start()
    for _ in range(50):
        q = question.read(vkit)
        if q and q.get("url"):
            break
        __import__("time").sleep(0.05)

    class Remote:
        server_address = ("127.0.0.1", int(q["url"].rsplit(":", 1)[1].strip("/")))
        origin = q["url"].rstrip("/")
    b = Browser(Remote).open("tok-from-the-browser-url")
    attach(b)                                              # the user attached an image, then never pressed Gửi
    t.join(10)
    assert result["status"] == "TIMEOUT"
    nothing_recorded(vkit)
    assert not (vkit / "inputs/export" / page.submission_id).exists()
    assert server.wait(vkit, 0.2)[1]["status"] == "TIMEOUT"


def test_required_fields_are_enforced_by_the_server(form, vkit):
    b = Browser(form).open()
    code, data = b.submit(answers={})
    assert code == 400 and set(data["fields"]) == {"screens", "format"}
    f = attach(b)
    code, data = b.submit(answers={"screens": [{"key": f["key"]}]})
    assert code == 400 and set(data["fields"]) == {"format"}
    code, data = b.submit(answers={"screens": [], "format": ["sprites_png"]})
    assert code == 400 and set(data["fields"]) == {"screens"}
    code, data = b.submit(answers="approve everything")
    assert code == 400
    nothing_recorded(vkit)


def test_format_rules(form, vkit):
    b = Browser(form).open()
    f = attach(b)
    screens = [{"key": f["key"]}]
    for formats in (["unity"], ["sprites_png", "unity"], ["zip"], ["sprites_png", "ui_kit"], "sprites_png,unity"):
        code, data = b.submit(answers={"screens": screens, "format": formats})
        assert code == 400 and "format" in data["fields"], formats
    nothing_recorded(vkit)


def test_image_must_have_been_served_by_this_server(form, vkit):
    b = Browser(form).open()
    f = attach(b, view=False)                              # uploaded, never displayed
    code, data = b.submit(answers={"screens": [{"key": f["key"]}], "format": ["sprites_png"]})
    assert code == 400 and "chưa được hiển thị" in data["fields"]["screens"]
    # another session saw it; this one did not
    other = Browser(form).open()
    assert other.img(f["key"])[0] == 200
    assert b.submit(answers={"screens": [{"key": f["key"]}], "format": ["sprites_png"]})[0] == 400
    # a key that is not an upload of this form
    code, data = b.submit(answers={"screens": [{"key": "feedfacefeedface"}], "format": ["sprites_png"]})
    assert code == 400 and "screens" in data["fields"]
    nothing_recorded(vkit)


def test_file_swapped_between_display_and_submit(form, vkit):
    b = Browser(form).open()
    f = attach(b)
    path = vkit / form.page.uploads.files[f["key"]]["path"]
    png(path, (0, 0, 0))                                   # replaced on disk after the user saw it
    code, data = b.submit(answers={"screens": [{"key": f["key"]}], "format": ["sprites_png"]})
    assert code == 400 and "screens" in data["fields"]
    nothing_recorded(vkit)


def test_uploads_images_zip_and_refusals(form, vkit):
    b = Browser(form).open()
    assert b.upload("screens", "design.psd", b"8BPS....")[0] == 400
    assert b.upload("screens", "notes.txt", b"hello")[0] == 400
    assert b.upload("screens", "fake.png", b"not an image")[0] == 400
    assert b.upload("format", "a.png", png_bytes())[0] == 400            # not a files question
    assert b.upload("screens", "../../evil.png", png_bytes())[0] == 400
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("screens/home.png", png_bytes((1, 2, 3)))
        z.writestr("screens/pause.jpg", png_bytes((4, 5, 6)))            # PNG bytes, .jpg name: still an image
        z.writestr("readme.txt", "x")
    code, data = b.upload("screens", "pack.zip", buf.getvalue())
    assert code == 200 and sorted(f["name"] for f in data["files"]) == ["screens/home.png", "screens/pause.jpg"]
    for f in data["files"]:
        assert b.img(f["key"])[0] == 200
    code, _ = b.submit(answers={"screens": [{"key": f["key"]} for f in data["files"]], "format": ["ui_kit"]})
    assert code == 200
    brief = read_json(vkit / "briefs/export.json")
    assert brief["layouts"] == ["home__v1", "pause__v1"] and AP.verify_ledger(vkit)["ok"]
    assert all((vkit / s["image"]["path"]).is_relative_to(vkit / "inputs/export" / brief["submission_id"])
               for s in brief["sources"])
    assert not list(vkit.rglob("evil.png"))


def test_images_from_chat_are_offered_and_only_count_once_sent(vkit, no_photoshop):
    png(vkit / "inputs/export/_draft/lobby.png", (7, 7, 7))
    srv = server.start(vkit, server.FormPage(vkit, "export"))
    try:
        b = Browser(srv).open()
        pre = b.spec()["prefill"]["screens"]
        assert [f["name"] for f in pre] == ["lobby.png"]
        assert AP.approved_shas(vkit, "lobby__v1") == []          # pasted in chat is not a target yet (Đ9)
        assert b.img(pre[0]["key"])[0] == 200
        assert b.submit(answers={"screens": [{"key": pre[0]["key"]}], "format": ["sprites_png"]})[0] == 200
    finally:
        srv.stop()
    brief = read_json(vkit / "briefs/export.json")
    assert brief["sources"][0]["image"]["path"] == f"inputs/export/{brief['submission_id']}/lobby.png"
    assert AP.approved_shas(vkit, "lobby__v1") == [brief["sources"][0]["image"]["sha256"]]
    assert not (vkit / "inputs/export/_draft/lobby.png").exists()      # sent: not offered again


def test_psd_needs_photoshop_and_consent_once_per_install(vkit, photoshop, keyhome, all_choices):
    srv = server.start(vkit, server.FormPage(vkit, "export"))
    try:
        b = Browser(srv).open()
        f = attach(b)
        base = {"screens": [{"key": f["key"]}], "format": ["screen_psd"]}
        code, data = b.submit(answers=base)
        assert code == 400 and set(data["fields"]) == {"photoshop", "psd_background"}
        code, data = b.submit(answers={**base, "photoshop": photoshop, "psd_background": "image"})
        assert code == 400 and set(data["fields"]) == {"photoshop_script_consent"}       # S6: explicit tick
        code, data = b.submit(answers={**base, "photoshop": "other", "photoshop_path": "C:/nope/Photoshop.exe",
                                       "psd_background": "image", "photoshop_script_consent": True})
        assert code == 400 and set(data["fields"]) == {"photoshop_path"}
        assert not AP.ledger_path(vkit).exists() and not hosts.consents_path().exists()
        code, data = b.submit(answers={**base, "photoshop": photoshop, "psd_background": "redraw",
                                       "photoshop_script_consent": True})
        assert code == 200, data
    finally:
        srv.stop()
    brief = read_json(vkit / "briefs/export.json")
    assert brief["photoshop"] == {"path": photoshop, "version": "2027", "consent_id": "ap_0002",
                                  "consent_kit_id": "k_test0001"}
    assert brief["psd"] == {"background": "redraw"}
    rec = AP.verify_ledger(vkit)["records"][1]
    assert rec["kind"] == "photoshop_script_consent" and rec["subject"]["version"] == "2027"
    assert "WarnRunningScripts" in rec["answer"]["question"]
    assert hosts.consent_for(photoshop, "2027")["approval_id"] == "ap_0002"
    assert gate("data.approval_signed", vkit).ok
    # the form itself configures nothing: no Photoshop file is touched, only the consent is recorded
    assert sorted(p.name for p in keyhome.iterdir()) == ["consents.json", "keys"]

    # second export with the same install: the consent box is not asked again (Đ5)
    srv = server.start(vkit, server.FormPage(vkit, "export"))
    try:
        b = Browser(srv).open()
        f = attach(b, "pause.png", (3, 3, 3))
        code, data = b.submit(answers={"screens": [{"key": f["key"]}], "format": ["components_psd"],
                                       "photoshop": photoshop, "psd_background": "image"})
        assert code == 200, data
    finally:
        srv.stop()
    brief = read_json(vkit / "briefs/export.json")
    assert brief["photoshop"]["consent_id"] == "ap_0002" and gate("data.approval_signed", vkit).ok
    assert [r["kind"] for r in AP.verify_ledger(vkit)["records"]] == [
        "export_source", "photoshop_script_consent", "export_brief", "export_source", "export_brief"]


def test_export_from_screens_already_approved_in_the_kit(vkit, no_photoshop):
    png(vkit / "demos/shop/a.png", (200, 60, 60))
    png(vkit / "demos/home/b.png", (60, 200, 60))
    approve_demo(vkit, "shop", "demos/shop/a.png", layout="shop__v1")
    approve_demo(vkit, "home", "demos/home/b.png", value="reject", note="chưa đạt")
    srv = server.start(vkit, server.FormPage(vkit, "export"))
    try:
        b = Browser(srv).open()
        qs = {q["id"]: q for q in b.spec()["form"]["questions"]}
        assert "source" in qs
        assert [o["value"] for o in qs["layouts"]["options"]] == ["shop__v1"]     # the rejected screen is not offered
        code, data = b.submit(answers={"source": "existing", "layouts": ["home"], "format": ["sprites_png"]})
        assert code == 400 and "layouts" in data["fields"]
        code, data = b.submit(answers={"source": "existing", "layouts": ["shop__v1"], "format": ["sprites_png"]})
        assert code == 200 and data["approval_ids"] == ["ap_0003"]      # only the signed brief (A2)
    finally:
        srv.stop()
    brief = read_json(vkit / "briefs/export.json")
    assert brief["sources"][0]["approval_id"] == "ap_0001" and brief["sources"][0]["layout"] == "shop__v1"
    assert gate("data.approval_signed", vkit).ok


def test_brief_cannot_borrow_or_outlive_an_approval(form, vkit):
    b = Browser(form).open()
    f1, f2 = attach(b, "shop.png", (1, 1, 1)), attach(b, "home.png", (2, 2, 2))
    assert b.submit(answers={"screens": [{"key": f1["key"]}, {"key": f2["key"]}], "format": ["sprites_png"]})[0] == 200
    assert gate("data.approval_signed", vkit).ok
    path = vkit / "briefs/export.json"
    good = path.read_text(encoding="utf-8")
    brief = json.loads(good)

    # the agent adds a source of its own and points it at somebody else's approval
    png(vkit / "inputs/export/extra/guns.png", (9, 9, 9))
    forged = json.loads(good)
    forged["sources"].append({**brief["sources"][0], "screen": "guns", "layout": "guns__v1",
                              "image": {"path": "inputs/export/extra/guns.png",
                                        "sha256": sha256_file(vkit / "inputs/export/extra/guns.png")}})
    path.write_text(json.dumps(forged), encoding="utf-8")
    r = gate("data.approval_signed", vkit)
    assert not r.ok and "APPROVAL_NOT_FOUND" in r.codes

    # ... or swaps the image of an approved source and "fixes" the sha in the brief
    forged = json.loads(good)
    forged["sources"][0]["image"] = forged["sources"][1]["image"]
    path.write_text(json.dumps(forged), encoding="utf-8")
    r = gate("data.approval_signed", vkit)
    assert not r.ok and "APPROVED_SHA_MISMATCH" in r.codes

    forged = json.loads(good)
    forged["sources"][0]["approval_id"] = "ap_0002"
    path.write_text(json.dumps(forged), encoding="utf-8")
    r = gate("data.approval_signed", vkit)
    assert not r.ok and "APPROVAL_ID_MISMATCH" in r.codes

    # the image is edited after the form was sent
    path.write_text(good, encoding="utf-8")
    assert gate("data.approval_signed", vkit).ok
    png(vkit / brief["sources"][0]["image"]["path"], (250, 250, 250))
    r = gate("data.approval_signed", vkit)
    assert not r.ok and {"APPROVED_IMAGE_CHANGED", "APPROVED_SHA_MISMATCH"} <= set(r.codes)
    assert AP.verify_ledger(vkit)["ok"]            # the book itself is intact; the file no longer matches it


def test_photoshop_and_background_are_remembered_and_extras_folded(vkit, photoshop, keyhome, all_choices, monkeypatch):
    """Luồng (08/12): the Photoshop install and the PSD background of the last brief are pre-selected
    (`remember`), still sent by the user; the optional questions sit in the folded box (`more`)."""
    from gui.ask import forms

    first = {q["id"]: q for q in forms.load_form("export", vkit)["questions"]}
    assert "default" not in first["photoshop"] and "default" not in first["psd_background"]
    assert first["extra_request"].get("more") and first["requested_states"].get("more")
    srv = server.start(vkit, server.FormPage(vkit, "export"))
    try:
        b = Browser(srv).open()
        f = attach(b)
        code, data = b.submit(answers={"screens": [{"key": f["key"]}], "format": ["screen_psd"], "photoshop": photoshop,
                                       "psd_background": "redraw", "photoshop_script_consent": True})
        assert code == 200, data
    finally:
        srv.stop()
    again = {q["id"]: q for q in server.FormPage(vkit, "export").public_spec()["form"]["questions"]}
    assert again["photoshop"]["default"] == photoshop and again["psd_background"]["default"] == "redraw"
    # an install that is gone is not offered as the default
    monkeypatch.setattr(hosts, "photoshop_installs", lambda: [])
    gone = {q["id"]: q for q in forms.load_form("export", vkit)["questions"]}
    assert "default" not in gone["photoshop"] and gone["psd_background"]["default"] == "redraw"
