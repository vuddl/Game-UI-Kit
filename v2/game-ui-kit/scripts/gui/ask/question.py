"""The ONE pending-question record of a kit: <kit>/.gui/question.json
(design 01, 3.5.4; Q2, G4). This module handles the `form` channel (forms and
review pages). There is no second file: the server's url and pid live here too.

status: waiting | answered | cancelled | superseded.
A server that stops because its keep time ran out leaves the record `waiting`:
running out of time is not an answer and nothing is chosen for the user.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ._util import now_iso, read_json, write_json

SCHEMA = "gui.question/2"


def path(kit: Path) -> Path:
    return Path(kit) / ".gui" / "question.json"


def read(kit: Path) -> dict | None:
    rec = read_json(path(kit))
    return rec if isinstance(rec, dict) and rec.get("schema") == SCHEMA else None


def pending(kit: Path) -> dict | None:
    rec = read(kit)
    return rec if rec and rec.get("status") == "waiting" else None


def next_id(kit: Path) -> str:
    old = read_json(path(kit)) or {}
    m = re.match(r"^q_(\d+)$", str(old.get("id", ""))) if isinstance(old, dict) else None
    return f"q_{(int(m.group(1)) if m else 0) + 1:04d}"


def open_form(kit: Path, *, form: str, page_id: str, url: str, text: str, blocks: dict, pid: int,
              reuse: dict | None = None) -> dict:
    """Write the waiting record for a form/review page. `reuse` is a waiting
    record of the same form whose server died: the question keeps its id."""
    rec = {"schema": SCHEMA, "id": reuse["id"] if reuse else next_id(kit), "channel": "form",
           "form": form, "page_id": page_id, "url": url, "text": text, "options": [],
           "blocks": blocks, "status": "waiting",
           "created": reuse["created"] if reuse else now_iso(),
           "answer": None, "evidence": None, "pid": pid}
    write_json(path(kit), rec)
    return rec


def close(kit: Path, page_id: str, status: str, *, answer: Any = None, evidence: Any = None) -> dict | None:
    """Set the record to answered / cancelled, only if it still belongs to `page_id`."""
    rec = read(kit)
    if not rec or rec.get("page_id") != page_id or rec.get("status") != "waiting":
        return None
    rec.update(status=status, answer=answer, evidence=evidence, closed=now_iso())
    write_json(path(kit), rec)
    return rec
