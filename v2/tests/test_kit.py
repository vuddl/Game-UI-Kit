"""Slice 1: kit resolve, registry, schema, atomic IO and the write boundary."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from gui.kit import boundary, io, paths, registry, schema
from gui.kit.errors import EXIT_ROLE, EXIT_USER, GuiError


def _code(fn, *a, **k) -> GuiError:
    with pytest.raises(GuiError) as exc:
        fn(*a, **k)
    return exc.value


# ------------------------------------------------------------- init / resolve
def test_init_creates_a_kit_outside_the_project(home, project):
    kit, created = registry.init_kit(project, canvas=[1080, 1920])
    assert created and kit.root == boundary.norm(home / "workspaces" / "game_project" / "game_project")
    meta = json.loads((kit.root / "kit.json").read_text(encoding="utf-8"))
    assert meta["schema"] == "gui.kit/2" and meta["kit_id"].startswith("k_") and meta["canvas"] == [1080, 1920]
    assert boundary.norm(meta["project"]["path"]) == boundary.norm(project)
    assert not boundary.inside(kit.root, project)
    assert sorted(p.name for p in project.rglob("*")) == ["Assets", "readme.txt"]   # nothing written in the source
    again, created = registry.init_kit(project)
    assert not created and again.kit_id == kit.kit_id


def test_init_refuses_a_kit_inside_the_project(home, project):
    assert _code(registry.init_kit, project, kit_root=project / "ui_kit").code == "KIT_INSIDE_PROJECT"
    assert not (project / "ui_kit").exists()
    assert _code(registry.init_kit, project / "Assets", kit_root=project).code == "PROJECT_INSIDE_KIT"


def test_init_refuses_a_home_inside_the_project(project, monkeypatch):
    monkeypatch.setenv("GUI_KIT_HOME", str(project / ".game-ui-kit"))
    assert _code(registry.init_kit, project).code == "KIT_INSIDE_PROJECT"
    assert not (project / ".game-ui-kit").exists()


def test_resolve_order(home, project, tmp_path):
    kit, _ = registry.init_kit(project)
    # 1. --kit wins
    assert registry.resolve(str(kit.root), cwd=tmp_path).root == kit.root
    # 2. registry by the source project of the working folder (any depth)
    assert registry.resolve(None, cwd=project / "Assets").root == kit.root
    # 3. otherwise: ask the user (exit 3), never guess
    err = _code(registry.resolve, None, cwd=tmp_path)
    assert err.code == "KIT_UNRESOLVED" and err.exit_code == EXIT_USER
    assert _code(registry.resolve, str(tmp_path / "nope")).code == "KIT_NOT_FOUND"


def test_home_does_not_depend_on_codex_home(monkeypatch, tmp_path):
    monkeypatch.delenv("GUI_KIT_HOME", raising=False)
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    assert paths.home() == Path.home() / ".game-ui-kit"
    monkeypatch.setenv("GUI_KIT_HOME", str(tmp_path / "h"))
    assert paths.home() == tmp_path / "h"


def test_two_kits_of_one_project(home, project):
    a, _ = registry.init_kit(project, name="main")
    b, _ = registry.init_kit(project, name="Halloween Event")
    assert a.root != b.root and b.root.name == "halloween_event"
    assert registry.resolve(None, cwd=project).root == a.root        # the first one stays the default
    data = registry.load()
    assert sorted(next(iter(data["projects"].values()))["kits"]) == ["halloween_event", "main"]


# ------------------------------------------------------------------- boundary
def test_writes_stay_inside_the_kit(kit, project, tmp_path):
    assert kit.write_json("briefs/x.json", {"a": 1})
    assert kit.read_json("briefs/x.json") == {"a": 1}
    for target in ("../outside.json", str(tmp_path / "elsewhere.json"), "briefs/../../up.json", "."):
        assert _code(kit.write_json, target, {}).code == "WRITE_OUTSIDE_KIT"
    assert not (tmp_path / "elsewhere.json").exists()


def test_writes_into_the_source_project_are_refused(kit, project):
    for target in (project / "Assets" / "ui.png", project / "new.json", str(project) + "/Assets/../x.json"):
        err = _code(kit.write_bytes, target, b"x")
        assert err.code == "WRITE_INTO_PROJECT"
    assert _code(kit.copy_in, project / "Assets" / "readme.txt", project / "Assets" / "copy.txt").code \
        == "WRITE_INTO_PROJECT"
    assert sorted(p.name for p in project.rglob("*")) == ["Assets", "readme.txt"]
    # reading the source project is allowed: copy INTO the kit
    kit.copy_in(project / "Assets" / "readme.txt", "inputs/readme.txt")
    assert (kit.root / "inputs" / "readme.txt").read_text(encoding="utf-8") == "nguồn"


def test_project_refused_even_when_the_kit_root_is_wrongly_wide(home, project, tmp_path):
    """The project check does not rely on the kit check: it comes first."""
    err = _code(boundary.check_write, project / "a.png", tmp_path, project)
    assert err.code == "WRITE_INTO_PROJECT"


@pytest.mark.skipif(os.name != "nt", reason="Windows paths")
def test_boundary_ignores_case_and_slashes(kit, project):
    odd = str(project).upper().replace("\\", "/") + "/assets/A.PNG"
    assert _code(kit.write_bytes, odd, b"x").code == "WRITE_INTO_PROJECT"


def test_link_into_the_project_is_refused(kit, project):
    link = kit.root / "linked"
    try:
        os.symlink(project / "Assets", link, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("cannot create a symlink here")
    assert _code(kit.write_bytes, "linked/a.png", b"x").code == "WRITE_INTO_PROJECT"


def test_task_role_writes_only_in_its_task_folder(kit):
    task = paths.Kit(kit.root, role="task", task_id="t_0003")
    task.write_json("tasks/t_0003/result.json", {"ok": True})
    for target in ("manifest.json", ".gui/state.json", "tasks/t_0004/out/a.png", "tasks/t_0003"):
        err = _code(task.write_bytes, target, b"x")
        assert err.code == "WRITE_OUTSIDE_TASK" and err.exit_code == EXIT_ROLE
    assert _code(paths.Kit, kit.root, role="reviewer").code == "ROLE_FORBIDDEN"


def test_path_refuses_to_leave_the_kit(kit):
    assert _code(kit.path, "../../etc").code == "PATH_OUTSIDE_KIT"


# ---------------------------------------------------------------- io / schema
def test_atomic_write_and_hash(tmp_path):
    f = tmp_path / "a" / "b.json"
    sha = io.write_json(f, {"tên": "nút", "n": 1})
    assert sha == io.sha256_file(f) and json.loads(f.read_text(encoding="utf-8")) == {"tên": "nút", "n": 1}
    assert "nút" in f.read_text(encoding="utf-8")                     # UTF-8, not \u escapes
    assert [p.name for p in f.parent.iterdir()] == ["b.json"]         # no temporary file left
    assert io.sha256_file(tmp_path / "missing") is None
    assert io.exact_copy(f, tmp_path / "c.json") == sha


def test_read_json_errors(tmp_path):
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    assert _code(io.read_json, tmp_path / "bad.json").code == "JSON_INVALID"
    assert _code(io.read_json, tmp_path / "none.json").code == "FILE_MISSING"


def test_wrong_schema_is_an_error_not_a_guess(kit):
    kit.write_json("kit.json", {**kit.meta, "schema": "gui.kit/1"})
    assert _code(paths.Kit, kit.root).code == "SCHEMA_INVALID"
    assert schema.problems({"schema": "gui.state/2", "rev": True}, "gui.state/2")[0].startswith("trường rev")
    assert _code(schema.check, {}, "gui.unknown/9").code == "SCHEMA_INVALID"
