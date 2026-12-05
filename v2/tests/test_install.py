"""tools/install_codex.py: the trial installs BESIDE the old skill and never touches it."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

V2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2 / "tools"))

import install_codex as IC  # noqa: E402

OLD = ("game-ui-kit", "setup", "wireframe", "mockup", "export", "info", "reset")
NEW = ("game-ui-kit-v2", "export2", "info2", "reset2")


def _snapshot(root: Path) -> dict[str, bytes]:
    return {f.relative_to(root).as_posix(): f.read_bytes() for f in sorted(root.rglob("*")) if f.is_file()}


@pytest.fixture
def codex(tmp_path):
    """A Codex home that already holds the old skill, its commands and somebody else's skill."""
    home = tmp_path / "codex"
    for name in OLD + ("unity-ui",):
        d = home / "skills" / name
        (d / "scripts").mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: old\n---\nold {name}\n", encoding="utf-8")
        (d / "scripts" / "state.py").write_text("# old\n", encoding="utf-8")
    return home


def test_names_are_the_trial_names_only():
    assert tuple(IC.SOURCES) == NEW and not set(NEW) & set(OLD) and set(IC.PROTECTED) == set(OLD)
    for name, src in IC.SOURCES.items():
        assert IC.frontmatter_name(src / "SKILL.md") == name


def test_dry_run_writes_nothing(codex):
    before = _snapshot(codex)
    out = IC.run(codex, dry_run=True)
    assert out["ok"] and out["dry_run"] and [r["action"] for r in out["actions"]] == ["create"] * 4
    assert [r["skill"] for r in out["actions"]] == list(NEW)
    assert all(Path(r["target"]).parent == codex / "skills" and r["files"] > 0 for r in out["actions"])
    assert set(OLD) <= set(out["left_untouched"])
    assert _snapshot(codex) == before
    empty = codex.parent / "no_codex_yet"
    assert IC.run(empty, dry_run=True)["ok"] and not empty.exists()


def test_install_verify_reinstall_uninstall(codex, tmp_path, monkeypatch):
    old = {n: _snapshot(codex / "skills" / n) for n in OLD + ("unity-ui",)}
    out = IC.run(codex)
    assert out["ok"], out
    assert out["verify"]["integrity"]["status"] == "ok" and not out["verify"]["problems"]
    skills = codex / "skills"
    assert sorted(p.name for p in skills.iterdir()) == sorted(OLD + NEW + ("unity-ui",))
    main = skills / "game-ui-kit-v2"
    for rel in ("SKILL.md", "integrity.json", "scripts/gui.py", "forms/export.json", "references/sprite.md",
                "references/design-thinking.md"):
        assert (main / rel).is_file(), rel
    assert not list(main.rglob("__pycache__")) and not list(main.rglob("*.pyc"))
    assert IC.files_of(main) == IC.files_of(IC.SOURCES["game-ui-kit-v2"])
    # the installed copy runs on its own and sees its own files as intact
    monkeypatch.setenv("GUI_KIT_HOME", str(tmp_path / "kits"))
    p = subprocess.run([sys.executable, str(main / "scripts" / "gui.py"), "kit", "doctor"], capture_output=True, timeout=180)
    doctor = json.loads(p.stdout.decode("utf-8"))
    assert doctor["integrity"]["status"] == "ok", doctor
    # a second install replaces only its own folders
    (main / "SKILL.md").write_text("edited after install", encoding="utf-8")
    assert not IC.verify(skills)["ok"]
    again = IC.run(codex)
    assert again["ok"] and [r["action"] for r in again["actions"]] == ["replace"] * 4
    assert {n: _snapshot(skills / n) for n in old} == old
    # uninstall removes the four trial folders and nothing else
    gone = IC.run(codex, uninstall=True)
    assert gone["ok"] and [r["action"] for r in gone["actions"]] == ["remove"] * 4
    assert sorted(p.name for p in skills.iterdir()) == sorted(OLD + ("unity-ui",))
    assert {n: _snapshot(skills / n) for n in old} == old
    assert [r["action"] for r in IC.run(codex, uninstall=True)["actions"]] == ["absent"] * 4


def test_a_folder_the_tool_did_not_make_is_never_replaced_or_removed(codex):
    theirs = codex / "skills" / "export2"
    theirs.mkdir()
    (theirs / "SKILL.md").write_text("somebody else's export2", encoding="utf-8")
    before = _snapshot(codex)
    for kwargs in ({}, {"dry_run": True}, {"uninstall": True}):
        with pytest.raises(IC.Refused) as exc:
            IC.run(codex, **kwargs)
        assert exc.value.payload["code"] == "TARGET_NOT_OURS" and exc.value.payload["skill"] == "export2"
    assert _snapshot(codex) == before                    # nothing was half installed either


def test_cli_prints_json_and_exit_code(codex):
    tool = V2 / "tools" / "install_codex.py"
    p = subprocess.run([sys.executable, str(tool), "--dry-run", "--codex-home", str(codex)], capture_output=True, timeout=120)
    out = json.loads(p.stdout.decode("utf-8"))
    assert p.returncode == 0 and out["ok"] and Path(out["skills_dir"]).resolve() == (codex / "skills").resolve()
    (codex / "skills" / "info2").mkdir()
    p = subprocess.run([sys.executable, str(tool), "--codex-home", str(codex)], capture_output=True, timeout=120)
    assert p.returncode == 1 and json.loads(p.stdout.decode("utf-8"))["code"] == "TARGET_NOT_OURS"
    assert not (codex / "skills" / "game-ui-kit-v2").exists()


# ---- replacing an existing install: build beside, verify, swap; never a half-replaced folder ----

def _no_temp(skills: Path) -> bool:
    return not [p.name for p in skills.iterdir() if p.name.endswith((".tmp", IC._NEW, IC._OLD))]


def _installed(codex: Path) -> dict[str, dict[str, bytes]]:
    assert IC.run(codex)["ok"]
    return {n: _snapshot(codex / "skills" / n) for n in NEW}


def test_reinstall_over_an_install_leaves_no_temp_or_old_folders(codex):
    first = _installed(codex)
    skills = codex / "skills"
    (skills / "game-ui-kit-v2" / "scripts" / "gui.py").unlink()            # a damaged install is repaired
    (skills / "info2" / "stray.txt").write_text("x", encoding="utf-8")     # and nothing extra survives
    again = IC.run(codex)
    assert again["ok"] and again["verify"]["ok"] and [r["action"] for r in again["actions"]] == ["replace"] * 4
    assert {n: _snapshot(skills / n) for n in NEW} == first
    assert sorted(p.name for p in skills.iterdir()) == sorted(OLD + NEW + ("unity-ui",)) and _no_temp(skills)
    assert not set(again["left_untouched"]) & set(NEW)


def test_reinstall_is_refused_while_the_folder_cannot_be_moved(codex, monkeypatch):
    """Any platform: the rename of the installed folder fails as it does on Windows when a process uses it."""
    first = _installed(codex)
    skills = codex / "skills"
    others = {n: _snapshot(skills / n) for n in OLD + ("unity-ui",)}
    real = IC._move

    def locked(src, dst):
        if Path(src) == skills / "info2":                                   # the third of four: two are already aside
            raise PermissionError(13, "The process cannot access the file because it is being used by another process")
        real(src, dst)

    monkeypatch.setattr(IC, "_move", locked)
    for kwargs in ({}, {"uninstall": True}):
        with pytest.raises(IC.Refused) as exc:
            IC.run(codex, **kwargs)
        pay = exc.value.payload
        assert pay["code"] == "TARGET_IN_USE" and pay["ok"] is False and pay["skill"] == "info2"
        assert pay["message"] == IC.IN_USE_MESSAGE and "Bản cũ được giữ nguyên" in pay["message"]
        assert {n: _snapshot(skills / n) for n in NEW} == first             # old install complete and identical
        assert {n: _snapshot(skills / n) for n in others} == others
        assert sorted(p.name for p in skills.iterdir()) == sorted(OLD + NEW + ("unity-ui",)) and _no_temp(skills)
    monkeypatch.setattr(IC, "_move", real)
    assert IC.verify(skills)["ok"] and IC.run(codex)["ok"]


@pytest.mark.skipif(sys.platform != "win32", reason="an open handle blocks the rename of its folder only on Windows")
@pytest.mark.parametrize("hold", ["open_file", "cwd"])
def test_reinstall_is_refused_while_a_process_uses_the_folder(codex, monkeypatch, hold):
    """The real case: a review page (`gui.py` run from the installed folder) is alive during the install."""
    first = _installed(codex)
    skills = codex / "skills"
    scripts = skills / "game-ui-kit-v2" / "scripts"
    monkeypatch.setattr(IC, "_RETRY", (2, 0.05))
    code = "import sys,time; f=open('gui.py','rb') if sys.argv[1]=='open_file' else None; print('up',flush=True); time.sleep(120)"
    holder = subprocess.Popen([sys.executable, "-I", "-c", code, hold], cwd=str(scripts if hold == "cwd" else scripts.parent / "scripts"),
                              stdout=subprocess.PIPE)
    try:
        assert holder.stdout.readline().strip() == b"up"
        tool = V2 / "tools" / "install_codex.py"
        p = subprocess.run([sys.executable, str(tool), "--codex-home", str(codex)], capture_output=True, timeout=180)
        out = json.loads(p.stdout.decode("utf-8"))                          # JSON, not a traceback
        assert p.returncode == 1 and out["ok"] is False and out["code"] == "TARGET_IN_USE", out
        assert out["skill"] == "game-ui-kit-v2" and out["message"] == IC.IN_USE_MESSAGE
        assert {n: _snapshot(skills / n) for n in NEW} == first and _no_temp(skills)
        assert IC.verify(skills)["ok"]
    finally:
        holder.kill()
        holder.wait(30)
        holder.stdout.close()
    assert IC.run(codex)["ok"] and _no_temp(skills)                         # once it is closed, the install goes through


def test_an_incomplete_copy_is_a_failure_and_the_old_install_stays(codex, monkeypatch):
    first = _installed(codex)
    skills = codex / "skills"
    real = IC._copy

    def lossy(src, target):
        real(src, target)
        if src == IC.SOURCES["game-ui-kit-v2"]:
            (target / "scripts" / "gui.py").unlink()                        # the copy silently lost a file

    monkeypatch.setattr(IC, "_copy", lossy)
    with pytest.raises(IC.Refused) as exc:
        IC.run(codex)
    pay = exc.value.payload
    assert pay["ok"] is False and pay["code"] == "COPY_INCOMPLETE" and not pay["verify"]["ok"]
    assert {"skill": "game-ui-kit-v2", "missing": ["scripts/gui.py"], "extra": []} in pay["verify"]["problems"]
    assert {n: _snapshot(skills / n) for n in NEW} == first and _no_temp(skills) and IC.verify(skills)["ok"]

    def corrupt(src, target):                                               # same file names, other bytes
        real(src, target)
        if src == IC.SOURCES["reset2"]:
            (target / "SKILL.md").write_bytes((target / "SKILL.md").read_bytes() + b"\n")

    monkeypatch.setattr(IC, "_copy", corrupt)
    with pytest.raises(IC.Refused) as exc:
        IC.run(codex)
    assert exc.value.payload["code"] == "COPY_INCOMPLETE"
    assert {"skill": "reset2", "changed": ["SKILL.md"]} in exc.value.payload["verify"]["problems"]
    assert {n: _snapshot(skills / n) for n in NEW} == first and _no_temp(skills)
    # a first install that comes out incomplete leaves nothing behind either
    fresh = codex.parent / "fresh"
    monkeypatch.setattr(IC, "_copy", lossy)
    with pytest.raises(IC.Refused):
        IC.run(fresh)
    assert not list((fresh / "skills").iterdir())


def test_a_swap_that_fails_midway_puts_the_old_install_back(codex, monkeypatch):
    first = _installed(codex)
    skills = codex / "skills"
    real = IC._move

    def breaks(src, dst):
        if Path(src) == IC._new_dir(skills, "info2"):                       # two new folders are in place, info2 is not
            raise OSError("disk trouble")
        real(src, dst)

    monkeypatch.setattr(IC, "_move", breaks)
    with pytest.raises(IC.Refused) as exc:
        IC.run(codex)
    pay = exc.value.payload
    assert pay["code"] == "SWAP_FAILED" and pay["restore_errors"] == [] and "khôi phục" in pay["message"]
    assert {n: _snapshot(skills / n) for n in NEW} == first and _no_temp(skills)
    # a damaged result after the swap is caught by the second verify and rolled back, never reported ok
    def damages(src, dst):
        real(src, dst)
        if Path(src) == IC._new_dir(skills, "game-ui-kit-v2"):
            (Path(dst) / "scripts" / "gui.py").unlink()

    monkeypatch.setattr(IC, "_move", damages)
    out = IC.run(codex)
    assert out["ok"] is False and out["code"] == "VERIFY_FAILED" and not out["verify"]["ok"] and out["restore_errors"] == []
    assert {n: _snapshot(skills / n) for n in NEW} == first and _no_temp(skills)


def test_leftovers_of_a_killed_install_are_cleaned_up(codex):
    first = _installed(codex)
    skills = codex / "skills"
    (skills / ".export2.new.tmp" / "scripts").mkdir(parents=True)           # killed while copying
    (skills / "info2").rename(skills / ".info2.old.tmp")                    # killed between the two renames
    assert IC.run(codex, dry_run=True)["left_untouched"] == sorted(OLD + ("unity-ui",))
    assert IC.run(codex)["ok"]
    assert {n: _snapshot(skills / n) for n in NEW} == first and _no_temp(skills)
