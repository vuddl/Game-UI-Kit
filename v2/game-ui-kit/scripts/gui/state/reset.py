"""$reset: undo a run by the journal, never by mtime (G14, Q1).

For every kit file the run wrote (journal `files`, newest first): when the
file still has the sha the run left, it goes back to the content it had
before the run (deleted when the run created it). A file changed since by
someone else is kept and reported. Nothing outside the kit is touched:
folder copies and Figma sections the run made are only marked `stale` in the
state (Q1). The approval ledger and .gui are never undone.
"""

from __future__ import annotations

from ..kit import io, paths
from ..kit.errors import GuiError
from . import store

PROTECTED = (".gui/", "approvals/", "kit.json")


def plan(kit: paths.Kit, run_id: str) -> dict:
    """What reset would do for a run: {restore: [...], keep: [...], external: [...]}."""
    lines = [ln for ln in store.journal(kit) if ln.get("run_id") == run_id]
    current: dict[str, str | None] = {}
    target: dict[str, str | None] = {}
    keep: dict[str, str] = {}
    external = []
    for line in reversed(lines):
        external += [dict(e, journal_seq=line.get("seq")) for e in line.get("external") or []]
        for f in reversed(line.get("files") or []):
            path = f.get("path")
            if not isinstance(path, str) or path in keep:
                continue
            if path.startswith(PROTECTED) or path == "kit.json":
                keep[path] = "protected"
                continue
            if path not in current:
                current[path] = kit.sha(path)
                target[path] = current[path]
            if target[path] != f.get("after"):
                keep[path] = "changed_after_run"
                continue
            target[path] = f.get("before")
    restore = []
    for path, sha in target.items():
        if path in keep and sha == current[path]:
            continue
        if sha == current[path]:
            continue
        if sha is not None and not kit.path(f"{paths.BACKUP_DIR}/{sha}").is_file():
            keep[path] = "backup_missing"
            continue
        restore.append({"path": path, "to": sha, "action": "delete" if sha is None else "restore"})
    return {"restore": restore, "keep": [{"path": p, "reason": r} for p, r in sorted(keep.items())],
            "external": list(reversed(external))}


def reset(kit: paths.Kit, command: str | None = None, dry_run: bool = False) -> dict:
    state = store.load(kit)
    command = command or state.get("current")
    if not command:
        live = [c for c, r in state["runs"].items() if r.get("status") in ("active", "paused")]
        command = live[0] if len(live) == 1 else None
    run = state["runs"].get(command) if command else None
    if not run or run.get("status") == "reset":
        raise GuiError("NOTHING_TO_RESET", "Không có lệnh nào đang chạy để reset; truyền --command nếu cần.",
                       runs={c: r.get("status") for c, r in state["runs"].items()})
    todo = plan(kit, run["run_id"])
    summary = {"command": command, "run_id": run["run_id"],
               "removed": [r["path"] for r in todo["restore"] if r["action"] == "delete"],
               "restored": [r["path"] for r in todo["restore"] if r["action"] == "restore"],
               "kept": todo["keep"],
               "external_stale": [{"target": e["target"], "kind": e.get("kind")} for e in todo["external"]]}
    if dry_run:
        return {"status": "DRY_RUN", **summary}

    def mutate(tx: store.Tx) -> dict:
        r = tx.state["runs"].get(command)
        if not r or r.get("run_id") != run["run_id"] or r.get("status") == "reset":
            raise GuiError("REV_CONFLICT", "Lệnh đã đổi trong lúc reset; thử lại.")
        for item in todo["restore"]:
            if item["to"] is None:
                tx.delete(item["path"])
            else:
                tx.write_bytes(item["path"], kit.path(f"{paths.BACKUP_DIR}/{item['to']}").read_bytes())
        ext = r.setdefault("external", {}).setdefault("stale", [])
        for e in todo["external"]:
            ext.append({"target": e["target"], "kind": e.get("kind"), "note": e.get("note", ""),
                        "marked_at": io.now()})
        r["status"], r["reset_at"], r["step"] = "reset", io.now(), "đã reset"
        if tx.state.get("current") == command:
            tx.state["current"] = None
        q = tx.question
        if q and q.get("status") == "waiting" and (q.get("blocks") or {}).get("command") == command:
            q["status"], q["closed"] = "superseded", io.now()
        tx.data["reset_of"] = run["run_id"]
        return {"status": "RESET", **summary}

    out = store.update(kit, mutate, "reset", command).result
    _prune_empty_dirs(kit, summary["removed"])
    return out


def prune_backups(kit: paths.Kit) -> int:
    """After a run ends: drop the kept copies (.gui/backup) no run in the state can still go back to.
    Only the newest run of each command is in the state, and only those can be reset; a copy that is
    the `before` of none of their journal lines is never read again. -> files removed."""
    folder = kit.path(paths.BACKUP_DIR)
    if not folder.is_dir():
        return 0
    state = store.load(kit)
    live = {r.get("run_id") for r in state["runs"].values() if r.get("status") != "reset"}
    keep = {f.get("before") for ln in store.journal(kit) if ln.get("run_id") in live for f in ln.get("files") or []}
    n = 0
    for f in folder.iterdir():
        if f.is_file() and f.name not in keep:
            try:
                f.unlink()
                n += 1
            except OSError:
                pass
    return n


def _prune_empty_dirs(kit: paths.Kit, removed: list[str]) -> None:
    for rel in removed:
        folder = kit.path(rel).parent
        while folder != kit.root and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
