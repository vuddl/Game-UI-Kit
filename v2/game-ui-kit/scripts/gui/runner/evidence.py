"""The evidence book: export/evidence.jsonl (design 3.5.10, plan P4).

One signed line per run of an outside tool (Photoshop), written by the runner right after the run:
what went in and what came out, each with its sha256, plus the tool, the script and the job.

    {"id": "ev_0003", "kind": "ps_render", "layout": "pause__v1",
     "tool": {"photoshop": "...", "app_version": "28.0", "jsx_sha256": "...", "runner": "2"},
     "inputs": [{"path", "sha256"}], "outputs": [{"path", "sha256"}], "job": {...},
     "started": "...", "finished": "...", "prev": "<sha256 of the previous line>", "mac": "..."}

Lines chain by `prev`; a signed head beside the key (runner/sign.py) holds the count and the last
hash, so lines cut off the end are noticed. A file is "of" a run when it is among that line's
outputs with the same sha256 (delivery gates read this).
"""

from __future__ import annotations

import json

from ..kit import io as kio
from . import sign as S

BOOK = "evidence"
PATH = "export/evidence.jsonl"
RUNNER_VERSION = "2"


def _lines(kit) -> list[str]:
    p = kit.path(PATH)
    return [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []


def files(kit, rels: list[str]) -> list[dict]:
    return [{"path": r, "sha256": kit.sha(r)} for r in rels]


def append(kit, tx, kind: str, layout: str, tool: dict, inputs: list[str], outputs: list[str], job: dict,
           started: str) -> dict:
    """Write one signed line inside the caller's state transaction `tx`. Returns the record."""
    kit_id = S.read_kit_id(kit.root)
    key = S.load_key(kit_id, create=True, kit=kit.root)
    lines = _lines(kit)
    prev = S.line_sha(lines[-1]) if lines else S.GENESIS
    rec = S.sign(key, {"id": f"ev_{len(lines) + 1:04d}", "kind": kind, "layout": layout,
                       "tool": {**tool, "runner": RUNNER_VERSION}, "inputs": files(kit, inputs),
                       "outputs": files(kit, outputs), "job": job, "started": started, "finished": kio.now(),
                       "prev": prev})
    line = S.dump_line(rec)
    tx.write_bytes(PATH, ("\n".join(lines + [line]) + "\n").encode("utf-8"))
    S.write_head(kit_id, BOOK, key, len(lines) + 1, S.line_sha(line))
    return rec


def verify(kit) -> dict:
    """{"ok", "codes", "records": {id: record}}: every line signed, chained, and the head agrees."""
    codes, records = [], {}
    lines = _lines(kit)
    if not lines:
        return {"ok": False, "codes": ["EVIDENCE_MISSING"], "records": {}}
    try:
        kit_id = S.read_kit_id(kit.root)
        key = S.load_key(kit_id, kit=kit.root)
    except S.SignError as exc:
        return {"ok": False, "codes": [f"EVIDENCE_{exc.code}"], "records": {}}
    prev = S.GENESIS
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            codes.append("EVIDENCE_LINE_INVALID")
            continue
        if not S.verify(key, rec):
            codes.append("EVIDENCE_SIGNATURE_INVALID")
        if rec.get("prev") != prev:
            codes.append("EVIDENCE_CHAIN_BROKEN")
        prev = S.line_sha(line)
        records[rec.get("id")] = rec
    head = S.read_head(kit_id, BOOK, key)
    if head is None:
        codes.append("EVIDENCE_HEAD_MISSING")
    elif head["count"] != len(lines) or head["last"] != prev:
        codes.append("EVIDENCE_TRUNCATED")
    return {"ok": not codes, "codes": sorted(set(codes)), "records": records}


def produced(records: dict, path: str, sha256: str) -> str | None:
    """The id of the run whose outputs hold this file with this sha256, or None."""
    for rid, rec in records.items():
        if any(o.get("path") == path and o.get("sha256") == sha256 for o in rec.get("outputs") or []):
            return rid
    return None
