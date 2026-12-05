"""Review slices 1-6 (NHỎ): two `export sprites` or two `export package` at the same time did the
same work twice. One task lock per command (.gui/tasks/<name>.lock, heartbeat like the state lock):
the second copy stops at once with TASK_BUSY (exit 5), a dead lock frees itself."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from gui.kit.errors import GuiError
from gui.state import tasklock

SCRIPTS = Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"
HOLDER = """
import os, sys, time
sys.path.insert(0, {scripts!r})
from gui.kit import paths
from gui.state import tasklock
kit = paths.Kit({kit!r})
with tasklock.hold(kit, {name!r}):
    print("held", os.getpid(), flush=True)
    time.sleep(120)
"""


def _env() -> dict:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    return env


def _holder(kit, name: str) -> subprocess.Popen:
    """A real second process that takes the lock and keeps it (as a long `export sprites` would)."""
    code = HOLDER.format(scripts=str(SCRIPTS), kit=str(kit.root), name=name)
    # the base interpreter, not the venv launcher: on Windows the launcher is a separate process, and
    # killing it would leave the real holder running
    exe = getattr(sys, "_base_executable", None) or sys.executable
    p = subprocess.Popen([exe, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=_env(), text=True, encoding="utf-8")
    word, _, pid = p.stdout.readline().strip().partition(" ")
    assert word == "held", p.stderr.read()
    p.real_pid = int(pid)
    return p


def _cli(kit, *argv) -> tuple[dict, int]:
    r = subprocess.run([sys.executable, str(SCRIPTS / "gui.py"), *argv, "--kit", str(kit.root)],
                       capture_output=True, text=True, encoding="utf-8", env=_env(), timeout=120)
    return json.loads(r.stdout.strip().splitlines()[-1]), r.returncode


@pytest.mark.parametrize("command,name", [("sprites", "export.sprites"), ("package", "export.package")])
def test_second_process_gets_task_busy_and_a_dead_lock_frees_itself(kit, command, name):
    holder = _holder(kit, name)
    try:
        payload, code = _cli(kit, "export", command)
        assert code == 5 and payload["code"] == "TASK_BUSY", payload
        assert payload["holder"]["pid"] == holder.real_pid and f"export {command}" in payload["message"]
        assert "đang chạy ở một tiến trình khác" in payload["message"]
        assert tasklock.read(kit, name)["pid"] == holder.real_pid                  # the holder keeps its lock
    finally:
        holder.kill()                                                         # dies without releasing it
        holder.wait(10)
    assert not tasklock.pid_alive(holder.real_pid)
    assert tasklock.path_of(kit, name).is_file()
    payload, code = _cli(kit, "export", command)
    assert payload.get("code") != "TASK_BUSY", payload                        # the dead lock was taken over
    assert payload["code"] == "RUN_NOT_ACTIVE"                                # ... and the command ran its own checks
    assert not tasklock.path_of(kit, name).exists()                           # and released it


def test_two_real_commands_at_once_only_one_runs(kit):
    """Both CLI processes start together; whatever the order, at most one is told TASK_BUSY and the
    other one runs (here it stops at its own stage check)."""
    procs = [subprocess.Popen([sys.executable, str(SCRIPTS / "gui.py"), "export", "package", "--kit", str(kit.root)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=_env())
             for _ in range(2)]
    outs = [json.loads(p.communicate(timeout=120)[0].strip().splitlines()[-1]) for p in procs]
    codes = sorted(o["code"] for o in outs)
    assert codes in (["RUN_NOT_ACTIVE", "RUN_NOT_ACTIVE"], ["RUN_NOT_ACTIVE", "TASK_BUSY"]), outs
    assert not tasklock.path_of(kit, "export.package").exists()


def test_heartbeat_keeps_a_long_task_and_a_silent_one_is_freed(kit, monkeypatch):
    holder = _holder(kit, "export.sprites")
    try:
        p = tasklock.path_of(kit, "export.sprites")
        with pytest.raises(GuiError) as exc:
            with tasklock.hold(kit, "export.sprites"):
                pass
        assert exc.value.code == "TASK_BUSY" and exc.value.exit_code == 5
        # the holder is alive but its heartbeat stopped long ago (hung, or its PID reused): freed
        monkeypatch.setattr(tasklock, "_policy", lambda name, default: 0.5 if name == "task.lock_stale_s" else 60.0)
        old = time.time() - 5
        os.utime(p, (old, old))
        with tasklock.hold(kit, "export.sprites") as mine:
            assert tasklock.read(kit, "export.sprites")["token"] == mine["token"]
        assert not p.exists()
    finally:
        holder.kill()
        holder.wait(10)


def test_the_lock_is_refreshed_while_held(kit, monkeypatch):
    monkeypatch.setattr(tasklock, "_policy", lambda name, default: 0.05 if name == "task.lock_heartbeat_s" else 120.0)
    with tasklock.hold(kit, "export.package"):
        p = tasklock.path_of(kit, "export.package")
        old = time.time() - 100
        os.utime(p, (old, old))
        time.sleep(0.4)
        assert time.time() - p.stat().st_mtime < 5
    assert not p.exists()


def test_policy_values_exist_and_are_unconfirmed():
    from gui.policy import policy as P

    table = P.load().data["runner"]
    for name in ("task.lock_heartbeat_s", "task.lock_stale_s"):
        assert table[name]["status"] == "unconfirmed" and table[name]["value"] > 0
    assert table["task.lock_stale_s"]["value"] > 3 * table["task.lock_heartbeat_s"]["value"]
