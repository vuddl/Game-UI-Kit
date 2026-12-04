"""HMAC signing for the kit's append-only books (approval ledger, later the
evidence ledger). Design 01, sections 2.2 and 4.5.

The key lives OUTSIDE the kit: <home>/keys/<kit_id>.key, where <home> is
%GUI_KIT_HOME% or ~/.game-ui-kit. Next to it, <kit_id>.<book>.head keeps the
line count and the hash of the last line of a book, so cutting lines off the
end of the book is noticed (a hash chain alone cannot see that).

Limit, stated plainly: an agent with a shell runs as the same Windows user and
can read the key file. Signing stops the convenient paths (drop a file, edit a
JSON, copy a line), not a deliberate forgery.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
from pathlib import Path
from typing import Any

_KIT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
GENESIS = "0" * 64


class SignError(Exception):
    """code is one of KIT_ID_MISSING, KIT_ID_INVALID, KEY_MISSING, KEY_INVALID, KEY_INSIDE_KIT."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


def home() -> Path:
    raw = os.environ.get("GUI_KIT_HOME")
    return Path(raw) if raw else Path.home() / ".game-ui-kit"


def read_kit_id(kit: Path) -> str:
    """kit_id from <kit>/kit.json (written by `kit init`)."""
    try:
        meta = json.loads((Path(kit) / "kit.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SignError("KIT_ID_MISSING", f"kit.json unreadable: {exc}") from exc
    kit_id = meta.get("kit_id") if isinstance(meta, dict) else None
    if not isinstance(kit_id, str) or not _KIT_ID.match(kit_id):
        raise SignError("KIT_ID_INVALID", f"kit.json kit_id is not a valid id: {kit_id!r}")
    return kit_id


def _checked_id(kit_id: str) -> str:
    if not isinstance(kit_id, str) or not _KIT_ID.match(kit_id):
        raise SignError("KIT_ID_INVALID", f"not a valid kit id: {kit_id!r}")
    return kit_id


def key_path(kit_id: str) -> Path:
    return home() / "keys" / f"{_checked_id(kit_id)}.key"


def _outside(kit: Path | None, path: Path) -> None:
    if kit is None:
        return
    root, p = Path(kit).resolve(), path.resolve()
    if p == root or root in p.parents:
        raise SignError("KEY_INSIDE_KIT", f"the key home {p.parent} is inside the kit {root}")


def load_key(kit_id: str, *, create: bool = False, kit: Path | None = None) -> bytes:
    """The kit's key. `create` makes it when absent (only the form server asks
    for that); readers never create a key."""
    path = key_path(kit_id)
    _outside(kit, path)
    if not path.is_file():
        if not create:
            raise SignError("KEY_MISSING", f"no key for kit {kit_id} at {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(path, "x", encoding="ascii") as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass  # another process made it first
    try:
        key = bytes.fromhex(path.read_text(encoding="ascii").strip())
    except (OSError, ValueError) as exc:
        raise SignError("KEY_INVALID", f"key file unreadable: {exc}") from exc
    if len(key) < 32:
        raise SignError("KEY_INVALID", "key shorter than 32 bytes")
    return key


def canonical(record: dict) -> bytes:
    """The bytes that are signed: the record without `mac`, keys sorted."""
    body = {k: v for k, v in record.items() if k != "mac"}
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def mac(key: bytes, record: dict) -> str:
    return hmac.new(key, canonical(record), hashlib.sha256).hexdigest()


def sign(key: bytes, record: dict) -> dict:
    out = {k: v for k, v in record.items() if k != "mac"}
    out["mac"] = mac(key, out)
    return out


def verify(key: bytes, record: Any) -> bool:
    if not isinstance(record, dict) or not isinstance(record.get("mac"), str):
        return False
    return hmac.compare_digest(mac(key, record), record["mac"])


def dump_line(record: dict) -> str:
    """One ledger line (no newline). `prev` of the next line is line_sha of this text."""
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def line_sha(line: str) -> str:
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------- heads

def head_path(kit_id: str, book: str) -> Path:
    if not re.match(r"^[a-z_]{1,32}$", book):
        raise ValueError(f"bad book name {book!r}")
    return home() / "keys" / f"{_checked_id(kit_id)}.{book}.head"


def write_head(kit_id: str, book: str, key: bytes, count: int, last: str) -> None:
    path = head_path(kit_id, book)
    body = sign(key, {"kit_id": kit_id, "book": book, "count": int(count), "last": last})
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(body), encoding="utf-8")
    os.replace(tmp, path)


def read_head(kit_id: str, book: str, key: bytes) -> dict | None:
    """{"count", "last"} or None when the head is absent or not signed by `key`."""
    try:
        body = json.loads(head_path(kit_id, book).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not verify(key, body) or body.get("kit_id") != kit_id or body.get("book") != book:
        return None
    if not isinstance(body.get("count"), int) or not isinstance(body.get("last"), str):
        return None
    return {"count": body["count"], "last": body["last"]}
