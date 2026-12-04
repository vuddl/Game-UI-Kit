"""Signed approval ledger (slice 3): key outside the kit, chain, and the
review-3 C2 attacks. Every attack must leave the kit NOT approved."""

from __future__ import annotations

import json
import shutil

import pytest

from _ask_helpers import approve_demo, gate, keyhome, make_kit, png, vkit  # noqa: F401
from gui.ask import approvals as AP
from gui.runner import sign as S


def lines(kit):
    return AP.ledger_path(kit).read_text(encoding="utf-8").splitlines()


def write_lines(kit, ls):
    AP.ledger_path(kit).write_text("".join(x + "\n" for x in ls), encoding="utf-8", newline="\n")


@pytest.fixture
def approved(vkit):
    """A kit where the user approved demos/shop/a.png for screen shop, then b.png for screen home."""
    png(vkit / "demos/shop/a.png", (200, 60, 60))
    png(vkit / "demos/home/b.png", (60, 200, 60))
    approve_demo(vkit, "shop", "demos/shop/a.png")
    approve_demo(vkit, "home", "demos/home/b.png")
    return vkit


def sha(p):
    from gui.ask._util import sha256_file
    return sha256_file(p)


# ------------------------------------------------------------------ signing

def test_key_is_created_outside_the_kit(approved, keyhome):
    key = keyhome / "keys" / "k_test0001.key"
    assert key.is_file() and len(bytes.fromhex(key.read_text())) == 32
    assert not list(approved.rglob("*.key"))
    assert (keyhome / "keys" / "k_test0001.approvals.head").is_file()


def test_key_home_inside_the_kit_is_refused(tmp_path, monkeypatch):
    kit = make_kit(tmp_path)
    monkeypatch.setenv("GUI_KIT_HOME", str(kit / "secret"))
    with pytest.raises(S.SignError) as e:
        S.load_key("k_test0001", create=True, kit=kit)
    assert e.value.code == "KEY_INSIDE_KIT"
    assert not (kit / "secret").exists()


def test_readers_never_create_a_key(vkit, keyhome):
    v = AP.verify_ledger(vkit)
    assert not v["ok"] and v["codes"] == ["LEDGER_KEY_MISSING"]
    assert not (keyhome / "keys").exists()


def test_kit_id_cannot_point_outside_the_key_folder(tmp_path, keyhome):
    kit = make_kit(tmp_path, kit_id="../../evil")
    assert AP.verify_ledger(kit)["codes"] == ["LEDGER_KEY_MISSING"]
    with pytest.raises(S.SignError):
        S.key_path("../x")


def test_sign_verify_roundtrip():
    key = b"k" * 32
    rec = S.sign(key, {"a": 1, "ă": "đ"})
    assert S.verify(key, rec)
    assert not S.verify(b"x" * 32, rec)
    assert not S.verify(key, {**rec, "a": 2})


# -------------------------------------------------------------- happy path

def test_ledger_line_has_everything(approved):
    v = AP.verify_ledger(approved)
    assert v["ok"], v
    assert v["count"] == 2
    r = v["records"][0]
    assert r["schema"] == "gui.approval/2" and r["id"] == "ap_0001" and r["kind"] == "demo"
    assert r["subject"] == {"type": "screen", "id": "shop"}
    assert r["approved"] == [{"path": "demos/shop/a.png", "sha256": sha(approved / "demos/shop/a.png")}]
    assert r["shown"][0]["sha256"] == r["approved"][0]["sha256"] and r["shown"][0]["served_at"] <= r["at"]
    assert (approved / r["shown"][0]["path"]).is_file()
    assert r["answer"]["value"] == "approve" and r["channel"] == "review_page"
    assert r["prev"] == S.GENESIS and v["records"][1]["prev"] == S.line_sha(lines(approved)[0])
    assert len(r["mac"]) == 64 and r["nonce"] and r["page_id"].startswith("rv_")


def test_read_api(approved):
    assert AP.approved_shas(approved, "shop") == [sha(approved / "demos/shop/a.png")]
    assert AP.approved_shas(approved, "nothing") == []
    assert AP.screens(approved) == ["shop", "home"]
    ok = gate("data.approval_signed", approved, {"require": [
        {"kind": "demo", "subject": "shop", "sha256": sha(approved / "demos/shop/a.png"), "approval_id": "ap_0001"}]})
    assert ok.ok, ok
    assert gate("data.approval_record", approved, {"screen": "shop"}).ok


def test_reject_cancels_an_older_approval(approved):
    approve_demo(approved, "shop", "demos/shop/a.png", value="reject", note="nút mua lệch")
    assert AP.verify_ledger(approved)["ok"]
    assert AP.approved_shas(approved, "shop") == []
    r = gate("data.approval_signed", approved, {"require": [{"kind": "demo", "subject": "shop"}]})
    assert not r.ok and "APPROVAL_REJECTED" in r.codes
    assert AP.approved_shas(approved, "home")      # other subjects untouched


def test_gate_fails_closed_without_subjects_or_ledger(approved, tmp_path):
    r = gate("data.approval_signed", approved)
    assert not r.ok and r.codes == ["APPROVAL_UNVERIFIED"]
    old = tmp_path / "oldkit"
    (old / "style/approvals/guns").mkdir(parents=True)
    r = gate("data.approval_signed", old, {"require": [{"kind": "demo", "subject": "guns"}]})
    assert not r.ok and "LEDGER_MISSING" in r.codes
    r = gate("data.approval_signed", approved, {"require": "demo"})
    assert not r.ok and r.codes == ["PARAMS_INVALID"]


# ------------------------------------------------- attacks (review 3, C2)

def not_approved(kit, screen="shop"):
    assert AP.approved_shas(kit, screen) == []
    r = gate("data.approval_signed", kit, {"require": [{"kind": "demo", "subject": screen}]})
    assert not r.ok
    return r.codes


def test_attack_drop_file_in_approval_folders(vkit):
    """A1b/A1c: an image dropped where the old skill kept approvals approves nothing."""
    img = png(vkit / "demos/guns/x.png")
    for folder in ("style/approvals/guns", "approvals/shown", "approvals/guns"):
        (vkit / folder).mkdir(parents=True, exist_ok=True)
        shutil.copy(img, vkit / folder / "x.png")
    (vkit / "briefs/mockup").mkdir(parents=True)
    (vkit / "briefs/mockup/demos.json").write_text(json.dumps({"screens": [{
        "screen": "guns", "status": "approved", "approved_demo": "demos/guns/x.png", "approved_sha256": sha(img),
        "approval_snapshot": "style/approvals/guns/x.png"}]}), encoding="utf-8")
    codes = not_approved(vkit, "guns")
    assert "LEDGER_KEY_MISSING" in codes or "LEDGER_MISSING" in codes
    r = gate("data.approval_record", vkit, {"screen": "guns"})
    assert not r.ok and "APPROVAL_LEDGER_INVALID" in r.codes


def test_attack_drop_file_next_to_a_real_ledger(approved):
    """Same with a valid ledger of OTHER screens in the kit."""
    img = png(approved / "demos/guns/x.png", (1, 2, 3))
    (approved / "style/approvals/guns").mkdir(parents=True)
    shutil.copy(img, approved / "style/approvals/guns/x.png")
    shutil.copy(img, approved / f"approvals/shown/{sha(img)}.png")
    assert "APPROVAL_NOT_FOUND" in not_approved(approved, "guns")
    r = gate("data.approval_record", approved, {"screen": "guns"})
    assert not r.ok and "APPROVAL_RECORD_MISSING" in r.codes
    # the delivery gates' reader sees no approved image for that layout either
    from gui.gates import _psd_delivery as P
    ctx = P.Ctx({"path": approved}, {})
    assert P.approved_images(ctx, "guns__v1")["shas"] == []
    assert P.approved_images(ctx, "guns")["shas"] == []
    assert P.approved_images(ctx, "shop")["shas"] == [sha(approved / "demos/shop/a.png")]


def test_attack_edit_image_after_approval(approved):
    old = sha(approved / "demos/shop/a.png")
    png(approved / "demos/shop/a.png", (0, 0, 255))
    new = sha(approved / "demos/shop/a.png")
    assert new != old and new not in AP.approved_shas(approved, "shop")
    r = gate("data.approval_signed", approved, {"require": [{"kind": "demo", "subject": "shop", "sha256": new}]})
    assert not r.ok and "APPROVED_SHA_MISMATCH" in r.codes
    r = gate("data.approval_record", approved, {"screen": "shop"})
    assert not r.ok and "APPROVED_IMAGE_HASH_MISMATCH" in r.codes


def test_attack_edit_the_kept_shown_copy(approved):
    rec = AP.verify_ledger(approved)["records"][0]
    png(approved / rec["shown"][0]["path"], (9, 9, 9))
    assert "SHOWN_FILE_CHANGED" in not_approved(approved)
    (approved / rec["shown"][0]["path"]).unlink()
    assert "SHOWN_FILE_MISSING" in not_approved(approved)


def test_attack_copy_line_to_another_subject(approved):
    ls = lines(approved)
    rec = json.loads(ls[0])
    rec["subject"]["id"] = "guns"                       # same signature, other subject
    write_lines(approved, ls + [S.dump_line(rec)])
    assert "LEDGER_MAC_INVALID" in not_approved(approved, "guns")
    # an exact copy appended (replay) breaks the chain and repeats the id
    write_lines(approved, ls + [ls[0]])
    codes = not_approved(approved)
    assert "LEDGER_CHAIN_BROKEN" in codes and "LEDGER_ID_DUPLICATE" in codes
    # retarget the approved image of a signed line
    rec = json.loads(ls[0])
    rec["approved"][0]["path"] = "demos/home/b.png"
    write_lines(approved, [S.dump_line(rec), ls[1]])
    assert "LEDGER_MAC_INVALID" in not_approved(approved)


def test_attack_edit_or_delete_lines(approved):
    approve_demo(approved, "shop", "demos/shop/a.png", value="reject", note="sai màu")
    good = lines(approved)
    assert len(good) == 3
    # flip the reject into an approve
    rec = json.loads(good[2])
    rec["answer"]["value"] = "approve"
    write_lines(approved, good[:2] + [S.dump_line(rec)])
    assert "LEDGER_MAC_INVALID" in not_approved(approved)
    # delete a middle line
    write_lines(approved, [good[0], good[2]])
    assert "LEDGER_CHAIN_BROKEN" in not_approved(approved)
    # delete the first line
    write_lines(approved, good[1:])
    assert "LEDGER_CHAIN_BROKEN" in not_approved(approved)
    # cut the reject off the end: the chain is intact, the head beside the key is not
    write_lines(approved, good[:2])
    assert "LEDGER_TRUNCATED" in not_approved(approved)
    # reorder
    write_lines(approved, [good[1], good[0], good[2]])
    assert "LEDGER_CHAIN_BROKEN" in not_approved(approved)
    # delete the whole book
    AP.ledger_path(approved).unlink()
    assert "LEDGER_TRUNCATED" in not_approved(approved)
    # the server refuses to extend a damaged book
    with pytest.raises(AP.LedgerError):
        AP.append(approved, [])
    # restored: valid again
    write_lines(approved, good)
    assert AP.verify_ledger(approved)["ok"]


def test_attack_line_signed_with_another_key(approved):
    other = b"z" * 32
    forged, prev = [], S.GENESIS
    for n, line in enumerate(lines(approved), 1):
        rec = json.loads(line)
        rec.update(prev=prev, id=f"ap_{n:04d}")
        rec = S.sign(other, rec)
        forged.append(S.dump_line(rec))
        prev = S.line_sha(forged[-1])
    extra = json.loads(forged[0])
    extra.update(prev=prev, id="ap_0003", subject={"type": "screen", "id": "guns"})
    forged.append(S.dump_line(S.sign(other, extra)))
    write_lines(approved, forged)
    assert "LEDGER_MAC_INVALID" in not_approved(approved, "guns")
    assert AP.approved_shas(approved, "shop") == []        # the whole book is void, not just one line


def test_attack_ledger_of_another_kit(approved, tmp_path):
    """A whole valid ledger copied into a kit with another kit_id."""
    other = make_kit(tmp_path / "other", "k_other001")
    shutil.copytree(approved / "approvals", other / "approvals")
    shutil.copytree(approved / "demos", other / "demos")
    assert "LEDGER_KEY_MISSING" in not_approved(other)
    S.load_key("k_other001", create=True, kit=other)       # even once that kit has its own key
    assert "LEDGER_MAC_INVALID" in not_approved(other)


def test_image_never_served_cannot_be_recorded(approved):
    """A writer bug cannot produce such a line, and a line like it fails verification."""
    entry = {"kind": "demo", "subject": {"type": "screen", "id": "guns"},
             "approved": [{"path": "demos/home/b.png", "sha256": sha(approved / "demos/home/b.png")}],
             "shown": [], "answer": {"question": "?", "value": "approve", "label": "Duyệt", "note": ""},
             "channel": "review_page", "page_id": "rv_x", "nonce": "n"}
    with pytest.raises(AP.LedgerError) as e:
        AP.append(approved, [entry])
    assert e.value.code == "APPROVED_NOT_SHOWN"
    assert len(lines(approved)) == 2
    key = S.load_key("k_test0001")
    ls = lines(approved)
    rec = S.sign(key, {**json.loads(ls[1]), "id": "ap_0003", "prev": S.line_sha(ls[1]), "shown": [],
                       "subject": {"type": "screen", "id": "guns"}})
    write_lines(approved, ls + [S.dump_line(rec)])
    assert "APPROVED_NOT_SHOWN" in not_approved(approved, "guns")


def test_old_kit_keeps_the_old_reader(tmp_path):
    """A kit without kit.json / approvals/ (regression corpus) is read as before;
    it can never satisfy data.approval_signed."""
    kit = tmp_path / "old"
    img = png(kit / "style/concepts/guns.png")
    (kit / "style/approvals/guns").mkdir(parents=True)
    shutil.copy(img, kit / "style/approvals/guns/guns.png")
    (kit / "briefs/mockup").mkdir(parents=True)
    (kit / "briefs/mockup/demos.json").write_text(json.dumps({"screens": [{
        "screen": "guns", "status": "approved", "approved_demo": "style/concepts/guns.png",
        "approved_sha256": sha(img), "approval_snapshot": "style/approvals/guns/guns.png"}]}), encoding="utf-8")
    assert not AP.is_ledger_kit(kit)
    assert gate("data.approval_record", kit, {"screen": "guns"}).ok
    assert not gate("data.approval_signed", kit, {"require": [{"kind": "demo", "subject": "guns"}]}).ok
    # the same kit declared v2 stops counting those files
    (kit / "kit.json").write_text(json.dumps({"schema": "gui.kit/2", "kit_id": "k_old"}), encoding="utf-8")
    assert not gate("data.approval_record", kit, {"screen": "guns"}).ok
