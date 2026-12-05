"""One running copy per long command (review slices 1-6, NHỎ: two `export sprites` or two
`export package` at the same time did the same work twice).

    with tasklock.hold(kit, "export.sprites"):
        ...

The lock is .gui/tasks/<name>.lock = {"pid", "command", "started", "token"}, made with
O_EXCL. While it is held a daemon thread refreshes its mtime every
`task.lock_heartbeat_s` (policy). A second command finds it and stops at once with
TASK_BUSY (exit code 5, Vietnamese message); it never waits and never does the work.
A dead lock frees itself: the process that wrote it is gone, or its heartbeat stopped
for longer than `task.lock_stale_s` (a hung process, or a PID reused by another one).
This lock is separate from the state lock (.gui/state.lock), which is held only for
one read-modify-write.
"""

from __future__ import annotations

import json
import os
import secrets
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from ..kit import io, paths
from ..kit.errors import EXIT_ROLE, GuiError

DIR = ".gui/tasks"
_NAME = {"export.sprites": "export sprites", "export.package": "export package"}


def _policy(name: str, default: float) -> float:
    try:
        from ..policy import policy as P

        return float(P.load().runner(name))
    except Exception:
        return default


def pid_alive(pid) -> bool:
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        handle = k32.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5                  # ACCESS_DENIED: it exists, it is not ours
        try:
            code = wintypes.DWORD()
            if not k32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259                             # STILL_ACTIVE
        finally:
            k32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def path_of(kit: paths.Kit, name: str) -> Path:
    return kit.writable(f"{DIR}/{name}.lock")


def read(kit: paths.Kit, name: str) -> dict | None:
    p = path_of(kit, name)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _dead(p: Path, holder: dict | None, stale_s: float) -> bool:
    try:
        age = time.time() - p.stat().st_mtime
    except OSError:
        return False                       # gone already: the caller simply tries again
    if holder is None:
        return age > 2.0                   # half-written by a process that died between create and write
    return not pid_alive(holder.get("pid")) or age > stale_s


@contextmanager
def hold(kit: paths.Kit, name: str):
    """Hold the task lock `name` for the block. Raises TASK_BUSY when another live process holds it."""
    p = path_of(kit, name)
    p.parent.mkdir(parents=True, exist_ok=True)
    every = _policy("task.lock_heartbeat_s", 5.0)
    stale_s = _policy("task.lock_stale_s", 120.0)
    mine = {"pid": os.getpid(), "command": _NAME.get(name, name), "started": io.now(),
            "token": secrets.token_hex(8)}
    for _ in range(50):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except (FileExistsError, PermissionError):
            holder = read(kit, name)
            if _dead(p, holder, stale_s):
                try:
                    os.replace(p, p.with_name(f"{p.name}.{secrets.token_hex(4)}.dead"))   # one taker wins
                except OSError:
                    pass
                for old in p.parent.glob(f"{p.name}.*.dead"):
                    try:
                        old.unlink()
                    except OSError:
                        pass
                continue
            if holder is None:
                time.sleep(0.05)
                continue
            raise GuiError("TASK_BUSY",
                           f"Lệnh `{holder.get('command') or _NAME.get(name, name)}` đang chạy ở một tiến trình khác "
                           f"(pid {holder.get('pid')}, bắt đầu lúc {holder.get('started')}). Không chạy song song: đợi "
                           "nó xong rồi gọi `export next`.", EXIT_ROLE, task=name, holder=holder,
                           fix="Đợi lệnh kia chạy xong rồi gọi `export next`; không chạy lại lệnh này.")
        try:
            os.write(fd, json.dumps(mine).encode("utf-8"))
        finally:
            os.close(fd)
        break
    else:
        raise GuiError("TASK_BUSY", f"Không lấy được khóa tác vụ {name}; thử lại sau.", EXIT_ROLE, task=name)

    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(every):
            try:
                os.utime(p)
            except OSError:
                return

    t = threading.Thread(target=beat, name=f"task-lock-{name}", daemon=True)
    t.start()
    try:
        yield mine
    finally:
        stop.set()
        if (read(kit, name) or {}).get("token") == mine["token"]:      # never remove a lock taken over by another
            try:
                p.unlink()
            except OSError:
                pass
