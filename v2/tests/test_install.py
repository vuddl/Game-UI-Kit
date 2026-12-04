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
