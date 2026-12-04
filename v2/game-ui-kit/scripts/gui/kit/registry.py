"""project source <-> kit (design 3.1). One resolve order, no `.active` file:
--kit <path>  ->  registry.json by the source project of the working folder
->  ask the user (exit 3).
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from . import boundary, io, paths, schema
from .errors import EXIT_USER, GuiError

REGISTRY = "registry.json"


def _key(project: Path) -> str:
    return os.path.normcase(str(boundary.norm(project))).replace("\\", "/")


def load(home: Path | None = None) -> dict:
    home = home or paths.home()
    data = io.read_json_opt(home / REGISTRY)
    if data is None:
        return {"schema": "gui.registry/2", "projects": {}}
    return schema.check(data, "gui.registry/2", REGISTRY)


def _save(data: dict, home: Path) -> None:
    projects = [Path(p["path"]) for p in data["projects"].values() if p.get("path")]
    io.write_json(boundary.check_home_write(home / REGISTRY, home, projects), data)


def init_kit(project: Path | str, name: str | None = None, kit_root: Path | str | None = None,
             canvas: list[int] | None = None, home: Path | None = None) -> tuple[paths.Kit, bool]:
    """Create (or reopen) the kit of a source project and register it. -> (kit, created)."""
    home = boundary.norm(home or paths.home())
    project = boundary.norm(project)
    if not project.is_dir():
        raise GuiError("PROJECT_NOT_FOUND", f"Không tìm thấy thư mục project nguồn: {project}", project=str(project))
    name = paths.slug(name or project.name)
    root = boundary.norm(kit_root) if kit_root else home / "workspaces" / paths.slug(project.name) / name
    boundary.check_layout(root, project)
    if boundary.inside(home, project):
        raise GuiError("KIT_INSIDE_PROJECT", "Thư mục game-ui-kit (GUI_KIT_HOME) phải nằm ngoài project game nguồn.",
                       home=str(home), project=str(project))
    meta_path = root / paths.KIT_FILE
    created = not meta_path.is_file()
    if created:
        if root.exists() and any(root.iterdir()):
            raise GuiError("KIT_DIR_NOT_EMPTY", f"Thư mục kit đã có file nhưng không có kit.json: {root}", kit=str(root))
        meta = {"schema": "gui.kit/2", "kit_id": "k_" + secrets.token_hex(4),
                "name": name, "project": {"path": str(project).replace("\\", "/"), "name": project.name},
                "canvas": canvas, "created": io.now()}
        io.write_json(boundary.check_write(meta_path, root, project), meta)
    kit = paths.Kit(root)
    if kit.project is None or _key(kit.project) != _key(project):
        raise GuiError("KIT_OTHER_PROJECT", "Kit này thuộc project nguồn khác.", kit=str(root),
                       project=str(kit.project))
    data = load(home)
    entry = data["projects"].setdefault(_key(project), {"path": str(project).replace("\\", "/"), "kits": {}})
    entry["kits"][name] = {"path": str(root).replace("\\", "/"), "kit_id": kit.kit_id}
    entry["default"] = entry.get("default") or name
    _save(data, home)
    return kit, created


def find_for_cwd(cwd: Path | str | None = None, home: Path | None = None) -> dict | None:
    """Registry entry of the registered project that contains `cwd` (nearest one)."""
    data = load(home)
    here = boundary.norm(cwd or Path.cwd())
    best = None
    for entry in data["projects"].values():
        p = entry.get("path")
        if p and boundary.inside(here, p):
            if best is None or len(str(boundary.norm(p))) > len(str(boundary.norm(best["path"]))):
                best = entry
    return best


def resolve(kit_arg: str | None = None, cwd: Path | str | None = None, home: Path | None = None,
            role: str = "main", task_id: str | None = None) -> paths.Kit:
    if kit_arg:
        return paths.Kit(kit_arg, role, task_id)
    entry = find_for_cwd(cwd, home)
    if entry and entry.get("kits"):
        name = entry.get("default") if entry.get("default") in entry["kits"] else sorted(entry["kits"])[0]
        return paths.Kit(entry["kits"][name]["path"], role, task_id)
    raise GuiError("KIT_UNRESOLVED",
                   "Chưa biết kit nào: thư mục làm việc không thuộc project đã đăng ký. "
                   "Hỏi người dùng project game nguồn rồi chạy `kit init --project <đường dẫn>`, hoặc truyền --kit.",
                   EXIT_USER, cwd=str(boundary.norm(cwd or Path.cwd())))
