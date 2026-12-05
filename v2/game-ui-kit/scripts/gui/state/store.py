"""Read/write .gui/state.json, .gui/question.json, .gui/handoff.json and the journal.

One writer path (`update`), used only at role `main` (K6):
  lock -> re-read state and question -> mark stale stages -> mutate ->
  rev + 1 -> atomic writes -> flow gates -> journal line -> unlock.
The lock (.gui/state.lock) is held only for that read-modify-write, so two
chats writing the same kit interleave without losing a write (Q6). While it is
held a heartbeat keeps it fresh, so a long write is not mistaken for a dead
writer (B10). If a flow
gate fails after the write, everything written in the transaction is put back
and the caller gets exit code 2.

Journal (.gui/journal.jsonl): one line per write, with every kit file the
transaction wrote (`files`: path, sha before, sha after). The previous bytes
of an overwritten file are kept in .gui/backup/<sha> so `reset` can undo by
the journal, never by mtime (G14).
"""

from __future__ import annotations

import copy
import os
import time
from pathlib import Path
from typing import Any, Callable

from ..kit import io, paths, schema
from ..kit.errors import EXIT_GATE, EXIT_ROLE, GuiError
from . import stages as S

LOCK_TIMEOUT_S = 20.0
LOCK_STALE_S = 60.0
FLOW_GATES = ("flow.single_question_record", "flow.no_done_with_pending_question", "flow.state_consistent",
              "flow.retry_budget")


def empty(kit: paths.Kit) -> dict:
    return {"schema": "gui.state/2", "rev": 0, "kit_id": kit.kit_id, "current": None, "runs": {},
            "delegations": [], "counters": {}, "writer": {"role": "main", "at": io.now()}}


def load(kit: paths.Kit) -> dict:
    data = kit.read_json_opt(paths.STATE)
    if data is None:
        return empty(kit)
    schema.check(data, "gui.state/2", paths.STATE)
    if data["kit_id"] != kit.kit_id:
        raise GuiError("STATE_OTHER_KIT", "state.json thuộc kit khác.", state_kit=data["kit_id"], kit=kit.kit_id)
    data.setdefault("counters", {})
    return data


def load_question(kit: paths.Kit) -> dict | None:
    return kit.read_json_opt(paths.QUESTION, "gui.question/2")


def journal(kit: paths.Kit) -> list[dict]:
    return io.read_lines(kit.path(paths.JOURNAL))


def handoff_of(state: dict, question: dict | None) -> dict:
    """Read-only projection of the state (nobody edits it by hand)."""
    waiting = question if isinstance(question, dict) and question.get("status") == "waiting" else None
    now = io.parse_time(io.now())
    active = [d for d in state.get("delegations") or []
              if (io.parse_time(d.get("expires_at")) or now) > now and not d.get("revoked_at")
              and not d.get("superseded_at")]
    return {
        "schema": "gui.handoff/2", "rev": state["rev"], "kit_id": state["kit_id"], "current": state.get("current"),
        "runs": {c: {k: r.get(k) for k in ("run_id", "status", "stage", "step", "started", "finished")}
                 for c, r in state["runs"].items()},
        "pending_question": ({k: waiting.get(k) for k in ("id", "channel", "text", "options", "url", "created",
                                                         "blocks")} if waiting else None),
        "delegations_active": [{"id": d.get("id"), "scope": d.get("scope"), "expires_at": d.get("expires_at")}
                               for d in active],
        "generated": io.now(),
    }


class Lock:
    def __init__(self, kit: paths.Kit, timeout: float = LOCK_TIMEOUT_S):
        self.path = kit.writable(paths.LOCK)
        self.timeout = timeout

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {io.now()}".encode("utf-8"))
                os.close(fd)
                self._beat()
                return self
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - self.path.stat().st_mtime > LOCK_STALE_S:
                        self.path.unlink()          # a writer died while holding the lock
                        continue
                except OSError:
                    pass
                if time.monotonic() > deadline:
                    raise GuiError("STATE_LOCKED", "Một tiến trình khác đang ghi state của kit. Thử lại sau.",
                                   lock=str(self.path))
                time.sleep(0.03)

    def _beat(self) -> None:
        """B10: while the lock is held, its mtime is refreshed every few seconds by a daemon thread, so a
        long write (package runs every delivery gate inside it) is never taken for a dead writer.
        A writer that dies stops beating; after LOCK_STALE_S the next one takes the lock over."""
        import threading

        try:
            from ..policy import policy as P

            every = min(float(P.load().runner("state.lock_heartbeat_s")), LOCK_STALE_S / 3)
        except Exception:
            every = LOCK_STALE_S / 3
        self._stop = threading.Event()

        def beat() -> None:
            while not self._stop.wait(every):
                try:
                    os.utime(self.path)
                except OSError:
                    return

        self._thread = threading.Thread(target=beat, name="state-lock-heartbeat", daemon=True)
        self._thread.start()

    def __exit__(self, *exc):
        if getattr(self, "_stop", None) is not None:
            self._stop.set()
        try:
            self.path.unlink()
        except OSError:
            pass


class Tx:
    """What a mutation may change: the state, the question record, kit files."""

    def __init__(self, kit: paths.Kit, state: dict, question: dict | None):
        self.kit = kit
        self.state = state
        self.question = question
        self.files: list[dict] = []        # journal: {path, before, after}
        self.external: list[dict] = []     # copies outside the kit (never undone, Q1)
        self.data: dict[str, Any] = {}     # extra fields of the journal line
        self.result: Any = None
        self._undo: list[tuple[Path, str | None]] = []

    # ---- kit files (journalled, undoable)
    def _before(self, rel: str) -> tuple[Path, str | None]:
        if rel.startswith(".gui/"):
            raise GuiError("PATH_RESERVED", "Thư mục .gui do store quản lý.", path=rel)
        target = self.kit.writable(rel)
        before = io.sha256_file(target)
        if before is not None:
            keep = self.kit.writable(f"{paths.BACKUP_DIR}/{before}")
            if not keep.is_file():
                io.exact_copy(target, keep)
        self._undo.append((target, before))
        return target, before

    def write_bytes(self, rel: str, data: bytes) -> dict:
        rel = Path(rel).as_posix()
        target, before = self._before(rel)
        after = io.write_bytes(target, data)
        rec = {"path": rel, "before": before, "after": after}
        self.files.append(rec)
        return rec

    def write_json(self, rel: str, value: Any) -> dict:
        return self.write_bytes(rel, io.json_bytes(value))

    def copy_in(self, source: Path | str, rel: str) -> dict:
        return self.write_bytes(rel, Path(source).read_bytes())

    def delete(self, rel: str) -> dict | None:
        rel = Path(rel).as_posix()
        target, before = self._before(rel)
        if before is None:
            self._undo.pop()
            return None
        target.unlink()
        rec = {"path": rel, "before": before, "after": None}
        self.files.append(rec)
        return rec

    def external_copy(self, target: str, kind: str = "folder", note: str = "") -> None:
        """Record something the run put outside the kit (folder copy, Figma section)."""
        self.external.append({"target": target, "kind": kind, "note": note})

    def rollback(self) -> None:
        for target, before in reversed(self._undo):
            restore(self.kit, target, before)


def restore(kit: paths.Kit, target: Path, sha: str | None) -> bool:
    """Put a kit file back to the content with this sha (None = delete). False when the backup is gone."""
    if sha is None:
        if target.is_file():
            target.unlink()
        return True
    keep = kit.path(f"{paths.BACKUP_DIR}/{sha}")
    if not keep.is_file():
        return False
    io.exact_copy(keep, kit.writable(target))
    return True


def _raw(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def _put(path: Path, data: bytes | None) -> None:
    if data is None:
        if path.is_file():
            path.unlink()
    else:
        io.write_bytes(path, data)


def verify(kit: paths.Kit) -> list[dict]:
    """Flow gates that must hold after every state write (design 3.4). -> failed gates."""
    from ..runner.run_gate import run_gate

    failed = []
    for name in FLOW_GATES:
        r = run_gate(name, {"kind": "kit", "path": kit.root})
        if not r.ok:
            failed.append({"gate": name, "codes": r.codes, "details": r.details})
    return failed


def update(kit: paths.Kit, mutate: Callable[[Tx], Any], op: str, command: str | None = None,
           expect_rev: int | None = None, check: bool = True) -> Tx:
    """Run one read-modify-write of the state. `mutate(tx)` edits tx.state / tx.question in place."""
    if kit.role != "main":
        raise GuiError("ROLE_FORBIDDEN", "Chỉ phiên tổng được ghi state; phiên con chỉ ghi trong thư mục task.",
                       EXIT_ROLE, role=kit.role)
    state_path, q_path, h_path = (kit.writable(p) for p in (paths.STATE, paths.QUESTION, paths.HANDOFF))
    with Lock(kit):
        saved = {p: _raw(p) for p in (state_path, q_path, h_path)}
        state = load(kit)
        if expect_rev is not None and state["rev"] != expect_rev:
            raise GuiError("REV_CONFLICT", "State đã đổi từ lần đọc trước; đọc lại rồi thử lại.",
                           expected=expect_rev, rev=state["rev"])
        question = load_question(kit)
        tx = Tx(kit, state, copy.deepcopy(question))
        stale = {}
        for cmd, run in state["runs"].items():
            if run.get("status") in ("active", "paused"):
                hit = S.mark_stale(kit.root, cmd, run)
                if hit:
                    stale[cmd] = hit
        try:
            tx.result = mutate(tx)
            state = tx.state
            if tx.files:                    # a file this write replaced may be the input/output of a passed stage
                for cmd, run in state["runs"].items():
                    if run.get("status") in ("active", "paused") and cmd not in stale:
                        hit = S.mark_stale(kit.root, cmd, run)
                        if hit:
                            stale[cmd] = hit
            state["rev"] += 1
            state["writer"] = {"role": kit.role, "at": io.now(), "pid": os.getpid()}
            schema.check(state, "gui.state/2", paths.STATE)
            if tx.question is not None:
                schema.check(tx.question, "gui.question/2", paths.QUESTION)
                if tx.question != question:
                    io.write_json(q_path, tx.question)
            elif question is not None:
                q_path.unlink()
            state_sha = io.write_json(state_path, state)
            io.write_json(h_path, handoff_of(state, tx.question))
            failed = verify(kit) if check else []
            if failed:
                raise GuiError("STATE_GATE_BLOCKED", "Lần ghi state bị cổng kiểm tra chặn, đã hoàn tác.", EXIT_GATE,
                               codes=sorted({c for f in failed for c in f["codes"]}), gates=failed,
                               fix="Xem codes; chạy `gate run <tên>` để xem chi tiết.")
        except BaseException:
            tx.rollback()
            for p, data in saved.items():
                _put(p, data)
            raise
        run = state["runs"].get(command) if command else None
        line = {"seq": len(journal(kit)) + 1, "at": state["writer"]["at"], "rev": state["rev"], "role": kit.role,
                "op": op, "command": command, "run_id": (run or {}).get("run_id"),
                "files": tx.files, "state_sha256": state_sha}
        if tx.external:
            line["external"] = tx.external
        if stale:
            line["stale"] = stale
        if tx.question != question:
            line["question"] = ({"id": tx.question["id"], "status": tx.question["status"]}
                                if tx.question else None)
        line.update(tx.data)
        kit.append_line(paths.JOURNAL, line)
        tx.data["journal_seq"] = line["seq"]
        tx.data["stale"] = stale
        return tx
