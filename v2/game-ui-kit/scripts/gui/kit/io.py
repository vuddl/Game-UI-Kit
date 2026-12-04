"""Atomic writes and hashes. Every text file is UTF-8.

These functions do not check where they write: callers inside a kit go
through `paths.Kit`, which asks `boundary` first.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .errors import GuiError


def now() -> str:
    """ISO-8601 UTC with microseconds (two writes in one second keep their order)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str | None:
    """sha256 of a file, None when it does not exist."""
    path = Path(path)
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical(value))


def read_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise GuiError("FILE_MISSING", f"Không tìm thấy file: {path}", path=str(path))
    except (ValueError, UnicodeDecodeError) as exc:
        raise GuiError("JSON_INVALID", f"File không phải JSON UTF-8 hợp lệ: {path} ({exc})", path=str(path))


def read_json_opt(path: Path) -> Any:
    return read_json(path) if Path(path).is_file() else None


def _replace(tmp: str, path: Path) -> None:
    # Windows: os.replace fails while another process holds the target open.
    for attempt in range(20):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


def write_bytes(path: Path, data: bytes) -> str:
    """Write through a temporary file in the same folder; returns the sha256."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".gui-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return sha256_bytes(data)


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> str:
    return write_bytes(path, json_bytes(value))


def append_line(path: Path, value: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as f:
        f.write(canonical(value) + b"\n")
        f.flush()
        os.fsync(f.fileno())


def read_lines(path: Path) -> list[dict]:
    """JSONL file as a list; a line that is not a JSON object is an error."""
    path = Path(path)
    if not path.is_file():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as exc:
            raise GuiError("JSON_INVALID", f"Dòng {n} của {path} không phải JSON ({exc})", path=str(path))
        if not isinstance(obj, dict):
            raise GuiError("JSON_INVALID", f"Dòng {n} của {path} không phải object", path=str(path))
        out.append(obj)
    return out


def exact_copy(source: Path, target: Path) -> str:
    """Copy bytes without re-encoding and verify the hash; returns the sha256."""
    source, target = Path(source), Path(target)
    expected = sha256_file(source)
    if expected is None:
        raise GuiError("FILE_MISSING", f"Không tìm thấy file nguồn: {source}", path=str(source))
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".gui-", suffix=target.suffix, dir=target.parent)
    os.close(fd)
    try:
        shutil.copyfile(source, tmp)
        if sha256_file(Path(tmp)) != expected:
            raise GuiError("COPY_CHANGED", "File nguồn thay đổi trong khi chép.", path=str(source))
        _replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return expected
