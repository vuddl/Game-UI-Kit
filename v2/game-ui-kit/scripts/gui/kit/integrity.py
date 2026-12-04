"""integrity.json: sha256 of every file of the skill's scripts/ and forms/ (design 2.1, 4.4).

`kit doctor` compares the files on disk with it, so a changed gate, policy or
form is visible. Text files are hashed with LF line endings, so a checkout
that converts line endings does not look like an edit. The file is written by
the developer tool v2/tools/make_integrity.py when a skill version is cut;
the CLI has no command that rewrites it.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import io

SKILL = Path(__file__).resolve().parents[3]
FILE = SKILL / "integrity.json"
ROOTS = ("scripts", "forms")
SCHEMA = "gui.integrity/2"
_TEXT = {".py", ".json", ".html", ".jsx", ".js", ".md", ".txt", ".css"}
_SKIP_DIRS = {"__pycache__", ".pytest_cache"}


def _sha(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix.lower() in _TEXT:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def compute(skill: Path = SKILL) -> dict[str, str]:
    out = {}
    for root in ROOTS:
        base = skill / root
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if f.is_file() and not (_SKIP_DIRS & set(f.relative_to(skill).parts)) and f.suffix != ".pyc":
                out[f.relative_to(skill).as_posix()] = _sha(f)
    return out


def document(skill: Path = SKILL) -> dict:
    files = compute(skill)
    return {"schema": SCHEMA, "files": files, "tree_sha256": io.sha256_json(files)}


def check(skill: Path = SKILL, file: Path | None = None) -> dict:
    """{"status": "ok" | "missing" | "invalid" | "changed", "changed", "missing", "extra", "tree_sha256"}."""
    file = file or skill / "integrity.json"
    now = compute(skill)
    out = {"status": "missing", "changed": [], "missing": [], "extra": [], "tree_sha256": io.sha256_json(now),
           "files": len(now)}
    if not file.is_file():
        return out
    try:
        doc = io.read_json(file)
    except Exception:
        doc = None
    want = doc.get("files") if isinstance(doc, dict) and doc.get("schema") == SCHEMA else None
    if not isinstance(want, dict):
        out["status"] = "invalid"
        return out
    out["changed"] = sorted(p for p in want if p in now and now[p] != want[p])
    out["missing"] = sorted(p for p in want if p not in now)
    out["extra"] = sorted(p for p in now if p not in want)
    out["status"] = "changed" if out["changed"] or out["missing"] or out["extra"] else "ok"
    return out
