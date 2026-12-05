"""The approval ledger: <kit>/approvals/ledger.jsonl (design 01, 3.5.3 and 4.5).

One line per answer the user gave on a form or review page. Only the form /
review server process appends (`append`), at the moment the browser posts the
answer. Everything else reads:

    verify_ledger(kit)          integrity of the whole book
    approved_shas(kit, name)    sha256 of the images approved for a screen/layout
    effective(kit)              the record in force for each (kind, subject)

Each line: schema, id, kind, subject, approved[], binds, shown[], answer,
channel, page_id, nonce, at, prev (sha256 of the previous line's text), mac
(HMAC-SHA256 with the kit key kept outside the kit, see runner/sign.py).
The record in force for a (kind, subject.type, subject.id) is the newest one;
a "reject" therefore cancels an older "approve".

Any defect (bad mac, broken chain, missing tail, shown file gone or changed,
approved image never shown) makes the WHOLE book invalid: readers then report
nothing as approved.
"""

from __future__ import annotations

import os
import re
import secrets
import threading
import time
from pathlib import Path
from typing import Any

from ..runner import sign as S
from ._util import now_iso, parse_iso, sha256_file

SCHEMA = "gui.approval/2"
BOOK = "approvals"
KINDS = ("export_source", "export_brief", "demo", "wireframe", "production_plan", "nineslice", "sprite_review",
         "psd_review", "photoshop_script_consent", "policy_override", "delegation")
TARGET_KINDS = ("export_source", "demo")          # kinds that make an image a design target
VALUES = ("approve", "reject")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_lock = threading.Lock()
_shown_lock = threading.Lock()


class LedgerError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


def ledger_path(kit: Path) -> Path:
    return Path(kit) / "approvals" / "ledger.jsonl"


def is_ledger_kit(kit: Path) -> bool:
    """A v2 kit: it has kit.json or an approvals/ folder. Such a kit proves
    approval only through the signed ledger. A kit with neither is an old kit
    (the regression corpus); the runner must refuse to deliver from one."""
    kit = Path(kit)
    return (kit / "kit.json").is_file() or (kit / "approvals").exists()


def subject_key(record: dict) -> tuple[str, str, str]:
    sub = record.get("subject") or {}
    return (str(record.get("kind")), str(sub.get("type")), str(sub.get("id")))


# ------------------------------------------------------------------ verify

def _record_errors(rec: Any) -> list[str]:
    """Shape problems of one parsed line (not signature / chain)."""
    if not isinstance(rec, dict) or rec.get("schema") != SCHEMA:
        return ["LEDGER_LINE_INVALID"]
    sub, ans = rec.get("subject"), rec.get("answer")
    ok = (isinstance(rec.get("id"), str) and rec.get("kind") in KINDS
          and isinstance(sub, dict) and isinstance(sub.get("type"), str) and isinstance(sub.get("id"), str)
          and sub["type"] and sub["id"]
          and isinstance(ans, dict) and ans.get("value") in VALUES
          and isinstance(rec.get("approved"), list) and isinstance(rec.get("shown"), list)
          and isinstance(rec.get("prev"), str) and parse_iso(rec.get("at")) is not None
          and rec.get("channel") in ("form", "review_page")
          and isinstance(rec.get("page_id"), str) and isinstance(rec.get("nonce"), str))
    if not ok:
        return ["LEDGER_LINE_INVALID"]
    for img in rec["approved"] + rec["shown"]:
        if not (isinstance(img, dict) and isinstance(img.get("path"), str)
                and isinstance(img.get("sha256"), str) and _SHA.match(img["sha256"])):
            return ["LEDGER_LINE_INVALID"]
    codes = []
    at = parse_iso(rec["at"])
    shown = {s["sha256"] for s in rec["shown"]}
    for s in rec["shown"]:
        served = parse_iso(s.get("served_at"))
        if served is None:
            return ["LEDGER_LINE_INVALID"]
        if served > at:
            codes.append("SHOWN_AFTER_ANSWER")
    if any(a["sha256"] not in shown for a in rec["approved"]):
        codes.append("APPROVED_NOT_SHOWN")
    return codes


def verify_ledger(kit: Path) -> dict:
    """{"ok", "codes", "errors": [{"line", "code", ...}], "records", "count"}.

    `records` are the parsed lines in order, and only when ok. Codes:
    LEDGER_MISSING, LEDGER_KEY_MISSING (also bad kit id / key inside the kit),
    LEDGER_LINE_INVALID, LEDGER_MAC_INVALID, LEDGER_CHAIN_BROKEN,
    LEDGER_ID_DUPLICATE, LEDGER_TIME_ORDER, LEDGER_TRUNCATED (fewer lines than
    the head kept beside the key, or a different line at the head position),
    LEDGER_HEAD_MISSING, APPROVED_NOT_SHOWN, SHOWN_AFTER_ANSWER,
    SHOWN_FILE_MISSING, SHOWN_FILE_CHANGED.
    """
    import json

    kit = Path(kit)
    out: dict[str, Any] = {"ok": False, "codes": [], "errors": [], "records": [], "count": 0}

    def err(code: str, line: int | None = None, **more: Any) -> None:
        if code not in out["codes"]:
            out["codes"].append(code)
        out["errors"].append({"line": line, "code": code, **more})

    try:
        kit_id = S.read_kit_id(kit)
        key = S.load_key(kit_id, kit=kit)
    except S.SignError as exc:
        err("LEDGER_KEY_MISSING", reason=exc.code, note=str(exc))
        return out
    head = S.read_head(kit_id, BOOK, key)
    path = ledger_path(kit)
    if not path.is_file():
        err("LEDGER_TRUNCATED" if head and head["count"] else "LEDGER_MISSING",
            note="approvals/ledger.jsonl does not exist")
        return out
    lines = [ln for ln in path.read_text(encoding="utf-8").split("\n") if ln.strip()]
    out["count"] = len(lines)
    records, prev, ids, last_at = [], S.GENESIS, set(), None
    hashes: list[str] = []
    for n, line in enumerate(lines, 1):
        hashes.append(S.line_sha(line))
        try:
            rec = json.loads(line)
        except ValueError:
            rec = None
        shape = _record_errors(rec)
        for code in shape:
            err(code, n)
        if "LEDGER_LINE_INVALID" in shape:
            prev = hashes[-1]
            continue
        if not S.verify(key, rec):
            err("LEDGER_MAC_INVALID", n, id=rec.get("id"))
        if rec["prev"] != prev:
            err("LEDGER_CHAIN_BROKEN", n, id=rec.get("id"))
        if rec["id"] in ids:
            err("LEDGER_ID_DUPLICATE", n, id=rec["id"])
        ids.add(rec["id"])
        at = parse_iso(rec["at"])
        if last_at is not None and at < last_at:
            err("LEDGER_TIME_ORDER", n, id=rec["id"])
        last_at = at
        for s in rec["shown"]:
            f = kit / s["path"]
            want = f"approvals/shown/{s['sha256']}"
            if not s["path"].startswith(want) or not f.is_file():
                err("SHOWN_FILE_MISSING", n, id=rec["id"], path=s["path"])
            elif sha256_file(f) != s["sha256"]:
                err("SHOWN_FILE_CHANGED", n, id=rec["id"], path=s["path"])
        prev = hashes[-1]
        records.append(rec)
    if lines and head is None:
        err("LEDGER_HEAD_MISSING", note="no signed head beside the key; cannot rule out removed lines")
    elif head is not None:
        if head["count"] > len(lines) or (head["count"] and hashes[head["count"] - 1] != head["last"]):
            err("LEDGER_TRUNCATED", have=len(lines), head=head["count"])
    out["ok"] = not out["codes"]
    out["records"] = records if out["ok"] else []
    return out


# -------------------------------------------------------------------- read

def effective(kit: Path) -> dict:
    """{"ok", "codes", "records": {(kind, subject.type, subject.id): newest record}}."""
    v = verify_ledger(kit)
    latest: dict[tuple, dict] = {}
    for rec in v["records"]:
        latest[subject_key(rec)] = rec
    return {"ok": v["ok"], "codes": v["codes"], "errors": v["errors"], "records": latest}


def _matches(rec: dict, name: str) -> bool:
    sub = rec["subject"]
    return name in (sub.get("id"), sub.get("layout"), sub.get("screen"))


def approved_for(kit: Path, name: str, kinds: tuple[str, ...] = TARGET_KINDS, eff: dict | None = None) -> dict:
    """Records in force for a screen or layout name: {"ok", "codes", "approved":
    [records with answer approve], "rejected": [...], "shas": [...]}.
    `name` is compared with subject.id, subject.layout and subject.screen."""
    eff = eff or effective(kit)
    hit = [r for r in eff["records"].values() if r["kind"] in kinds and _matches(r, name)]
    approved = [r for r in hit if r["answer"]["value"] == "approve"]
    return {"ok": eff["ok"], "codes": eff["codes"], "approved": approved,
            "rejected": [r for r in hit if r["answer"]["value"] != "approve"],
            "shas": sorted({a["sha256"] for r in approved for a in r["approved"]})}


def approved_shas(kit: Path, screen: str, kinds: tuple[str, ...] = TARGET_KINDS) -> list[str]:
    """sha256 of every image the user approved, and has not since rejected, as
    the design target of `screen` (a screen id or a layout stem). Empty when
    the ledger is missing or fails verification."""
    return approved_for(kit, screen, kinds)["shas"]


def screens(kit: Path, eff: dict | None = None) -> list[str]:
    """Screen ids that have a target record (approve or reject) in force."""
    eff = eff or effective(kit)
    names = []
    for r in eff["records"].values():
        if r["kind"] in TARGET_KINDS:
            names.append(str(r["subject"].get("screen") or r["subject"]["id"]))
    return list(dict.fromkeys(names))


# ------------------------------------------------------------------- write

def shown_copy(kit: Path, data: bytes, ext: str) -> dict:
    """Keep the exact bytes that were served: approvals/shown/<sha><ext>."""
    from ._util import sha256_bytes

    sha = sha256_bytes(data)
    rel = f"approvals/shown/{sha}{ext.lower()}"
    target = Path(kit) / rel
    with _shown_lock:                       # two requests for the same bytes (min == max preview) arrive together
        if not target.is_file() or target.stat().st_size != len(data):
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(f"{target.name}.{os.getpid()}.{threading.get_ident()}.{secrets.token_hex(4)}.tmp")
            try:
                tmp.write_bytes(data)
                try:
                    os.replace(tmp, target)
                except OSError:             # another process put the same bytes there first (Windows: target busy)
                    if not target.is_file() or target.stat().st_size != len(data):
                        raise
            finally:
                if tmp.exists():
                    try:
                        tmp.unlink()
                    except OSError:
                        pass
    return {"path": rel, "sha256": sha}


def append(kit: Path, entries: list[dict]) -> list[dict]:
    """Append signed lines. FOR THE FORM / REVIEW SERVER ONLY, called while it
    handles the browser's submit. No CLI command reaches this function.

    Each entry gives kind, subject, approved, binds, shown, answer, channel,
    page_id, nonce. id, at, prev and mac are added here. Refuses (LedgerError)
    when the existing book does not verify: a damaged book is never extended.
    """
    kit = Path(kit)
    kit_id = S.read_kit_id(kit)
    key = S.load_key(kit_id, create=True, kit=kit)
    path = ledger_path(kit)
    lockfile = path.with_name("ledger.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock:
        fd = None
        for _ in range(100):
            try:
                fd = os.open(lockfile, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except FileExistsError:
                try:
                    if time.time() - lockfile.stat().st_mtime > 30:
                        lockfile.unlink()      # left by a killed server
                except OSError:
                    pass
                time.sleep(0.05)
        if fd is None:
            raise LedgerError("LEDGER_BUSY", "another process is writing the ledger")
        try:
            if path.is_file() or S.read_head(kit_id, BOOK, key):
                state = verify_ledger(kit)
                if not state["ok"]:
                    raise LedgerError("LEDGER_INVALID", "the ledger does not verify: " + ", ".join(state["codes"]))
            lines = [ln for ln in path.read_text(encoding="utf-8").split("\n") if ln.strip()] if path.is_file() else []
            prev = S.line_sha(lines[-1]) if lines else S.GENESIS
            count, written, text = len(lines), [], ""
            for entry in entries:
                count += 1
                rec = {"schema": SCHEMA, "id": f"ap_{count:04d}", "kind": entry["kind"],
                       "subject": entry["subject"], "approved": entry.get("approved") or [],
                       "binds": entry.get("binds") or {}, "shown": entry.get("shown") or [],
                       "answer": entry["answer"], "channel": entry["channel"],
                       "page_id": entry["page_id"], "nonce": entry["nonce"],
                       "at": now_iso(), "prev": prev}
                bad = _record_errors(rec)
                if bad:
                    raise LedgerError(bad[0], f"refusing to write an invalid record for {entry.get('subject')}")
                rec = S.sign(key, rec)
                line = S.dump_line(rec)
                prev = S.line_sha(line)
                text += line + "\n"
                written.append(rec)
            if written:
                with open(path, "a", encoding="utf-8", newline="\n") as f:
                    f.write(text)
                    f.flush()
                    os.fsync(f.fileno())
                S.write_head(kit_id, BOOK, key, count, prev)
            return written
        finally:
            os.close(fd)
            try:
                lockfile.unlink()
            except OSError:
                pass


def status(kit: Path) -> dict:
    """The state of the book for `kit doctor` / `info`: {"status": "empty" | "ok" |
    "invalid", "lines", "codes", "errors", "in_force": [{id, kind, subject, value, at}]}.
    "empty" = no ledger was ever written (no file and no signed head beside the key)."""
    v = verify_ledger(kit)
    if not ledger_path(kit).is_file() and set(v["codes"]) <= {"LEDGER_MISSING", "LEDGER_KEY_MISSING"}:
        key_problem = [e for e in v["errors"] if e.get("reason") not in (None, "KEY_MISSING")]
        if not key_problem:
            return {"status": "empty", "lines": 0, "codes": [], "errors": [], "in_force": []}
    latest: dict[tuple, dict] = {}
    for rec in v["records"]:
        latest[subject_key(rec)] = rec
    return {"status": "ok" if v["ok"] else "invalid", "lines": v["count"], "codes": v["codes"],
            "errors": v["errors"][:20],
            "in_force": [{"id": r["id"], "kind": r["kind"], "subject": r["subject"]["id"],
                          "value": r["answer"]["value"], "at": r["at"]} for r in latest.values()]}
