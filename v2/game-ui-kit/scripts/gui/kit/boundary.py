"""Write boundary (design principle 8, 5.2).

Every write of the CLI goes through `check_write`:
- never inside the source game project;
- inside the kit root (role main), or inside tasks/<id>/ (role task).
The kit home (registry.json, keys/, consents.json) is written only by the
functions of this package that own those files (`check_home_write`).
"""

from __future__ import annotations

import os
from pathlib import Path

from .errors import EXIT_ROLE, GuiError


def norm(path: Path | str) -> Path:
    """Absolute path with symlinks/.. resolved (the file itself may not exist)."""
    return Path(os.path.realpath(os.path.abspath(str(path))))


def inside(path: Path | str, root: Path | str) -> bool:
    p, r = os.path.normcase(str(norm(path))), os.path.normcase(str(norm(root)))
    return p == r or p.startswith(r.rstrip("\\/") + os.sep)


def check_layout(kit_root: Path, project: Path | None) -> None:
    """A kit and its source project never contain each other."""
    if project is None:
        return
    if inside(kit_root, project):
        raise GuiError("KIT_INSIDE_PROJECT", "Kit phải nằm ngoài project game nguồn.",
                       kit=str(kit_root), project=str(project))
    if inside(project, kit_root):
        raise GuiError("PROJECT_INSIDE_KIT", "Project game nguồn không được nằm trong kit.",
                       kit=str(kit_root), project=str(project))


def check_write(path: Path | str, kit_root: Path, project: Path | None = None,
                role: str = "main", task_id: str | None = None) -> Path:
    target = norm(path)
    if project is not None and inside(target, project):
        raise GuiError("WRITE_INTO_PROJECT", "Từ chối ghi vào project game nguồn (project nguồn chỉ được đọc).",
                       path=str(target), project=str(norm(project)))
    if not inside(target, kit_root) or os.path.normcase(str(target)) == os.path.normcase(str(norm(kit_root))):
        raise GuiError("WRITE_OUTSIDE_KIT", "Từ chối ghi ra ngoài kit.", path=str(target), kit=str(norm(kit_root)))
    if role == "task":
        root = norm(kit_root) / "tasks" / str(task_id or "")
        if not task_id or not inside(target, root) or os.path.normcase(str(target)) == os.path.normcase(str(root)):
            raise GuiError("WRITE_OUTSIDE_TASK", "Phiên con chỉ được ghi trong thư mục task của mình.",
                           EXIT_ROLE, path=str(target), write_root=f"tasks/{task_id}/")
    elif role != "main":
        raise GuiError("ROLE_FORBIDDEN", f"Vai không hợp lệ: {role}", EXIT_ROLE)
    return target


def check_home_write(path: Path | str, home: Path, projects: list[Path] | None = None) -> Path:
    target = norm(path)
    for project in projects or []:
        if inside(target, project):
            raise GuiError("WRITE_INTO_PROJECT", "Từ chối ghi vào project game nguồn.",
                           path=str(target), project=str(norm(project)))
    if not inside(target, home):
        raise GuiError("WRITE_OUTSIDE_KIT", "Từ chối ghi ra ngoài thư mục game-ui-kit.", path=str(target))
    return target
