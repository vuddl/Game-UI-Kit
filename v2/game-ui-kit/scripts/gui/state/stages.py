"""Stage records of a run: inputs_sha, outputs, stale detection (design 3.3).

A stage keeps the files it read (`inputs`, each {path, sha256}), their digest
(`inputs_sha`) and the files it produced (`outputs`). When an input or an
output no longer has the recorded sha, that stage and every later stage that
was started become `stale`. Shared by the store, the machine and the gate
flow.state_consistent (which only reads).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

COMMANDS = ("setup", "wireframe", "mockup", "export")
EXPORT_STAGES = ("intake", "brief", "prepare", "plan", "plan_review", "masters", "sprites", "nineslice_review",
                 "assemble", "sprite_review", "psd_build", "psd_qa", "psd_review", "package", "report")
# Stages whose answer is an approval that blocks delivery: never asked through the Question tool.
REVIEW_STAGES = ("brief", "plan_review", "nineslice_review", "sprite_review", "psd_review")
STAGE_ORDER = {"export": EXPORT_STAGES}
STAGE_STATUSES = ("pending", "running", "passed", "skipped", "blocked", "stale")
RUN_STATUSES = ("active", "paused", "done", "reset")


def file_sha(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inputs_sha(inputs: list[dict]) -> str:
    """Digest of a list of {path, sha256}, independent of its order."""
    rows = sorted((str(i.get("path")), str(i.get("sha256"))) for i in inputs)
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def order(command: str, run: dict) -> list[str]:
    """Stage names of a run in order: the fixed list of the command, then any other recorded stage."""
    fixed = list(STAGE_ORDER.get(command, ()))
    return fixed + [s for s in (run.get("stages") or {}) if s not in fixed]


def changed_files(root: Path, stage: dict) -> list[dict]:
    """Recorded inputs/outputs of a stage whose file is missing or has another sha now."""
    out = []
    for kind in ("inputs", "outputs"):
        for item in stage.get(kind) or []:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                out.append({"kind": kind, "path": None, "problem": "invalid"})
                continue
            now = file_sha(root / item["path"])
            if now != item.get("sha256"):
                out.append({"kind": kind, "path": item["path"], "problem": "missing" if now is None else "changed"})
    return out


def find_stale(root: Path, command: str, run: dict) -> dict | None:
    """First passed stage whose files changed: {"stage", "files"} or None."""
    stages = run.get("stages") or {}
    for name in order(command, run):
        st = stages.get(name)
        if isinstance(st, dict) and st.get("status") == "passed":
            files = changed_files(root, st)
            if files:
                return {"stage": name, "files": files}
    return None


def mark_stale(root: Path, command: str, run: dict) -> dict | None:
    """Apply find_stale to the run (in place). -> what became stale, or None."""
    hit = find_stale(root, command, run)
    if hit is None:
        return None
    stages = run["stages"]
    names = order(command, run)
    marked = []
    for name in names[names.index(hit["stage"]):]:
        st = stages.get(name)
        if isinstance(st, dict) and st.get("status") in ("passed", "running", "blocked"):
            st["status"] = "stale"
            st["stale_because"] = {"stage": hit["stage"], "files": hit["files"]}
            marked.append(name)
    run["stage"] = hit["stage"]
    return {"stage": hit["stage"], "files": hit["files"], "marked": marked}
